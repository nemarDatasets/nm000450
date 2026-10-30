#!/usr/bin/env python3
"""b3w13 w4-hup-severity: BIDS-iEEG *derivative* dataset (mixed) from Pennsieve 326 v1 ("Seizure severity score",
doi:10.26275/gc2e-qd0w, Pattnaik & Litt, Penn CNT; licence Open Data Commons Attribution = ODC-By-1.0).
Paper: Pattnaik AR et al., J Neural Eng 2023;20:046026, doi:10.1088/1741-2552/aceca1 (PMC11250994).
Release (files/data/HUP###/): interictal_eeg_<k>.csv (20 per patient) and preictal_eeg_sz-<n>.csv: 60 s, 200 Hz, PROCESSED
by the authors (60 Hz notch, 1-120 Hz Butterworth, common average, polyphase resampling to 200 Hz, 0.5-80 Hz Butterworth;
paper 2.2); raw_signal_elec-all_period-ictal_sz-<n>.csv: ictal clips exported from IEEG.org at the recording rate, referential
channel names ('-Ref'), index = elapsed time in the IEEG.org file; seizure_metadata_with_severity.xlsx (per seizure: type,
EEC/UEO/end in IEEG.org seconds, duration, spread, NHS3, severity scores).
BIDS: sub-HUP###/ieeg/sub-HUP###_task-{interictal,preictal}_acq-proc_run-<n>_ieeg.* and _task-ictal_acq-raw_run-<n>_ieeg.*
(run = release index + 1), BrainVision IEEE float32 of the CSV values (round-trip: every value == float32(CSV value)).
Originals (CSV hard-linked, xlsx with docProps day 01) in sourcedata/pennsieve-326-v1.
"""
import collections, concurrent.futures as cf, datetime as dt, hashlib, io, json, os, re, shutil, sys, urllib.request, zipfile
import numpy as np, pandas as pd

R = "/voyager/ceph/groups/sdp190/bpinto/ieeg-nemar-20261005"
sys.path.insert(0, f"{R}/harness")
from b3w13_common import wjson, wtsv, write_bv, read_bv

W = f"{R}/work/w4-hup-severity"; S = f"{W}/sourcedata_dl/files"; T = f"{W}/bids"; D = f"{S}/files/data"
if os.path.exists(f"{T}/.nemar") or os.path.exists(f"{T}/.git"):
    sys.exit("tree already under NEMAR/git control; refusing to rebuild")
if os.path.exists(T):
    shutil.rmtree(T)
os.makedirs(T)
SZ = pd.read_excel(f"{D}/seizure_metadata_with_severity.xlsx")
SZ["Patient"] = SZ["Patient"].astype(str).str.strip()
szmap = {(r["Patient"], int(r["Seizure number"])): r for _, r in SZ.iterrows()}
PROC_FILT = {"powerline_notch": {"type": "second-order IIR notch, quality factor 30, forward-backward", "frequency_Hz": 60},
             "bandpass_1": {"type": "third-order Butterworth, forward-backward", "band_Hz": [1, 120]},
             "rereference": {"description": "common average reference"},
             "resampling": {"description": "polyphase resampling to 200 Hz (up-sample to the LCM, zero-phase FIR low-pass, down-sample)"},
             "bandpass_2": {"type": "third-order Butterworth", "band_Hz": [0.5, 80]}}


def td_seconds(s):
    return pd.to_timedelta(pd.Series(s)).dt.total_seconds().to_numpy()


def convert(job):
    pt, fn = job
    p = f"{D}/{pt}/{fn}"
    m = re.fullmatch(r"interictal_eeg_(\d+)\.csv", fn) or re.fullmatch(r"preictal_eeg_sz-(\d+)\.csv", fn) or re.fullmatch(r"raw_signal_elec-all_period-ictal_sz-(\d+)\.csv", fn)
    k = int(m.group(1))
    kind = "interictal" if fn.startswith("interictal") else ("preictal" if fn.startswith("preictal") else "ictal")
    df = pd.read_csv(p, index_col=0)
    names = [str(c) for c in df.columns]
    vals = df.to_numpy(dtype=np.float64).T
    info = dict(patient=pt, file=fn, kind=kind, k=k, n_ch=len(names), n=vals.shape[1], nan=int(np.isnan(vals).sum()))
    if kind == "ictal":
        t = td_seconds(df.index.astype(str))
        dtt = np.diff(t); med = float(np.median(dtt)); sf = round(1 / med, 3)
        info.update(sf=sf, t0=float(t[0]), max_dev=float(np.max(np.abs(dtt - 1 / sf))) if len(dtt) else 0.0,
                    n_gaps=int(np.sum(np.abs(dtt - 1 / sf) > 0.5 / sf)))
    else:
        t = df.index.to_numpy(dtype=float); dtt = np.diff(t); med = float(np.median(dtt)); sf = round(1 / med, 3)
        info.update(sf=sf, t0=float(t[0]), t_end=float(t[-1]), max_dev=float(np.max(np.abs(dtt - 1 / sf))),
                    n_gaps=int(np.sum(np.abs(dtt - 1 / sf) > 0.5 / sf)))
    sub = "sub-" + pt
    acq = "raw" if kind == "ictal" else "proc"
    stem = f"{T}/{sub}/ieeg/{sub}_task-{kind}_acq-{acq}_run-{k + 1:02d}_ieeg"
    mk = []
    if kind == "ictal" and (pt, k) in szmap:
        r = szmap[(pt, k)]
        for lab, col in (("seizure_EEC", "Seizure EEC"), ("seizure_UEO", "Seizure UEO"), ("seizure_end", "Seizure end")):
            s0 = int(round((float(r[col]) - info["t0"]) * sf))
            if 0 <= s0 < vals.shape[1]:
                mk.append(("Comment", lab, s0))
    write_bv(stem, vals, sf, names, mk)
    back = read_bv(stem, len(names))
    info["rt_exact"] = bool(np.array_equal(back, vals.astype(np.float32), equal_nan=True))
    info["rt_max_err_vs_float64"] = float(np.nanmax(np.abs(back.astype(float) - vals))) if vals.size else 0.0
    info["names"] = names; info["stem"] = os.path.relpath(stem, T)
    with open(p, "rb") as f:
        info["sha256"] = hashlib.sha256(f.read()).hexdigest()
    return info


jobs = []
for pt in sorted(os.listdir(D)):
    if re.fullmatch(r"HUP\d+", pt):
        for fn in sorted(os.listdir(f"{D}/{pt}")):
            if fn.endswith(".csv"):
                jobs.append((pt, fn))
print("csv files", len(jobs), flush=True)
infos = []
with cf.ProcessPoolExecutor(max_workers=int(os.environ.get("NPROC", "8"))) as ex:
    for i, r in enumerate(ex.map(convert, jobs)):
        infos.append(r)
        if i % 100 == 0:
            print(i, r["file"], r["sf"], r["rt_exact"], flush=True)
bad = [i for i in infos if not i["rt_exact"]]
print("roundtrip not exact:", len(bad), flush=True)

# sidecars, events, scans
by_pt = collections.defaultdict(list)
for i in infos:
    by_pt[i["patient"]].append(i)
SZ_COLS = [("seizure_type", "Seizure type"), ("seizure_category", "Seizure category"), ("eec_s", "Seizure EEC"), ("ueo_s", "Seizure UEO"),
           ("end_s", "Seizure end"), ("seizure_duration_s", "Seizure duration"), ("n_regions", "Number of Regions"),
           ("total_volume_cm3", "Total Volume (cm^3)"), ("nhs3", "NHS3"), ("log_duration", "Log duration"),
           ("seizure_severity", "Seizure severity"), ("seizure_severity_nmf", "Seizure severity (NMF)"), ("ieeg_org_file", "iEEG Filename")]
for pt, L in by_pt.items():
    sub = "sub-" + pt; d = f"{T}/{sub}/ieeg"; scans = []; contacts = collections.OrderedDict()
    for i in sorted(L, key=lambda x: (x["kind"], x["k"])):
        base = f"{T}/{i['stem']}"; ent = os.path.basename(i["stem"])[:-len("_ieeg")]
        proc = i["kind"] != "ictal"
        wtsv(f"{d}/{ent}_channels.tsv", ["name", "type", "units", "low_cutoff", "high_cutoff", "sampling_frequency", "reference", "status"],
             [dict(name=n, type="MISC", units="n/a", low_cutoff=0.5 if proc else "n/a", high_cutoff=80 if proc else "n/a",
                   sampling_frequency=f"{i['sf']:g}", reference="common average" if proc else "referential (as named by IEEG.org, '-Ref'); reference electrode not stated",
                   status="good") for n in i["names"]])
        for n in i["names"]:
            c = re.sub(r"^EEG ", "", n); c = re.sub(r"-Ref$", "", c).replace(" ", "")
            contacts.setdefault(c, None)
        js = {"TaskName": i["kind"], "SamplingFrequency": i["sf"], "PowerLineFrequency": 60, "RecordingDuration": round(i["n"] / i["sf"], 6),
              "RecordingType": "epoched" if proc else "continuous", "MiscChannelCount": i["n_ch"], "ECOGChannelCount": 0, "SEEGChannelCount": 0,
              "iEEGPlacementScheme": "clinically determined (ECoG grids/strips and/or SEEG depth electrodes; paper)", "iEEGGround": "n/a", "Manufacturer": "n/a"}
        if proc:
            js.update(TaskDescription=("Interictal" if i["kind"] == "interictal" else "Preictal (60 s before the seizure's onset)") +
                      " clip processed by the authors: PROCESSED DATA (not raw).", iEEGReference="common average (paper 2.2)", SoftwareFilters=PROC_FILT)
        else:
            js.update(TaskDescription="Ictal clip as exported by the authors from IEEG.org ('raw_signal' in the release file name): referential channels at the recording sampling rate; the release and paper describe no processing of these clips. Markers seizure_EEC/UEO/end from the release seizure table.",
                      iEEGReference="referential (channel names end in '-Ref'); reference electrode not stated", SoftwareFilters="n/a")
        wjson(base + ".json", js)
        if i["kind"] == "ictal":
            ev = []
            r = szmap.get((pt, i["k"]))
            if r is not None:
                for lab, col in (("seizure_EEC", "Seizure EEC"), ("seizure_UEO", "Seizure UEO"), ("seizure_end", "Seizure end")):
                    on = float(r[col]) - i["t0"]
                    if 0 <= on < i["n"] / i["sf"]:
                        ev.append(dict(onset=f"{on:.6f}", duration=0, trial_type=lab, sample=int(round(on * i["sf"]))))
            if ev:
                wtsv(f"{d}/{ent}_events.tsv", ["onset", "duration", "trial_type", "sample"], ev)
        row = dict(filename="ieeg/" + os.path.basename(i["stem"]) + ".vhdr", clip_type=i["kind"], data_state="processed" if proc else "as exported (raw)",
                   source_file=f"files/data/{pt}/{i['file']}", source_sha256=i["sha256"], n_samples=i["n"],
                   clip_start_ieeg_org_s=f"{i['t0']:.6f}" if i["kind"] == "ictal" else "n/a",
                   clip_time_axis_s=f"{i['t0']:g}..{i.get('t_end', 0):g}" if proc else "n/a", seizure_number=i["k"] if i["kind"] != "interictal" else "n/a")
        r = szmap.get((pt, i["k"])) if i["kind"] != "interictal" else None
        for a, b in SZ_COLS:
            row[a] = r[b] if r is not None and pd.notna(r[b]) else "n/a"
        scans.append(row)
    wtsv(f"{T}/{sub}/{sub}_scans.tsv", ["filename", "clip_type", "data_state", "seizure_number"] + [a for a, _ in SZ_COLS] +
         ["clip_start_ieeg_org_s", "clip_time_axis_s", "n_samples", "source_file", "source_sha256"], scans)
    wtsv(f"{d}/{sub}_electrodes.tsv", ["name", "x", "y", "z", "size"], [dict(name=c, x="n/a", y="n/a", z="n/a", size="n/a") for c in contacts])
    wjson(f"{d}/{sub}_coordsystem.json", {"iEEGCoordinateSystem": "Other", "iEEGCoordinateUnits": "n/a",
          "iEEGCoordinateSystemDescription": "The release contains no electrode coordinates; electrodes.tsv lists contact names only (from the channel names), coordinates n/a."})
wjson(f"{T}/scans.json", {
    "clip_type": {"Description": "interictal / preictal / ictal (release file type)"},
    "data_state": {"Description": "processed = authors' processed 200 Hz clip (acq-proc); as exported (raw) = authors' IEEG.org export at the recording rate (acq-raw)"},
    "seizure_number": {"Description": "seizure index of the release (sz-<n>); run = n + 1"},
    "seizure_type": {"Description": "ILAE seizure type from the release table (FAS, FIAS, FBTCS, subclinical, unknown)"},
    "seizure_category": {"Description": "release table 'Seizure category'"},
    "eec_s": {"Description": "earliest electrographic change, seconds from the start of the IEEG.org recording (release table)", "Units": "s"},
    "ueo_s": {"Description": "unequivocal electrographic onset, seconds from the start of the IEEG.org recording", "Units": "s"},
    "end_s": {"Description": "seizure end, seconds from the start of the IEEG.org recording", "Units": "s"},
    "seizure_duration_s": {"Description": "release table 'Seizure duration'", "Units": "s"},
    "n_regions": {"Description": "number of brain regions recruited (release table)"}, "total_volume_cm3": {"Description": "release table 'Total Volume (cm^3)'", "Units": "cm^3"},
    "nhs3": {"Description": "National Hospital Seizure Severity Scale score (release table)"}, "log_duration": {"Description": "release table 'Log duration'"},
    "seizure_severity": {"Description": "release table 'Seizure severity'"}, "seizure_severity_nmf": {"Description": "release table 'Seizure severity (NMF)'"},
    "ieeg_org_file": {"Description": "IEEG.org recording name of the release table (e.g. HUP64_phaseII)"},
    "clip_start_ieeg_org_s": {"Description": "ictal clips: time of the first sample, seconds from the start of the IEEG.org recording (release CSV index)", "Units": "s"},
    "clip_time_axis_s": {"Description": "processed clips: first..last value of the release CSV time column (seconds; preictal clips end at 0 = seizure onset)"},
    "n_samples": {"Description": "samples per channel"}, "source_file": {"Description": "release file in sourcedata/pennsieve-326-v1"},
    "source_sha256": {"Description": "SHA-256 of the release file"}})
wjson(f"{T}/channels.json", {"type": {"Description": "MISC: the release does not state per channel whether a contact is subdural (ECoG) or depth (SEEG)"},
      "units": {"Description": "Not stated in the release (n/a). Values are written exactly as released (float32); amplitude range consistent with microvolts."}})
# participants (+ ds004100 overlap)
ds = {}
try:
    txt = urllib.request.urlopen("https://s3.amazonaws.com/openneuro.org/ds004100/participants.tsv", timeout=60).read().decode()
    open(f"{W}/ds004100_participants.tsv", "w").write(txt)
    for r in pd.read_csv(io.StringIO(txt), sep="\t", dtype=str).to_dict("records"):
        ds[r["participant_id"].strip()] = r
except Exception as e:
    print("ds004100 participants fetch failed", e)
parts = []
for pt in sorted(by_pt):
    L = by_pt[pt]; r = ds.get("sub-" + pt)
    parts.append(dict(participant_id="sub-" + pt, n_interictal=sum(i["kind"] == "interictal" for i in L), n_preictal=sum(i["kind"] == "preictal" for i in L),
                      n_ictal=sum(i["kind"] == "ictal" for i in L), in_ds004100="yes" if r else "no",
                      ds004100_age=r.get("age") if r else "n/a", ds004100_sex=r.get("sex") if r else "n/a", ds004100_implant=r.get("implant") if r else "n/a",
                      ds004100_therapy=r.get("therapy") if r else "n/a", ds004100_engel=r.get("engel") if r else "n/a"))
wtsv(f"{T}/participants.tsv", list(parts[0].keys()), parts)
wjson(f"{T}/participants.json", {"n_interictal": {"Description": "interictal clips in this dataset"}, "n_preictal": {"Description": "preictal clips"},
      "n_ictal": {"Description": "ictal clips"}, "in_ds004100": {"Description": "same HUP id is a participant of OpenNeuro ds004100 (NEMAR on004100)"},
      "ds004100_age": {"Description": "age from ds004100 participants.tsv (not part of the Pennsieve 326 release)"},
      "ds004100_sex": {"Description": "sex from ds004100 participants.tsv"}, "ds004100_implant": {"Description": "implant type (ECOG/SEEG) from ds004100 participants.tsv"},
      "ds004100_therapy": {"Description": "therapy from ds004100 participants.tsv"}, "ds004100_engel": {"Description": "Engel class from ds004100 participants.tsv"}})
# sourcedata
SD = f"{T}/sourcedata/pennsieve-326-v1"; skipped = []
for dp, dsd, fs in os.walk(S):
    for fn in fs:
        src = os.path.join(dp, fn); rel = os.path.relpath(src, S); dst = f"{SD}/{rel}"
        if fn == ".DS_Store" or rel == "files/data/metadata.":
            skipped.append(rel); continue
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if fn.endswith(".csv") and "/data/HUP" in src:
            os.link(src, dst)
        else:
            shutil.copy2(src, dst)
for f in ("pennsieve_326_v1_listing.tsv", "pennsieve_326_v1_fetch.tsv"):
    shutil.copy2(f"{W}/sourcedata_dl/{f}", f"{SD}/{f}")
shutil.copy2(f"{W}/ds004100_participants.tsv", f"{SD}/../ds004100_participants_for_overlap.tsv") if ds else None
# xlsx docProps dates -> day 01
xp = f"{SD}/files/data/seizure_metadata_with_severity.xlsx"; orig = hashlib.sha256(open(xp, "rb").read()).hexdigest()
zin = zipfile.ZipFile(xp); buf = io.BytesIO(); zout = zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED)
for it in zin.infolist():
    data = zin.read(it.filename)
    if it.filename == "docProps/core.xml":
        data = re.sub(rb"(<dcterms:(?:created|modified)[^>]*>\d{4}-\d\d-)\d\d(T[0-9:]+Z?)", rb"\g<1>01T00:00:00Z", data)
    zout.writestr(it, data)
zout.close(); zin.close(); open(xp, "wb").write(buf.getvalue())
chk = pd.read_excel(xp); assert chk.equals(pd.read_excel(f"{D}/seizure_metadata_with_severity.xlsx"))
with open(f"{SD}/nemar_changes.tsv", "w") as f:
    f.write("file\tchange\toriginal_sha256\tnew_sha256\n")
    f.write(f"files/data/seizure_metadata_with_severity.xlsx\tdocProps created/modified dates: day set to 01, time 00:00:00; cell contents unchanged\t{orig}\t{hashlib.sha256(open(xp, 'rb').read()).hexdigest()}\n")
    for s in skipped:
        f.write(f"{s}\tnot copied ({'macOS .DS_Store' if s.endswith('.DS_Store') else 'byte-identical duplicate of seizure_metadata_with_severity.xlsx (sha256 2b267188...)'})\tn/a\tn/a\n")
open(f"{T}/.bidsignore", "w").write("sourcedata/\n")
json.dump([{k: v for k, v in i.items() if k != "names"} for i in infos], open(f"{W}/convert_report.json", "w"), indent=0)
# summary numbers
cnt = collections.Counter(i["kind"] for i in infos)
hours = {k: sum(i["n"] / i["sf"] for i in infos if i["kind"] == k) / 3600 for k in cnt}
sfs = collections.Counter(f"{i['sf']:g}" for i in infos if i["kind"] == "ictal")
gaps = sum(i["n_gaps"] for i in infos); nan = sum(i["nan"] for i in infos)
pts_xlsx = sorted(set(SZ["Patient"])); missing_pts = sorted(set(pts_xlsx) - set(by_pt))
sz_files = {(i["patient"], i["k"]) for i in infos if i["kind"] == "ictal"}
missing_sz = sorted(f"{p}/sz-{k}" for (p, k) in szmap if (p, k) not in sz_files)
overl = [p for p in sorted(by_pt) if "sub-" + p in ds]
stats = dict(files=len(infos), counts=dict(cnt), hours=hours, ictal_sf=dict(sfs), gaps=gaps, nan=nan, rt_bad=len(bad),
             patients=len(by_pt), xlsx_patients=len(pts_xlsx), missing_patients=missing_pts, missing_seizure_clips=missing_sz,
             ds004100_overlap=overl, ds004100_n=len(ds))
json.dump(stats, open(f"{W}/build_stats.json", "w"), indent=1)
print(json.dumps(stats))
tot_h = sum(hours.values())
wjson(f"{T}/dataset_description.json", {
    "Name": "Seizure severity score dataset (Pattnaik et al. 2023): processed interictal/preictal and exported ictal iEEG clips, 53 HUP patients",
    "BIDSVersion": "1.10.0", "DatasetType": "derivative", "License": "ODC-By-1.0", "Authors": ["Akash Pattnaik", "Brian Litt"],
    "HowToAcknowledge": "Cite the dataset (Pattnaik A, Litt B. Seizure severity score. Pennsieve Discover, doi:10.26275/gc2e-qd0w) and Pattnaik AR, Ghosn NJ, Ong IZ, et al. The seizure severity score: a quantitative tool for comparing seizures and their response to therapy. J Neural Eng 2023;20(4):046026, doi:10.1088/1741-2552/aceca1.",
    "Funding": ["N G: NSF graduate research fellowship.", "A R: NIH Grant T32NS09100607.", "E.C.: NINDS Grants R25NS065745, K23NS12140101A1, and the Burroughs Wellcome Fund.",
                "K A D: NINDS Grants R01NS116504, R01NS125137, the Pennsylvania Tobacco Fund, and the Thornton Foundation.",
                "N S: American Epilepsy Society Grant 953257 and NINDS Grants R01NS116504 and R01NS125137.",
                "B L: NINDS Grants DP1NS122038, R01NS125137, the Pennsylvania Tobacco Fund, Johnathan Rothberg, Neil and Barbara Smit, and the Mirowski Family Foundation."],
    "EthicsApprovals": ["Data collection for research received prior approval by the HUP institutional review board and informed consent was obtained from each subject (Pattnaik et al. 2023, section 2.1)."],
    "ReferencesAndLinks": ["https://doi.org/10.26275/gc2e-qd0w", "https://discover.pennsieve.io/datasets/326/version/1", "https://doi.org/10.1088/1741-2552/aceca1",
                           "https://github.com/penn-cnt/Pattnaik-seizure-severity", "https://openneuro.org/datasets/ds004100"],
    "Keywords": ["epilepsy", "intracranial EEG", "seizure severity", "seizure", "SEEG", "ECoG"],
    "GeneratedBy": [{"Name": "Pattnaik et al. 2023 preprocessing (data authors)", "CodeURL": "https://github.com/penn-cnt/Pattnaik-seizure-severity",
                     "Description": "Paper 2.2: interictal (awake, >72 h after implant, away from seizures) and 60-s preictal clips: 60 Hz IIR notch (Q=30), 1-120 Hz 3rd-order Butterworth (forward-backward), common average reference, polyphase resampling to 200 Hz, 0.5-80 Hz 3rd-order Butterworth; white-matter/outside-brain/noisy SEEG contacts excluded. Ictal clips: IEEG.org exports at the recording rate."},
                    {"Name": "NEMAR repackaging (harness/b3w13_convert_severity.py)", "Description": "CSV -> BrainVision IEEE float32 (values = float32 of the CSV values), sidecars, events and scans from the release seizure table; xlsx docProps day set to 01."}],
    "SourceDatasets": [{"DOI": "doi:10.26275/gc2e-qd0w", "URL": "https://discover.pennsieve.io/datasets/326/version/1", "Version": "1"}]})
readme_rel = open(f"{S}/readme.md").read().strip()
readme = f"""# Seizure severity score dataset (Pattnaik et al. 2023): HUP iEEG clips (derivative dataset, mixed processing)

## Overview
NEMAR redistribution of Pennsieve Discover dataset 326, version 1 ("Seizure severity score", doi:10.26275/gc2e-qd0w;
Akash Pattnaik and Brian Litt, Penn CNT, The University of Pennsylvania; published 2023-07). Data for Pattnaik AR et al.,
"The seizure severity score: a quantitative tool for comparing seizures and their response to therapy", J Neural Eng
2023;20(4):046026 (doi:10.1088/1741-2552/aceca1). Code: https://github.com/penn-cnt/Pattnaik-seizure-severity.

**This dataset mixes PROCESSED and as-exported data; it is labelled as a derivative dataset as a whole.**
- `acq-proc` (task-interictal, task-preictal): the authors' **processed** clips, 60 s at 200 Hz: 60 Hz notch,
  1-120 Hz Butterworth, common average reference, polyphase resampling to 200 Hz, 0.5-80 Hz Butterworth (paper 2.2).
  These are NOT raw data.
- `acq-raw` (task-ictal): the authors' ictal clips exported from IEEG.org at the recording sampling rate
  (release file name `raw_signal_elec-all_period-ictal_sz-<n>.csv`), referential channels (`EEG <contact>-Ref`).
  Neither the release nor the paper describes processing of these clips; they are as exported by the authors.

## Contents
- {len(by_pt)} patients (sub-HUP###, the HUP research numbers used by the authors and by IEEG.org), {len(infos)} clips,
  {tot_h:.2f} h in total: interictal {cnt.get('interictal', 0)} ({hours.get('interictal', 0):.2f} h), preictal
  {cnt.get('preictal', 0)} ({hours.get('preictal', 0):.2f} h), ictal {cnt.get('ictal', 0)} ({hours.get('ictal', 0):.2f} h).
  Ictal sampling rates (from the CSV time index): {dict(sfs)}.
- Run numbers = release index + 1 (interictal_eeg_<k> -> run k+1; sz-<n> -> run n+1, the same run number for the preictal and
  ictal clip of a seizure).
- `sub-*/sub-*_scans.tsv`: per clip the release seizure table (type, category, EEC/UEO/end in seconds from the start of the
  IEEG.org recording, duration, number of regions, volume, NHS3, severity scores, IEEG.org recording name), the first
  sample time of each ictal clip in the IEEG.org recording, the source file and its SHA-256.
- Ictal `_events.tsv` and BrainVision markers: seizure_EEC, seizure_UEO, seizure_end (from the release table).
- Interictal clips: 20 per patient; the paper describes 30-s interictal epochs, the released files are 60 s.
- The release seizure table lists {len(pts_xlsx)} patients and {len(SZ)} seizures; {len(missing_pts)} patient(s) without data folder
  ({', '.join(missing_pts) or 'none'}) and {len(missing_sz)} seizure(s) without an ictal clip ({', '.join(missing_sz) or 'none'}).
- electrodes.tsv lists contact names only (no coordinates in the release); channel types are MISC because the release does
  not state ECoG vs SEEG per channel (participants.tsv gives the implant type from ds004100 where available).
- `sourcedata/pennsieve-326-v1/`: all release CSVs (unchanged), the seizure table (xlsx), Pennsieve readme, manifest,
  changelog, banner, metadata records and file listing. Not copied: two .DS_Store files and `files/data/metadata.`
  (byte-identical copy of the xlsx).

## Units
The release does not state the signal units (channels.tsv: n/a). Values are written exactly as released (float32 of the CSV
values; every value checked); the amplitude range is consistent with microvolts (BrainVision default).

## Patient overlap with other public datasets
- OpenNeuro ds004100 / NEMAR on004100 (HUP iEEG epilepsy dataset, raw interictal and ictal EDF from IEEG.org, CC0):
  {len(overl)} of the {len(by_pt)} patients here have the same HUP id there ({', '.join(overl)}). The ictal clips of both
  datasets come from the same IEEG.org recordings, so some seizures are likely present in both (not compared sample by
  sample). What this dataset adds: the authors' processed interictal/preictal clips, the per-seizure severity table and
  patients not in ds004100. participants.tsv flags `in_ds004100` and copies age/sex/implant/therapy/Engel from ds004100.
- NEMAR nm000438 (PennEPI): its releases do not state their HUP/IEEG.org id except PennEPI00049 = HUP173, which is not in
  this dataset; overlap otherwise undetermined (same centre).
- NEMAR nm000407 (normative sleep/wake atlas) uses Penn RID codes without a HUP mapping; overlap undetermined.
- Pennsieve 179 (HUP Interictal iEEG Atlas, separate NEMAR dataset) numbers its patients 1-60 without HUP ids; overlap
  undetermined.

## Privacy
Subjects are identified by HUP research numbers (public IEEG.org/ds004100 identifiers). No names, record numbers or recording
dates are present: CSV time stamps are seconds from the start of each IEEG.org recording. The only dates (xlsx document
properties) keep year and month with day 01. The hospital can link HUP numbers to patients (key-status retained).

## Ethics
"Data collection for research received prior approval by the HUP institutional review board and informed consent was obtained
from each subject." (Pattnaik et al. 2023, section 2.1)

## Licence
ODC-By-1.0 (Pennsieve licence field: "Open Data Commons Attribution"). Attribution: cite the dataset DOI and the paper.

## Release readme (verbatim)
{readme_rel}
"""
open(f"{T}/README.md", "w").write(readme)
open(f"{T}/CHANGES", "w").write("1.0.0 2026-10-01\n  - NEMAR redistribution of Pennsieve Discover dataset 326 v1 (doi:10.26275/gc2e-qd0w) as a BIDS derivative dataset.\n")
if bad:
    print("ROUNDTRIP FAILED", [b["file"] for b in bad[:10]]); sys.exit(2)
open(f"{W}/RT_OK", "w").write(f"{len(infos)} clips exact float32\n")
print("DONE")
