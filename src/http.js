import axios from 'axios';

// Reusado del openlmis-importer: cliente HTTP con reintentos y refresh de token.
function sleep(ms) {
  return new Promise(resolve => setTimeout(resolve, ms));
}

export class HttpClient {
  constructor(config, authClient, logger) {
    this.config = config;
    this.authClient = authClient;
    this.logger = logger;
    this.client = axios.create({
      baseURL: config.openlmisUrl,
      timeout: config.httpTimeoutMs,
      validateStatus: () => true
    });
  }

  async request(method, url, options = {}) {
    return this.requestWithRetry(method, url, options, true);
  }

  async requestWithRetry(method, url, options, allowAuthRetry) {
    const maxAttempts = options.retry === false ? 1 : 3;
    const maxRateLimitRetries = 8;
    let lastError;
    let rateLimitRetries = 0;

    for (let attempt = 1; attempt <= maxAttempts; attempt += 1) {
      const token = await this.authClient.getToken();
      const started = Date.now();

      try {
        const response = await this.client.request({
          method,
          url,
          data: options.data,
          params: options.params,
          headers: { Authorization: `Bearer ${token}`, ...(options.headers || {}) }
        });

        const durationMs = Date.now() - started;
        this.logger.info({ method, url, status: response.status, durationMs, attempt }, 'HTTP request');

        if (response.status === 401 && allowAuthRetry) {
          this.authClient.invalidate();
          return this.requestWithRetry(method, url, options, false);
        }
        if (response.status === 429 && rateLimitRetries < maxRateLimitRetries) {
          rateLimitRetries += 1;
          await sleep(500 * rateLimitRetries);
          attempt -= 1;
          continue;
        }
        if (response.status >= 500 && attempt < maxAttempts) {
          await sleep(500 * attempt * attempt);
          continue;
        }
        return response;
      } catch (error) {
        lastError = error;
        this.logger.warn({ method, url, attempt, error: error.message }, 'HTTP network error');
        if (attempt < maxAttempts) {
          await sleep(500 * attempt * attempt);
          continue;
        }
      }
    }
    throw lastError;
  }

  async get(url, options = {}) {
    return this.request('GET', url, options);
  }
}
