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
  Typography,
  Select,
  Tag
} from 'antd';
import { SearchOutlined } from '@ant-design/icons';
import { useSelector, useDispatch } from 'react-redux';
import {
  fetchOrderList,
  updateOrderStatusThunk
} from '../../store/slices/orderSlice';

const { Title } = Typography;
const { Search } = Input;
const { Option } = Select;

const OrderManagementPage = () => {
  const { t } = useTranslation();
  const dispatch = useDispatch();
  const { orders = [], loading, error } = useSelector(state => state.orders || {});
  const [searchText, setSearchText] = useState('');
  const [isModalVisible, setIsModalVisible] = useState(false);
  const [currentOrder, setCurrentOrder] = useState(null);
  const [form] = Form.useForm();

  useEffect(() => {
    dispatch(fetchOrderList());
  }, [dispatch]);

  if (error) {
    message.error(error);
  }

  const columns = [
    {
      title: t('order.id'),
      dataIndex: 'id',
      key: 'id',
    },
    {
      title: t('order.userId'),
      dataIndex: 'userId',
      key: 'userId',
    },
    {
      title: t('order.fundCode'),
      dataIndex: 'fundCode',
      key: 'fundCode',
    },
    {
      title: t('order.transactionType'),
      dataIndex: 'transactionType',
      key: 'transactionType',
      render: (text) => (
        <Tag color={text === 'PURCHASE' ? 'blue' : 'red'}>
          {text === 'PURCHASE' ? t('common.purchase') : t('common.redemption')}
        </Tag>
      ),
    },
    {
      title: t('order.amount'),
      dataIndex: 'amount',
      key: 'amount',
      render: (text) => `$${text?.toFixed(2) || '0.00'}`,
    },
    {
      title: t('order.shares'),
      dataIndex: 'shares',
      key: 'shares',
    },
    {
      title: t('order.transactionPrice'),
      dataIndex: 'transactionPrice',
      key: 'transactionPrice',
      render: (text) => `$${text?.toFixed(4) || '0.0000'}`,
    },
    {
      title: t('order.confirmedAmount'),
      dataIndex: 'confirmedAmount',
      key: 'confirmedAmount',
      render: (text) => `$${text?.toFixed(2) || '0.00'}`,
    },
    {
      title: t('order.status'),
      dataIndex: 'status',
      key: 'status',
      render: (text) => {
        let color = 'default';
        if (text === 'PENDING') color = 'orange';
        if (text === 'CONFIRMED') color = 'green';
        if (text === 'CANCELLED') color = 'red';

        return <Tag color={color}>{text}</Tag>;
      },
    },
    {
      title: t('order.createTime'),
      dataIndex: 'createTime',
      key: 'createTime',
    },
    {
      title: t('table.action'),
      key: 'action',
      render: (_, record) => (
        <Space size="middle">
          <Button type="link" onClick={() => showUpdateStatusModal(record)}>
            {t('order.updateStatus')}
          </Button>
          <Button type="link" onClick={() => showDetailsModal(record)}>
            {t('order.details')}
          </Button>
        </Space>
      ),
    },
  ];

  // Filter orders based on search text
  const filteredOrders = orders.filter(order =>
    order.id.toString().includes(searchText) ||
    order.userId.toString().includes(searchText) ||
    order.fundCode.toLowerCase().includes(searchText.toLowerCase()) ||
    order.status.toLowerCase().includes(searchText.toLowerCase())
  );

  const showUpdateStatusModal = (order) => {
    setCurrentOrder(order);
    form.setFieldsValue({
      id: order.id,
      status: order.status
    });
    setIsModalVisible(true);
  };

  const showDetailsModal = (order) => {
    Modal.info({
      title: t('order.detailsTitle'),
      width: 600,
      content: (
        <div>
          <p><strong>{t('order.id')}:</strong> {order.id}</p>
          <p><strong>{t('order.userId')}:</strong> {order.userId}</p>
          <p><strong>{t('order.fundCode')}:</strong> {order.fundCode}</p>
          <p><strong>{t('order.transactionType')}:</strong> {order.transactionType === 'PURCHASE' ? t('common.purchase') : t('common.redemption')}</p>
          <p><strong>{t('order.amount')}:</strong> ${order.amount?.toFixed(2)}</p>
          <p><strong>{t('order.shares')}:</strong> {order.shares}</p>
          <p><strong>{t('order.transactionPrice')}:</strong> ${order.transactionPrice?.toFixed(4)}</p>
          <p><strong>{t('order.confirmedAmount')}:</strong> ${order.confirmedAmount?.toFixed(2)}</p>
          <p><strong>{t('order.status')}:</strong> {order.status}</p>
          <p><strong>{t('order.createTime')}:</strong> {order.createTime}</p>
          <p><strong>{t('order.updateTime')}:</strong> {order.updateTime}</p>
        </div>
      ),
      onOk() { },
    });
  };

  const handleOk = () => {
    form.validateFields().then(values => {
      dispatch(updateOrderStatusThunk({ id: values.id, status: values.status }))
        .unwrap()
        .then(() => {
          message.success(t('order.updateSuccess'));
          setIsModalVisible(false);
          form.resetFields();
        })
        .catch(error => {
          message.error(error || t('order.updateFailed'));
        });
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
          <Title level={4}>{t('order.title')}</Title>
        </div>
        <div style={{ marginBottom: 16 }}>
          <Search
            placeholder={t('order.searchPlaceholder')}
            enterButton
            size="large"
            prefix={<SearchOutlined />}
            value={searchText}
            onChange={(e) => setSearchText(e.target.value)}
            style={{ width: 300 }}
          />
        </div>
        <Table
          dataSource={filteredOrders}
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
        title={t('order.updateStatus')}
        open={isModalVisible}
        onOk={handleOk}
        onCancel={handleCancel}
        destroyOnClose
      >
        <Form
          form={form}
          layout="vertical"
          name="order_status_form"
        >
          <Form.Item
            name="id"
            label={t('order.id')}
            hidden
          >
            <Input disabled />
          </Form.Item>
          <Form.Item
            name="status"
            label={t('order.status')}
            rules={[{ required: true, message: t('fund.inputStatus') }]}
          >
            <Select placeholder={t('fund.inputStatus')}>
              <Option value="PENDING">{t('order.pending')}</Option>
              <Option value="CONFIRMED">{t('order.confirmed')}</Option>
              <Option value="CANCELLED">{t('order.cancelled')}</Option>
            </Select>
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
};

export default OrderManagementPage;