import api from '@utils/request';

export const getQueue = async () => {
    const response = await api.get('/api/support/queue');
    return response.data;
};

export const getHistory = async (sessionId) => {
    const response = await api.get(`/api/support/history/${sessionId}`);
    return response.data;
};

export const acceptSession = async (sessionId) => {
    const response = await api.post('/api/support/accept', null, { params: { session_id: sessionId } });
    return response.data;
};

export const closeSession = async (sessionId) => {
    const response = await api.post('/api/support/close', null, { params: { session_id: sessionId } });
    return response.data;
};

export const getActiveSessions = async () => {
    const response = await api.get('/api/support/active');
    return response.data;
};
