#!/usr/bin/env node
import fs from 'node:fs';
import path from 'node:path';
import { Command } from 'commander';
import { loadConfig, seedDataDir } from './config.js';
import { createLogger, consoleInfo, consoleError } from './logger.js';
import { AuthClient } from './auth.js';
import { HttpClient } from './http.js';
import { validateSet } from './validate.js';
import { runEngine } from './engine.js';
import { writeReport } from './report.js';

const VALID_ENVS = ['dev', 'test'];

function requireEnv(env) {
  if (!VALID_ENVS.includes(env)) {
    consoleError(`Ambiente inválido: "${env}". Usa: ${VALID_ENVS.join(' | ')}. (prod no está permitido)`);
    process.exit(2);
  }
}

function resolveSetDir(baseDir, set) {
  const dir = path.join(baseDir, set);
  if (!fs.existsSync(dir)) {
    consoleError(`No existe el set de datos: ${dir}`);
    process.exit(2);
  }
  return dir;
}

function printValidation(validation) {
  for (const r of validation.results) {
    consoleInfo(`  ${r.name}: filas=${r.rows} [${r.ok ? 'OK' : 'ERROR'}]`);
    r.errors.forEach(e => consoleInfo(`      ✗ ${e}`));
    r.warnings.forEach(w => consoleInfo(`      ! ${w}`));
  }
}

async function makeClients(env) {
  const config = loadConfig();
  const logger = createLogger(config, env);
  const auth = new AuthClient(config, logger);
  const http = new HttpClient(config, auth, logger);
  return { config, logger, auth, http };
}

async function preCheck(http) {
  const res = await http.get('/api/programs');
  if (res.status !== 200) throw new Error(`Pre-check falló: GET /api/programs → HTTP ${res.status}`);
  const programs = Array.isArray(res.data) ? res.data : (res.data?.content || []);
  return programs.length;
}

// --- check ---
async function cmdCheck(env) {
  requireEnv(env);
  const { config, logger, auth, http } = await makeClients(env);
  await auth.getToken();
  const programs = await preCheck(http);
  consoleInfo('Check correcto');
  consoleInfo(`Ambiente: ${env}`);
  consoleInfo(`URL: ${config.openlmisUrl}`);
  consoleInfo(`Usuario: ${config.username}`);
  consoleInfo(`referenceDataUserId: ${auth.referenceDataUserId || '(no disponible)'}`);
  consoleInfo(`Programas visibles: ${programs}`);
  consoleInfo(`Log: ${logger.logFile}`);
}

// --- dry-run (validación estructural, no toca OpenLMIS, no requiere credenciales) ---
async function cmdDryRun(set) {
  const dir = resolveSetDir(seedDataDir(), set);
  consoleInfo(`Validación estructural del set "${set}" (${dir})`);
  const validation = validateSet(dir);
  printValidation(validation);
  consoleInfo(validation.ok ? 'Validación estructural: OK' : 'Validación estructural: CON ERRORES');
  process.exitCode = validation.ok ? 0 : 1;
}

// --- import (valida → motor → reporte) ---
async function cmdImport(env, set, options) {
  requireEnv(env);
  const startedAt = new Date();
  const { config, logger, auth, http } = await makeClients(env);
  const dir = resolveSetDir(config.paths.seedData, set);

  logger.info({ env, set, dir }, 'Inicio de seed');

  // 1. pre-check de conectividad
  await auth.getToken();
  const programs = await preCheck(http);
  consoleInfo(`Pre-check OpenLMIS: OK (${programs} programas visibles)`);

  // 2. validación estructural
  consoleInfo('Validación estructural...');
  const validation = validateSet(dir);
  printValidation(validation);
  if (!validation.ok) {
    const report = writeReport({ config, env, set, validation, engineResult: null, startedAt, logFile: logger.logFile });
    consoleError('Abortado: el set no pasó la validación estructural.');
    consoleInfo(`Resumen: ${report.summaryPath}`);
    process.exit(1);
  }

  // 3. confirmación si updateAllowed
  if (config.updateAllowed && !options.yes) {
    consoleError('updateAllowed=true puede MODIFICAR datos existentes en OpenLMIS.');
    consoleError('Re-ejecuta con --yes para confirmar la carga con actualizaciones.');
    process.exit(3);
  }

  // 4. ejecutar el motor
  consoleInfo(`Ejecutando motor (commit ${config.seedCommit})...`);
  const logStream = fs.createWriteStream(logger.logFile, { flags: 'a' });
  const engineResult = await runEngine(config, dir, logStream);
  logStream.end();

  // 5. reporte
  const report = writeReport({ config, env, set, validation, engineResult, startedAt, logFile: logger.logFile });
  consoleInfo('Resumen');
  consoleInfo(`  Motor exit code: ${engineResult.code}`);
  consoleInfo(`  Resultado: ${report.success ? 'OK' : 'CON ERRORES'}`);
  if (report.errorLines.length) consoleInfo(`  Errores detectados: ${report.errorLines.length}`);
  consoleInfo(`  Snapshot: ${report.snapDir}`);
  consoleInfo(`  Summary: ${report.summaryPath}`);
  consoleInfo(`  Log: ${logger.logFile}`);
  if (!report.success) process.exitCode = 1;
}

// --- template (imprime un par csv+mapping de ejemplo para una entidad) ---
async function cmdTemplate(entity) {
  consoleInfo(`# ${entity}.csv`);
  consoleInfo('code,name');
  consoleInfo('EJEMPLO-001,Nombre de ejemplo');
  consoleInfo('');
  consoleInfo(`# ${entity}_mapping.csv`);
  consoleInfo('from,to,type,entityName,defaultValue');
  consoleInfo('code,code,DIRECT,,');
  consoleInfo('name,name,DIRECT,,');
}

async function main() {
  const program = new Command();
  program
    .name('seed')
    .description('Seeder de datos maestros de OpenLMIS (wrapper del openlmis-refdata-seed oficial)')
    .version('0.1.0');

  program.command('check')
    .argument('<env>', 'dev | test')
    .description('Verifica configuración, autenticación y conectividad')
    .action(cmdCheck);

  program.command('dry-run')
    .argument('<set>', 'nombre del set en seed-data/ (p.ej. minimal)')
    .description('Validación estructural del set (no toca OpenLMIS, no escribe)')
    .action(cmdDryRun);

  program.command('import')
    .argument('<env>', 'dev | test')
    .argument('<set>', 'nombre del set en seed-data/')
    .option('--yes', 'confirmar carga cuando updateAllowed=true')
    .description('Valida y siembra datos maestros vía el motor oficial')
    .action(cmdImport);

  program.command('template')
    .argument('<entity>', 'nombre de la entidad (p.ej. Facilities)')
    .description('Imprime un par csv+mapping de ejemplo')
    .action(cmdTemplate);

  await program.parseAsync(process.argv);
}

main().catch(error => {
  consoleError(error.stack || error.message);
  process.exit(2);
});
