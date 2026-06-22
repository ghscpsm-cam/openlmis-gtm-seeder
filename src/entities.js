// Catálogo de entidades gestionadas y su orden de dependencias (Fase A — set mínimo).
// `requires`: entidades de las que depende (deben existir en OpenLMIS o cargarse antes).
// `uniqueBy`: columna que debe ser única dentro del CSV (normalmente `code`).
//
// NOTA: las columnas reales que necesita cada CSV se derivan del *_mapping.csv (columna `from`),
// no se fijan aquí. Estos datos son representativos para referencedata 15.4.0 y deben validarse
// contra la instancia real al construir los mappings definitivos.
export const ENTITIES = {
  Programs: { requires: [], uniqueBy: 'code' },
  OrderableDisplayCategories: { requires: [], uniqueBy: 'code' },
  FacilityTypes: { requires: [], uniqueBy: 'code' },
  GeographicLevels: { requires: [], uniqueBy: 'code' },
  GeographicZones: { requires: ['GeographicLevels'], uniqueBy: 'code' },
  Facilities: { requires: ['FacilityTypes', 'GeographicZones'], uniqueBy: 'code' },
  Roles: { requires: [], uniqueBy: 'name' },
  Users: { requires: [], uniqueBy: 'username' },
  UserContactDetails: { requires: ['Users'], uniqueBy: 'username' }
};

export const ENTITY_ORDER = Object.keys(ENTITIES);
