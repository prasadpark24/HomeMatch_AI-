import React, { useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { signup } from '../api'

export default function Signup() {
  const navigate = useNavigate()
  const [form, setForm]     = useState({ name: '', email: '', password: '', role: 'buyer', salary: '', credit_score: '700' })
  const [error, setError]   = useState('')
  const [loading, setLoading] = useState(false)

  async function handleSubmit(e) {
    e.preventDefault()
    setLoading(true)
    setError('')
    try {
      const data = await signup({
        ...form,
        salary:       parseFloat(form.salary || 0),
        credit_score: parseInt(form.credit_score || 700),
      })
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
        <h2>Create Account</h2>
        <p>Join HomeMatch AI — find your dream home, broker-free.</p>

        <form onSubmit={handleSubmit}>
          <label>Full Name</label>
          <input className="input" required value={form.name}
            onChange={e => setForm({ ...form, name: e.target.value })} placeholder="Rahul Sharma" />

          <label>Email</label>
          <input className="input" type="email" required value={form.email}
            onChange={e => setForm({ ...form, email: e.target.value })} placeholder="you@example.com" />

          <label>Password</label>
          <input className="input" type="password" required value={form.password}
            onChange={e => setForm({ ...form, password: e.target.value })} placeholder="Min 8 characters" />

          <label>I am a</label>
          <select className="input" value={form.role} onChange={e => setForm({ ...form, role: e.target.value })}>
            <option value="buyer">Buyer</option>
            <option value="seller">Seller</option>
          </select>

          <label>Monthly Salary (₹) — for loan eligibility</label>
          <input className="input" type="number" value={form.salary}
            onChange={e => setForm({ ...form, salary: e.target.value })} placeholder="e.g. 80000" />

          <label>Credit Score</label>
          <input className="input" type="number" value={form.credit_score}
            onChange={e => setForm({ ...form, credit_score: e.target.value })} placeholder="300–900" />

          {error && <p className="error-text">{error}</p>}

          <button className="btn btn-primary" type="submit" disabled={loading} style={{ width: '100%', marginTop: '1rem' }}>
            {loading ? 'Creating account...' : 'Create Account'}
          </button>
        </form>

        <p style={{ marginTop: '1rem', textAlign: 'center' }}>
          Already have an account? <Link to="/login">Login</Link>
        </p>
      </div>
    </main>
  )
}
