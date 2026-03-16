import React, { useState } from 'react';
import { Layout, Menu, Typography, Avatar, Dropdown, Space } from 'antd';
import {
  DashboardOutlined,
  UserOutlined,
  FundOutlined,
  ShoppingCartOutlined,
  CalendarOutlined,
  AppstoreOutlined,
  LogoutOutlined,
  MenuFoldOutlined,
  MenuUnfoldOutlined,
  CustomerServiceOutlined,
  FileTextOutlined,
  GlobalOutlined
} from '@ant-design/icons';
import { useTranslation } from 'react-i18next';
import { useNavigate, Outlet } from 'react-router-dom';
import { useDispatch, useSelector } from 'react-redux';
import { logoutUser } from '@store/slices/authSlice';
import { hasPermission, hasAnyPermission, hasRole } from '@/utils/permissions';
import './Layout.css';

const { Header, Sider, Content } = Layout;
const { Title } = Typography;

const MainLayout = () => {
  const [collapsed, setCollapsed] = useState(false);
  const navigate = useNavigate();
  const dispatch = useDispatch();
  const { user } = useSelector(state => state.auth);
  const { t, i18n } = useTranslation();

  const changeLanguage = ({ key }) => {
    i18n.changeLanguage(key);
  };

  const languageMenu = (
    <Menu onClick={changeLanguage}>
      <Menu.Item key="zh-CN">
        <span>🇨🇳 简体中文</span>
      </Menu.Item>
      <Menu.Item key="en-US">
        <span>🇺🇸 English</span>
      </Menu.Item>
    </Menu>
  );

  const toggle = () => {
    setCollapsed(!collapsed);
  };

  const handleLogout = () => {
    dispatch(logoutUser());
    navigate('/login');
  };

  // Define all menu items with their required permissions/roles
  const allMenuItems = [
    {
      key: 'dashboard',
      icon: <DashboardOutlined />,
      label: t('menu.dashboard'),
      onClick: () => navigate('/'),
      // No permission required - everyone can see dashboard
    },
    {
      key: 'users',
      icon: <UserOutlined />,
      label: t('menu.users'),
      requiredPermission: 'user:view',
      onClick: () => navigate('/users'),
    },
    {
      key: 'products',
      icon: <FundOutlined />,
      label: t('menu.products'),
      requiredPermission: 'fund:view',
      onClick: () => navigate('/funds'),
    },
    {
      key: 'orders',
      icon: <ShoppingCartOutlined />,
      label: t('menu.orders'),
      requiredPermission: 'order:view',
      onClick: () => navigate('/orders'),
    },
    {
      key: 'tasks',
      icon: <CalendarOutlined />,
      label: t('menu.tasks'),
      requiredPermission: 'task:view',
      onClick: () => navigate('/tasks'),
    },
    {
      key: 'system',
      icon: <AppstoreOutlined />,
      label: t('menu.system'),
      requiredPermission: 'system:view',
      onClick: () => navigate('/system'),
    },
    {
      key: 'support',
      icon: <CustomerServiceOutlined />,
      label: t('menu.support'),
      // requiredPermission: 'support:view', // Assuming we want to restrict it, or leave open for now
      onClick: () => navigate('/support'),
    },
    {
      key: 'rag',
      icon: <FileTextOutlined />,
      label: t('menu.rag'),
      requiredPermission: 'rag:view',
      onClick: () => navigate('/rag/management'),
    },
  ];

  // Filter menu items based on user's permissions and roles
  const menuItems = (() => {
    if (!user) return [];

    return allMenuItems.filter(item => {
      // No permission required - show to all authenticated users
      if (!item.requiredPermission && !item.requiredPermissions && !item.requiredRole) {
        return true;
      }

      // Check role-based access
      if (item.requiredRole) {
        return hasRole(user, item.requiredRole);
      }

      // Check single permission
      if (item.requiredPermission) {
        return hasPermission(user, item.requiredPermission);
      }

      // Check multiple permissions (user needs ANY one of them)
      if (item.requiredPermissions) {
        return hasAnyPermission(user, item.requiredPermissions);
      }

      return false;
    });
  })();

  const userMenu = (
    <Menu>
      <Menu.Item key="profile">
        <span>{user?.username || 'Admin'}</span>
      </Menu.Item>
      <Menu.Divider />
      <Menu.Item key="logout" icon={<LogoutOutlined />} onClick={handleLogout}>
        {t('menu.logout')}
      </Menu.Item>
    </Menu>
  );

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Sider trigger={null} collapsible collapsed={collapsed}>
        <div className="logo">
          <Title level={4} style={{ color: '#fff', textAlign: 'center' }}>
            {collapsed ? t('common.shortTitle') : t('common.title')}
          </Title>
        </div>
        <Menu
          theme="dark"
          mode="inline"
          defaultSelectedKeys={['dashboard']}
          items={menuItems}
        />
      </Sider>
      <Layout className="site-layout">
        <Header
          className="site-layout-background"
          style={{
            padding: 0,
            background: '#fff',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
          }}
        >
          <Space style={{ marginLeft: 16 }}>
            {React.createElement(collapsed ? MenuUnfoldOutlined : MenuFoldOutlined, {
              className: 'trigger',
              onClick: toggle,
            })}
          </Space>
          <div style={{ display: 'flex', alignItems: 'center' }}>
            <Dropdown overlay={languageMenu} placement="bottomRight" trigger={['click']}>
              <Space style={{ marginRight: 24, cursor: 'pointer' }}>
                <GlobalOutlined style={{ fontSize: '18px' }} />
              </Space>
            </Dropdown>
            <Dropdown overlay={userMenu} placement="bottomRight" trigger={['click']}>
              <Space style={{ marginRight: 24, cursor: 'pointer' }}>
                <Avatar size="small" icon={<UserOutlined />} />
                <span>{user?.username || 'Admin'}</span>
              </Space>
            </Dropdown>
          </div>
        </Header>
        <Content
          className="site-layout-background"
          style={{
            margin: '24px 16px',
            padding: 24,
            minHeight: 280,
            background: '#fff',
          }}
        >
          <Outlet />
        </Content>
      </Layout>
    </Layout>
  );
};

export default MainLayout;