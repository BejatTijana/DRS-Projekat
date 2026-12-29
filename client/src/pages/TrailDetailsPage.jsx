import { useEffect, useState } from "react";

import {
    Link,
    useParams,
    useNavigate
} from "react-router-dom";

import api from "../services/api";
import { getImageUrl } from "../services/images";
import { useAuth } from "../context/AuthContext";

import TrailComments from "../components/TrailComments";
import TrailInteractions from "../components/TrailInteractions";
import TrailMap from "../components/TrailMap";
import TrailCrossings from "../components/TrailCrossings";
import TrailWeather from "../components/TrailWeather";
import TrailFollow from "../components/TrailFollow";

import "./TrailDetailsPage.css";

import {
    Route,
    TrendingUp,
    Mountain,
    Clock,
    Activity
} from "lucide-react";

const difficultyNames = {
    easy: "Laka",
    medium: "Srednja",
    demanding: "Zahtjevna"
};

const trailTypeNames = {
    circular: "Kružna",
    "one-way": "Jednosmjerna",
    summit: "Uspon na vrh",
    ridge: "Grebenska",
    riverside: "Staza uz rijeku",
    other: "Ostalo"
};

const tags = [
    ["is_marked", "Markirana staza"],
    ["has_water_source", "Izvor vode"],
    ["has_mountain_hut", "Planinarski dom"],
    ["child_friendly", "Pogodno za djecu"],
    ["pets_allowed", "Dozvoljeni kućni ljubimci"]
];

export default function TrailDetailsPage() {
    const { id } = useParams();
    const navigate = useNavigate();
    const { user } = useAuth();

    const [trail, setTrail] = useState(null);
    const [loading, setLoading] = useState(true);
    const [deleting, setDeleting] = useState(false);
    const [error, setError] = useState("");

    useEffect(() => {
        let active = true;

        setLoading(true);
        setError("");
        setTrail(null);

        async function loadTrail() {
            try {
                const response = await api.get(
                    `/trails/${id}`
                );

                if (active) {
                    setTrail(response.data);
                }

            } catch (error) {
                if (active) {
                    setError(
                        error.response?.data?.message ||
                        "Staza nije pronađena."
                    );
                }
            } finally {
                if (active) {
                    setLoading(false);
                }
            }
        }

        loadTrail();

        return () => {
            active = false;
        };

    }, [id]);

    async function deleteTrail() {
        const confirmed = window.confirm(
            "Da li sigurno želiš da obrišeš ovu stazu?"
        );

        if (!confirmed) return;

        setDeleting(true);
        setError("");

        try {
            await api.delete(`/trails/${id}`);

            navigate("/trails", {
                replace: true
            });

        } catch (error) {
            setError(
                error.response?.data?.message ||
                "Brisanje staze nije uspjelo."
            );
        } finally {
            setDeleting(false);
        }
    }

    if (loading) {
        return (
            <main className="page-container">
                <p>Učitavanje staze...</p>
            </main>
        );
    }

    if (!trail) {
        return (
            <main className="page-container">
                <p className="error-message">
                    {error}
                </p>

                <Link to="/trails">
                    Povratak na staze
                </Link>
            </main>
        );
    }

    const isOwner =
        user.role === "author" &&
        user.id === trail.author_id;

    const details = [
        ["Tip staze", trailTypeNames[trail.trail_type] || trail.trail_type],
        ["Težina", difficultyNames[trail.difficulty]],
        ["Dužina", `${trail.distance_km} km`],
        ["Ukupan uspon", `${trail.elevation_gain_m} m`],
        ["Najviša tačka", `${trail.highest_point_m} m`],
        ["Geografska širina", trail.latitude],
        ["Geografska dužina", trail.longitude],
        ["Preporučena sezona", trail.recommended_season],
        ["Vrijeme polaska", trail.departure_time],
        ["Trajanje", `${trail.estimated_duration_minutes} min`],
        ["Veličina grupe", trail.recommended_group_size]
    ];

    return (
        <main className="page-container">
            <Link to="/trails">
                ← Povratak na staze
            </Link>

            <section className="panel">
                <h1>{trail.name}</h1>
                <h2>{trail.mountain_massif}</h2>

                <p>
                    <Link to={`/authors/${trail.author_id}`}>
                        Pogledaj profil autora
                    </Link>
                </p>

                {trail.image && (
                    <img
                        className="trail-detail-image"
                        src={getImageUrl(trail.image)}
                        alt={trail.name}
                    />
                )}

                {error && (
                    <p className="error-message">
                        {error}
                    </p>
                )}

                {isOwner && (
                    <div className="trail-owner-actions">
                        <Link
                            className="primary-button"
                            to={`/trails/${trail.id}/edit`}
                        >
                            Uredi stazu
                        </Link>

                        <button
                            className="danger-button"
                            onClick={deleteTrail}
                            disabled={deleting}
                        >
                            Obriši stazu
                        </button>
                    </div>
                )}

                <div className="atlas-trail-metrics">
                    {[
                        [Route, trail.distance_km, "km", "Dužina staze"],
                        [TrendingUp, trail.elevation_gain_m, "m", "Ukupan uspon"],
                        [Mountain, trail.highest_point_m, "m", "Najviša tačka"],
                        [Clock, trail.estimated_duration_minutes, "min", "Trajanje"],
                        [Activity, difficultyNames[trail.difficulty], "", "Težina"]
                    ].map(([Icon, value, unit, label]) => (
                        <div className="atlas-metric" key={label}>
                            <Icon
                                size={32}
                                strokeWidth={1.5}
                                className="atlas-metric-icon"
                                aria-hidden="true"
                            />

                            <div className="atlas-metric-value">
                                {value} <small>{unit}</small>
                            </div>

                            <span className="atlas-metric-label">
                                {label}
                            </span>
                        </div>
                    ))}
                </div>

                <h2>Informacije o stazi</h2>

                <div className="trail-detail-grid">
                    {details.map(([label, value]) => (
                        <div
                            className="trail-detail-item"
                            key={label}
                        >
                            <span>{label}</span>
                            <strong>{value}</strong>
                        </div>
                    ))}
                </div>

                <div className="trail-tags">
                    {tags
                        .filter(([key]) => trail[key])
                        .map(([key, label]) => (
                            <span key={key}>
                                {label}
                            </span>
                        ))
                    }
                </div>
            </section>

            <section className="panel">
                <h2>Potrebna oprema</h2>

                <p className="preserved-text">
                    {trail.equipment}
                </p>
            </section>

            <section className="panel">
                <h2>Opis rute</h2>

                <p className="preserved-text">
                    {trail.route_description}
                </p>
            </section>

            <TrailMap trails={[trail]} />

            <TrailWeather
                key={`weather-${trail.id}`}
                trail={trail}
            />

            <TrailFollow
                key={`follow-${trail.id}`}
                trail={trail}
            />

            <TrailCrossings
                key={`crossings-${trail.id}`}
                trail={trail}
            />

            <TrailInteractions
                key={`interactions-${trail.id}`}
                trail={trail}
            />

            <TrailComments
                key={trail.id}
                trail={trail}
            />
        </main>
    );
}
