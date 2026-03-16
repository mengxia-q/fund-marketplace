import api from '@utils/request';

// Fund API
export const getFundList = async () => {
  const response = await api.get('/admin/product/list');
  return response.data;
};

export const getFundById = async (id) => {
  const response = await api.get(`/admin/product/${id}`);
  return response.data;
};

export const addFund = async (fundData) => {
  const response = await api.post('/admin/product/add', fundData);
  return response.data;
};

export const updateFund = async (fundData) => {
  const response = await api.put('/admin/product/update', fundData);
  return response.data;
};

export const updateFundNetValue = async ({ fundCode, netValue }) => {
  const response = await api.put('/admin/product/update-net-value', { fundCode, netValue });
  return response.data;
};