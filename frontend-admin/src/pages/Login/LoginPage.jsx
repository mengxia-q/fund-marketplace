import React from 'react';
import { useTranslation } from 'react-i18next';
import { Form, Input, Button, Card, Typography, message } from 'antd';
import { UserOutlined, LockOutlined } from '@ant-design/icons';
import { useDispatch, useSelector } from 'react-redux';
import { loginUser } from '@store/slices/authSlice';
import { useNavigate } from 'react-router-dom';
import '../../styles/Login.css';

const { Title } = Typography;

const LoginPage = () => {
  const { t } = useTranslation();
  const [form] = Form.useForm();
  const dispatch = useDispatch();
  const navigate = useNavigate();
  const { loading, error } = useSelector(state => state.auth);

  // Handle JWT-based login
  const handleLogin = async (values) => {
    try {
      // Dispatch loginUser which will initiate JWT login
      await dispatch(loginUser(values)).unwrap();
      message.success(t('login.success'));
      navigate('/'); // Redirect to dashboard after successful login
    } catch (err) {
      message.error(err || t('login.failed'));
    }
  };

  return (
    <div className="login-container">
      <Card className="login-card">
        <div className="login-header">
          <Title level={2} style={{ textAlign: 'center', marginBottom: 32 }}>
            {t('login.title')}
          </Title>
        </div>
        <Form
          form={form}
          name="login"
          initialValues={{ remember: true }}
          onFinish={handleLogin}
          autoComplete="off"
        >
          <Form.Item
            name="username"
            rules={[{ required: true, message: t('login.inputUsername') }]}
          >
            <Input
              prefix={<UserOutlined />}
              size="large"
              placeholder={t('login.username')}
              disabled={loading}
            />
          </Form.Item>

          <Form.Item
            name="password"
            rules={[{ required: true, message: t('login.inputPassword') }]}
          >
            <Input.Password
              prefix={<LockOutlined />}
              size="large"
              placeholder={t('login.password')}
              disabled={loading}
            />
          </Form.Item>

          {error && (
            <div style={{ marginBottom: 16, textAlign: 'center' }}>
              <Typography.Text type="danger">{error}</Typography.Text>
            </div>
          )}

          <Form.Item>
            <Button
              type="primary"
              htmlType="submit"
              size="large"
              loading={loading}
              block
              disabled={loading}
            >
              {loading ? t('login.loggingIn') : t('login.loginButton')}
            </Button>
          </Form.Item>

          <div style={{ textAlign: 'center', marginTop: 16 }}>
            <Typography.Text type="secondary">
              {t('login.jwtNote')}
            </Typography.Text>
          </div>
        </Form>
      </Card>
    </div>
  );
};

export default LoginPage;