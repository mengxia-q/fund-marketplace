import React, { useState, useEffect, useRef } from 'react';
import { useTranslation } from 'react-i18next';
import { Card, Input, Button, List, Avatar, Empty, Tag, message } from 'antd';
import { SendOutlined, UserOutlined, RobotOutlined, CustomerServiceOutlined } from '@ant-design/icons';
import moment from 'moment';

const { TextArea } = Input;

const ChatWindow = ({ session, messages, onSendMessage, onCloseSession }) => {
    const { t } = useTranslation();
    const [inputValue, setInputValue] = useState('');
    const messagesEndRef = useRef(null);

    const scrollToBottom = () => {
        messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
    };

    useEffect(() => {
        scrollToBottom();
    }, [messages]);

    const handleSend = () => {
        if (!inputValue.trim()) return;
        onSendMessage(inputValue);
        setInputValue('');
    };

    const handleKeyPress = (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            handleSend();
        }
    };

    if (!session) {
        return (
            <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100%', background: '#fff' }}>
                <Empty description={t('support.selectSession')} />
            </div>
        );
    }

    return (
        <div style={{ display: 'flex', flexDirection: 'column', height: '100%', background: '#fff' }}>
            {/* Header */}
            <div style={{ padding: '16px', borderBottom: '1px solid #f0f0f0', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <div>
                    <span style={{ fontSize: '16px', fontWeight: 'bold', marginRight: '8px' }}>{t('support.session')}: {session.session_id}</span>
                    <Tag color={session.status === 'HUMAN_SERVICING' ? 'green' : 'orange'}>{session.status}</Tag>
                </div>
                <Button danger onClick={() => onCloseSession(session.session_id)}>{t('support.endSession')}</Button>
            </div>

            {/* Messages */}
            <div style={{ flex: 1, overflowY: 'auto', padding: '16px', background: '#f5f5f5' }}>
                <List
                    dataSource={messages}
                    split={false}
                    renderItem={item => {
                        const isMe = item.sender_type === 'ADMIN';
                        const isAI = item.sender_type === 'AI';
                        return (
                            <List.Item style={{ justifyContent: isMe ? 'flex-end' : 'flex-start', padding: '4px 0', border: 'none' }}>
                                <div style={{ display: 'flex', flexDirection: isMe ? 'row-reverse' : 'row', maxWidth: '70%' }}>
                                    <Avatar
                                        icon={isMe ? <CustomerServiceOutlined /> : isAI ? <RobotOutlined /> : <UserOutlined />}
                                        style={{ backgroundColor: isMe ? '#1890ff' : isAI ? '#52c41a' : '#87d068', margin: isMe ? '0 0 0 8px' : '0 8px 0 0' }}
                                    />
                                    <div style={{ display: 'flex', flexDirection: 'column', alignItems: isMe ? 'flex-end' : 'flex-start' }}>
                                        <div style={{
                                            background: isMe ? '#1890ff' : '#fff',
                                            color: isMe ? '#fff' : 'rgba(0,0,0,0.85)',
                                            padding: '8px 12px',
                                            borderRadius: '8px',
                                            boxShadow: '0 1px 2px rgba(0,0,0,0.1)',
                                            wordBreak: 'break-word'
                                        }}>
                                            {item.content}
                                        </div>
                                        <span style={{ fontSize: '10px', color: '#999', marginTop: '2px' }}>
                                            {moment(item.created_at).format('HH:mm:ss')}
                                        </span>
                                    </div>
                                </div>
                            </List.Item>
                        );
                    }}
                />
                <div ref={messagesEndRef} />
            </div>

            {/* Input */}
            <div style={{ padding: '16px', borderTop: '1px solid #f0f0f0' }}>
                <div style={{ display: 'flex' }}>
                    <TextArea
                        value={inputValue}
                        onChange={e => setInputValue(e.target.value)}
                        onKeyPress={handleKeyPress}
                        placeholder={t('support.typeMessage')}
                        autoSize={{ minRows: 2, maxRows: 4 }}
                        style={{ marginRight: '16px' }}
                    />
                    <Button type="primary" icon={<SendOutlined />} onClick={handleSend} style={{ height: 'auto' }}>
                        {t('support.send')}
                    </Button>
                </div>
            </div>
        </div>
    );
};

export default ChatWindow;
