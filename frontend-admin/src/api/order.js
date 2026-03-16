import api from '@utils/request';

// Order API
export const getOrderList = async () => {
  const response = await api.get('/admin/order/all');
  return response.data;
};

export const getOrderById = async (id) => {
  const response = await api.get(`/admin/order/${id}`);
  return response.data;
};

export const updateOrderStatus = async (id, status) => {
  const response = await api.put(`/admin/order/update-status/${id}`, { status });
  return response.data;
};