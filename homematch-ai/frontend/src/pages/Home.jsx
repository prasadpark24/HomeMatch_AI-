import React, { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import PropertyCard from '../components/PropertyCard'
import { getRecommendations } from '../api'

export default function Home() {
  const navigate = useNavigate()
  const [search, setSearch] = useState({ location: '', budget_max_lakhs: '', bedrooms: '' })
  const [featured, setFeatured] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    getRecommendations({ budget_max: 20000000 })
      .then(data => setFeatured(data.slice(0, 3)))
      .catch(() => setFeatured([]))
      .finally(() => setLoading(false))
  }, [])

  function handleSearch(e) {
    e.preventDefault()
    const params = new URLSearchParams()
    if (search.location)          params.set('location', search.location)
    if (search.budget_max_lakhs)  params.set('budget_max_lakhs', search.budget_max_lakhs)
    if (search.bedrooms)          params.set('bedrooms', search.bedrooms)
    navigate(`/search?${params.toString()}`)
  }

  return (
    <main>
      {/* Hero Section */}
      <section className="hero">
        <div className="hero-content">
          <h1>Find Your Dream Home</h1>
          <p>AI-powered property search. No brokers. No hidden fees.</p>

          <form className="hero-search" onSubmit={handleSearch}>
            <input
              className="input"
              placeholder="Location (e.g. Mumbai)"
              value={search.location}
              onChange={e => setSearch({ ...search, location: e.target.value })}
            />
            <input
              className="input"
              type="number"
              placeholder="Budget (Lakhs ₹)  e.g. 50"
              value={search.budget_max_lakhs}
              onChange={e => setSearch({ ...search, budget_max_lakhs: e.target.value })}
              min="1"
            />
            <select
              className="input"
              value={search.bedrooms}
              onChange={e => setSearch({ ...search, bedrooms: e.target.value })}
            >
              <option value="">BHK</option>
              <option value="1">1 BHK</option>
              <option value="2">2 BHK</option>
              <option value="3">3 BHK</option>
              <option value="4">4+ BHK</option>
            </select>
            <button className="btn btn-primary" type="submit">Search</button>
          </form>
        </div>
      </section>

      {/* Feature Pills */}
      <section className="features-strip">
        <div className="feature-pill">🤖 AI Recommendations</div>
        <div className="feature-pill">💰 Loan Eligibility Check</div>
        <div className="feature-pill">📊 Price Prediction</div>
        <div className="feature-pill">🚫 Zero Brokerage</div>
        <div className="feature-pill">💬 Smart Assistant</div>
      </section>

      {/* Featured Properties */}
      <section className="section">
        <h2 className="section-title">Featured Properties</h2>
        {loading && <p className="loading-text">Loading properties...</p>}
        <div className="property-grid">
          {featured.map(p => <PropertyCard key={p.id} property={p} />)}
        </div>
        <div style={{ textAlign: 'center', marginTop: '2rem' }}>
          <button className="btn btn-outline" onClick={() => navigate('/search')}>
            View All Properties →
          </button>
        </div>
      </section>

      {/* CTA Section */}
      <section className="cta-section">
        <h2>Not sure what you can afford?</h2>
        <p>Use our AI-powered finance calculator to check your loan eligibility and affordability in seconds.</p>
        <button className="btn btn-primary" onClick={() => navigate('/finance')}>
          Check My Eligibility
        </button>
      </section>
    </main>
  )
}
