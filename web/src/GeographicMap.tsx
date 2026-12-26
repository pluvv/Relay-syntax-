import { useEffect, useMemo, useRef } from 'react'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'

type MappedPoint = {
  report_id: string
  title: string
  location_label: string
  status: string
  latitude: number
  longitude: number
  accuracy_m: number | null
  method: string
  source_note: string
  updated_at: string
}

type Props = {
  points: MappedPoint[]
  onSelectReport: (reportId: string) => void
}

const markerColour = (status: string) => {
  if (status === 'verified') return '#69744f'
  if (status === 'in_progress' || status === 'awaiting_verification') return '#a16f48'
  if (status === 'received' || status === 'under_review') return '#777d86'
  return '#8a806d'
}

export default function GeographicMap({ points, onSelectReport }: Props) {
  const host = useRef<HTMLDivElement>(null)
  const selectRef = useRef(onSelectReport)
  const validPoints = useMemo(() => points.filter(point => Number.isFinite(point.latitude) && Number.isFinite(point.longitude) && Math.abs(point.latitude) <= 90 && Math.abs(point.longitude) <= 180), [points])

  useEffect(() => { selectRef.current = onSelectReport }, [onSelectReport])

  useEffect(() => {
    if (!host.current || validPoints.length === 0) return

    const map = L.map(host.current, { scrollWheelZoom: false, zoomControl: true, preferCanvas: true })
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 19,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
    }).addTo(map)

    const bounds = L.latLngBounds([])
    validPoints.forEach(point => {
      const position: L.LatLngExpression = [point.latitude, point.longitude]
      bounds.extend(position)
      const marker = L.circleMarker(position, {
        radius: 8,
        color: '#f5f4ed',
        weight: 2,
        fillColor: markerColour(point.status),
        fillOpacity: 0.95,
      }).addTo(map)
      const popup = document.createElement('div')
      const title = document.createElement('strong')
      title.textContent = point.title
      const location = document.createElement('div')
      location.textContent = point.location_label
      const state = document.createElement('small')
      state.textContent = point.status.replace(/_/g, ' ')
      popup.append(title, location, state)
      marker.bindPopup(popup)
      const select = () => selectRef.current(point.report_id)
      marker.on('click', select)
      const markerElement = marker.getElement()
      if (markerElement) {
        markerElement.setAttribute('role', 'button')
        markerElement.setAttribute('tabindex', '0')
        markerElement.setAttribute('aria-label', `Open case: ${point.title}, ${point.location_label}, ${point.status.replace(/_/g, ' ')}`)
        markerElement.addEventListener('keydown', event => {
          const keyboardEvent = event as KeyboardEvent
          if (keyboardEvent.key === 'Enter' || keyboardEvent.key === ' ') {
            keyboardEvent.preventDefault()
            select()
            marker.openPopup()
          }
        })
      }
    })

    if (validPoints.length === 1) map.setView(bounds.getCenter(), 16)
    else map.fitBounds(bounds, { padding: [28, 28], maxZoom: 16 })
    const resize = () => map.invalidateSize()
    window.addEventListener('resize', resize)
    return () => {
      window.removeEventListener('resize', resize)
      map.remove()
    }
  }, [validPoints])

  if (!validPoints.length) return <div className="relay-map-empty">{points.length ? 'No valid coordinates are available. Check that each recorded latitude and longitude is within geographic bounds.' : 'No coordinates have been recorded yet. Add a GPS reading or authoritative map reference to a case to place it on the network map.'}</div>

  return <div className="relay-map">
    <div ref={host} className="relay-map-canvas" role="region" aria-label="Map of reports with recorded coordinates" />
    <div className="relay-map-note"><span>{validPoints.length} RECORDED LOCATION{validPoints.length === 1 ? '' : 'S'} · SELECT A PIN TO OPEN ITS CASE</span><span>MAP DATA &copy; OPENSTREETMAP CONTRIBUTORS</span></div>
  </div>
}
