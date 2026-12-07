const RADIUS_OPTIONS = [2, 5, 10, 20]

export default function SearchBar({
  query,
  onQueryChange,
  onSearch,
  onReset,
  nearMe,
  onNearMeChange,
  radiusKm,
  onRadiusChange,
  locating,
}) {
  function handleSubmit(e) {
    e.preventDefault()
    onSearch()
  }

  return (
    <form className="search" onSubmit={handleSubmit} role="search">
      <div className="search-row">
        <input
          type="search"
          placeholder="Search by college name or area…"
          value={query}
          onChange={e => onQueryChange(e.target.value)}
          aria-label="Search colleges"
        />
        <button type="submit" className="btn btn-primary">Search</button>
        <button type="button" className="btn" onClick={onReset}>Reset</button>
      </div>

      <div className="search-row search-options">
        <label className="toggle">
          <input
            type="checkbox"
            checked={nearMe}
            onChange={e => onNearMeChange(e.target.checked)}
          />
          {locating ? 'Finding your location…' : 'Only colleges near me'}
        </label>
        <label className="radius">
          within
          <select
            value={radiusKm}
            onChange={e => onRadiusChange(Number(e.target.value))}
            disabled={!nearMe}
          >
            {RADIUS_OPTIONS.map(r => <option key={r} value={r}>{r} km</option>)}
          </select>
        </label>
      </div>
    </form>
  )
}
