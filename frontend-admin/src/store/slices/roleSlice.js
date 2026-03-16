import { createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import {
    getRoleList,
    createRole,
    updateRole,
    deleteRole,
    getRolePermissions,
    assignRolePermissions,
    getPermissionList
} from '@api/role';

// Async thunks
export const fetchRoleList = createAsyncThunk(
    'roles/fetchRoleList',
    async (_, { rejectWithValue }) => {
        try {
            return await getRoleList();
        } catch (error) {
            return rejectWithValue(error.response?.data?.message || error.message);
        }
    }
);

export const createNewRole = createAsyncThunk(
    'roles/createRole',
    async (roleData, { rejectWithValue }) => {
        try {
            return await createRole(roleData);
        } catch (error) {
            return rejectWithValue(error.response?.data?.message || error.message);
        }
    }
);

export const updateExistingRole = createAsyncThunk(
    'roles/updateRole',
    async ({ id, data }, { rejectWithValue }) => {
        try {
            return await updateRole(id, data);
        } catch (error) {
            return rejectWithValue(error.response?.data?.message || error.message);
        }
    }
);

export const deleteExistingRole = createAsyncThunk(
    'roles/deleteRole',
    async (id, { rejectWithValue }) => {
        try {
            await deleteRole(id);
            return id;
        } catch (error) {
            return rejectWithValue(error.response?.data?.message || error.message);
        }
    }
);

export const fetchRolePermissions = createAsyncThunk(
    'roles/fetchRolePermissions',
    async (id, { rejectWithValue }) => {
        try {
            return await getRolePermissions(id);
        } catch (error) {
            return rejectWithValue(error.response?.data?.message || error.message);
        }
    }
);

export const assignPermissionsToRole = createAsyncThunk(
    'roles/assignPermissions',
    async ({ id, permissionIds }, { rejectWithValue }) => {
        try {
            await assignRolePermissions(id, permissionIds);
            return { id, permissionIds };
        } catch (error) {
            return rejectWithValue(error.response?.data?.message || error.message);
        }
    }
);

export const fetchPermissionList = createAsyncThunk(
    'roles/fetchPermissionList',
    async (_, { rejectWithValue }) => {
        try {
            return await getPermissionList();
        } catch (error) {
            return rejectWithValue(error.response?.data?.message || error.message);
        }
    }
);

const roleSlice = createSlice({
    name: 'roles',
    initialState: {
        roles: [],
        permissions: [],
        currentRolePermissions: [],
        loading: false,
        error: null,
    },
    reducers: {
        clearError: (state) => {
            state.error = null;
        },
    },
    extraReducers: (builder) => {
        builder
            // Fetch Role List
            .addCase(fetchRoleList.pending, (state) => {
                state.loading = true;
                state.error = null;
            })
            .addCase(fetchRoleList.fulfilled, (state, action) => {
                state.loading = false;
                state.roles = action.payload;
            })
            .addCase(fetchRoleList.rejected, (state, action) => {
                state.loading = false;
                state.error = action.payload;
            })
            // Create Role
            .addCase(createNewRole.fulfilled, (state, action) => {
                state.roles.push(action.payload);
            })
            // Update Role
            .addCase(updateExistingRole.fulfilled, (state, action) => {
                const index = state.roles.findIndex(role => role.id === action.payload.id);
                if (index !== -1) {
                    state.roles[index] = action.payload;
                }
            })
            // Delete Role
            .addCase(deleteExistingRole.fulfilled, (state, action) => {
                state.roles = state.roles.filter(role => role.id !== action.payload);
            })
            // Fetch Permissions
            .addCase(fetchPermissionList.fulfilled, (state, action) => {
                state.permissions = action.payload;
            })
            // Fetch Role Permissions
            .addCase(fetchRolePermissions.fulfilled, (state, action) => {
                state.currentRolePermissions = action.payload;
            })
            // Assign Permissions to Role
            .addCase(assignPermissionsToRole.fulfilled, (state, action) => {
                // Update currentRolePermissions with the newly assigned permission IDs
                // We need to map permissionIds to actual permission objects
                const { permissionIds } = action.payload;
                state.currentRolePermissions = state.permissions.filter(p =>
                    permissionIds.includes(p.id)
                );
            });
    },
});

export const { clearError } = roleSlice.actions;
export default roleSlice.reducer;
