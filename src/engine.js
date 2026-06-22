import { spawn } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

// Genera config.properties para el motor oficial (openlmis-refdata-seed).
function buildProperties(config, dataDir) {
  return [
    `host=${config.openlmisUrl}`,
    `login=${config.username}`,
    `password=${config.password}`,
    `clientId=${config.oauthClientId}`,
    `clientSecret=${config.oauthClientSecret}`,
    `updateAllowed=${config.updateAllowed}`,
    `autoVerifyEmails=${config.autoVerifyEmails}`,
    `directory=${dataDir}`
  ].join('\n') + '\n';
}

// Corre el jar del motor en un directorio de trabajo temporal que contiene config.properties.
// El motor oficial lee config.properties desde su directorio de ejecución (cwd).
export function runEngine(config, dataDir, logStream) {
  const workDir = fs.mkdtempSync(path.join(os.tmpdir(), 'olmis-seed-'));
  fs.writeFileSync(path.join(workDir, 'config.properties'), buildProperties(config, dataDir));

  return new Promise(resolve => {
    let stdout = '';
    let stderr = '';
    const child = spawn('java', ['-jar', config.seedJarPath], { cwd: workDir });

    child.stdout.on('data', d => { stdout += d; if (logStream) logStream.write(d); });
    child.stderr.on('data', d => { stderr += d; if (logStream) logStream.write(d); });
    child.on('error', err => resolve({ code: -1, stdout, stderr: `${stderr}\n${err.message}`, workDir }));
    child.on('close', code => resolve({ code, stdout, stderr, workDir }));
  });
}
