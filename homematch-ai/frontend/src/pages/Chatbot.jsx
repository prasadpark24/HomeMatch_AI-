import React from 'react'
import ChatWindow from '../components/ChatWindow'

export default function Chatbot() {
  return (
    <main className="section">
      <div className="page-header">
        <h1>🤖 HomeMatch Assistant</h1>
        <p>Ask me anything about home loans, EMI, credit scores, or property buying in India.</p>
      </div>
      <ChatWindow />
    </main>
  )
}
