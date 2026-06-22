import React, { useState, useEffect } from 'react'
import { useSearchParams } from 'react-router-dom'
import PropertyCard from '../components/PropertyCard'
import SearchFilters from '../components/SearchFilters'
import { getProperties } from '../api'

export default function Search() {
  const [searchParams] = useSearchParams()
  const [filters, setFilters] = useState({
    location:           searchParams.get('location')           || '',
    budget_max_lakhs:   searchParams.get('budget_max_lakhs')   || '',
    bedrooms:           searchParams.get('bedrooms')           || '',
    property_type:      searchParams.get('property_type')      || '',
  })
  const [properties, setProperties] = useState([])
  const [page, setPage]             = useState(1)
  const [totalCount, setTotalCount] = useState(0)
  const [totalPages, setTotalPages] = useState(1)
  const [loading, setLoading]       = useState(true)
  const [error, setError]           = useState('')

  function fetchProperties(f, pg = 1) {
    setLoading(true)
    setError('')
    getProperties({ ...f, page: pg, limit: 20 })
      .then(data => {
        // API now returns { results, total_count, page, limit, total_pages }
        setProperties(data.results || [])
        setTotalCount(data.total_count || 0)
        setTotalPages(data.total_pages || 1)
        setPage(pg)
      })
      .catch(err => setError(err.message))
      .finally(() => setLoading(false))
  }

  // Load on mount with URL params
  useEffect(() => { fetchProperties(filters, 1) }, [])

  function handleSearch() {
    fetchProperties(filters, 1)   // reset to page 1 on new search
  }

  function handlePageChange(newPage) {
    fetchProperties(filters, newPage)
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  const start = totalCount === 0 ? 0 : (page - 1) * 20 + 1
  const end   = Math.min(page * 20, totalCount)

  return (
    <main className="search-page">
      <SearchFilters
        filters={filters}
        onChange={setFilters}
        onSearch={handleSearch}
      />

      <div className="search-results">
        {/* Results header */}
        <div className="search-header">
          {loading ? (
            <h2>Searching...</h2>
          ) : (
            <h2>
              {totalCount.toLocaleString()} Properties Found
              {totalCount > 0 && (
                <span className="result-range"> — showing {start}–{end}</span>
              )}
            </h2>
          )}
        </div>

        {error && <p className="error-text">{error}</p>}

        {loading ? (
          <p className="loading-text">Loading properties...</p>
        ) : properties.length === 0 ? (
          <div className="empty-state">
            <p>No properties found. Try adjusting your filters.</p>
            <p style={{ fontSize: '0.85rem', marginTop: '0.5rem', color: '#94a3b8' }}>
              Tip: "Pondicherry" and "Puducherry" are treated as the same location.
            </p>
          </div>
        ) : (
          <>
            <div className="property-grid">
              {properties.map(p => <PropertyCard key={p.id} property={p} />)}
            </div>

            {/* Pagination controls */}
            {totalPages > 1 && (
              <div className="pagination">
                <button
                  className="btn btn-outline"
                  disabled={page <= 1}
                  onClick={() => handlePageChange(page - 1)}
                >
                  ← Prev
                </button>

                {/* Page number buttons — show up to 5 around current page */}
                {getPaginationRange(page, totalPages).map(p =>
                  p === '...' ? (
                    <span key={`ellipsis-${Math.random()}`} className="pagination-ellipsis">…</span>
                  ) : (
                    <button
                      key={p}
                      className={`btn ${p === page ? 'btn-primary' : 'btn-outline'}`}
                      onClick={() => handlePageChange(p)}
                    >
                      {p}
                    </button>
                  )
                )}

                <button
                  className="btn btn-outline"
                  disabled={page >= totalPages}
                  onClick={() => handlePageChange(page + 1)}
                >
                  Next →
                </button>
              </div>
            )}
          </>
        )}
      </div>
    </main>
  )
}

/** Build a compact page range like [1, '...', 4, 5, 6, '...', 25] */
function getPaginationRange(current, total) {
  if (total <= 7) return Array.from({ length: total }, (_, i) => i + 1)

  const pages = []
  pages.push(1)

  if (current > 3) pages.push('...')

  const lo = Math.max(2, current - 1)
  const hi = Math.min(total - 1, current + 1)
  for (let i = lo; i <= hi; i++) pages.push(i)

  if (current < total - 2) pages.push('...')

  pages.push(total)
  return pages
}
