import React, { useState, useEffect, useRef } from 'react';
import { useTranslation } from 'react-i18next';
import { Layout, message } from 'antd';
import SessionList from './SessionList';
import ChatWindow from './ChatWindow';
import { getQueue, getActiveSessions, getHistory, acceptSession, closeSession } from '@/api/support';
import { useSelector } from 'react-redux';

const { Sider, Content } = Layout;

const CustomerSupportPage = () => {
    const { t } = useTranslation();
    const [queue, setQueue] = useState([]);
    const [activeSessions, setActiveSessions] = useState([]); // In real app, fetch from API
    const [history, setHistory] = useState([]);
    const [currentSession, setCurrentSession] = useState(null);
    const [messages, setMessages] = useState([]);
    const [ws, setWs] = useState(null);
    const { accessToken: token } = useSelector(state => state.auth); // Fix: use accessToken
    const [connectionStatus, setConnectionStatus] = useState('disconnected'); // 'connecting', 'connected', 'disconnected'

    // Fetch Queue periodically
    useEffect(() => {
        const fetchQueue = async () => {
            try {
                const data = await getQueue();
                setQueue(data);
            } catch (error) {
                console.error("Failed to fetch queue", error);
            }
        };

        const fetchActive = async () => {
            try {
                const data = await getActiveSessions();
                setActiveSessions(data);
            } catch (error) {
                console.error("Failed to fetch active sessions", error);
            }
        };

        fetchQueue();
        fetchActive();
        const interval = setInterval(() => {
            fetchQueue();
            fetchActive();
        }, 5000);
        return () => clearInterval(interval);
    }, []);

    // WebSocket Connection
    useEffect(() => {
        if (!token) {
            console.log("No token available for WS");
            return;
        }

        // Use Service port 8002 directly (Bypassing Gateway due to 500 error)
        const wsUrl = `ws://${window.location.hostname}:8002/ws/support/admin?token=${token}`;
        console.log('Connecting to WS:', wsUrl);
        setConnectionStatus('connecting');
        const websocket = new WebSocket(wsUrl);

        websocket.onopen = () => {
            console.log('Connected to Support WS');
            setWs(websocket);
            setConnectionStatus('connected');
            message.success(t('support.connected'));
        };

        websocket.onmessage = (event) => {
            try {
                const data = JSON.parse(event.data);
                handleWsMessage(data);
            } catch (e) {
                console.error("WS Parse Error", e);
            }
        };

        websocket.onclose = (event) => {
            console.log('Disconnected from Support WS', event.code, event.reason);
            setWs(null);
            setConnectionStatus('disconnected');
            if (event.code !== 1000 && event.code !== 1005) {
                message.warning(`${t('support.disconnected')} (Code: ${event.code})`);
            }
        };

        return () => {
            websocket.close(1000, "Component unmounted");
        };
    }, [token]);

    const handleWsMessage = (data) => {
        if (data.type === 'MESSAGE') {
            // If message belongs to current session, append it
            setMessages(prev => {
                // Check if message already exists (simple check)
                // In real app, use IDs
                return [...prev, {
                    sender_type: data.sender === 'agent' ? 'ADMIN' : 'USER',
                    content: data.content,
                    created_at: new Date().toISOString()
                }];
            });
        } else if (data.type === 'NEW_SESSION') {
            message.info(`${t('support.newCustomerWaiting')}: ${data.session_id}`);
            // Refresh queue immediately
            getQueue().then(setQueue);
        }
    };

    const handleSelectSession = async (session) => {
        console.log('Selected session:', session);
        setCurrentSession(session);
        try {
            const historyData = await getHistory(session.session_id);
            console.log('History loaded:', historyData);
            setMessages(historyData);

            // Subscribe to this session via WS
            if (ws && ws.readyState === WebSocket.OPEN) {
                ws.send(JSON.stringify({
                    type: 'SUBSCRIBE',
                    session_id: session.session_id
                }));
            }
        } catch (error) {
            message.error(t('support.failedToLoadHistory'));
        }
    };

    const handleAcceptSession = async (sessionId) => {
        try {
            await acceptSession(sessionId);
            message.success(t('support.sessionAccepted'));
            // Move from queue to active (optimistic update or wait for refresh)
            const session = queue.find(s => s.session_id === sessionId);
            if (session) {
                setQueue(prev => prev.filter(s => s.session_id !== sessionId));
                const updatedSession = { ...session, status: 'HUMAN_SERVICING' };
                setActiveSessions(prev => [...prev, updatedSession]);
                handleSelectSession(updatedSession);
            }
        } catch (error) {
            message.error(t('support.failedToAccept'));
        }
    };

    const handleCloseSession = async (sessionId) => {
        try {
            await closeSession(sessionId);
            message.success(t('support.sessionClosed'));
            // Move to history
            const session = activeSessions.find(s => s.session_id === sessionId);
            if (session) {
                setActiveSessions(prev => prev.filter(s => s.session_id !== sessionId));
                setHistory(prev => [...prev, { ...session, status: 'CLOSED' }]);
                setCurrentSession(null);
                setMessages([]);
            }
        } catch (error) {
            message.error(t('support.failedToClose'));
        }
    };

    const handleSendMessage = (content) => {
        if (!currentSession) return;
        if (!ws || ws.readyState !== WebSocket.OPEN) {
            message.error(t('support.chatConnectionLost'));
            return;
        }

        // Send via WS
        ws.send(JSON.stringify({
            type: 'MESSAGE',
            session_id: currentSession.session_id,
            content: content
        }));

        // Optimistic append (optional, as WS will echo back usually, but here we echo in backend)
        // But our backend echoes to USER, not back to sender ADMIN in the 'MESSAGE' type logic for admin WS?
        // Let's check backend logic: 
        // Admin WS: receives 'MESSAGE' -> saves to DB -> sends to User. 
        // It does NOT echo back to the sender Admin. So we must append locally.
        setMessages(prev => [...prev, {
            sender_type: 'ADMIN',
            content: content,
            created_at: new Date().toISOString()
        }]);
    };

    return (
        <Layout style={{ height: 'calc(100vh - 64px - 48px)', background: '#fff' }}>
            <div style={{ position: 'absolute', top: 0, right: 20, zIndex: 1000, padding: '5px 10px', background: connectionStatus === 'connected' ? '#e6f7ff' : '#fff1f0', border: '1px solid #d9d9d9', borderRadius: '0 0 4px 4px' }}>
                {t('support.status')}: <span style={{ color: connectionStatus === 'connected' ? '#52c41a' : '#f5222d', fontWeight: 'bold' }}>{connectionStatus === 'connected' ? t('support.connected') : t('support.disconnected')}</span>
            </div>
            <Sider width={300} theme="light">
                <SessionList
                    queue={queue}
                    activeSessions={activeSessions}
                    history={history}
                    onSelectSession={handleSelectSession}
                    currentSessionId={currentSession?.session_id}
                    onAccept={handleAcceptSession}
                />
            </Sider>
            <Content>
                <ChatWindow
                    session={currentSession}
                    messages={messages}
                    onSendMessage={handleSendMessage}
                    onCloseSession={handleCloseSession}
                />
            </Content>
        </Layout>
    );
};

export default CustomerSupportPage;
