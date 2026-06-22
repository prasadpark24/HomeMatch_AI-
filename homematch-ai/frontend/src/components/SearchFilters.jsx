import React from 'react'

export default function SearchFilters({ filters, onChange, onSearch }) {
  function handle(e) {
    onChange({ ...filters, [e.target.name]: e.target.value })
  }

  return (
    <aside className="filters-sidebar">
      <h3>Filters</h3>

      <label>Location</label>
      <input
        name="location"
        value={filters.location || ''}
        onChange={handle}
        placeholder="e.g. Puducherry, Lawspet"
        className="input"
      />

      {/* Budget is entered in LAKHS for usability (50 = ₹50L = ₹50,00,000) */}
      <label>Max Budget (in Lakhs ₹)</label>
      <input
        name="budget_max_lakhs"
        type="number"
        value={filters.budget_max_lakhs || ''}
        onChange={handle}
        placeholder="e.g. 50  means ₹50 Lakhs"
        className="input"
        min="1"
      />
      {filters.budget_max_lakhs && (
        <p className="filter-hint">
          = ₹{(parseFloat(filters.budget_max_lakhs) * 100000).toLocaleString('en-IN')}
        </p>
      )}

      <label>Bedrooms</label>
      <select name="bedrooms" value={filters.bedrooms || ''} onChange={handle} className="input">
        <option value="">Any</option>
        <option value="1">1 BHK</option>
        <option value="2">2 BHK</option>
        <option value="3">3 BHK</option>
        <option value="4">4 BHK</option>
        <option value="5">5 BHK</option>
      </select>

      <label>Property Type</label>
      <select name="property_type" value={filters.property_type || ''} onChange={handle} className="input">
        <option value="">Any</option>
        {/* Values must exactly match what's stored in MongoDB */}
        <option value="Apartment">Apartment</option>
        <option value="Independent House">Independent House</option>
        <option value="Villa">Villa</option>
        <option value="Plot">Plot</option>
      </select>

      <button
        className="btn btn-primary"
        style={{ width: '100%', marginTop: '1rem' }}
        onClick={onSearch}
      >
        Search
      </button>

      {/* Quick reset */}
      <button
        className="btn btn-outline"
        style={{ width: '100%', marginTop: '0.5rem', fontSize: '0.85rem' }}
        onClick={() => onChange({ location: '', budget_max_lakhs: '', bedrooms: '', property_type: '' })}
      >
        Clear Filters
      </button>
    </aside>
  )
}
