#!/usr/bin/env python3
"""Build a broader Guatemala seed set and an audit report from the 2026 master workbooks."""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import shutil
from collections import Counter, OrderedDict, defaultdict
from pathlib import Path

from openpyxl import load_workbook


SOURCE_DIR = Path("/Users/jairo/Downloads/Maestros_OpenLMIS_2026")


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
    for excel_row, row in enumerate(iterator, start=2):
        if not any(text(value) for value in row):
            continue
        record = {
            headers[index]: text(row[index]) if index < len(row) else ""
            for index in range(len(headers))
            if headers[index]
        }
        record["_row"] = str(excel_row)
        output.append(record)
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


def unique_by(data: list[dict[str, str]], key: str) -> list[dict[str, str]]:
    output: OrderedDict[str, dict[str, str]] = OrderedDict()
    for row in data:
        value = text(row.get(key))
        if value and value not in output:
            output[value] = row
    return list(output.values())


def split_list(value: str) -> list[str]:
    value = text(value)
    if value.startswith("[") and value.endswith("]"):
        value = value[1:-1]
    return [part.strip() for part in value.split(",") if part.strip()]


def array_value(values: list[str]) -> str:
    return "[" + ",".join(values) + "]"


def duplicates(values: list[str]) -> dict[str, int]:
    return {key: count for key, count in Counter(v for v in values if v).items() if count > 1}


def missing(values: list[str], valid: set[str]) -> list[str]:
    return sorted({value for value in values if value and value not in valid})


def add_issue(issues: dict[str, list[tuple[str, str]]], workbook: str, finding: str, status: str) -> None:
    issues[workbook].append((finding, status))


def build(master_dir: Path, output_dir: Path, report_path: Path) -> None:
    if output_dir.exists():
        shutil.rmtree(output_dir)
    output_dir.mkdir(parents=True)

    issues: dict[str, list[tuple[str, str]]] = defaultdict(list)

    programs_raw = rows(master_dir / "Programs.xlsx")
    programs = [{"code": row["code"], "name": row["name"]} for row in programs_raw]
    program_codes = {row["code"] for row in programs if row["code"]}
    write_csv(output_dir / "Programs.csv", ["code", "name"], programs)
    write_mapping(output_dir / "Programs_mapping.csv", [["code", "code", "DIRECT", "", ""], ["name", "name", "DIRECT", "", ""]])

    categories_raw = rows(master_dir / "OrderableDisplayCategories.xlsx")
    categories = [
        {
            "code": row["code"],
            "name": row["name"],
            "displayOrder": row["displayorder"],
            "active": bool_text(row["active"]),
        }
        for row in categories_raw
    ]
    category_codes = {row["code"] for row in categories if row["code"]}
    write_csv(output_dir / "OrderableDisplayCategories.csv", ["code", "name", "displayOrder", "active"], categories)
    write_mapping(
        output_dir / "OrderableDisplayCategories_mapping.csv",
        [["code", "code", "DIRECT", "", ""], ["name", "name", "DIRECT", "", ""], ["displayOrder", "displayOrder", "DIRECT", "", ""], ["active", "active", "DIRECT", "", ""]],
    )

    facility_types_raw = rows(master_dir / "FacilityTypes.xlsx")
    facility_type_duplicates = duplicates([row["code"] for row in facility_types_raw])
    if facility_type_duplicates:
        add_issue(
            issues,
            "FacilityTypes.xlsx",
            "Codigos duplicados: " + ", ".join(f"{key}={value}" for key, value in sorted(facility_type_duplicates.items())),
            "Arreglado en CSV: se conserva la primera fila por codigo.",
        )
    facility_types = [{"code": row["code"], "name": row["name"]} for row in unique_by(facility_types_raw, "code")]
    facility_type_codes = {row["code"] for row in facility_types if row["code"]}
    write_csv(output_dir / "FacilityTypes.csv", ["code", "name"], facility_types)
    write_mapping(output_dir / "FacilityTypes_mapping.csv", [["code", "code", "DIRECT", "", ""], ["name", "name", "DIRECT", "", ""]])

    facility_operators_raw = rows(master_dir / "FacilityOperators.xlsx")
    facility_operators = [
        {"code": row["code"], "text": row["text"], "displayOrder": row["displayorder"]}
        for row in facility_operators_raw
    ]
    write_csv(output_dir / "FacilityOperators.csv", ["code", "text", "displayOrder"], facility_operators)
    write_mapping(
        output_dir / "FacilityOperators_mapping.csv",
        [["code", "code", "DIRECT", "", ""], ["text", "text", "DIRECT", "", ""], ["displayOrder", "displayOrder", "DIRECT", "", ""]],
    )

    levels_raw = rows(master_dir / "GeographicLevels.xlsx", "GeographicLevels")
    level_code_map = {"departament": "department"}
    if any(row["code"] == "departament" for row in levels_raw):
        add_issue(issues, "GeographicLevels.xlsx", "Codigo de nivel geografico 'departament' no coincide con GeographicZones.", "Arreglado en CSV: se cambio a 'department'.")
    levels = []
    for row in levels_raw:
        code = level_code_map.get(row["code"], row["code"])
        levels.append({"code": code, "name": "Departamento" if code == "department" else row["name"], "levelNumber": row["levelnumber"]})
    level_codes = {row["code"] for row in levels if row["code"]}
    write_csv(output_dir / "GeographicLevels.csv", ["code", "name", "levelNumber"], levels)
    write_mapping(output_dir / "GeographicLevels_mapping.csv", [["code", "code", "DIRECT", "", ""], ["name", "name", "DIRECT", "", ""], ["levelNumber", "levelNumber", "DIRECT", "", ""]])

    zones_raw = rows(master_dir / "GeographicZones.xlsx", "GeographicZones")
    zones = [
        {
            "code": row["Geographic Zone Code"],
            "name": row["Geographic Zone Name"],
            "level": row["Geographic Level Code"],
            "parent": row["Geographic Zone Parent Code"],
        }
        for row in zones_raw
    ]
    zone_codes = {row["code"] for row in zones if row["code"]}
    bad_zone_levels = missing([row["level"] for row in zones], level_codes)
    if bad_zone_levels:
        add_issue(issues, "GeographicZones.xlsx", f"Niveles no encontrados: {bad_zone_levels}.", "Hace falta arreglar.")
    write_csv(output_dir / "GeographicZones.csv", ["code", "name", "level", "parent"], zones)
    write_mapping(
        output_dir / "GeographicZones_mapping.csv",
        [["code", "code", "DIRECT", "", ""], ["name", "name", "DIRECT", "", ""], ["level", "level", "TO_OBJECT_BY_CODE", "GeographicLevel", ""], ["parent", "parent", "TO_OBJECT_BY_CODE", "GeographicZone", ""]],
    )

    facilities_raw = rows(master_dir / "Facilities.xlsx")
    facilities = [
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
        for row in facilities_raw
    ]
    facility_codes = {row["code"] for row in facilities if row["code"]}
    facility_type_by_code = {row["code"]: row["type"] for row in facilities if row["code"]}
    write_csv(output_dir / "Facilities.csv", ["code", "name", "description", "type", "geographicZone", "active", "enabled", "goLiveDate", "isSdp"], facilities)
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

    stock_raw = rows(master_dir / "SotckCardLineItemReasons.xlsx")
    add_issue(issues, "SotckCardLineItemReasons.xlsx", "El nombre del archivo fuente tiene typo: 'Sotck'.", "Arreglado en CSV: se genera StockCardLineItemReasons.csv.")
    stock_reasons = [
        {
            "name": row["Name"],
            "reasonCategory": row["ReasonCategory"],
            "reasonType": row["ReasonType"],
            "isFreeTextAllowed": bool_text(row["IsFreeTextAllowed"]),
        }
        for row in stock_raw
    ]
    stock_reason_names = {row["name"] for row in stock_reasons if row["name"]}
    write_csv(output_dir / "StockCardLineItemReasons.csv", ["name", "reasonCategory", "reasonType", "isFreeTextAllowed"], stock_reasons)
    write_mapping(
        output_dir / "StockCardLineItemReasons_mapping.csv",
        [["name", "name", "DIRECT", "", ""], ["reasonCategory", "reasonCategory", "DIRECT", "", ""], ["reasonType", "reasonType", "DIRECT", "", ""], ["isFreeTextAllowed", "isFreeTextAllowed", "DIRECT", "", ""]],
    )

    valid_reasons_raw = rows(master_dir / "ValidReasons.xlsx")
    valid_reasons = [
        {"program": row["program"], "facilityType": row["facilityType"], "reason": row["reason"], "hidden": bool_text(row["hidden"])}
        for row in valid_reasons_raw
    ]
    for label, values, valid in [
        ("programas", [row["program"] for row in valid_reasons], program_codes),
        ("facility types", [row["facilityType"] for row in valid_reasons], facility_type_codes),
        ("reasons", [row["reason"] for row in valid_reasons], stock_reason_names),
    ]:
        missing_values = missing(values, valid)
        if missing_values:
            add_issue(issues, "ValidReasons.xlsx", f"Referencias de {label} no encontradas: {missing_values[:20]}.", "Hace falta arreglar.")
    write_csv(output_dir / "ValidReasons.csv", ["program", "facilityType", "reason", "hidden"], valid_reasons)
    write_mapping(
        output_dir / "ValidReasons_mapping.csv",
        [["program", "program", "TO_OBJECT_BY_CODE", "Program", ""], ["facilityType", "facilityType", "TO_OBJECT_BY_CODE", "FacilityType", ""], ["reason", "reason", "TO_OBJECT_BY_NAME", "StockCardLineItemReason", ""], ["hidden", "hidden", "DIRECT", "", ""]],
    )

    valid_sources_raw = rows(master_dir / "ValidSources.xlsx")
    valid_sources = [
        {"program": row["programCode"], "facilityType": row["facilityTypeCode"], "source": row["facilityCode"]}
        for row in valid_sources_raw
    ]
    write_csv(output_dir / "ValidSources_source.csv", ["program", "facilityType", "source"], valid_sources)
    write_mapping(
        output_dir / "ValidSources_source_mapping.csv",
        [["program", "program", "TO_OBJECT_BY_CODE", "Program", ""], ["facilityType", "facilityType", "TO_OBJECT_BY_CODE", "FacilityType", ""], ["source", "source", "TO_OBJECT_BY_CODE", "Facility", ""]],
    )
    add_issue(issues, "ValidSources.xlsx", "El endpoint /api/validSources requiere stockmanagement.nodes.nodeId; el motor oficial no procesa Nodes.", "CSV generado como ValidSources_source.csv; hace falta paso adicional para crear nodes y valid_source_assignments.")

    supported_programs_raw = rows(master_dir / "SupportedPrograms.xlsx")
    supported_programs = [
        {
            "facility": row["FacilityCode"],
            "program": row["programCode"],
            "active": bool_text(row["active"]),
            "startDate": row["startDate"],
            "locallyFulfilled": bool_text(row["locallyFulfilled"]),
        }
        for row in supported_programs_raw
    ]
    write_csv(output_dir / "SupportedPrograms.csv", ["facility", "program", "active", "startDate", "locallyFulfilled"], supported_programs)
    write_mapping(
        output_dir / "SupportedPrograms_mapping.csv",
        [["facility", "facility", "TO_OBJECT_BY_CODE", "Facility", ""], ["program", "program", "TO_OBJECT_BY_CODE", "Program", ""], ["active", "active", "DIRECT", "", ""], ["startDate", "startDate", "DIRECT_DATE", "", ""], ["locallyFulfilled", "locallyFulfilled", "DIRECT", "", ""]],
    )
    add_issue(issues, "SupportedPrograms.xlsx", "El motor oficial no procesa SupportedPrograms como entidad propia.", "CSV generado como auxiliar; hace falta definir si se carga por otro endpoint o si queda cubierto por otros maestros.")

    valid_destinations_raw = rows(master_dir / "ValidDestination.xlsx")
    valid_destinations = [
        {"program": row["programCode"], "facilityType": row["facilityTypeCode"], "destination": row["destination"]}
        for row in valid_destinations_raw
    ]
    expected_destinations = {(row["facility"], row["program"]) for row in supported_programs}
    actual_destinations = {(row["destination"], row["program"]) for row in valid_destinations}
    missing_destinations = sorted(expected_destinations - actual_destinations)
    if missing_destinations:
        add_issue(
            issues,
            "ValidDestination.xlsx",
            f"Faltan {len(missing_destinations)} combinaciones facility/program; ejemplos: {missing_destinations[:10]}.",
            "Arreglado en CSV: se agregan usando el tipo de facility de Facilities.xlsx.",
        )
    for facility, program in missing_destinations:
        valid_destinations.append({"program": program, "facilityType": facility_type_by_code.get(facility, ""), "destination": facility})
    write_csv(output_dir / "ValidDestinations_source.csv", ["program", "facilityType", "destination"], valid_destinations)
    write_mapping(
        output_dir / "ValidDestinations_source_mapping.csv",
        [["program", "program", "TO_OBJECT_BY_CODE", "Program", ""], ["facilityType", "facilityType", "TO_OBJECT_BY_CODE", "FacilityType", ""], ["destination", "destination", "TO_OBJECT_BY_CODE", "Facility", ""]],
    )
    add_issue(issues, "ValidDestination.xlsx", "El endpoint /api/validDestinations requiere stockmanagement.nodes.nodeId; el motor oficial no procesa Nodes.", "CSV generado como ValidDestinations_source.csv; hace falta paso adicional para crear nodes y valid_destination_assignments.")

    schedules_raw = rows(master_dir / "ProcessingSchedules.xlsx")
    schedules = [{"id": row["id"], "code": row["code"], "name": row["name"], "description": row["description"]} for row in schedules_raw]
    schedule_code_by_id = {row["id"]: row["code"] for row in schedules}
    schedule_codes = {row["code"] for row in schedules}
    write_csv(output_dir / "ProcessingSchedules.csv", ["code", "name", "description"], schedules)
    write_mapping(output_dir / "ProcessingSchedules_mapping.csv", [["code", "code", "DIRECT", "", ""], ["name", "name", "DIRECT", "", ""], ["description", "description", "DIRECT", "", ""]])

    periods_raw = rows(master_dir / "ProcessingPeriods.xlsx")
    periods = []
    period_schedule_ids_were_mapped = False
    for row in periods_raw:
        schedule = schedule_code_by_id.get(row["scheduleid"], row["scheduleid"])
        if schedule != row["scheduleid"]:
            period_schedule_ids_were_mapped = True
        periods.append({"processingSchedule": schedule, "name": row["name"], "startDate": row["startdate"], "endDate": row["enddate"], "numberOfMonths": row["numberofmonths"]})
    if period_schedule_ids_were_mapped:
        add_issue(issues, "ProcessingPeriods.xlsx", "scheduleid usa IDs numericos en vez de codigos de ProcessingSchedules.", "Arreglado en CSV: se mapea 1/2/3 a m/b/t.")
    write_csv(output_dir / "ProcessingPeriods.csv", ["processingSchedule", "name", "startDate", "endDate", "numberOfMonths"], periods)
    write_mapping(
        output_dir / "ProcessingPeriods_mapping.csv",
        [["processingSchedule", "processingSchedule", "TO_OBJECT_BY_CODE", "ProcessingSchedule", ""], ["name", "name", "DIRECT", "", ""], ["startDate", "startDate", "DIRECT_DATE", "", ""], ["endDate", "endDate", "DIRECT_DATE", "", ""], ["numberOfMonths", "numberOfMonths", "DIRECT", "", ""]],
    )

    rgps_raw = rows(master_dir / "RequisitionGroupProgramSchedules.xlsx")
    rgps = [
        {
            "code": row["code"],
            "program": row["program"],
            "processingSchedule": row["processingSchedule"],
            "directDelivery": bool_text(row["directDelivery"]),
            "dropOffFacility": bool_text(row["dropOffFacility"]),
        }
        for row in rgps_raw
    ]
    add_issue(issues, "RequisitionGroupProgramSchedules.xlsx", "dropOffFacility trae valores booleanos, pero el API espera un objeto Facility si se envia el campo.", "Arreglado en mapping: se omite dropOffFacility por ahora; probado en guatemala_base_full.")
    write_csv(output_dir / "RequisitionGroupProgramSchedules.csv", ["code", "program", "processingSchedule", "directDelivery", "dropOffFacility"], rgps)
    write_mapping(
        output_dir / "RequisitionGroupProgramSchedules_mapping.csv",
        [["code", "code", "SKIP", "", ""], ["program", "program", "TO_OBJECT_BY_CODE", "Program", ""], ["processingSchedule", "processingSchedule", "TO_OBJECT_BY_CODE", "ProcessingSchedule", ""], ["directDelivery", "directDelivery", "DIRECT", "", ""], ["dropOffFacility", "dropOffFacility", "SKIP", "", ""]],
    )

    nodes_raw = rows(master_dir / "Nodes.xlsx")
    nodes = [{"referenceId": row["referenceId"], "isRefDataFacility": bool_text(row["isRefDataFacility"])} for row in nodes_raw]
    write_csv(output_dir / "Nodes.csv", ["referenceId", "isRefDataFacility"], nodes)
    write_mapping(output_dir / "Nodes_mapping.csv", [["referenceId", "referenceId", "DIRECT", "", ""], ["isRefDataFacility", "isRefDataFacility", "DIRECT", "", ""]])
    add_issue(issues, "Nodes.xlsx", "El motor oficial no procesa Nodes como entidad propia.", "CSV generado como auxiliar; hace falta definir consumidor.")

    supervisory_raw = rows(master_dir / "SupervisoryNodes.xlsx")
    raw_supervisory_codes = {row["code"] for row in supervisory_raw if row["code"]}
    valid_child_refs = raw_supervisory_codes | facility_codes
    supervisory_nodes = []
    removed_child_refs: set[str] = set()
    multi_parent_rows = []
    bad_child_list_rows = []
    for row in supervisory_raw:
        parent_values = split_list(row["parentNode"])
        if len(parent_values) > 1:
            multi_parent_rows.append(row["_row"])
        child_values = split_list(row["childNodes"])
        if row["childNodes"].endswith(",") or ",," in row["childNodes"]:
            bad_child_list_rows.append(row["_row"])
        kept_children = []
        for child in child_values:
            if child in valid_child_refs:
                kept_children.append(child)
            else:
                removed_child_refs.add(child)
        supervisory_nodes.append(
            {
                "code": row["code"],
                "facility": row["facility"],
                "name": row["name"],
                "description": row["description"],
                "parentNode": parent_values[0] if parent_values else "",
                "childNodes": array_value(kept_children),
            }
        )
    if bad_child_list_rows:
        add_issue(issues, "SupervisoryNodes.xlsx", f"{len(bad_child_list_rows)} filas tienen coma final o doble coma en childNodes.", "Arreglado en CSV: listas limpiadas.")
    if removed_child_refs:
        add_issue(issues, "SupervisoryNodes.xlsx", f"{len(removed_child_refs)} childNodes no existen: {sorted(removed_child_refs)[:20]}.", "Arreglado parcialmente en CSV: se removieron de childNodes; hace falta corregir maestro fuente.")
    if multi_parent_rows:
        add_issue(issues, "SupervisoryNodes.xlsx", f"{len(multi_parent_rows)} filas tienen multiples parentNode.", "Arreglado parcialmente en CSV: se conserva el primer parent; hace falta confirmar jerarquia correcta.")
    write_csv(output_dir / "SupervisoryNodes.csv", ["code", "facility", "name", "description", "parentNode", "childNodes"], supervisory_nodes)
    write_mapping(
        output_dir / "SupervisoryNodes_mapping.csv",
        [["code", "code", "DIRECT", "", ""], ["facility", "facility", "TO_OBJECT_BY_CODE", "Facility", ""], ["name", "name", "DIRECT", "", ""], ["description", "description", "DIRECT", "", ""], ["parentNode", "parentNode", "TO_OBJECT_BY_CODE", "SupervisoryNode", ""], ["childNodes", "childNodes", "SKIP", "", ""]],
    )

    rg_raw = rows(master_dir / "RequisitionGroups.xlsx")
    rg_duplicates = duplicates([row["code"] for row in rg_raw])
    if rg_duplicates:
        add_issue(issues, "RequisitionGroups.xlsx", f"{len(rg_duplicates)} codigos duplicados por programa; ejemplo: {list(rg_duplicates.items())[:10]}.", "Arreglado en CSV: se fusionan filas por code y se combinan requisitionGroupProgramSchedules.")
    rg_by_code: OrderedDict[str, dict[str, str | list[str]]] = OrderedDict()
    rg_bad_member_lists = 0
    rg_multiple_supervisory = 0
    for row in rg_raw:
        code = row["code"]
        if row["memberFacilities"].endswith(",") or ",," in row["memberFacilities"]:
            rg_bad_member_lists += 1
        supervisory_values = split_list(row["SupervisoryNode"])
        if len(supervisory_values) > 1:
            rg_multiple_supervisory += 1
        if code not in rg_by_code:
            rg_by_code[code] = {
                "code": code,
                "name": row["name"],
                "description": row["description"],
                "supervisoryNode": supervisory_values[0] if supervisory_values else "",
                "memberFacilities": split_list(row["memberFacilities"]),
                "requisitionGroupProgramSchedules": split_list(row["requisitionGroupProgramSchedules"]),
                "active": bool_text(row["active"]),
            }
        else:
            existing = rg_by_code[code]
            existing["memberFacilities"] = sorted(set(existing["memberFacilities"]) | set(split_list(row["memberFacilities"])))
            existing["requisitionGroupProgramSchedules"] = sorted(set(existing["requisitionGroupProgramSchedules"]) | set(split_list(row["requisitionGroupProgramSchedules"])))
    if rg_bad_member_lists:
        add_issue(issues, "RequisitionGroups.xlsx", f"{rg_bad_member_lists} filas tienen coma final o doble coma en memberFacilities.", "Arreglado en CSV: listas limpiadas.")
    if rg_multiple_supervisory:
        add_issue(issues, "RequisitionGroups.xlsx", f"{rg_multiple_supervisory} filas tienen multiples SupervisoryNode.", "Arreglado parcialmente en CSV: se conserva el primer supervisoryNode; hace falta confirmar modelo.")
    if any(code.startswith("RG- ") for code in rg_by_code):
        add_issue(issues, "RequisitionGroups.xlsx", "Hay codigos con espacio despues de RG-, por ejemplo RG- GUATEMALA CENTRAL.", "Hace falta arreglar: no se cambio para no romper referencias existentes.")
    requisition_groups = [
        {
            "code": str(row["code"]),
            "name": str(row["name"]),
            "description": str(row["description"]),
            "supervisoryNode": str(row["supervisoryNode"]),
            "memberFacilities": array_value(list(row["memberFacilities"])),
            "requisitionGroupProgramSchedules": array_value(list(row["requisitionGroupProgramSchedules"])),
            "active": str(row["active"]),
        }
        for row in rg_by_code.values()
    ]
    write_csv(output_dir / "RequisitionGroups.csv", ["code", "name", "description", "supervisoryNode", "memberFacilities", "requisitionGroupProgramSchedules", "active"], requisition_groups)
    write_mapping(
        output_dir / "RequisitionGroups_mapping.csv",
        [["code", "code", "DIRECT", "", ""], ["name", "name", "DIRECT", "", ""], ["description", "description", "DIRECT", "", ""], ["supervisoryNode", "supervisoryNode", "TO_OBJECT_BY_CODE", "SupervisoryNode", ""], ["memberFacilities", "memberFacilities", "TO_ARRAY_BY_CODE", "Facility", ""], ["requisitionGroupProgramSchedules", "requisitionGroupProgramSchedules", "TO_ARRAY_FROM_FILE_BY_CODE", "RequisitionGroupProgramSchedules.csv", ""], ["active", "active", "DIRECT", "", ""]],
    )

    supply_raw = rows(master_dir / "SupplyLines.xlsx")
    supply_lines = []
    blank_supply_rows = []
    split_supply_rows = 0
    duplicate_supply_keys = 0
    seen_supply_keys: set[tuple[str, str]] = set()
    for row in supply_raw:
        facilities_for_line = split_list(row["supplyingFacility"])
        if not facilities_for_line:
            blank_supply_rows.append(row["_row"])
            continue
        if len(facilities_for_line) > 1:
            split_supply_rows += 1
        for facility in facilities_for_line:
            key = (row["program"], row["supervisoryNode"])
            if key in seen_supply_keys:
                duplicate_supply_keys += 1
                continue
            seen_supply_keys.add(key)
            supply_lines.append({"supervisoryNode": row["supervisoryNode"], "description": row["description"], "program": row["program"], "supplyingFacility": facility})
    if blank_supply_rows:
        add_issue(issues, "SupplyLines.xlsx", f"{len(blank_supply_rows)} filas no tienen supplyingFacility.", "Arreglado parcialmente en CSV: se excluyen; hace falta definir supplyingFacility.")
    if split_supply_rows:
        add_issue(issues, "SupplyLines.xlsx", f"{split_supply_rows} filas traen varios supplyingFacility en una celda.", "Arreglado en CSV: se expanden a una fila por facility.")
    if duplicate_supply_keys:
        add_issue(issues, "SupplyLines.xlsx", f"{duplicate_supply_keys} filas quedan duplicadas por programa+nodo supervisor despues de expandir supplyingFacility.", "Arreglado en CSV: se conserva la primera fila porque el API exige unicidad por program/supervisoryNode.")
    write_csv(output_dir / "SupplyLines.csv", ["supervisoryNode", "description", "program", "supplyingFacility"], supply_lines)
    write_mapping(
        output_dir / "SupplyLines_mapping.csv",
        [["supervisoryNode", "supervisoryNode", "TO_OBJECT_BY_CODE", "SupervisoryNode", ""], ["description", "description", "DIRECT", "", ""], ["program", "program", "TO_OBJECT_BY_CODE", "Program", ""], ["supplyingFacility", "supplyingFacility", "TO_OBJECT_BY_CODE", "Facility", ""]],
    )

    orderables_raw = rows(master_dir / "Orderables.xlsx")
    orderables = [
        {
            "productCode": row["ProductCode"],
            "name": row["Name"],
            "packRoundingThreshold": row["packRoundingThreshold"],
            "packSize": row["packSize"],
            "roundToZero": bool_text(row["roundToZero"]),
            "dispensable": bool_text(row["dispensable"]),
            "dispensableObject": "dispensingUnit:Unidad,displayUnit:Unidad",
        }
        for row in orderables_raw
    ]
    orderable_codes = {row["productCode"] for row in orderables if row["productCode"]}
    write_csv(output_dir / "Orderables.csv", ["productCode", "name", "packRoundingThreshold", "packSize", "roundToZero", "dispensable", "dispensableObject"], orderables)
    write_mapping(
        output_dir / "Orderables_mapping.csv",
        [["productCode", "productCode", "DIRECT", "", ""], ["name", "fullProductName", "DIRECT", "", ""], ["packRoundingThreshold", "packRoundingThreshold", "DIRECT", "", ""], ["packSize", "netContent", "DIRECT", "", ""], ["roundToZero", "roundToZero", "DIRECT", "", ""], ["dispensableObject", "dispensable", "TO_OBJECT", "", ""], ["productCode", "programs", "TO_ARRAY_FROM_FILE_BY_CODE", "ProgramOrderables.csv", ""]],
    )
    add_issue(issues, "Orderables.xlsx", "El maestro no trae toda la estructura anidada tipica de orderables/dispensable de OpenLMIS.", "Arreglado en CSV/mapping: packSize se envia como netContent y se genera dispensableObject probado en guatemala_base_full.")

    catalog_raw = rows(master_dir / "CatalogItems.xlsx")
    blank_catalog_rows = [row["_row"] for row in catalog_raw if not row["orderable_code"]]
    catalog_items = [row for row in catalog_raw if row["orderable_code"]]
    if blank_catalog_rows:
        add_issue(issues, "CatalogItems.xlsx", f"{len(blank_catalog_rows)} filas vacias al final; primera fila vacia Excel {blank_catalog_rows[0]}.", "Arreglado en CSV: se excluyen filas sin orderable_code.")
    if missing([row["orderable_code"] for row in catalog_items], orderable_codes):
        add_issue(issues, "CatalogItems.xlsx", "Hay orderable_code que no existen en Orderables.xlsx.", "Hace falta arreglar.")
    catalog_output = [
        {
            "orderableCode": row["orderable_code"],
            "primaryName": row["primary_name"],
            "productForm": row["product_form"],
            "productGroup": row["product_group"],
            "dosageUnits": row["dosage_units"],
            "dispensingUnits": row["dispensing_units"],
            "dosesPerDispensingUnit": row["doses_per_dispensing_unit"],
            "orderableDisplayCategory": row["orderable_display_category"],
            "packSize": row["pack_size"],
            "active": bool_text(row["is_active"]),
            "fullSupply": bool_text(row["is_full_supply"]),
            "tracer": bool_text(row["is_tracer"]),
            "displayOrder": row["display_order"],
        }
        for row in catalog_items
    ]
    write_csv(output_dir / "CatalogItems_source.csv", ["orderableCode", "primaryName", "productForm", "productGroup", "dosageUnits", "dispensingUnits", "dosesPerDispensingUnit", "orderableDisplayCategory", "packSize", "active", "fullSupply", "tracer", "displayOrder"], catalog_output)
    write_mapping(
        output_dir / "CatalogItems_source_mapping.csv",
        [
            ["orderableCode", "orderableCode", "DIRECT", "", ""],
            ["primaryName", "primaryName", "DIRECT", "", ""],
            ["productForm", "productForm", "DIRECT", "", ""],
            ["productGroup", "productGroup", "DIRECT", "", ""],
            ["dosageUnits", "dosageUnits", "DIRECT", "", ""],
            ["dispensingUnits", "dispensingUnits", "DIRECT", "", ""],
            ["dosesPerDispensingUnit", "dosesPerDispensingUnit", "DIRECT", "", ""],
            ["orderableDisplayCategory", "orderableDisplayCategory", "DIRECT", "", ""],
            ["packSize", "packSize", "DIRECT", "", ""],
            ["active", "active", "DIRECT", "", ""],
            ["fullSupply", "fullSupply", "DIRECT", "", ""],
            ["tracer", "tracer", "DIRECT", "", ""],
            ["displayOrder", "displayOrder", "DIRECT", "", ""],
        ],
    )
    add_issue(issues, "CatalogItems.xlsx", "El CatalogItems del motor oficial corresponde a /api/catalogItems de CCE/equipment, no al catalogo de productos de consumo.", "CSV generado como CatalogItems_source.csv, no como CatalogItems.csv; hace falta definir transformacion si se desea cargar por API.")

    program_orderables_raw = rows(master_dir / "ProgramOrderables.xlsx")
    program_orderables = [
        {
            "code": row["code"],
            "program": row["program"],
            "category": row["category"],
            "dosesPerPatient": row["dosesPerPatient"],
            "active": bool_text(row["active"]),
            "fullSupply": bool_text(row["FullSupply"]),
            "displayOrder": row["displayOrder"],
            "pricePerPack": row["pricePerPack"],
        }
        for row in program_orderables_raw
    ]
    write_csv(output_dir / "ProgramOrderables.csv", ["code", "program", "category", "dosesPerPatient", "active", "fullSupply", "displayOrder", "pricePerPack"], program_orderables)
    write_mapping(
        output_dir / "ProgramOrderables_mapping.csv",
        [["code", "code", "SKIP", "", ""], ["program", "programId", "TO_ID_BY_CODE", "Program", ""], ["category", "orderableDisplayCategoryId", "TO_ID_BY_CODE", "OrderableDisplayCategory", ""], ["dosesPerPatient", "dosesPerPatient", "DIRECT", "", ""], ["active", "active", "DIRECT", "", ""], ["fullSupply", "fullSupply", "DIRECT", "", ""], ["displayOrder", "displayOrder", "DIRECT", "", ""], ["pricePerPack", "pricePerPack", "DIRECT", "", ""]],
    )
    add_issue(issues, "ProgramOrderables.xlsx", "El payload de Orderables espera orderableDisplayCategoryId, no un objeto orderableCategory.", "Arreglado en mapping y probado en guatemala_base_full.")

    ftap_raw = rows(master_dir / "FacilityTypeApprovedProducts.xlsx")
    ftap = [
        {
            "facilityType": row["facilityTypeCode"],
            "orderable": row["orderableCode"],
            "program": row["programCode"],
            "maxPeriodsOfStock": row["maxPeriodsOfStock"],
            "minPeriodsOfStock": row["minPeriodsOfStock"],
            "emergencyOrderPoint": row["emergencyOrderPoint"],
        }
        for row in ftap_raw
    ]
    write_csv(output_dir / "FacilityTypeApprovedProducts.csv", ["facilityType", "orderable", "program", "maxPeriodsOfStock", "minPeriodsOfStock", "emergencyOrderPoint"], ftap)
    write_mapping(
        output_dir / "FacilityTypeApprovedProducts_mapping.csv",
        [["facilityType", "facilityType", "TO_OBJECT_BY_CODE", "FacilityType", ""], ["orderable", "orderable", "TO_OBJECT_BY_PRODUCT_CODE", "Orderable", ""], ["program", "program", "TO_OBJECT_BY_CODE", "Program", ""], ["maxPeriodsOfStock", "maxPeriodsOfStock", "DIRECT", "", ""], ["minPeriodsOfStock", "minPeriodsOfStock", "DIRECT", "", ""], ["emergencyOrderPoint", "emergencyOrderPoint", "DIRECT", "", ""]],
    )
    add_issue(issues, "FacilityTypeApprovedProducts.xlsx", "El tipo TO_OBJECT_BY_PRODUCTCODE genera productcode y provoca NPE en el motor.", "Arreglado en mapping: se usa TO_OBJECT_BY_PRODUCT_CODE, probado en guatemala_base_full.")

    write_report(report_path, master_dir, output_dir, issues)


def write_report(report_path: Path, master_dir: Path, output_dir: Path, issues: dict[str, list[tuple[str, str]]]) -> None:
    report_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Reporte de errores - Maestros OpenLMIS 2026",
        "",
        f"Fuente: `{master_dir}`",
        f"Set generado: `{output_dir}`",
        "",
        "## Resumen",
        "",
        "- `guatemala-complete` incluye el set base probado y CSV adicionales/auxiliares para los maestros restantes.",
        "- `guatemala_base_full` es el set completo compacto para validar contratos del seeder/API con pocos registros.",
        "- Las correcciones mecanicas se aplicaron en los CSV generados.",
        "- Los puntos marcados como `Hace falta` requieren decision funcional o prueba contra el API real.",
        "- `CatalogItems.xlsx`, `SupportedPrograms.xlsx` y `Nodes.xlsx` se generan como fuentes auxiliares cuando el motor oficial no tiene una entidad equivalente directa.",
        "",
        "## Prueba real guatemala_base_full",
        "",
        "- Fecha de prueba: 2026-06-30.",
        "- Ambiente: `openlmisdev` / `dev`.",
        "- Resultado: `OK` con `Motor exit code: 0`.",
        "- Summary remoto: `/opt/openlmis-seeder/data/processed/summary_guatemala_base_full_dev_2026-06-30_044128502Z.txt`.",
        "- Log remoto: `/opt/openlmis-seeder/data/logs/seed_dev_2026-06-30_044008461Z.log`.",
        "- Conteos cargados: programs=7, facility_types=18, geographic_levels=3, geographic_zones=363, facilities=10, processing_schedules=3, processing_periods=6, supervisory_nodes=10, requisition_groups=2, supply_lines=12, orderables=10, facility_type_approved_products=10, users=1.",
        "",
        "Correcciones de contrato probadas en `guatemala_base_full`:",
        "",
        "- `Orderables`: `packSize` se envia como `netContent`.",
        "- `Orderables`: se genera `dispensableObject` con `dispensingUnit` y `displayUnit`, y se mapea con `TO_OBJECT` a `dispensable`.",
        "- `ProgramOrderables`: `category` se envia como `orderableDisplayCategoryId` con `TO_ID_BY_CODE`.",
        "- `FacilityTypeApprovedProducts`: `orderable` usa `TO_OBJECT_BY_PRODUCT_CODE`.",
        "- `RequisitionGroupProgramSchedules`: `dropOffFacility` se omite porque el API espera objeto `Facility`, no boolean.",
        "- `SupplyLines`: se conserva una fila por `program + supervisoryNode` porque el API exige esa unicidad.",
        "",
        "## Detalle por workbook",
        "",
    ]

    workbook_names = [
        "Programs.xlsx",
        "OrderableDisplayCategories.xlsx",
        "FacilityTypes.xlsx",
        "FacilityOperators.xlsx",
        "GeographicLevels.xlsx",
        "GeographicZones.xlsx",
        "Facilities.xlsx",
        "SotckCardLineItemReasons.xlsx",
        "ValidReasons.xlsx",
        "ValidSources.xlsx",
        "ValidDestination.xlsx",
        "SupportedPrograms.xlsx",
        "ProcessingSchedules.xlsx",
        "ProcessingPeriods.xlsx",
        "RequisitionGroupProgramSchedules.xlsx",
        "Nodes.xlsx",
        "SupervisoryNodes.xlsx",
        "RequisitionGroups.xlsx",
        "SupplyLines.xlsx",
        "Orderables.xlsx",
        "CatalogItems.xlsx",
        "ProgramOrderables.xlsx",
        "FacilityTypeApprovedProducts.xlsx",
    ]

    for workbook in workbook_names:
        lines.append(f"### {workbook}")
        rows = issues.get(workbook, [])
        if not rows:
            lines.append("- Sin errores detectados en las validaciones cruzadas aplicadas.")
        else:
            for finding, status in rows:
                lines.append(f"- Error/hallazgo: {finding}")
                lines.append(f"  Estado: {status}")
        lines.append("")

    lines.extend(
        [
            "## Notas de importacion",
            "",
            "- `guatemala-base` esta probado contra DEV; `guatemala-complete` todavia debe probarse entidad por entidad.",
            "- Proximo paso recomendado: correr prueba real de `guatemala-complete` con las correcciones ya validadas en `guatemala_base_full` y monitorear primero `FacilityTypeApprovedProducts`, porque tiene 224952 filas.",
            "- Para una prueba intermedia mas rapida antes del full completo, crear una variante por bloques: primero productos+FTAP con 100-500 orderables, luego requisiciones/supply lines.",
            "- No se genero `CatalogItems.csv` para el motor porque ese nombre apunta al endpoint CCE `/api/catalogItems`; el maestro recibido parece describir catalogo/productos de consumo.",
            "- `ValidSources_source`, `ValidDestinations_source`, `SupportedPrograms`, `Nodes` y `CatalogItems_source` son auxiliares: el motor oficial no los carga como entidades finales.",
            "",
        ]
    )
    report_path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--masters", default=str(SOURCE_DIR))
    parser.add_argument("--output", default="seed-data/guatemala-complete")
    parser.add_argument("--report", default="docs/reporte-maestros-openlmis-2026.md")
    args = parser.parse_args()
    build(Path(args.masters), Path(args.output), Path(args.report))


if __name__ == "__main__":
    main()
