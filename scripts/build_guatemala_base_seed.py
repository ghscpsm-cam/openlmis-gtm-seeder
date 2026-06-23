#!/usr/bin/env python3
"""Build the Guatemala base seed set from the client master workbooks."""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import shutil
from collections import OrderedDict
from pathlib import Path

from openpyxl import load_workbook


BASE_ENTITIES = [
    "Programs",
    "OrderableDisplayCategories",
    "FacilityTypes",
    "GeographicLevels",
    "GeographicZones",
    "Facilities",
]


def text(value) -> str:
    if value is None:
        return ""
    if isinstance(value, dt.datetime):
        return value.strftime("%Y-%m-%d")
    if isinstance(value, dt.date):
        return value.strftime("%Y-%m-%d")
    return str(value).strip()


def bool_text(value) -> str:
    value = text(value).lower()
    if value in {"t", "true", "1", "yes", "y"}:
        return "true"
    if value in {"f", "false", "0", "no", "n"}:
        return "false"
    return value


def rows(path: Path, sheet_name: str | None = None) -> list[dict[str, str]]:
    workbook = load_workbook(path, read_only=True, data_only=True)
    sheet = workbook[sheet_name] if sheet_name else workbook.worksheets[0]
    iterator = sheet.iter_rows(values_only=True)
    headers = [text(value) for value in next(iterator)]
    output = []
    for row in iterator:
        if not any(text(value) for value in row):
            continue
        output.append(
            {
                headers[index]: text(row[index]) if index < len(row) else ""
                for index in range(len(headers))
                if headers[index]
            }
        )
    return output


def write_csv(path: Path, headers: list[str], data: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=headers, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(data)


def write_mapping(path: Path, lines: list[list[str]]) -> None:
    write_csv(
        path,
        ["from", "to", "type", "entityName", "defaultValue"],
        [
            {
                "from": row[0],
                "to": row[1],
                "type": row[2],
                "entityName": row[3],
                "defaultValue": row[4],
            }
            for row in lines
        ],
    )


def unique_by_code(data: list[dict[str, str]], code_field: str) -> list[dict[str, str]]:
    unique: OrderedDict[str, dict[str, str]] = OrderedDict()
    for row in data:
        code = text(row.get(code_field))
        if code and code not in unique:
            unique[code] = row
    return list(unique.values())


def build(master_dir: Path, output_dir: Path) -> None:
    if output_dir.exists():
        shutil.rmtree(output_dir)
    output_dir.mkdir(parents=True)

    programs = [
        {
            "code": row["code"],
            "name": row["name"],
        }
        for row in rows(master_dir / "Programs.xlsx")
    ]
    write_csv(output_dir / "Programs.csv", ["code", "name"], programs)
    write_mapping(
        output_dir / "Programs_mapping.csv",
        [
            ["code", "code", "DIRECT", "", ""],
            ["name", "name", "DIRECT", "", ""],
        ],
    )

    categories = [
        {
            "code": row["code"],
            "name": row["name"],
            "displayOrder": row["displayorder"],
            "active": bool_text(row["active"]),
        }
        for row in rows(master_dir / "OrderableDisplayCategories.xlsx")
    ]
    write_csv(output_dir / "OrderableDisplayCategories.csv", ["code", "name", "displayOrder", "active"], categories)
    write_mapping(
        output_dir / "OrderableDisplayCategories_mapping.csv",
        [
            ["code", "code", "DIRECT", "", ""],
            ["name", "name", "DIRECT", "", ""],
            ["displayOrder", "displayOrder", "DIRECT", "", ""],
            ["active", "active", "DIRECT", "", ""],
        ],
    )

    facility_types = []
    for row in unique_by_code(rows(master_dir / "FacilityTypes.xlsx"), "code"):
        facility_types.append(
            {
                "code": row["code"],
                "name": row["name"],
            }
        )
    write_csv(output_dir / "FacilityTypes.csv", ["code", "name"], facility_types)
    write_mapping(
        output_dir / "FacilityTypes_mapping.csv",
        [
            ["code", "code", "DIRECT", "", ""],
            ["name", "name", "DIRECT", "", ""],
        ],
    )

    # The client workbook says "departament", while the geographic zones and OpenLMIS convention
    # use "department". The seed set keeps the corrected code.
    level_code_map = {"departament": "department"}
    geographic_levels = []
    for row in rows(master_dir / "GeographicLevels.xlsx", "GeographicLevels"):
        code = level_code_map.get(row["code"], row["code"])
        name = "Departamento" if code == "department" else row["name"]
        geographic_levels.append(
            {
                "code": code,
                "name": name,
                "levelNumber": row["levelnumber"],
            }
        )
    write_csv(output_dir / "GeographicLevels.csv", ["code", "name", "levelNumber"], geographic_levels)
    write_mapping(
        output_dir / "GeographicLevels_mapping.csv",
        [
            ["code", "code", "DIRECT", "", ""],
            ["name", "name", "DIRECT", "", ""],
            ["levelNumber", "levelNumber", "DIRECT", "", ""],
        ],
    )

    geographic_zones = []
    for row in rows(master_dir / "GeographicZones.xlsx", "GeographicZones"):
        geographic_zones.append(
            {
                "code": row["Geographic Zone Code"],
                "name": row["Geographic Zone Name"],
                "level": row["Geographic Level Code"],
                "parent": row["Geographic Zone Parent Code"],
            }
        )
    write_csv(output_dir / "GeographicZones.csv", ["code", "name", "level", "parent"], geographic_zones)
    write_mapping(
        output_dir / "GeographicZones_mapping.csv",
        [
            ["code", "code", "DIRECT", "", ""],
            ["name", "name", "DIRECT", "", ""],
            ["level", "level", "TO_OBJECT_BY_CODE", "GeographicLevel", ""],
            ["parent", "parent", "TO_OBJECT_BY_CODE", "GeographicZone", ""],
        ],
    )

    facilities = []
    for row in rows(master_dir / "Facilities.xlsx"):
        facilities.append(
            {
                "code": row["Facility Code"],
                "name": row["Facility Name"],
                "description": row["Facility Description"],
                "type": row["Facility Type Code"],
                "geographicZone": row["Geographic Zone Code"],
                "active": bool_text(row["Is Active"]),
                "enabled": bool_text(row["Enabled"]),
                "goLiveDate": row["Facility Go Live Date"],
                "isSdp": bool_text(row["Facility Is SDP"]),
            }
        )
    write_csv(
        output_dir / "Facilities.csv",
        ["code", "name", "description", "type", "geographicZone", "active", "enabled", "goLiveDate", "isSdp"],
        facilities,
    )
    write_mapping(
        output_dir / "Facilities_mapping.csv",
        [
            ["code", "code", "DIRECT", "", ""],
            ["name", "name", "DIRECT", "", ""],
            ["description", "description", "DIRECT", "", ""],
            ["type", "type", "TO_OBJECT_BY_CODE", "FacilityType", ""],
            ["geographicZone", "geographicZone", "TO_OBJECT_BY_CODE", "GeographicZone", ""],
            ["active", "active", "DIRECT", "", ""],
            ["enabled", "enabled", "DIRECT", "", ""],
            ["goLiveDate", "goLiveDate", "DIRECT_DATE", "", ""],
            ["isSdp", "isSdp", "DIRECT", "", ""],
        ],
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--masters", default="/Users/jairo/Downloads/Maestros_OpenLMIS_2026")
    parser.add_argument("--output", default="seed-data/guatemala-base")
    args = parser.parse_args()
    build(Path(args.masters), Path(args.output))


if __name__ == "__main__":
    main()
