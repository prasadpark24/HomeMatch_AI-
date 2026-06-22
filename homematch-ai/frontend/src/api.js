/**
 * api.js — Central fetch wrapper for all backend calls.
 * All functions return parsed JSON or throw an error with a message.
 * Using native fetch — no axios needed.
 */

const BASE = '/api'  // proxied to http://localhost:8000 by Vite

/** Read JWT from localStorage and build the Authorization header. */
function authHeader() {
  const token = localStorage.getItem('token')
  return token ? { Authorization: `Bearer ${token}` } : {}
}

/** Generic fetch helper — handles JSON and error responses uniformly. */
async function request(path, options = {}) {
  const res = await fetch(`${BASE}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...authHeader(),
      ...(options.headers || {}),
    },
    ...options,
  })
  const data = await res.json()
  if (!res.ok) {
    throw new Error(data.detail || `Request failed: ${res.status}`)
  }
  return data
}

// ── Auth ──────────────────────────────────────────────────────────────────────

export function login(email, password) {
  return request('/auth/login', {
    method: 'POST',
    body: JSON.stringify({ email, password }),
  })
}

export function signup(fields) {
  return request('/auth/signup', {
    method: 'POST',
    body: JSON.stringify(fields),
  })
}

// ── Properties ────────────────────────────────────────────────────────────────

export function getProperties(filters = {}) {
  const params = new URLSearchParams()

  // Location — only send if non-empty
  if (filters.location && filters.location.trim())
    params.set('location', filters.location.trim())

  // Budget — user enters in Lakhs (50 = ₹50L = 5000000), convert before sending
  const lakhs = parseFloat(filters.budget_max_lakhs)
  if (!isNaN(lakhs) && lakhs > 0)
    params.set('budget_max', lakhs * 100000)

  // Bedrooms — only send if selected
  if (filters.bedrooms)
    params.set('bedrooms', filters.bedrooms)

  // Property type — only send if selected (values already match DB: "Apartment" etc.)
  if (filters.property_type && filters.property_type.trim())
    params.set('property_type', filters.property_type.trim())

  // Pagination
  params.set('page',  filters.page  || 1)
  params.set('limit', filters.limit || 20)

  return request(`/properties?${params.toString()}`)
}

export function getPropertyById(id) {
  return request(`/properties/${id}`)
}

export function getPredictedPrice(id) {
  return request(`/properties/${id}/predicted-price`)
}

export function createProperty(data) {
  return request('/properties', {
    method: 'POST',
    body: JSON.stringify(data),
  })
}

// ── Recommendations ───────────────────────────────────────────────────────────

export function getRecommendations(params = {}) {
  const qs = new URLSearchParams()
  if (params.user_id)      qs.set('user_id', params.user_id)
  if (params.budget_max)   qs.set('budget_max', params.budget_max)
  if (params.location)     qs.set('location', params.location)
  if (params.bedrooms)     qs.set('bedrooms', params.bedrooms)
  if (params.property_type) qs.set('property_type', params.property_type)
  return request(`/recommendations?${qs.toString()}`)
}

// ── Finance ───────────────────────────────────────────────────────────────────

export function checkLoanEligibility(data) {
  return request('/loan/eligibility', {
    method: 'POST',
    body: JSON.stringify(data),
  })
}

export function checkAffordability(data) {
  return request('/loan/affordability', {
    method: 'POST',
    body: JSON.stringify(data),
  })
}

export function checkRentalOffset(data) {
  return request('/loan/rental-offset', {
    method: 'POST',
    body: JSON.stringify(data),
  })
}

// ── Chatbot ───────────────────────────────────────────────────────────────────

export function sendChatMessage(message, user_id = null, property_id = null, history = []) {
  return request('/chatbot', {
    method: 'POST',
    body: JSON.stringify({ message, user_id, property_id, history }),
  })
}
