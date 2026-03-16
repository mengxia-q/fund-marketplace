import React, { useState, useRef, useEffect } from 'react'
import { NavBar, Input, Button, Toast } from 'antd-mobile'
import { useNavigate } from 'react-router-dom'
import { useAuthStore } from '@/store/auth'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'

interface Message {
    role: 'user' | 'assistant'
    content: string
}

const Chat: React.FC = () => {
    const navigate = useNavigate()
    const { token, user } = useAuthStore()
    const [messages, setMessages] = useState<Message[]>([])
    const [inputValue, setInputValue] = useState('')
    const [loading, setLoading] = useState(false)
    const [sessionId, setSessionId] = useState<string | null>(null)
    const messagesEndRef = useRef<HTMLDivElement>(null)
    const [isHumanMode, setIsHumanMode] = useState(false)
    const wsRef = useRef<WebSocket | null>(null)

    const scrollToBottom = () => {
        messagesEndRef.current?.scrollIntoView({ behavior: "smooth" })
    }

    useEffect(() => {
        scrollToBottom()
    }, [messages])

    // Fetch latest session on mount
    useEffect(() => {
        const fetchLatestSession = async () => {
            if (!user?.id) return

            try {
                const res = await fetch(`/api/v1/users/${user.id}/sessions?limit=1`, {
                    headers: { 'Authorization': `Bearer ${token}` }
                })
                if (res.ok) {
                    const sessions = await res.json()
                    if (sessions.length > 0) {
                        // Sort by updated_at desc
                        sessions.sort((a: any, b: any) => new Date(b.updated_at).getTime() - new Date(a.updated_at).getTime())
                        const latestSession = sessions[0]
                        setSessionId(latestSession.session_id)
                        await fetchHistory(latestSession.session_id)
                    }
                }
            } catch (error) {
                console.error("Failed to fetch sessions:", error)
            }
        }

        fetchLatestSession()
    }, [user?.id, token])

    const fetchHistory = async (sid: string) => {
        try {
            // Fetch AI agent history
            const aiRes = await fetch(`/api/v1/conversations/${sid}`, {
                headers: { 'Authorization': `Bearer ${token}` }
            })
            let aiMessages: { role: string; content: string; created_at?: string }[] = []
            if (aiRes.ok) {
                const history = await aiRes.json()
                aiMessages = history.map((msg: any) => ({
                    role: msg.role,
                    content: msg.content,
                    created_at: msg.created_at || ''
                }))
            }

            // Fetch human support history (via gateway proxy to avoid CORS)
            const supportRes = await fetch(`/api/support/history/user/${sid}`, {
                headers: { 'Authorization': `Bearer ${token}` }
            })
            let supportMessages: { role: string; content: string; created_at?: string }[] = []
            if (supportRes.ok) {
                const supportHistory = await supportRes.json()
                supportMessages = supportHistory.map((msg: any) => ({
                    role: msg.sender_type === 'USER' ? 'user' : 'assistant',
                    content: msg.content,
                    created_at: msg.created_at || ''
                }))
            }

            // Merge and sort by created_at if available, otherwise keep AI first then support
            const combined = [...aiMessages, ...supportMessages]
            if (combined.some(m => m.created_at)) {
                combined.sort((a, b) => (a.created_at || '').localeCompare(b.created_at || ''))
            }

            // Map to frontend format (drop created_at)
            const mappedMessages: Message[] = combined.map(msg => ({
                role: msg.role as 'user' | 'assistant',
                content: msg.content
            }))
            setMessages(mappedMessages)
        } catch (error) {
            console.error("Failed to fetch history:", error)
        }
    }

    // WebSocket connection for human support
    useEffect(() => {
        if (isHumanMode && sessionId) {
            // Close existing connection if any
            if (wsRef.current) {
                wsRef.current.close()
            }

            const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
            const host = window.location.hostname === 'localhost' ? 'localhost:8002' : `${window.location.hostname}:8002`
            const wsUrl = `${protocol}//${host}/ws/support/user/${sessionId}`

            console.log("Connecting to Support WS:", wsUrl)
            const ws = new WebSocket(wsUrl)

            ws.onopen = () => {
                console.log("Support WS Connected")
                Toast.show({ content: 'Connected to Human Agent', position: 'top' })
            }

            ws.onmessage = (event) => {
                try {
                    const data = JSON.parse(event.data)
                    if (data.type === 'SESSION_ENDED' || data.type === 'CLOSED') {
                        // Admin ended the support session
                        setMessages(prev => [...prev, {
                            role: 'assistant',
                            content: '🔄 Human support session ended. You are now connected back to the AI assistant.'
                        }])
                        setIsHumanMode(false)
                        wsRef.current = null
                        Toast.show({ content: 'Support session ended, back to AI', position: 'top' })
                        return
                    }
                    if (data.type === 'MESSAGE' && data.content) {
                        const msg: Message = { role: 'assistant', content: data.content }
                        setMessages(prev => [...prev, msg])
                    }
                } catch (e) {
                    console.error("WS Message Parse Error", e)
                }
            }

            ws.onclose = () => {
                console.log("Support WS Closed")
                // Reset human mode so user can continue chatting with AI
                setIsHumanMode(false)
                wsRef.current = null
            }

            wsRef.current = ws

            return () => {
                ws.close()
            }
        }
    }, [isHumanMode, sessionId])

    const handleSend = async () => {
        if (!inputValue.trim()) return
        if (loading && !isHumanMode) return

        const userMsg: Message = { role: 'user', content: inputValue }
        setMessages(prev => [...prev, userMsg])
        setInputValue('')

        // If in human mode, send via WebSocket
        if (isHumanMode && wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
            wsRef.current.send(JSON.stringify({
                content: userMsg.content
            }))
            return
        }

        setLoading(true)

        // Add placeholder for assistant message
        setMessages(prev => [...prev, { role: 'assistant', content: '' }])

        try {
            // Append session_id if exists
            let url = `/api/v1/chat/stream?query=${encodeURIComponent(userMsg.content)}`
            if (user?.id) {
                url += `&user_id=${user.id}`
            }
            if (sessionId) {
                url += `&session_id=${sessionId}`
            }

            const response = await fetch(url, {
                headers: {
                    'Authorization': `Bearer ${token}`,
                }
            })

            if (!response.ok) {
                throw new Error('Network response was not ok')
            }

            const reader = response.body?.getReader()
            const decoder = new TextDecoder()
            let assistantMessage = ''
            let currentEvent = ''

            if (reader) {
                let buffer = ''
                while (true) {
                    const { done, value } = await reader.read()
                    if (done) break

                    const chunk = decoder.decode(value, { stream: true })
                    buffer += chunk
                    const lines = buffer.split('\n')

                    // Keep the last line in the buffer as it might be incomplete
                    // unless the chunk ended with \n, in which case the last element is empty
                    buffer = lines.pop() || ''

                    for (const line of lines) {
                        if (line.startsWith('event: ')) {
                            currentEvent = line.slice(7).trim()
                        } else if (line.startsWith('data: ')) {
                            const dataStr = line.slice(6).trim()
                            if (!dataStr || dataStr === '[DONE]') continue

                            // Check for handoff event
                            if (currentEvent === 'handoff') {
                                console.log("Handoff Event Detected")
                                setIsHumanMode(true)
                                try {
                                    const data = JSON.parse(dataStr)
                                    if (data.session_id) setSessionId(data.session_id)
                                } catch (e) { }
                                continue
                            }

                            try {
                                const data = JSON.parse(dataStr)
                                if (data.session_id) {
                                    setSessionId(data.session_id)
                                } else if (data.delta) {
                                    assistantMessage += data.delta
                                    setMessages(prev => {
                                        const newMessages = [...prev]
                                        newMessages[newMessages.length - 1].content = assistantMessage
                                        return newMessages
                                    })
                                } else if (data.content) {
                                    assistantMessage += data.content
                                    setMessages(prev => {
                                        const newMessages = [...prev]
                                        newMessages[newMessages.length - 1].content = assistantMessage
                                        return newMessages
                                    })
                                }
                            } catch (e) {
                                console.error('Error parsing SSE data', e)
                            }
                        }
                    }
                }
            }

        } catch (error) {
            console.error('Chat error:', error)
            setMessages(prev => {
                const newMessages = [...prev]
                newMessages[newMessages.length - 1].content += '\n[Error: Failed to get response]'
                return newMessages
            })
        } finally {
            setLoading(false)
        }
    }

    return (
        <div style={{ display: 'flex', flexDirection: 'column', height: '100vh', background: 'var(--color-background)' }}>
            <NavBar onBack={() => navigate(-1)} style={{ background: 'var(--color-surface)', borderBottom: '1px solid var(--color-border)' }}>
                {isHumanMode ? 'Human Support' : 'Smart Assistant'}
            </NavBar>

            <div style={{ flex: 1, overflowY: 'auto', padding: '12px' }}>
                {messages.map((msg, index) => (
                    <div key={index} style={{
                        marginBottom: '12px',
                        display: 'flex',
                        justifyContent: msg.role === 'user' ? 'flex-end' : 'flex-start'
                    }}>
                        <div style={{
                            maxWidth: '80%',
                            padding: '10px',
                            borderRadius: '8px',
                            background: msg.role === 'user' ? 'var(--color-primary)' : 'var(--color-surface)',
                            color: msg.role === 'user' ? '#000' : 'var(--color-text-primary)',
                            whiteSpace: 'pre-wrap',
                            border: msg.role === 'assistant' ? '1px solid var(--color-border)' : 'none'
                        }}>
                            <ReactMarkdown remarkPlugins={[remarkGfm]}>
                                {msg.content}
                            </ReactMarkdown>
                        </div>
                    </div>
                ))}
                <div ref={messagesEndRef} />
            </div>

            <div style={{ padding: '12px', background: 'var(--color-surface)', display: 'flex', gap: '8px', borderTop: '1px solid var(--color-border)' }}>
                <Input
                    placeholder={isHumanMode ? "Type a message..." : "Ask about funds..."}
                    value={inputValue}
                    onChange={val => setInputValue(val)}
                    onEnterPress={handleSend}
                    style={{
                        flex: 1,
                        '--color': 'var(--color-text-primary)',
                        '--placeholder-color': 'var(--color-text-secondary)',
                        background: 'var(--color-background)',
                        padding: '8px',
                        borderRadius: '4px'
                    }}
                />
                <Button color="primary" onClick={handleSend} loading={loading && !isHumanMode}>
                    Send
                </Button>
            </div>
        </div>
    )
}

export default Chat
