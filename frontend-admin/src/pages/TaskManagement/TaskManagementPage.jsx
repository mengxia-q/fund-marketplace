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
import { SearchOutlined, PlusOutlined } from '@ant-design/icons';
import { useSelector, useDispatch } from 'react-redux';
import {
  fetchTaskList,
  createTaskThunk,
  updateTaskThunk,
  deleteTaskThunk,
  pauseTaskThunk,
  resumeTaskThunk
} from '../../store/slices/taskSlice';

const { Title } = Typography;
const { Search } = Input;
const { Option } = Select;

const TaskManagementPage = () => {
  const { t } = useTranslation();
  const dispatch = useDispatch();
  const { tasks, loading, error } = useSelector(state => state.tasks);
  const [searchText, setSearchText] = useState('');
  const [isModalVisible, setIsModalVisible] = useState(false);
  const [isEditing, setIsEditing] = useState(false);
  const [currentTask, setCurrentTask] = useState(null);
  const [form] = Form.useForm();

  useEffect(() => {
    dispatch(fetchTaskList());
  }, [dispatch]);

  if (error) {
    message.error(error);
  }

  const columns = [
    {
      title: t('table.id'),
      dataIndex: 'id',
      key: 'id',
    },
    {
      title: t('task.jobName'),
      dataIndex: 'jobName',
      key: 'jobName',
    },
    {
      title: t('task.jobGroup'),
      dataIndex: 'jobGroup',
      key: 'jobGroup',
    },
    {
      title: t('task.cronExpression'),
      dataIndex: 'cronExpression',
      key: 'cronExpression',
    },
    {
      title: t('task.kafkaTopic'),
      dataIndex: 'kafkaTopic',
      key: 'kafkaTopic',
    },
    {
      title: t('task.status'),
      dataIndex: 'status',
      key: 'status',
      render: (text) => {
        let color = 'default';
        if (text === 'ACTIVE') color = 'green';
        if (text === 'PAUSED') color = 'orange';

        return <Tag color={color}>{text === 'ACTIVE' ? t('task.active') : t('task.paused')}</Tag>;
      },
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
          <Button
            type="link"
            onClick={() => (record.status === 'ACTIVE' ? handlePauseTask(record) : handleResumeTask(record))}
            disabled={record.status === 'PAUSED' || record.status === 'ACTIVE'}
          >
            {record.status === 'ACTIVE' ? t('task.pause') : t('task.resume')}
          </Button>
          <Button type="link" danger onClick={() => handleDelete(record.id)}>
            {t('user.delete')}
          </Button>
        </Space>
      ),
    },
  ];

  // Filter tasks based on search text
  const filteredTasks = tasks.filter(task =>
    task.jobName.toLowerCase().includes(searchText.toLowerCase()) ||
    task.jobGroup.toLowerCase().includes(searchText.toLowerCase()) ||
    task.cronExpression.toLowerCase().includes(searchText.toLowerCase())
  );

  const showEditModal = (task) => {
    setCurrentTask(task);
    form.setFieldsValue(task);
    setIsEditing(true);
    setIsModalVisible(true);
  };

  const showAddModal = () => {
    form.resetFields();
    setCurrentTask(null);
    setIsEditing(false);
    setIsModalVisible(true);
  };

  const handleDelete = (id) => {
    Modal.confirm({
      title: t('task.confirmDelete'),
      content: t('task.deletePrompt'),
      onOk() {
        dispatch(deleteTaskThunk(id))
          .unwrap()
          .then(() => {
            message.success(t('task.deleteSuccess'));
          })
          .catch(error => {
            message.error(error || t('task.deleteFailed'));
          });
      },
    });
  };

  const handlePauseTask = (task) => {
    dispatch(pauseTaskThunk({ id: task.id }))
      .unwrap()
      .then(() => {
        message.success(t('task.pauseSuccess'));
      })
      .catch(error => {
        message.error(error || t('task.pauseFailed'));
      });
  };

  const handleResumeTask = (task) => {
    dispatch(resumeTaskThunk({ id: task.id }))
      .unwrap()
      .then(() => {
        message.success(t('task.resumeSuccess'));
      })
      .catch(error => {
        message.error(error || t('task.resumeFailed'));
      });
  };

  const handleOk = () => {
    form.validateFields().then(values => {
      if (isEditing) {
        dispatch(updateTaskThunk({ id: currentTask.id, taskData: values }))
          .unwrap()
          .then(() => {
            message.success(t('task.updateSuccess'));
            setIsModalVisible(false);
            form.resetFields();
          })
          .catch(error => {
            message.error(error || t('task.updateFailed'));
          });
      } else {
        dispatch(createTaskThunk(values))
          .unwrap()
          .then(() => {
            message.success(t('task.addSuccess'));
            setIsModalVisible(false);
            form.resetFields();
          })
          .catch(error => {
            message.error(error || t('task.addFailed'));
          });
      }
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
          <Title level={4}>{t('task.title')}</Title>
        </div>
        <div style={{ marginBottom: 16, display: 'flex', justifyContent: 'space-between' }}>
          <Search
            placeholder={t('task.searchPlaceholder')}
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
            {t('task.addTask')}
          </Button>
        </div>
        <Table
          dataSource={filteredTasks}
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
        title={isEditing ? t('task.editTask') : t('task.addTask')}
        open={isModalVisible}
        onOk={handleOk}
        onCancel={handleCancel}
        destroyOnClose
        width={700}
      >
        <Form
          form={form}
          layout="vertical"
          name="task_form"
        >
          {!isEditing && (
            <Form.Item
              name="jobName"
              label={t('task.jobName')}
              rules={[{ required: true, message: t('task.inputJobName') }]}
            >
              <Input placeholder={t('task.inputJobName')} />
            </Form.Item>
          )}
          <Form.Item
            name="jobGroup"
            label={t('task.jobGroup')}
            rules={[{ required: true, message: t('task.inputJobGroup') }]}
          >
            <Input placeholder={t('task.inputJobGroup')} />
          </Form.Item>
          <Form.Item
            name="cronExpression"
            label={t('task.cronExpression')}
            rules={[{ required: true, message: t('task.inputCron') }]}
          >
            <Input placeholder={t('task.inputCron')} />
          </Form.Item>
          <Form.Item
            name="kafkaTopic"
            label={t('task.kafkaTopic')}
            rules={[{ required: true, message: t('task.inputTopic') }]}
          >
            <Input placeholder={t('task.inputTopic')} />
          </Form.Item>
          <Form.Item
            name="kafkaMessage"
            label={t('task.kafkaMessage')}
          >
            <Input.TextArea rows={4} placeholder={t('task.kafkaMessage')} />
          </Form.Item>
          <Form.Item
            name="status"
            label={t('task.status')}
            rules={[{ required: true, message: t('fund.inputStatus') }]}
          >
            <Select placeholder={t('fund.inputStatus')}>
              <Option value="ACTIVE">{t('task.active')}</Option>
              <Option value="PAUSED">{t('task.paused')}</Option>
            </Select>
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
};

export default TaskManagementPage;