# Conversion code (added Oct 2026)

- `b3w13_convert_severity.py`: the converter that built this dataset from Pennsieve 326 v1 (release CSVs and the seizure
  table), as run for the first upload (campaign harness copy; its absolute paths are those of the conversion workspace).
- `b3w13_common.py`: its BrainVision/JSON/TSV helpers (`write_bv`, `read_bv`, `wjson`, `wtsv`).

Later changes were text-only and are listed in `CHANGES` and the README; they were not made by re-running the converter.

## Shipped helpers and provenance (close-out, 3 Nov 2026)

Conversion scripts: `code/b3w13_convert_severity.py`.

Third-party Python packages imported (not shipped): `mne`, `numpy`, `pandas`, `scipy`. Every other import resolves to the Python standard library or to a file in this `code/` folder.

The scripts contain absolute paths of the conversion environment; `PATHS.md` lists each one and what to use instead. The scripts themselves are unchanged.
