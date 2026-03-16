import React, { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import {
  Table,
  Card,
  Button,
  Space,
  Input,
  Modal,
  Form,
  message,
  Typography
} from 'antd';
import { SearchOutlined, UserAddOutlined } from '@ant-design/icons';
import { useSelector, useDispatch } from 'react-redux';
import { fetchUserList } from '@store/slices/userSlice';

const { Title } = Typography;
const { Search } = Input;

const UserManagementPage = () => {
  const { t } = useTranslation();
  const dispatch = useDispatch();
  const { users, loading } = useSelector(state => state.users);
  const [searchText, setSearchText] = useState('');
  const [isModalVisible, setIsModalVisible] = useState(false);
  const [form] = Form.useForm();

  useEffect(() => {
    dispatch(fetchUserList());
  }, [dispatch]);

  const columns = [
    {
      title: 'ID',
      dataIndex: 'id',
      key: 'id',
    },
    {
      title: t('table.username'),
      dataIndex: 'username',
      key: 'username',
    },
    {
      title: t('table.email'),
      dataIndex: 'email',
      key: 'email',
    },
    {
      title: t('table.phone'),
      dataIndex: 'phone',
      key: 'phone',
    },
    {
      title: t('table.riskLevel'),
      dataIndex: 'riskLevel',
      key: 'riskLevel',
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
          <Button type="link" onClick={() => showEditModal(record)}>
            {t('user.edit')}
          </Button>
          <Button type="link" danger onClick={() => handleDelete(record.id)}>
            {t('user.delete')}
          </Button>
        </Space>
      ),
    },
  ];

  // Filter users based on search text
  const filteredUsers = users.filter(user =>
    user.username.toLowerCase().includes(searchText.toLowerCase()) ||
    user.email.toLowerCase().includes(searchText.toLowerCase()) ||
    user.phone.includes(searchText)
  );

  const showEditModal = (user) => {
    form.setFieldsValue(user);
    setIsModalVisible(true);
  };

  const handleDelete = (id) => {
    // In a real app, you would call an API to delete the user
    message.success(t('user.deleteSuccess'));
  };

  const handleOk = () => {
    form.validateFields().then(values => {
      // In a real app, you would call an API to update the user
      message.success(t('user.updateSuccess'));
      setIsModalVisible(false);
      form.resetFields();
    });
  };

  const handleCancel = () => {
    setIsModalVisible(false);
    form.resetFields();
  };

  return (
    <div>
      <Card>
        <div style={{ marginBottom: 16 }}>
          <Title level={4}>{t('user.title')}</Title>
        </div>
        <div style={{ marginBottom: 16, display: 'flex', justifyContent: 'space-between' }}>
          <Search
            placeholder={t('user.searchPlaceholder')}
            enterButton
            size="large"
            prefix={<SearchOutlined />}
            value={searchText}
            onChange={(e) => setSearchText(e.target.value)}
            style={{ width: 300 }}
          />
          <Button
            type="primary"
            size="large"
            icon={<UserAddOutlined />}
            onClick={() => {
              form.resetFields();
              setIsModalVisible(true);
            }}
          >
            {t('user.addUser')}
          </Button>
        </div>
        <Table
          dataSource={filteredUsers}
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
      </Card>

      <Modal
        title={t('user.editTitle')}
        open={isModalVisible}
        onOk={handleOk}
        onCancel={handleCancel}
        destroyOnClose
      >
        <Form
          form={form}
          layout="vertical"
          name="user_form"
        >
          <Form.Item
            name="username"
            label={t('table.username')}
            rules={[{ required: true, message: t('user.inputUsername') }]}
          >
            <Input disabled />
          </Form.Item>
          <Form.Item
            name="email"
            label={t('table.email')}
            rules={[{ required: true, type: 'email', message: t('user.inputEmail') }]}
          >
            <Input />
          </Form.Item>
          <Form.Item
            name="phone"
            label={t('table.phone')}
          >
            <Input />
          </Form.Item>
          <Form.Item
            name="riskLevel"
            label={t('table.riskLevel')}
          >
            <Input />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
};

export default UserManagementPage;