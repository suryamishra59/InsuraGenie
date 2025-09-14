export const API_CONFIG = {
    BASE_URL: process.env.REACT_APP_API_BASE_URL || 'http://localhost:5000',
    TIMEOUT: parseInt(process.env.REACT_APP_API_TIMEOUT) || 10000,
    TOKEN_KEY: process.env.REACT_APP_TOKEN_KEY || 'access_token',
    USER_KEY: process.env.REACT_APP_USER_KEY || 'user'
};

export const APP_CONFIG = {
    NAME: process.env.REACT_APP_NAME || 'InsuraGenie',
    VERSION: process.env.REACT_APP_VERSION || '1.0.0',
    ENV: process.env.REACT_APP_ENV || 'development',
    DEBUG: process.env.REACT_APP_DEBUG === 'true'
};

export const ENDPOINTS = {
    AUTH: {
        LOGIN: '/auth/login',
        REGISTER: '/auth/register',
        LOGOUT: '/auth/logout',
        PROFILE: '/auth/profile',
        CHANGE_PASSWORD: '/auth/change-password'
    },
    CHAT: {
        SEND_MESSAGE: '/api/chat',
        HISTORY: '/api/history',
        TEST: '/api/test'
    },
    DOCUMENTS: {
        UPLOAD: '/api/documents/upload',
        LIST: '/api/documents',
        DELETE: '/api/documents'
    }
};

export const VALIDATION_RULES = {
    PASSWORD_MIN_LENGTH: 6,
    EMAIL_REGEX: /^[^\s@]+@[^\s@]+\.[^\s@]+$/,
    PHONE_REGEX: /^\+?[\d\s\-()]+$/
};

export const ERROR_MESSAGES = {
    NETWORK_ERROR: 'Network error. Please check your connection.',
    TIMEOUT_ERROR: 'Request timeout. Please try again.',
    GENERIC_ERROR: 'Something went wrong. Please try again.',
    VALIDATION: {
        REQUIRED_FIELD: 'This field is required',
        INVALID_EMAIL: 'Please enter a valid email address',
        PASSWORD_TOO_SHORT: `Password must be at least ${VALIDATION_RULES.PASSWORD_MIN_LENGTH} characters long`,
        PASSWORDS_DONT_MATCH: 'Passwords do not match',
        INVALID_PHONE: 'Please enter a valid phone number'
    }
};
