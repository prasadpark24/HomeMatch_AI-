import React, { useState } from 'react'
import { checkLoanEligibility, checkAffordability } from '../api'

export default function FinanceForm() {
  const [form, setForm] = useState({
    salary: '', savings: '', existing_emi: '', credit_score: '700',
    down_payment: '', monthly_expenses: '', proposed_emi: '',
  })
  const [loanResult, setLoanResult]         = useState(null)
  const [affordResult, setAffordResult]     = useState(null)
  const [loading, setLoading]               = useState(false)
  const [error, setError]                   = useState('')

  function handle(e) {
    setForm({ ...form, [e.target.name]: e.target.value })
  }

  async function handleSubmit(e) {
    e.preventDefault()
    setLoading(true)
    setError('')
    try {
      const [loan, afford] = await Promise.all([
        checkLoanEligibility({
          salary:        parseFloat(form.salary),
          existing_emi:  parseFloat(form.existing_emi || 0),
          credit_score:  parseInt(form.credit_score),
          down_payment:  parseFloat(form.down_payment || 0),
        }),
        checkAffordability({
          salary:            parseFloat(form.salary),
          savings:           parseFloat(form.savings || 0),
          monthly_expenses:  parseFloat(form.monthly_expenses || 0),
          proposed_emi:      parseFloat(form.proposed_emi || 0),
        }),
      ])
      setLoanResult(loan)
      setAffordResult(afford)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  const verdictColor = { Safe: '#16a34a', Risky: '#d97706', 'Not Recommended': '#dc2626' }

  return (
    <div>
      <form className="finance-form" onSubmit={handleSubmit}>
        <div className="form-grid">
          <div>
            <label>Monthly Salary (₹) *</label>
            <input name="salary" type="number" value={form.salary} onChange={handle} required className="input" placeholder="e.g. 80000" />
          </div>
          <div>
            <label>Savings (₹)</label>
            <input name="savings" type="number" value={form.savings} onChange={handle} className="input" placeholder="e.g. 500000" />
          </div>
          <div>
            <label>Existing Monthly EMI (₹)</label>
            <input name="existing_emi" type="number" value={form.existing_emi} onChange={handle} className="input" placeholder="e.g. 5000" />
          </div>
          <div>
            <label>Credit Score</label>
            <input name="credit_score" type="number" value={form.credit_score} onChange={handle} className="input" placeholder="300–900" />
          </div>
          <div>
            <label>Down Payment (₹)</label>
            <input name="down_payment" type="number" value={form.down_payment} onChange={handle} className="input" placeholder="e.g. 1000000" />
          </div>
          <div>
            <label>Monthly Expenses (₹)</label>
            <input name="monthly_expenses" type="number" value={form.monthly_expenses} onChange={handle} className="input" placeholder="e.g. 30000" />
          </div>
          <div>
            <label>Proposed EMI (₹)</label>
            <input name="proposed_emi" type="number" value={form.proposed_emi} onChange={handle} className="input" placeholder="e.g. 25000" />
          </div>
        </div>
        {error && <p className="error-text">{error}</p>}
        <button className="btn btn-primary" type="submit" disabled={loading}>
          {loading ? 'Calculating...' : 'Check Eligibility & Affordability'}
        </button>
      </form>

      {loanResult && (
        <div className="result-card">
          <h3>Loan Eligibility</h3>
          <div className="result-grid">
            <div className="result-item">
              <span>Max Loan</span>
              <strong>₹{loanResult.max_loan_amount.toLocaleString('en-IN')}</strong>
            </div>
            <div className="result-item">
              <span>Est. EMI</span>
              <strong>₹{loanResult.estimated_emi.toLocaleString('en-IN')}/mo</strong>
            </div>
            <div className="result-item">
              <span>Approval Chance</span>
              <strong style={{ color: loanResult.approval_chance === 'High' ? '#16a34a' : loanResult.approval_chance === 'Medium' ? '#d97706' : '#dc2626' }}>
                {loanResult.approval_chance}
              </strong>
            </div>
          </div>
          <p className="explanation">{loanResult.explanation}</p>
        </div>
      )}

      {affordResult && (
        <div className="result-card">
          <h3>Affordability Check</h3>
          <div className="verdict" style={{ color: verdictColor[affordResult.verdict] }}>
            {affordResult.verdict}
          </div>
          <div className="result-grid">
            <div className="result-item">
              <span>EMI to Income Ratio</span>
              <strong>{(affordResult.emi_to_income_ratio * 100).toFixed(1)}%</strong>
            </div>
            <div className="result-item">
              <span>Disposable Income</span>
              <strong>₹{affordResult.disposable_income.toLocaleString('en-IN')}/mo</strong>
            </div>
          </div>
          <p className="explanation">{affordResult.explanation}</p>
        </div>
      )}
    </div>
  )
}
