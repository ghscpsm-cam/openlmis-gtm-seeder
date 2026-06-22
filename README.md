# OpenLMIS Seeder

Sembrador de **datos maestros** de OpenLMIS (programas, facilities, zonas geográficas, productos,
usuarios, roles…). Es un wrapper operativo con la **misma UX que el `openlmis-importer`** (verbos
`check` / `dry-run` / `import`, validación previa, `processed/`/`rejected/`, logs y reporte legible),
que usa el **openlmis-refdata-seed oficial** como motor de escritura (jar Java, commit fijado).

> Capa 2 del paraguas `openlmis-gua-platform`. El importer mete **transacciones**; este seeder mete
> **datos maestros**. Ver `PLAN.md`.

## Cómo se usa (se siente como el importer)

```bash
seed check dev                 # auth + conectividad
seed dry-run minimal           # validación estructural (no toca OpenLMIS, no escribe)
seed import dev minimal        # valida → siembra vía el motor → reporte
seed template Facilities       # imprime un par csv+mapping de ejemplo
```

`seed` es un launcher fino (`bin/seed`) que por debajo hace
`docker compose -f docker-compose.seed.yml run --rm seeder <verbo>`, igual que el importer.
Instalación: `ln -s "$PWD/bin/seed" /usr/local/bin/seed` (o un alias de shell).

> **No hay `run_seed.sh`.** Toda la lógica (exigir dev/test, pre-check, validación, log con fecha,
> processed/rejected, confirmación si `updateAllowed`) vive dentro de los verbos del CLI.

## Instalación

```bash
cp .env.example .env        # completar OPENLMIS_PASSWORD y credenciales
docker compose -f docker-compose.seed.yml build seeder   # nombrar el servicio: está tras el profile cli
seed check dev
```

## Estructura de datos

Cada entidad necesita un par de archivos en `seed-data/<set>/`:

```
seed-data/minimal/
├── Programs.csv         Programs_mapping.csv
├── FacilityTypes.csv    FacilityTypes_mapping.csv
├── GeographicLevels.csv GeographicLevels_mapping.csv
├── GeographicZones.csv  GeographicZones_mapping.csv
└── Facilities.csv       Facilities_mapping.csv
```

- El `*.csv` lleva los datos; el `*_mapping.csv` define cómo se transforma cada columna (DSL del
  motor: `DIRECT`, `TO_OBJECT_BY_CODE`, `USE_DEFAULT`, etc. — ver `docs/mappings.md`).
- La validación estructural deriva las columnas requeridas **del propio mapping** (columna `from`),
  revisa códigos únicos y el orden de dependencias (ver `docs/dependencias.md`).

## Resultados

- `data/processed/` — snapshot + summary de cargas OK.
- `data/rejected/`  — snapshot + summary + errores de cargas con problemas o validación fallida.
- `data/logs/`      — log completo por corrida (`seed_<env>_<timestamp>.log`).

## Ambientes

`<env>` ∈ `{dev, test}` (prod no permitido). En modo standalone, las credenciales salen de `.env`;
el `<env>` es etiqueta de seguridad. Cuando se invoca desde `platform seed <env>`, la Capa Platform
provee las credenciales del ambiente correspondiente.

## Limitaciones (heredadas del motor oficial)

- **El motor no tiene dry-run.** `seed dry-run` es validación **estructural**, no simula el resultado
  real de la API.
- **AGPL-3.0**: el motor es copyleft; avisar si se distribuyen modificaciones.
- **Idempotencia parcial**: re-correr puede duplicar salvo donde el motor limpia; `updateAllowed=true`
  exige `--yes`.
- **Pin de commit** `14730436…` (sep-2025), validado contra **referencedata 15.4.0**. Los mappings de
  `seed-data/minimal` son representativos y deben afinarse contra la instancia real.
