import axios from 'axios';

// Reusado del openlmis-importer: login OAuth password-grant contra OpenLMIS.
export class AuthClient {
  constructor(config, logger) {
    this.config = config;
    this.logger = logger;
    this.token = null;
    this.expiresAt = 0;
    this.referenceDataUserId = null;
  }

  async getToken() {
    const now = Math.floor(Date.now() / 1000);
    if (this.token && now < this.expiresAt - this.config.tokenRefreshMarginSeconds) {
      return this.token;
    }
    await this.login();
    return this.token;
  }

  invalidate() {
    this.token = null;
    this.expiresAt = 0;
  }

  async login() {
    const url = `${this.config.openlmisUrl}/api/oauth/token`;
    const params = new URLSearchParams();
    params.set('grant_type', 'password');
    params.set('username', this.config.username);
    params.set('password', this.config.password);

    try {
      const response = await axios.post(url, params.toString(), {
        timeout: this.config.httpTimeoutMs,
        auth: { username: this.config.oauthClientId, password: this.config.oauthClientSecret },
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' }
      });

      const data = response.data;
      if (!data.access_token) throw new Error('La respuesta OAuth no incluye access_token');

      const now = Math.floor(Date.now() / 1000);
      this.token = data.access_token;
      this.expiresAt = now + Number(data.expires_in || 1200);
      this.referenceDataUserId = data.referenceDataUserId || null;

      this.logger.info({
        username: data.username,
        referenceDataUserId: this.referenceDataUserId,
        expiresIn: data.expires_in
      }, 'OAuth login correcto');
    } catch (error) {
      const message = error.response?.data?.error_description
        || error.response?.data?.error
        || error.response?.data?.message
        || error.message;
      throw new Error(`No se pudo autenticar en OpenLMIS: ${message}`);
    }
  }
}
