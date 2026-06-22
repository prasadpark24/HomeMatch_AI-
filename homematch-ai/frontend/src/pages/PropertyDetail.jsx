import React, { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import PropertyCard from '../components/PropertyCard'
import ChatWindow from '../components/ChatWindow'
import { getPropertyById, getPredictedPrice, getRecommendations } from '../api'

function formatPrice(price) {
  if (price >= 10_000_000) return `₹${(price / 10_000_000).toFixed(2)} Cr`
  if (price >= 100_000)    return `₹${(price / 100_000).toFixed(1)} L`
  return `₹${price.toLocaleString('en-IN')}`
}

export default function PropertyDetail() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [property, setProperty]     = useState(null)
  const [predicted, setPredicted]   = useState(null)
  const [similar, setSimilar]       = useState([])
  const [imgIndex, setImgIndex]     = useState(0)
  const [loading, setLoading]       = useState(true)
  const [error, setError]           = useState('')
  const [priceLoading, setPriceLoading] = useState(false)

  useEffect(() => {
    setLoading(true)
    getPropertyById(id)
      .then(data => {
        setProperty(data)
        // Fetch similar properties using the same location and bedrooms
        return getRecommendations({
          location: data.location,
          bedrooms: data.bedrooms,
          budget_max: data.price * 1.5,
        })
      })
      .then(recs => setSimilar(recs.filter(p => p.id !== id).slice(0, 3)))
      .catch(err => setError(err.message))
      .finally(() => setLoading(false))
  }, [id])

  function loadPrediction() {
    setPriceLoading(true)
    getPredictedPrice(id)
      .then(setPredicted)
      .catch(err => setError(err.message))
      .finally(() => setPriceLoading(false))
  }

  if (loading) return <main className="section"><p className="loading-text">Loading property...</p></main>
  if (error)   return <main className="section"><p className="error-text">{error}</p></main>
  if (!property) return null

  const images = property.image_urls?.length ? property.image_urls : ['https://images.unsplash.com/photo-1560518883-ce09059eeffa?w=800']

  return (
    <main className="section">
      {/* Image Gallery */}
      <div className="gallery">
        <img src={images[imgIndex]} alt={property.title} className="gallery-main" />
        {images.length > 1 && (
          <div className="gallery-thumbs">
            {images.map((url, i) => (
              <img key={i} src={url} alt="" className={`gallery-thumb ${i === imgIndex ? 'active' : ''}`}
                onClick={() => setImgIndex(i)} />
            ))}
          </div>
        )}
      </div>

      <div className="detail-layout">
        {/* Left: Property Info */}
        <div className="detail-main">
          <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', flexWrap: 'wrap' }}>
            <h1>{property.title}</h1>
            {property.neighborhood_score && (
              <span className={`badge ${property.neighborhood_score >= 80 ? 'badge-green' : 'badge-yellow'}`}>
                Neighborhood: {property.neighborhood_score}/100
              </span>
            )}
          </div>

          <p className="detail-price">{formatPrice(property.price)}</p>
          <p className="detail-location">📍 {property.location}</p>

          <div className="detail-meta">
            <div className="meta-chip">🛏 {property.bedrooms} BHK</div>
            <div className="meta-chip">🚿 {property.bathrooms} Bath</div>
            <div className="meta-chip">📐 {property.size_sqft} sqft</div>
            <div className="meta-chip">🏗 {property.age_years === 0 ? 'New' : `${property.age_years} yrs old`}</div>
            <div className="meta-chip">{property.furnished ? '🪑 Furnished' : '📦 Unfurnished'}</div>
            <div className="meta-chip">🏠 {property.property_type}</div>
          </div>

          {property.amenities?.length > 0 && (
            <div className="amenities">
              <h3>Amenities</h3>
              <div className="amenity-list">
                {property.amenities.map(a => <span key={a} className="amenity-tag">{a}</span>)}
              </div>
            </div>
          )}

          {/* AI Price Prediction */}
          <div className="price-prediction-box">
            <h3>🤖 AI Price Estimate</h3>
            {predicted ? (
              <div>
                <p className="predicted-price">{formatPrice(predicted.predicted_price)}</p>
                <p className="predicted-range">Range: {formatPrice(predicted.low_estimate)} – {formatPrice(predicted.high_estimate)}</p>
                <p className="explanation">{predicted.explanation}</p>
              </div>
            ) : (
              <button className="btn btn-outline" onClick={loadPrediction} disabled={priceLoading}>
                {priceLoading ? 'Predicting...' : 'Get AI Price Prediction'}
              </button>
            )}
          </div>
        </div>

        {/* Right: Action Panel */}
        <div className="detail-sidebar">
          <div className="action-card">
            <h3>Interested in this property?</h3>
            <p>This is a broker-free platform. Contact the seller directly.</p>
            <button className="btn btn-primary" style={{ width: '100%', marginBottom: '0.75rem' }}>
              📞 Contact Seller
            </button>
            <button className="btn btn-outline" style={{ width: '100%', marginBottom: '0.75rem' }}
              onClick={() => navigate('/finance')}>
              💰 Check Affordability
            </button>
            <button className="btn btn-outline" style={{ width: '100%' }}
              onClick={() => navigate(`/search?location=${property.location}&bedrooms=${property.bedrooms}`)}>
              🔍 Similar Properties
            </button>
          </div>
        </div>
      </div>

      {/* AI Assistant for this property */}
      <section style={{ marginTop: '3rem' }}>
        <h2 className="section-title">🤖 Ask the AI Assistant</h2>
        <p style={{ color: '#64748b', marginBottom: '1rem' }}>
          Ask about affordability, EMI, price fairness, or rental income — answers are specific to this property.
        </p>
        <ChatWindow propertyId={id} />
      </section>

      {/* Similar Properties */}
      {similar.length > 0 && (
        <section style={{ marginTop: '3rem' }}>
          <h2 className="section-title">Similar Properties</h2>
          <div className="property-grid">
            {similar.map(p => <PropertyCard key={p.id} property={p} />)}
          </div>
        </section>
      )}
    </main>
  )
}
