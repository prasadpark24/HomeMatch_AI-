import React, { useState, useRef, useEffect } from 'react'
import { sendChatMessage } from '../api'

const GENERIC_SUGGESTIONS = [
  'Show me 2BHK in Lawspet under 50 lakhs',
  'What loan can I get with salary 80000?',
  'Which bank gives best home loan?',
  'Is White Town a good area to invest?',
  'What documents should I check before buying?',
]

const PROPERTY_SUGGESTIONS = [
  'Is this property fairly priced?',
  'Can I afford this on my salary?',
  'What will my EMI be for this?',
  'Which bank should I approach for this?',
  'Is this a good investment?',
]

/** Render bot reply — converts **bold** and newlines into HTML */
function BotMessage({ text }) {
  const lines = text.split('\n')
  return (
    <div>
      {lines.map((line, i) => {
        const parts = line.split(/\*\*(.*?)\*\*/g)
        return (
          <span key={i}>
            {parts.map((part, j) =>
              j % 2 === 1
                ? <strong key={j}>{part}</strong>
                : <span key={j}>{part}</span>
            )}
            {i < lines.length - 1 && <br />}
          </span>
        )
      })}
    </div>
  )
}

export default function ChatWindow({ propertyId = null }) {
  const userId      = localStorage.getItem('userId')
  const suggestions = propertyId ? PROPERTY_SUGGESTIONS : GENERIC_SUGGESTIONS

  const [messages, setMessages] = useState([
    {
      from: 'bot',
      text: propertyId
        ? "Hi! 👋 I'm your property assistant. I can see the details of this listing. Ask me about affordability, EMI, loan options, price fairness, or investment potential!"
        : "Hi! 👋 I'm HomeMatch's AI assistant powered by Llama 3.2.\n\nI can help you:\n• **Find properties** — 'Show me 2BHK in Lawspet under 50 lakhs'\n• **Check affordability** — 'Can I afford this if my salary is ₹80,000?'\n• **Compare bank loans** — 'Which bank gives the best rate?'\n• **Assess investment** — 'Is White Town a good area?'\n• **Legal guidance** — 'What documents should I check?'\n\nWhat are you looking for?",
    }
  ])

  // Conversation history for multi-turn context (sent to backend)
  const [history, setHistory]   = useState([])
  const [input, setInput]       = useState('')
  const [loading, setLoading]   = useState(false)
  const bottomRef = useRef(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  async function send(text) {
    const msg = (text || input).trim()
    if (!msg) return

    // Add user message to UI immediately
    setMessages(prev => [...prev, { from: 'user', text: msg }])
    setInput('')
    setLoading(true)

    // Build history for multi-turn context (last 6 turns)
    const newHistory = [
      ...history,
      { role: 'user', content: msg }
    ].slice(-6)

    try {
      const data = await sendChatMessage(msg, userId, propertyId, history)

      const botReply = data.reply
      setMessages(prev => [...prev, { from: 'bot', text: botReply }])

      // Update history with assistant reply
      setHistory([...newHistory, { role: 'assistant', content: botReply }])

    } catch (err) {
      setMessages(prev => [...prev, {
        from: 'bot',
        text: err.message?.includes('fetch')
          ? 'Cannot reach the server. Please check if the backend is running.'
          : 'Something went wrong. Please try again.',
      }])
    } finally {
      setLoading(false)
    }
  }

  function handleKey(e) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      send()
    }
  }

  return (
    <div className="chat-container">
      {/* Model badge */}
      <div className="chat-model-badge">
        🤖 Powered by <strong>Llama 3.2</strong> (local Ollama)
        {propertyId && <span className="chat-context-label"> · 🏠 Property context active</span>}
      </div>

      <div className="chat-messages">
        {messages.map((m, i) => (
          <div
            key={i}
            className={`chat-bubble ${m.from === 'user' ? 'chat-bubble-user' : 'chat-bubble-bot'}`}
          >
            {m.from === 'bot' ? <BotMessage text={m.text} /> : m.text}
          </div>
        ))}

        {loading && (
          <div className="chat-bubble chat-bubble-bot chat-bubble-thinking">
            <span className="chat-typing-label">Llama 3.2 is thinking</span>
            <span className="chat-typing">●●●</span>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Quick-reply chips */}
      <div className="chat-suggestions">
        {suggestions.map(s => (
          <button
            key={s}
            className="suggestion-chip"
            onClick={() => send(s)}
            disabled={loading}
          >
            {s}
          </button>
        ))}
      </div>

      <div className="chat-input-row">
        <input
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={handleKey}
          placeholder={propertyId
            ? 'Ask about this property — affordability, EMI, investment...'
            : 'e.g. Show me 2BHK in Lawspet under 50 lakhs'}
          className="input"
          disabled={loading}
        />
        <button
          className="btn btn-primary"
          onClick={() => send()}
          disabled={loading || !input.trim()}
        >
          {loading ? '...' : 'Send'}
        </button>
      </div>
    </div>
  )
}
