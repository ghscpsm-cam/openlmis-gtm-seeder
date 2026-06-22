# Mappings (DSL del motor oficial)

Cada `<Entidad>_mapping.csv` tiene columnas: `from,to,type,entityName,defaultValue`.

| type | Qué hace |
|---|---|
| `DIRECT` | Copia el valor tal cual. |
| `DIRECT_DATE` | Convierte a fecha ISO (yyyy-MM-dd). |
| `USE_DEFAULT` | Inserta `defaultValue` (deja `from` vacío). |
| `SKIP` | Omite el campo. |
| `TO_OBJECT_BY_<campo>` | Busca en OpenLMIS por ese campo y embebe el objeto. |
| `TO_ID_BY_<campo>` | Busca por ese campo y deja solo el id. |
| `TO_ARRAY_BY_<campo>` | Variante de arreglo (entrada `[v1,v2,v3]`). |
| `TO_ARRAY_FROM_FILE_BY_<campo>` | Cruza con otro CSV del set. |
| `TO_OBJECT_FROM_FILE_BY_EMAIL` | Específico para emails (usuarios). |
| `FIND_CATALOG_ITEM_TO_OBJECT` | Parsea identificadores de catálogo con separador `||`. |

## Ejemplo: GeographicZones_mapping.csv
```
from,to,type,entityName,defaultValue
code,code,DIRECT,,
name,name,DIRECT,,
level,level,TO_OBJECT_BY_CODE,GeographicLevel,
```

## Reglas
- Los `TO_OBJECT_BY_CODE` asumen que el `code` referido es **único** en OpenLMIS.
- La validación estructural del seeder exige que toda columna `from` (no vacía) exista en el CSV.
- Códigos: convención en MAYÚSCULAS, sin espacios, prefijos por tipo, para evitar ambigüedad.

> Estos mappings deben afinarse contra **referencedata 15.4.0**: los campos obligatorios reales de
> cada entidad se confirman ejecutando el motor contra la instancia y revisando los errores del API.
