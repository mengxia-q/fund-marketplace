import React, { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import {
    Layout,
    Typography,
    Row,
    Col,
    Card,
    Upload,
    Table,
    Button,
    Input,
    Switch,
    List,
    Tag,
    message,
    Popconfirm,
    Space,
    Divider,
} from 'antd';
import {
    InboxOutlined,
    DeleteOutlined,
    SearchOutlined,
    FileTextOutlined,
    ReloadOutlined,
} from '@ant-design/icons';
import { useDispatch, useSelector } from 'react-redux';
import {
    fetchDocuments,
    uploadDocument,
    deleteDocument,
    searchDocuments,
    clearSearchResults,
} from '@store/slices/ragSlice';
import { hasPermission } from '@/utils/permissions';

const { Content } = Layout;
const { Title, Text, Paragraph } = Typography;
const { Dragger } = Upload;
const { Search } = Input;

const RAGManagementPage = () => {
    const { t } = useTranslation();
    const dispatch = useDispatch();
    const {
        documents,
        isLoadingDocuments,
        isUploading,
        isSearchingStandard,
        isSearchingRerank,
        searchResultStandard,
        searchResultRerank,
    } = useSelector((state) => state.rag);
    const { user } = useSelector((state) => state.auth);

    const [searchQuery, setSearchQuery] = useState('');
    const [enableRerank, setEnableRerank] = useState(true);

    // Permissions
    const canUpload = hasPermission(user, 'rag:upload');
    const canDelete = hasPermission(user, 'rag:delete');
    const canSearch = hasPermission(user, 'rag:search');

    useEffect(() => {
        dispatch(fetchDocuments());
    }, [dispatch]);

    // Upload Props
    const uploadProps = {
        name: 'file',
        multiple: false,
        showUploadList: false,
        customRequest: async ({ file, onSuccess, onError }) => {
            if (!canUpload) {
                message.error(t('rag.permissionDenied'));
                onError(new Error('Permission denied'));
                return;
            }
            try {
                await dispatch(uploadDocument(file)).unwrap();
                message.success(t('rag.uploadSuccess'));
                onSuccess();
            } catch (error) {
                message.error(t('rag.uploadFailed'));
                onError(error);
            }
        },
        beforeUpload: (file) => {
            const isPdfOrTxt = file.type === 'application/pdf' || file.type === 'text/plain';
            if (!isPdfOrTxt) {
                message.error(t('rag.uploadHint'));
            }
            return isPdfOrTxt || Upload.LIST_IGNORE;
        },
    };

    // Table Columns
    const columns = [
        {
            title: t('rag.documentSource'),
            dataIndex: 'source',
            key: 'source',
            render: (text) => (
                <Space>
                    <FileTextOutlined />
                    <Text>{text}</Text>
                </Space>
            ),
        },
        {
            title: t('rag.actions'),
            key: 'actions',
            render: (_, record) => (
                canDelete ? (
                    <Popconfirm
                        title={t('rag.deleteConfirm')}
                        onConfirm={() => handleDelete(record.source)}
                        okText={t('common.yes')}
                        cancelText={t('common.no')}
                    >
                        <Button type="text" danger icon={<DeleteOutlined />} />
                    </Popconfirm>
                ) : null
            ),
        },
    ];

    const handleDelete = async (source) => {
        try {
            await dispatch(deleteDocument(source)).unwrap();
            message.success(t('rag.deleteSuccess'));
        } catch (error) {
            message.error('Failed to delete document');
        }
    };

    const handleSearch = async (value) => {
        if (!value.trim()) return;
        if (!canSearch) {
            message.error(t('rag.permissionDenied'));
            return;
        }

        dispatch(clearSearchResults());

        // Always search standard
        dispatch(searchDocuments({ query: value, rerank: false }));

        // If rerank is enabled, search with rerank too
        if (enableRerank) {
            dispatch(searchDocuments({ query: value, rerank: true }));
        }
    };

    return (
        <Content>
            <div style={{ marginBottom: 24, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <Title level={2} style={{ margin: 0 }}>{t('rag.title')}</Title>
                <Button
                    icon={<ReloadOutlined />}
                    onClick={() => dispatch(fetchDocuments())}
                    loading={isLoadingDocuments}
                >
                    {t('rag.refreshList')}
                </Button>
            </div>

            <Row gutter={[24, 24]}>
                {/* Left Column: Document Management */}
                <Col xs={24} lg={10}>
                    <Card title={t('rag.documentManagement')} bordered={false} style={{ height: '100%' }}>
                        {canUpload && (
                            <div style={{ marginBottom: 24 }}>
                                <Dragger {...uploadProps} disabled={isUploading}>
                                    <p className="ant-upload-drag-icon">
                                        <InboxOutlined />
                                    </p>
                                    <p className="ant-upload-text">{t('rag.uploadText')}</p>
                                    <p className="ant-upload-hint">
                                        {t('rag.uploadHint')}
                                    </p>
                                </Dragger>
                            </div>
                        )}

                        <Table
                            columns={columns}
                            dataSource={documents}
                            rowKey="source"
                            loading={isLoadingDocuments}
                            pagination={{ pageSize: 10 }}
                            size="small"
                        />
                    </Card>
                </Col>

                {/* Right Column: Search Playground */}
                <Col xs={24} lg={14}>
                    <Card title={t('rag.searchPlayground')} bordered={false} style={{ height: '100%' }}>
                        <div style={{ marginBottom: 24 }}>
                            <Space direction="vertical" style={{ width: '100%' }}>
                                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                                    <Text strong>{t('rag.testQuery')}:</Text>
                                    <Space>
                                        <Text>{t('rag.enableRerank')}:</Text>
                                        <Switch checked={enableRerank} onChange={setEnableRerank} />
                                    </Space>
                                </div>
                                <Search
                                    placeholder={t('rag.searchPlaceholder')}
                                    allowClear
                                    enterButton={<Button icon={<SearchOutlined />}>{t('rag.search')}</Button>}
                                    size="large"
                                    onSearch={handleSearch}
                                    loading={isSearchingStandard || isSearchingRerank}
                                />
                            </Space>
                        </div>

                        <Row gutter={16}>
                            <Col span={enableRerank ? 12 : 24}>
                                <Divider orientation="left">{t('rag.standardSearch')}</Divider>
                                <List
                                    itemLayout="vertical"
                                    dataSource={searchResultStandard}
                                    loading={isSearchingStandard}
                                    renderItem={(item) => (
                                        <List.Item style={{ padding: '12px 0' }}>
                                            <List.Item.Meta
                                                title={
                                                    <Space>
                                                        <Tag color="blue">{t('rag.score')}: {item.score.toFixed(4)}</Tag>
                                                        <Text type="secondary" style={{ fontSize: '12px' }}>{item.metadata.source}</Text>
                                                    </Space>
                                                }
                                                description={
                                                    <Paragraph ellipsis={{ rows: 3, expandable: true, symbol: 'more' }}>
                                                        {item.page_content}
                                                    </Paragraph>
                                                }
                                            />
                                        </List.Item>
                                    )}
                                    locale={{ emptyText: t('rag.noResults') }}
                                />
                            </Col>

                            {enableRerank && (
                                <Col span={12}>
                                    <Divider orientation="left">{t('rag.rerankedSearch')}</Divider>
                                    <List
                                        itemLayout="vertical"
                                        dataSource={searchResultRerank}
                                        loading={isSearchingRerank}
                                        renderItem={(item) => (
                                            <List.Item style={{ padding: '12px 0', backgroundColor: '#f6ffed' }}>
                                                <List.Item.Meta
                                                    title={
                                                        <Space>
                                                            <Tag color="green">{t('rag.score')}: {item.score.toFixed(4)}</Tag>
                                                            <Text type="secondary" style={{ fontSize: '12px' }}>{item.metadata.source}</Text>
                                                        </Space>
                                                    }
                                                    description={
                                                        <Paragraph ellipsis={{ rows: 3, expandable: true, symbol: 'more' }}>
                                                            {item.page_content}
                                                        </Paragraph>
                                                    }
                                                />
                                            </List.Item>
                                        )}
                                        locale={{ emptyText: t('rag.noResults') }}
                                    />
                                </Col>
                            )}
                        </Row>
                    </Card>
                </Col>
            </Row>
        </Content>
    );
};

export default RAGManagementPage;
