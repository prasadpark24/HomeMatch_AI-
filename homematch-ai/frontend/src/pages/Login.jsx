import React, { useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { login } from '../api'

export default function Login() {
  const navigate = useNavigate()
  const [form, setForm]     = useState({ email: '', password: '' })
  const [error, setError]   = useState('')
  const [loading, setLoading] = useState(false)

  async function handleSubmit(e) {
    e.preventDefault()
    setLoading(true)
    setError('')
    try {
      const data = await login(form.email, form.password)
      localStorage.setItem('token', data.access_token)
      localStorage.setItem('userId', data.user_id)
      localStorage.setItem('userName', data.name)
      localStorage.setItem('userRole', data.role)
      navigate('/')
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="auth-page">
      <div className="auth-card">
        <h2>Welcome Back</h2>
        <p>Login to access your HomeMatch account</p>

        <form onSubmit={handleSubmit}>
          <label>Email</label>
          <input className="input" type="email" required
            value={form.email} onChange={e => setForm({ ...form, email: e.target.value })}
            placeholder="rahul@example.com" />

          <label>Password</label>
          <input className="input" type="password" required
            value={form.password} onChange={e => setForm({ ...form, password: e.target.value })}
            placeholder="••••••••" />

          {error && <p className="error-text">{error}</p>}

          <button className="btn btn-primary" type="submit" disabled={loading} style={{ width: '100%', marginTop: '1rem' }}>
            {loading ? 'Logging in...' : 'Login'}
          </button>
        </form>

        <p style={{ marginTop: '1rem', textAlign: 'center' }}>
          Don't have an account? <Link to="/signup">Sign up</Link>
        </p>

        <div className="demo-creds">
          <p><strong>Demo credentials:</strong></p>
          <p>Buyer: rahul@example.com / password123</p>
          <p>Seller: priya@example.com / password123</p>
        </div>
      </div>
    </main>
  )
}
