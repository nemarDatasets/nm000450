import argparse
import collections
import math
import re
import sys
from pathlib import Path

import mne
import numpy as np
import pandas as pd
import scipy
import scipy.signal

TEMPLATE_S = 10
N_TEMPLATE_CH = 4
BAND_HZ = (4, 30)
MATCH_R = 0.8
UNIT_TERMS = re.compile(r"micro-?volts?|[µμ]V\b|\buV\b|milli-?volts?|\bmV\b|\bvolts?\b", re.IGNORECASE)


def ncc(x: np.ndarray, tpl: np.ndarray) -> np.ndarray:
    w = len(tpl)
    x = x - x.mean()
    tpl = tpl - tpl.mean()
    num = scipy.signal.fftconvolve(x, tpl[::-1], mode="valid")
    s1 = scipy.signal.fftconvolve(x, np.ones(w), mode="valid")
    s2 = scipy.signal.fftconvolve(x**2, np.ones(w), mode="valid")
    return num / (np.sqrt(np.maximum(s2 - s1**2 / w, 1e-12)) * np.linalg.norm(tpl))


def vhdr_fields(vhdr: Path) -> tuple[set[str], set[str]]:
    resolutions, units, section = set(), set(), None
    for line in vhdr.read_text(encoding="utf-8").splitlines():
        if line.startswith("["):
            section = line.strip()
        elif section == "[Channel Infos]" and line.startswith("Ch") and "=" in line:
            fields = line.split("=", 1)[1].split(",")
            resolutions.add(fields[2] if len(fields) > 2 else "")
            units.add(fields[3] if len(fields) > 3 else "(none)")
    return resolutions, units


def edf_dimensions(edf: Path) -> set[str]:
    with open(edf, "rb") as f:
        ns = int(f.read(256)[252:256])
        labels = f.read(16 * ns).decode("ascii")
        f.seek(256 + ns * (16 + 80))
        dims = f.read(8 * ns).decode("ascii")
    signals = [i for i in range(ns) if labels[16 * i : 16 * i + 16].strip() != "EDF Annotations"]
    return {dims[8 * i : 8 * i + 8].strip() for i in signals}


def read_edfs(ds004100: Path, sub: str) -> dict[str, tuple[float, list[str], np.ndarray]]:
    edfs = {}
    for edf in sorted(ds004100.glob(f"sub-{sub}/*/ieeg/*task-ictal*_ieeg.edf")):
        raw = mne.io.read_raw_edf(edf, preload=True, verbose="error")
        edfs[edf.name] = (raw.info["sfreq"], raw.ch_names, raw.get_data(units="uV"))
    return edfs


def match(raw: mne.io.BaseRaw, edfs: dict) -> dict:
    x, names, fs = raw.get_data(units="uV"), raw.ch_names, raw.info["sfreq"]
    best = {"edf": None, "peak": -1.0}
    for edf_name, (fs_edf, edf_names, y) in edfs.items():
        common = [n for n in names if n in edf_names and "EKG" not in n and "ECG" not in n]
        if not common:
            continue
        xs = x[[names.index(n) for n in common]]
        if int(fs_edf) != round(fs):
            g = math.gcd(int(fs_edf), round(fs))
            xs = scipy.signal.resample_poly(xs, int(fs_edf) // g, round(fs) // g, axis=1)
        w = min(int(TEMPLATE_S * fs_edf), xs.shape[1])
        if w > y.shape[1]:
            continue
        ys = y[[edf_names.index(n) for n in common]]
        top = np.argsort(xs[:, :w].std(1))[::-1][:N_TEMPLATE_CH]
        cc = np.mean([ncc(ys[i], xs[i, :w]) for i in top], axis=0)
        k = int(np.argmax(cc))
        if cc[k] > best["peak"]:
            others = [i for i, n in enumerate(edf_names) if "EKG" not in n and "ECG" not in n]
            best = {"edf": edf_name, "peak": float(cc[k]), "lag": k, "fs": fs_edf, "common": common, "xs": xs,
                    "y": y[others], "y_names": [edf_names[i] for i in others]}
    if best["edf"] is None:
        return {"edf": None}
    k, xs, y, fs_edf = best["lag"], best["xs"], best["y"], best["fs"]
    n = min(xs.shape[1], y.shape[1] - k)
    sos = scipy.signal.butter(4, BAND_HZ, "bandpass", fs=fs_edf, output="sos")
    a = scipy.signal.sosfiltfilt(sos, xs[:, :n], axis=1)
    b_all = scipy.signal.sosfiltfilt(sos, y[:, k : k + n], axis=1)
    same = [best["y_names"].index(c) for c in best["common"]]
    b = b_all[same]
    live = (a.std(1) > 0) & (b.std(1) > 0)
    r = np.array([np.corrcoef(u, v)[0, 1] for u, v in zip(a[live], b[live])])
    slope = np.einsum("ij,ij->i", a[live], b[live]) / np.einsum("ij,ij->i", b[live], b[live])
    za = (a - a.mean(1, keepdims=True)) / np.maximum(a.std(1, keepdims=True), 1e-12)
    zb = (b_all - b_all.mean(1, keepdims=True)) / np.maximum(b_all.std(1, keepdims=True), 1e-12)
    rmat = za @ zb.T / n  # shape: (common nm000450 channels, ds004100 channels)
    best_j = rmat.argmax(1)
    names_best = [best["y_names"][j] for j in best_j]
    r_best = rmat[np.arange(len(best_j)), best_j]
    r_same = rmat[np.arange(len(same)), same]
    other_label = [i for i in range(len(same)) if r_best[i] >= MATCH_R > r_same[i]]
    return {"edf": best["edf"], "lag_s": k / fs_edf, "overlap_s": n / fs_edf, "n_ch": int(live.sum()),
            "r": float(np.median(r)), "slope": float(np.median(slope)), "r_best_any": float(np.median(r_best)),
            "n_other_label": len(other_label),
            "pairs": [(best["common"][i], names_best[i], r_best[i], r_same[i]) for i in other_label]}


def text_hits(path: Path) -> list[str]:
    text = re.sub(r"\s+", " ", path.read_text(encoding="utf-8", errors="replace"))
    return [text[max(0, m.start() - 60) : m.end() + 60] for m in UNIT_TERMS.finditer(text)]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("nm000450", type=Path, help="nm000450 dataset root")
    parser.add_argument("ds004100", type=Path, help="OpenNeuro ds004100 dataset root")
    parser.add_argument("--texts", type=Path, nargs="*", default=[], help="source texts searched for unit terms")
    args = parser.parse_args()

    for path in args.texts:
        hits = text_hits(path)
        print(f"- `{path.name}`: {len(hits)} unit-term hits" + "".join(f"\n  - ...{h}..." for h in hits))

    rows, dims, unit_rows, pairs = [], collections.Counter(), collections.Counter(), {}
    for sub_dir in sorted(args.nm000450.glob("sub-*")):
        sub = sub_dir.name.removeprefix("sub-")
        edfs = read_edfs(args.ds004100, sub)
        for edf in sorted(args.ds004100.glob(f"sub-{sub}/*/ieeg/*task-ictal*_ieeg.edf")):
            dims[", ".join(sorted(edf_dimensions(edf)))] += 1
        for vhdr in sorted(sub_dir.glob("ieeg/*acq-raw*_ieeg.vhdr")):
            stem = str(vhdr).removesuffix("_ieeg.vhdr")
            tsv = pd.read_csv(f"{stem}_channels.tsv", sep="\t", keep_default_na=False)
            unit_rows.update(tsv["units"])
            resolutions, units = vhdr_fields(vhdr)
            raw = mne.io.read_raw_brainvision(vhdr, preload=True, verbose="error")
            n = int(raw.info["sfreq"])
            stored = np.fromfile(f"{stem}_ieeg.eeg", dtype="<f4", count=n * len(raw.ch_names))
            stored = stored.reshape(n, len(raw.ch_names)).T
            read = raw.get_data(stop=n)
            nonzero = stored != 0
            scale = sorted({float(f"{v:.6g}") for v in read[nonzero] / stored[nonzero]})
            m = match(raw, edfs) if edfs else {"edf": None}
            m["matched"] = m["edf"] is not None and m["r"] >= MATCH_R
            pairs[Path(stem).name] = m.pop("pairs", [])
            rows.append({"sub": sub, "run": Path(stem).name, "rows": len(tsv),
                         "units": ", ".join(f"{u} x{c}" for u, c in tsv["units"].value_counts().items()),
                         "resolution": ", ".join(sorted(resolutions)), "unit_field": ", ".join(sorted(units)),
                         "scale": ", ".join(f"{s:g}" for s in scale), "n_edfs": len(edfs), **m})
            print(rows[-1], file=sys.stderr, flush=True)
    df = pd.DataFrame(rows)
    hit = df[df.matched]
    other = df[~df.matched & df.edf.notna() & (df.n_other_label > 0)]

    print(f"\nds004100 ictal EDFs read: {sum(dims.values())}; EDF header physical dimension of the signals: "
          f"{dict(dims)}\n")
    print("| subject | acq-raw runs | channels.tsv rows | ds004100 ictal EDFs | runs matched | median r (4-30 Hz) "
          "| slope nm000450/ds004100 (4-30 Hz) |")
    print("|---|---|---|---|---|---|---|")
    for sub, g in df.groupby("sub"):
        h = g[g.matched]
        r = f"{h.r.min():.2f}-{h.r.max():.2f}" if len(h) else "-"
        s = f"{h.slope.min():.2f}-{h.slope.max():.2f}" if len(h) else "-"
        print(f"| {sub} | {len(g)} | {g.rows.sum()} | {g.n_edfs.iloc[0]} | {len(h)} | {r} | {s} |")
    print(f"| all | {len(df)} | {df.rows.sum()} | {sum(dims.values())} | {len(hit)} | {hit.r.min():.2f}-{hit.r.max():.2f} "
          f"| {hit.slope.min():.2f}-{hit.slope.max():.2f} (median {hit.slope.median():.2f}) |")
    print(f"\nRuns without a ds004100 ictal EDF of the same patient: {(df.n_edfs == 0).sum()} "
          f"({', '.join(sorted(df[df.n_edfs == 0]['sub'].unique()))})")
    print(f"Runs with an EDF, not matched: {(~df.matched & (df.n_edfs > 0)).sum()}; of these, runs with >= 1 channel "
          f"whose best-correlated ds004100 channel has another label at r >= {MATCH_R}: {len(other)} "
          f"({', '.join(other.run)})")
    print(f"channels.tsv units over all rows: {dict(unit_rows)}")
    print(f".vhdr resolution field: {sorted(set(df.resolution))}; unit field: {sorted(set(df.unit_field))}; "
          f"MNE get_data / stored (first second): {sorted(set(df.scale))}")

    print("\n| run | rows | channels.tsv units | .vhdr resolution / unit | MNE get_data / stored | ds004100 EDF | lag (s) "
          "| overlap (s) | channels | median r same label (4-30 Hz) | slope | median r best any label "
          "| channels best-matched to another label | matched |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for row in df.itertuples():
        head = f"| {row.run} | {row.rows} | {row.units} | {row.resolution} / {row.unit_field} | {row.scale} "
        if row.edf is None or pd.isna(row.edf):
            print(head + "| none | - | - | - | - | - | - | - | no |")
        else:
            print(head + f"| {row.edf} | {row.lag_s:.2f} | {row.overlap_s:.1f} | {row.n_ch:.0f} | {row.r:.2f} "
                  f"| {row.slope:.2f} | {row.r_best_any:.2f} | {row.n_other_label:.0f} | {'yes' if row.matched else 'no'} |")

    for run in other.run:
        print(f"\n{run}: channels whose best-correlated ds004100 channel (4-30 Hz) has another label")
        print("| nm000450 channel | best ds004100 channel | r | r with same label |")
        print("|---|---|---|---|")
        for a, b, r_best, r_same in pairs[run]:
            print(f"| {a} | {b} | {r_best:.2f} | {r_same:.2f} |")
    print(f"\nPython {sys.version.split()[0]}, MNE {mne.__version__}, numpy {np.__version__}, "
          f"scipy {scipy.__version__}, pandas {pd.__version__}")


if __name__ == "__main__":
    main()
