# Plan — `openlmis-seeder`

Wrapper operativo (código propio) que usa **openlmis-refdata-seed** como motor para sembrar
**datos maestros** en OpenLMIS, con la misma UX que el `openlmis-importer`
(validación previa, `processed/`/`rejected/`, logs con fecha, resumen y reporte legible de errores).

> El importer mete **transacciones** (stock events/lotes). Este seeder mete **datos maestros**
> (programas, facilities, zonas, productos, usuarios, roles…). Son capas complementarias, no
> competidoras: el seeder deja un servidor funcional desde cero, el importer le carga movimientos encima.

> **Contexto:** este repo es la **Capa 2** del paraguas `openlmis-gua-platform` (ver
> `../openlmis-gua-platform/PLAN.md`). El MSPAS lo invoca vía `platform seed <env>`, que por debajo
> llama al CLI `seed` de este repo. Capa 1 = plataforma/infra; Capa 3 = `openlmis-importer`.

---

## 0. Diagnóstico (Etapa 1) — conclusiones

| Pregunta | Conclusión |
|---|---|
| ¿Repo separado del importer? | **Sí.** Stack distinto (Java/upstream de terceros vs Node propio), ciclo de vida y permisos distintos. Repo nuevo: `openlmis-seeder`. |
| ¿Vale la pena el refdata-seed oficial? | **Sí.** Cubre ~24 entidades del referencedata API con DSL de mapping y orden de dependencias ya resuelto. Reescribir eso en Node sería semanas. Se usa como **caja negra** (no se modifica su Java). |
| ¿Más avanzado que el importer? | Ni más ni menos: **otra capa.** El importer es más pulido en UX pero estrecho (solo stock events). El seeder es amplio pero crudo. El valor del wrapper es ponerle la UX del importer. |
| Mito "auth no corre con BD vacía" | **Falso como ventaja del seeder.** Ambos usan la misma API + OAuth. OpenLMIS bootstrapea por migraciones un admin/`user-client` mínimos, así que el auth de la API funciona en instalación fresca. El valor del seeder es la **cobertura de maestros**, no saltarse el auth. |

### Limitaciones / riesgos del refdata-seed
- **Sin releases ni tags.** Historial casi muerto: 2 commits en 2022 y **un único commit en sep-2025**. → fijar commit es obligatorio.
- **Licencia AGPL-3.0** (copyleft). Uso interno OK; distribuir modificaciones obliga a publicar el fuente. Avisar al cliente.
- **No tiene dry-run.** Solo `updateAllowed` true/false; escribe directo a la API. → el dry-run/validación vive en NUESTRO wrapper.
- **Salida cruda** (log plano). → el wrapper parsea stdout/exit-code para armar el reporte legible.
- **Acoplado a la versión del referencedata.** Hay que validar contra la versión real del cliente.
- **Modelo de usuarios** partido: `Users` + `UserContactDetails` + `EmailDetails` + `AuthUsers`.
- **Idempotencia parcial:** re-correr puede duplicar salvo donde el motor limpia (valid sources/destinations). Cuidado con `updateAllowed`.

### Versión OpenLMIS del cliente (verificado en producción)
Imágenes activas del `openlmis-ref-distro` en prod (`ssh openlmis`):

| Servicio | Versión |
|---|---|
| **referencedata** (lo que consume el seeder) | **15.4.0** |
| stockmanagement | 5.3.0 |
| auth | 4.4.0 |
| requisition | 8.5.0 / fulfillment 9.3.0 |
| postgres | 14-debezium |

→ referencedata **15.4.0** es reciente y **alinea con el commit nuevo del seeder** (sep-2025,
"Improve products upload"). **Commit a fijar:**
`SEED_COMMIT=14730436363895c638071a16aed8fa53e7097519`.

**Pendiente:** confirmar que **dev** corre la misma versión. Entrar interactivo (el `ProxyJump` pide auth) y correr:
```bash
ssh openlmisdev
grep OL_REFERENCEDATA_VERSION ~/openlmis-ref-distro/.env
```

---

## 1. Alcance en dos fases

- **Fase A — versión mínima (smoke test).** Datos propios chicos (1–2 filas por entidad) de un set
  mínimo que deje OpenLMIS funcional. Objetivo: probar que wrapper + contenedor + seeder funcionan
  end-to-end contra referencedata 15.4.0.
- **Fase B — archivos del cliente.** Recién con A funcionando, validar/corregir los CSV que mandó el
  cliente (headers, códigos únicos, dependencias, campos obligatorios) y documentar qué cambios necesitan.
  La validación es un entregable; hoy no sabemos si tienen errores.

### Set mínimo sugerido para Fase A (orden de dependencias)
1. Programs
2. OrderableDisplayCategories
3. FacilityTypes
4. GeographicLevels → GeographicZones → Facilities
5. Orderables/Products (+ Program Orderables)
6. FacilityTypeApprovedProducts
7. StockCardLineItemReasons → ValidReasons / ValidSources / ValidDestinations
8. Roles → Users → AuthUsers → UserContactDetails (+ EmailDetails)

> Entidades de requisición (SupervisoryNodes, RequisitionGroups, SupplyLines) quedan para después
> del smoke test, salvo que el cliente las necesite ya.

---

## 2. Arquitectura

```
┌────────────────────────────────────────────────────────────┐
│  CLI `seed`  (verbos idénticos al importer, sin run_seed.sh)│
│   seed check <env>          → auth + GET /api/programs       │
│   seed dry-run <set>        → validación estructural, no API │
│   seed import <env> <set>   → valida → motor → reporte       │
│   seed template <entity>    → imprime plantilla csv+mapping  │
│        │                                                    │
│        ▼  (toda la lógica/seguridad vive en el comando)     │
│  Wrapper Node (código propio, estilo importer)             │
│        │                                                    │
│        ▼ (docker run efímero, solo en `import`)             │
│  Motor: openlmis-refdata-seed (jar Java, commit fijado)    │
│        │  config.properties + directory de CSV/mapping      │
│        ▼                                                    │
│  OpenLMIS referencedata 15.4.0  (API + OAuth)               │
└────────────────────────────────────────────────────────────┘
```

El wrapper Node **reutiliza** módulos del importer: `auth.js`, `http.js`, `logger.js`,
`output.js`, `csv-reader.js`, `config.js` (adaptado), `validate.js` (adaptado a maestros).

**No hay `run_seed.sh`.** Igual que el importer, no existe un script bash monolítico: toda la
orquestación y la seguridad (exigir dev|test, pre-check, validación de archivos/headers, log con
fecha, processed/rejected, confirmación si `updateAllowed=true`) vive **dentro de los comandos del CLI**
(como el importer lo hace en `runImport`). El operador solo escribe `seed <verbo> <params>`.

---

## 3. Estructura del repo

```
openlmis-seeder/
├── PLAN.md                      # este documento
├── README.md
├── bin/
│   └── seed                     # launcher fino → docker compose run --rm seeder "$@"
├── src/                         # wrapper Node (estilo importer) = entrypoint del contenedor
│   ├── index.js                 # CLI commander: check | dry-run | import | template
│   ├── config.js                # env + rutas + SEED_COMMIT
│   ├── auth.js  http.js  logger.js   # reusados del importer
│   ├── validate.js              # validación estructural de pares csv+mapping
│   ├── engine.js                # invoca el motor (jar) y parsea salida
│   ├── report.js                # summary + reporte legible de errores
│   └── output.js                # mueve a processed/ y rejected/
├── docker/
│   ├── Dockerfile.seeder        # multi-stage: build jar (pin commit) + runtime
│   └── Dockerfile.wrapper       # node:20-alpine para el wrapper (opcional)
├── docker-compose.seed.yml      # servicios wrapper + seeder (perfil cli)
├── seed-data/
│   ├── minimal/                 # Fase A (Entidad.csv + Entidad_mapping.csv)
│   └── client/                  # Fase B (archivos del cliente validados)
├── data/
│   ├── processed/  rejected/  logs/      # salidas (gitignored)
├── docs/
│   ├── dependencias.md          # orden de carga entre entidades
│   ├── campos_obligatorios.md   # campos mínimos por entidad/header
│   └── mappings.md              # DSL y ejemplos por entidad
├── .env.dev.example
├── .env.test.example
├── .gitignore                   # .env.*, config.properties, data/, *.jar
└── .dockerignore
```

---

## 4. Contenedor y Compose (Etapa 3)

### `docker/Dockerfile.seeder` (motor, pin por commit)
- **Stage build:** imagen con JDK + Gradle → `git clone` del repo oficial + `git checkout $SEED_COMMIT`
  → `gradle build` → produce `openlmis-refdata-seed-*.jar`.
- **Stage runtime:** JRE liviano + el jar. `ENTRYPOINT java -jar ...`.
- `ARG SEED_COMMIT=14730436363895c638071a16aed8fa53e7097519`.

### `docker-compose.seed.yml`
- Servicio `seeder` (perfil `cli`): monta `seed-data/<set>` como `directory`, monta `data/logs`,
  `network_mode: host` (igual que el importer), `config.properties` generado en runtime.
- `config.properties` se arma desde `.env.<env>` y **nunca se commitea**.

### Secretos
- `.gitignore`: `.env.*` (excepto `.example`), `config.properties`, `data/`, `*.jar`.
- Credenciales separadas por ambiente: `.env.dev`, `.env.test`.

---

## 5. CLI `seed` — mismos verbos que el importer (Etapa 4)

**Sin `run_seed.sh`.** El CLI Node (commander) es el entrypoint del contenedor, igual que el importer.
El operador lo invoca con `seed <verbo> <params>` mediante el launcher `bin/seed`, que solo
reenvía a `docker compose -f docker-compose.seed.yml run --rm seeder "$@"`.

| Importer | Seeder (este repo) | Qué hace |
|---|---|---|
| `importer check` | `seed check <env>` | Auth + `GET /api/programs`. Aborta si no responde 200. |
| `importer dry-run <file>` | `seed dry-run <set>` | Validación **estructural** (no toca la API, no escribe). |
| `importer import <file>` | `seed import <env> <set>` | Valida → corre el motor → parsea → reporte. |
| `importer template` | `seed template <entity>` | Imprime plantilla `csv` + `mapping` de la entidad. |

```bash
# UX final (idéntica en espíritu al importer):
seed check dev
seed dry-run minimal
seed import dev minimal
seed template Facilities > seed-data/minimal/Facilities.csv
```
> Instalación del launcher: symlink `bin/seed` a `/usr/local/bin/seed` (o alias de shell). Por debajo
> sigue siendo `docker compose run --rm seeder <verbo>`, exactamente como se documenta el importer.

### Lógica dentro de `seed import` (lo que antes iba en run_seed.sh)
Todo vive en el comando Node, como el importer en `runImport`:
1. **Exigir `dev|test`** (sin default a prod); rechazar cualquier otro valor.
2. **Pre-check OpenLMIS:** auth + `GET /api/programs` → abortar si no responde 200.
3. **Validar archivos:** existen `*.csv` + `*_mapping.csv` por entidad esperada.
4. **Validar headers mínimos** contra `docs/campos_obligatorios.md`.
5. **Log con fecha/hora:** `data/logs/seed_<env>_YYYYMMDD-HHMMSS.log`.
6. **Correr motor** (contenedor efímero del jar), capturando stdout+stderr al log.
7. **Mover archivos:** OK → `data/processed/`, con error → `data/rejected/`.
8. **Resumen legible** por entidad (conteos, ruta del log) + exit code ≠ 0 si hubo errores.
9. **Confirmación extra** (escribir `CONFIRMO`) si se corre con `updateAllowed=true`.

> **Dry-run:** el motor no lo soporta; el verbo `seed dry-run` cumple ese rol a nivel **estructural**
> (pares csv+mapping, headers, campos obligatorios, códigos únicos, orden de dependencias). No simula
> el resultado real de la API; se documenta la limitación. `seed import` igual corre esa validación
> internamente antes de escribir (como el importer valida dentro de `import`).

---

## 6. Diseño de datos (Etapa 2)

- **Mappings por entidad** con el DSL del seeder: `DIRECT`, `DIRECT_DATE`, `USE_DEFAULT`, `SKIP`,
  `TO_OBJECT_BY_CODE`, `TO_ID_BY_USERNAME`, `TO_ARRAY_FROM_FILE_BY_*`, `FIND_CATALOG_ITEM_TO_OBJECT`.
- **Normalización de códigos únicos:** convención por entidad (mayúsculas, sin espacios, prefijos por tipo)
  para que los `TO_OBJECT_BY_CODE` resuelvan sin ambigüedad.
- **Campos obligatorios:** tabla por entidad en `docs/campos_obligatorios.md`.
- **Dependencias:** documentadas en `docs/dependencias.md` y aplicadas por el orden de carga.
- **Muestras de prueba:** `seed-data/minimal/` con 1–2 filas por entidad.

---

## 7. Reporte de errores (notificación al cliente)

Modelo importer: **reporte legible**, sin email/Slack.
- Consola: resumen al terminar.
- `data/logs/seed_<env>_<ts>.log`: salida completa.
- `data/processed/`: archivos cargados OK.
- `data/rejected/`: archivos/entidades con error + detalle parseado del motor.
- `summary` con conteos por entidad y exit code ≠ 0 si hubo errores.

---

## 8. Riesgos a vigilar
- AGPL-3.0 (avisar al cliente si distribuye modificaciones).
- Re-correr puede duplicar (idempotencia parcial); `updateAllowed` con confirmación.
- Compatibilidad motor ↔ referencedata 15.4.0: validar en Fase A antes de invertir en mappings.
- Parseo de la salida del jar es frágil (texto plano) → contrato mínimo: exit code + grep de errores.
- Modelo de usuarios partido (UserContactDetails/EmailDetails/AuthUsers).

---

## 9. Orden de trabajo
1. **Tarea 0** — confirmar versión de dev (= prod 15.4.0). Fijar `SEED_COMMIT`.
2. Scaffolding del repo + `Dockerfile.seeder` (build del jar pin) + `docker-compose.seed.yml`.
3. Wrapper Node CLI: verbos `check` + `dry-run` (reusando módulos del importer).
4. `engine.js` (invoca jar) + `report.js`/`output.js` + verbo `import` + launcher `bin/seed`.
5. `seed-data/minimal/` (set mínimo Fase A) + mappings.
6. **Smoke test end-to-end** en `dev`.
7. Documentar y pasar a **Fase B** (validar archivos del cliente).
