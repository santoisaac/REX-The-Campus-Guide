import { useCallback, useEffect, useMemo, useState } from 'react'
import CampusMap from './CampusMap.jsx'
import PlaceEditor from './PlaceEditor.jsx'
import { CATEGORY_COLORS } from '../campusCategories.js'
import { addPlace, deletePlace, fetchCampus, updatePlace } from '../api.js'

const TOKEN_KEY = 'rex-edit-token'

function readToken() {
  try {
    return sessionStorage.getItem(TOKEN_KEY) ?? ''
  } catch {
    return ''
  }
}

function saveToken(token) {
  try {
    sessionStorage.setItem(TOKEN_KEY, token)
  } catch {
    // storage unavailable; the token just won't be remembered
  }
}

function matches(place, q) {
  const ql = q.toLowerCase()
  return [place.name, place.category, ...(place.aliases ?? [])].some(s => s?.toLowerCase().includes(ql))
}

export default function CampusView({ campusId }) {
  const [campus, setCampus] = useState(null)
  const [allPlaces, setAllPlaces] = useState([])
  const [error, setError] = useState('')
  const [query, setQuery] = useState('')
  const [category, setCategory] = useState('')
  const [selectedId, setSelectedId] = useState(null)
  const [userPosition, setUserPosition] = useState(null)
  const [tracking, setTracking] = useState(false)
  const [locationError, setLocationError] = useState('')

  const [editing, setEditing] = useState(false)
  const [token, setToken] = useState(readToken)
  const [draft, setDraft] = useState(null)
  const [saving, setSaving] = useState(false)
  const [editError, setEditError] = useState('')

  useEffect(() => {
    fetchCampus(campusId)
      .then(data => {
        setCampus(data)
        setAllPlaces(data.places)
      })
      .catch(err => setError(err.message))
  }, [campusId])

  useEffect(() => {
    if (!tracking) return
    const watchId = navigator.geolocation.watchPosition(
      pos => {
        setUserPosition({ lat: pos.coords.latitude, lon: pos.coords.longitude })
        setLocationError('')
      },
      () => setLocationError('Could not get your location. Check location permissions.'),
      { enableHighAccuracy: true },
    )
    return () => navigator.geolocation.clearWatch(watchId)
  }, [tracking])

  const categories = useMemo(() => [...new Set(allPlaces.map(p => p.category))].sort(), [allPlaces])
  const places = useMemo(
    () => allPlaces.filter(p => (!category || p.category === category) && (!query || matches(p, query))),
    [allPlaces, category, query],
  )
  const selectedPlace = allPlaces.find(p => p.id === selectedId) ?? null

  const handleSelect = useCallback(id => {
    setSelectedId(id)
    setDraft(null)
    setEditError('')
  }, [])

  const handleMapClick = useCallback(position => {
    if (editing) setDraft(position)
  }, [editing])

  function toggleTracking() {
    if (!tracking && !navigator.geolocation) {
      setLocationError('Geolocation is not supported by this browser.')
      return
    }
    setTracking(t => !t)
  }

  function toggleEditing() {
    setEditing(e => !e)
    setDraft(null)
    setEditError('')
  }

  function handleTokenChange(value) {
    setToken(value)
    saveToken(value)
  }

  function cancelEdit() {
    setDraft(null)
    setSelectedId(null)
    setEditError('')
  }

  async function runEdit(action) {
    setSaving(true)
    setEditError('')
    try {
      await action()
      setDraft(null)
    } catch (err) {
      setEditError(err.message)
    } finally {
      setSaving(false)
    }
  }

  function handleSave(data) {
    runEdit(async () => {
      if (selectedPlace) {
        const saved = await updatePlace(campusId, selectedPlace.id, data, token)
        setAllPlaces(ps => ps.map(p => (p.id === saved.id ? saved : p)))
      } else {
        const saved = await addPlace(campusId, data, token)
        setAllPlaces(ps => [...ps, saved])
        setSelectedId(saved.id)
      }
    })
  }

  function handleDelete() {
    runEdit(async () => {
      await deletePlace(campusId, selectedPlace.id, token)
      setAllPlaces(ps => ps.filter(p => p.id !== selectedPlace.id))
      setSelectedId(null)
    })
  }

  if (error) {
    return (
      <div className="campus">
        <a href="#/" className="back-link">← All colleges</a>
        <p className="error">Couldn't load this campus: {error}</p>
      </div>
    )
  }
  if (!campus) return <p className="muted">Loading campus map…</p>

  return (
    <div className="campus">
      <a href="#/" className="back-link">← All colleges</a>
      <div>
        <h1 className="campus-title">{campus.name}</h1>
        <p className="muted">{campus.city}</p>
      </div>

      {!campus.verified && (
        <p className="warning">⚠️ This campus map hasn't been verified yet. {campus.notes}</p>
      )}

      <div className="campus-layout">
        <div className="campus-map-wrap">
          <CampusMap
            campus={campus}
            places={places}
            selectedId={selectedId}
            onSelect={handleSelect}
            userPosition={tracking ? userPosition : null}
            editing={editing}
            draft={draft}
            onMapClick={handleMapClick}
          />
          <div className="map-actions">
            <button type="button" className="btn" onClick={toggleTracking}>
              {tracking ? 'Hide my location' : '📍 Show my location'}
            </button>
            <button type="button" className={`btn ${editing ? 'btn-primary' : ''}`} onClick={toggleEditing}>
              {editing ? 'Done editing' : '✏️ Edit map'}
            </button>
            {locationError && <span className="error-inline">{locationError}</span>}
          </div>
          {campus.attribution && <p className="attribution">{campus.attribution}</p>}
        </div>

        <aside className="places">
          {editing && (
            <div className="editor-panel">
              <label className="token-field">
                Edit token
                <input
                  type="password"
                  value={token}
                  onChange={e => handleTokenChange(e.target.value)}
                  placeholder="REX_EDIT_TOKEN from the server"
                  autoComplete="off"
                />
              </label>
              <PlaceEditor
                key={selectedPlace?.id ?? 'new'}
                place={selectedPlace}
                draft={draft}
                busy={saving}
                error={editError}
                onSave={handleSave}
                onDelete={handleDelete}
                onCancel={cancelEdit}
              />
            </div>
          )}

          <input
            type="search"
            className="places-search"
            placeholder="Find a building, hostel, canteen…"
            value={query}
            onChange={e => setQuery(e.target.value)}
            aria-label="Search places on campus"
          />
          {categories.length > 0 && (
            <div className="chips">
              <button type="button" className={`chip ${category === '' ? 'chip-active' : ''}`} onClick={() => setCategory('')}>All</button>
              {categories.map(c => (
                <button
                  key={c}
                  type="button"
                  className={`chip ${category === c ? 'chip-active' : ''}`}
                  onClick={() => setCategory(category === c ? '' : c)}
                >
                  {c}
                </button>
              ))}
            </div>
          )}

          {allPlaces.length === 0 ? (
            <p className="muted">
              No places have been mapped on this campus yet. Use <strong>Edit map</strong> to add some.
            </p>
          ) : places.length === 0 ? (
            <p className="muted">No places match “{query}”.</p>
          ) : (
            <ul className="place-list">
              {places.map(p => (
                <li key={p.id}>
                  <button
                    type="button"
                    className={`place ${selectedId === p.id ? 'place-active' : ''}`}
                    onClick={() => handleSelect(p.id)}
                  >
                    <span className="dot" style={{ background: CATEGORY_COLORS[p.category] ?? CATEGORY_COLORS.other }} />
                    <span>
                      <span className="place-name">{p.name}</span>
                      <span className="place-category">
                        {p.category}
                        {p.aliases?.length ? ` · ${p.aliases.join(', ')}` : ''}
                      </span>
                    </span>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </aside>
      </div>
    </div>
  )
}
