import api from '@utils/request';

// User API
export const getUserList = async () => {
  const response = await api.get('/admin/user/customer-list');
  return response.data;
};

export const getAdminUserList = async () => {
  const response = await api.get('/admin/user/admin-list');
  return response.data;
};

export const getUserByUsername = async (username) => {
  const response = await api.get(`/admin/crm/user/${username}`);
  return response.data;
};