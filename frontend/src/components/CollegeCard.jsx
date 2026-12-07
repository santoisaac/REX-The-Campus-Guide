function websiteUrl(website) {
  return /^https?:\/\//i.test(website) ? website : `https://${website}`
}

export default function CollegeCard({ college }) {
  const { name, location, phone, website, latitude, longitude, distance_km, campus_id } = college
  const hasCoords = latitude || longitude
  const mapsUrl = `https://www.google.com/maps/search/?api=1&query=${latitude},${longitude}`

  return (
    <article className="card">
      <div className="card-head">
        <h3>{name}</h3>
        {distance_km != null && <span className="badge">{distance_km.toFixed(1)} km</span>}
      </div>
      {location && <p className="card-location">📍 {location}</p>}
      <div className="card-links">
        {phone && <a href={`tel:${phone}`}>📞 {phone}</a>}
        {website && <a href={websiteUrl(website)} target="_blank" rel="noreferrer">🌐 {website}</a>}
        {hasCoords && <a href={mapsUrl} target="_blank" rel="noreferrer">🗺️ Directions</a>}
        {campus_id && <a href={`#/campus/${campus_id}`}>🏫 Campus map</a>}
      </div>
    </article>
  )
}
