import api from '@/utils/request';

// Base path for RAG endpoints
const RAG_BASE_URL = '/api/v1/reports';

export const ragApi = {
    // Upload a document
    uploadDocument: (file) => {
        const formData = new FormData();
        formData.append('file', file);
        return api.post(`${RAG_BASE_URL}/upload`, formData, {
            headers: {
                'Content-Type': 'multipart/form-data',
            },
        });
    },

    // List all documents
    getDocuments: () => {
        return api.get(RAG_BASE_URL);
    },

    // Delete a document by source name
    deleteDocument: (source) => {
        // Source might contain special characters, so we encode it
        return api.delete(`${RAG_BASE_URL}/${encodeURIComponent(source)}`);
    },

    // Search documents
    searchDocuments: (query, rerank = false) => {
        return api.post(`${RAG_BASE_URL}/search`, {
            query,
            rerank,
        });
    },
};
