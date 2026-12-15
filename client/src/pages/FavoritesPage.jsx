import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import api from "../services/api";
import { getImageUrl } from "../services/images";

import "./TrailsPage.css";

export default function FavoritesPage() {
    const [trails, setTrails] = useState([]);
    const [loading, setLoading] = useState(true);
    const [busy, setBusy] = useState(false);
    const [error, setError] = useState("");

    useEffect(() => {
        let active = true;

        async function loadFavorites() {
            try {
                const response = await api.get(
                    "/users/me/favorites"
                );

                if (active) {
                    setTrails(response.data);
                }

            } catch (error) {
                if (active) {
                    setError(
                        error.response?.data?.message ||
                        "Učitavanje omiljenih staza nije uspjelo."
                    );
                }
            } finally {
                if (active) {
                    setLoading(false);
                }
            }
        }

        loadFavorites();

        return () => {
            active = false;
        };
    }, []);

    async function removeFavorite(trailId) {
        setBusy(true);
        setError("");

        try {
            await api.delete(
                `/trails/${trailId}/favorite`
            );

            setTrails(previous =>
                previous.filter(
                    trail => trail.id !== trailId
                )
            );

        } catch (error) {
            setError(
                error.response?.data?.message ||
                "Uklanjanje staze nije uspjelo."
            );
        } finally {
            setBusy(false);
        }
    }

    return (
        <main className="page-container">
            <h1>Moje omiljene staze</h1>

            {error && (
                <p className="error-message">
                    {error}
                </p>
            )}

            {loading ? (
                <p>Učitavanje...</p>
            ) : trails.length === 0 ? (
                <section className="panel">
                    <p>
                        Još nemaš omiljenih staza.
                    </p>

                    <Link to="/trails">
                        Pregledaj staze
                    </Link>
                </section>
            ) : (
                <div className="trails-grid">
                    {trails.map(trail => (
                        <article
                            key={trail.id}
                            className="trail-card"
                        >
                            {trail.image ? (
                                <img
                                    className="trail-image"
                                    src={getImageUrl(trail.image)}
                                    alt={trail.name}
                                />
                            ) : (
                                <div className="trail-image-placeholder">
                                    Planinarska staza
                                </div>
                            )}

                            <div className="trail-card-content">
                                <h2>{trail.name}</h2>

                                <p>{trail.mountain_massif}</p>

                                <p>
                                    Dužina: {trail.distance_km} km
                                </p>

                                <p>
                                    Uspon: {trail.elevation_gain_m} m
                                </p>

                                <p>
                                    <Link to={`/trails/${trail.id}`}>
                                        Pogledaj detalje
                                    </Link>
                                </p>

                                <button
                                    className="primary-button"
                                    onClick={() =>
                                        removeFavorite(trail.id)
                                    }
                                    disabled={busy}
                                >
                                    Ukloni iz omiljenih
                                </button>
                            </div>
                        </article>
                    ))}
                </div>
            )}
        </main>
    );
}