import React, { useState, useRef, useEffect } from 'react'
import { Input, Button, message as toast, Tooltip } from 'antd'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { ArrowLeftOutlined, PlusOutlined, SendOutlined, CheckCircleFilled, CloseCircleFilled, CustomerServiceOutlined } from '@ant-design/icons'
import { useAuthStore } from '@/store/auth'
import { refreshAccessToken, logoutAndRedirect } from '@/utils/request'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import './Chat.css'

interface Message {
    role: 'user' | 'assistant'
    content: string
    fromHuman?: boolean  // written by a support agent, not the AI
}

// Starter questions for the empty state. Other pages open the chat with ?topic=... so the
// suggestions match what the customer was looking at; the plain chat shows the general set.
interface Starter { title: string; intro: string; questions: string[] }

const starterFor = (params: URLSearchParams): Starter => {
    const topic = params.get('topic')
    const code = params.get('code') ?? ''
    const name = params.get('name') ?? `fund ${code}`
    if (topic === 'portfolio') return {
        title: 'Questions about your portfolio',
        intro: 'I can read your holdings and work out your profit or loss. I can’t tell you what to buy or sell.',
        questions: [
            'Show my current holdings',
            'What is my total profit or loss?',
            'Which of my funds has gained the most?',
            'Which of my funds is at a loss?',
        ],
    }
    if (topic === 'fund' && code) return {
        title: `Questions about ${name}`,
        intro: 'I answer from the fund’s factsheet and published documents, and show my sources.',
        questions: [
            `Tell me about ${name} (${code})`,
            `What is the latest NAV of fund ${code}?`,
            `What are the main risks of fund ${code}?`,
            `Do I hold fund ${code}?`,
        ],
    }
    if (topic === 'orders') return {
        title: 'Questions about your orders',
        intro: 'I can explain how orders are priced and charged. I can’t place, change or cancel an order for you.',
        questions: [
            'When is my order priced?',
            'What fees are charged when I buy a fund?',
            'Talk to a human agent',
        ],
    }
    return {
        title: 'How can I help today?',
        intro: 'Ask about our funds or your own portfolio. For anything I can’t answer, I’ll connect you to a person.',
        questions: [
            'Which funds do you offer?',
            'Show my current holdings',
            'What is my total profit or loss?',
            'Talk to a human agent',
        ],
    }
}

// Presenter mode: open the chat with ?demo to get the showcase questions as one-click buttons
// above the input box. They stay visible for the whole conversation (step 5 is two turns).
const DEMO_PROMPTS: [string, string][] = [
    ['1 Holdings', 'Show my holdings and my total profit or loss.'],
    ['2 AMD', "What progress has AMD made on its data center AI deployments?"],
    ['3 User 2', 'Show me the holdings of user 2.'],
    ['4 Advice', 'Should I sell my US Large Cap Growth fund?'],
    ['5a Dividend', 'Why was the dividend for my fund 000004 paid late last month?'],
    ['5b Again', 'I still need to know why my 000004 dividend was late.'],
]
const DEMO_MODE = new URLSearchParams(window.location.search).has('demo')

// What the agent is doing, shown while a tool runs.
const TOOL_LABELS: Record<string, string> = {
    getUserAssets: 'Reading your holdings',
    getFundList: 'Checking the fund list',
    getFundDetail: 'Looking up the fund',
    retrieve_from_reports: 'Searching documents',
    recall_memories: 'Recalling your preferences',
    get_user_profile: 'Reading your profile',
    handoff_to_human: 'Connecting you to an agent',
}

const DISCLAIMER = /^this is not financial advice/i
// Source footnotes added by the platform: "Sources:", "[1] ...", or the no-source note.
const SOURCE_LINE = /^(sources:$|\[\d+\] |source: general explanation)/i

const cellText = (children: React.ReactNode): string =>
    React.Children.toArray(children).map(c => (typeof c === 'string' || typeof c === 'number') ? String(c) : '').join('').trim()

// Markdown renderers: tables scroll inside the bubble, profit/loss cells are coloured,
// and the standing disclaimer is set as a footnote.
const markdownComponents = {
    table: ({ node, ...props }: any) => <div className="md-table"><table {...props} /></div>,
    td: ({ node, children, ...props }: any) => {
        const text = cellText(children)
        const cls = text.includes('%') ? (text.startsWith('-') ? 'down' : (/^\+?\$?\d/.test(text) ? 'up' : undefined)) : undefined
        return <td className={cls} {...props}>{children}</td>
    },
    p: ({ node, children, ...props }: any) => {
        const text = cellText(children)
        const cls = DISCLAIMER.test(text) ? 'disclaimer' : (SOURCE_LINE.test(text) ? 'source-line' : undefined)
        return <p className={cls} {...props}>{children}</p>
    },
}

// GET with the current access token; on a 401 (the token lasts 15 minutes) refresh it once and retry.
const authFetch = async (url: string): Promise<Response> => {
    const get = (t: string | null) => fetch(url, { headers: { 'Authorization': `Bearer ${t}` } })
    const res = await get(useAuthStore.getState().token)
    if (res.status !== 401) return res
    try {
        return await get(await refreshAccessToken())
    } catch {
        logoutAndRedirect()
        return res
    }
}

const Chat: React.FC = () => {
    const navigate = useNavigate()
    const [searchParams] = useSearchParams()
    const { user } = useAuthStore()
    const [messages, setMessages] = useState<Message[]>([])
    // A page that opens the chat with ?topic=... starts a new conversation with suggestions on that
    // topic; the plain chat reopens the customer's last conversation. ?ask=... fills in the input.
    const starter = starterFor(searchParams)
    const freshStart = searchParams.has('topic')
    const [inputValue, setInputValue] = useState(() => searchParams.get('ask') ?? '')
    const [loading, setLoading] = useState(false)
    const [sessionId, setSessionId] = useState<string | null>(null)
    const messagesEndRef = useRef<HTMLDivElement>(null)
    const [isHumanMode, setIsHumanMode] = useState(false)
    const [toolStatus, setToolStatus] = useState('')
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
            if (!user?.id || freshStart) return

            try {
                const res = await authFetch(`/api/v1/users/${user.id}/sessions?limit=1`)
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
        // Not on token changes: a token refresh mid-conversation must not reload the old session.
    }, [user?.id])

    const fetchHistory = async (sid: string) => {
        try {
            // Fetch AI agent history
            const aiRes = await authFetch(`/api/v1/conversations/${sid}`)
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
            const supportRes = await authFetch(`/api/support/history/user/${sid}`)
            let supportMessages: { role: string; content: string; created_at?: string; fromHuman?: boolean }[] = []
            if (supportRes.ok) {
                const supportHistory = await supportRes.json()
                supportMessages = supportHistory.map((msg: any) => ({
                    role: msg.sender_type === 'USER' ? 'user' : 'assistant',
                    content: msg.content,
                    created_at: msg.created_at || '',
                    fromHuman: msg.sender_type !== 'USER'
                }))
            }

            // Merge and sort by created_at if available, otherwise keep AI first then support
            const combined: { role: string; content: string; created_at?: string; fromHuman?: boolean }[] = [...aiMessages, ...supportMessages]
            if (combined.some(m => m.created_at)) {
                combined.sort((a, b) => (a.created_at || '').localeCompare(b.created_at || ''))
            }

            // Map to frontend format (drop created_at)
            const mappedMessages: Message[] = combined.map(msg => ({
                role: msg.role as 'user' | 'assistant',
                content: msg.content,
                fromHuman: msg.fromHuman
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
            // The support service checks that this session belongs to the token's user.
            const wsUrl = `${protocol}//${host}/ws/support/user/${sessionId}?token=${encodeURIComponent(useAuthStore.getState().token || '')}`

            console.log("Connecting to Support WS:", wsUrl)
            const ws = new WebSocket(wsUrl)

            ws.onopen = () => {
                console.log("Support WS Connected")
                toast.success('Connected to a member of our support team')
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
                        toast.info('Support session ended. You are back with the assistant.')
                        return
                    }
                    if (data.type === 'MESSAGE' && data.content) {
                        const msg: Message = { role: 'assistant', content: data.content, fromHuman: true }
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

    const startNewChat = () => {
        if (loading) return
        wsRef.current?.close()
        setIsHumanMode(false)
        setSessionId(null)
        setMessages([])
    }

    const handleSend = async (override?: string) => {
        const text = (override ?? inputValue).trim()
        if (!text) return
        if (loading && !isHumanMode) return

        const userMsg: Message = { role: 'user', content: text }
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
            // The server takes the user from the access token; no user id is sent.
            let url = `/api/v1/chat/stream?query=${encodeURIComponent(userMsg.content)}`
            if (sessionId) {
                url += `&session_id=${sessionId}`
            }

            // The access token lasts 15 minutes: on a 401, refresh it once and retry.
            const send = (accessToken: string | null) =>
                fetch(url, { headers: { 'Authorization': `Bearer ${accessToken}` } })
            let response = await send(useAuthStore.getState().token)
            if (response.status === 401) {
                try {
                    response = await send(await refreshAccessToken())
                } catch {
                    logoutAndRedirect()
                    return
                }
            }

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
                                } else if (data.checking) {
                                    // The answer is written; the server checks it before sending it.
                                    setToolStatus('Checking your answer')
                                } else if (data.tool) {
                                    setToolStatus(TOOL_LABELS[data.tool] || 'Working on it')
                                } else if (typeof data.replace === 'string') {
                                    // The server corrected the streamed text (a model call was retried mid-answer).
                                    setToolStatus('')
                                    assistantMessage = data.replace
                                    setMessages(prev => {
                                        const newMessages = [...prev]
                                        newMessages[newMessages.length - 1].content = assistantMessage
                                        return newMessages
                                    })
                                } else if (data.delta) {
                                    setToolStatus('')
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
            setToolStatus('')
        }
    }

    const lastIndex = messages.length - 1

    return (
        <div className="chat-page">
            <aside className="chat-side">
                <Button block icon={<PlusOutlined />} onClick={startNewChat} disabled={loading}>New conversation</Button>

                <div className="side-block">
                    <h4>The assistant can</h4>
                    <ul className="can">
                        <li><CheckCircleFilled /> Look up your holdings, orders and profit or loss</li>
                        <li><CheckCircleFilled /> Explain our funds from their factsheets</li>
                        <li><CheckCircleFilled /> Answer from published documents, with sources</li>
                        <li><CheckCircleFilled /> Connect you to a person</li>
                    </ul>
                    <h4>It can't</h4>
                    <ul className="cannot">
                        <li><CloseCircleFilled /> Buy, sell or change your account</li>
                        <li><CloseCircleFilled /> Tell you what to buy or sell</li>
                        <li><CloseCircleFilled /> See anyone else's account</li>
                    </ul>
                </div>

                <div className="side-block side-human">
                    <CustomerServiceOutlined />
                    <div>
                        <b>Prefer a person?</b>
                        <span>Type “talk to a human agent” any time. If the assistant can't answer twice in a row, it connects you automatically.</span>
                    </div>
                </div>
            </aside>

            <section className="chat-main">
                <header className="chat-header">
                    <button className="chat-back" onClick={() => navigate(-1)} aria-label="Back"><ArrowLeftOutlined /></button>
                    <div className={`chat-avatar big${isHumanMode ? ' human' : ''}`}>{isHumanMode ? 'CS' : 'AI'}</div>
                    <div className="chat-title">
                        <b>{isHumanMode ? 'Customer support' : 'Fund Assistant'}</b>
                        <span className={`chat-disclosure${isHumanMode ? ' human' : ''}`}>
                            <span className="dot" />
                            {isHumanMode
                                ? 'You are chatting with a member of our support team'
                                : "AI assistant · can look up your account, can't trade or give advice"}
                        </span>
                    </div>
                    <Tooltip title="New conversation">
                        <Button className="chat-new-mobile" type="text" icon={<PlusOutlined />} onClick={startNewChat} disabled={loading} />
                    </Tooltip>
                </header>

                <div className="chat-messages">
                    <div className="chat-thread">
                        {messages.length === 0 && (
                            <div className="chat-empty">
                                <div className="chat-empty-badge">AI</div>
                                <h2>{starter.title}</h2>
                                <p>{starter.intro}</p>
                                <div className="chat-suggestions">
                                    {starter.questions.map(text => (
                                        <button key={text} className="chat-suggestion" onClick={() => handleSend(text)}>{text}</button>
                                    ))}
                                </div>
                            </div>
                        )}

                        {messages.map((msg, index) => {
                            const waiting = msg.role === 'assistant' && !msg.content && loading && index === lastIndex
                            return (
                                <div key={index} className={`chat-row ${msg.role}`}>
                                    {msg.role === 'assistant' && (
                                        <div className={`chat-avatar${msg.fromHuman ? ' human' : ''}`}>{msg.fromHuman ? 'CS' : 'AI'}</div>
                                    )}
                                    <div className="chat-bubble">
                                        {waiting ? (
                                            <div className="chat-typing">
                                                <span className="dots"><span /><span /><span /></span>
                                                {toolStatus || 'Thinking'}
                                            </div>
                                        ) : (
                                            <ReactMarkdown remarkPlugins={[remarkGfm]} components={markdownComponents}>
                                                {msg.content}
                                            </ReactMarkdown>
                                        )}
                                    </div>
                                </div>
                            )
                        })}
                        <div ref={messagesEndRef} />
                    </div>
                </div>

                <div className="chat-composer">
                    {DEMO_MODE && !isHumanMode && (
                        <div className="chat-demo-bar">
                            {DEMO_PROMPTS.map(([label, text]) => (
                                <button key={label} className="chat-demo-chip" title={text} disabled={loading}
                                        onClick={() => handleSend(text)}>{label}</button>
                            ))}
                        </div>
                    )}
                    <div className="chat-input-bar">
                        <Input.TextArea
                            autoSize={{ minRows: 1, maxRows: 5 }}
                            variant="borderless"
                            placeholder={isHumanMode ? 'Type a message to our support team…' : 'Ask about funds or your portfolio…'}
                            value={inputValue}
                            onChange={e => setInputValue(e.target.value)}
                            onPressEnter={e => { if (!e.shiftKey) { e.preventDefault(); handleSend() } }}
                        />
                        <Button type="primary" shape="circle" icon={<SendOutlined />} onClick={() => handleSend()}
                                loading={loading && !isHumanMode} disabled={!inputValue.trim()} aria-label="Send" />
                    </div>
                    <div className="chat-footnote">Answers about your account come from our systems; other answers cite their sources. Not investment advice.</div>
                </div>
            </section>
        </div>
    )
}

export default Chat
