class ApiService {
    constructor() {
        this.baseURL = process.env.REACT_APP_API_BASE_URL || 'http://localhost:5000';
        this.timeout = parseInt(process.env.REACT_APP_API_TIMEOUT) || 10000;
        this.tokenKey = process.env.REACT_APP_TOKEN_KEY || 'access_token';
    }

    getToken() {
        return localStorage.getItem(this.tokenKey);
    }

    setToken(token) {
        if (token) {
            localStorage.setItem(this.tokenKey, token);
        } else {
            localStorage.removeItem(this.tokenKey);
        }
    }

    getUser() {
        const userKey = process.env.REACT_APP_USER_KEY || 'user';
        const userData = localStorage.getItem(userKey);
        return userData ? JSON.parse(userData) : null;
    }

    setUser(user) {
        const userKey = process.env.REACT_APP_USER_KEY || 'user';
        if (user) {
            localStorage.setItem(userKey, JSON.stringify(user));
        } else {
            localStorage.removeItem(userKey);
        }
    }

    clearAuth() {
        this.setToken(null);
        this.setUser(null);
    }

    isAuthenticated() {
        const token = this.getToken();
        return !!token;
    }

    buildHeaders(customHeaders = {}) {
        const headers = {
            'Content-Type': 'application/json',
            ...customHeaders
        };

        const token = this.getToken();
        if (token) {
            headers.Authorization = `Bearer ${token}`;
        }

        return headers;
    }

    async handleResponse(response) {
        const contentType = response.headers.get('content-type');
        let data;

        if (contentType && contentType.includes('application/json')) {
            data = await response.json();
        } else {
            data = await response.text();
        }

        if (!response.ok) {
            if (response.status === 401) {
                this.clearAuth();
                if (window.location.pathname !== '/auth') {
                    window.location.href = '/auth';
                }
            }

            const error = new Error(data.error || data.message || `HTTP ${response.status}`);
            error.status = response.status;
            error.data = data;
            throw error;
        }

        return data;
    }

    async request(endpoint, options = {}) {
        const { method = 'GET', body, headers: customHeaders, ...customOptions } = options;

        const url = endpoint.startsWith('http') ? endpoint : `${this.baseURL}${endpoint}`;

        const config = {
            method,
            headers: this.buildHeaders(customHeaders),
            ...customOptions
        };

        if (body) {
            config.body = typeof body === 'string' ? body : JSON.stringify(body);
        }

        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), this.timeout);

        try {
            const response = await fetch(url, {
                ...config,
                signal: controller.signal
            });

            clearTimeout(timeoutId);
            return await this.handleResponse(response);
        } catch (error) {
            clearTimeout(timeoutId);

            if (error.name === 'AbortError') {
                throw new Error('Request timeout');
            }

            if (!error.status) {
                throw new Error('Network error. Please check your connection.');
            }

            throw error;
        }
    }

    async get(endpoint, options = {}) {
        return this.request(endpoint, { ...options, method: 'GET' });
    }

    async post(endpoint, body, options = {}) {
        return this.request(endpoint, { ...options, method: 'POST', body });
    }

    async put(endpoint, body, options = {}) {
        return this.request(endpoint, { ...options, method: 'PUT', body });
    }

    async patch(endpoint, body, options = {}) {
        return this.request(endpoint, { ...options, method: 'PATCH', body });
    }

    async delete(endpoint, options = {}) {
        return this.request(endpoint, { ...options, method: 'DELETE' });
    }

    async login(credentials) {
        const response = await this.post('/auth/login', credentials);

        if (response.access_token) {
            this.setToken(response.access_token);
            this.setUser(response.user);
        }

        return response;
    }

    async register(userData) {
        const response = await this.post('/auth/register', userData);
        return response;
    }

    async logout() {
        try {
            if (this.isAuthenticated()) {
                await this.post('/auth/logout');
            }
        } catch (error) {
            console.warn('Logout request failed:', error);
        } finally {
            this.clearAuth();
        }
    }

    async getProfile() {
        return this.get('/auth/profile');
    }

    async updateProfile(profileData) {
        return this.put('/auth/profile', profileData);
    }

    async changePassword(passwordData) {
        return this.post('/auth/change-password', passwordData);
    }

    async sendMessage(message) {
        return this.post('/api/chat', { message });
    }

    async getChatHistory() {
        return this.get('/api/history');
    }

    async uploadDocument(formData) {
        return this.request('/api/documents/upload', {
            method: 'POST',
            body: formData,
            headers: {}
        });
    }

    async getDocuments() {
        return this.get('/api/documents');
    }

    async deleteDocument(documentId) {
        return this.delete(`/api/documents/${documentId}`);
    }
}

const apiService = new ApiService();
export default apiService;

export { ApiService };
