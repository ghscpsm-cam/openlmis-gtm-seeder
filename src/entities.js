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
  FacilityOperators: { requires: [], uniqueBy: 'code' },
  GeographicLevels: { requires: [], uniqueBy: 'code' },
  GeographicZones: { requires: ['GeographicLevels'], uniqueBy: 'code' },
  Facilities: { requires: ['FacilityTypes', 'GeographicZones'], uniqueBy: 'code' },
  StockCardLineItemReasons: { requires: [], uniqueBy: 'name' },
  ValidReasons: { requires: ['Programs', 'FacilityTypes', 'StockCardLineItemReasons'], uniqueBy: null },
  ValidSources_source: { requires: ['Programs', 'FacilityTypes', 'Nodes'], uniqueBy: null },
  ValidDestinations_source: { requires: ['Programs', 'FacilityTypes', 'Nodes'], uniqueBy: null },
  ProcessingSchedules: { requires: [], uniqueBy: 'code' },
  ProcessingPeriods: { requires: ['ProcessingSchedules'], uniqueBy: null },
  RequisitionGroupProgramSchedules: { requires: ['Programs', 'ProcessingSchedules'], uniqueBy: 'code' },
  SupervisoryNodes: { requires: ['Facilities'], uniqueBy: 'code' },
  RequisitionGroups: { requires: ['SupervisoryNodes', 'Facilities', 'RequisitionGroupProgramSchedules'], uniqueBy: 'code' },
  SupplyLines: { requires: ['SupervisoryNodes', 'Programs', 'Facilities'], uniqueBy: null },
  ProgramOrderables: { requires: ['Programs', 'OrderableDisplayCategories'], uniqueBy: null },
  Orderables: { requires: ['ProgramOrderables'], uniqueBy: 'productCode' },
  CatalogItems_source: { requires: ['Orderables', 'OrderableDisplayCategories'], uniqueBy: 'orderableCode' },
  FacilityTypeApprovedProducts: { requires: ['FacilityTypes', 'Orderables', 'Programs'], uniqueBy: null },
  SupportedPrograms: { requires: ['Facilities', 'Programs'], uniqueBy: null },
  Nodes: { requires: ['Facilities'], uniqueBy: 'referenceId' },
  Roles: { requires: [], uniqueBy: 'name' },
  Users: { requires: [], uniqueBy: 'username' },
  UserContactDetails: { requires: ['Users'], uniqueBy: 'username' }
};

export const ENTITY_ORDER = Object.keys(ENTITIES);
