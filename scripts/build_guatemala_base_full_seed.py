#!/usr/bin/env python3
import csv
import shutil
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "seed-data" / "guatemala-complete"
TARGET = ROOT / "seed-data" / "guatemala_base_full"


def read_csv(path):
    with path.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        return reader.fieldnames or [], list(reader)


def write_csv(path, headers, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=headers)
        writer.writeheader()
        writer.writerows(rows)


def copy_mapping(name):
    shutil.copy2(SOURCE / f"{name}_mapping.csv", TARGET / f"{name}_mapping.csv")


def copy_mapping_with_orderables_fix():
    headers, rows = read_csv(SOURCE / "Orderables_mapping.csv")
    fixed = []
    for row in rows:
        if row["from"] == "packSize" and row["to"] == "packSize":
            row = dict(row)
            row["to"] = "netContent"
        if row["from"] == "dispensable" and row["to"] == "dispensable":
            row = dict(row)
            row["from"] = "dispensableObject"
            row["type"] = "SKIP"
            row["type"] = "TO_OBJECT"
        fixed.append(row)
    write_csv(TARGET / "Orderables_mapping.csv", headers, fixed)


def copy_mapping_with_drop_off_fix():
    headers, rows = read_csv(SOURCE / "RequisitionGroupProgramSchedules_mapping.csv")
    fixed = []
    for row in rows:
        if row["from"] == "dropOffFacility" and row["to"] == "dropOffFacility":
            row = dict(row)
            row["type"] = "SKIP"
        fixed.append(row)
    write_csv(TARGET / "RequisitionGroupProgramSchedules_mapping.csv", headers, fixed)


def copy_mapping_with_program_orderables_fix():
    headers, rows = read_csv(SOURCE / "ProgramOrderables_mapping.csv")
    fixed = []
    for row in rows:
        if row["from"] == "category" and row["to"] == "orderableCategory":
            row = dict(row)
            row["to"] = "orderableDisplayCategoryId"
            row["type"] = "TO_ID_BY_CODE"
        fixed.append(row)
    write_csv(TARGET / "ProgramOrderables_mapping.csv", headers, fixed)


def copy_mapping_with_ftap_fix():
    headers, rows = read_csv(SOURCE / "FacilityTypeApprovedProducts_mapping.csv")
    fixed = []
    for row in rows:
        if row["from"] == "orderable" and row["to"] == "orderable":
            row = dict(row)
            row["type"] = "TO_OBJECT_BY_PRODUCT_CODE"
        fixed.append(row)
    write_csv(TARGET / "FacilityTypeApprovedProducts_mapping.csv", headers, fixed)


def first_by(rows, field, values):
    wanted = set(values)
    return [row for row in rows if row.get(field) in wanted]


def take(rows, limit):
    return rows[:limit]


def main():
    if TARGET.exists():
        shutil.rmtree(TARGET)
    TARGET.mkdir(parents=True)

    all_csv = [
        path for path in SOURCE.glob("*.csv")
        if not path.name.endswith("_mapping.csv")
    ]
    entity_names = sorted(path.stem for path in all_csv)

    data = {}
    headers = {}
    for name in entity_names:
        headers[name], data[name] = read_csv(SOURCE / f"{name}.csv")

    product_codes = [row["productCode"] for row in data["Orderables"][:10]]
    facility_codes = ["BCA00001", "BCB00001", "BCM00002", "BCS00003", "BCD00004", "BDAV00001", "BDBV00002", "BDCM00003", "BDCQ00004", "BDEP0005"]
    node_codes = [
        "SN-departamento-de-almacen",
        "SN-bodega-central-dabma",
        "SN-bodega-central-de-medicamentos",
        "SN-bodega-central-de-suministros",
        "SN-bodega-central-de-donaciones",
        "SN-ddriss-alta-verapaz",
        "SN-ddriss-baja-verapaz",
        "SN-ddriss-chimaltenango",
        "SN-ddriss-chiquimula",
        "SN-ddriss-el-progreso",
    ]
    rg_codes = ["RG-Central", "RG-DDRISS"]

    orderables = []
    for row in first_by(data["Orderables"], "productCode", product_codes):
        row = dict(row)
        row["dispensableObject"] = "dispensingUnit:Unidad,displayUnit:Unidad"
        orderables.append(row)

    selected = {
        "Programs": data["Programs"],
        "OrderableDisplayCategories": data["OrderableDisplayCategories"],
        "FacilityTypes": data["FacilityTypes"],
        "FacilityOperators": data["FacilityOperators"],
        "GeographicLevels": data["GeographicLevels"],
        "GeographicZones": data["GeographicZones"],
        "Facilities": first_by(data["Facilities"], "code", facility_codes),
        "StockCardLineItemReasons": data["StockCardLineItemReasons"],
        "ProcessingSchedules": data["ProcessingSchedules"],
        "ProcessingPeriods": take(data["ProcessingPeriods"], 6),
        "RequisitionGroupProgramSchedules": data["RequisitionGroupProgramSchedules"],
        "ProgramOrderables": first_by(data["ProgramOrderables"], "code", product_codes),
        "Orderables": orderables,
        "CatalogItems_source": first_by(data["CatalogItems_source"], "orderableCode", product_codes),
        "FacilityTypeApprovedProducts": take(first_by(data["FacilityTypeApprovedProducts"], "orderable", product_codes), 10),
        "SupportedPrograms": take(first_by(data["SupportedPrograms"], "facility", facility_codes), 20),
        "Nodes": first_by(data["Nodes"], "referenceId", facility_codes),
        "ValidReasons": take(data["ValidReasons"], 20),
        "ValidSources_source": take(first_by(data["ValidSources_source"], "source", facility_codes), 20),
        "ValidDestinations_source": take(first_by(data["ValidDestinations_source"], "destination", facility_codes), 20),
    }

    supervisory_nodes = first_by(data["SupervisoryNodes"], "code", node_codes)
    selected["SupervisoryNodes"] = [
        {**row, "childNodes": ""}
        for row in supervisory_nodes
    ]

    requisition_groups = first_by(data["RequisitionGroups"], "code", rg_codes)
    trimmed_rgs = []
    for row in requisition_groups:
        row = dict(row)
        if row["code"] == "RG-Central":
            row["memberFacilities"] = "[BCB00001,BCM00002,BCS00003,BCD00004]"
        if row["code"] == "RG-DDRISS":
            row["memberFacilities"] = "[BDAV00001,BDBV00002,BDCM00003,BDCQ00004,BDEP0005]"
        trimmed_rgs.append(row)
    selected["RequisitionGroups"] = trimmed_rgs

    supply_lines = []
    seen_supply_line_keys = set()
    for row in data["SupplyLines"]:
        if row["supervisoryNode"] not in node_codes or row["supplyingFacility"] not in facility_codes:
            continue
        key = (row["program"], row["supervisoryNode"])
        if key in seen_supply_line_keys:
            continue
        seen_supply_line_keys.add(key)
        supply_lines.append(row)
        if len(supply_lines) == 12:
            break
    selected["SupplyLines"] = supply_lines

    for name in entity_names:
        rows = selected.get(name, data[name])
        output_headers = headers[name]
        if name == "Orderables":
            output_headers = [*headers[name], "dispensableObject"]
        write_csv(TARGET / f"{name}.csv", output_headers, rows)
        if name == "Orderables":
            copy_mapping_with_orderables_fix()
        elif name == "ProgramOrderables":
            copy_mapping_with_program_orderables_fix()
        elif name == "FacilityTypeApprovedProducts":
            copy_mapping_with_ftap_fix()
        elif name == "RequisitionGroupProgramSchedules":
            copy_mapping_with_drop_off_fix()
        else:
            copy_mapping(name)

    print(f"Seed compacto generado en {TARGET}")
    for name in entity_names:
        print(f"{name}: {len(selected.get(name, data[name]))}")


if __name__ == "__main__":
    main()
