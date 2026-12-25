# Seizure severity score dataset (Pattnaik et al. 2023): HUP iEEG clips (derivative dataset, mixed processing)

The original source files (sourcedata/) are not part of this NEMAR copy: they were removed on 2026-12-25. Statements below about sourcedata/ describe earlier versions.

## Overview
NEMAR redistribution of Pennsieve Discover dataset 326, version 1 ("Seizure severity score", doi:10.26275/gc2e-qd0w;
Akash Pattnaik and Brian Litt, Penn CNT, The University of Pennsylvania; published 2023-07). Data for Pattnaik AR et al.,
"The seizure severity score: a quantitative tool for comparing seizures and their response to therapy", J Neural Eng
2023;20(4):046026 (doi:10.1088/1741-2552/aceca1). Code: https://github.com/penn-cnt/Pattnaik-seizure-severity.

**All clips were PROCESSED by the authors, at two levels; the dataset is labelled as a derivative dataset.**
- `acq-proc` (task-interictal, task-preictal): the authors' **processed** clips, 60 s at 200 Hz: 60 Hz notch,
  1-120 Hz Butterworth, common average reference, polyphase resampling to 200 Hz, 0.5-80 Hz Butterworth (paper 2.2).
  These are NOT raw data.
- `acq-raw` (task-ictal): the authors' ictal clips at the recording sampling rate (release file name
  `raw_signal_elec-all_period-ictal_sz-<n>.csv`; channel names `EEG <contact>-Ref` as in IEEG.org). Also PROCESSED:
  60 Hz notch (second-order IIR, quality factor 30) and 1-120 Hz third-order Butterworth, both forward-backward, then
  common average reference; not resampled (paper 2.2: "in all recordings"; authors' code `code/01-get_ictal_clips.py`
  at commit `ba9be01`, lines 19-20, 32-34 and 100-112, where `raw_signal` names this filtered output). That script saves
  `raw_signal_period-ictal_sz-<n>.pkl`, not these CSVs, but all 253 clips follow its time axis (sample count and first
  sample time) and show its common average reference and the attenuation below 1 Hz and above 120 Hz; the 60 Hz dip is
  at least 6 dB in 251 clips and 5.1 and 4.9 dB in HUP075 run-01 and HUP083 run-12, so channels.tsv gives `low_cutoff` 1
  and `high_cutoff` 120 but no `notch`. Receipt: `code/receipts/2026-10-22_acq-raw-processing.md`.

## Contents
- 53 patients (sub-HUP###, the HUP research numbers used by the authors and by IEEG.org), 1566 clips,
  27.68 h in total: interictal 1060 (17.67 h), preictal
  253 (4.22 h), ictal 253 (5.80 h).
  Ictal sampling rates (from the CSV time index): {'511.993': 6, '511.991': 22, '511.992': 17, '511.977': 4, '511.975': 3, '511.976': 3, '511.986': 5, '511.974': 2, '511.973': 1, '511.989': 17, '511.988': 4, '511.999': 2, '511.985': 7, '511.987': 8, '511.99': 16, '511.983': 8, '511.984': 5, '511.995': 6, '511.996': 2, '511.997': 4, '499.99': 6, '499.989': 6, '499.993': 2, '499.988': 5, '499.992': 2, '499.991': 5, '499.996': 1, '499.995': 3, '499.982': 1, '499.974': 2, '499.975': 1, '499.976': 1, '499.973': 1, '499.978': 1, '499.977': 1, '499.979': 1, '499.986': 1, '499.985': 1, '499.981': 1, '499.998': 1, '499.994': 2, '1023.98': 11, '1023.99': 33, '511.994': 5, '1024': 4, '511.979': 3, '511.981': 1, '511.98': 4, '511.971': 1, '511.982': 3, '511.978': 1}.
- Run numbers = release index + 1 (interictal_eeg_<k> -> run k+1; sz-<n> -> run n+1, the same run number for the preictal and
  ictal clip of a seizure).
- `sub-*/sub-*_scans.tsv`: per clip the release seizure table (type, category, EEC/UEO/end in seconds from the start of the
  IEEG.org recording, duration, number of regions, volume, NHS3, severity scores, IEEG.org recording name), the first
  sample time of each ictal clip in the IEEG.org recording, the source file and its SHA-256.
- Ictal `_events.tsv` and BrainVision markers: seizure_EEC, seizure_UEO, seizure_end (from the release table).
- Interictal clips: 20 per patient; the paper describes 30-s interictal epochs, the released files are 60 s.
- The release seizure table lists 54 patients and 256 seizures; 1 patient(s) without data folder
  (HUP125) and 3 seizure(s) without an ictal clip (HUP125/sz-0, HUP125/sz-1, HUP125/sz-2).
- electrodes.tsv lists contact names only (no coordinates in the release); channel types are MISC because the release does
  not state ECoG vs SEEG per channel (participants.tsv gives the implant type from ds004100 where available).
- `sourcedata/pennsieve-326-v1/`: all release CSVs (unchanged), the seizure table (xlsx), Pennsieve readme, manifest,
  changelog, banner, metadata records and file listing. Not copied: two .DS_Store files and `files/data/metadata.`
  (byte-identical copy of the xlsx).

## Units
No source states the signal units of these clips (Pennsieve readme and manifest, Pattnaik et al. 2023, the authors' code),
so `units` is `n/a` in every channels.tsv. Values are written exactly as released (float32 of the CSV values; every value
checked). To read them: the .vhdr channel entries have resolution 1 and no unit, so MNE `read_raw_brainvision` applies the
BrainVision default µV and `get_data()` returns the released numbers × 1e-6; their unit is not stated.

Supporting evidence for the `acq-raw` clips, not a unit statement: OpenNeuro ds004100 v1.1.3 holds EDF exports (physical
dimension uV) of the same IEEG.org recordings. Of the 253 `acq-raw` clips, 49 have no ds004100 ictal counterpart (HUP068,
HUP073, HUP078, HUP083, HUP132, HUP191). 40 align in time with a ds004100 ictal EDF (median same-label correlation >= 0.8 at
4-30 Hz), and there the clip values are 0.62-0.85 times the EDF values (median 0.75). The clips are common-average
referenced (see Overview), while the ds004100 sidecars state no re-reference or software filter; at 4-30 Hz the clips'
notch and band-pass change amplitudes by less than 0.01 dB (`code/receipts/2026-10-22_acq-raw-processing.md`), so this
slope compares differently referenced signals. The other 164 do not match label by label; in 50 of them some channels
correlate best (r >= 0.8) with a differently labelled ds004100 channel (HUP064: LG 53, 55, 60 and 61 here with LG 50, 52,
57 and 58 there), so the two exports disagree on some contact labels and which one is right is not known. The `acq-proc`
clips (filtered, re-referenced and resampled by the authors) were not compared. Receipt:
`code/receipts/2026-10-22_units-na-ds004100.md`.

## Patient overlap with other public datasets
- OpenNeuro ds004100 / NEMAR on004100 (HUP iEEG epilepsy dataset, raw interictal and ictal EDF from IEEG.org, CC0):
  48 of the 53 patients here have the same HUP id there (HUP064, HUP065, HUP070, HUP074, HUP075, HUP080, HUP086, HUP087, HUP088, HUP089, HUP094, HUP105, HUP106, HUP107, HUP111, HUP112, HUP114, HUP116, HUP123, HUP126, HUP130, HUP132, HUP133, HUP134, HUP135, HUP138, HUP139, HUP140, HUP142, HUP144, HUP146, HUP148, HUP150, HUP151, HUP157, HUP158, HUP162, HUP163, HUP164, HUP166, HUP171, HUP172, HUP177, HUP181, HUP185, HUP187, HUP188, HUP190). The ictal clips of both
  datasets come from the same IEEG.org recordings, so some seizures are present in both (see 'Units' for the clip-by-clip
  comparison). What this dataset adds: the authors' processed interictal/preictal clips, the per-seizure severity table and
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

## Notes from an external review (Oct 2026)

- **Converter.** The conversion code is now in `code/` (`b3w13_convert_severity.py` + `b3w13_common.py`).
- **Channel types.** Every channel is `MISC`: the release does not type its channels. OpenNeuro ds004100 (same HUP
  patients, same group) types the contacts of most of these patients (`SEEG`/`ECOG`) and has electrode positions for
  them (an external review counts 47 of the 53 participants, matched by HUP id). Checked channel by channel in Oct 2026
  (code/jfb1030_450_ds004100_match.py, report code/jfb1030_450_ds004100_match_report.json), against the ds004100 task-ictal
  EDFs of the 48 shared patients:
  - each `acq-raw` clip was aligned in time to a ds004100 ictal EDF; only clips with a mean normalised cross-correlation >= 0.9
    over >= 10 s count (5 of the 209 `acq-raw` clips of these patients, one each in HUP074, HUP089, HUP123, HUP151, HUP188);
  - in those clips, a contact label is confirmed when its 4-30 Hz correlation with the ds004100 channel of the same label is
    >= 0.8, that channel is its best match among all ds004100 channels, and the margin over the second-best is >= 0.05; a lead
    with any contact whose best match carries another label (a naming shift) is excluded entirely;
  - **positions** of the confirmed contacts are copied from the ds004100 fsaverage electrodes.tsv into electrodes.tsv: 74
    contacts (HUP123 28, HUP151 12, HUP188 34), coordsystem.json `fsaverage`, units mm (ds004100's coordsystem says `m`, but its
    values and its own description, a 256x256x256 mm^3 volume, are mm). Only rows spelled as in the `acq-raw` clips are filled;
    the `acq-proc` spellings of the same labels (e.g. `LA01` next to `LA1`) and the HUP074/HUP089 rows (their raw clips use
    `EEG AD 01-Ref` spellings, which have no row) stay n/a. Every other contact stays n/a.
  - **types are not copied**: ds004100 gives one type per acquisition file (every channel of an `acq-ecog` run is ECOG,
    including EKG and depth leads such as HUP123 DNET/RDH*), so it is not a per-contact statement. Channels stay `MISC`;
    participants.tsv `ds004100_implant` gives the implant type.
- **Mangled channel names of HUP112 (`acq-proc`).** The release CSV headers of HUP112's processed clips carry names such
  as `LAF14`, `LAF14.1`, ... `LAF14.4`, `RAF01.1`, ...: the authors' export wrote one contact name per electrode with
  numeric suffixes (pandas-style de-duplication) instead of the contact names. They are kept as released and do not match
  contact names; do not use them for localisation.
- **Same recordings in the IEEG Portal copy.** 28 of the 53 participants are in the private NEMAR copy of the IEEG Portal
  Penn/HUP cohort (nm000573, same HUP id: HUP064, 065, 068, 070, 073-075, 078, 080, 083, 086-089, 094, 106, 111, 112,
  116, 123, 126, 132-134, 139, 140, 148, 181). The `acq-raw` ictal clips are excerpts of those IEEG.org recordings (the
  release seizure table gives each clip's IEEG.org recording and time; an external review located 113 ictal clips of 27
  of these participants at their stated portal times). Count these seizures once across the two datasets.

## Release readme (verbatim)
### Objective
Epilepsy is a neurological disorder characterized by recurrent seizures which vary widely in severity, from clinically silent to prolonged convulsions. Measuring severity is crucial for guiding therapy, particularly when complete control is not possible. Seizure diaries, the current standard for guiding therapy, are insensitive to the duration of events or the propagation of seizure activity across the brain. We present a quantitative seizure severity score that incorporates EEG and clinical data and demonstrate how it can guide epilepsy therapies.

### Approach
We collected intracranial EEG and clinical semiology data from 54 epilepsy patients who had 256 seizures during invasive, in-hospital presurgical evaluation. We applied an absolute slope algorithm to EEG recordings to identify seizing channels. From this data, we developed a seizure severity score that combines seizure duration, spread, and semiology using non-negative matrix factorization. For validation, we assessed its correlation with independent measures of epilepsy burden: seizure types, epilepsy duration, a pharmacokinetic model of medication load, and response to epilepsy surgery. We investigated the association between the seizure severity score and pre-ictal network features.

### Main results
The seizure severity score augmented clinical classification by objectively delineating seizure duration and spread from recordings in available electrodes. Lower preictal medication loads were associated with higher seizure severity scores (p = 0.018, 97.5% CI = [-1.242, -0.116]) and lower pre-surgical severity was associated with better surgical outcome (p = 0.042). In 85% of patients with multiple seizure types, greater preictal change from baseline was associated with higher severity.

### Significance
We present a quantitative measure of seizure severity that includes EEG and clinical features, validated on gold standard in-patient recordings. We provide a framework for extending our tool’s utility to ambulatory EEG devices, for linking it to seizure semiology measured by wearable sensors, and as a tool to advance data-driven epilepsy care.

### Keywords
epilepsy; seizure spread; intracranial EEG

## RecordingType (18 Oct 2026)

1313 data files were marked `RecordingType` epoched without a usable epoch definition (no `EpochLength`, or `EpochLength` equal to the whole file). Each of them is ONE contiguous excerpt (no segment boundary in the .vmrk, no gap): there is nothing to cut into epochs, `read_raw_bids` refuses epoched files and `read_epochs_bids` failed (missing `EpochLength`, or an epoch dropped for every event that does not start at sample 0). `RecordingType` is now continuous (and `EpochLength` removed where it was present, 0 files); the files read with `read_raw_bids` and every event stays an annotation. The excerpts are still the authors' fixed windows (see above); only the BIDS label changed.

## Ethics, Public-Sharing Scope & Identifier Screen Disposition (2026-11-25)

- **IRB approval and public-sharing scope:** Quoted verbatim from the primary publication, Pattnaik et al. (2023), *Journal of Neural Engineering* 20(4):046026 (https://doi.org/10.1088/1741-2552/aceca1, PMC11250994): "Data collection for research received prior approval by the HUP institutional review board and informed consent was obtained from each subject." The paper's *Data availability statement* explicitly releases this exact dataset publicly on Pennsieve Discover (`https://discover.pennsieve.io/datasets/326`, `doi:10.26275/gc2e-qd0w`) under the Open Data Commons Attribution License (`ODC-By-1.0`).
- **Disposition of the two flagged `image-or-document-file` items on `main`:**
  1. `sourcedata/pennsieve-326-v1/files/data/seizure_metadata_with_severity.xlsx`: All 130 unique strings across the workbook and `docProps/core.xml` were inspected. The table contains only pseudonymous HUP study codes (`HUP064`..`HUP191` / `HUP64_phaseII`..`HUP191_phaseII`), seizure type/category labels (`FBTCS`, `FIAS`, `FAS`, `Subclinical`, `Focal`, `Other`), numeric duration/volume/NHS3/severity scores, and author `Pattnaik, Akash Ranjan` in `docProps/core.xml` (timestamps coarsened to day 01). No direct participant identifiers are present.
  2. `sourcedata/pennsieve-326-v1/banner.jpg`: The Pennsieve Discover dataset cover illustration (contains no participant photo or identifying metadata).
- **No person-level crosswalk or direct identifiers:** No clinical crosswalk, name, date of birth, medical record number, or acquisition date is included anywhere in this repository. The `HUP###` codes are the authors' published pseudonymous identifiers matching Pennsieve Discover 326.
