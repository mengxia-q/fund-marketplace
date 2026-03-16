import React, { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import {
    Card,
    Typography,
    Table,
    Button,
    Space,
    Modal,
    Form,
    Input,
    message,
    Transfer
} from 'antd';
import { PlusOutlined, EditOutlined, DeleteOutlined, SafetyCertificateOutlined } from '@ant-design/icons';
import { useSelector, useDispatch } from 'react-redux';
import {
    fetchRoleList,
    createNewRole,
    updateExistingRole,
    deleteExistingRole,
    fetchRolePermissions,
    assignPermissionsToRole,
    fetchPermissionList
} from '@store/slices/roleSlice';

const { Title } = Typography;

const RoleManagementPage = () => {
    const { t } = useTranslation();
    const dispatch = useDispatch();
    const { roles, permissions, currentRolePermissions, loading } = useSelector(state => state.roles);

    const [isModalVisible, setIsModalVisible] = useState(false);
    const [isPermissionModalVisible, setIsPermissionModalVisible] = useState(false);
    const [isEditing, setIsEditing] = useState(false);
    const [currentRole, setCurrentRole] = useState(null);
    const [targetKeys, setTargetKeys] = useState([]);
    const [form] = Form.useForm();

    useEffect(() => {
        dispatch(fetchRoleList());
        dispatch(fetchPermissionList());
    }, [dispatch]);

    useEffect(() => {
        if (currentRolePermissions) {
            setTargetKeys(currentRolePermissions.map(p => p.id));
        }
    }, [currentRolePermissions]);

    const columns = [
        {
            title: 'ID',
            dataIndex: 'id',
            key: 'id',
        },
        {
            title: t('role.name'),
            dataIndex: 'name',
            key: 'name',
        },
        {
            title: t('role.roleKey'),
            dataIndex: 'roleKey',
            key: 'roleKey',
        },
        {
            title: t('table.action'),
            key: 'action',
            render: (_, record) => (
                <Space size="middle">
                    <Button
                        type="link"
                        icon={<EditOutlined />}
                        onClick={() => showEditModal(record)}
                    >
                        {t('user.edit')}
                    </Button>
                    <Button
                        type="link"
                        icon={<SafetyCertificateOutlined />}
                        onClick={() => showPermissionModal(record)}
                    >
                        {t('role.permission')}
                    </Button>
                    <Button
                        type="link"
                        danger
                        icon={<DeleteOutlined />}
                        onClick={() => handleDelete(record.id)}
                    >
                        {t('user.delete')}
                    </Button>
                </Space>
            ),
        },
    ];

    useEffect(() => {
        if (isModalVisible) {
            if (isEditing && currentRole) {
                form.setFieldsValue(currentRole);
            } else {
                form.resetFields();
            }
        }
    }, [isModalVisible, isEditing, currentRole, form]);

    const showAddModal = () => {
        setIsEditing(false);
        setIsModalVisible(true);
    };

    const showEditModal = (role) => {
        setCurrentRole(role);
        setIsEditing(true);
        setIsModalVisible(true);
    };

    const showPermissionModal = (role) => {
        setCurrentRole(role);
        dispatch(fetchRolePermissions(role.id));
        setIsPermissionModalVisible(true);
    };

    const handleDelete = (id) => {
        Modal.confirm({
            title: t('task.confirmDelete'),
            content: t('role.confirmDelete'),
            onOk() {
                dispatch(deleteExistingRole(id))
                    .unwrap()
                    .then(() => message.success(t('role.deleteSuccess')))
                    .catch(err => message.error(err));
            },
        });
    };

    const handleOk = () => {
        form.validateFields().then(values => {
            if (isEditing) {
                dispatch(updateExistingRole({ id: currentRole.id, data: values }))
                    .unwrap()
                    .then(() => {
                        message.success(t('role.updateSuccess'));
                        setIsModalVisible(false);
                    })
                    .catch(err => message.error(err));
            } else {
                dispatch(createNewRole(values))
                    .unwrap()
                    .then(() => {
                        message.success(t('role.addSuccess'));
                        setIsModalVisible(false);
                    })
                    .catch(err => message.error(err));
            }
        });
    };

    const handlePermissionOk = () => {
        dispatch(assignPermissionsToRole({ id: currentRole.id, permissionIds: targetKeys }))
            .unwrap()
            .then(() => {
                message.success(t('role.assignSuccess'));
                setIsPermissionModalVisible(false);
            })
            .catch(err => message.error(err));
    };

    const handleTransferChange = (nextTargetKeys) => {
        setTargetKeys(nextTargetKeys);
    };

    return (
        <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
                <Title level={5}>{t('role.title')}</Title>
                <Button
                    type="primary"
                    icon={<PlusOutlined />}
                    onClick={showAddModal}
                >
                    {t('role.addRole')}
                </Button>
            </div>

            <Table
                dataSource={roles}
                columns={columns}
                rowKey="id"
                loading={loading}
                pagination={{ pageSize: 10 }}
            />

            <Modal
                title={isEditing ? t('role.editRole') : t('role.addRole')}
                open={isModalVisible}
                onOk={handleOk}
                onCancel={() => setIsModalVisible(false)}
                destroyOnClose
            >
                <Form
                    form={form}
                    layout="vertical"
                    name="role_form"
                >
                    <Form.Item
                        name="name"
                        label={t('role.name')}
                        rules={[{ required: true, message: t('role.inputName') }]}
                    >
                        <Input placeholder={t('role.inputName')} />
                    </Form.Item>
                    <Form.Item
                        name="roleKey"
                        label={t('role.roleKey')}
                        rules={[{ required: true, message: t('role.inputKey') }]}
                    >
                        <Input placeholder={t('role.inputKey')} />
                    </Form.Item>
                </Form>
            </Modal>

            <Modal
                title={`${t('role.assignTitle')} - ${currentRole?.name}`}
                open={isPermissionModalVisible}
                onOk={handlePermissionOk}
                onCancel={() => setIsPermissionModalVisible(false)}
                width={800}
                destroyOnClose
            >
                <Transfer
                    dataSource={permissions}
                    titles={[t('role.unselected'), t('role.selected')]}
                    targetKeys={targetKeys}
                    onChange={handleTransferChange}
                    render={item => item.name}
                    rowKey={item => item.id}
                    listStyle={{
                        width: 300,
                        height: 400,
                    }}
                />
            </Modal>
        </div>
    );
};

export default RoleManagementPage;
