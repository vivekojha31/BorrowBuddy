import api from './axios';

export async function createBorrowRequest(payload) {
  const { data } = await api.post('/requests', payload);
  return data;
}

export async function fetchDashboardData() {
  const { data } = await api.get('/requests/dashboard');
  return data;
}

export async function approveBorrowRequest(requestId) {
  const { data } = await api.patch(`/requests/${requestId}/approve`);
  return data;
}

export async function rejectBorrowRequest(requestId) {
  const { data } = await api.patch(`/requests/${requestId}/reject`);
  return data;
}

export async function cancelBorrowRequest(requestId) {
  const { data } = await api.patch(`/requests/${requestId}/cancel`);
  return data;
}

export async function confirmItemReturned(requestId) {
  const { data } = await api.patch(`/requests/${requestId}/return`);
  return data;
}
