import api from './axios';

export async function fetchUserProfile(userId) {
  const { data } = await api.get(`/users/${userId}/profile`);
  return data;
}

export async function submitReview(payload) {
  const { data } = await api.post('/reviews', payload);
  return data;
}
