import React, { useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { Row, Col, Card, Statistic, Divider, Space } from 'antd';
import {
  UserOutlined,
  FundOutlined,
  ShoppingCartOutlined,
  DollarCircleOutlined,
  ArrowUpOutlined,
  ArrowDownOutlined
} from '@ant-design/icons';
import { useSelector, useDispatch } from 'react-redux';
import { fetchUserList } from '@store/slices/userSlice';
import { fetchFundList } from '@store/slices/fundSlice';
import { fetchOrderList } from '@store/slices/orderSlice';
import OrdersTrendChart from '@components/Charts/OrdersTrendChart';
import FundsDistributionChart from '@components/Charts/FundsDistributionChart';
import RecentOrdersTable from './RecentOrdersTable';

const DashboardPage = () => {
  const { t } = useTranslation();
  const dispatch = useDispatch();
  const { users = [] } = useSelector(state => state.users) || {};
  const { funds = [] } = useSelector(state => state.funds) || {};
  const { orders = [] } = useSelector(state => state.orders) || {};

  useEffect(() => {
    // Fetch initial data
    dispatch(fetchUserList());
    dispatch(fetchFundList());
    dispatch(fetchOrderList());
  }, [dispatch]);

  // Calculate statistics
  const userCount = users.length;
  const fundCount = funds.length;
  const orderCount = orders.length;
  const totalAmount = orders.reduce((sum, order) => sum + (order.amount || 0), 0);

  // Calculate today's statistics for demo purposes
  const todayOrders = orders.filter(order =>
    new Date(order.createTime).toDateString() === new Date().toDateString()
  );
  const todayAmount = todayOrders.reduce((sum, order) => sum + (order.amount || 0), 0);

  return (
    <div>
      <Space direction="vertical" size="middle" style={{ width: '100%' }}>
        <Row gutter={16}>
          <Col span={6}>
            <Card>
              <Statistic
                title={t('dashboard.totalUsers')}
                value={userCount}
                prefix={<UserOutlined />}
                valueStyle={{ color: '#3f8600' }}
              />
            </Card>
          </Col>
          <Col span={6}>
            <Card>
              <Statistic
                title={t('dashboard.fundCount')}
                value={fundCount}
                prefix={<FundOutlined />}
                valueStyle={{ color: '#1890ff' }}
              />
            </Card>
          </Col>
          <Col span={6}>
            <Card>
              <Statistic
                title={t('dashboard.orderCount')}
                value={orderCount}
                prefix={<ShoppingCartOutlined />}
                valueStyle={{ color: '#722ed1' }}
              />
            </Card>
          </Col>
          <Col span={6}>
            <Card>
              <Statistic
                title={t('dashboard.totalAssets')}
                value={totalAmount}
                precision={2}
                prefix={<DollarCircleOutlined />}
                valueStyle={{ color: '#cf1322' }}
                formatter={(value) => `$${value.toFixed(2)}`}
              />
            </Card>
          </Col>
        </Row>

        <Row gutter={16}>
          <Col span={12}>
            <Card title={t('dashboard.orderCount')}>
              <OrdersTrendChart orders={orders} />
            </Card>
          </Col>
          <Col span={12}>
            <Card title={t('dashboard.fundCount')}>
              <FundsDistributionChart funds={funds} />
            </Card>
          </Col>
        </Row>

        <Divider />

        <Row gutter={16}>
          <Col span={24}>
            <Card title={t('dashboard.recentOrders')}>
              <RecentOrdersTable orders={orders.slice(0, 5)} />
            </Card>
          </Col>
        </Row>
      </Space>
    </div>
  );
};

export default DashboardPage;