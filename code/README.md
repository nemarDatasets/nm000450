# Conversion and checks

`b3w13_convert_severity.py` and `b3w13_common.py` document the initial CSV and seizure table conversion. See [PATHS.md](PATHS.md) for workspace configuration. The converter requires NumPy, pandas and an Excel reader. Its original output included upstream files and preliminary metadata. See the root CHANGES for subsequent edits.

The scripts and reports under `receipts/` document the filter and unit checks. The matching script and JSON report in this directory document the comparison with OpenNeuro ds004100. Only selected coordinates were transferred. Channel types remain MISC.
