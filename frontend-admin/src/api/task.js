import api from '@utils/request';

// Task API
export const getTaskList = async () => {
  const response = await api.get('/admin/tasks');
  return response.data;
};

export const getTaskById = async (id) => {
  const response = await api.get(`/admin/tasks/${id}`);
  return response.data;
};

export const createTask = async (taskData) => {
  const response = await api.post('/admin/tasks', taskData);
  return response.data;
};

export const updateTask = async (id, taskData) => {
  const response = await api.put(`/admin/tasks/${id}`, taskData);
  return response.data;
};

export const deleteTask = async (id) => {
  const response = await api.delete(`/admin/tasks/${id}`);
  return response.data;
};

export const pauseTask = async (id) => {
  const response = await api.post(`/admin/tasks/${id}/pause`);
  return response.data;
};

export const resumeTask = async (id) => {
  const response = await api.post(`/admin/tasks/${id}/resume`);
  return response.data;
};