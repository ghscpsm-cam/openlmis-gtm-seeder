import fs from 'node:fs';
import path from 'node:path';
import { readMatrix, readRecords } from './csv.js';
import { ENTITIES, ENTITY_ORDER } from './entities.js';

// Columnas de origen declaradas en un *_mapping.csv (primer campo `from` de cada fila).
function mappingFromColumns(mappingPath) {
  const rows = readMatrix(mappingPath);
  const cols = [];
  rows.forEach((row, i) => {
    const first = (row[0] || '').trim();
    if (!first) return;                                   // fila sin `from` (p.ej. USE_DEFAULT)
    if (i === 0 && first.toLowerCase() === 'from') return; // encabezado opcional
    cols.push(first);
  });
  return [...new Set(cols)];
}

// Entidades presentes en el directorio (CSV de datos, excluyendo los *_mapping.csv).
export function listEntities(dataDir) {
  const files = fs.existsSync(dataDir) ? fs.readdirSync(dataDir) : [];
  return files
    .filter(f => /\.csv$/i.test(f) && !/_mapping\.csv$/i.test(f))
    .map(f => f.replace(/\.csv$/i, ''));
}

// Validación estructural de un set (no toca OpenLMIS).
export function validateSet(dataDir) {
  const present = listEntities(dataDir);
  const presentSet = new Set(present);
  const ordered = [
    ...ENTITY_ORDER.filter(e => presentSet.has(e)),
    ...present.filter(e => !ENTITY_ORDER.includes(e))
  ];

  const results = ordered.map(name => {
    const csvPath = path.join(dataDir, `${name}.csv`);
    const mappingPath = path.join(dataDir, `${name}_mapping.csv`);
    const def = ENTITIES[name];
    const errors = [];
    const warnings = [];
    let rows = 0;

    if (!fs.existsSync(mappingPath)) {
      errors.push(`Falta el mapping: ${name}_mapping.csv`);
    }

    if (fs.existsSync(csvPath) && fs.existsSync(mappingPath)) {
      const { headers, records } = readRecords(csvPath);
      rows = records.length;
      if (rows === 0) warnings.push('CSV sin filas de datos');

      const required = mappingFromColumns(mappingPath);
      const missing = required.filter(c => !headers.includes(c));
      if (missing.length) errors.push(`Columnas del mapping ausentes en el CSV: ${missing.join(', ')}`);

      const uniqueBy = def && Object.prototype.hasOwnProperty.call(def, 'uniqueBy')
        ? def.uniqueBy
        : (headers.includes('code') ? 'code' : null);
      if (uniqueBy && headers.includes(uniqueBy)) {
        const seen = new Map();
        records.forEach((r, idx) => {
          const line = idx + 2;
          const v = (r[uniqueBy] || '').trim();
          if (!v) { errors.push(`Fila ${line}: ${uniqueBy} vacío`); return; }
          if (seen.has(v)) errors.push(`${uniqueBy} duplicado: "${v}" (filas ${seen.get(v)} y ${line})`);
          else seen.set(v, line);
        });
      }

      for (const dep of def?.requires || []) {
        if (!presentSet.has(dep)) {
          warnings.push(`Depende de ${dep}, que no está en el set (debe existir en OpenLMIS o cargarse antes)`);
        }
      }
    }

    if (!def) warnings.push('Entidad sin definición específica: solo se valida el par csv+mapping');

    return { name, csvPath, mappingPath, rows, ok: errors.length === 0, errors, warnings, managed: !!def };
  });

  return { ok: results.every(r => r.ok), results, present };
}
