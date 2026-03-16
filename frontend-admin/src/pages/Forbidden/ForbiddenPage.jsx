import React from 'react';
import { useTranslation } from 'react-i18next';
import { Result, Button } from 'antd';
import { useNavigate } from 'react-router-dom';
import { LockOutlined } from '@ant-design/icons';

const ForbiddenPage = () => {
    const { t } = useTranslation();
    const navigate = useNavigate();

    return (
        <div style={{
            display: 'flex',
            justifyContent: 'center',
            alignItems: 'center',
            minHeight: '100vh',
            background: '#f0f2f5'
        }}>
            <Result
                status="403"
                title={t('common.forbiddenTitle')}
                icon={<LockOutlined style={{ fontSize: 72, color: '#ff4d4f' }} />}
                subTitle={t('common.forbiddenSubTitle')}
                extra={
                    <Button type="primary" onClick={() => navigate('/')}>
                        {t('common.backHome')}
                    </Button>
                }
            />
        </div>
    );
};

export default ForbiddenPage;
