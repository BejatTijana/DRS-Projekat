import { useEffect } from "react";
import { Link } from "react-router-dom";
import {
    MapContainer,
    TileLayer,
    Marker,
    Popup,
    useMap
} from "react-leaflet";

import L from "leaflet";
import "leaflet/dist/leaflet.css";
import "./TrailMap.css";

const difficultyNames = {
    easy: "Laka",
    medium: "Srednja",
    demanding: "Zahtjevna"
};

const difficultyColors = {
    easy: "#52796f",
    medium: "#b58a48",
    demanding: "#a34e3c"
};

function createMarkerIcon(difficulty) {
    const color = difficultyColors[difficulty] || "#344e41";

    return L.divIcon({
        className: "trag-map-marker",
        html: `
            <div style="background:${color}">
                <svg viewBox="0 0 24 24"
                     width="22" height="22"
                     fill="none" stroke="white"
                     stroke-width="1.7">
                    <path d="M2 20L9 7L13 14L16 10L22 20Z"/>
                    <path d="M6 13L9 15L11 12"/>
                </svg>
            </div>
        `,
        iconSize: [38, 38],
        iconAnchor: [19, 38],
        popupAnchor: [0, -38]
    });
}

function FitMap({ trails }) {
    const map = useMap();

    useEffect(() => {
        if (trails.length === 1) {
            map.setView(
                [trails[0].latitude, trails[0].longitude],
                12
            );
        } else if (trails.length > 1) {
            map.fitBounds(
                trails.map(trail => [
                    trail.latitude,
                    trail.longitude
                ]),
                {
                    padding: [40, 40],
                    maxZoom: 12
                }
            );
        }
    }, [map, trails]);

    return null;
}

export default function TrailMap({ trails = [] }) {
    const validTrails = trails.filter(trail =>
        Number.isFinite(trail.latitude) &&
        Number.isFinite(trail.longitude) &&
        Math.abs(trail.latitude) <= 90 &&
        Math.abs(trail.longitude) <= 180
    );

    if (validTrails.length === 0) {
        return null;
    }

    return (
        <section className="trag-map-section">
            <div className="trag-map-heading">
                <div>
                    <span className="trag-map-eyebrow">
                        TRAG. / ATLAS
                    </span>

                    <h2>Istraži planine na mapi</h2>

                    <p>
                        Otkrij lokacije najviših tačaka
                        planinarskih staza.
                    </p>
                </div>

                <span className="trag-map-count">
                    {validTrails.length} lokacija
                </span>
            </div>

            <MapContainer
                center={[44.1, 20.8]}
                zoom={7}
                scrollWheelZoom={false}
                className="trag-leaflet-map"
            >
                <TileLayer
                    attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
                    url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
                />

                <FitMap trails={validTrails} />

                {validTrails.map(trail => (
                    <Marker
                        key={trail.id}
                        position={[
                            trail.latitude,
                            trail.longitude
                        ]}
                        icon={createMarkerIcon(trail.difficulty)}
                    >
                        <Popup>
                            <div className="trag-map-popup">
                                <small>
                                    {trail.mountain_massif}
                                </small>

                                <h3>{trail.name}</h3>

                                <p>
                                    {difficultyNames[trail.difficulty]}
                                    {" · "}
                                    {trail.distance_km} km
                                </p>

                                <p>
                                    Najviša tačka:
                                    {" "}
                                    {trail.highest_point_m} m
                                </p>

                                <Link to={`/trails/${trail.id}`}>
                                    Pogledaj detalje →
                                </Link>
                            </div>
                        </Popup>
                    </Marker>
                ))}
            </MapContainer>

            <div className="trag-map-legend">
                {Object.entries(difficultyNames).map(
                    ([key, name]) => (
                        <span key={key}>
                            <i style={{
                                background: difficultyColors[key]
                            }} />
                            {name}
                        </span>
                    )
                )}
            </div>

            <p className="trag-map-note">
                Oznake predstavljaju najviše tačke staza,
                a ne kompletne planinarske rute.
            </p>
        </section>
    );
}