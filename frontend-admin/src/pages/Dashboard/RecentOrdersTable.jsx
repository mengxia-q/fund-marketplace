import React from 'react';
import { useTranslation } from 'react-i18next';
import { Table, Tag } from 'antd';
import moment from 'moment';

const RecentOrdersTable = ({ orders }) => {
  const { t } = useTranslation();
  const columns = [
    {
      title: t('table.orderId'),
      dataIndex: 'id',
      key: 'id',
    },
    {
      title: t('table.fundCode'),
      dataIndex: 'fundCode',
      key: 'fundCode',
    },
    {
      title: t('table.userId'),
      dataIndex: 'userId',
      key: 'userId',
    },
    {
      title: t('table.transactionType'),
      dataIndex: 'transactionType',
      key: 'transactionType',
      render: (text) => (
        <Tag color={text === 'PURCHASE' ? 'blue' : 'red'}>
          {text === 'PURCHASE' ? t('common.purchase') : t('common.redemption')}
        </Tag>
      ),
    },
    {
      title: t('table.amount'),
      dataIndex: 'amount',
      key: 'amount',
      render: (text) => `$${text?.toFixed(2) || '0.00'}`,
    },
    {
      title: t('table.status'),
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
      title: t('table.createTime'),
      dataIndex: 'createTime',
      key: 'createTime',
      render: (text) => moment(text).format('YYYY-MM-DD HH:mm:ss'),
    },
  ];

  return (
    <Table
      dataSource={orders}
      columns={columns}
      rowKey="id"
      pagination={false}
    />
  );
};

export default RecentOrdersTable;