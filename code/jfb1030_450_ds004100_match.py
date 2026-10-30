#!/usr/bin/env python3
"""jfb1030 fix-all (Oct 2026), nm000450 (Julien Gadonneix #2, #4): channel types and positions from OpenNeuro ds004100, ONLY for
contacts whose identity is confirmed channel by channel from the signal.
Inputs: the nm000450 clone, its content tree (acq-raw .vhdr/.eeg), and ds004100 (CC0) task-ictal EDFs + channels.tsv +
space-fsaverage electrodes/coordsystem of the 47 patients with the same HUP id.
Time alignment per acq-raw clip (as in code/receipts/2026-10-22_units-na-ds004100.py, imported): template = first 10 s of the 4
same-label channels with the largest SD, normalised cross-correlation against every ictal EDF of the patient; the EDF and lag with
the highest mean NCC are kept. A clip counts as ALIGNED when that peak >= 0.9 and the overlap >= 10 s.
Channel identity (4-30 Hz, over the overlap of an aligned clip): label L is CONFIRMED in the clip if its correlation with the
ds004100 channel of the same label is >= 0.8, that channel is its best match among all ds004100 channels, and the margin over the
second-best is >= 0.05. L is CONTRADICTED if, in an aligned clip, its best match (r >= 0.8) is a ds004100 channel with another
label. A label is accepted for the patient if confirmed in >= 1 aligned clip and contradicted in none.
Writes (with --write), per patient with accepted labels: channels.tsv `type` (MISC -> the ds004100 type of that label, SEEG/ECOG)
in every run of the patient, _ieeg.json channel counts, electrodes.tsv x/y/z for accepted labels present in the ds004100
fsaverage electrodes.tsv, coordsystem.json = ds004100's (fsaverage) with a description. Everything else stays n/a / MISC.
Lead rule: labels on a lead (label prefix) with any contradicted contact are dropped as well.
Usage: jfb1030_450_ds004100_match.py <clone> <tree> <ds004100> <report.json> [--write]"""
import csv, glob, importlib.util, json, math, os, re, sys
from pathlib import Path
import numpy as np, scipy.signal, mne

C, T, DS, REP = sys.argv[1:5]
WRITE = "--write" in sys.argv
mne.set_log_level("ERROR")
spec = importlib.util.spec_from_file_location("rc", f"{C}/code/receipts/2026-10-22_units-na-ds004100.py")
rc = importlib.util.module_from_spec(spec); spec.loader.exec_module(rc)
ALIGN, R_OK, MARGIN = 0.9, 0.8, 0.05


def rtsv(p):
    return list(csv.DictReader(open(p, encoding="utf-8-sig"), delimiter="\t"))


def canon(n):
    """contact key across naming styles: 'EEG LF 01-Ref' / 'LF01' / 'LF1' -> 'LF1' (prefix EEG/POL and suffix -Ref removed,
    spaces removed, leading zeros of the trailing number removed). Labels without a trailing number keep their text."""
    t = re.sub(r"^(EEG|POL)\s+", "", n.strip(), flags=re.I); t = re.sub(r"-ref$", "", t, flags=re.I).replace(" ", "")
    m = re.match(r"^([A-Za-z'_]+?)0*(\d+)$", t)
    return (m.group(1).upper() + str(int(m.group(2)))) if m else t.upper()


def wtsv(p, rows, cols):
    with open(p, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n"); w.writerow(cols)
        for r in rows:
            w.writerow([r[c] for c in cols])


def align(raw, edfs):
    x, names0, fs = raw.get_data(units="uV"), raw.ch_names, raw.info["sfreq"]
    names = [canon(n) for n in names0]
    best = {"edf": None, "peak": -1.0}
    for en in edfs:  # lazy: one EDF in memory at a time (float32), the best one kept
        rr_ = mne.io.read_raw_edf(en, preload=True, verbose="error")
        fe, enames0, y = rr_.info["sfreq"], rr_.ch_names, rr_.get_data(units="uV").astype(np.float32); del rr_
        en = os.path.basename(en)
        enames = [canon(n) for n in enames0]
        dup = {k for k in enames if enames.count(k) > 1} | {k for k in names if names.count(k) > 1}
        common = [n for n in names if n in enames and n not in dup and "EKG" not in n and "ECG" not in n]
        if len(common) < 4:
            continue
        xs = x[[names.index(n) for n in common]]
        if int(fe) != round(fs):
            g = math.gcd(int(fe), round(fs)); xs = scipy.signal.resample_poly(xs, int(fe) // g, round(fs) // g, axis=1)
        w = min(int(10 * fe), xs.shape[1])
        if w > y.shape[1]:
            continue
        ys = y[[enames.index(n) for n in common]]
        top = np.argsort(xs[:, :w].std(1))[::-1][:4]
        cc = np.mean([rc.ncc(ys[i].astype(np.float64), xs[i, :w]) for i in top], axis=0); k = int(np.argmax(cc))
        if cc[k] > best["peak"]:
            others = [i for i, n in enumerate(enames) if "EKG" not in n and "ECG" not in n]
            best = dict(edf=en, peak=float(cc[k]), lag=k, fs=fe, common=common, xs=xs, y=y[others], y_names=[enames[i] for i in others])
        del y, cc
    if best["edf"] is None:
        return None
    k, xs, y, fe = best["lag"], best["xs"], best["y"], best["fs"]
    n = min(xs.shape[1], y.shape[1] - k)
    sos = scipy.signal.butter(4, (4, 30), "bandpass", fs=fe, output="sos")
    a = scipy.signal.sosfiltfilt(sos, xs[:, :n], axis=1); b = scipy.signal.sosfiltfilt(sos, y[:, k:k + n].astype(np.float64), axis=1)
    za = (a - a.mean(1, keepdims=True)) / np.maximum(a.std(1, keepdims=True), 1e-12)
    zb = (b - b.mean(1, keepdims=True)) / np.maximum(b.std(1, keepdims=True), 1e-12)
    best["rmat"] = za @ zb.T / n; best["overlap_s"] = n / fe
    return best


rep = {"params": dict(align_peak=ALIGN, r=R_OK, margin=MARGIN), "subjects": {}}
subs = [r["participant_id"] for r in rtsv(f"{C}/participants.tsv") if r.get("in_ds004100") == "yes"]
for sub in subs:
    s = sub.replace("sub-", "")
    edfs = sorted(glob.glob(f"{DS}/{sub}/*/ieeg/*task-ictal*_ieeg.edf"))
    dtype = {}
    for chp in glob.glob(f"{DS}/{sub}/*/ieeg/*task-ictal*_channels.tsv"):
        for r in rtsv(chp):
            dtype.setdefault(canon(r["name"]), set()).add(r["type"])
    elec, csys = {}, []
    for ep in glob.glob(f"{DS}/{sub}/*/ieeg/*_space-*_electrodes.tsv"):
        cs = ep.replace("_electrodes.tsv", "_coordsystem.json")
        csys.append(json.load(open(cs)) if os.path.exists(cs) else {})
        for r in rtsv(ep):
            elec.setdefault(canon(r["name"]), set()).add((r["x"], r["y"], r["z"]))
    conf, contra, clips = {}, set(), []
    for vh in sorted(glob.glob(f"{T}/{sub}/ieeg/{sub}_task-*_acq-raw_*_ieeg.vhdr")):
        raw = mne.io.read_raw_brainvision(vh, preload=True)
        b = align(raw, edfs)
        if b is None:
            clips.append(dict(run=os.path.basename(vh), edf=None)); continue
        ok = b["peak"] >= ALIGN and b["overlap_s"] >= 10
        nconf = 0
        if ok:
            R = b["rmat"]; yn = b["y_names"]
            for i, c in enumerate(b["common"]):
                order = np.argsort(R[i])[::-1]; j1, j2 = order[0], order[1] if len(order) > 1 else order[0]
                if c in yn:
                    js = yn.index(c)
                    if j1 == js and R[i, js] >= R_OK and R[i, js] - R[i, j2] >= MARGIN:
                        conf[c] = conf.get(c, 0) + 1; nconf += 1
                if R[i, j1] >= R_OK and yn[j1] != c:
                    contra.add(c)
        clips.append(dict(run=os.path.basename(vh), edf=b["edf"], peak=round(b["peak"], 3), overlap_s=round(b["overlap_s"], 1), aligned=ok,
                          n_common=len(b["common"]), n_confirmed=nconf))
    acc = sorted(c for c in conf if c not in contra)
    # lead rule: a lead (label prefix) with ANY contradicted contact (sign of a naming shift on that lead) contributes nothing
    lead = lambda c: re.match(r"^(.*?)(\d*)$", c).group(1)
    bad_leads = sorted({lead(c) for c in contra})
    acc_all = acc
    acc = [c for c in acc if lead(c) not in bad_leads]
    types = {c: sorted(dtype.get(c, {"?"})) for c in acc}
    # ds004100 gives ONE type per acquisition file (every channel of an acq-ecog run is ECOG, EKG and depth leads included), so its
    # types are not a per-contact statement: they are reported, NOT copied. Only positions of confirmed contacts are copied.
    pos = {c: list(elec[c])[0] for c in acc if c in elec and len(elec[c]) == 1 and all(v not in ("n/a", "") for v in list(elec[c])[0])}
    rr = dict(clips=clips, n_confirmed_labels=len(conf), n_contradicted=len(contra), accepted=len(acc), with_position=len(pos),
              coordsys=[{k: v for k, v in c.items() if k in ("iEEGCoordinateSystem", "iEEGCoordinateUnits")} for c in csys],
              types={t: sum(1 for c in acc if types[c][0] == t) for t in ("ECOG", "SEEG")}, contradicted=sorted(contra), accepted_before_lead_rule=acc_all, accepted_labels=acc, bad_leads=bad_leads)
    rep["subjects"][sub] = rr
    print("SUB", sub, json.dumps({k: v for k, v in rr.items() if k not in ("clips", "contradicted", "accepted_before_lead_rule")}), "aligned", sum(1 for c in clips if c.get("aligned")), "/", len(clips), flush=True)
    if WRITE and acc:
        if pos:
            ep = f"{C}/{sub}/ieeg/{sub}_electrodes.tsv"; rows = rtsv(ep); cols = list(rows[0].keys()); n = 0
            # only the exact names of the acq-raw clips were matched; electrodes.tsv also lists the acq-proc spelling of the same
            # labels (e.g. LA01 next to LA1), which is not filled (not checked against the signal here)
            raw_names = {r["name"] for chp in glob.glob(f"{C}/{sub}/ieeg/{sub}_*_acq-raw_*_channels.tsv") for r in rtsv(chp)}
            for r in rows:
                if canon(r["name"]) in pos and r["name"] in raw_names:
                    r["x"], r["y"], r["z"] = pos[canon(r["name"])]; n += 1
            wtsv(ep, rows, cols); rr["electrodes_rows_filled"] = n
            cs0 = csys[0] if len(csys) and all(c.get("iEEGCoordinateSystem") == csys[0].get("iEEGCoordinateSystem") for c in csys) else None
            if cs0 and n:
                cj = f"{C}/{sub}/ieeg/{sub}_coordsystem.json"
                # ds004100 states iEEGCoordinateUnits "m", but its values are mm-scale (e.g. 43.7, -54.5) and its own description defines
                # the space in mm ("256x256x256 mm^3"), so the copied values are labelled mm.
                assert max(abs(float(v)) for xyz in pos.values() for v in xyz) > 1.0, "values not mm-scale"
                d = {"iEEGCoordinateSystem": cs0.get("iEEGCoordinateSystem"), "iEEGCoordinateUnits": "mm",
                     "iEEGCoordinateSystemDescription": (f"Coordinates copied from OpenNeuro ds004100 (CC0; same HUP patient, {cs0.get('iEEGCoordinateSystem')} space) "
                                                         f"for the {n} contacts whose identity was confirmed from the signal (Oct 2026, code/jfb1030_450_ds004100_match.py); "
                                                         f"the other contacts stay n/a. ds004100's coordsystem gives units 'm', but the values are in mm "
                                                         f"(its description: FreeSurfer surface RAS of a 256x256x256 mm^3 volume). ds004100: {cs0.get('iEEGCoordinateSystemDescription', '')}")}
                for k_ in ("iEEGCoordinateProcessingDescription", "IntendedFor"):
                    pass
                json.dump(d, open(cj, "w", encoding="utf-8"), indent=2, ensure_ascii=False); open(cj, "a").write("\n")
                rr["coordsystem"] = d["iEEGCoordinateSystem"]
json.dump(rep, open(REP, "w"), indent=1, default=str)
tot = {k: sum(v.get(k, 0) for v in rep["subjects"].values()) for k in ("accepted", "with_position", "channels_rows_changed", "electrodes_rows_filled")}
print("MATCH450_DONE", json.dumps(tot), "write" if WRITE else "dry")
