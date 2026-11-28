# Claude Data Checks

The plugins now have independent repositories. Use [ImportPreview](https://github.com/traceforge-lab/import-preview) and [SheetContract](https://github.com/traceforge-lab/sheet-contract) for new installations.

Two Claude Code plugins and Python commands for reviewing data before it changes. Both tools read local files and write a JSON report to stdout. They work in Claude Code or directly from the terminal.

| Plugin | Command | What it checks |
| --- | --- | --- |
| ImportPreview | `import-preview` | New, changed, and unchanged CSV rows, missing or duplicate keys, and dates with ambiguous month/day order |
| SheetContract | `sheet-contract` | Unique references, inclusive numeric bounds, and reconciliation of an XLSX total |

## Project directory

This repository is the combined distribution. Prefer the standalone repositories for new installations; the instructions below remain available for the combined package.

```mermaid
flowchart TD
 A[Local data] --> B[CSV preview]
 A --> C[XLSX contract checks]
 B --> D[JSON findings for review]
 C --> D
```

The documented examples contain three blocked CSV rows and three spreadsheet findings, respectively. These are fixture expectations, not independently measured performance results. See the standalone plugin repositories for their comparison scenarios.

## Install

Use Python 3.10 or newer. Install the commands into a virtual environment and keep that environment active when starting Claude Code. You can also use `pipx install .` for a persistent command on your PATH.

```sh
git clone https://github.com/traceforge-lab/claude-data-checks.git
cd claude-data-checks
python -m pip install .
```

In Claude Code, add the GitHub marketplace and install the plugins.

```text
/plugin marketplace add traceforge-lab/claude-data-checks
/plugin install import-preview@claude-data-checks
/plugin install sheet-contract@claude-data-checks
/reload-plugins
```

For a local checkout or extracted archive, install the Python package from its root and use `/plugin marketplace add ./` from the same directory.

Then run `/import-preview:compare` or `/sheet-contract:check` and provide the local file paths.

## Try ImportPreview

```sh
import-preview examples/baseline.csv examples/incoming.csv --key sku --date-column received
```

The example reports one new row, one update, one unchanged row, and three blocked rows. One has an ambiguous date and two share a key. Line numbers refer to the first physical line of each record, including records with quoted newlines. Both files must be UTF-8, optionally with a BOM. Use `--delimiter ";"` for semicolon-delimited files and repeat `--date-column` for each field to check.

Keys and values are compared as exact text. For example, `12.00` and `12,00` are reported as a change. Incoming columns can be a subset of the baseline fields. A row absent from the incoming file is left out of the preview. The report includes raw source values and should be kept local when those values are sensitive.

## Try SheetContract

```sh
python examples/make_workbook.py inventory-demo.xlsx
sheet-contract inventory-demo.xlsx examples/inventory.json
```

The example reports a duplicate at `A3`, an out-of-range quantity at `B3`, and a mismatch at `B5`. Commit the JSON contract alongside the process that produces or reviews the workbook.

- Set `sheet` to the exact worksheet name and use explicit single-column ranges such as `A2:A4`.
- `unique` requires each value to be present and distinct.
- `between` requires numeric cells between `min` and `max`, inclusive.
- `sum_equals` compares the range sum with the cell in `total`. Set `tolerance` if rounding is expected. The default tolerance is zero.

SheetContract uses the values saved in the workbook. For calculated cells, recalculate and save the workbook in Excel or LibreOffice first. A formula with no cached numeric value in a numeric rule produces a finding.

Both commands return 0 for a clean result, 1 for findings, and 2 for input or configuration errors. Redirect stdout to keep a JSON report.

## Contribute

Open an issue with a minimal, synthetic example if you encounter a format or rule the tools should handle. For a pull request, include a regression test and run `python -m unittest discover -s tests -v`. Use `claude plugin validate .` to verify the marketplace metadata.

MIT licensed.
