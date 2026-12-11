
import {
  MapContainer,
  TileLayer,
  Polyline,
  Marker,
  Popup,
  useMap,
} from "react-leaflet";

import { useEffect } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";

// Colors for weather risk levels
function createCheckpointIcon(risk) {
  const colors = {
    low: "#16a34a",
    moderate: "#eab308",
    high: "#f97316",
    severe: "#dc2626",
    no_travel: "#7f1d1d",
  };

  const color = colors[(risk || "").toLowerCase()] || "#64748b";

  return L.divIcon({
    className: "",
    html: `
      <div style="
        width: 10px;
        height: 10px;
        background: ${color};
        border: 2px solid white;
        border-radius: 50%;
        box-shadow: 0 1px 4px rgba(0,0,0,0.45);
      "></div>
    `,
    iconSize: [14, 14],
    iconAnchor: [7, 7],
  });
}

const startIcon = L.divIcon({
  className: "",
  html: `<div style="width:16px;height:16px;background:#16a34a;border:3px solid white;border-radius:50%;box-shadow:0 1px 5px rgba(0,0,0,0.4);"></div>`,
  iconSize: [22, 22],
  iconAnchor: [11, 11],
});

const destinationIcon = L.divIcon({
  className: "",
  html: `<div style="width:16px;height:16px;background:#dc2626;border:3px solid white;border-radius:50%;box-shadow:0 1px 5px rgba(0,0,0,0.4);"></div>`,
  iconSize: [22, 22],
  iconAnchor: [11, 11],
});

function MapBounds({ routes }) {
  const map = useMap();

  useEffect(() => {
    const coordinates = routes.flatMap((item) =>
      (item.route?.geometry || []).map(([lng, lat]) => [lat, lng])
    );

    if (coordinates.length > 0) {
      map.fitBounds(coordinates, { padding: [35, 35] });
    }
  }, [routes, map]);

  return null;
}

function RouteMap({
  routes = [],
  origin,
  destination,
  selectedHour = 0,
}) {
  const validRoutes = routes.filter(
    (item) =>
      Array.isArray(item.route?.geometry) &&
      item.route.geometry.length > 0
  );

  if (!validRoutes.length) {
    return <p>No route geometry is available to display.</p>;
  }

  const recommendedRoute =
    validRoutes.find((item) => item.rank === 1) || validRoutes[0];

  const center = [
    origin?.latitude ?? 39.7,
    origin?.longitude ?? -104.8,
  ];

  return (
    <div className="route-map">
      <MapContainer
        center={center}
        zoom={9}
        scrollWheelZoom={true}
        style={{ height: "500px", width: "100%" }}
      >
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />

        <MapBounds routes={validRoutes} />

        {/* Display all route alternatives */}
        {validRoutes.map((item) => {
          const isRecommended =
            item.route.route_id === recommendedRoute.route.route_id;

          const positions = item.route.geometry.map(
            ([lng, lat]) => [lat, lng]
          );

          return (
            <Polyline
              key={item.route.route_id}
              positions={positions}
              pathOptions={{
                color: isRecommended ? "#1677e8" : "#8995a5",
                weight: isRecommended ? 6 : 3,
                opacity: isRecommended ? 0.95 : 0.55,
              }}
            >
              <Popup>
                <strong>
                  {isRecommended ? "Recommended Route" : `Route ${item.rank}`}
                </strong>
                <br />
                Distance: {item.route.distance_miles} miles
                <br />
                Duration: {item.route.duration_hours} hours
              </Popup>
            </Polyline>
          );
        })}

        {/* Checkpoints use the selected forecast hour */}
        {recommendedRoute.checkpoints?.map((checkpoint) => {
          const forecast = checkpoint.hourly_forecast?.find(
            (item) => item.offset_hours === selectedHour
          );

          const weather = forecast || checkpoint.weather;
          const riskData = forecast?.risk || checkpoint.risk;
          const risk = riskData?.overall_risk || "unknown";

          return (
            <Marker
              key={checkpoint.checkpoint_number}
              position={[checkpoint.latitude, checkpoint.longitude]}
              icon={createCheckpointIcon(risk)}
            >
              <Popup>
                <strong>
                  Checkpoint {checkpoint.checkpoint_number}
                </strong>
                <br />
                Distance: {checkpoint.distance_from_start_miles} miles
                <br />
                Forecast: Hour {selectedHour}
                <br />
                Risk: {risk}
                <br />
                Wind: {weather?.wind_mph ?? "N/A"} mph
                <br />
                Rain: {weather?.rain_in_hr ?? "N/A"} in/hr
                <br />
                Snow: {weather?.snow_in_hr ?? "N/A"} in/hr
              </Popup>
            </Marker>
          );
        })}

        {/* Starting point */}
        {origin && (
          <Marker
            position={[origin.latitude, origin.longitude]}
            icon={startIcon}
          >
            <Popup>
              <strong>Start</strong>
              <br />
              {origin.name}
            </Popup>
          </Marker>
        )}

        {/* Destination */}
        {destination && (
          <Marker
            position={[destination.latitude, destination.longitude]}
            icon={destinationIcon}
          >
            <Popup>
              <strong>Destination</strong>
              <br />
              {destination.name}
            </Popup>
          </Marker>
        )}
      </MapContainer>

      <div className="map-legend">
        <span><i className="legend-dot start-dot" /> Start</span>
        <span><i className="legend-dot end-dot" /> Destination</span>
        <span><i className="legend-dot low-dot" /> Low risk</span>
        <span><i className="legend-dot moderate-dot" /> Moderate</span>
        <span><i className="legend-dot high-dot" /> High</span>
        <span><i className="legend-dot severe-dot" /> Severe</span>
      </div>
    </div>
  );
}

export default RouteMap;

  