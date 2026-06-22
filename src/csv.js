import fs from 'node:fs';
import { parse } from 'csv-parse/sync';

function stripBom(text) {
  return text.charCodeAt(0) === 0xfeff ? text.slice(1) : text;
}

function detectDelimiter(text) {
  const first = text.split(/\r?\n/).find(l => l.trim().length > 0) || '';
  const commas = (first.match(/,/g) || []).length;
  const semis = (first.match(/;/g) || []).length;
  return semis > commas ? ';' : ',';
}

// Filas como arreglos (para mappings, donde el encabezado puede o no estar).
export function readMatrix(filePath) {
  const text = stripBom(fs.readFileSync(filePath, 'utf8'));
  const delimiter = detectDelimiter(text);
  return parse(text, { skip_empty_lines: true, delimiter, bom: true, relax_column_count: true, trim: true });
}

// Filas como objetos + lista de encabezados (para los CSV de datos).
export function readRecords(filePath) {
  const text = stripBom(fs.readFileSync(filePath, 'utf8'));
  const delimiter = detectDelimiter(text);
  const records = parse(text, {
    columns: true, skip_empty_lines: true, delimiter, bom: true, relax_column_count: true, trim: true
  });
  const firstLine = text.split(/\r?\n/).find(l => l.trim().length > 0) || '';
  const headers = (parse(firstLine, { delimiter, bom: true })[0] || []).map(h => String(h).trim());
  return { headers, records };
}
