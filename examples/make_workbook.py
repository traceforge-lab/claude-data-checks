"""Create a small, deliberately failing workbook for the example contract."""

import argparse
from pathlib import Path

from openpyxl import Workbook


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Inventory"
    for row in [("SKU", "Quantity"), ("A01", 8), ("A01", -3), ("C05", 5), ("Total", 99)]:
        sheet.append(row)
    with args.output.open("xb") as stream:
        workbook.save(stream)


if __name__ == "__main__":
    main()
