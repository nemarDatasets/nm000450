import argparse
import json
import sys
from pathlib import Path

import mne
import numpy as np
import pandas as pd
import scipy
import scipy.signal

# penn-cnt/Pattnaik-seizure-severity ba9be01, code/01-get_ictal_clips.py lines 19-20, 27, 100-105
NOTCH_HZ, NOTCH_Q = 60.0, 30.0
BAND_ORDER, BAND_HZ = 3, (1, 120)
PREICTAL_USEC = 30e6
NOMINAL_FS = (500, 512, 1024)  # paper 2.2
WELCH_S = 10
CAR_MAX = 1e-5
TESTS = {  # name: (bands, reference bands, pass if contrast <= dB)
    "notch": ([(59.5, 60.5)], [(57, 59), (61, 63)], -6),
    "low edge": ([(0.1, 0.5)], [(2, 5)], -10),
    "high edge": ([(150, 200)], [(100, 110)], -10),
}


def band_mean(f: np.ndarray, p: np.ndarray, bands: list[tuple[float, float]]) -> np.ndarray:
    sel = np.zeros(len(f), dtype=bool)
    for lo, hi in bands:
        sel |= (f >= lo) & (f <= hi)
    return p[..., sel].mean(-1)


def contrast_db(f: np.ndarray, p: np.ndarray, test: str) -> np.ndarray:
    bands, ref, _ = TESTS[test]
    with np.errstate(divide="ignore", invalid="ignore"):
        return 10 * np.log10(band_mean(f, p, bands) / band_mean(f, p, ref))


def code_power_gain(fs: float) -> tuple[np.ndarray, np.ndarray]:
    f = np.arange(0, fs / 2, 1 / WELCH_S)
    b, a = scipy.signal.iirnotch(NOTCH_HZ, NOTCH_Q, fs)
    bb, ba = scipy.signal.butter(BAND_ORDER, BAND_HZ, btype="bandpass", fs=fs)
    h = scipy.signal.freqz(b, a, worN=f, fs=fs)[1] * scipy.signal.freqz(bb, ba, worN=f, fs=fs)[1]
    return f, np.abs(h) ** 4  # filtfilt: amplitude |H|^2, power |H|^4


def code_time_axis(eec: float, end: float, fs_nominal: int) -> tuple[int, float]:
    # 01-get_ictal_clips.py lines 53-74, 114: ictal samples of a linspace over the rounded-up clip
    duration_usec = np.ceil(((end * 1e6 - eec * 1e6) + PREICTAL_USEC) / 1e6) * 1e6
    start_usec = eec * 1e6 - PREICTAL_USEC
    n_total = round(duration_usec / 1e6 * fs_nominal)
    t_sec = np.linspace(start_usec, start_usec + duration_usec, n_total) / 1e6
    ictal = pd.to_timedelta(t_sec, unit="s") > pd.to_timedelta(eec, unit="s")
    return int(ictal.sum()), float(t_sec[ictal][0])


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("nm000450", type=Path, help="nm000450 dataset root")
    parser.add_argument("ds004100", type=Path, help="OpenNeuro ds004100 dataset root")
    args = parser.parse_args()
    root = args.nm000450

    scans = pd.concat(
        [pd.read_csv(p, sep="\t", keep_default_na=False) for p in sorted(root.glob("sub-*/sub-*_scans.tsv"))]
    ).set_index("filename")
    rows = []
    for vhdr in sorted(root.glob("sub-*/ieeg/*_task-ictal_acq-raw_*_ieeg.vhdr")):
        scan = scans.loc[f"ieeg/{vhdr.name}"]
        sidecar = json.loads(Path(str(vhdr).replace(".vhdr", ".json")).read_text(encoding="utf-8"))
        raw = mne.io.read_raw_brainvision(vhdr, preload=True, verbose="error")
        x, fs = raw.get_data(), raw.info["sfreq"]  # shape: (channels, samples)
        fs_nominal = min(NOMINAL_FS, key=lambda v: abs(v - fs))
        n_code, t0_code = code_time_axis(float(scan.eec_s), float(scan.end_s), fs_nominal)
        rms = np.sqrt(np.mean(x**2, axis=1))
        f, p = scipy.signal.welch(x, fs=fs, nperseg=min(x.shape[1], round(WELCH_S * fs)), axis=-1)
        row = {
            "run": vhdr.name.removesuffix("_ieeg.vhdr"),
            "channels": x.shape[0],
            "duration_s": x.shape[1] / fs,
            "json_fs": sidecar["SamplingFrequency"],
            "fs_nominal": fs_nominal,
            "nonfinite": int((~np.isfinite(x)).sum()),
            "n_match": n_code == x.shape[1] == int(scan.n_samples),
            "t0_diff_s": abs(t0_code - float(scan.clip_start_ieeg_org_s)),
            "car": np.sqrt(np.mean(x.mean(0) ** 2)) / np.median(rms),
        }
        for test, (bands, _, threshold) in TESTS.items():
            if max(hi for _, hi in bands) > fs / 2:
                row[test], row[f"{test} channels"] = np.nan, 0
                continue
            row[test] = float(contrast_db(f, p.mean(0), test))
            row[f"{test} channels"] = int((contrast_db(f, p, test) <= threshold).sum())
        rows.append(row)
        print(row, file=sys.stderr, flush=True)
    df = pd.DataFrame(rows)
    df["timing ok"] = df.n_match & (df.t0_diff_s <= 1e-6)
    df["car ok"] = df.car < CAR_MAX
    for test, (_, _, threshold) in TESTS.items():
        df[f"{test} ok"] = df[test] <= threshold
    oks = [c for c in df.columns if c.endswith(" ok")]
    n_ch = df.channels.sum()

    print(f"acq-raw runs: {len(df)}; channels: {n_ch}; non-finite samples: {df.nonfinite.sum()}; "
          f"duration {df.duration_s.min():.1f}-{df.duration_s.max():.1f} s; "
          f"nominal rate (Hz): {df.fs_nominal.value_counts().sort_index().to_dict()}\n")
    print("| test | criterion | code's filters on a flat spectrum | runs passing | run statistic min / median / max "
          "| channels passing |")
    print("|---|---|---|---|---|---|")
    print(f"| time axis | sample count == code's, first-sample time within 1 us of code's | - "
          f"| {df['timing ok'].sum()} of {len(df)} | max first-sample difference {df.t0_diff_s.max():.1e} s | - |")
    print(f"| common average | RMS of across-channel mean / median channel RMS < {CAR_MAX:g} | 0 "
          f"| {df['car ok'].sum()} of {len(df)} | {df.car.min():.1e} / {df.car.median():.1e} / {df.car.max():.1e} | - |")
    for test, (bands, ref, threshold) in TESTS.items():
        gain = " / ".join(f"{float(contrast_db(*code_power_gain(fs), test)):.1f}" for fs in NOMINAL_FS)
        valid = df[test].notna()
        print(f"| {test} | mean PSD {bands} Hz vs {ref} Hz <= {threshold} dB | {gain} dB (500 / 512 / 1024 Hz) "
              f"| {df[f'{test} ok'].sum()} of {valid.sum()} ({len(df) - valid.sum()} above Nyquist) "
              f"| {df[test].min():.1f} / {df[test].median():.1f} / {df[test].max():.1f} dB "
              f"| {df[f'{test} channels'].sum()} of {df.channels[valid].sum()} |")
    print(f"\nRuns passing all five tests: {df[oks].all(axis=1).sum()} of {len(df)}; failing any: "
          f"{', '.join(df.run[~df[oks].all(axis=1)]) or 'none'}")
    for fs in NOMINAL_FS:
        f, g = code_power_gain(fs)
        g_db = 10 * np.log10(g[(f >= 4) & (f <= 30)])
        print(f"Code's filter chain gain over 4-30 Hz at {fs} Hz: {g_db.min():.4f} to {g_db.max():.4f} dB")

    sidecars = [json.loads(p.read_text(encoding="utf-8")) for sub in sorted(root.glob("sub-*"))
                for p in sorted(args.ds004100.glob(f"{sub.name}/*/ieeg/*task-ictal*_ieeg.json"))]
    stated = pd.Series([(s.get("iEEGReference"), s.get("SoftwareFilters")) for s in sidecars]).value_counts()
    print(f"ds004100 ictal ieeg.json of these patients: {len(sidecars)}; (iEEGReference, SoftwareFilters): "
          f"{stated.to_dict()}")

    print("\n| run | channels | duration (s) | ieeg.json rate | nominal rate | time axis | common average ratio "
          + "".join(f"| {t} (dB) | {t} channels " for t in TESTS) + "|")
    print("|---" * (7 + 2 * len(TESTS)) + "|")
    for _, r in df.iterrows():
        print(f"| {r.run} | {r.channels} | {r.duration_s:.1f} | {r.json_fs} | {r.fs_nominal} "
              f"| {'yes' if r['timing ok'] else 'no'} | {r.car:.1e} "
              + "".join(f"| {r[t]:.1f} | {r[f'{t} channels']} of {r.channels} " for t in TESTS) + "|")
    print(f"\nPython {sys.version.split()[0]}, MNE {mne.__version__}, numpy {np.__version__}, "
          f"scipy {scipy.__version__}, pandas {pd.__version__}")


if __name__ == "__main__":
    main()
