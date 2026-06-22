import fs from 'node:fs';
import path from 'node:path';

function timestampForFile() {
  return new Date().toISOString().replace(/[:.]/g, '').replace('T', '_');
}

// Heurística inicial para clasificar la salida del motor (texto plano).
// TODO: afinar el parser contra la salida real del jar una vez que se ejecute end-to-end.
function extractErrorLines(engineResult) {
  if (!engineResult) return [];
  const text = `${engineResult.stdout}\n${engineResult.stderr}`;
  return text.split(/\r?\n/).filter(l => /error|exception|failed|fail\b/i.test(l) && l.trim().length > 0);
}

export function writeReport({ config, env, set, validation, engineResult, startedAt, logFile }) {
  fs.mkdirSync(config.paths.processed, { recursive: true });
  fs.mkdirSync(config.paths.rejected, { recursive: true });

  const errorLines = extractErrorLines(engineResult);
  const success = !!engineResult && engineResult.code === 0 && errorLines.length === 0;
  const destDir = success ? config.paths.processed : config.paths.rejected;

  const stamp = timestampForFile();
  const snapDir = path.join(destDir, `${set}_${env}_${stamp}`);
  fs.mkdirSync(snapDir, { recursive: true });
  for (const r of validation.results) {
    if (fs.existsSync(r.csvPath)) fs.copyFileSync(r.csvPath, path.join(snapDir, path.basename(r.csvPath)));
    if (fs.existsSync(r.mappingPath)) fs.copyFileSync(r.mappingPath, path.join(snapDir, path.basename(r.mappingPath)));
  }

  const lines = [];
  lines.push(`Seed set: ${set}`);
  lines.push(`Ambiente: ${env}`);
  lines.push(`Inicio: ${startedAt.toISOString()}`);
  lines.push(`Fin: ${new Date().toISOString()}`);
  lines.push(`Entidades en el set: ${validation.results.length}`);
  lines.push(`Validación estructural: ${validation.ok ? 'OK' : 'CON ERRORES'}`);
  if (engineResult) {
    lines.push(`Motor exit code: ${engineResult.code}`);
    lines.push(`Resultado: ${success ? 'OK' : 'CON ERRORES'}`);
  } else {
    lines.push('Motor: no ejecutado');
  }
  lines.push('');
  lines.push('Por entidad:');
  for (const r of validation.results) {
    const tag = r.ok ? 'OK' : 'ERROR';
    let line = `  - ${r.name}: filas=${r.rows} estructural=${tag}`;
    if (r.errors.length) line += ` [${r.errors.join('; ')}]`;
    if (r.warnings.length) line += ` (avisos: ${r.warnings.join('; ')})`;
    lines.push(line);
  }
  if (errorLines.length) {
    lines.push('');
    lines.push('Líneas de error del motor (primeras 50):');
    errorLines.slice(0, 50).forEach(l => lines.push(`  ${l}`));
  }
  lines.push('');
  lines.push(`Log completo: ${logFile}`);
  lines.push(`Snapshot: ${snapDir}`);

  const summaryPath = path.join(destDir, `summary_${set}_${env}_${stamp}.txt`);
  fs.writeFileSync(summaryPath, lines.join('\n') + '\n');
  return { success, summaryPath, snapDir, errorLines };
}
