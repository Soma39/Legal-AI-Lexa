import axios from 'axios';

// Base URL configuration:
// - In production on Vercel: set VITE_API_URL in Vercel environment variables (e.g. https://legal-ai-backend.onrender.com)
// - In local development: defaults to '/api/v1' which is proxied by Vite to http://127.0.0.1:8001
const envApiUrl = import.meta.env.VITE_API_URL;
export const API_BASE_URL = envApiUrl 
  ? `${envApiUrl.replace(/\/+$/, '')}/api/v1` 
  : '/api/v1';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor to attach bearer token
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('legalai_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Response interceptor to handle 401 unauthorized
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response && error.response.status === 401) {
      // Don't auto-redirect if trying to login
      if (!window.location.pathname.includes('/login') && !window.location.pathname.includes('/register')) {
        localStorage.removeItem('legalai_token');
        localStorage.removeItem('legalai_user');
      }
    }
    return Promise.reject(error);
  }
);

export default api;
