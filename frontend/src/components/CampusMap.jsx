import { useEffect, useRef } from 'react'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { CATEGORY_COLORS } from '../campusCategories.js'

function walkingUrl(place) {
  return `https://www.google.com/maps/dir/?api=1&destination=${place.latitude},${place.longitude}&travelmode=walking`
}

function popupContent(place) {
  const el = document.createElement('div')
  const title = document.createElement('strong')
  title.textContent = place.name
  el.append(title)
  if (place.description) {
    const desc = document.createElement('div')
    desc.textContent = place.description
    el.append(desc)
  }
  const link = document.createElement('a')
  link.href = walkingUrl(place)
  link.target = '_blank'
  link.rel = 'noreferrer'
  link.textContent = 'Walk here →'
  el.append(link)
  return el
}

// Imperative Leaflet map. `campus` (center, boundary, building outlines) is
// drawn once; places, selection, draft and user position update in place.
// Markers are circle markers, so no image assets are needed.
export default function CampusMap({ campus, places, selectedId, onSelect, userPosition, editing, draft, onMapClick }) {
  const containerRef = useRef(null)
  const mapRef = useRef(null)
  const markersRef = useRef(new Map())
  const layerRef = useRef(null)
  const userMarkerRef = useRef(null)
  const draftMarkerRef = useRef(null)
  const onMapClickRef = useRef(onMapClick)

  useEffect(() => {
    onMapClickRef.current = onMapClick
  }, [onMapClick])

  useEffect(() => {
    const map = L.map(containerRef.current).setView(
      [campus.center.latitude, campus.center.longitude],
      campus.zoom ?? 16,
    )
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 19,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
    }).addTo(map)

    if (campus.boundary?.length) {
      const outline = L.polygon(campus.boundary, {
        color: '#6d28d9',
        weight: 2,
        dashArray: '6 6',
        fill: false,
        interactive: false,
      }).addTo(map)
      map.fitBounds(outline.getBounds(), { padding: [16, 16] })
    }
    for (const b of campus.buildings ?? []) {
      const shape = L.polygon(b.outline, {
        color: '#78716c',
        weight: 1,
        fillColor: '#a8a29e',
        fillOpacity: 0.35,
        interactive: Boolean(b.name),
      })
      if (b.name) shape.bindTooltip(b.name, { sticky: true })
      shape.addTo(map)
    }

    map.on('click', e => onMapClickRef.current?.({ latitude: e.latlng.lat, longitude: e.latlng.lng }))
    layerRef.current = L.layerGroup().addTo(map)
    mapRef.current = map
    return () => {
      map.remove()
      mapRef.current = null
      userMarkerRef.current = null
      draftMarkerRef.current = null
    }
  }, [campus])

  useEffect(() => {
    containerRef.current?.classList.toggle('campus-map-editing', Boolean(editing))
  }, [editing])

  useEffect(() => {
    const layer = layerRef.current
    if (!layer) return
    layer.clearLayers()
    markersRef.current.clear()
    for (const place of places) {
      const color = CATEGORY_COLORS[place.category] ?? CATEGORY_COLORS.other
      const marker = L.circleMarker([place.latitude, place.longitude], {
        radius: 9,
        color: '#fff',
        weight: 2,
        fillColor: color,
        fillOpacity: 0.95,
      })
        .bindTooltip(place.name)
        .bindPopup(() => popupContent(place))
        .on('click', () => onSelect(place.id))
      marker.addTo(layer)
      markersRef.current.set(place.id, marker)
    }
  }, [places, onSelect])

  useEffect(() => {
    const marker = markersRef.current.get(selectedId)
    if (!marker || !mapRef.current) return
    mapRef.current.flyTo(marker.getLatLng(), Math.max(mapRef.current.getZoom(), 18))
    marker.openPopup()
  }, [selectedId, places])

  useEffect(() => {
    const map = mapRef.current
    if (!map) return
    if (!draft) {
      draftMarkerRef.current?.remove()
      draftMarkerRef.current = null
      return
    }
    const latlng = [draft.latitude, draft.longitude]
    if (draftMarkerRef.current) {
      draftMarkerRef.current.setLatLng(latlng)
    } else {
      draftMarkerRef.current = L.circleMarker(latlng, {
        radius: 10,
        color: '#111827',
        weight: 2,
        dashArray: '3 3',
        fillColor: '#facc15',
        fillOpacity: 0.9,
      }).bindTooltip('New position').addTo(map)
    }
  }, [draft])

  useEffect(() => {
    const map = mapRef.current
    if (!map) return
    if (!userPosition) {
      userMarkerRef.current?.remove()
      userMarkerRef.current = null
      return
    }
    const latlng = [userPosition.lat, userPosition.lon]
    if (userMarkerRef.current) {
      userMarkerRef.current.setLatLng(latlng)
    } else {
      userMarkerRef.current = L.circleMarker(latlng, {
        radius: 8,
        color: '#fff',
        weight: 3,
        fillColor: '#2563eb',
        fillOpacity: 1,
      }).bindTooltip('You are here').addTo(map)
      map.panTo(latlng)
    }
  }, [userPosition])

  return <div ref={containerRef} className="campus-map" role="region" aria-label={`Map of ${campus.name}`} />
}
