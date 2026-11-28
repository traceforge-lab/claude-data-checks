<!-- traceforge:header:start -->
<p align="center"><img src=".github/assets/banner.svg" alt="Claude Data Checks: Combined distribution of ImportPreview and SheetContract. New installations should use the standalone repositories." width="100%"></p>

<p align="center">
  <a href="https://github.com/traceforge-lab/claude-data-checks/actions/workflows/ci.yml"><img src="https://github.com/traceforge-lab/claude-data-checks/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue" alt="License: MIT"></a>
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white" alt="Python 3.10+">
  <a href="#install"><img src="https://img.shields.io/badge/Claude%20Code-plugin-D97757?logo=claude&logoColor=white" alt="Claude Code plugin"></a>
  <img src="https://img.shields.io/badge/status-legacy-FBB315" alt="Status: legacy">
</p>

<p align="center"><a href="#project-directory">Project directory</a> · <a href="#install">Install</a> · <a href="#try-importpreview">Try ImportPreview</a> · <a href="#try-sheetcontract">Try SheetContract</a> · <a href="#support">Support</a></p>
<!-- traceforge:header:end -->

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

<!-- traceforge:footer:start -->

## Project layout

| Path | Contents |
| --- | --- |
| [`.claude-plugin/`](.claude-plugin) | Claude Code marketplace manifest |
| [`.github/`](.github) | CI workflows, issue and pull request templates |
| [`examples/`](examples) | Runnable examples and fixtures used in this README |
| [`plugins/import-preview/`](plugins/import-preview) | Claude Code plugin: manifest, skills, and its README |
| [`plugins/sheet-contract/`](plugins/sheet-contract) | Claude Code plugin: manifest, skills, and its README |
| [`tests/`](tests) | Test suite |
| [`traceforge_data_checks/`](traceforge_data_checks) | Python package with both commands |
| [`pyproject.toml`](pyproject.toml) | Python package metadata |

## Support

Questions, bugs and ideas are welcome in English or Portuguese.

- 🐞 [Report a bug or request a feature](https://github.com/traceforge-lab/claude-data-checks/issues/new/choose)
- 🤝 [Contributing guide](CONTRIBUTING.md) · [Code of conduct](CODE_OF_CONDUCT.md)
- 🔒 [Security policy](SECURITY.md). Report vulnerabilities privately; never in a public issue.

## More from TraceForge Lab

| Project | What it does |
| --- | --- |
| [**ImportPreview**](https://github.com/traceforge-lab/import-preview) | Previews inserts, updates, duplicate keys and ambiguous dates before you import a CSV. |
| [**SheetContract**](https://github.com/traceforge-lab/sheet-contract) | Checks XLSX data against a versioned contract and reports every failure with its cell address. |
| [**UpgradeReplay**](https://github.com/traceforge-lab/upgrade-replay) | Replays an upgrade on data created by the previous version and compares the business results. |
| [**ProofGate**](https://github.com/traceforge-lab/proof-gate) | Stops Claude Code from claiming tests pass or a bug is fixed unless a check ran after the last edit and succeeded. |
| [**VerifyStamp**](https://github.com/traceforge-lab/verify-stamp) | Shows which verification results still apply to the code in your Git worktree, and marks the rest stale. |

→ [All TraceForge Lab projects](https://github.com/traceforge-lab)

## License

Released under the [MIT](LICENSE) license.

---

<p align="center"><sub>Maintained by <a href="https://github.com/traceforge-lab">TraceForge Lab</a> · Claude Data Checks</sub></p>
<!-- traceforge:footer:end -->
