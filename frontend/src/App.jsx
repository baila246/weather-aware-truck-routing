
import { useRef, useState } from "react";
import "./App.css";
import RouteMap from "./RouteMap";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL;

const countries = ["United States"];

const states = [
  "Alabama", "Alaska", "Arizona", "Arkansas", "California",
  "Colorado", "Connecticut", "Delaware", "Florida", "Georgia",
  "Hawaii", "Idaho", "Illinois", "Indiana", "Iowa", "Kansas",
  "Kentucky", "Louisiana", "Maine", "Maryland", "Massachusetts",
  "Michigan", "Minnesota", "Mississippi", "Missouri", "Montana",
  "Nebraska", "Nevada", "New Hampshire", "New Jersey", "New Mexico",
  "New York", "North Carolina", "North Dakota", "Ohio", "Oklahoma",
  "Oregon", "Pennsylvania", "Rhode Island", "South Carolina",
  "South Dakota", "Tennessee", "Texas", "Utah", "Vermont",
  "Virginia", "Washington", "West Virginia", "Wisconsin", "Wyoming"
];

const citiesByState = {
  Alabama: ["Birmingham", "Montgomery", "Mobile", "Huntsville"],
  Alaska: ["Anchorage", "Fairbanks", "Juneau"],
  Arizona: ["Phoenix", "Tucson", "Mesa", "Scottsdale"],
  Arkansas: ["Little Rock", "Fayetteville", "Fort Smith"],
  California: ["Los Angeles", "San Diego", "San Francisco", "San Jose", "Sacramento"],
  Colorado: ["Denver", "Colorado Springs", "Boulder", "Aurora", "Fort Collins"],
  Connecticut: ["Hartford", "New Haven", "Stamford", "Bridgeport"],
  Delaware: ["Wilmington", "Dover", "Newark"],
  Florida: ["Miami", "Orlando", "Tampa", "Jacksonville", "Tallahassee"],
  Georgia: ["Atlanta", "Savannah", "Augusta", "Columbus"],
  Hawaii: ["Honolulu", "Hilo", "Kailua"],
  Idaho: ["Boise", "Meridian", "Nampa", "Idaho Falls"],
  Illinois: ["Chicago", "Aurora", "Naperville", "Springfield"],
  Indiana: ["Indianapolis", "Fort Wayne", "Evansville"],
  Iowa: ["Des Moines", "Cedar Rapids", "Davenport"],
  Kansas: ["Wichita", "Topeka", "Overland Park"],
  Kentucky: ["Louisville", "Lexington", "Bowling Green"],
  Louisiana: ["New Orleans", "Baton Rouge", "Shreveport"],
  Maine: ["Portland", "Augusta", "Bangor"],
  Maryland: ["Baltimore", "Annapolis", "Frederick"],
  Massachusetts: ["Boston", "Worcester", "Cambridge", "Springfield"],
  Michigan: ["Detroit", "Grand Rapids", "Ann Arbor", "Lansing"],
  Minnesota: ["Minneapolis", "Saint Paul", "Rochester"],
  Mississippi: ["Jackson", "Gulfport", "Southaven"],
  Missouri: ["Kansas City", "St. Louis", "Springfield", "Columbia"],
  Montana: ["Billings", "Missoula", "Bozeman", "Helena"],
  Nebraska: ["Omaha", "Lincoln", "Bellevue"],
  Nevada: ["Las Vegas", "Reno", "Henderson"],
  "New Hampshire": ["Manchester", "Nashua", "Concord"],
  "New Jersey": ["Newark", "Jersey City", "Trenton", "Paterson"],
  "New Mexico": ["Albuquerque", "Santa Fe", "Las Cruces"],
  "New York": ["New York City", "Buffalo", "Rochester", "Albany"],
  "North Carolina": ["Charlotte", "Raleigh", "Durham", "Greensboro"],
  "North Dakota": ["Fargo", "Bismarck", "Grand Forks"],
  Ohio: ["Columbus", "Cleveland", "Cincinnati", "Toledo"],
  Oklahoma: ["Oklahoma City", "Tulsa", "Norman"],
  Oregon: ["Portland", "Salem", "Eugene", "Bend"],
  Pennsylvania: ["Philadelphia", "Pittsburgh", "Harrisburg", "Allentown"],
  "Rhode Island": ["Providence", "Warwick", "Cranston"],
  "South Carolina": ["Charleston", "Columbia", "Greenville"],
  "South Dakota": ["Sioux Falls", "Rapid City", "Pierre"],
  Tennessee: ["Nashville", "Memphis", "Knoxville", "Chattanooga"],
  Texas: ["Houston", "Dallas", "Austin", "San Antonio", "Fort Worth"],
  Utah: ["Salt Lake City", "Provo", "Ogden"],
  Vermont: ["Burlington", "Montpelier", "Rutland"],
  Virginia: ["Richmond", "Virginia Beach", "Arlington", "Norfolk"],
  Washington: ["Seattle", "Spokane", "Tacoma", "Olympia"],
  "West Virginia": ["Charleston", "Huntington", "Morgantown"],
  Wisconsin: ["Milwaukee", "Madison", "Green Bay"],
  Wyoming: ["Cheyenne", "Casper", "Laramie"]
};

const initialLocation = {
  country: "United States",
  state: "Colorado",
  city: ""
};

function formatDuration(hours) {
  if (hours == null || Number.isNaN(Number(hours))) return "N/A";
  const totalMinutes = Math.round(Number(hours) * 60);
  const days = Math.floor(totalMinutes / 1440);
  const remainingHours = Math.floor((totalMinutes % 1440) / 60);
  const minutes = totalMinutes % 60;

  if (days > 0) return `${days}d ${remainingHours}h ${minutes}m`;
  if (remainingHours > 0) return `${remainingHours}h ${minutes}m`;
  return `${minutes} min`;
}

function riskName(value) {
  return String(value || "unknown")
    .toLowerCase()
    .replaceAll("_", " ")
    .replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function riskClass(value) {
  const risk = String(value || "unknown").toLowerCase().replaceAll(" ", "_");
  return ["low", "moderate", "high", "severe", "no_travel"].includes(risk)
    ? risk
    : "unknown";
}

function getCheckpointRisk(checkpoint) {
  return (
    checkpoint?.risk?.overall_risk ||
    checkpoint?.risk?.risk_level ||
    checkpoint?.risk?.overall ||
    checkpoint?.overall_risk ||
    checkpoint?.risk_level ||
    "unknown"
  );
}

function getWeatherValue(checkpoint, key) {
  return checkpoint?.weather?.[key] ?? checkpoint?.[key] ?? null;
}

function getForecastForHour(checkpoint, hour) {
  return (
    checkpoint?.hourly_forecast?.find(
      (item) => item.offset_hours === hour
    ) || null
  );
}

function getRouteMetrics(item) {
  return item?.score || item?.metrics || item?.summary || {};
}

function RiskBadge({ risk }) {
  return (
    <span className={`risk-badge risk-${riskClass(risk)}`}>
      {riskName(risk)}
    </span>
  );
}

function Metric({ label, value, suffix = "" }) {
  return (
    <div className="metric">
      <span className="metric-label">{label}</span>
      <strong>{value ?? "N/A"}{suffix}</strong>
    </div>
  );
}

function App() {
  const dateInputRef = useRef(null);

  const [origin, setOrigin] = useState({ ...initialLocation });
  const [destination, setDestination] = useState({ ...initialLocation });

  const [formData, setFormData] = useState({
    departure_date: "",
    departure_hour: "12",
    departure_minute: "00",
    departure_ampm: "PM",
    load_weight: "",
    interval_miles: "25"
  });

  const [results, setResults] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [selectedForecastHour, setSelectedForecastHour] = useState(0);

  const handleFormChange = (event) => {
    setFormData((previous) => ({
      ...previous,
      [event.target.name]: event.target.value
    }));
  };

  const handleLocationChange = (setter, location, field, value) => {
    setter({
      ...location,
      [field]: value,
      ...(field === "country" || field === "state" ? { city: "" } : {})
    });
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setLoading(true);
    setError("");
    setResults(null);

    try {
      if (!origin.city.trim() || !destination.city.trim()) {
        throw new Error("Please enter both origin and destination cities.");
      }

      if (!formData.departure_date) {
        throw new Error("Please select a departure date.");
      }

      if (origin.city.trim().toLowerCase() === destination.city.trim().toLowerCase()
          && origin.state === destination.state) {
        throw new Error("Origin and destination must be different.");
      }

      const hour = Number(formData.departure_hour);
      const hour24 = formData.departure_ampm === "PM"
        ? (hour % 12) + 12
        : hour % 12;

      const localDateTime =
        `${formData.departure_date}T` +
        `${String(hour24).padStart(2, "0")}:` +
        `${formData.departure_minute}`;

      const departureDateTime = new Date(localDateTime);

      if (Number.isNaN(departureDateTime.getTime())) {
        throw new Error("Please select a valid departure date and time.");
      }

      const originText = `${origin.city}, ${origin.state}, ${origin.country}`;
      const destinationText =
        `${destination.city}, ${destination.state}, ${destination.country}`;

      const response = await fetch(
        `${API_BASE_URL}/api/routes/analyze/`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            origin: originText,
            destination: destinationText,
            departure_time: departureDateTime.toISOString(),
            load_weight: Number(formData.load_weight),
            interval_miles: Number(formData.interval_miles)
          })
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.message || data.error || "Unable to analyze routes."
        );
      }

      setResults(data);
    } catch (err) {
      setError(err.message || "Something went wrong.");
    } finally {
      setLoading(false);
    }
  };

  const routeItems = results?.routes || [];
  const recommended = results?.recommended_route || routeItems[0] || null;

  const recommendedId =
    recommended?.route?.route_id ?? recommended?.route_id;

  const recommendedItem =
    routeItems.find((item) =>
      (item?.route?.route_id ?? item?.route_id) === recommendedId
    ) || recommended;

  const recommendedRoute = recommendedItem?.route || recommendedItem;
  const checkpoints = recommendedItem?.checkpoints || recommended?.checkpoints || [];

  const mapRoutes = routeItems.length
    ? routeItems
    : recommendedItem
      ? [recommendedItem]
      : [];

  const riskCounts = checkpoints.reduce((counts, checkpoint) => {
    const risk = riskClass(getCheckpointRisk(checkpoint));
    counts[risk] = (counts[risk] || 0) + 1;
    return counts;
  }, {});

  const routeOrigin = results?.origin;
  const routeDestination = results?.destination;

  return (
    <div className="app">
      <header className="header">
        <div className="brand">
          <div className="brand-mark">S</div>
          <div>
            <h1>Spotter</h1>
            <p>Weather-Aware Truck Routing</p>
          </div>
        </div>
        <span className="header-pill">
          <span className="live-dot" /> Routing Dashboard
        </span>
      </header>

      <main className="dashboard">
        <section className="welcome">
          <div>
            <span className="eyebrow">SMART FLEET ROUTING</span>
            <h2>Plan a safer journey.</h2>
            <p>
              Compare truck routes, evaluate forecast weather risks,
              and make more informed travel decisions.
            </p>
          </div>
          <div className="welcome-icon">↗</div>
        </section>

        <section className="form-card">
          <div className="section-heading">
            <div>
              <span className="eyebrow">ROUTE CONFIGURATION</span>
              <h2>Trip Details</h2>
            </div>
            <span className="step-label">01 / PLAN YOUR TRIP</span>
          </div>

          <form onSubmit={handleSubmit}>
            <h3 className="location-heading">
              <span className="location-dot origin-dot" /> Origin Location
            </h3>

            <div className="form-grid">
              <label>
                Country
                <select
                  value={origin.country}
                  onChange={(e) => handleLocationChange(
                    setOrigin, origin, "country", e.target.value
                  )}
                >
                  {countries.map((country) => (
                    <option key={country} value={country}>{country}</option>
                  ))}
                </select>
              </label>

              <label>
                State
                <select
                  value={origin.state}
                  onChange={(e) => handleLocationChange(
                    setOrigin, origin, "state", e.target.value
                  )}
                  required
                >
                  <option value="">Select state</option>
                  {states.map((state) => (
                    <option key={state} value={state}>{state}</option>
                  ))}
                </select>
              </label>

              <label>
                City
                <input
                  type="text"
                  list="origin-city-options"
                  value={origin.city}
                  onChange={(e) => handleLocationChange(
                    setOrigin, origin, "city", e.target.value
                  )}
                  placeholder="Search origin city"
                  required
                />
                <datalist id="origin-city-options">
                  {(citiesByState[origin.state] || []).map((city) => (
                    <option key={city} value={city} />
                  ))}
                </datalist>
              </label>
            </div>

            <h3 className="location-heading">
              <span className="location-dot destination-dot" /> Destination Location
            </h3>

            <div className="form-grid">
              <label>
                Country
                <select
                  value={destination.country}
                  onChange={(e) => handleLocationChange(
                    setDestination, destination, "country", e.target.value
                  )}
                >
                  {countries.map((country) => (
                    <option key={country} value={country}>{country}</option>
                  ))}
                </select>
              </label>

              <label>
                State
                <select
                  value={destination.state}
                  onChange={(e) => handleLocationChange(
                    setDestination, destination, "state", e.target.value
                  )}
                  required
                >
                  <option value="">Select state</option>
                  {states.map((state) => (
                    <option key={state} value={state}>{state}</option>
                  ))}
                </select>
              </label>

              <label>
                City
                <input
                  type="text"
                  list="destination-city-options"
                  value={destination.city}
                  onChange={(e) => handleLocationChange(
                    setDestination, destination, "city", e.target.value
                  )}
                  placeholder="Search destination city"
                  required
                />
                <datalist id="destination-city-options">
                  {(citiesByState[destination.state] || []).map((city) => (
                    <option key={city} value={city} />
                  ))}
                </datalist>
              </label>
            </div>

            <h3 className="location-heading">
              <span className="location-dot details-dot" /> Departure & Truck Details
            </h3>

            <div className="form-grid">
              <label>
                Departure Date
                <div className="date-picker-row">
                  <input
                    ref={dateInputRef}
                    type="date"
                    name="departure_date"
                    value={formData.departure_date}
                    onChange={handleFormChange}
                    required
                  />
                  <button
                    type="button"
                    className="calendar-button"
                    onClick={() => {
                      if (dateInputRef.current?.showPicker) {
                        dateInputRef.current.showPicker();
                      } else {
                        dateInputRef.current?.focus();
                      }
                    }}
                  >
                    Calendar
                  </button>
                </div>
              </label>

              <label>
                Departure Time
                <div className="time-picker-row">
                  <select
                    name="departure_hour"
                    value={formData.departure_hour}
                    onChange={handleFormChange}
                  >
                    {Array.from({ length: 12 }, (_, i) => {
                      const hour = String(i + 1);
                      return <option key={hour} value={hour}>{hour}</option>;
                    })}
                  </select>
                  <span>:</span>
                  <select
                    name="departure_minute"
                    value={formData.departure_minute}
                    onChange={handleFormChange}
                  >
                    {Array.from({ length: 60 }, (_, i) => {
                      const minute = String(i).padStart(2, "0");
                      return <option key={minute} value={minute}>{minute}</option>;
                    })}
                  </select>
                  <select
                    name="departure_ampm"
                    value={formData.departure_ampm}
                    onChange={handleFormChange}
                  >
                    <option value="AM">AM</option>
                    <option value="PM">PM</option>
                  </select>
                </div>
              </label>

              <label>
                Truck Load Weight (lbs)
                <input
                  type="number"
                  name="load_weight"
                  value={formData.load_weight}
                  onChange={handleFormChange}
                  placeholder="e.g. 25000"
                  min="0"
                  required
                />
              </label>

              <label>
                Weather Checkpoint Interval
                <select
                  name="interval_miles"
                  value={formData.interval_miles}
                  onChange={handleFormChange}
                >
                  <option value="10">Every 10 miles</option>
                  <option value="25">Every 25 miles</option>
                  <option value="50">Every 50 miles</option>
                </select>
              </label>
            </div>

            <div className="form-actions">
              <button type="submit" className="analyze-button" disabled={loading}>
                {loading ? "Analyzing your route..." : "Analyze Routes"}
                {!loading && <span> →</span>}
              </button>
            </div>
          </form>
        </section>

        {error && (
          <section className="error-panel">
            <strong>Route analysis could not be completed</strong>
            <p>{error}</p>
          </section>
        )}

        {loading && (
          <section className="loading-panel">
            <div className="loader" />
            <h3>Analyzing your journey</h3>
            <p>Checking route options, estimated travel times and weather conditions.</p>
          </section>
        )}

        {results && !loading && (
          <div className="results-area">
            <div className="results-title-row">
              <div>
                <span className="eyebrow">YOUR JOURNEY OVERVIEW</span>
                <h2>Route Analysis</h2>
                <p>
                  {routeOrigin?.name || "Origin"} <span>→</span>{" "}
                  {routeDestination?.name || "Destination"}
                </p>
              </div>
              <span className="success-pill">
                <span className="live-dot" /> Analysis complete
              </span>
            </div>

            {recommendedRoute && (
              <section className="recommended-card">
                <div className="recommended-top">
                  <div>
                    <span className="recommended-label">★ RECOMMENDED ROUTE</span>
                    <h2>Route {recommendedItem?.rank || recommended?.rank || 1}</h2>
                    <p>Best available option based on the route analysis.</p>
                  </div>
                  <RiskBadge
                    risk={
                      checkpoints.length
                        ? checkpoints.reduce((worst, point) => {
                            const order = ["low", "moderate", "high", "severe", "no_travel"];
                            const current = riskClass(getCheckpointRisk(point));
                            return order.indexOf(current) > order.indexOf(worst)
                              ? current
                              : worst;
                          }, "low")
                        : "unknown"
                    }
                  />
                </div>

                <div className="recommended-metrics">
                  <Metric
                    label="TOTAL DISTANCE"
                    value={Number(recommendedRoute.distance_miles || 0).toLocaleString("en-US", {
                      maximumFractionDigits: 1
                    })}
                    suffix=" mi"
                  />
                  <Metric
                    label="ESTIMATED DURATION"
                    value={formatDuration(recommendedRoute.duration_hours)}
                  />
                  <Metric
                    label="WEATHER CHECKPOINTS"
                    value={checkpoints.length}
                  />
                  <Metric
                    label="TRUCK LOAD"
                    value={results.load_weight_lb ?? "N/A"}
                    suffix=" lbs"
                  />
                </div>
              </section>
            )}

            <section className="route-comparison">
              <div className="section-heading">
                <div>
                  <span className="eyebrow">AVAILABLE OPTIONS</span>
                  <h2>Route Comparison</h2>
                </div>
                <span className="route-count">
                  {routeItems.length} route{routeItems.length === 1 ? "" : "s"} found
                </span>
              </div>

              {routeItems.length > 0 ? (
                <div className="route-cards">
                  {routeItems.map((item, index) => {
                    const route = item.route || item;
                    const metrics = getRouteMetrics(item);
                    const isRecommended =
                      (route.route_id ?? item.rank) === recommendedId ||
                      item.rank === recommended?.rank;

                    const routeCheckpoints = item.checkpoints || [];
                    const routeRisk = routeCheckpoints.length
                      ? routeCheckpoints.some((cp) =>
                          riskClass(getCheckpointRisk(cp)) === "no_travel"
                        )
                        ? "no_travel"
                        : routeCheckpoints.some((cp) =>
                            riskClass(getCheckpointRisk(cp)) === "severe"
                          )
                          ? "severe"
                          : routeCheckpoints.some((cp) =>
                              riskClass(getCheckpointRisk(cp)) === "high"
                            )
                            ? "high"
                            : routeCheckpoints.some((cp) =>
                                riskClass(getCheckpointRisk(cp)) === "moderate"
                              )
                              ? "moderate"
                              : "low"
                      : "unknown";

                    return (
                      <article
                        className={`route-card ${isRecommended ? "route-card-recommended" : ""}`}
                        key={route.route_id ?? index}
                      >
                        <div className="route-card-top">
                          <div>
                            <span className="route-card-kicker">
                              {isRecommended ? "RECOMMENDED" : `OPTION ${item.rank || index + 1}`}
                            </span>
                            <h3>Route {item.rank || index + 1}</h3>
                          </div>
                          {isRecommended && <span className="best-tag">Best choice</span>}
                        </div>

                        <div className="route-card-stats">
                          <div>
                            <span>Distance</span>
                            <strong>{route.distance_miles ?? "N/A"} mi</strong>
                          </div>
                          <div>
                            <span>Travel time</span>
                            <strong>{formatDuration(route.duration_hours)}</strong>
                          </div>
                        </div>

                        <div className="route-risk-row">
                          <span>Weather risk</span>
                          <RiskBadge risk={routeRisk} />
                        </div>

                        <div className="route-card-extra">
                          <span>High-risk miles</span>
                          <strong>{metrics.high_miles ?? "N/A"}</strong>
                          <span>Severe-risk miles</span>
                          <strong>{metrics.severe_miles ?? "N/A"}</strong>
                        </div>
                      </article>
                    );
                  })}
                </div>
              ) : (
                <p className="empty-note">No route alternatives were returned.</p>
              )}
            </section>


            <section className="weather-timeline">
              <div className="section-heading">
                <div>
                  <span className="eyebrow">FORECAST TIMELINE</span>
                  <h2>Weather Heatmap</h2>
                  <p className="section-description">
                    Explore weather risks along your recommended route.
                  </p>
                </div>

                <span className="route-count">
                  Hour +{selectedForecastHour}
                </span>
              </div>

              <div className="forecast-slider">
                <label htmlFor="forecast-hour">
                  Forecast time: <strong>{selectedForecastHour} hours</strong>
                </label>

                <input
                  id="forecast-hour"
                  type="range"
                  min="0"
                  max="48"
                  step="1"
                  value={selectedForecastHour}
                  onChange={(event) =>
                    setSelectedForecastHour(Number(event.target.value))
                  }
                />

                <div className="slider-labels">
                  <span>Departure (0h)</span>
                  <span>24 hours</span>
                  <span>48 hours</span>
                </div>
              </div>

              <h3>Weather risk along the route</h3>

              <div className="heatmap-grid">
                {checkpoints.map((checkpoint, index) => {
                  const forecast = getForecastForHour(
                    checkpoint,
                    selectedForecastHour
                  );

                  const risk = forecast?.risk?.overall_risk || "unknown";

                  return (
                    <div className="heatmap-cell" key={checkpoint.checkpoint_number ?? index}>
                      <span>Checkpoint {checkpoint.checkpoint_number ?? index + 1}</span>

                      <div className={`heatmap-risk risk-${riskClass(risk)}`}>
                        {riskName(risk)}
                      </div>

                      <small>
                        {checkpoint.distance_from_start_miles ?? "—"} miles
                      </small>
                    </div>
                  );
                })}
              </div>
            </section>


            <section className="map-section">
              <div className="section-heading">
                <div>
                  <span className="eyebrow">GEOGRAPHIC OVERVIEW</span>
                  <h2>Route Map</h2>
                </div>
                <span className="map-caption">Recommended route highlighted</span>
              </div>

              <RouteMap
                routes={mapRoutes}
                origin={routeOrigin}
                destination={routeDestination}
                selectedHour={selectedForecastHour}
              />
              <div className="map-legend">
                <span><i className="legend-line recommended-line" /> Recommended route</span>
                <span><i className="legend-line alternative-line" /> Alternative route</span>
                <span><i className="legend-dot" /> Weather checkpoint</span>
              </div>
            </section>

            <section className="weather-section">
              <div className="section-heading">
                <div>
                  <span className="eyebrow">WEATHER INTELLIGENCE</span>
                  <h2>Checkpoint Weather</h2>
                  <p className="section-description">
                    Forecast conditions along the recommended route.
                  </p>
                </div>
                <span className="route-count">
                  {checkpoints.length} checkpoints
                </span>
              </div>

              <div className="risk-summary">
                {[
                  ["low", "Low"],
                  ["moderate", "Moderate"],
                  ["high", "High"],
                  ["severe", "Severe"],
                  ["no_travel", "No Travel"]
                ].map(([key, label]) => (
                  <div className="risk-summary-item" key={key}>
                    <span className={`risk-dot risk-dot-${key}`} />
                    <span>{label}</span>
                    <strong>{riskCounts[key] || 0}</strong>
                  </div>
                ))}
              </div>

              {checkpoints.length > 0 ? (
                <div className="checkpoint-list">
                  {checkpoints.map((checkpoint, index) => {
                  const forecast = getForecastForHour(
                    checkpoint,
                    selectedForecastHour
                  );

                  const risk = forecast
                    ? forecast.risk?.overall_risk || "unknown"
                    : getCheckpointRisk(checkpoint);

                  const weather = forecast || checkpoint.weather || {};

                  const wind = weather.wind_mph ?? null;
                  const rain = weather.rain_in_hr ?? null;
                  const snow = weather.snow_in_hr ?? null;

                    return (
                      <article
                        className="checkpoint-card"
                        key={checkpoint.checkpoint_number ?? index}
                      >
                        <div className="checkpoint-heading">
                          <div>
                            <span className="checkpoint-number">
                              CHECKPOINT {checkpoint.checkpoint_number ?? index + 1}
                            </span>
                            <h3>
                              {checkpoint.distance_from_start_miles ?? "—"} miles
                              <small> from start</small>
                            </h3>
                          </div>
                          <RiskBadge risk={risk} />
                        </div>

                        <div className="checkpoint-weather">
                          <div>
                            <span className="weather-symbol">〰</span>
                            <span>Wind</span>
                            <strong>{wind == null ? "N/A" : `${wind} mph`}</strong>
                          </div>
                          <div>
                            <span className="weather-symbol">☂</span>
                            <span>Rain</span>
                            <strong>{rain == null ? "N/A" : `${rain} in/hr`}</strong>
                          </div>
                          <div>
                            <span className="weather-symbol">❄</span>
                            <span>Snow</span>
                            <strong>{snow == null ? "N/A" : `${snow} in/hr`}</strong>
                          </div>
                        </div>

                        <div className="checkpoint-time">
                          <span>Estimated arrival</span>
                          <strong>
                            {checkpoint.arrival_time
                              ? new Date(checkpoint.arrival_time).toLocaleString()
                              : "Not available"}
                          </strong>
                        </div>
                      </article>
                    );
                  })}
                </div>
              ) : (
                <p className="empty-note">
                  No checkpoint weather details were returned for this route.
                </p>
              )}
            </section>

            <p className="results-footnote">
              Weather risk is based on the forecast data and truck load rules
              used by the route analysis service. Always check current road
              conditions before departure.
            </p>
          </div>
        )}

        {!results && !error && !loading && (
          <section className="empty-state">
            <div className="empty-state-icon">⌖</div>
            <h2>Your route analysis will appear here</h2>
            <p>
              Enter your trip details above and select Analyze Routes
              to view route options, weather risks and checkpoint information.
            </p>
          </section>
        )}
      </main>
    </div>
  );
}

export default App;
