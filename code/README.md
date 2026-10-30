# Conversion code (added Oct 2026)

- `b3w13_convert_severity.py`: the converter that built this dataset from Pennsieve 326 v1 (release CSVs and the seizure
  table), as run for the first upload (campaign harness copy; its absolute paths are those of the conversion workspace).
- `b3w13_common.py`: its BrainVision/JSON/TSV helpers (`write_bv`, `read_bv`, `wjson`, `wtsv`).

Later changes were text-only and are listed in `CHANGES` and the README; they were not made by re-running the converter.
