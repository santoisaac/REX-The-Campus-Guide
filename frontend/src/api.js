// In development Vite proxies /api to the backend (see vite.config.js).
// Set VITE_API_BASE (e.g. https://api.example.com) when the API lives elsewhere.
const API_BASE = import.meta.env.VITE_API_BASE ?? ''

async function request(path, options) {
  const res = await fetch(`${API_BASE}${path}`, options)
  if (!res.ok) {
    let detail = res.statusText
    try {
      detail = (await res.json()).detail ?? detail
    } catch {
      // response body wasn't JSON
    }
    throw new Error(detail || `Request failed (${res.status})`)
  }
  return res.json()
}

export function fetchColleges() {
  return request('/api/colleges')
}

export function searchColleges({ q, lat, lon, radiusKm } = {}) {
  const params = new URLSearchParams()
  if (q) params.set('q', q)
  if (lat != null && lon != null) {
    params.set('lat', lat)
    params.set('lon', lon)
    params.set('radius_km', radiusKm)
  }
  return request(`/api/search?${params}`)
}

export function askRex(question) {
  return request('/api/ask', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question }),
  })
}
