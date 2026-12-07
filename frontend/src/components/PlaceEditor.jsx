import { useState } from 'react'
import { CATEGORIES } from '../campusCategories.js'

// Form for adding a new place (place == null) or editing an existing one.
// Render with key={place?.id} so the form resets when the selection changes.
export default function PlaceEditor({ place, draft, busy, error, onSave, onDelete, onCancel }) {
  const [name, setName] = useState(place?.name ?? '')
  const [category, setCategory] = useState(place?.category ?? 'academic')
  const [description, setDescription] = useState(place?.description ?? '')
  const [aliases, setAliases] = useState((place?.aliases ?? []).join(', '))
  const [confirmDelete, setConfirmDelete] = useState(false)

  const position = draft ?? (place && { latitude: place.latitude, longitude: place.longitude })

  function handleSubmit(e) {
    e.preventDefault()
    if (!position) return
    onSave({
      name: name.trim(),
      category,
      description: description.trim(),
      aliases: aliases.split(',').map(a => a.trim()).filter(Boolean),
      latitude: position.latitude,
      longitude: position.longitude,
    })
  }

  return (
    <form className="editor" onSubmit={handleSubmit}>
      <h3>{place ? `Edit “${place.name}”` : 'Add a place'}</h3>
      <p className="muted editor-hint">
        {place
          ? 'Click the map to move it, or leave the position as it is.'
          : position
            ? 'Click the map again to adjust the position.'
            : 'Click the map where the place’s entrance is.'}
      </p>
      {position && (
        <p className="editor-coords">
          📍 {position.latitude.toFixed(6)}, {position.longitude.toFixed(6)}
          {place && draft && ' (moved)'}
        </p>
      )}

      <label>
        Name
        <input value={name} onChange={e => setName(e.target.value)} required maxLength={120} />
      </label>
      <label>
        Type
        <select value={category} onChange={e => setCategory(e.target.value)}>
          {CATEGORIES.map(c => <option key={c} value={c}>{c}</option>)}
        </select>
      </label>
      <label>
        Description <span className="muted">(optional)</span>
        <input value={description} onChange={e => setDescription(e.target.value)} maxLength={500} placeholder="e.g. Open 8am–8pm" />
      </label>
      <label>
        Other names <span className="muted">(comma-separated)</span>
        <input value={aliases} onChange={e => setAliases(e.target.value)} placeholder="e.g. CSE block, CS dept" />
      </label>

      {error && <p className="error">{error}</p>}

      <div className="editor-actions">
        <button type="submit" className="btn btn-primary" disabled={busy || !position || !name.trim()}>
          {busy ? 'Saving…' : place ? 'Save changes' : 'Add place'}
        </button>
        <button type="button" className="btn" onClick={onCancel} disabled={busy}>Cancel</button>
        {place && (
          confirmDelete ? (
            <button type="button" className="btn btn-danger" onClick={onDelete} disabled={busy}>Really delete?</button>
          ) : (
            <button type="button" className="btn" onClick={() => setConfirmDelete(true)} disabled={busy}>Delete</button>
          )
        )}
      </div>
    </form>
  )
}
