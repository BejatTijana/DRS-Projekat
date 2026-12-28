import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import api from "../services/api";
import { getImageUrl } from "../services/images";
import { useAuth } from "../context/AuthContext";
import TrailMap from "../components/TrailMap";
import PopularTrails from "../components/PopularTrails";

import "./TrailsPage.css";

const difficultyNames = {
    easy: "Laka",
    medium: "Srednja",
    demanding: "Zahtjevna"
};

export default function TrailsPage() {
    const { user } = useAuth();

    const [trails, setTrails] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");
    const [search, setSearch] = useState("");
    const [view, setView] = useState("both");

    useEffect(() => {
        api.get("/trails")
            .then(response => {
                setTrails(response.data);
            })
            .catch(error => {
                setError(
                    error.response?.data?.message ||
                    "Staze nije moguće učitati."
                );
            })
            .finally(() => {
                setLoading(false);
            });
    }, []);

    const filteredTrails = trails.filter(trail => {
        const query = search.trim().toLowerCase();

        if (!query) return true;

        const words = `${trail.name} ${trail.mountain_massif}`
            .toLowerCase()
            .split(/[\s,.\-–—]+/);

        return query.split(/\s+/).every(term =>
            words.some(word => word.startsWith(term))
        );
    });
    
    return (
        <main className="page-container">
            <div className="trails-heading">
                <div>
                    <h1>Planinarske staze</h1>

                    <p>
                        Pronađite svoju sljedeću
                        planinarsku avanturu.
                    </p>
                </div>

                {user.role === "author" && (
                    <Link
                        to="/trails/new"
                        className="primary-button"
                    >
                        + Nova staza
                    </Link>
                )}
            </div>
            {!search.trim() && <PopularTrails />}
            <input
                className="trail-search"
                type="search"
                placeholder="Pretraži naziv ili planinu..."
                value={search}
                onChange={event =>
                    setSearch(event.target.value)
                }
            />

            <div className="trag-view-toolbar">
                <span>
                    {filteredTrails.length} pronađenih staza
                </span>

                <div className="trag-view-buttons">
                    {[
                        ["cards", "Kartice"],
                        ["map", "Mapa"],
                        ["both", "Sve"]
                    ].map(([value, label]) => (
                        <button
                            key={value}
                            type="button"
                            className={
                                view === value ? "active" : ""
                            }
                            aria-pressed={view === value}
                            onClick={() => setView(value)}
                        >
                            {label}
                        </button>
                    ))}
                </div>
            </div>

            {loading && <p>Učitavanje staza...</p>}

            {error && (
                <p className="error-message">{error}</p>
            )}

            {!loading && !error &&
                filteredTrails.length === 0 && (
                    <p>Nema pronađenih staza.</p>
                )
            }

            {!loading && !error && view !== "cards" && (
                <TrailMap trails={filteredTrails} />
            )}

            {view !== "map" && (
                <div className="trails-grid">
                    {filteredTrails.map(trail => (
                        <article
                            className="trail-card"
                            key={trail.id}
                        >
                            {trail.image ? (
                                <img
                                    className="trail-image"
                                    src={getImageUrl(trail.image)}
                                    alt={trail.name}
                                />
                            ) : (
                                <div className="trail-placeholder">
                                    Nema slike
                                </div>
                            )}

                            <div className="trail-card-content">
                                <p className="trail-mountain">
                                    {trail.mountain_massif}
                                </p>

                                <h2>{trail.name}</h2>

                                <p>
                                    Težina: {
                                        difficultyNames[
                                            trail.difficulty
                                        ]
                                    }
                                </p>

                                <div className="trail-stats">
                                    <span>
                                        {trail.distance_km} km
                                    </span>

                                    <span>
                                        ↑ {trail.elevation_gain_m} m
                                    </span>

                                    <span>
                                        {trail.estimated_duration_minutes} min
                                    </span>
                                </div>

                                <Link
                                    to={`/trails/${trail.id}`}
                                    className="primary-button"
                                >
                                    Pogledaj detalje
                                </Link>
                            </div>
                        </article>
                    ))}
                </div>
            )}
        </main>
    );
}