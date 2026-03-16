import { createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import { ragApi } from '@/api/rag';

// Async Thunks

export const fetchDocuments = createAsyncThunk(
    'rag/fetchDocuments',
    async (_, { rejectWithValue }) => {
        try {
            const response = await ragApi.getDocuments();
            return response.data.documents;
        } catch (error) {
            return rejectWithValue(error.response?.data || 'Failed to fetch documents');
        }
    }
);

export const uploadDocument = createAsyncThunk(
    'rag/uploadDocument',
    async (file, { dispatch, rejectWithValue }) => {
        try {
            const response = await ragApi.uploadDocument(file);
            dispatch(fetchDocuments()); // Refresh list after upload
            return response.data;
        } catch (error) {
            return rejectWithValue(error.response?.data || 'Failed to upload document');
        }
    }
);

export const deleteDocument = createAsyncThunk(
    'rag/deleteDocument',
    async (source, { dispatch, rejectWithValue }) => {
        try {
            await ragApi.deleteDocument(source);
            dispatch(fetchDocuments()); // Refresh list after delete
            return source;
        } catch (error) {
            return rejectWithValue(error.response?.data || 'Failed to delete document');
        }
    }
);

export const searchDocuments = createAsyncThunk(
    'rag/searchDocuments',
    async ({ query, rerank }, { rejectWithValue }) => {
        try {
            const response = await ragApi.searchDocuments(query, rerank);
            return { results: response.data.results, rerank };
        } catch (error) {
            return rejectWithValue(error.response?.data || 'Failed to search documents');
        }
    }
);

const initialState = {
    documents: [],
    isLoadingDocuments: false,
    isUploading: false,
    isSearchingStandard: false,
    isSearchingRerank: false,
    searchResultStandard: [],
    searchResultRerank: [],
    error: null,
};

const ragSlice = createSlice({
    name: 'rag',
    initialState,
    reducers: {
        clearSearchResults: (state) => {
            state.searchResultStandard = [];
            state.searchResultRerank = [];
        },
        clearError: (state) => {
            state.error = null;
        },
    },
    extraReducers: (builder) => {
        // Fetch Documents
        builder
            .addCase(fetchDocuments.pending, (state) => {
                state.isLoadingDocuments = true;
                state.error = null;
            })
            .addCase(fetchDocuments.fulfilled, (state, action) => {
                state.isLoadingDocuments = false;
                state.documents = action.payload;
            })
            .addCase(fetchDocuments.rejected, (state, action) => {
                state.isLoadingDocuments = false;
                state.error = action.payload;
            });

        // Upload Document
        builder
            .addCase(uploadDocument.pending, (state) => {
                state.isUploading = true;
                state.error = null;
            })
            .addCase(uploadDocument.fulfilled, (state) => {
                state.isUploading = false;
            })
            .addCase(uploadDocument.rejected, (state, action) => {
                state.isUploading = false;
                state.error = action.payload;
            });

        // Search Documents
        builder
            .addCase(searchDocuments.pending, (state, action) => {
                if (action.meta.arg.rerank) {
                    state.isSearchingRerank = true;
                } else {
                    state.isSearchingStandard = true;
                }
                state.error = null;
            })
            .addCase(searchDocuments.fulfilled, (state, action) => {
                if (action.payload.rerank) {
                    state.isSearchingRerank = false;
                    state.searchResultRerank = action.payload.results;
                } else {
                    state.isSearchingStandard = false;
                    state.searchResultStandard = action.payload.results;
                }
            })
            .addCase(searchDocuments.rejected, (state, action) => {
                if (action.meta.arg.rerank) {
                    state.isSearchingRerank = false;
                } else {
                    state.isSearchingStandard = false;
                }
                state.error = action.payload;
            });
    },
});

export const { clearSearchResults, clearError } = ragSlice.actions;
export default ragSlice.reducer;
