[![DOI](https://img.shields.io/badge/DOI-10.82901%2Fnemar.nm000450-blue)](https://doi.org/10.82901/nemar.nm000450)

# Seizure severity score: interictal, preictal and ictal intracranial EEG clips from 53 patients with epilepsy (Pattnaik et al., 2023)

This derivative iEEG dataset contains 1494 processed BrainVision clips from 53 patients at the Hospital of the University of Pennsylvania (HUP). It includes interictal, preictal and ictal signals and seizure severity measures.

## Source

Akash Pattnaik and Brian Litt, *Seizure severity score*, Pennsieve Discover dataset 326, version 1 (2023). https://discover.pennsieve.io/datasets/326/version/1 · https://doi.org/10.26275/gc2e-qd0w

The study reports 256 seizures in 54 patients. The Pennsieve signal folders cover 53 patients and 253 seizures. One patient with three seizures has no signal folder. Of 1,566 source signal CSVs, 1,494 are represented here. We excluded 72 interictal clips from 13 patients during quality control. The scans tables give the source CSV checksums and seizure measures. The original CSVs, seizure workbook and cover image remain upstream.

## File layout

Each `sub-*/ieeg/` directory contains BrainVision header, marker and signal files, recording metadata and channel tables. The number of channels per clip ranges from 41 to 169. For example, 68 clips have 79 channels. The processed windows use 200 Hz. Examples of ictal sampling rates are 499.99 Hz, 511.99 Hz and 1023.99 Hz. Use the individual JSON sidecar for the exact rate.

## Clips and processing

Each file is one continuous excerpt. Run numbers equal the source index plus one. Gaps reflect excluded interictal clips. Paired clips share the seizure run number within each participant.

- `task-interictal_acq-proc` covers 988 between-seizure clips, 6 to 20 per participant after exclusions.
- `task-preictal_acq-proc` covers 253 clips preceding seizures.
- `task-ictal_acq-raw` covers 253 seizure clips. The source filename uses “raw” for the recording-rate export. These clips were filtered and re-referenced.

The acquisition rates were 500, 512 and 1,024 Hz. The authors applied a 60 Hz notch, a 1–120 Hz Butterworth filter and common average referencing. Ictal files retain rates near 500, 512 or 1,024 Hz. Both processed 60-second window sets were resampled to 200 Hz and filtered at 0.5–80 Hz. The released interictal windows are twice the 30-second epoch length described in the paper. The acquisition hardware manufacturer is undocumented and recorded as `n/a`. See [processing evidence](code/receipts/2026-10-22_acq-raw-processing.md).

Ictal events use zero-based sample indices. BrainVision marker positions are one-based. The tables include 202 earliest electrographic changes, 214 unequivocal electrographic onsets and 253 seizure ends. For 328 landmarks at the first sample, the source times precede the clip by a fraction of a sample and the markers round to sample zero. Source times in scans tables are relative to the original recording.

## Signal quality

Of the 72 excluded interictal clips, 63 contained only NaNs and nine had no variation in any channel. The 1,494 retained signal files have distinct SHA-256 checksums and total 26.4815 hours. Six recordings contain 24 channels marked bad among 149,302 channel rows overall. These channels have no finite samples or no variation among finite samples. A good status only indicates that the channel passed this check.

The [NeuralReport summary](derivatives/neuralreport/summary.json) records a passing light-tier metadata and timeline check covering all 1,494 retained recordings. View the [dashboard](derivatives/neuralreport/report.html) for the report. This check does not assess clinical suitability.

## Units

The source does not specify physical units. Channel tables use `n/a`. The files contain the CSV values converted to float32 at resolution 1. MNE assumes microvolts for these unitless BrainVision channels and scales the values by 1e-6. That default does not establish the physical units.

## Related data and limitations

The raw HUP iEEG Epilepsy Dataset on OpenNeuro ([ds004100 v1.1.3](https://doi.org/10.18112/openneuro.ds004100.v1.1.3), CC0) shares 48 research labels with this derivative. This conversion uses Pennsieve signal CSVs. It includes no OpenNeuro EDF files. Some ictal segments overlap, so the datasets should not be treated as independent. The [unit comparison](code/receipts/2026-10-22_units-na-ds004100.md) found 40 same-label matches among 253 clips, with amplitude ratios of 0.62–0.85 relative to the differently referenced EDF signals. Some contact labels disagree between exports.

The `ds004100_*` participant columns come from that public dataset. Electrode tables include 74 signal-matched fsaverage positions in millimetres from that dataset across three participants. Other positions are unavailable. Channel types are MISC because the release does not distinguish depth and surface contacts per channel. Some processed labels contain numeric suffixes from duplicate column names and cannot support reliable localization.

## Ethics and privacy

Pattnaik et al. (2023), [section 2.1](https://pmc.ncbi.nlm.nih.gov/articles/PMC11250994/):

> Data collection for research received prior approval by the HUP institutional review board and informed consent was obtained from each subject.

The HUP research codes are pseudonyms. This conversion includes no linkage key.

## Licence and citation

Pennsieve distributes version 1 under the [Open Data Commons Attribution License v1.0](https://opendatacommons.org/licenses/by/1.0/) (ODC-By-1.0). See the [licence notice](LICENSE) and [full SPDX licence text](code/receipts/ODC-By-1.0.md). Cite the dataset above and Pattnaik et al., *The seizure severity score: a quantitative tool for comparing seizures and their response to therapy*, https://doi.org/10.1088/1741-2552/aceca1.
