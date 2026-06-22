import fs from 'node:fs';
import path from 'node:path';

function timestampForFile() {
  return new Date().toISOString().replace(/[:.]/g, '').replace('T', '_');
}

// Parser de la salida del motor (log de Spring Boot, texto plano).
// Cuenta solo líneas de nivel ERROR reales (`... ERROR 17 --- ...`) e incluye el detalle
// (message/messageKey/Caused by) que las sigue, hasta el próximo registro con timestamp.
// Las WARN (p.ej. "will not be processed due to missing file") NO cuentan como error.
function extractEngineErrors(engineResult) {
  if (!engineResult) return { count: 0, lines: [] };
  const all = `${engineResult.stdout}\n${engineResult.stderr}`.split(/\r?\n/);
  const lines = [];
  let count = 0;
  for (let i = 0; i < all.length; i += 1) {
    const isError = / ERROR \d+ ---/.test(all[i]);
    const isFatal = /Application startup failed|BUILD FAILED/i.test(all[i]);
    if (!isError && !isFatal) continue;
    count += 1;
    lines.push(all[i].replace(/\s+$/, ''));
    for (let j = i + 1; j < all.length && j < i + 8; j += 1) {
      if (/^\d{4}-\d{2}-\d{2} /.test(all[j])) break;   // siguiente registro de log
      if (all[j].trim()) lines.push(`    ${all[j].trim()}`);
    }
  }
  return { count, lines };
}

export function writeReport({ config, env, set, validation, engineResult, startedAt, logFile }) {
  fs.mkdirSync(config.paths.processed, { recursive: true });
  fs.mkdirSync(config.paths.rejected, { recursive: true });

  const { count: errorCount, lines: errorLines } = extractEngineErrors(engineResult);
  const success = !!engineResult && engineResult.code === 0 && errorCount === 0;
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
    lines.push(`Entidades con error (motor): ${errorCount}`);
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
  return { success, summaryPath, snapDir, errorLines, errorCount };
}
