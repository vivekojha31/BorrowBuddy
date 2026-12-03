import api from './axios';

export async function fetchItems(params = {}) {
  const { data } = await api.get('/items', { params });
  return data;
}

export async function fetchItemById(itemId) {
  const { data } = await api.get(`/items/${itemId}`);
  return data;
}

export async function createItem(formData) {
  const { data } = await api.post('/items', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return data;
}

export async function updateItem(itemId, formData) {
  const { data } = await api.patch(`/items/${itemId}`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return data;
}

export async function deleteItem(itemId) {
  const { data } = await api.delete(`/items/${itemId}`);
  return data;
}
