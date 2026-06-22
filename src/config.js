import { z } from 'zod';

const bool = z.enum(['true', 'false']);

const envSchema = z.object({
  OPENLMIS_URL: z.string().min(1),
  OPENLMIS_OAUTH_CLIENT_ID: z.string().min(1),
  OPENLMIS_OAUTH_CLIENT_SECRET: z.string().min(1),
  OPENLMIS_USERNAME: z.string().min(1),
  OPENLMIS_PASSWORD: z.string().min(1),
  // Mapean a config.properties del motor oficial:
  SEED_UPDATE_ALLOWED: bool.default('false'),       // updateAllowed
  SEED_AUTO_VERIFY_EMAILS: bool.default('true'),     // autoVerifyEmails
  // Motor:
  SEED_COMMIT: z.string().default('14730436363895c638071a16aed8fa53e7097519'),
  SEED_JAR_PATH: z.string().default('/app/engine/seed.jar'),
  SEEDER_SEED_DATA_DIR: z.string().default('/seed-data'),
  // Operación:
  SEEDER_LOG_LEVEL: z.string().default('info'),
  SEEDER_HTTP_TIMEOUT_MS: z.coerce.number().int().positive().default(180000),
  SEEDER_TOKEN_REFRESH_MARGIN_SECONDS: z.coerce.number().int().positive().default(200)
});

function normalizeUrl(url) {
  const value = url.replace(/\/$/, '');
  if (!/^https?:\/\//.test(value)) throw new Error('OPENLMIS_URL debe iniciar con http:// o https://');
  return value;
}

// Solo el directorio de sets — no requiere credenciales (lo usa dry-run).
export function seedDataDir() {
  return process.env.SEEDER_SEED_DATA_DIR || '/seed-data';
}

export function loadConfig() {
  const result = envSchema.safeParse(process.env);
  if (!result.success) {
    const details = result.error.issues.map(i => `${i.path.join('.')}: ${i.message}`).join('\n');
    throw new Error(`Configuración inválida en .env:\n${details}`);
  }
  const env = result.data;
  return {
    openlmisUrl: normalizeUrl(env.OPENLMIS_URL),
    oauthClientId: env.OPENLMIS_OAUTH_CLIENT_ID,
    oauthClientSecret: env.OPENLMIS_OAUTH_CLIENT_SECRET,
    username: env.OPENLMIS_USERNAME,
    password: env.OPENLMIS_PASSWORD,
    updateAllowed: env.SEED_UPDATE_ALLOWED === 'true',
    autoVerifyEmails: env.SEED_AUTO_VERIFY_EMAILS === 'true',
    seedCommit: env.SEED_COMMIT,
    seedJarPath: env.SEED_JAR_PATH,
    logLevel: env.SEEDER_LOG_LEVEL,
    httpTimeoutMs: env.SEEDER_HTTP_TIMEOUT_MS,
    tokenRefreshMarginSeconds: env.SEEDER_TOKEN_REFRESH_MARGIN_SECONDS,
    paths: {
      seedData: env.SEEDER_SEED_DATA_DIR,
      data: '/data',
      processed: '/data/processed',
      rejected: '/data/rejected',
      logs: '/data/logs'
    }
  };
}
