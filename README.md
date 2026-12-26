# Seizure severity score (Pattnaik et al., 2023)

This derivative iEEG dataset contains 1494 processed BrainVision clips from 53 patients at the Hospital of the University of Pennsylvania (HUP). It includes interictal, preictal and ictal signals and seizure severity measures.

## Source

Akash Pattnaik and Brian Litt, *Seizure severity score*, Pennsieve Discover dataset 326, version 1 (2023). https://discover.pennsieve.io/datasets/326/version/1 · https://doi.org/10.26275/gc2e-qd0w

The release table describes 256 seizures from 54 patients. One patient with three seizures has no signal folder. All 1,494 signal CSVs in the release were converted. The corresponding 253 seizures have paired preictal and ictal clips. The scans tables carry seizure measures and source file checksums. Original CSVs, the workbook, cover image and other source files remain available upstream and are omitted here.

## File layout

Each `sub-*/ieeg/` directory contains BrainVision header, marker and signal files, recording metadata and channel tables. The number of channels per clip ranges from 36 to 169. For example, 68 clips have 79 channels. The processed windows use 200 Hz. Examples of ictal sampling rates are 499.99 Hz, 511.99 Hz and 1023.99 Hz. Use the individual JSON sidecar for the exact rate.

## Clips and processing

Each file is one continuous excerpt. Run numbers start at one and follow the source index plus one. Paired clips share the seizure run number within each participant.

- `task-interictal_acq-proc` covers 1,060 between-seizure clips, 20 per participant.
- `task-preictal_acq-proc` covers 253 clips preceding seizures.
- `task-ictal_acq-raw` covers 253 seizure clips. The source filename uses “raw” for the recording-rate export. These clips were filtered and re-referenced.

The authors applied a 60 Hz notch, a 1–120 Hz Butterworth filter and common average referencing. Ictal files retain rates near 500, 512 or 1,024 Hz. Both processed 60-second window sets were resampled to 200 Hz and filtered at 0.5–80 Hz. The released interictal windows are twice the 30-second epoch length described in the paper. The acquisition hardware manufacturer is undocumented and recorded as `n/a`. See [processing evidence](code/receipts/2026-10-22_acq-raw-processing.md).

Total file duration is 27.68 hours. There are 1,510 distinct signal checksums (26.75 hours counting each once). The 56 repeated files occur within participants in the interictal set. We preserved source runs. All repeated signals belong to the failed clips described below.

Ictal events use zero-based sample indices. BrainVision marker positions are one-based. The tables include 202 earliest electrographic changes, 214 unequivocal electrographic onsets and 253 seizure ends. For 328 landmarks at the first sample, the source times precede the clip by a fraction of a sample and the markers round to sample zero. Source times in scans tables are relative to the original recording.

## Signal quality

**QC failed for 72 interictal clips.** In 63 clips all samples are NaN. Nine more have finite values but no channel varies. Exclude these 72 clips from analysis. The remaining 1,494 clips have distinct signal checksums and total 26.48 hours. Six of them have 24 additional unusable channels. Across all clips, 6,692 of 155,970 channel rows are marked bad because they have no finite samples or no variation among finite samples. A good status only indicates that the channel passed this check.

Recreating the float32 recordings from the source CSVs reproduced all 1,494 deposited checksums. The [QC failure summary](derivatives/neuralreport/report.html) reports the NeuralReport probe results and a separate full-sample check. The failed probe prevented standard dashboard generation.

## Units

The source does not specify physical units. Channel tables use `n/a`. The files contain the CSV values converted to float32 at resolution 1. MNE assumes microvolts for these unitless BrainVision channels and scales the values by 1e-6. That default does not establish the physical units.

## Related data and limitations

OpenNeuro [ds004100](https://openneuro.org/datasets/ds004100) shares 48 research labels. Some ictal segments overlap, so the datasets should not be treated as independent. The [unit comparison](code/receipts/2026-10-22_units-na-ds004100.md) found 40 same-label matches among 253 clips, with amplitude ratios of 0.62–0.85 relative to the differently referenced EDF signals. Some contact labels disagree between exports.

The `ds004100_*` participant columns come from that public dataset. Electrode tables include 74 signal-matched fsaverage positions in millimetres from that dataset across three participants. Other positions are unavailable. Channel types are MISC because the release does not distinguish depth and surface contacts per channel. Some processed labels contain numeric suffixes from duplicate column names and cannot support reliable localization.

## Ethics and privacy

Pattnaik et al. (2023), [section 2.1](https://pmc.ncbi.nlm.nih.gov/articles/PMC11250994/):

> Data collection for research received prior approval by the HUP institutional review board and informed consent was obtained from each subject.

The HUP research codes are pseudonyms. The hospital retains the linkage key.

## Licence and citation

Pennsieve distributes version 1 under the [Open Data Commons Attribution License v1.0](https://opendatacommons.org/licenses/by/1.0/) (ODC-By-1.0). Cite the dataset above and Pattnaik et al., *The seizure severity score: a quantitative tool for comparing seizures and their response to therapy*, https://doi.org/10.1088/1741-2552/aceca1.

## Excluded degenerate recordings

During BIDS curation and signal QC, 72 upstream `task-interictal_acq-proc` segments containing 100% NaN (63 runs) or 100% flatline/zero samples (9 runs) were excluded across `sub-HUP070`, `sub-HUP074`, `sub-HUP075`, `sub-HUP078`, `sub-HUP086`, `sub-HUP087`, `sub-HUP089`, `sub-HUP105`, `sub-HUP132`, `sub-HUP134`, `sub-HUP140`, `sub-HUP144`, and `sub-HUP146`, leaving **1,494** valid SEEG recordings across 53 subjects.
