# Reporte de errores - Maestros OpenLMIS 2026

Fuente: `/Users/jairo/Downloads/Maestros_OpenLMIS_2026`
Set generado: `seed-data/guatemala-complete`

## Resumen

- `guatemala-complete` incluye el set base probado y CSV adicionales/auxiliares para los maestros restantes.
- `guatemala_base_full` es el set completo compacto para validar contratos del seeder/API con pocos registros.
- Las correcciones mecanicas se aplicaron en los CSV generados.
- Los puntos marcados como `Hace falta` requieren decision funcional o prueba contra el API real.
- `CatalogItems.xlsx`, `SupportedPrograms.xlsx` y `Nodes.xlsx` se generan como fuentes auxiliares cuando el motor oficial no tiene una entidad equivalente directa.

## Prueba real guatemala_base_full

- Fecha de prueba: 2026-06-30.
- Ambiente: `openlmisdev` / `dev`.
- Resultado: `OK` con `Motor exit code: 0`.
- Summary remoto: `/opt/openlmis-seeder/data/processed/summary_guatemala_base_full_dev_2026-06-30_044128502Z.txt`.
- Log remoto: `/opt/openlmis-seeder/data/logs/seed_dev_2026-06-30_044008461Z.log`.
- Conteos cargados: programs=7, facility_types=18, geographic_levels=3, geographic_zones=363, facilities=10, processing_schedules=3, processing_periods=6, supervisory_nodes=10, requisition_groups=2, supply_lines=12, orderables=10, facility_type_approved_products=10, users=1.

Correcciones de contrato probadas en `guatemala_base_full`:

- `Orderables`: `packSize` se envia como `netContent`.
- `Orderables`: se genera `dispensableObject` con `dispensingUnit` y `displayUnit`, y se mapea con `TO_OBJECT` a `dispensable`.
- `ProgramOrderables`: `category` se envia como `orderableDisplayCategoryId` con `TO_ID_BY_CODE`.
- `FacilityTypeApprovedProducts`: `orderable` usa `TO_OBJECT_BY_PRODUCT_CODE`.
- `RequisitionGroupProgramSchedules`: `dropOffFacility` se omite porque el API espera objeto `Facility`, no boolean.
- `SupplyLines`: se conserva una fila por `program + supervisoryNode` porque el API exige esa unicidad.

## Detalle por workbook

### Programs.xlsx
- Sin errores detectados en las validaciones cruzadas aplicadas.

### OrderableDisplayCategories.xlsx
- Sin errores detectados en las validaciones cruzadas aplicadas.

### FacilityTypes.xlsx
- Error/hallazgo: Codigos duplicados: hosp=4, jur=2, otro=9, ps=3
  Estado: Arreglado en CSV: se conserva la primera fila por codigo.

### FacilityOperators.xlsx
- Sin errores detectados en las validaciones cruzadas aplicadas.

### GeographicLevels.xlsx
- Error/hallazgo: Codigo de nivel geografico 'departament' no coincide con GeographicZones.
  Estado: Arreglado en CSV: se cambio a 'department'.

### GeographicZones.xlsx
- Sin errores detectados en las validaciones cruzadas aplicadas.

### Facilities.xlsx
- Sin errores detectados en las validaciones cruzadas aplicadas.

### SotckCardLineItemReasons.xlsx
- Error/hallazgo: El nombre del archivo fuente tiene typo: 'Sotck'.
  Estado: Arreglado en CSV: se genera StockCardLineItemReasons.csv.

### ValidReasons.xlsx
- Sin errores detectados en las validaciones cruzadas aplicadas.

### ValidSources.xlsx
- Error/hallazgo: El endpoint /api/validSources requiere stockmanagement.nodes.nodeId; el motor oficial no procesa Nodes.
  Estado: CSV generado como ValidSources_source.csv; hace falta paso adicional para crear nodes y valid_source_assignments.

### ValidDestination.xlsx
- Error/hallazgo: Faltan 7 combinaciones facility/program; ejemplos: [('BCA00001', 'inm'), ('BCA00001', 'petv'), ('BCA00001', 'san'), ('BCA00001', 'sr'), ('BCA00001', 'tub'), ('BCA00001', 'vih'), ('BCA00001', 'zoo')].
  Estado: Arreglado en CSV: se agregan usando el tipo de facility de Facilities.xlsx.
- Error/hallazgo: El endpoint /api/validDestinations requiere stockmanagement.nodes.nodeId; el motor oficial no procesa Nodes.
  Estado: CSV generado como ValidDestinations_source.csv; hace falta paso adicional para crear nodes y valid_destination_assignments.

### SupportedPrograms.xlsx
- Error/hallazgo: El motor oficial no procesa SupportedPrograms como entidad propia.
  Estado: CSV generado como auxiliar; hace falta definir si se carga por otro endpoint o si queda cubierto por otros maestros.

### ProcessingSchedules.xlsx
- Sin errores detectados en las validaciones cruzadas aplicadas.

### ProcessingPeriods.xlsx
- Error/hallazgo: scheduleid usa IDs numericos en vez de codigos de ProcessingSchedules.
  Estado: Arreglado en CSV: se mapea 1/2/3 a m/b/t.

### RequisitionGroupProgramSchedules.xlsx
- Error/hallazgo: dropOffFacility trae valores booleanos, pero el API espera un objeto Facility si se envia el campo.
  Estado: Arreglado en mapping: se omite dropOffFacility por ahora; probado en guatemala_base_full.

### Nodes.xlsx
- Error/hallazgo: El motor oficial no procesa Nodes como entidad propia.
  Estado: CSV generado como auxiliar; hace falta definir consumidor.

### SupervisoryNodes.xlsx
- Error/hallazgo: 40 filas tienen coma final o doble coma en childNodes.
  Estado: Arreglado en CSV: listas limpiadas.
- Error/hallazgo: 49 childNodes no existen: ['FAHOS00427', 'FAHOS00428', 'FAHOS00429', 'FAHOS00430', 'FAHOS00431', 'FAHOS00432', 'FAHOS00433', 'FAHOS00434', 'FAHOS00435', 'FAHOS00436', 'FAHOS00437', 'FAHOS00438', 'FAHOS00439', 'FAHOS00440', 'FAHOS00441', 'FAHOS00442', 'FAHOS00443', 'FAHOS00444', 'FAHOS00445', 'FAHOS00446'].
  Estado: Arreglado parcialmente en CSV: se removieron de childNodes; hace falta corregir maestro fuente.
- Error/hallazgo: 78 filas tienen multiples parentNode.
  Estado: Arreglado parcialmente en CSV: se conserva el primer parent; hace falta confirmar jerarquia correcta.

### RequisitionGroups.xlsx
- Error/hallazgo: 102 codigos duplicados por programa; ejemplo: [('RG-Central', 7), ('RG-DDRISS', 7), ('RG-HOSPITALES', 7), ('RG-CHIMALTENANGO', 7), ('RG-CHIQUIMULA', 7), ('RG-ESCUINTLA', 7), ('RG- GUATEMALA CENTRAL', 7), ('RG-GUATEMALA NOROCCIDENTE', 7), ('RG-GUATEMALA NORORIENTE', 7), ('RG-GUATEMALA SUR', 7)].
  Estado: Arreglado en CSV: se fusionan filas por code y se combinan requisitionGroupProgramSchedules.
- Error/hallazgo: 217 filas tienen coma final o doble coma en memberFacilities.
  Estado: Arreglado en CSV: listas limpiadas.
- Error/hallazgo: 14 filas tienen multiples SupervisoryNode.
  Estado: Arreglado parcialmente en CSV: se conserva el primer supervisoryNode; hace falta confirmar modelo.
- Error/hallazgo: Hay codigos con espacio despues de RG-, por ejemplo RG- GUATEMALA CENTRAL.
  Estado: Hace falta arreglar: no se cambio para no romper referencias existentes.

### SupplyLines.xlsx
- Error/hallazgo: 7 filas no tienen supplyingFacility.
  Estado: Arreglado parcialmente en CSV: se excluyen; hace falta definir supplyingFacility.
- Error/hallazgo: 546 filas traen varios supplyingFacility en una celda.
  Estado: Arreglado en CSV: se expanden a una fila por facility.
- Error/hallazgo: 1638 filas quedan duplicadas por programa+nodo supervisor despues de expandir supplyingFacility.
  Estado: Arreglado en CSV: se conserva la primera fila porque el API exige unicidad por program/supervisoryNode.

### Orderables.xlsx
- Error/hallazgo: El maestro no trae toda la estructura anidada tipica de orderables/dispensable de OpenLMIS.
  Estado: Arreglado en CSV/mapping: packSize se envia como netContent y se genera dispensableObject probado en guatemala_base_full.

### CatalogItems.xlsx
- Error/hallazgo: 48 filas vacias al final; primera fila vacia Excel 5358.
  Estado: Arreglado en CSV: se excluyen filas sin orderable_code.
- Error/hallazgo: El CatalogItems del motor oficial corresponde a /api/catalogItems de CCE/equipment, no al catalogo de productos de consumo.
  Estado: CSV generado como CatalogItems_source.csv, no como CatalogItems.csv; hace falta definir transformacion si se desea cargar por API.

### ProgramOrderables.xlsx
- Error/hallazgo: El payload de Orderables espera orderableDisplayCategoryId, no un objeto orderableCategory.
  Estado: Arreglado en mapping y probado en guatemala_base_full.

### FacilityTypeApprovedProducts.xlsx
- Error/hallazgo: El tipo TO_OBJECT_BY_PRODUCTCODE genera productcode y provoca NPE en el motor.
  Estado: Arreglado en mapping: se usa TO_OBJECT_BY_PRODUCT_CODE, probado en guatemala_base_full.

## Notas de importacion

- `guatemala-base` esta probado contra DEV; `guatemala-complete` todavia debe probarse entidad por entidad.
- Proximo paso recomendado: correr prueba real de `guatemala-complete` con las correcciones ya validadas en `guatemala_base_full` y monitorear primero `FacilityTypeApprovedProducts`, porque tiene 224952 filas.
- Para una prueba intermedia mas rapida antes del full completo, crear una variante por bloques: primero productos+FTAP con 100-500 orderables, luego requisiciones/supply lines.
- No se genero `CatalogItems.csv` para el motor porque ese nombre apunta al endpoint CCE `/api/catalogItems`; el maestro recibido parece describir catalogo/productos de consumo.
- `ValidSources_source`, `ValidDestinations_source`, `SupportedPrograms`, `Nodes` y `CatalogItems_source` son auxiliares: el motor oficial no los carga como entidades finales.
