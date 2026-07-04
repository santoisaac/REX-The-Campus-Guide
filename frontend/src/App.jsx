function App() {
  const [colleges, setColleges] = React.useState([])
  const [query, setQuery] = React.useState("")

  React.useEffect(() => {
    fetch('http://localhost:8000/api/colleges')
      .then(res => res.json())
      .then(data => setColleges(data))
      .catch(err => console.error('fetch error', err))
  }, [])

  function doSearch() {
    const q = query.trim()
    const url = q ? `http://localhost:8000/api/search?q=${encodeURIComponent(q)}` : 'http://localhost:8000/api/colleges'
    fetch(url)
      .then(r => r.json())
      .then(data => setColleges(data))
      .catch(err => console.error(err))
  }

  return (
    <div style={{padding:20}}>
      <h1>🐶 Rex Campus Guide</h1>
      <p>Find Colleges Across Bangalore</p>

      <div style={{marginBottom:12}}>
        <input
          type="text"
          placeholder="Search College..."
          value={query}
          onChange={e => setQuery(e.target.value)}
          style={{padding:8, width:300}}
        />

        <button onClick={doSearch} style={{marginLeft:8, padding:'8px 12px'}}>Search</button>
        <button onClick={() => { setQuery(''); doSearch(); }} style={{marginLeft:8,padding:'8px 12px'}}>Reset</button>
      </div>

      <div>
        {colleges.length === 0 && <p>No colleges found.</p>}
        <ul>
          {colleges.map(c => (
            <li key={c.id} style={{marginBottom:8}}>
              <strong>{c.name}</strong>
              {c.distance_km !== undefined && <span> — {c.distance_km} km</span>}
              <div style={{fontSize:12, color:'#555'}}>{c.website} • {c.phone}</div>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}

export default App;