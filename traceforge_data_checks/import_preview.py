"""Compare an incoming CSV with a snapshot of its destination."""

import argparse
import csv
from collections import defaultdict
from datetime import date
import json
import re
import sys


def read_rows(path, delimiter, required):
    with open(path, encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, delimiter=delimiter, strict=True)
        header = next(reader, [])
        if not header or "" in header or len(set(header)) != len(header):
            raise ValueError(f"{path}: expected distinct nonempty column names")
        missing = set(required) - set(header)
        if missing:
            raise ValueError(f"{path}: missing columns {', '.join(sorted(missing))}")
        rows = []
        while True:
            first_line = reader.line_num + 1
            values = next(reader, None)
            if values is None:
                break
            if not values:
                continue
            if len(values) != len(header):
                raise ValueError(f"{path}, line {first_line}: wrong number of fields")
            rows.append((first_line, dict(zip(header, values))))
    return header, rows


def ambiguous_date(value):
    match = re.fullmatch(r"(\d{1,2})([/.-])(\d{1,2})\2(\d{4}|\d{2})", value.strip())
    if not match:
        return False
    first, second = int(match[1]), int(match[3])
    year = int(match[4]) + (2000 if len(match[4]) == 2 else 0)
    try:
        return date(year, first, second) != date(year, second, first)
    except ValueError:
        return False


def index_rows(rows, key, side, issues):
    index = defaultdict(list)
    for line, row in rows:
        value = row[key]
        if not value.strip():
            issues.append({"kind": "blank_key", "input": side, "lines": [line]})
            continue
        index[value].append((line, row))
    for value, matches in index.items():
        if len(matches) > 1:
            issues.append({
                "kind": "duplicate_key", "key": value, "input": side,
                "lines": [line for line, _ in matches],
            })
    return index


def preview(baseline, incoming, key, delimiter=",", date_columns=()):
    old_fields, old_rows = read_rows(baseline, delimiter, [key])
    new_fields, new_rows = read_rows(incoming, delimiter, [key, *date_columns])
    unknown = set(new_fields) - set(old_fields)
    if unknown:
        raise ValueError(f"incoming columns absent from baseline: {', '.join(sorted(unknown))}")
    issues = []
    previous = index_rows(old_rows, key, "baseline", issues)
    proposed = index_rows(new_rows, key, "incoming", issues)
    report = {"new": [], "changed": [], "unchanged": 0, "blocked": [], "issues": issues}
    for line, row in new_rows:
        value = row[key]
        ambiguous = []
        for column in date_columns:
            if ambiguous_date(row[column]):
                ambiguous.append(column)
                issues.append({
                    "kind": "ambiguous_date", "input": "incoming", "lines": [line],
                    "column": column, "value": row[column],
                })
        reasons = []
        if not value.strip():
            reasons.append("blank_key")
        if len(proposed.get(value, ())) > 1 or len(previous.get(value, ())) > 1:
            reasons.append("duplicate_key")
        if ambiguous:
            reasons.append("ambiguous_date")
        entry = {"line": line, "key": value}
        if reasons:
            report["blocked"].append({**entry, "reasons": reasons})
            continue
        if value not in previous:
            report["new"].append({**entry, "values": row})
            continue
        old_row = previous[value][0][1]
        changes = {
            column: {"before": old_row[column], "after": row[column]}
            for column in new_fields if old_row[column] != row[column]
        }
        if changes:
            report["changed"].append({**entry, "changes": changes})
        else:
            report["unchanged"] += 1
    report["summary"] = {
        "baseline_rows": len(old_rows), "incoming_rows": len(new_rows),
        "new": len(report["new"]), "changed": len(report["changed"]),
        "unchanged": report["unchanged"], "blocked": len(report["blocked"]),
        "issues": len(issues),
    }
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline")
    parser.add_argument("incoming")
    parser.add_argument("--key", required=True)
    parser.add_argument("--delimiter", default=",")
    parser.add_argument("--date-column", action="append", default=[])
    args = parser.parse_args()
    try:
        report = preview(args.baseline, args.incoming, args.key, args.delimiter, args.date_column)
    except (OSError, ValueError, TypeError, csv.Error) as error:
        print(f"import-preview: {error}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2))
    return int(bool(report["issues"]))
