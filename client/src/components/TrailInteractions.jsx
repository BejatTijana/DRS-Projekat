import { useEffect, useState } from "react";

import api from "../services/api";
import { useAuth } from "../context/AuthContext";

import "./TrailInteractions.css";

export default function TrailInteractions({ trail }) {
    const { user } = useAuth();

    const [ratings, setRatings] = useState({
        average: 0,
        count: 0,
        ratings: []
    });

    const [selectedRating, setSelectedRating] =
        useState(0);

    const [favorite, setFavorite] = useState(false);
    const [loading, setLoading] = useState(true);
    const [busy, setBusy] = useState(false);
    const [error, setError] = useState("");
    const [success, setSuccess] = useState("");

    const canInteract =
        ["hiker", "author"].includes(user.role) &&
        user.id !== trail.author_id;

    useEffect(() => {
        let active = true;

        async function loadInteractions() {
            setLoading(true);
            setError("");

            try {
                const ratingsResponse = await api.get(
                    `/trails/${trail.id}/ratings`
                );

                if (!active) return;

                setRatings(ratingsResponse.data);

                const ownRating =
                    ratingsResponse.data.ratings.find(
                        rating => rating.user_id === user.id
                    );

                setSelectedRating(ownRating?.value || 0);

                if (canInteract) {
                    const favoritesResponse = await api.get(
                        "/users/me/favorites"
                    );

                    if (!active) return;

                    setFavorite(
                        favoritesResponse.data.some(
                            item => item.id === trail.id
                        )
                    );
                }

            } catch (error) {
                if (active) {
                    setError(
                        error.response?.data?.message ||
                        "Učitavanje ocjena nije uspjelo."
                    );
                }
            } finally {
                if (active) {
                    setLoading(false);
                }
            }
        }

        loadInteractions();

        return () => {
            active = false;
        };

    }, [trail.id, user.id, canInteract]);

    async function rateTrail(value) {
        setBusy(true);
        setError("");
        setSuccess("");

        try {
            await api.post(
                `/trails/${trail.id}/ratings`,
                { value }
            );

            setSelectedRating(value);

            const response = await api.get(
                `/trails/${trail.id}/ratings`
            );

            setRatings(response.data);

            setSuccess("Ocjena je uspješno sačuvana.");

        } catch (error) {
            setError(
                error.response?.data?.message ||
                "Ocjenjivanje nije uspjelo."
            );
        } finally {
            setBusy(false);
        }
    }

    async function toggleFavorite() {
        setBusy(true);
        setError("");
        setSuccess("");

        try {
            if (favorite) {
                await api.delete(
                    `/trails/${trail.id}/favorite`
                );

                setFavorite(false);

                setSuccess(
                    "Staza je uklonjena iz omiljenih."
                );

            } else {
                await api.post(
                    `/trails/${trail.id}/favorite`
                );

                setFavorite(true);

                setSuccess(
                    "Staza je dodata u omiljene."
                );
            }

        } catch (error) {
            setError(
                error.response?.data?.message ||
                "Izmjena omiljenih staza nije uspjela."
            );
        } finally {
            setBusy(false);
        }
    }

    if (loading) {
        return <p>Učitavanje ocjena...</p>;
    }

    return (
        <section className="panel">
            <h2>Ocjene staze</h2>

            <div className="rating-summary">
                <span className="rating-average">
                    ★ {Number(ratings.average || 0).toFixed(1)}
                </span>

                <span>
                    Broj ocjena: {ratings.count}
                </span>
            </div>

            {error && (
                <p className="error-message">
                    {error}
                </p>
            )}

            {success && (
                <p className="success-message">
                    {success}
                </p>
            )}

            {canInteract && (
                <>
                    <h3>Ocijeni stazu</h3>

                    <div className="rating-stars">
                        {[1, 2, 3, 4, 5].map(value => (
                            <button
                                key={value}
                                type="button"
                                aria-label={`Ocjena ${value}`}
                                aria-pressed={
                                    selectedRating === value
                                }
                                className={
                                    value <= selectedRating
                                        ? "star selected"
                                        : "star"
                                }
                                onClick={() => rateTrail(value)}
                                disabled={busy}
                            >
                                ★
                            </button>
                        ))}
                    </div>

                    <p>
                        {selectedRating
                            ? `Tvoja ocjena: ${selectedRating}/5`
                            : "Još nisi ocijenila ovu stazu."}
                    </p>

                    <button
                        className="primary-button"
                        onClick={toggleFavorite}
                        disabled={busy}
                    >
                        {favorite
                            ? "♥ Ukloni iz omiljenih"
                            : "♡ Dodaj u omiljene"}
                    </button>
                </>
            )}

            {user.id === trail.author_id && (
                <p>
                    Ne možeš ocjenjivati sopstvenu stazu
                    niti je dodati u omiljene.
                </p>
            )}
        </section>
    );
}