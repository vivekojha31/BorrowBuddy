import axios from 'axios';

export const TOKEN_STORAGE_KEY = 'borrowbuddy_token';
export const USER_STORAGE_KEY = 'borrowbuddy_user';

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api',
  timeout: 60000,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem(TOKEN_STORAGE_KEY);
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error?.response?.status === 401) {
      const hasToken = Boolean(localStorage.getItem(TOKEN_STORAGE_KEY));
      if (hasToken) {
        localStorage.removeItem(TOKEN_STORAGE_KEY);
        localStorage.removeItem(USER_STORAGE_KEY);
        window.dispatchEvent(new Event('borrowbuddy:unauthorized'));
      }
    }
    return Promise.reject(error);
  }
);

export default api;
