// Catálogo de entidades gestionadas y su orden de dependencias.
// `requires`: entidades de las que depende (deben existir en OpenLMIS o cargarse antes).
// `uniqueBy`: columna que debe ser única dentro del CSV (normalmente `code`).
//
// NOTA: las columnas reales que necesita cada CSV se derivan del *_mapping.csv (columna `from`),
// no se fijan aquí. Estos datos son representativos para referencedata 15.4.0 y deben validarse
// contra la instancia real al construir los mappings definitivos.
//
// El primer bloque sigue el orden del enum SourceFile del motor oficial openlmis-refdata-seed.
// Las entidades auxiliares con sufijo `_source` no las procesa el JAR directamente; sirven para
// validar/transportar maestros que requieren una carga posterior fuera del motor oficial.
export const ENTITIES = {
  Organizations: { requires: [], uniqueBy: 'code' },
  Programs: { requires: [], uniqueBy: 'code' },
  FacilityTypes: { requires: [], uniqueBy: 'code' },
  FacilityOperators: { requires: [], uniqueBy: 'code' },
  GeographicLevels: { requires: [], uniqueBy: 'code' },
  GeographicZones: { requires: ['GeographicLevels'], uniqueBy: 'code' },
  Facilities: { requires: ['FacilityTypes', 'GeographicZones'], uniqueBy: 'code' },
  StockCardLineItemReasons: { requires: [], uniqueBy: 'name' },
  ValidReasons: { requires: ['Programs', 'FacilityTypes', 'StockCardLineItemReasons'], uniqueBy: null },
  ValidSources: { requires: ['Programs', 'FacilityTypes'], uniqueBy: null },
  ValidDestinations: { requires: ['Programs', 'FacilityTypes'], uniqueBy: null },
  OrderableDisplayCategories: { requires: [], uniqueBy: 'code' },
  TradeItems: { requires: [], uniqueBy: null },
  Orderables: { requires: ['Programs', 'OrderableDisplayCategories'], uniqueBy: 'productCode' },
  Lots: { requires: ['Orderables'], uniqueBy: null },
  FacilityTypeApprovedProducts: { requires: ['FacilityTypes', 'Orderables', 'Programs'], uniqueBy: null },
  ProcessingSchedules: { requires: [], uniqueBy: 'code' },
  SupervisoryNodes: { requires: ['Facilities'], uniqueBy: 'code' },
  ProcessingPeriods: { requires: ['ProcessingSchedules'], uniqueBy: null },
  RequisitionGroupProgramSchedules: { requires: ['Programs', 'ProcessingSchedules'], uniqueBy: 'code' },
  RequisitionGroups: { requires: ['SupervisoryNodes', 'Facilities', 'RequisitionGroupProgramSchedules'], uniqueBy: 'code' },
  SupplyLines: { requires: ['SupervisoryNodes', 'Programs', 'Facilities'], uniqueBy: null },
  Roles: { requires: [], uniqueBy: 'name' },
  Users: { requires: [], uniqueBy: 'username' },
  AuthUsers: { requires: ['Users'], uniqueBy: 'username' },
  UserContactDetails: { requires: ['Users'], uniqueBy: 'username' },
  CatalogItems: { requires: [], uniqueBy: null },
  InventoryItems: { requires: ['Facilities', 'Orderables'], uniqueBy: null },

  // Entidades auxiliares usadas por los maestros Guatemala 2026.
  ValidSources_source: { requires: ['Programs', 'FacilityTypes', 'Nodes'], uniqueBy: null },
  ValidDestinations_source: { requires: ['Programs', 'FacilityTypes', 'Nodes'], uniqueBy: null },
  ProgramOrderables: { requires: ['Programs', 'OrderableDisplayCategories'], uniqueBy: null },
  CatalogItems_source: { requires: ['Orderables', 'OrderableDisplayCategories'], uniqueBy: 'orderableCode' },
  SupportedPrograms: { requires: ['Facilities', 'Programs'], uniqueBy: null },
  Nodes: { requires: ['Facilities'], uniqueBy: 'referenceId' }
};

export const ENTITY_ORDER = Object.keys(ENTITIES);
