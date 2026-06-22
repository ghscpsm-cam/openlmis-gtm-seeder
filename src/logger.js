import fs from 'node:fs';
import path from 'node:path';
import pino from 'pino';

function timestampForFile() {
  return new Date().toISOString().replace(/[:.]/g, '').replace('T', '_');
}

export function createLogger(config, env) {
  fs.mkdirSync(config.paths.logs, { recursive: true });
  const suffix = env ? `${env}_` : '';
  const logFile = path.join(config.paths.logs, `seed_${suffix}${timestampForFile()}.log`);
  const destination = pino.destination({ dest: logFile, sync: false });
  const logger = pino(
    { level: config.logLevel, base: { app: 'openlmis-seeder' }, timestamp: pino.stdTimeFunctions.isoTime },
    destination
  );
  logger.logFile = logFile;
  return logger;
}

export function consoleInfo(message) {
  process.stdout.write(`${message}\n`);
}

export function consoleError(message) {
  process.stderr.write(`${message}\n`);
}
