import React from 'react';
import { useTranslation } from 'react-i18next';
import { List, Avatar, Badge, Tabs, Button, Tag } from 'antd';
import { UserOutlined, ClockCircleOutlined } from '@ant-design/icons';
import moment from 'moment';

const { TabPane } = Tabs;

const SessionList = ({ queue, activeSessions, history, onSelectSession, currentSessionId, onAccept }) => {
    const { t } = useTranslation();

    const renderItem = (item, type) => (
        <List.Item
            className={`session-item ${currentSessionId === item.session_id ? 'active' : ''}`}
            onClick={() => onSelectSession(item)}
            style={{ cursor: 'pointer', padding: '12px', background: currentSessionId === item.session_id ? '#e6f7ff' : 'transparent' }}
            actions={type === 'queue' ? [<Button type="link" size="small" onClick={(e) => { e.stopPropagation(); onAccept(item.session_id); }}>{t('support.accept')}</Button>] : []}
        >
            <List.Item.Meta
                avatar={<Avatar icon={<UserOutlined />} />}
                title={
                    <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                        <span>{item.user_id}</span>
                        <span style={{ fontSize: '12px', color: '#999' }}>
                            {moment(item.updated_at).format('HH:mm')}
                        </span>
                    </div>
                }
                description={
                    <div>
                        <Tag color={item.status === 'QUEUED_FOR_HUMAN' ? 'orange' : item.status === 'HUMAN_SERVICING' ? 'green' : 'default'}>
                            {item.status}
                        </Tag>
                    </div>
                }
            />
        </List.Item>
    );

    return (
        <div style={{ height: '100%', borderRight: '1px solid #f0f0f0', display: 'flex', flexDirection: 'column' }}>
            <Tabs defaultActiveKey="1" centered>
                <TabPane tab={<Badge count={queue.length} offset={[10, 0]}>{t('support.queue')}</Badge>} key="1">
                    <List
                        itemLayout="horizontal"
                        dataSource={queue}
                        renderItem={item => renderItem(item, 'queue')}
                        style={{ overflowY: 'auto', height: 'calc(100vh - 160px)' }}
                    />
                </TabPane>
                <TabPane tab={t('support.active')} key="2">
                    <List
                        itemLayout="horizontal"
                        dataSource={activeSessions}
                        renderItem={item => renderItem(item, 'active')}
                        style={{ overflowY: 'auto', height: 'calc(100vh - 160px)' }}
                    />
                </TabPane>
                <TabPane tab={t('support.history')} key="3">
                    <List
                        itemLayout="horizontal"
                        dataSource={history}
                        renderItem={item => renderItem(item, 'history')}
                        style={{ overflowY: 'auto', height: 'calc(100vh - 160px)' }}
                    />
                </TabPane>
            </Tabs>
        </div>
    );
};

export default SessionList;
