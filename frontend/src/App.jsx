import { useCallback, useEffect, useState } from 'react'
import Navbar from './components/Navbar.jsx'
import SearchBar from './components/SearchBar.jsx'
import CollegeCard from './components/CollegeCard.jsx'
import AskRex from './components/AskRex.jsx'
import CampusView from './components/CampusView.jsx'
import { fetchColleges, searchColleges } from './api.js'

function getPosition() {
  return new Promise((resolve, reject) => {
    if (!navigator.geolocation) {
      reject(new Error('Geolocation is not supported by this browser.'))
      return
    }
    navigator.geolocation.getCurrentPosition(
      pos => resolve({ lat: pos.coords.latitude, lon: pos.coords.longitude }),
      () => reject(new Error('Could not get your location. Check location permissions.')),
      { timeout: 10000 },
    )
  })
}

function useHashRoute() {
  const [hash, setHash] = useState(() => window.location.hash)
  useEffect(() => {
    const onChange = () => setHash(window.location.hash)
    window.addEventListener('hashchange', onChange)
    return () => window.removeEventListener('hashchange', onChange)
  }, [])
  const match = hash.match(/^#\/campus\/([\w-]+)/)
  return match ? { campusId: match[1] } : {}
}

function App() {
  const { campusId } = useHashRoute()
  const [colleges, setColleges] = useState([])
  const [query, setQuery] = useState('')
  const [nearMe, setNearMe] = useState(false)
  const [coords, setCoords] = useState(null)
  const [radiusKm, setRadiusKm] = useState(5)
  const [loading, setLoading] = useState(true)
  const [locating, setLocating] = useState(false)
  const [error, setError] = useState('')

  // Takes all inputs explicitly so callers never search with stale state.
  const load = useCallback(request => {
    return request
      .then(data => {
        setColleges(data)
        setError('')
      })
      .catch(err => {
        setError(`Couldn't load colleges: ${err.message}. Is the backend running on port 8000?`)
        setColleges([])
      })
      .finally(() => setLoading(false))
  }, [])

  function runSearch({ q, position, radius }) {
    setLoading(true)
    setError('')
    load(q || position
      ? searchColleges({ q, lat: position?.lat, lon: position?.lon, radiusKm: radius })
      : fetchColleges())
  }

  useEffect(() => {
    load(fetchColleges())
  }, [load])

  function handleSearch() {
    runSearch({ q: query.trim(), position: nearMe ? coords : null, radius: radiusKm })
  }

  function handleReset() {
    setQuery('')
    setNearMe(false)
    runSearch({})
  }

  async function handleNearMeChange(checked) {
    setNearMe(checked)
    if (!checked) {
      runSearch({ q: query.trim() })
      return
    }
    let position = coords
    if (!position) {
      setLocating(true)
      try {
        position = await getPosition()
        setCoords(position)
      } catch (err) {
        setError(err.message)
        setNearMe(false)
        return
      } finally {
        setLocating(false)
      }
    }
    runSearch({ q: query.trim(), position, radius: radiusKm })
  }

  function handleRadiusChange(radius) {
    setRadiusKm(radius)
    if (nearMe && coords) runSearch({ q: query.trim(), position: coords, radius })
  }

  return (
    <>
      <Navbar count={loading ? null : colleges.length} />

      <main className="container">
        {campusId ? (
          <CampusView key={campusId} campusId={campusId} />
        ) : (
          <>
            <section className="hero">
              <h1>Find your campus</h1>
              <p>Search colleges, find the ones near you, explore campus maps, and ask REX for contact details.</p>
            </section>

            <SearchBar
              query={query}
              onQueryChange={setQuery}
              onSearch={handleSearch}
              onReset={handleReset}
              nearMe={nearMe}
              onNearMeChange={handleNearMeChange}
              radiusKm={radiusKm}
              onRadiusChange={handleRadiusChange}
              locating={locating}
            />

            {error && <p className="error">{error}</p>}

            <section className="results" aria-busy={loading}>
              {loading && <p className="muted">Loading colleges…</p>}
              {!loading && !error && colleges.length === 0 && (
                <p className="muted">
                  No colleges found{nearMe ? ` within ${radiusKm} km of you` : ''}.
                </p>
              )}
              {!loading && (
                <div className="grid">
                  {colleges.map(c => <CollegeCard key={c.id} college={c} />)}
                </div>
              )}
            </section>

            <AskRex />
          </>
        )}
      </main>

      <footer className="footer">REX — The Campus Guide</footer>
    </>
  )
}

export default App
