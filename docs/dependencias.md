# Orden de dependencias entre entidades

El seeder carga (y valida) las entidades en este orden. Una entidad no debe cargarse antes que
aquellas de las que depende (deben existir ya en OpenLMIS o ir antes en el mismo set).

| # | Entidad | Depende de | Único por |
|---|---|---|---|
| 1 | Programs | — | code |
| 2 | OrderableDisplayCategories | — | code |
| 3 | FacilityTypes | — | code |
| 4 | GeographicLevels | — | code |
| 5 | GeographicZones | GeographicLevels | code |
| 6 | Facilities | FacilityTypes, GeographicZones | code |
| 7 | Roles | — | name |
| 8 | Users | — | username |
| 9 | UserContactDetails | Users | username |

> Set mínimo de Fase A: 1, 3, 4, 5, 6 (programas + cadena geo→facilities). Usuarios/roles y el resto
> de entidades (productos, FTAP, reasons, nodos supervisores, supply lines, períodos) se agregan
> después del smoke test, según lo que el cliente necesite.

El orden y las dependencias están declarados en `src/entities.js`.
