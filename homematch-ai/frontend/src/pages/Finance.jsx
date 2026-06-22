import React from 'react'
import FinanceForm from '../components/FinanceForm'

export default function Finance() {
  return (
    <main className="section">
      <div className="page-header">
        <h1>Finance Calculator</h1>
        <p>Check your loan eligibility, affordability, and estimated EMI — all in one place.</p>
      </div>

      <div className="info-cards">
        <div className="info-card">
          <h4>📏 Rule of Thumb</h4>
          <p>Keep your EMI under 35% of monthly income for a comfortable financial life.</p>
        </div>
        <div className="info-card">
          <h4>🏦 How Banks Calculate</h4>
          <p>Banks typically lend up to 60× your monthly salary, adjusted for existing EMIs and credit score.</p>
        </div>
        <div className="info-card">
          <h4>💳 Credit Score Matters</h4>
          <p>Score above 750 → best rates. 650–750 → moderate. Below 650 → limited options.</p>
        </div>
      </div>

      <FinanceForm />
    </main>
  )
}
