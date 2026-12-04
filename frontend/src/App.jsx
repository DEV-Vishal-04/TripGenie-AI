// =========================================================
// TRIPGENIE AI — COMPLETE REACT FRONTEND
// Compatible with the FastAPI request/response schema.
// =========================================================

import { useRef, useState } from 'react'
import {
  Plane, MapPin, CalendarDays, Wallet, Users, Sparkles, Compass,
  ArrowRight, Clock3, Navigation, Bookmark, Download, Camera,
  Route, Lightbulb, CheckCircle2, RefreshCw
} from 'lucide-react'
import './App.css'

// Use VITE_API_URL when deployed; otherwise use the local FastAPI server.
const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'
const money = (value) => `₹${Number(value || 0).toLocaleString('en-IN', { maximumFractionDigits: 0 })}`
const mapsSearch = (place) => `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(place)}`

// Format today's date using local calendar fields (not UTC).
const localToday = () => {
  const now = new Date()
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`
}

// FastAPI validation errors are arrays of objects. Convert them into readable text.
function readableApiError(detail) {
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    return detail.map((item) => {
      const message = typeof item?.msg === 'string' ? item.msg : 'Please check the entered information.'
      return message.replace(/^Value error,\s*/i, '')
    }).join(' ')
  }
  return 'We could not generate your itinerary. Please check your details and try again.'
}

function App() {
  // Form, loading, result, and interaction states.
  const [interests, setInterests] = useState([])
  const [loading, setLoading] = useState(false)
  const [itinerary, setItinerary] = useState(null)
  const [error, setError] = useState('')
  const [activeDay, setActiveDay] = useState(0)
  const [saved, setSaved] = useState(false)
  const [startDate, setStartDate] = useState('')
  const formRef = useRef(null)

  const today = localToday()
  const interestOptions = ['Nature', 'Adventure', 'Food', 'History', 'Culture', 'Shopping']
  const toggleInterest = (interest) => {
    setInterests((current) => current.includes(interest)
      ? current.filter((item) => item !== interest)
      : [...current, interest])
  }

  // Submit the exact fields expected by backend/app/schemas.py.
  const handleSubmit = async (event) => {
    event.preventDefault()
    setError('')

    if (!formRef.current) return
    if (!interests.length) {
      setError('Please select at least one travel interest.')
      return
    }

    const form = new FormData(formRef.current)
    const payload = {
      destination: String(form.get('destination') || '').trim(),
      start_date: String(form.get('start-date') || ''),
      end_date: String(form.get('end-date') || ''),
      budget: Number(form.get('budget')),
      travelers: Number(form.get('travelers')),
      interests,
      travel_style: String(form.get('travel-style') || 'Balanced'),
      special_requirements: String(form.get('requirements') || '').trim() || null,
    }

    // Frontend checks improve the experience; backend validation remains authoritative.
    if (payload.start_date < today) {
      setError('Travel start date cannot be in the past.')
      return
    }
    if (payload.end_date < payload.start_date) {
      setError('End date cannot be before start date.')
      return
    }
    if ((new Date(`${payload.end_date}T00:00:00`) - new Date(`${payload.start_date}T00:00:00`)) / 86400000 > 20) {
      setError('Trips can be a maximum of 21 days in this version.')
      return
    }

    setLoading(true)
    setItinerary(null)
    setSaved(false)

    try {
      const response = await fetch(`${API_URL}/generate-itinerary`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      })

      // Read the response safely, including non-JSON server errors.
      const rawResponse = await response.text()
      let data
      try {
        data = rawResponse ? JSON.parse(rawResponse) : {}
      } catch {
        throw new Error('The server returned an unreadable response. Check that the backend is running.')
      }

      if (!response.ok) throw new Error(readableApiError(data.detail))
      if (!data.itinerary || !Array.isArray(data.itinerary.days)) {
        throw new Error('The server response did not contain a valid itinerary. Please try again.')
      }

      // Keep the request budget and dates alongside the generated result.
      const result = {
        ...data.itinerary,
        destination: data.itinerary.destination || payload.destination,
        _budget: payload.budget,
        _travelers: payload.travelers,
        _startDate: payload.start_date,
        _endDate: payload.end_date,
        _dates: `${payload.start_date} – ${payload.end_date}`,
      }

      setItinerary(result)
      setActiveDay(0)
      window.setTimeout(() => {
        document.getElementById('results')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
      }, 120)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'An unexpected error occurred. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  // Save the current trip in this browser only (not cloud/database storage).
  const saveTrip = () => {
    try {
      localStorage.setItem('tripgenie-saved-trip', JSON.stringify(itinerary))
      setSaved(true)
      setError('')
    } catch {
      setError('Your browser could not save this trip. You can still export the PDF.')
    }
  }

  // The dedicated print-only section below contains every itinerary day.
  const exportPdf = () => window.print()

  const active = itinerary?.days?.[activeDay]
  const destination = itinerary?.destination || ''
  const total = Number(itinerary?.estimated_total_cost || 0)
  const budget = Number(itinerary?._budget || 0)
  const budgetPercent = budget > 0 ? Math.min(100, Math.round((total / budget) * 100)) : 0

  return (
    <main>
      {/* HERO: introductory banner and site navigation. */}
      <section className="hero-section" id="top">
        <nav className="navbar">
          <a href="#top" className="brand"><span className="brand-icon"><Plane size={21} /></span><span>TripGenie<span className="brand-highlight"> AI</span></span></a>
          <div className="nav-links"><a href="#planner">Plan a trip</a><a href="#features">Features</a><a href="#about">About</a></div>
          <a href="#planner" className="nav-button">Start planning <ArrowRight size={16} /></a>
        </nav>
        <div className="hero-content">
          <div className="hero-badge"><Sparkles size={15} /> YOUR PERSONAL AI TRAVEL COMPANION</div>
          <h1>Your journey.<br /><span>Your way.</span></h1>
          <p>Discover new places, create unforgettable experiences, and let AI design a journey that feels uniquely yours.</p>
          <a href="#planner" className="hero-button">Plan your journey <ArrowRight size={18} /></a>
          <div className="hero-note"><Compass size={17} /> Explore more. Plan smarter. Travel better.</div>
        </div>
        <div className="hero-bottom"><span>MADE FOR THE WAY YOU TRAVEL</span><span>01 — DISCOVER YOUR NEXT JOURNEY</span></div>
      </section>

      {/* PLANNER: collects destination, dates, budget, group size, and interests. */}
      <section className="planner-section" id="planner">
        <div className="section-heading">
          <span className="eyebrow">LET THE ADVENTURE BEGIN</span>
          <h2>Where would you like to go?</h2>
          <p>Share your travel preferences and let your personal AI planner create the first draft.</p>
        </div>

        <form ref={formRef} className="planner-card" onSubmit={handleSubmit}>
          <div className="form-grid">
            <div className="form-group destination-field">
              <label htmlFor="destination"><MapPin size={17} /> DESTINATION</label>
              <input id="destination" name="destination" type="text" placeholder="e.g. Jaipur, Rajasthan" minLength="2" maxLength="100" required />
            </div>
            <div className="form-group">
              <label htmlFor="start-date"><CalendarDays size={17} /> START DATE</label>
              <input id="start-date" name="start-date" type="date" min={today} value={startDate} onChange={(event) => setStartDate(event.target.value)} required />
            </div>
            <div className="form-group">
              <label htmlFor="end-date"><CalendarDays size={17} /> END DATE</label>
              <input id="end-date" name="end-date" type="date" min={startDate || today} required />
            </div>
            <div className="form-group">
              <label htmlFor="budget"><Wallet size={17} /> TOTAL BUDGET (₹)</label>
              <input id="budget" name="budget" type="number" min="1" step="1" placeholder="e.g. 25000" required />
            </div>
            <div className="form-group">
              <label htmlFor="travelers"><Users size={17} /> TRAVELLERS</label>
              <input id="travelers" name="travelers" type="number" min="1" max="20" defaultValue="1" required />
            </div>
            <div className="form-group">
              <label htmlFor="travel-style"><Compass size={17} /> TRAVEL STYLE</label>
              <select id="travel-style" name="travel-style" defaultValue="Balanced"><option>Balanced</option><option>Budget</option><option>Luxury</option><option>Adventure</option><option>Relaxed</option></select>
            </div>
          </div>

          <div className="interest-section">
            <label>WHAT ARE YOU INTERESTED IN?</label>
            <div className="interest-options">
              {interestOptions.map((interest) => (
                <button type="button" key={interest} className={interests.includes(interest) ? 'interest active' : 'interest'} aria-pressed={interests.includes(interest)} onClick={() => toggleInterest(interest)}>{interest}</button>
              ))}
            </div>
          </div>

          <div className="form-group requirements-field">
            <label htmlFor="requirements">SPECIAL REQUIREMENTS (OPTIONAL)</label>
            <textarea id="requirements" name="requirements" rows="3" maxLength="500" placeholder="Food preferences, accessibility needs, pace of travel..." />
          </div>

          <button type="submit" className="generate-button" disabled={loading}>
            <Sparkles size={18} />{loading ? 'Creating your travel plan…' : 'Generate my itinerary'}<ArrowRight size={18} />
          </button>
          <p className="form-note">AI-generated suggestions are a starting point. Confirm local details before travelling.</p>
        </form>

        {error && <div className="error-message" role="alert">{error}</div>}

        {/* RESULTS: interactive single-day view for the website. */}
        {itinerary && (
          <section className="itinerary-results" id="results">
            <div className="results-topline">
              <div>
                <span className="eyebrow">YOUR PERSONALIZED TRIP</span>
                <h2>{itinerary.trip_title || `Explore ${destination}`}</h2>
                <p>{itinerary.overview}</p>
                <div className="trip-meta"><span><MapPin size={15} />{destination}</span><span><CalendarDays size={15} />{itinerary._dates}</span></div>
              </div>
              <div className="result-actions">
                <button type="button" className="secondary-action" onClick={saveTrip}><Bookmark size={16} />{saved ? 'Saved in browser' : 'Save trip'}</button>
                <button type="button" className="primary-action" onClick={exportPdf}><Download size={16} /> Save full itinerary PDF</button>
              </div>
            </div>

            <div className="overview-grid">
              <article className="metric-card metric-main"><span>ESTIMATED TRIP COST</span><strong>{money(total)}</strong><small>AI estimate · confirm actual prices</small></article>
              <article className="metric-card"><span>YOUR BUDGET</span><strong>{money(budget)}</strong><small>For {itinerary._travelers} traveller(s)</small></article>
              <article className="metric-card"><span>TRAVELLING DAYS</span><strong>{itinerary.days.length}</strong><small>All requested dates included</small></article>
              <article className="metric-card"><span>BUDGET USED</span><strong>{budgetPercent}%</strong><div className="progress-track"><i style={{ width: `${budgetPercent}%` }} /></div><small>{money(Math.max(0, budget - total))} estimated remaining</small></article>
            </div>

            <div className="results-layout">
              <div className="itinerary-column">
                <div className="subsection-heading"><div><span className="eyebrow">YOUR TRIP, DAY BY DAY</span><h3>Itinerary</h3></div><span className="live-label"><CheckCircle2 size={14} /> AI plan generated</span></div>
                <div className="day-tabs">
                  {itinerary.days.map((day, index) => (
                    <button type="button" key={`${day.date}-${index}`} className={activeDay === index ? 'day-tab selected' : 'day-tab'} onClick={() => setActiveDay(index)}><small>DAY {day.day || index + 1}</small><strong>{day.date}</strong></button>
                  ))}
                </div>
                {active && (
                  <article className="day-detail">
                    <div className="day-title"><div><span className="day-kicker">DAY {active.day || activeDay + 1}</span><h3>{active.title}</h3></div><span className="day-date"><CalendarDays size={15} />{active.date}</span></div>
                    <div className="timeline">
                      {active.activities.map((activity, index) => (
                        <div className="timeline-item" key={`${activity.activity}-${index}`}>
                          <div className="timeline-marker">{index === 0 ? <Camera size={16} /> : <MapPin size={16} />}</div>
                          <div className="activity-card">
                            <div className="activity-top"><span className="activity-time"><Clock3 size={14} />{activity.time}</span><strong>{money(activity.estimated_cost)}</strong></div>
                            <h4>{activity.activity}</h4><p>{activity.description}</p>
                            <a className="map-link" href={mapsSearch(`${activity.location || activity.activity} ${destination}`)} target="_blank" rel="noreferrer"><Navigation size={14} /> View place on map <ArrowRight size={13} /></a>
                          </div>
                        </div>
                      ))}
                    </div>
                  </article>
                )}
                <div className="day-navigation">
                  <button type="button" className="secondary-action" disabled={activeDay === 0} onClick={() => setActiveDay((day) => Math.max(0, day - 1))}>Previous day</button>
                  <button type="button" className="primary-action" disabled={activeDay >= itinerary.days.length - 1} onClick={() => setActiveDay((day) => Math.min(itinerary.days.length - 1, day + 1))}>Next day <ArrowRight size={15} /></button>
                </div>
              </div>

              {/* Map is a destination search, not live route/traffic tracking. */}
              <aside className="map-column">
                <div className="map-heading"><div><span className="eyebrow">EXPLORE THE AREA</span><h3>Trip map</h3></div><span className="map-pin-label"><MapPin size={14} /> {destination}</span></div>
                <div className="map-frame"><iframe title={`Map of ${destination}`} src={`https://maps.google.com/maps?q=${encodeURIComponent(destination)}&output=embed`} loading="lazy" referrerPolicy="no-referrer-when-downgrade" /></div>
                <a className="directions-button" href={mapsSearch(destination)} target="_blank" rel="noreferrer"><Route size={16} /> Explore destination in Google Maps <ArrowRight size={14} /></a>
                <p className="map-disclaimer">Map opens an external map service. Check routes, opening hours, and local conditions before departure.</p>
                <div className="map-activity-list"><h4>Places in this day's plan</h4>
                  {active?.activities.map((activity, index) => <a href={mapsSearch(`${activity.location || activity.activity} ${destination}`)} target="_blank" rel="noreferrer" key={`${activity.activity}-map-${index}`}><span className="mini-pin">{index + 1}</span><span>{activity.location || activity.activity}</span><ArrowRight size={13} /></a>)}
                </div>
              </aside>
            </div>

            {itinerary.travel_tips?.length > 0 && <div className="tips-panel"><div className="tips-icon"><Lightbulb size={20} /></div><div><span className="eyebrow">A FEW SMART REMINDERS</span><h3>Travel tips</h3><ul>{itinerary.travel_tips.map((tip, index) => <li key={index}>{tip}</li>)}</ul></div></div>}
            <p className="results-footnote"><RefreshCw size={13} /> AI-generated estimates are not verified live prices. Confirm attraction details, transport routes, and opening hours independently.</p>
          </section>
        )}

        {/* PRINT-ONLY REPORT: all days are rendered together for complete PDF export. */}
        {itinerary && (
          <section className="print-report" aria-label="Complete trip itinerary for PDF">
            <header className="print-report-header">
              <div className="print-brand">TRIPGENIE <span>AI</span></div>
              <p>PERSONALIZED TRAVEL ITINERARY</p>
              <h1>{itinerary.trip_title || `Explore ${destination}`}</h1>
              <p>{itinerary.overview}</p>
              <div className="print-summary">
                <span><b>Destination:</b> {destination}</span>
                <span><b>Dates:</b> {itinerary._startDate} to {itinerary._endDate}</span>
                <span><b>Travellers:</b> {itinerary._travelers}</span>
                <span><b>Budget:</b> {money(budget)}</span>
                <span><b>Estimated cost:</b> {money(total)}</span>
              </div>
            </header>

            {itinerary.days.map((day, index) => (
              <article className="print-day" key={`print-${day.date}-${index}`}>
                <div className="print-day-heading"><span>DAY {day.day || index + 1}</span><time>{day.date}</time></div>
                <h2>{day.title}</h2>
                <div className="print-activities">
                  {day.activities.map((activity, activityIndex) => (
                    <div className="print-activity" key={`print-${index}-${activityIndex}`}>
                      <div className="print-activity-line"><strong>{activity.time}</strong><b>{money(activity.estimated_cost)}</b></div>
                      <h3>{activity.activity}</h3>
                      <p className="print-location">{activity.location || destination}</p>
                      <p>{activity.description}</p>
                    </div>
                  ))}
                </div>
              </article>
            ))}

            {itinerary.travel_tips?.length > 0 && <section className="print-tips"><h2>Travel tips</h2><ul>{itinerary.travel_tips.map((tip, index) => <li key={`print-tip-${index}`}>{tip}</li>)}</ul></section>}
            <footer className="print-report-footer">Generated by TripGenie AI · AI-generated suggestions and cost estimates should be independently verified.</footer>
          </section>
        )}
      </section>

      {/* FEATURES: brief overview of the application. */}
      <section className="features-section" id="features">
        <div className="section-heading"><span className="eyebrow">TRAVEL, REIMAGINED</span><h2>A smarter way to explore.</h2><p>From your first idea to a day-by-day travel plan.</p></div>
        <div className="feature-grid">
          <article className="feature-card"><div className="feature-icon"><Sparkles /></div><h3>AI-powered planning</h3><p>Personalized day-by-day suggestions shaped around your interests.</p></article>
          <article className="feature-card"><div className="feature-icon"><Wallet /></div><h3>Budget-conscious trips</h3><p>See estimated costs and compare them with your trip budget.</p></article>
          <article className="feature-card"><div className="feature-icon"><Navigation /></div><h3>Explore on the map</h3><p>Open destinations and suggested places in a familiar map service.</p></article>
        </div>
      </section>

      <footer className="footer" id="about"><a href="#top" className="brand"><span className="brand-icon"><Plane size={20} /></span><span>TripGenie<span className="brand-highlight"> AI</span></span></a><p>Travel better. Discover more.</p><span>© 2026 TripGenie AI</span></footer>
    </main>
  )
}

export default App
