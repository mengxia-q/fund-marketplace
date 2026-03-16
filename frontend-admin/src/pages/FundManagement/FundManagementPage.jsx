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
  InputNumber
} from 'antd';
import { SearchOutlined, PlusOutlined } from '@ant-design/icons';
import { useSelector, useDispatch } from 'react-redux';
import {
  fetchFundList,
  createFund,
  modifyFund,
  modifyFundNetValue
} from '../../store/slices/fundSlice';

const { Title } = Typography;
const { Search } = Input;
const { Option } = Select;

const FundManagementPage = () => {
  const { t } = useTranslation();
  const dispatch = useDispatch();
  const { funds = [], loading, error } = useSelector(state => state.funds || {});
  const [searchText, setSearchText] = useState('');
  const [isModalVisible, setIsModalVisible] = useState(false);
  const [isUpdateNetValueModalVisible, setIsUpdateNetValueModalVisible] = useState(false);
  const [isEditing, setIsEditing] = useState(false);
  const [form] = Form.useForm();
  const [netValueForm] = Form.useForm();

  useEffect(() => {
    dispatch(fetchFundList());
  }, [dispatch]);

  useEffect(() => {
    if (error) {
      message.error(error);
    }
  }, [error]);

  const columns = [
    {
      title: 'ID',
      dataIndex: 'id',
      key: 'id',
    },
    {
      title: t('fund.name'),
      dataIndex: 'name',
      key: 'name',
    },
    {
      title: t('fund.code'),
      dataIndex: 'code',
      key: 'code',
    },
    {
      title: t('fund.type'),
      dataIndex: 'type',
      key: 'type',
    },
    {
      title: t('fund.netValue'),
      dataIndex: 'netValue',
      key: 'netValue',
      render: (text) => `$${text?.toFixed(4) || '0.0000'}`,
    },
    {
      title: t('fund.dailyGrowthRate'),
      dataIndex: 'dailyGrowthRate',
      key: 'dailyGrowthRate',
      render: (text) => `${(text * 100).toFixed(2)}%`,
    },
    {
      title: t('fund.riskLevel'),
      dataIndex: 'riskLevel',
      key: 'riskLevel',
    },
    {
      title: t('fund.status'),
      dataIndex: 'status',
      key: 'status',
    },
    {
      title: t('table.action'),
      key: 'action',
      render: (_, record) => (
        <Space size="middle">
          <Button type="link" onClick={() => showEditModal(record)}>
            {t('user.edit')}
          </Button>
          <Button type="link" onClick={() => showUpdateNetValueModal(record)}>
            {t('fund.updateNetValue')}
          </Button>
          <Button type="link" danger onClick={() => handleDelete(record.id)}>
            {t('user.delete')}
          </Button>
        </Space>
      ),
    },
  ];

  // Filter funds based on search text
  const filteredFunds = funds.filter(fund =>
    fund.name.toLowerCase().includes(searchText.toLowerCase()) ||
    fund.code.toLowerCase().includes(searchText.toLowerCase()) ||
    fund.type.toLowerCase().includes(searchText.toLowerCase())
  );

  const showEditModal = (fund) => {
    form.setFieldsValue(fund);
    setIsEditing(true);
    setIsModalVisible(true);
  };

  const showAddModal = () => {
    form.resetFields();
    setIsEditing(false);
    setIsModalVisible(true);
  };

  const showUpdateNetValueModal = (fund) => {
    netValueForm.setFieldsValue({
      fundCode: fund.code,
      netValue: fund.netValue
    });
    setIsUpdateNetValueModalVisible(true);
  };

  const handleDelete = (id) => {
    // In a real app, you would call an API to delete the fund
    message.success(t('fund.deleteSuccess'));
  };

  const handleOk = () => {
    form.validateFields().then(values => {
      if (isEditing) {
        dispatch(modifyFund({ id: values.id, fundData: values }))
          .unwrap()
          .then(() => {
            message.success(t('fund.updateSuccess'));
            setIsModalVisible(false);
            form.resetFields();
          })
          .catch(error => {
            message.error(error || t('fund.updateFailed'));
          });
      } else {
        dispatch(createFund(values))
          .unwrap()
          .then(() => {
            message.success(t('fund.addSuccess'));
            setIsModalVisible(false);
            form.resetFields();
          })
          .catch(error => {
            message.error(error || t('fund.addFailed'));
          });
      }
    });
  };

  const handleNetValueOk = () => {
    netValueForm.validateFields().then(values => {
      dispatch(modifyFundNetValue(values))
        .unwrap()
        .then(() => {
          message.success(t('fund.netValueUpdateSuccess'));
          setIsUpdateNetValueModalVisible(false);
          netValueForm.resetFields();
        })
        .catch(error => {
          message.error(error || t('fund.updateFailed'));
        });
    });
  };

  const handleCancel = () => {
    setIsModalVisible(false);
    form.resetFields();
  };

  const handleNetValueCancel = () => {
    setIsUpdateNetValueModalVisible(false);
    netValueForm.resetFields();
  };

  return (
    <div>
      <Card>
        <div style={{ marginBottom: 16 }}>
          <Title level={4}>{t('fund.title')}</Title>
        </div>
        <div style={{ marginBottom: 16, display: 'flex', justifyContent: 'space-between' }}>
          <Search
            placeholder={t('fund.searchPlaceholder')}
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
            icon={<PlusOutlined />}
            onClick={showAddModal}
          >
            {t('fund.addFund')}
          </Button>
        </div>
        <Table
          dataSource={filteredFunds}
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
        title={isEditing ? t('fund.editFund') : t('fund.addFund')}
        open={isModalVisible}
        onOk={handleOk}
        onCancel={handleCancel}
        destroyOnClose
        width={600}
      >
        <Form
          form={form}
          layout="vertical"
          name="fund_form"
        >
          {!isEditing && (
            <Form.Item
              name="code"
              label={t('fund.code')}
              rules={[{ required: true, message: t('fund.inputCode') }]}
            >
              <Input />
            </Form.Item>
          )}
          <Form.Item
            name="name"
            label={t('fund.name')}
            rules={[{ required: true, message: t('fund.inputName') }]}
          >
            <Input />
          </Form.Item>
          <Form.Item
            name="type"
            label={t('fund.type')}
            rules={[{ required: true, message: t('fund.inputType') }]}
          >
            <Select placeholder={t('fund.inputType')}>
              <Option value="股票型">{t('fund.typeStock')}</Option>
              <Option value="债券型">{t('fund.typeBond')}</Option>
              <Option value="混合型">{t('fund.typeHybrid')}</Option>
              <Option value="货币型">{t('fund.typeMoney')}</Option>
              <Option value="指数型">{t('fund.typeIndex')}</Option>
            </Select>
          </Form.Item>
          <Form.Item
            name="netValue"
            label={t('fund.netValue')}
            rules={[{ required: true, message: t('fund.inputNetValue') }]}
          >
            <InputNumber
              style={{ width: '100%' }}
              placeholder={t('fund.inputNetValue')}
              step={0.0001}
              min={0}
              precision={4}
            />
          </Form.Item>
          <Form.Item
            name="dailyGrowthRate"
            label={t('fund.dailyGrowthRate')}
            rules={[{ required: true, message: t('fund.inputDailyGrowthRate') }]}
          >
            <InputNumber
              style={{ width: '100%' }}
              placeholder={t('fund.inputDailyGrowthRate')}
              step={0.0001}
              min={-1}
              max={1}
              precision={4}
            />
          </Form.Item>
          <Form.Item
            name="riskLevel"
            label={t('fund.riskLevel')}
            rules={[{ required: true, message: t('fund.inputRiskLevel') }]}
          >
            <Select placeholder={t('fund.inputRiskLevel')}>
              <Option value="低风险">{t('fund.riskLow')}</Option>
              <Option value="中低风险">{t('fund.riskLowMedium')}</Option>
              <Option value="中风险">{t('fund.riskMedium')}</Option>
              <Option value="中高风险">{t('fund.riskMediumHigh')}</Option>
              <Option value="高风险">{t('fund.riskHigh')}</Option>
            </Select>
          </Form.Item>
          <Form.Item
            name="status"
            label={t('fund.status')}
            rules={[{ required: true, message: t('fund.inputStatus') }]}
          >
            <Select placeholder={t('fund.inputStatus')}>
              <Option value="ACTIVE">{t('fund.active')}</Option>
              <Option value="INACTIVE">{t('fund.inactive')}</Option>
            </Select>
          </Form.Item>
          <Form.Item
            name="issuingCompany"
            label={t('fund.issuingCompany')}
          >
            <Input />
          </Form.Item>
          <Form.Item
            name="description"
            label={t('fund.description')}
          >
            <Input.TextArea rows={4} />
          </Form.Item>
        </Form>
      </Modal>

      <Modal
        title={t('fund.updateNetValue')}
        open={isUpdateNetValueModalVisible}
        onOk={handleNetValueOk}
        onCancel={handleNetValueCancel}
        destroyOnClose
      >
        <Form
          form={netValueForm}
          layout="vertical"
          name="net_value_form"
        >
          <Form.Item
            name="fundCode"
            label={t('fund.code')}
            rules={[{ required: true, message: t('fund.inputFund') }]}
          >
            <Select placeholder={t('fund.selectFund')}>
              {funds.map(fund => (
                <Option key={fund.code} value={fund.code}>{fund.code} - {fund.name}</Option>
              ))}
            </Select>
          </Form.Item>
          <Form.Item
            name="netValue"
            label={t('fund.netValue')}
            rules={[{ required: true, message: t('fund.inputNetValue') }]}
          >
            <InputNumber
              style={{ width: '100%' }}
              placeholder={t('fund.inputNetValue')}
              step={0.0001}
              min={0}
              precision={4}
            />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
};

export default FundManagementPage;