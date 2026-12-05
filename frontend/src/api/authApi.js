import api from './axios';

export async function registerStudent(formData) {
  const { data } = await api.post('/auth/register', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return data;
}

export async function verifyEmailOtp(payload) {
  const { data } = await api.post('/auth/verify-otp', payload);
  return data;
}

export async function resendEmailOtp(payload) {
  const { data } = await api.post('/auth/resend-otp', payload);
  return data;
}

export async function loginStudent(payload) {
  const { data } = await api.post('/auth/login', payload);
  return data;
}

export async function fetchCurrentUser() {
  const { data } = await api.get('/auth/me');
  return data;
}

export async function verifyForgotPassword(payload) {
  const { data } = await api.post('/auth/forgot-password', payload);
  return data;
}

export async function resetPassword(payload) {
  const { data } = await api.post('/auth/reset-password', payload);
  return data;
}
