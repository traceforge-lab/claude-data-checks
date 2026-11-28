"""Validate a local XLSX workbook against a JSON contract."""

import argparse
from decimal import Decimal
import json
from pathlib import Path
import sys
from zipfile import BadZipFile

from defusedxml.common import DefusedXmlException
from openpyxl import load_workbook
from openpyxl.utils.cell import get_column_letter, range_boundaries
from openpyxl.utils.exceptions import InvalidFileException
from xml.etree.ElementTree import ParseError


def number(value):
    if type(value) not in (int, float, Decimal):
        return None
    decimal = Decimal(str(value))
    return decimal if decimal.is_finite() else None


def coordinates(address):
    if not isinstance(address, str):
        raise ValueError("a cell or range address must be a string")
    left, top, right, bottom = range_boundaries(address)
    if not all((left, top, right, bottom)) or not (
        1 <= left <= right <= 16384 and 1 <= top <= bottom <= 1048576
    ):
        raise ValueError(f"invalid XLSX cell or range: {address}")
    return left, top, right, bottom


def cells(sheet, address):
    left, top, right, bottom = coordinates(address)
    if left != right:
        raise ValueError(f"expected a single-column range: {address}")
    values = sheet.iter_rows(
        min_col=left, max_col=left, min_row=top, max_row=bottom, values_only=True,
    )
    for row in range(top, bottom + 1):
        (value,) = next(values, (None,))
        yield f"{get_column_letter(left)}{row}", value


def validate(sheet, rules):
    if not isinstance(rules, list) or not rules:
        raise ValueError("rules must be a nonempty list")
    failures = []

    def report(rule, cell, actual, expected, **details):
        failures.append({"rule": rule, "cell": cell, "actual": actual,
                         "expected": expected, **details})

    for rule in rules:
        if not isinstance(rule, dict):
            raise ValueError("each rule must be an object")
        kind = rule.get("type")
        address = rule.get("range")
        if kind == "unique":
            seen = {}
            for cell, value in cells(sheet, address):
                if value is None or (isinstance(value, str) and not value.strip()):
                    report(kind, cell, value, "nonblank reference")
                    continue
                identity = ("number", number(value)) if number(value) is not None else (type(value), value)
                if identity in seen:
                    report(kind, cell, value, "unique reference", first_cell=seen[identity])
                else:
                    seen[identity] = cell
        elif kind == "between":
            minimum, maximum = number(rule.get("min")), number(rule.get("max"))
            if minimum is None or maximum is None or minimum > maximum:
                raise ValueError("between requires finite numeric min and max, with min <= max")
            for cell, value in cells(sheet, address):
                decimal = number(value)
                if decimal is None or not minimum <= decimal <= maximum:
                    report(kind, cell, value, {"min": str(minimum), "max": str(maximum)})
        elif kind == "sum_equals":
            total_cell = rule.get("total")
            left, top, right, bottom = coordinates(total_cell)
            if (left, top) != (right, bottom):
                raise ValueError("sum_equals total must be a single cell")
            total_cell = f"{get_column_letter(left)}{top}"
            range_left, range_top, _, range_bottom = coordinates(address)
            if left == range_left and range_top <= top <= range_bottom:
                raise ValueError("sum_equals total must be outside the summed range")
            tolerance = number(rule.get("tolerance", 0))
            if tolerance is None or tolerance < 0:
                raise ValueError("sum_equals tolerance must be finite and nonnegative")
            start = len(failures)
            computed = Decimal(0)
            for cell, value in cells(sheet, address):
                decimal = number(value)
                if decimal is None:
                    report(kind, cell, value, "numeric value or cached formula result")
                else:
                    computed += decimal
            actual = sheet[total_cell].value
            decimal = number(actual)
            if decimal is None:
                report(kind, total_cell, actual, "numeric total or cached formula result")
            elif len(failures) == start and abs(decimal - computed) > tolerance:
                report(kind, total_cell, actual, str(computed), source_range=address,
                       tolerance=str(tolerance))
        else:
            raise ValueError(f"unknown rule type: {kind!r}")
    return failures


def check(workbook_path, contract):
    if not isinstance(contract, dict) or not isinstance(contract.get("sheet"), str):
        raise ValueError("contract must specify the sheet name")
    workbook = load_workbook(workbook_path, read_only=True, data_only=True, keep_links=False)
    try:
        sheet_name = contract["sheet"]
        if sheet_name not in workbook.sheetnames:
            raise ValueError(f"worksheet not found: {sheet_name}")
        sheet = workbook[sheet_name]
        # Stream the requested ranges even if producer metadata understates the dimensions.
        sheet.reset_dimensions()
        failures = validate(sheet, contract.get("rules"))
        return {"sheet": sheet_name, "passed": not failures, "failures": failures}
    finally:
        workbook.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workbook")
    parser.add_argument("contract", type=Path)
    args = parser.parse_args()
    try:
        if Path(args.workbook).suffix.lower() != ".xlsx":
            raise ValueError("workbook must be an .xlsx file")
        contract = json.loads(args.contract.read_text(encoding="utf-8-sig"), parse_float=Decimal)
        result = check(args.workbook, contract)
    except (OSError, BadZipFile, InvalidFileException, ParseError,
            DefusedXmlException, KeyError, ValueError) as error:
        print(f"sheet-contract: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, default=str))
    return int(not result["passed"])
