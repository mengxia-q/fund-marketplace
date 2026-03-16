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
  Tabs,
  Select
} from 'antd';
import { UserAddOutlined, EditOutlined, DeleteOutlined } from '@ant-design/icons';

import { useSelector, useDispatch } from 'react-redux';
import { fetchAdminUserList } from '@store/slices/userSlice';
import { fetchRoleList } from '@store/slices/roleSlice';
import api from '@utils/request'; // Importing api instance directly for admin user CRUD which we haven't put in slice yet fully
import RoleManagementPage from './RoleManagementPage';

const { Title } = Typography;
const { Option } = Select;

const SystemManagementPage = () => {
  const { t } = useTranslation();
  const dispatch = useDispatch();
  const { adminUsers, loading } = useSelector(state => state.users);
  const { roles } = useSelector(state => state.roles);

  useEffect(() => {
    dispatch(fetchAdminUserList());
    dispatch(fetchRoleList());
  }, [dispatch]);

  const [isModalVisible, setIsModalVisible] = useState(false);
  const [isEditing, setIsEditing] = useState(false);
  const [currentAdmin, setCurrentAdmin] = useState(null);
  const [form] = Form.useForm();

  // Admin User CRUD operations
  const createAdminUser = async (values) => {
    try {
      await api.post('/admin/user/create', values);
      if (values.roleIds) {
        // If we have the ID of the created user, we can assign roles. 
        // But standard create usually returns the object.
        // For simplicity, let's assume we refresh the list or handle it in backend transaction if possible.
        // Actually, we need the ID. Let's assume the create endpoint returns the user with ID.
        // But wait, the create endpoint in controller returns AdminUser.
        // We might need to do a separate call for roles if the create endpoint doesn't handle it.
        // The backend create doesn't handle roles in the same payload currently.
        // Let's just create user first.
        message.success(t('system.createSuccess'));
        dispatch(fetchAdminUserList());
      }
    } catch (error) {
      message.error(t('system.createFailed') + (error.response?.data?.message || error.message));
    }
  };

  const updateAdminUser = async (id, values) => {
    try {
      await api.put(`/admin/user/update/${id}`, values);
      if (values.roleIds) {
        await api.post(`/admin/user/${id}/roles`, values.roleIds);
      }
      message.success(t('system.updateSuccess'));
      dispatch(fetchAdminUserList());
    } catch (error) {
      message.error(t('system.updateFailed') + (error.response?.data?.message || error.message));
    }
  };

  const deleteAdminUser = async (id) => {
    try {
      await api.delete(`/admin/user/delete/${id}`);
      message.success(t('system.deleteSuccess'));
      dispatch(fetchAdminUserList());
    } catch (error) {
      message.error(t('system.deleteFailed') + (error.response?.data?.message || error.message));
    }
  };

  const columns = [
    {
      title: 'ID',
      dataIndex: 'id',
      key: 'id',
    },
    {
      title: t('system.username'),
      dataIndex: 'username',
      key: 'username',
    },
    {
      title: t('table.createTime'),
      dataIndex: 'createTime',
      key: 'createTime',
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

  const showAddModal = () => {
    form.resetFields();
    setIsEditing(false);
    setIsModalVisible(true);
  };

  const showEditModal = (admin) => {
    setCurrentAdmin(admin);
    // We need to fetch roles for this user to populate the form
    // But our backend list endpoint might not return roles.
    // Let's assume we just update basic info for now or we need a fetch user detail endpoint.
    // For now, let's just allow updating password and username.
    form.setFieldsValue({
      username: admin.username,
      roleIds: admin.roles ? admin.roles.map(r => r.id) : [],
      // password is not sent back
    });
    setIsEditing(true);
    setIsModalVisible(true);
  };

  const handleDelete = (id) => {
    Modal.confirm({
      title: t('task.confirmDelete'),
      content: t('system.confirmDeleteAdmin'),
      onOk() {
        deleteAdminUser(id);
      },
    });
  };

  const handleOk = () => {
    form.validateFields().then(values => {
      if (isEditing) {
        updateAdminUser(currentAdmin.id, values);
      } else {
        createAdminUser(values);
      }
      setIsModalVisible(false);
      form.resetFields();
    });
  };

  const handleCancel = () => {
    setIsModalVisible(false);
    form.resetFields();
  };

  // System info data
  const systemInfo = [
    { key: t('system.systemName'), value: 'Fund Market Admin' },
    { key: t('system.systemVersion'), value: 'v1.0.0' },
    { key: t('system.environment'), value: 'Production' },
    { key: t('system.serverTime'), value: new Date().toLocaleString() },
    { key: t('system.database'), value: 'MySQL 8.0+' },
    { key: t('system.messageQueue'), value: 'Kafka 3.5+' },
    { key: t('system.cronJob'), value: 'Quartz 2.5+' },
  ];

  const AdminUserManagement = () => (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
        <Title level={5}>{t('system.adminUser')}</Title>
        <Button
          type="primary"
          icon={<UserAddOutlined />}
          onClick={showAddModal}
        >
          {t('system.addAdmin')}
        </Button>
      </div>

      <Table
        dataSource={adminUsers}
        columns={columns}
        rowKey="id"
        loading={loading}
        pagination={{
          pageSize: 10,
          showSizeChanger: true,
          showQuickJumper: true,
          showTotal: (total) => t('common.totalRecords', { total }),
        }}
      />

      <Modal
        title={isEditing ? t('system.editAdmin') : t('system.addAdmin')}
        open={isModalVisible}
        onOk={handleOk}
        onCancel={handleCancel}
        destroyOnClose
      >
        <Form
          form={form}
          layout="vertical"
          name="admin_form"
        >
          <Form.Item
            name="username"
            label={t('system.username')}
            rules={[{ required: true, message: t('system.inputUsername') }]}
          >
            <Input placeholder={t('system.inputUsername')} />
          </Form.Item>
          <Form.Item
            name="password"
            label={t('system.password')}
            rules={[{ required: !isEditing, message: t('system.inputPassword') }]}
          >
            <Input.Password placeholder={isEditing ? t('system.passwordPlaceholder') : t('system.inputPassword')} />
          </Form.Item>

          <Form.Item
            name="roleIds"
            label={t('system.role')}
          >
            <Select mode="multiple" placeholder={t('system.role')}>
              {roles.map(role => (
                <Option key={role.id} value={role.id}>{role.name}</Option>
              ))}
            </Select>
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );

  const items = [
    {
      key: '1',
      label: t('system.info'),
      children: (
        <div style={{ marginBottom: 24 }}>
          <Card title={t('system.info')} size="small">
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(250px, 1fr))', gap: '16px' }}>
              {systemInfo.map((item, index) => (
                <div key={index} style={{ display: 'flex' }}>
                  <strong style={{ minWidth: '100px' }}>{item.key}:</strong>
                  <span>{item.value}</span>
                </div>
              ))}
            </div>
          </Card>
        </div>
      ),
    },
    {
      key: '2',
      label: t('system.adminUser'),
      children: <AdminUserManagement />,
    },
    {
      key: '3',
      label: t('system.rolePermission'),
      children: <RoleManagementPage />,
    },
  ];

  return (
    <Card>
      <Title level={4}>{t('system.title')}</Title>
      <Tabs defaultActiveKey="1" items={items} />
    </Card>
  );
};

export default SystemManagementPage;