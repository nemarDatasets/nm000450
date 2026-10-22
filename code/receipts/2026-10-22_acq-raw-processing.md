# acq-raw: documented as processed by the authors (60 Hz notch, 1-120 Hz band-pass, common average reference)

**Claim**: the 253 `acq-raw` clips are not as exported: the authors applied a 60 Hz notch (second-order IIR, Q 30) and a
1-120 Hz third-order Butterworth band-pass, both forward-backward, then a common average reference, without resampling.
`ieeg.json` (`SoftwareFilters`, `iEEGReference`, `TaskDescription`) and `channels.tsv` (`low_cutoff` 1, `high_cutoff` 120,
`reference` common average) of all 253 runs state this; `channels.tsv` has no `notch` column because the 60 Hz test passes
in 251 of 253 runs. The README links this to the ds004100 slope (the clips' filters change 4-30 Hz amplitudes by < 0.01 dB;
the clips are common-average referenced, and the ds004100 sidecars state no re-reference or software filter).

**Source**
- Computed for PR head `b40c04375e5f10f6f67a20e9d075d3d80479ef00` (the text edits above, on top of `ded94914`); no
  data file differs from `origin/main`.
- Authors' code: `penn-cnt/Pattnaik-seizure-severity` commit `ba9be01be604e59e291b64d96fef134017c8f390`,
  `code/01-get_ictal_clips.py` (git blob `43f43404ea909c98adcd2e88651cfb3a4a7fb750`, sha256
  `e6c9f30746305f63aed77ad3dcf270a3abca7ca2a0f82ac2f0bdc2ebd49e0158`; last changed in `764bc27`, credentials only):
  - lines 19-20: `F0 = 60.0`, `Q = 30.0`; lines 100-101: `iirnotch(F0, Q, fs)`, `filtfilt(..., axis=0)`;
  - lines 104-105: `butter(3, [1, 120], btype='bandpass', fs=fs)`, `filtfilt(..., axis=0)`;
  - lines 32-34 and 112: common average reference (`data.subtract(data.mean(axis=1), axis=0)`) after filtering;
  - lines 57-58, 74 and 114: clip of `ceil(end - EEC + 30 s)` seconds, time axis `np.linspace(start, start + duration,
    n_samples)`, ictal part = samples after EEC; no resampling in the script;
  - lines 122-124: saved as `raw_signal_period-ictal_sz-<n>.pkl` (the `.csv` export is commented out). The release files
    are `raw_signal_elec-all_period-ictal_sz-<n>.csv`, so they are not named as this script's output; the time-axis test
    below ties them to its arithmetic.
- Pattnaik et al. 2023, J Neural Eng 20:046026, section 2.2 (PMC11250994, NCBI efetch JATS XML sha256
  `e491e699aa81af18068e394fe0f4a47896d7b375c10a53ea903f3a6bc1aaa0b5`): "In all recordings, [...] On each channel, we applied
  a 60 Hz second-order infinite impulse response (IIR) notch filter (quality factor 30) [...] and a third-order Butterworth
  filter between 1 and 120 Hz [...], both in forward and backward directions [...]. We applied a common-average reference
  to all channels." Downsampling to 200 Hz is stated for the preictal and interictal epochs only.
- NEMAR nm000450 files read, at `origin/main` `677c62d697e0ab215f342ac3e7534b673e06423f`: the 253 `*acq-raw*_ieeg.vhdr`,
  `*_ieeg.eeg` and `*_ieeg.json` and the 53 `sub-*_scans.tsv`; 812 of 812 identical to `origin/main` (506 `.vhdr`/`.eeg`
  sha256 = SHA256E annex key, 306 sidecars = git blob). The fields read (`SamplingFrequency`; `eec_s`, `end_s`,
  `clip_start_ieeg_org_s`, `n_samples`) are unchanged on this branch.
- Release CSVs: `source_sha256` of the 253 `acq-raw` rows of `scans.tsv` = SHA256E annex key of
  `sourcedata/pennsieve-326-v1/files/data/<HUP>/raw_signal_elec-all_period-ictal_sz-<n>.csv` at `origin/main` (253 of 253).
- OpenNeuro ds004100 v1.1.3, git tag 1.1.3 `da07f99bcd7a801f86191eceb2d35b0520c55d1a`: 208 of 208 `*task-ictal*_ieeg.json`
  identical to the git blobs; the 172 of the patients in nm000450 were read.

**Method** (`2026-10-22_acq-raw-processing.py`, MNE `read_raw_brainvision`; ratios, so the BrainVision µV scaling cancels)
- Time axis: nominal rate = the paper's 500, 512 or 1024 Hz nearest the `.vhdr` rate; the script's lines 53-74 and 114
  recomputed from `eec_s` and `end_s`. Pass if the predicted ictal sample count equals the `.eeg` sample count and
  `scans.tsv` `n_samples`, and the predicted first-sample time is within 1 µs of `clip_start_ieeg_org_s` (given to 6
  decimals).
- Common average: RMS over time of the across-channel mean / median over channels of the channel RMS; pass if < 1e-5.
- Spectra: `scipy.signal.welch`, Hann, 10-s segments (the whole clip if shorter), 50 % overlap, constant detrend; per run
  the channel-mean PSD. Contrast = 10 log10(mean PSD in the test band / mean PSD in the reference bands):
  notch 59.5-60.5 Hz vs 57-59 and 61-63 Hz, pass if <= -6 dB; low edge 0.1-0.5 Hz vs 2-5 Hz, pass if <= -10 dB; high edge
  150-200 Hz vs 100-110 Hz, pass if <= -10 dB (skipped if above Nyquist; no run). The same contrast per channel gives the
  channel counts (supplementary).
- Reference column: the same contrasts for the code's filter chain alone (`freqz` of `iirnotch(60, 30)` and `butter(3,
  [1, 120])`, power gain |H|^4 for forward-backward) on a flat spectrum at 500, 512 and 1024 Hz; and its gain over 4-30 Hz
  (the band of the ds004100 comparison in `2026-10-22_units-na-ds004100.md`).

**Result**

acq-raw runs: 253; channels: 25305; non-finite samples: 0; duration 5.0-787.0 s; nominal rate (Hz): {500: 45, 512: 160, 1024: 48}

| test | criterion | code's filters on a flat spectrum | runs passing | run statistic min / median / max | channels passing |
|---|---|---|---|---|---|
| time axis | sample count == code's, first-sample time within 1 us of code's | - | 253 of 253 | max first-sample difference 5.0e-07 s | - |
| common average | RMS of across-channel mean / median channel RMS < 1e-05 | 0 | 253 of 253 | 2.4e-09 / 3.7e-09 / 1.8e-08 | - |
| notch | mean PSD [(59.5, 60.5)] Hz vs [(57, 59), (61, 63)] Hz <= -6 dB | -16.9 / -16.9 / -16.9 dB (500 / 512 / 1024 Hz) | 251 of 253 (0 above Nyquist) | -30.7 / -17.7 / -4.9 dB | 25262 of 25305 |
| low edge | mean PSD [(0.1, 0.5)] Hz vs [(2, 5)] Hz <= -10 dB | -43.2 / -43.2 / -43.2 dB (500 / 512 / 1024 Hz) | 253 of 253 (0 above Nyquist) | -54.5 / -33.6 / -19.8 dB | 25303 of 25305 |
| high edge | mean PSD [(150, 200)] Hz vs [(100, 110)] Hz <= -10 dB | -27.4 / -26.7 / -17.9 dB (500 / 512 / 1024 Hz) | 253 of 253 (0 above Nyquist) | -39.9 / -31.5 / -18.2 dB | 25292 of 25305 |

Runs passing all five tests: 251 of 253; failing any: sub-HUP075_task-ictal_acq-raw_run-01, sub-HUP083_task-ictal_acq-raw_run-12
Code's filter chain gain over 4-30 Hz at 500 Hz: -0.0048 to -0.0001 dB
Code's filter chain gain over 4-30 Hz at 512 Hz: -0.0048 to -0.0001 dB
Code's filter chain gain over 4-30 Hz at 1024 Hz: -0.0051 to -0.0001 dB
ds004100 ictal ieeg.json of these patients: 172; (iEEGReference, SoftwareFilters): {('n/a', 'n/a'): 172}

| run | channels | duration (s) | ieeg.json rate | nominal rate | time axis | common average ratio | notch (dB) | notch channels | low edge (dB) | low edge channels | high edge (dB) | high edge channels |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sub-HUP064_task-ictal_acq-raw_run-01 | 79 | 107.0 | 511.993 | 512 | yes | 3.0e-09 | -17.7 | 79 of 79 | -47.7 | 79 of 79 | -35.8 | 79 of 79 |
| sub-HUP065_task-ictal_acq-raw_run-01 | 61 | 79.0 | 511.991 | 512 | yes | 3.7e-09 | -18.2 | 61 of 61 | -53.0 | 61 of 61 | -33.5 | 61 of 61 |
| sub-HUP065_task-ictal_acq-raw_run-02 | 61 | 94.0 | 511.992 | 512 | yes | 4.0e-09 | -18.2 | 61 of 61 | -52.4 | 61 of 61 | -33.7 | 61 of 61 |
| sub-HUP065_task-ictal_acq-raw_run-03 | 61 | 90.0 | 511.992 | 512 | yes | 3.9e-09 | -17.3 | 61 of 61 | -50.1 | 61 of 61 | -33.9 | 61 of 61 |
| sub-HUP068_task-ictal_acq-raw_run-01 | 77 | 89.0 | 511.992 | 512 | yes | 3.1e-09 | -17.7 | 77 of 77 | -43.8 | 77 of 77 | -34.2 | 77 of 77 |
| sub-HUP068_task-ictal_acq-raw_run-02 | 77 | 94.0 | 511.992 | 512 | yes | 3.0e-09 | -17.6 | 77 of 77 | -40.0 | 77 of 77 | -33.0 | 77 of 77 |
| sub-HUP068_task-ictal_acq-raw_run-03 | 77 | 107.0 | 511.993 | 512 | yes | 3.1e-09 | -18.0 | 77 of 77 | -43.0 | 77 of 77 | -34.5 | 77 of 77 |
| sub-HUP068_task-ictal_acq-raw_run-04 | 77 | 108.0 | 511.993 | 512 | yes | 3.1e-09 | -17.8 | 77 of 77 | -43.0 | 77 of 77 | -34.4 | 77 of 77 |
| sub-HUP068_task-ictal_acq-raw_run-05 | 77 | 83.0 | 511.991 | 512 | yes | 3.4e-09 | -17.4 | 77 of 77 | -40.4 | 77 of 77 | -31.8 | 77 of 77 |
| sub-HUP070_task-ictal_acq-raw_run-01 | 67 | 14.0 | 511.977 | 512 | yes | 9.4e-09 | -6.7 | 66 of 67 | -32.4 | 67 of 67 | -32.5 | 67 of 67 |
| sub-HUP070_task-ictal_acq-raw_run-02 | 67 | 10.0 | 511.975 | 512 | yes | 4.8e-09 | -20.9 | 67 of 67 | -40.2 | 67 of 67 | -37.0 | 67 of 67 |
| sub-HUP070_task-ictal_acq-raw_run-03 | 67 | 11.0 | 511.976 | 512 | yes | 5.6e-09 | -14.0 | 67 of 67 | -39.3 | 67 of 67 | -35.9 | 67 of 67 |
| sub-HUP070_task-ictal_acq-raw_run-04 | 67 | 39.0 | 511.986 | 512 | yes | 4.1e-09 | -16.3 | 67 of 67 | -35.7 | 67 of 67 | -36.5 | 67 of 67 |
| sub-HUP070_task-ictal_acq-raw_run-05 | 67 | 8.0 | 511.974 | 512 | yes | 3.8e-09 | -22.7 | 67 of 67 | -36.3 | 67 of 67 | -33.4 | 67 of 67 |
| sub-HUP070_task-ictal_acq-raw_run-06 | 67 | 7.0 | 511.973 | 512 | yes | 4.0e-09 | -18.8 | 67 of 67 | -34.1 | 67 of 67 | -36.4 | 67 of 67 |
| sub-HUP070_task-ictal_acq-raw_run-07 | 67 | 10.0 | 511.975 | 512 | yes | 4.2e-09 | -15.7 | 67 of 67 | -29.8 | 67 of 67 | -37.5 | 67 of 67 |
| sub-HUP070_task-ictal_acq-raw_run-08 | 67 | 9.0 | 511.974 | 512 | yes | 4.4e-09 | -18.8 | 67 of 67 | -32.2 | 67 of 67 | -35.6 | 67 of 67 |
| sub-HUP073_task-ictal_acq-raw_run-01 | 41 | 94.0 | 511.992 | 512 | yes | 4.8e-09 | -17.5 | 41 of 41 | -36.0 | 41 of 41 | -33.7 | 41 of 41 |
| sub-HUP073_task-ictal_acq-raw_run-02 | 41 | 85.0 | 511.991 | 512 | yes | 7.4e-09 | -16.6 | 41 of 41 | -29.9 | 41 of 41 | -33.6 | 41 of 41 |
| sub-HUP073_task-ictal_acq-raw_run-03 | 41 | 77.0 | 511.991 | 512 | yes | 4.7e-09 | -17.9 | 41 of 41 | -37.2 | 41 of 41 | -34.4 | 41 of 41 |
| sub-HUP073_task-ictal_acq-raw_run-04 | 41 | 62.0 | 511.989 | 512 | yes | 4.7e-09 | -17.7 | 41 of 41 | -37.4 | 41 of 41 | -33.7 | 41 of 41 |
| sub-HUP073_task-ictal_acq-raw_run-05 | 41 | 77.0 | 511.991 | 512 | yes | 4.7e-09 | -17.5 | 41 of 41 | -36.5 | 41 of 41 | -33.3 | 41 of 41 |
| sub-HUP074_task-ictal_acq-raw_run-01 | 104 | 95.0 | 511.992 | 512 | yes | 2.7e-09 | -17.8 | 104 of 104 | -49.0 | 104 of 104 | -34.5 | 104 of 104 |
| sub-HUP074_task-ictal_acq-raw_run-02 | 104 | 78.0 | 511.991 | 512 | yes | 3.2e-09 | -17.6 | 104 of 104 | -45.8 | 104 of 104 | -34.8 | 104 of 104 |
| sub-HUP074_task-ictal_acq-raw_run-03 | 104 | 62.0 | 511.989 | 512 | yes | 3.6e-09 | -17.3 | 104 of 104 | -40.6 | 104 of 104 | -35.0 | 104 of 104 |
| sub-HUP074_task-ictal_acq-raw_run-04 | 104 | 54.0 | 511.988 | 512 | yes | 3.2e-09 | -17.8 | 104 of 104 | -36.8 | 104 of 104 | -33.8 | 104 of 104 |
| sub-HUP074_task-ictal_acq-raw_run-05 | 104 | 101.0 | 511.992 | 512 | yes | 3.5e-09 | -18.1 | 104 of 104 | -45.8 | 104 of 104 | -33.7 | 104 of 104 |
| sub-HUP075_task-ictal_acq-raw_run-01 | 105 | 673.0 | 511.999 | 512 | yes | 4.0e-09 | -5.1 | 80 of 105 | -40.3 | 105 of 105 | -21.5 | 105 of 105 |
| sub-HUP078_task-ictal_acq-raw_run-01 | 99 | 36.0 | 511.985 | 512 | yes | 3.5e-09 | -18.0 | 99 of 99 | -44.1 | 99 of 99 | -33.4 | 99 of 99 |
| sub-HUP078_task-ictal_acq-raw_run-02 | 99 | 59.0 | 511.989 | 512 | yes | 3.5e-09 | -17.9 | 99 of 99 | -44.2 | 99 of 99 | -31.8 | 99 of 99 |
| sub-HUP078_task-ictal_acq-raw_run-03 | 99 | 38.0 | 511.985 | 512 | yes | 3.3e-09 | -17.6 | 99 of 99 | -45.0 | 99 of 99 | -34.1 | 99 of 99 |
| sub-HUP078_task-ictal_acq-raw_run-04 | 99 | 47.0 | 511.987 | 512 | yes | 3.1e-09 | -18.1 | 99 of 99 | -42.5 | 99 of 99 | -33.1 | 99 of 99 |
| sub-HUP078_task-ictal_acq-raw_run-05 | 99 | 37.0 | 511.985 | 512 | yes | 3.1e-09 | -17.5 | 99 of 99 | -46.7 | 99 of 99 | -31.9 | 99 of 99 |
| sub-HUP078_task-ictal_acq-raw_run-06 | 99 | 787.0 | 511.999 | 512 | yes | 3.4e-09 | -30.7 | 99 of 99 | -41.0 | 99 of 99 | -36.1 | 99 of 99 |
| sub-HUP080_task-ictal_acq-raw_run-01 | 91 | 64.0 | 511.989 | 512 | yes | 2.9e-09 | -17.9 | 91 of 91 | -41.6 | 91 of 91 | -34.3 | 91 of 91 |
| sub-HUP080_task-ictal_acq-raw_run-02 | 91 | 64.0 | 511.989 | 512 | yes | 2.8e-09 | -17.7 | 91 of 91 | -45.5 | 91 of 91 | -34.2 | 91 of 91 |
| sub-HUP080_task-ictal_acq-raw_run-03 | 91 | 73.0 | 511.99 | 512 | yes | 2.9e-09 | -17.9 | 91 of 91 | -46.2 | 91 of 91 | -34.0 | 91 of 91 |
| sub-HUP080_task-ictal_acq-raw_run-04 | 91 | 65.0 | 511.99 | 512 | yes | 2.9e-09 | -18.1 | 91 of 91 | -48.5 | 91 of 91 | -34.4 | 91 of 91 |
| sub-HUP083_task-ictal_acq-raw_run-01 | 79 | 28.0 | 511.983 | 512 | yes | 3.2e-09 | -8.7 | 78 of 79 | -37.5 | 79 of 79 | -21.4 | 79 of 79 |
| sub-HUP083_task-ictal_acq-raw_run-02 | 79 | 47.0 | 511.987 | 512 | yes | 3.1e-09 | -17.9 | 79 of 79 | -39.7 | 79 of 79 | -36.6 | 79 of 79 |
| sub-HUP083_task-ictal_acq-raw_run-03 | 79 | 31.0 | 511.983 | 512 | yes | 4.0e-09 | -17.7 | 79 of 79 | -40.4 | 79 of 79 | -37.8 | 79 of 79 |
| sub-HUP083_task-ictal_acq-raw_run-04 | 79 | 36.0 | 511.985 | 512 | yes | 3.7e-09 | -16.1 | 78 of 79 | -31.3 | 79 of 79 | -37.7 | 79 of 79 |
| sub-HUP083_task-ictal_acq-raw_run-05 | 79 | 32.0 | 511.984 | 512 | yes | 4.0e-09 | -14.9 | 79 of 79 | -40.9 | 79 of 79 | -39.1 | 79 of 79 |
| sub-HUP083_task-ictal_acq-raw_run-06 | 79 | 31.0 | 511.983 | 512 | yes | 6.0e-09 | -21.8 | 79 of 79 | -39.5 | 79 of 79 | -37.5 | 79 of 79 |
| sub-HUP083_task-ictal_acq-raw_run-07 | 79 | 42.0 | 511.986 | 512 | yes | 1.6e-08 | -15.4 | 79 of 79 | -43.2 | 79 of 79 | -30.7 | 79 of 79 |
| sub-HUP083_task-ictal_acq-raw_run-08 | 79 | 46.0 | 511.987 | 512 | yes | 1.3e-08 | -11.1 | 79 of 79 | -36.8 | 79 of 79 | -32.1 | 79 of 79 |
| sub-HUP083_task-ictal_acq-raw_run-09 | 79 | 125.0 | 511.993 | 512 | yes | 5.1e-09 | -13.4 | 79 of 79 | -42.6 | 79 of 79 | -33.2 | 79 of 79 |
| sub-HUP083_task-ictal_acq-raw_run-11 | 79 | 12.0 | 511.976 | 512 | yes | 4.6e-09 | -22.8 | 78 of 79 | -35.7 | 79 of 79 | -38.7 | 79 of 79 |
| sub-HUP083_task-ictal_acq-raw_run-12 | 79 | 32.0 | 511.984 | 512 | yes | 1.1e-08 | -4.9 | 74 of 79 | -43.6 | 79 of 79 | -34.0 | 79 of 79 |
| sub-HUP083_task-ictal_acq-raw_run-13 | 79 | 31.0 | 511.983 | 512 | yes | 1.8e-08 | -14.4 | 79 of 79 | -37.5 | 79 of 79 | -32.1 | 79 of 79 |
| sub-HUP083_task-ictal_acq-raw_run-14 | 79 | 170.0 | 511.995 | 512 | yes | 1.2e-08 | -8.9 | 79 of 79 | -30.7 | 79 of 79 | -32.2 | 79 of 79 |
| sub-HUP086_task-ictal_acq-raw_run-01 | 90 | 80.0 | 511.991 | 512 | yes | 2.7e-09 | -17.9 | 90 of 90 | -51.9 | 90 of 90 | -39.6 | 90 of 90 |
| sub-HUP086_task-ictal_acq-raw_run-02 | 90 | 88.0 | 511.992 | 512 | yes | 2.7e-09 | -17.4 | 90 of 90 | -54.5 | 90 of 90 | -39.8 | 90 of 90 |
| sub-HUP087_task-ictal_acq-raw_run-01 | 76 | 34.0 | 511.984 | 512 | yes | 4.2e-09 | -17.9 | 76 of 76 | -48.2 | 76 of 76 | -36.8 | 76 of 76 |
| sub-HUP087_task-ictal_acq-raw_run-02 | 76 | 68.0 | 511.99 | 512 | yes | 4.9e-09 | -17.0 | 76 of 76 | -50.0 | 76 of 76 | -38.4 | 76 of 76 |
| sub-HUP088_task-ictal_acq-raw_run-01 | 46 | 223.0 | 511.996 | 512 | yes | 4.9e-09 | -17.4 | 46 of 46 | -41.8 | 46 of 46 | -31.4 | 46 of 46 |
| sub-HUP088_task-ictal_acq-raw_run-02 | 46 | 162.0 | 511.995 | 512 | yes | 6.6e-09 | -17.8 | 46 of 46 | -32.9 | 46 of 46 | -29.2 | 46 of 46 |
| sub-HUP088_task-ictal_acq-raw_run-03 | 46 | 370.0 | 511.997 | 512 | yes | 5.4e-09 | -17.6 | 46 of 46 | -37.5 | 46 of 46 | -31.5 | 46 of 46 |
| sub-HUP089_task-ictal_acq-raw_run-01 | 84 | 109.0 | 511.993 | 512 | yes | 4.9e-09 | -17.8 | 84 of 84 | -50.2 | 84 of 84 | -35.4 | 84 of 84 |
| sub-HUP089_task-ictal_acq-raw_run-02 | 84 | 63.0 | 511.989 | 512 | yes | 6.1e-09 | -18.5 | 84 of 84 | -48.1 | 84 of 84 | -34.6 | 84 of 84 |
| sub-HUP089_task-ictal_acq-raw_run-03 | 84 | 92.0 | 511.992 | 512 | yes | 5.9e-09 | -17.7 | 84 of 84 | -48.0 | 84 of 84 | -33.9 | 84 of 84 |
| sub-HUP089_task-ictal_acq-raw_run-04 | 84 | 76.0 | 511.991 | 512 | yes | 5.2e-09 | -17.7 | 84 of 84 | -49.9 | 84 of 84 | -35.8 | 84 of 84 |
| sub-HUP094_task-ictal_acq-raw_run-01 | 78 | 73.0 | 499.99 | 500 | yes | 3.2e-09 | -9.0 | 77 of 78 | -37.6 | 78 of 78 | -31.9 | 78 of 78 |
| sub-HUP094_task-ictal_acq-raw_run-02 | 78 | 63.0 | 499.989 | 500 | yes | 3.2e-09 | -17.3 | 78 of 78 | -35.6 | 78 of 78 | -31.0 | 78 of 78 |
| sub-HUP094_task-ictal_acq-raw_run-03 | 78 | 114.0 | 499.993 | 500 | yes | 3.7e-09 | -18.0 | 78 of 78 | -39.2 | 78 of 78 | -29.5 | 78 of 78 |
| sub-HUP105_task-ictal_acq-raw_run-01 | 54 | 52.0 | 499.988 | 500 | yes | 3.7e-09 | -17.1 | 54 of 54 | -34.5 | 54 of 54 | -31.1 | 54 of 54 |
| sub-HUP105_task-ictal_acq-raw_run-02 | 54 | 76.0 | 499.99 | 500 | yes | 3.4e-09 | -17.4 | 54 of 54 | -32.7 | 54 of 54 | -30.3 | 54 of 54 |
| sub-HUP106_task-ictal_acq-raw_run-01 | 93 | 101.0 | 499.992 | 500 | yes | 2.7e-09 | -17.5 | 93 of 93 | -36.8 | 93 of 93 | -33.9 | 93 of 93 |
| sub-HUP106_task-ictal_acq-raw_run-02 | 93 | 84.0 | 499.991 | 500 | yes | 4.2e-09 | -17.7 | 93 of 93 | -35.3 | 93 of 93 | -35.0 | 93 of 93 |
| sub-HUP106_task-ictal_acq-raw_run-03 | 93 | 88.0 | 499.992 | 500 | yes | 2.8e-09 | -17.5 | 93 of 93 | -39.6 | 93 of 93 | -29.1 | 93 of 93 |
| sub-HUP106_task-ictal_acq-raw_run-04 | 93 | 107.0 | 499.993 | 500 | yes | 2.9e-09 | -17.6 | 93 of 93 | -37.5 | 93 of 93 | -33.0 | 93 of 93 |
| sub-HUP107_task-ictal_acq-raw_run-01 | 102 | 216.0 | 499.996 | 500 | yes | 2.6e-09 | -17.7 | 102 of 102 | -37.6 | 102 of 102 | -33.4 | 102 of 102 |
| sub-HUP107_task-ictal_acq-raw_run-02 | 102 | 81.0 | 499.991 | 500 | yes | 3.8e-09 | -18.1 | 102 of 102 | -34.8 | 102 of 102 | -33.5 | 102 of 102 |
| sub-HUP107_task-ictal_acq-raw_run-03 | 102 | 161.0 | 499.995 | 500 | yes | 3.2e-09 | -17.8 | 102 of 102 | -32.0 | 102 of 102 | -33.1 | 102 of 102 |
| sub-HUP107_task-ictal_acq-raw_run-04 | 102 | 85.0 | 499.991 | 500 | yes | 3.5e-09 | -17.5 | 102 of 102 | -33.6 | 102 of 102 | -32.2 | 102 of 102 |
| sub-HUP107_task-ictal_acq-raw_run-05 | 102 | 65.0 | 499.989 | 500 | yes | 3.3e-09 | -18.3 | 102 of 102 | -31.5 | 102 of 102 | -31.9 | 102 of 102 |
| sub-HUP107_task-ictal_acq-raw_run-06 | 102 | 60.0 | 499.989 | 500 | yes | 3.4e-09 | -18.1 | 102 of 102 | -30.8 | 102 of 102 | -29.7 | 102 of 102 |
| sub-HUP107_task-ictal_acq-raw_run-07 | 102 | 27.0 | 499.982 | 500 | yes | 3.7e-09 | -18.0 | 102 of 102 | -33.6 | 102 of 102 | -34.3 | 102 of 102 |
| sub-HUP111_task-ictal_acq-raw_run-01 | 95 | 9.0 | 499.974 | 500 | yes | 3.3e-09 | -15.6 | 95 of 95 | -40.6 | 95 of 95 | -33.2 | 95 of 95 |
| sub-HUP111_task-ictal_acq-raw_run-02 | 95 | 10.0 | 499.975 | 500 | yes | 3.3e-09 | -18.5 | 95 of 95 | -38.2 | 95 of 95 | -34.2 | 95 of 95 |
| sub-HUP111_task-ictal_acq-raw_run-03 | 95 | 11.0 | 499.976 | 500 | yes | 3.1e-09 | -18.5 | 95 of 95 | -34.4 | 95 of 95 | -32.9 | 95 of 95 |
| sub-HUP111_task-ictal_acq-raw_run-04 | 95 | 9.0 | 499.974 | 500 | yes | 3.7e-09 | -15.3 | 95 of 95 | -42.1 | 95 of 95 | -33.6 | 95 of 95 |
| sub-HUP111_task-ictal_acq-raw_run-05 | 95 | 7.0 | 499.973 | 500 | yes | 3.6e-09 | -18.4 | 95 of 95 | -34.7 | 95 of 95 | -32.8 | 95 of 95 |
| sub-HUP111_task-ictal_acq-raw_run-06 | 95 | 64.0 | 499.989 | 500 | yes | 3.8e-09 | -18.0 | 95 of 95 | -37.6 | 95 of 95 | -36.6 | 95 of 95 |
| sub-HUP111_task-ictal_acq-raw_run-07 | 95 | 72.0 | 499.99 | 500 | yes | 3.7e-09 | -18.1 | 95 of 95 | -35.3 | 95 of 95 | -36.5 | 95 of 95 |
| sub-HUP111_task-ictal_acq-raw_run-08 | 95 | 76.0 | 499.991 | 500 | yes | 3.8e-09 | -17.6 | 95 of 95 | -35.7 | 95 of 95 | -36.6 | 95 of 95 |
| sub-HUP111_task-ictal_acq-raw_run-09 | 95 | 63.0 | 499.989 | 500 | yes | 4.2e-09 | -18.2 | 95 of 95 | -31.3 | 95 of 95 | -35.2 | 95 of 95 |
| sub-HUP111_task-ictal_acq-raw_run-10 | 95 | 86.0 | 499.991 | 500 | yes | 3.9e-09 | -17.7 | 95 of 95 | -30.3 | 95 of 95 | -35.8 | 95 of 95 |
| sub-HUP112_task-ictal_acq-raw_run-01 | 61 | 15.0 | 499.978 | 500 | yes | 5.6e-09 | -17.3 | 61 of 61 | -32.6 | 61 of 61 | -31.2 | 61 of 61 |
| sub-HUP112_task-ictal_acq-raw_run-02 | 61 | 14.0 | 499.977 | 500 | yes | 5.7e-09 | -16.4 | 61 of 61 | -28.2 | 61 of 61 | -30.8 | 61 of 61 |
| sub-HUP112_task-ictal_acq-raw_run-03 | 61 | 18.0 | 499.979 | 500 | yes | 5.3e-09 | -18.3 | 61 of 61 | -25.9 | 61 of 61 | -31.1 | 61 of 61 |
| sub-HUP112_task-ictal_acq-raw_run-04 | 61 | 39.0 | 499.986 | 500 | yes | 5.7e-09 | -17.6 | 61 of 61 | -27.5 | 61 of 61 | -31.3 | 61 of 61 |
| sub-HUP112_task-ictal_acq-raw_run-05 | 61 | 38.0 | 499.985 | 500 | yes | 5.3e-09 | -17.7 | 61 of 61 | -28.6 | 61 of 61 | -31.5 | 61 of 61 |
| sub-HUP112_task-ictal_acq-raw_run-06 | 61 | 22.0 | 499.981 | 500 | yes | 3.7e-09 | -18.2 | 61 of 61 | -25.9 | 61 of 61 | -33.3 | 61 of 61 |
| sub-HUP112_task-ictal_acq-raw_run-07 | 61 | 60.0 | 499.989 | 500 | yes | 4.2e-09 | -17.5 | 61 of 61 | -23.4 | 61 of 61 | -30.2 | 61 of 61 |
| sub-HUP112_task-ictal_acq-raw_run-08 | 61 | 53.0 | 499.988 | 500 | yes | 6.7e-09 | -15.0 | 61 of 61 | -29.8 | 61 of 61 | -31.0 | 61 of 61 |
| sub-HUP114_task-ictal_acq-raw_run-01 | 99 | 57.0 | 499.988 | 500 | yes | 2.9e-09 | -17.5 | 99 of 99 | -45.4 | 99 of 99 | -29.6 | 99 of 99 |
| sub-HUP114_task-ictal_acq-raw_run-02 | 99 | 50.0 | 499.988 | 500 | yes | 2.8e-09 | -17.9 | 99 of 99 | -41.3 | 99 of 99 | -29.5 | 99 of 99 |
| sub-HUP114_task-ictal_acq-raw_run-03 | 99 | 52.0 | 499.988 | 500 | yes | 2.8e-09 | -16.1 | 99 of 99 | -30.2 | 99 of 99 | -29.2 | 99 of 99 |
| sub-HUP114_task-ictal_acq-raw_run-04 | 99 | 72.0 | 499.99 | 500 | yes | 2.9e-09 | -16.0 | 99 of 99 | -31.9 | 99 of 99 | -30.5 | 99 of 99 |
| sub-HUP116_task-ictal_acq-raw_run-01 | 46 | 161.0 | 499.995 | 500 | yes | 6.2e-09 | -17.9 | 46 of 46 | -32.0 | 46 of 46 | -31.1 | 46 of 46 |
| sub-HUP116_task-ictal_acq-raw_run-02 | 46 | 162.0 | 499.995 | 500 | yes | 6.5e-09 | -17.8 | 46 of 46 | -33.6 | 46 of 46 | -30.7 | 46 of 46 |
| sub-HUP116_task-ictal_acq-raw_run-03 | 46 | 521.0 | 499.998 | 500 | yes | 5.9e-09 | -17.6 | 46 of 46 | -34.8 | 46 of 46 | -32.2 | 46 of 46 |
| sub-HUP123_task-ictal_acq-raw_run-01 | 116 | 68.0 | 499.99 | 500 | yes | 4.4e-09 | -17.2 | 116 of 116 | -32.3 | 116 of 116 | -33.2 | 116 of 116 |
| sub-HUP123_task-ictal_acq-raw_run-02 | 116 | 68.0 | 499.99 | 500 | yes | 3.3e-09 | -13.1 | 115 of 116 | -33.0 | 116 of 116 | -34.0 | 116 of 116 |
| sub-HUP123_task-ictal_acq-raw_run-03 | 116 | 141.0 | 499.994 | 500 | yes | 3.3e-09 | -12.9 | 115 of 116 | -41.4 | 116 of 116 | -32.5 | 116 of 116 |
| sub-HUP123_task-ictal_acq-raw_run-04 | 116 | 146.0 | 499.994 | 500 | yes | 3.3e-09 | -9.7 | 114 of 116 | -42.3 | 116 of 116 | -31.3 | 116 of 116 |
| sub-HUP126_task-ictal_acq-raw_run-01 | 120 | 24.0 | 1023.982 | 1024 | yes | 5.8e-09 | -18.3 | 120 of 120 | -25.2 | 120 of 120 | -26.8 | 120 of 120 |
| sub-HUP126_task-ictal_acq-raw_run-02 | 120 | 29.0 | 1023.983 | 1024 | yes | 6.3e-09 | -17.6 | 120 of 120 | -24.8 | 120 of 120 | -24.9 | 120 of 120 |
| sub-HUP130_task-ictal_acq-raw_run-01 | 116 | 67.0 | 1023.99 | 1024 | yes | 6.0e-09 | -17.6 | 116 of 116 | -28.1 | 116 of 116 | -25.5 | 116 of 116 |
| sub-HUP130_task-ictal_acq-raw_run-02 | 116 | 23.0 | 1023.982 | 1024 | yes | 3.1e-09 | -17.0 | 116 of 116 | -31.2 | 116 of 116 | -21.1 | 116 of 116 |
| sub-HUP130_task-ictal_acq-raw_run-04 | 116 | 30.0 | 1023.984 | 1024 | yes | 3.8e-09 | -16.6 | 116 of 116 | -31.3 | 116 of 116 | -23.3 | 116 of 116 |
| sub-HUP130_task-ictal_acq-raw_run-05 | 116 | 73.0 | 1023.99 | 1024 | yes | 4.2e-09 | -17.9 | 116 of 116 | -26.8 | 116 of 116 | -24.7 | 116 of 116 |
| sub-HUP130_task-ictal_acq-raw_run-06 | 116 | 28.0 | 1023.983 | 1024 | yes | 4.1e-09 | -18.0 | 116 of 116 | -33.1 | 116 of 116 | -21.7 | 116 of 116 |
| sub-HUP130_task-ictal_acq-raw_run-07 | 116 | 75.0 | 1023.99 | 1024 | yes | 5.3e-09 | -17.8 | 116 of 116 | -24.1 | 116 of 116 | -25.0 | 116 of 116 |
| sub-HUP132_task-ictal_acq-raw_run-01 | 107 | 25.0 | 1023.982 | 1024 | yes | 4.2e-09 | -17.9 | 107 of 107 | -32.9 | 107 of 107 | -18.6 | 107 of 107 |
| sub-HUP132_task-ictal_acq-raw_run-02 | 107 | 12.0 | 1023.976 | 1024 | yes | 3.5e-09 | -18.2 | 107 of 107 | -27.6 | 107 of 107 | -24.0 | 107 of 107 |
| sub-HUP132_task-ictal_acq-raw_run-03 | 107 | 30.0 | 1023.984 | 1024 | yes | 3.1e-09 | -17.7 | 107 of 107 | -29.4 | 107 of 107 | -24.4 | 107 of 107 |
| sub-HUP132_task-ictal_acq-raw_run-04 | 107 | 20.0 | 1023.98 | 1024 | yes | 3.2e-09 | -18.1 | 107 of 107 | -30.3 | 107 of 107 | -24.5 | 107 of 107 |
| sub-HUP132_task-ictal_acq-raw_run-05 | 107 | 59.0 | 1023.989 | 1024 | yes | 3.5e-09 | -17.6 | 107 of 107 | -30.4 | 107 of 107 | -25.0 | 107 of 107 |
| sub-HUP133_task-ictal_acq-raw_run-01 | 77 | 83.0 | 511.991 | 512 | yes | 4.1e-09 | -18.3 | 77 of 77 | -39.8 | 77 of 77 | -31.2 | 77 of 77 |
| sub-HUP133_task-ictal_acq-raw_run-02 | 77 | 129.0 | 511.994 | 512 | yes | 4.1e-09 | -18.1 | 77 of 77 | -39.7 | 77 of 77 | -30.1 | 77 of 77 |
| sub-HUP133_task-ictal_acq-raw_run-03 | 77 | 80.0 | 511.991 | 512 | yes | 4.0e-09 | -17.9 | 77 of 77 | -29.9 | 77 of 77 | -31.8 | 77 of 77 |
| sub-HUP133_task-ictal_acq-raw_run-04 | 77 | 65.0 | 511.99 | 512 | yes | 4.1e-09 | -17.5 | 77 of 77 | -34.0 | 77 of 77 | -31.5 | 77 of 77 |
| sub-HUP133_task-ictal_acq-raw_run-05 | 77 | 62.0 | 511.989 | 512 | yes | 3.8e-09 | -17.4 | 77 of 77 | -33.2 | 77 of 77 | -31.0 | 77 of 77 |
| sub-HUP133_task-ictal_acq-raw_run-06 | 77 | 62.0 | 511.989 | 512 | yes | 3.8e-09 | -18.0 | 77 of 77 | -36.2 | 77 of 77 | -32.4 | 77 of 77 |
| sub-HUP133_task-ictal_acq-raw_run-07 | 77 | 64.0 | 511.989 | 512 | yes | 3.8e-09 | -17.5 | 77 of 77 | -34.8 | 77 of 77 | -32.1 | 77 of 77 |
| sub-HUP133_task-ictal_acq-raw_run-08 | 77 | 70.0 | 511.99 | 512 | yes | 3.7e-09 | -17.8 | 77 of 77 | -37.6 | 77 of 77 | -31.7 | 77 of 77 |
| sub-HUP133_task-ictal_acq-raw_run-09 | 77 | 78.0 | 511.991 | 512 | yes | 4.0e-09 | -17.6 | 77 of 77 | -34.9 | 77 of 77 | -31.2 | 77 of 77 |
| sub-HUP134_task-ictal_acq-raw_run-01 | 80 | 83.0 | 1023.991 | 1024 | yes | 3.3e-09 | -18.1 | 80 of 80 | -39.9 | 80 of 80 | -23.1 | 80 of 80 |
| sub-HUP135_task-ictal_acq-raw_run-01 | 98 | 60.0 | 511.989 | 512 | yes | 3.3e-09 | -18.0 | 98 of 98 | -34.4 | 98 of 98 | -29.9 | 98 of 98 |
| sub-HUP135_task-ictal_acq-raw_run-02 | 98 | 346.0 | 511.997 | 512 | yes | 3.1e-09 | -17.9 | 98 of 98 | -42.2 | 98 of 98 | -27.2 | 98 of 98 |
| sub-HUP138_task-ictal_acq-raw_run-01 | 109 | 94.0 | 1023.992 | 1024 | yes | 4.6e-09 | -15.5 | 109 of 109 | -24.5 | 109 of 109 | -18.4 | 109 of 109 |
| sub-HUP138_task-ictal_acq-raw_run-02 | 109 | 161.0 | 1023.995 | 1024 | yes | 2.9e-09 | -17.6 | 109 of 109 | -38.6 | 109 of 109 | -20.0 | 109 of 109 |
| sub-HUP138_task-ictal_acq-raw_run-03 | 109 | 90.0 | 1023.992 | 1024 | yes | 3.3e-09 | -18.1 | 109 of 109 | -37.9 | 109 of 109 | -21.3 | 109 of 109 |
| sub-HUP138_task-ictal_acq-raw_run-04 | 109 | 150.0 | 1023.994 | 1024 | yes | 3.1e-09 | -17.3 | 109 of 109 | -34.5 | 109 of 109 | -21.5 | 109 of 109 |
| sub-HUP138_task-ictal_acq-raw_run-05 | 109 | 111.0 | 1023.993 | 1024 | yes | 3.4e-09 | -18.4 | 109 of 109 | -33.4 | 109 of 109 | -21.2 | 109 of 109 |
| sub-HUP139_task-ictal_acq-raw_run-01 | 68 | 11.0 | 1023.975 | 1024 | yes | 3.9e-09 | -18.2 | 68 of 68 | -28.8 | 68 of 68 | -23.1 | 68 of 68 |
| sub-HUP139_task-ictal_acq-raw_run-02 | 68 | 35.0 | 1023.985 | 1024 | yes | 4.2e-09 | -17.9 | 68 of 68 | -31.1 | 68 of 68 | -22.3 | 68 of 68 |
| sub-HUP139_task-ictal_acq-raw_run-03 | 68 | 113.0 | 1023.993 | 1024 | yes | 3.9e-09 | -17.5 | 68 of 68 | -37.8 | 68 of 68 | -18.2 | 68 of 68 |
| sub-HUP140_task-ictal_acq-raw_run-01 | 78 | 356.0 | 1023.997 | 1024 | yes | 3.7e-09 | -17.6 | 78 of 78 | -40.5 | 78 of 78 | -20.3 | 78 of 78 |
| sub-HUP140_task-ictal_acq-raw_run-02 | 78 | 350.0 | 1023.997 | 1024 | yes | 3.5e-09 | -17.8 | 78 of 78 | -40.2 | 78 of 78 | -19.7 | 78 of 78 |
| sub-HUP140_task-ictal_acq-raw_run-03 | 78 | 387.0 | 1023.997 | 1024 | yes | 3.6e-09 | -17.8 | 78 of 78 | -40.1 | 78 of 78 | -19.2 | 78 of 78 |
| sub-HUP142_task-ictal_acq-raw_run-01 | 98 | 79.0 | 511.991 | 512 | yes | 8.4e-09 | -17.8 | 98 of 98 | -30.8 | 98 of 98 | -30.0 | 98 of 98 |
| sub-HUP142_task-ictal_acq-raw_run-02 | 98 | 98.0 | 511.992 | 512 | yes | 9.2e-09 | -17.9 | 98 of 98 | -30.0 | 98 of 98 | -29.2 | 98 of 98 |
| sub-HUP142_task-ictal_acq-raw_run-03 | 98 | 70.0 | 511.99 | 512 | yes | 9.7e-09 | -17.2 | 98 of 98 | -29.2 | 98 of 98 | -28.9 | 98 of 98 |
| sub-HUP144_task-ictal_acq-raw_run-01 | 91 | 105.0 | 511.993 | 512 | yes | 3.2e-09 | -17.9 | 91 of 91 | -37.7 | 91 of 91 | -34.1 | 91 of 91 |
| sub-HUP144_task-ictal_acq-raw_run-02 | 91 | 80.0 | 511.991 | 512 | yes | 3.3e-09 | -17.8 | 91 of 91 | -38.6 | 91 of 91 | -34.6 | 91 of 91 |
| sub-HUP144_task-ictal_acq-raw_run-03 | 91 | 79.0 | 511.991 | 512 | yes | 3.5e-09 | -17.5 | 91 of 91 | -38.4 | 91 of 91 | -35.2 | 91 of 91 |
| sub-HUP144_task-ictal_acq-raw_run-04 | 91 | 99.0 | 511.992 | 512 | yes | 3.6e-09 | -18.1 | 91 of 91 | -38.9 | 91 of 91 | -34.6 | 91 of 91 |
| sub-HUP144_task-ictal_acq-raw_run-05 | 91 | 74.0 | 511.99 | 512 | yes | 3.8e-09 | -17.8 | 91 of 91 | -36.3 | 91 of 91 | -34.5 | 91 of 91 |
| sub-HUP144_task-ictal_acq-raw_run-06 | 91 | 62.0 | 511.989 | 512 | yes | 3.6e-09 | -18.7 | 91 of 91 | -36.9 | 91 of 91 | -34.6 | 91 of 91 |
| sub-HUP146_task-ictal_acq-raw_run-01 | 119 | 63.0 | 1023.989 | 1024 | yes | 3.3e-09 | -15.6 | 119 of 119 | -33.5 | 119 of 119 | -23.1 | 119 of 119 |
| sub-HUP146_task-ictal_acq-raw_run-02 | 119 | 81.0 | 1023.991 | 1024 | yes | 3.8e-09 | -18.2 | 119 of 119 | -26.0 | 119 of 119 | -21.7 | 119 of 119 |
| sub-HUP146_task-ictal_acq-raw_run-03 | 119 | 83.0 | 1023.991 | 1024 | yes | 4.2e-09 | -17.5 | 119 of 119 | -29.5 | 119 of 119 | -20.0 | 119 of 119 |
| sub-HUP148_task-ictal_acq-raw_run-01 | 93 | 18.0 | 511.979 | 512 | yes | 3.3e-09 | -17.5 | 93 of 93 | -30.8 | 93 of 93 | -30.6 | 93 of 93 |
| sub-HUP150_task-ictal_acq-raw_run-01 | 75 | 34.0 | 511.984 | 512 | yes | 3.4e-09 | -18.0 | 75 of 75 | -31.2 | 75 of 75 | -34.9 | 75 of 75 |
| sub-HUP150_task-ictal_acq-raw_run-02 | 75 | 39.0 | 511.986 | 512 | yes | 3.3e-09 | -17.3 | 75 of 75 | -33.0 | 75 of 75 | -33.1 | 75 of 75 |
| sub-HUP150_task-ictal_acq-raw_run-03 | 75 | 35.0 | 511.985 | 512 | yes | 3.4e-09 | -18.0 | 75 of 75 | -32.5 | 75 of 75 | -31.8 | 75 of 75 |
| sub-HUP150_task-ictal_acq-raw_run-04 | 75 | 53.0 | 511.988 | 512 | yes | 3.3e-09 | -17.6 | 75 of 75 | -27.6 | 75 of 75 | -32.9 | 75 of 75 |
| sub-HUP150_task-ictal_acq-raw_run-05 | 75 | 34.0 | 511.984 | 512 | yes | 3.4e-09 | -18.7 | 75 of 75 | -28.6 | 75 of 75 | -33.9 | 75 of 75 |
| sub-HUP151_task-ictal_acq-raw_run-01 | 156 | 74.0 | 511.99 | 512 | yes | 3.4e-09 | -18.1 | 156 of 156 | -34.3 | 156 of 156 | -25.2 | 156 of 156 |
| sub-HUP151_task-ictal_acq-raw_run-02 | 156 | 63.0 | 511.989 | 512 | yes | 4.9e-09 | -16.2 | 156 of 156 | -25.6 | 156 of 156 | -26.0 | 156 of 156 |
| sub-HUP151_task-ictal_acq-raw_run-03 | 156 | 75.0 | 511.991 | 512 | yes | 3.0e-09 | -18.2 | 156 of 156 | -40.9 | 156 of 156 | -27.0 | 156 of 156 |
| sub-HUP151_task-ictal_acq-raw_run-04 | 156 | 62.0 | 511.989 | 512 | yes | 4.5e-09 | -21.5 | 156 of 156 | -28.4 | 156 of 156 | -35.1 | 156 of 156 |
| sub-HUP151_task-ictal_acq-raw_run-05 | 156 | 92.0 | 511.992 | 512 | yes | 5.0e-09 | -17.6 | 156 of 156 | -30.0 | 156 of 156 | -26.9 | 156 of 156 |
| sub-HUP151_task-ictal_acq-raw_run-06 | 156 | 92.0 | 511.992 | 512 | yes | 2.7e-09 | -17.6 | 156 of 156 | -29.5 | 156 of 156 | -26.1 | 156 of 156 |
| sub-HUP151_task-ictal_acq-raw_run-07 | 156 | 71.0 | 511.99 | 512 | yes | 3.8e-09 | -17.1 | 156 of 156 | -30.1 | 156 of 156 | -25.6 | 156 of 156 |
| sub-HUP151_task-ictal_acq-raw_run-08 | 156 | 69.0 | 511.99 | 512 | yes | 4.1e-09 | -17.0 | 156 of 156 | -32.9 | 156 of 156 | -25.5 | 156 of 156 |
| sub-HUP151_task-ictal_acq-raw_run-09 | 156 | 76.0 | 511.991 | 512 | yes | 3.9e-09 | -17.6 | 156 of 156 | -34.2 | 156 of 156 | -27.9 | 156 of 156 |
| sub-HUP151_task-ictal_acq-raw_run-10 | 156 | 83.0 | 511.991 | 512 | yes | 4.0e-09 | -18.6 | 156 of 156 | -33.1 | 156 of 156 | -29.7 | 156 of 156 |
| sub-HUP151_task-ictal_acq-raw_run-11 | 156 | 83.0 | 511.991 | 512 | yes | 4.1e-09 | -18.1 | 156 of 156 | -29.8 | 156 of 156 | -28.5 | 156 of 156 |
| sub-HUP151_task-ictal_acq-raw_run-12 | 156 | 82.0 | 511.991 | 512 | yes | 4.8e-09 | -17.4 | 156 of 156 | -29.4 | 156 of 156 | -28.9 | 156 of 156 |
| sub-HUP151_task-ictal_acq-raw_run-13 | 156 | 80.0 | 511.991 | 512 | yes | 4.7e-09 | -17.9 | 156 of 156 | -29.9 | 156 of 156 | -28.3 | 156 of 156 |
| sub-HUP151_task-ictal_acq-raw_run-14 | 156 | 92.0 | 511.992 | 512 | yes | 4.6e-09 | -18.0 | 156 of 156 | -31.1 | 156 of 156 | -28.1 | 156 of 156 |
| sub-HUP157_task-ictal_acq-raw_run-01 | 157 | 55.0 | 1023.988 | 1024 | yes | 4.4e-09 | -17.0 | 157 of 157 | -27.2 | 157 of 157 | -21.4 | 157 of 157 |
| sub-HUP157_task-ictal_acq-raw_run-02 | 157 | 77.0 | 1023.991 | 1024 | yes | 3.5e-09 | -17.9 | 157 of 157 | -29.5 | 157 of 157 | -19.8 | 157 of 157 |
| sub-HUP157_task-ictal_acq-raw_run-03 | 157 | 77.0 | 1023.991 | 1024 | yes | 3.8e-09 | -17.7 | 157 of 157 | -24.7 | 157 of 157 | -23.6 | 157 of 157 |
| sub-HUP157_task-ictal_acq-raw_run-04 | 157 | 60.0 | 1023.989 | 1024 | yes | 4.1e-09 | -17.3 | 157 of 157 | -29.4 | 157 of 157 | -23.3 | 157 of 157 |
| sub-HUP157_task-ictal_acq-raw_run-05 | 157 | 60.0 | 1023.989 | 1024 | yes | 4.2e-09 | -18.1 | 157 of 157 | -30.4 | 157 of 157 | -18.3 | 147 of 157 |
| sub-HUP157_task-ictal_acq-raw_run-06 | 157 | 87.0 | 1023.991 | 1024 | yes | 4.5e-09 | -18.0 | 157 of 157 | -26.7 | 157 of 157 | -24.5 | 157 of 157 |
| sub-HUP158_task-ictal_acq-raw_run-01 | 165 | 68.0 | 511.99 | 512 | yes | 1.2e-08 | -17.3 | 165 of 165 | -26.0 | 165 of 165 | -29.1 | 165 of 165 |
| sub-HUP158_task-ictal_acq-raw_run-02 | 165 | 80.0 | 511.991 | 512 | yes | 1.5e-08 | -16.2 | 165 of 165 | -27.0 | 165 of 165 | -29.1 | 165 of 165 |
| sub-HUP158_task-ictal_acq-raw_run-03 | 165 | 295.0 | 511.997 | 512 | yes | 1.0e-08 | -15.5 | 165 of 165 | -24.9 | 165 of 165 | -27.9 | 165 of 165 |
| sub-HUP158_task-ictal_acq-raw_run-04 | 165 | 127.0 | 511.994 | 512 | yes | 6.4e-09 | -16.2 | 165 of 165 | -23.4 | 165 of 165 | -28.3 | 165 of 165 |
| sub-HUP162_task-ictal_acq-raw_run-01 | 169 | 23.0 | 1023.982 | 1024 | yes | 2.6e-09 | -17.8 | 169 of 169 | -33.7 | 169 of 169 | -22.9 | 168 of 169 |
| sub-HUP162_task-ictal_acq-raw_run-02 | 169 | 52.0 | 1023.988 | 1024 | yes | 4.2e-09 | -18.1 | 169 of 169 | -32.4 | 169 of 169 | -21.6 | 169 of 169 |
| sub-HUP162_task-ictal_acq-raw_run-03 | 169 | 68.0 | 1023.99 | 1024 | yes | 4.7e-09 | -18.3 | 169 of 169 | -29.9 | 169 of 169 | -20.2 | 169 of 169 |
| sub-HUP163_task-ictal_acq-raw_run-01 | 150 | 90.0 | 1023.992 | 1024 | yes | 2.4e-09 | -17.2 | 150 of 150 | -42.4 | 150 of 150 | -22.1 | 150 of 150 |
| sub-HUP163_task-ictal_acq-raw_run-02 | 150 | 119.0 | 1023.993 | 1024 | yes | 3.2e-09 | -14.2 | 150 of 150 | -37.6 | 150 of 150 | -18.7 | 150 of 150 |
| sub-HUP163_task-ictal_acq-raw_run-03 | 150 | 69.0 | 1023.99 | 1024 | yes | 4.9e-09 | -17.6 | 150 of 150 | -33.0 | 150 of 150 | -19.7 | 150 of 150 |
| sub-HUP164_task-ictal_acq-raw_run-01 | 159 | 66.0 | 1023.99 | 1024 | yes | 2.6e-09 | -17.5 | 159 of 159 | -33.2 | 159 of 159 | -18.8 | 158 of 159 |
| sub-HUP164_task-ictal_acq-raw_run-02 | 159 | 65.0 | 1023.989 | 1024 | yes | 2.8e-09 | -16.3 | 158 of 159 | -35.8 | 159 of 159 | -18.9 | 158 of 159 |
| sub-HUP164_task-ictal_acq-raw_run-03 | 159 | 83.0 | 1023.991 | 1024 | yes | 4.2e-09 | -16.9 | 159 of 159 | -26.4 | 159 of 159 | -21.6 | 159 of 159 |
| sub-HUP166_task-ictal_acq-raw_run-01 | 146 | 120.0 | 1023.993 | 1024 | yes | 2.4e-09 | -15.6 | 146 of 146 | -38.6 | 146 of 146 | -21.1 | 146 of 146 |
| sub-HUP166_task-ictal_acq-raw_run-02 | 146 | 146.0 | 1023.994 | 1024 | yes | 2.5e-09 | -17.2 | 146 of 146 | -41.8 | 146 of 146 | -20.5 | 146 of 146 |
| sub-HUP171_task-ictal_acq-raw_run-01 | 120 | 48.0 | 511.987 | 512 | yes | 2.4e-09 | -17.8 | 120 of 120 | -30.2 | 120 of 120 | -30.0 | 120 of 120 |
| sub-HUP171_task-ictal_acq-raw_run-02 | 120 | 50.0 | 511.987 | 512 | yes | 2.6e-09 | -18.2 | 120 of 120 | -31.6 | 120 of 120 | -29.0 | 120 of 120 |
| sub-HUP171_task-ictal_acq-raw_run-03 | 120 | 23.0 | 511.981 | 512 | yes | 2.8e-09 | -17.8 | 120 of 120 | -38.8 | 120 of 120 | -30.8 | 120 of 120 |
| sub-HUP171_task-ictal_acq-raw_run-04 | 120 | 46.0 | 511.987 | 512 | yes | 2.5e-09 | -17.3 | 120 of 120 | -31.0 | 120 of 120 | -33.7 | 120 of 120 |
| sub-HUP172_task-ictal_acq-raw_run-01 | 103 | 61.0 | 511.989 | 512 | yes | 1.0e-08 | -17.6 | 103 of 103 | -29.2 | 103 of 103 | -29.0 | 103 of 103 |
| sub-HUP172_task-ictal_acq-raw_run-02 | 103 | 61.0 | 511.989 | 512 | yes | 1.1e-08 | -16.4 | 103 of 103 | -28.0 | 103 of 103 | -27.5 | 103 of 103 |
| sub-HUP172_task-ictal_acq-raw_run-03 | 103 | 64.0 | 511.989 | 512 | yes | 9.7e-09 | -16.8 | 103 of 103 | -25.3 | 103 of 103 | -26.5 | 103 of 103 |
| sub-HUP172_task-ictal_acq-raw_run-04 | 103 | 53.0 | 511.988 | 512 | yes | 1.6e-08 | -16.7 | 103 of 103 | -24.5 | 103 of 103 | -30.4 | 103 of 103 |
| sub-HUP172_task-ictal_acq-raw_run-05 | 103 | 57.0 | 511.988 | 512 | yes | 1.7e-08 | -18.3 | 103 of 103 | -22.0 | 103 of 103 | -30.9 | 103 of 103 |
| sub-HUP177_task-ictal_acq-raw_run-01 | 143 | 20.0 | 511.98 | 512 | yes | 2.7e-09 | -17.3 | 143 of 143 | -36.1 | 143 of 143 | -26.5 | 143 of 143 |
| sub-HUP177_task-ictal_acq-raw_run-02 | 143 | 95.0 | 511.992 | 512 | yes | 2.7e-09 | -17.4 | 143 of 143 | -36.3 | 143 of 143 | -26.5 | 143 of 143 |
| sub-HUP177_task-ictal_acq-raw_run-03 | 143 | 97.0 | 511.992 | 512 | yes | 2.8e-09 | -17.1 | 143 of 143 | -37.7 | 143 of 143 | -26.3 | 143 of 143 |
| sub-HUP181_task-ictal_acq-raw_run-01 | 113 | 365.0 | 511.997 | 512 | yes | 3.6e-09 | -17.4 | 113 of 113 | -31.6 | 113 of 113 | -28.7 | 113 of 113 |
| sub-HUP181_task-ictal_acq-raw_run-02 | 113 | 181.0 | 511.995 | 512 | yes | 4.3e-09 | -18.4 | 113 of 113 | -31.6 | 113 of 113 | -29.9 | 113 of 113 |
| sub-HUP181_task-ictal_acq-raw_run-03 | 113 | 134.0 | 511.994 | 512 | yes | 4.4e-09 | -17.7 | 113 of 113 | -33.5 | 113 of 113 | -31.7 | 113 of 113 |
| sub-HUP181_task-ictal_acq-raw_run-04 | 113 | 230.0 | 511.996 | 512 | yes | 4.4e-09 | -17.6 | 113 of 113 | -30.6 | 113 of 113 | -29.6 | 113 of 113 |
| sub-HUP185_task-ictal_acq-raw_run-01 | 97 | 49.0 | 511.987 | 512 | yes | 3.9e-09 | -17.5 | 97 of 97 | -33.0 | 97 of 97 | -28.6 | 97 of 97 |
| sub-HUP185_task-ictal_acq-raw_run-02 | 97 | 38.0 | 511.985 | 512 | yes | 3.6e-09 | -17.9 | 97 of 97 | -31.9 | 97 of 97 | -30.2 | 97 of 97 |
| sub-HUP185_task-ictal_acq-raw_run-03 | 97 | 20.0 | 511.98 | 512 | yes | 3.5e-09 | -17.2 | 97 of 97 | -30.7 | 97 of 97 | -32.1 | 97 of 97 |
| sub-HUP185_task-ictal_acq-raw_run-04 | 97 | 179.0 | 511.995 | 512 | yes | 3.4e-09 | -17.8 | 97 of 97 | -30.8 | 97 of 97 | -31.6 | 97 of 97 |
| sub-HUP185_task-ictal_acq-raw_run-05 | 97 | 179.0 | 511.995 | 512 | yes | 3.3e-09 | -18.0 | 97 of 97 | -32.4 | 97 of 97 | -32.6 | 97 of 97 |
| sub-HUP185_task-ictal_acq-raw_run-06 | 97 | 73.0 | 511.99 | 512 | yes | 3.8e-09 | -17.4 | 97 of 97 | -32.2 | 97 of 97 | -33.3 | 97 of 97 |
| sub-HUP185_task-ictal_acq-raw_run-08 | 97 | 71.0 | 511.99 | 512 | yes | 3.4e-09 | -18.1 | 97 of 97 | -32.5 | 97 of 97 | -29.3 | 97 of 97 |
| sub-HUP187_task-ictal_acq-raw_run-07 | 72 | 35.0 | 511.985 | 512 | yes | 3.8e-09 | -17.9 | 72 of 72 | -29.7 | 72 of 72 | -33.7 | 72 of 72 |
| sub-HUP187_task-ictal_acq-raw_run-10 | 72 | 126.0 | 511.994 | 512 | yes | 3.5e-09 | -14.7 | 72 of 72 | -35.5 | 72 of 72 | -31.0 | 72 of 72 |
| sub-HUP187_task-ictal_acq-raw_run-11 | 72 | 68.0 | 511.99 | 512 | yes | 3.4e-09 | -16.2 | 72 of 72 | -38.8 | 72 of 72 | -29.6 | 72 of 72 |
| sub-HUP187_task-ictal_acq-raw_run-12 | 72 | 59.0 | 511.989 | 512 | yes | 3.6e-09 | -18.0 | 72 of 72 | -40.4 | 72 of 72 | -32.0 | 72 of 72 |
| sub-HUP187_task-ictal_acq-raw_run-13 | 72 | 68.0 | 511.99 | 512 | yes | 3.4e-09 | -17.8 | 72 of 72 | -41.1 | 72 of 72 | -28.9 | 72 of 72 |
| sub-HUP187_task-ictal_acq-raw_run-14 | 72 | 86.0 | 511.991 | 512 | yes | 3.4e-09 | -17.2 | 72 of 72 | -36.7 | 72 of 72 | -30.8 | 72 of 72 |
| sub-HUP187_task-ictal_acq-raw_run-15 | 72 | 91.0 | 511.992 | 512 | yes | 3.5e-09 | -17.6 | 72 of 72 | -35.8 | 72 of 72 | -28.2 | 72 of 72 |
| sub-HUP187_task-ictal_acq-raw_run-16 | 72 | 67.0 | 511.99 | 512 | yes | 3.6e-09 | -16.9 | 72 of 72 | -30.3 | 72 of 72 | -32.5 | 72 of 72 |
| sub-HUP187_task-ictal_acq-raw_run-17 | 72 | 43.0 | 511.986 | 512 | yes | 4.1e-09 | -14.4 | 69 of 72 | -35.8 | 72 of 72 | -28.8 | 72 of 72 |
| sub-HUP188_task-ictal_acq-raw_run-01 | 125 | 10.0 | 511.975 | 512 | yes | 3.1e-09 | -18.6 | 125 of 125 | -32.9 | 125 of 125 | -39.5 | 125 of 125 |
| sub-HUP188_task-ictal_acq-raw_run-02 | 125 | 5.0 | 511.971 | 512 | yes | 3.2e-09 | -15.7 | 125 of 125 | -19.8 | 123 of 125 | -39.3 | 125 of 125 |
| sub-HUP188_task-ictal_acq-raw_run-03 | 125 | 13.0 | 511.977 | 512 | yes | 3.3e-09 | -17.3 | 125 of 125 | -28.4 | 125 of 125 | -37.0 | 125 of 125 |
| sub-HUP188_task-ictal_acq-raw_run-06 | 125 | 21.0 | 511.98 | 512 | yes | 3.3e-09 | -17.5 | 125 of 125 | -35.6 | 125 of 125 | -29.1 | 125 of 125 |
| sub-HUP188_task-ictal_acq-raw_run-08 | 125 | 13.0 | 511.977 | 512 | yes | 3.0e-09 | -18.9 | 125 of 125 | -33.1 | 125 of 125 | -35.1 | 125 of 125 |
| sub-HUP188_task-ictal_acq-raw_run-09 | 125 | 168.0 | 511.995 | 512 | yes | 3.0e-09 | -18.5 | 125 of 125 | -28.1 | 125 of 125 | -24.0 | 125 of 125 |
| sub-HUP188_task-ictal_acq-raw_run-10 | 125 | 12.0 | 511.976 | 512 | yes | 3.1e-09 | -17.4 | 125 of 125 | -34.2 | 125 of 125 | -39.9 | 125 of 125 |
| sub-HUP190_task-ictal_acq-raw_run-01 | 113 | 94.0 | 1023.992 | 1024 | yes | 3.9e-09 | -17.0 | 113 of 113 | -29.2 | 113 of 113 | -19.9 | 113 of 113 |
| sub-HUP190_task-ictal_acq-raw_run-02 | 113 | 92.0 | 1023.992 | 1024 | yes | 7.0e-09 | -17.6 | 113 of 113 | -31.0 | 113 of 113 | -20.1 | 113 of 113 |
| sub-HUP190_task-ictal_acq-raw_run-03 | 113 | 73.0 | 1023.99 | 1024 | yes | 3.8e-09 | -17.0 | 113 of 113 | -38.2 | 113 of 113 | -19.7 | 113 of 113 |
| sub-HUP191_task-ictal_acq-raw_run-01 | 108 | 17.0 | 511.979 | 512 | yes | 3.0e-09 | -17.8 | 108 of 108 | -31.7 | 108 of 108 | -32.3 | 108 of 108 |
| sub-HUP191_task-ictal_acq-raw_run-02 | 108 | 144.0 | 511.994 | 512 | yes | 5.2e-09 | -17.7 | 108 of 108 | -33.8 | 108 of 108 | -26.8 | 108 of 108 |
| sub-HUP191_task-ictal_acq-raw_run-03 | 108 | 13.0 | 511.977 | 512 | yes | 3.0e-09 | -18.3 | 108 of 108 | -29.7 | 108 of 108 | -32.6 | 108 of 108 |
| sub-HUP191_task-ictal_acq-raw_run-04 | 108 | 28.0 | 511.983 | 512 | yes | 3.6e-09 | -18.0 | 108 of 108 | -28.2 | 108 of 108 | -34.0 | 108 of 108 |
| sub-HUP191_task-ictal_acq-raw_run-05 | 108 | 15.0 | 511.978 | 512 | yes | 2.9e-09 | -19.2 | 108 of 108 | -30.3 | 108 of 108 | -32.3 | 108 of 108 |
| sub-HUP191_task-ictal_acq-raw_run-06 | 108 | 25.0 | 511.982 | 512 | yes | 3.6e-09 | -17.8 | 108 of 108 | -27.9 | 108 of 108 | -32.6 | 108 of 108 |
| sub-HUP191_task-ictal_acq-raw_run-07 | 108 | 28.0 | 511.983 | 512 | yes | 3.9e-09 | -18.1 | 108 of 108 | -30.8 | 108 of 108 | -32.2 | 108 of 108 |
| sub-HUP191_task-ictal_acq-raw_run-08 | 108 | 20.0 | 511.98 | 512 | yes | 3.5e-09 | -17.9 | 108 of 108 | -32.1 | 108 of 108 | -32.6 | 108 of 108 |
| sub-HUP191_task-ictal_acq-raw_run-09 | 108 | 31.0 | 511.983 | 512 | yes | 2.9e-09 | -17.6 | 108 of 108 | -33.0 | 108 of 108 | -32.8 | 108 of 108 |
| sub-HUP191_task-ictal_acq-raw_run-10 | 108 | 25.0 | 511.982 | 512 | yes | 3.0e-09 | -17.2 | 108 of 108 | -32.8 | 108 of 108 | -32.5 | 108 of 108 |
| sub-HUP191_task-ictal_acq-raw_run-11 | 108 | 39.0 | 511.986 | 512 | yes | 3.1e-09 | -17.5 | 108 of 108 | -33.1 | 108 of 108 | -32.3 | 108 of 108 |
| sub-HUP191_task-ictal_acq-raw_run-12 | 108 | 18.0 | 511.979 | 512 | yes | 3.2e-09 | -18.4 | 108 of 108 | -30.4 | 108 of 108 | -32.4 | 108 of 108 |
| sub-HUP191_task-ictal_acq-raw_run-13 | 108 | 45.0 | 511.987 | 512 | yes | 2.9e-09 | -17.6 | 108 of 108 | -33.4 | 108 of 108 | -32.5 | 108 of 108 |
| sub-HUP191_task-ictal_acq-raw_run-14 | 108 | 25.0 | 511.982 | 512 | yes | 3.6e-09 | -17.6 | 108 of 108 | -31.7 | 108 of 108 | -32.0 | 108 of 108 |
| sub-HUP191_task-ictal_acq-raw_run-15 | 108 | 28.0 | 511.983 | 512 | yes | 3.7e-09 | -17.3 | 108 of 108 | -30.9 | 108 of 108 | -33.0 | 108 of 108 |

Python 3.12.15, MNE 1.13.2, numpy 2.5.4, scipy 1.18.1, pandas 3.1.0

The two runs failing the notch test pass the other four tests; their 60 Hz contrast is still negative (-5.1 and -4.9 dB).

**Coverage**: 253 of 253 `acq-raw` runs (25305 of 25305 channels, all samples); 172 of 172 ds004100 ictal sidecars of the
overlapping patients.
