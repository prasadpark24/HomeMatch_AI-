import React from 'react'
import { Link } from 'react-router-dom'

/** Format a price in INR — e.g. 7500000 → "₹75 L" or "₹1.5 Cr" */
function formatPrice(price) {
  if (price >= 10_000_000) return `₹${(price / 10_000_000).toFixed(1)} Cr`
  if (price >= 100_000)    return `₹${(price / 100_000).toFixed(1)} L`
  return `₹${price.toLocaleString('en-IN')}`
}

export default function PropertyCard({ property }) {
  const img = property.image_urls?.[0] || 'https://images.unsplash.com/photo-1560518883-ce09059eeffa?w=400'

  return (
    <div className="property-card">
      <img src={img} alt={property.title} className="property-card-img" />
      <div className="property-card-body">
        <div className="property-card-price">{formatPrice(property.price)}</div>
        <h3 className="property-card-title">{property.title}</h3>
        <p className="property-card-location">📍 {property.location}</p>
        <div className="property-card-meta">
          <span>🛏 {property.bedrooms} BHK</span>
          <span>🚿 {property.bathrooms} Bath</span>
          <span>📐 {property.size_sqft} sqft</span>
        </div>
        {property.neighborhood_score && (
          <span className={`badge ${property.neighborhood_score >= 80 ? 'badge-green' : 'badge-yellow'}`}>
            Neighborhood: {property.neighborhood_score}/100
          </span>
        )}
        <Link to={`/property/${property.id}`} className="btn btn-primary" style={{ marginTop: '0.75rem', display: 'block', textAlign: 'center' }}>
          View Details
        </Link>
      </div>
    </div>
  )
}
