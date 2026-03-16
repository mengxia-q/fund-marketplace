import api from '@utils/request';

// Role API
export const getRoleList = async () => {
    const response = await api.get('/admin/role/list');
    return response.data;
};

export const createRole = async (roleData) => {
    const response = await api.post('/admin/role/create', roleData);
    return response.data;
};

export const updateRole = async (id, roleData) => {
    const response = await api.put(`/admin/role/update/${id}`, roleData);
    return response.data;
};

export const deleteRole = async (id) => {
    const response = await api.delete(`/admin/role/delete/${id}`);
    return response.data;
};

export const getRolePermissions = async (id) => {
    const response = await api.get(`/admin/role/${id}/permissions`);
    return response.data;
};

export const assignRolePermissions = async (id, permissionIds) => {
    const response = await api.post(`/admin/role/${id}/permissions`, permissionIds);
    return response.data;
};

export const getPermissionList = async () => {
    const response = await api.get('/admin/role/permissions/list');
    return response.data;
};
