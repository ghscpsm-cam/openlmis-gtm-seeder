# Guatemala base seed

Set inicial generado desde los maestros entregados por el cliente en:

`/Users/jairo/Downloads/Maestros_OpenLMIS_2026`

El set vive en `seed-data/guatemala-base/` y cubre la base necesaria antes de productos,
programas soportados, nodos supervisores, requisition groups y reglas de stock:

| Entidad | Archivo generado | Filas |
|---|---:|---:|
| Programs | `Programs.csv` | 7 |
| OrderableDisplayCategories | `OrderableDisplayCategories.csv` | 4 |
| FacilityTypes | `FacilityTypes.csv` | 16 |
| GeographicLevels | `GeographicLevels.csv` | 3 |
| GeographicZones | `GeographicZones.csv` | 363 |
| Facilities | `Facilities.csv` | 496 |

## Formatos CSV

```csv
Programs.csv
code,name
```

```csv
OrderableDisplayCategories.csv
code,name,displayOrder,active
```

```csv
FacilityTypes.csv
code,name
```

```csv
GeographicLevels.csv
code,name,levelNumber
```

```csv
GeographicZones.csv
code,name,level,parent
```

```csv
Facilities.csv
code,name,description,type,geographicZone,active,enabled,goLiveDate,isSdp
```

Cada CSV tiene su par `<Entidad>_mapping.csv`, requerido por el motor oficial
`openlmis-refdata-seed`.

## Normalizaciones aplicadas

- `GeographicZones.xlsx`: se usa la hoja `GeographicZones`, no `GeographicZones (MSPAS)`.
  La hoja MSPAS usa niveles `ddriss`, `services`, `networks` que no existen en
  `GeographicLevels.xlsx`, y además no cubre todas las zonas referenciadas por facilities.
- `GeographicLevels.xlsx`: el código `departament` se corrige a `department` para alinearlo
  con la hoja `GeographicZones` y con la convención de OpenLMIS.
- `FacilityTypes.xlsx`: se deduplica por `code`. El maestro trae códigos repetidos
  (`otro`, `hosp`, `jur`, `ps`), pero OpenLMIS requiere un único tipo por código.
- Booleanos `t/f` y `TRUE/FALSE` se normalizan a `true/false`.
- Fechas de go-live se normalizan a `yyyy-mm-dd`.

## Hallazgos en maestros fuente

- `FacilityTypes.xlsx` tiene códigos duplicados:
  `otro` aparece 9 veces, `hosp` 4, `jur` 2 y `ps` 3.
- `GeographicZones (MSPAS)` no es consistente con `GeographicLevels.xlsx`:
  referencia `ddriss`, `services` y `networks`, que no existen como niveles.
- `Facilities.xlsx` no queda totalmente cubierta por `GeographicZones (MSPAS)`;
  sí queda cubierta por la hoja `GeographicZones`.
- `RequisitionGroups.xlsx` tiene 217 filas con coma final en `memberFacilities`.
- `SupervisoryNodes.xlsx` tiene referencias a 49 child nodes/facilities que no existen
  en los maestros base revisados, además de comas finales y dobles comas.
- `SupplyLines.xlsx` referencia tres supervisory nodes no encontrados:
  `SN-distrito-santa-elena-iii`, `-zona-18`, `SN-distrito-san-rafael-la-laguna-ii`.
- `ProcessingPeriods.xlsx` usa IDs de schedule (`1`, `2`, `3`) en vez de códigos
  (`m`, `b`, `t`); esto deberá mapearse antes de sembrar períodos.

## Prueba en DEV

Antes de probar el seed se reconstruyó un baseline limpio en `openlmisdev` y se otorgaron
rights de seed al usuario `admin` con `scripts/grant_seed_admin_dev.sql`.

El nginx del ref-distro aplica rate limit (`20r/s`) cuando el host es `localhost`.
El motor oficial solicita muchos tokens/lookups y falla con `429 Too Many Requests`.
En DEV se debe usar el host allowlisted del deployment:

```bash
cd /opt/openlmis-seeder
docker compose -f docker-compose.seed.yml run --rm \
  -e OPENLMIS_URL=http://10.10.20.22 \
  -e OPENLMIS_USERNAME=admin \
  -e OPENLMIS_PASSWORD=password \
  seeder import dev guatemala-base
```

Resultado verificado en `openlmisdev`:

```text
Motor exit code: 0
Resultado: OK
Programs: 7
FacilityTypes: 18 total en BD (2 bootstrap + 16 Guatemala)
GeographicLevels: 3
GeographicZones: 363
Facilities: 496
```
