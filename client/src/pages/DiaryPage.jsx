import { useEffect, useState, useCallback } from "react";
import { Link } from "react-router-dom";

import {
    BookOpen,
    Clock,
    Route,
    Pencil,
    Trash2,
    Camera
} from "lucide-react";

import api from "../services/api";
import { getImageUrl } from "../services/images";

import CrossingForm, {
    weatherNames,
    formatDuration
} from "../components/CrossingForm";

import "../components/Crossings.css";

export default function DiaryPage() {
    const [crossings, setCrossings] = useState([]);
    const [trails, setTrails] = useState([]);
    const [editingId, setEditingId] = useState(null);
    const [busy, setBusy] = useState(false);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");
    const [success, setSuccess] = useState("");

    const loadData = useCallback(async () => {
        setError("");

        try {
            const [crossingsResponse, trailsResponse] =
                await Promise.all([
                    api.get("/users/me/crossings"),
                    api.get("/trails")
                ]);

            setCrossings(crossingsResponse.data);
            setTrails(trailsResponse.data);

        } catch (error) {
            setError(
                error.response?.data?.message ||
                "Učitavanje dnevnika nije uspjelo."
            );
        } finally {
            setLoading(false);
        }
    }, []);

    useEffect(() => {
        loadData();
    }, [loadData]);

    async function deleteCrossing(id) {
        if (!window.confirm(
            "Da li sigurno želiš da obrišeš ovaj prelazak?"
        )) {
            return;
        }

        setBusy(true);
        setError("");
        setSuccess("");

        try {
            await api.delete(`/crossings/${id}`);

            setSuccess("Prelazak je obrisan.");
            setEditingId(null);

            await loadData();

        } catch (error) {
            setError(
                error.response?.data?.message ||
                "Brisanje prelaska nije uspjelo."
            );
        } finally {
            setBusy(false);
        }
    }

    async function uploadImage(id, event) {
        const file = event.target.files[0];

        if (!file) return;

        event.target.value = "";

        setError("");
        setSuccess("");

        if (file.size > 5 * 1024 * 1024) {
            setError("Fotografija ne smije biti veća od 5 MB.");
            return;
        }

        setBusy(true);

        try {
            const body = new FormData();
            body.append("image", file);

            await api.post(
                `/crossings/${id}/image`,
                body,
                {
                    headers: {
                        "Content-Type": "multipart/form-data"
                    }
                }
            );

            setSuccess("Fotografija je uspješno sačuvana.");

            await loadData();

        } catch (error) {
            setError(
                error.response?.data?.message ||
                "Dodavanje fotografije nije uspjelo."
            );
        } finally {
            setBusy(false);
        }
    }

    async function handleSaved() {
        setEditingId(null);
        setSuccess("Prelazak je uspješno izmijenjen.");

        await loadData();
    }

    const totalDistance = crossings.reduce(
        (sum, crossing) => sum + crossing.distance_km,
        0
    );

    const totalDuration = crossings.reduce(
        (sum, crossing) => sum + crossing.duration_minutes,
        0
    );

    return (
        <main className="page-container">

            <header className="diary-header">
                <BookOpen size={42} strokeWidth={1.4} />

                <span className="crossing-eyebrow">
                    MOJA PLANINARSKA PRIČA
                </span>

                <h1>Moj dnevnik</h1>

                <p>
                    Svaki prelazak je nova priča.
                    Sačuvaj svoje uspomene i prati napredak.
                </p>

                <Link to="/trails">
                    Istraži planinarske staze
                </Link>
            </header>

            {error && (
                <p className="error-message">{error}</p>
            )}

            {success && (
                <p className="success-message">{success}</p>
            )}

            {loading ? (
                <p>Učitavanje dnevnika...</p>
            ) : (
                <>
                    <div className="diary-statistics">

                        <div>
                            <BookOpen size={25} />
                            <strong>{crossings.length}</strong>
                            <span>Moji prelasci</span>
                        </div>

                        <div>
                            <Route size={25} />
                            <strong>
                                {totalDistance.toFixed(1)} km
                            </strong>
                            <span>Pređena udaljenost</span>
                        </div>

                        <div>
                            <Clock size={25} />
                            <strong>
                                {formatDuration(totalDuration)}
                            </strong>
                            <span>Vrijeme na stazama</span>
                        </div>

                    </div>

                    <h2>Moji evidentirani prelasci</h2>

                    {crossings.length === 0 && (
                        <section className="panel">
                            <h3>Tvoj dnevnik je još prazan.</h3>

                            <p>
                                Odaberi stazu i evidentiraj
                                svoj prvi prelazak.
                            </p>

                            <Link to="/trails">
                                Pronađi stazu
                            </Link>
                        </section>
                    )}

                    <div className="crossing-list">
                        {crossings.map(crossing => {
                            const trail = trails.find(
                                item =>
                                    item.id === crossing.trail_id
                            );

                            return (
                                <article
                                    className="crossing-card"
                                    key={crossing.id}
                                >
                                    {crossing.image && (
                                        <img
                                            src={getImageUrl(
                                                crossing.image
                                            )}
                                            alt="Fotografija prelaska"
                                        />
                                    )}

                                    <div className="crossing-card-content">

                                        <span className="crossing-eyebrow">
                                            {crossing.crossing_date}
                                        </span>

                                        <h3>
                                            {trail?.name ||
                                                `Staza #${crossing.trail_id}`}
                                        </h3>

                                        <p>{trail?.mountain_massif}</p>

                                        <div className="crossing-meta">

                                            <span>
                                                <Clock size={17} />

                                                {formatDuration(
                                                    crossing.duration_minutes
                                                )}
                                            </span>

                                            <span>
                                                <Route size={17} />
                                                {crossing.distance_km} km
                                            </span>

                                        </div>

                                        <p>
                                            Vremenski uslovi:{" "}
                                            {weatherNames[crossing.weather]}
                                        </p>

                                        <Link
                                            to={`/trails/${crossing.trail_id}`}
                                        >
                                            Pogledaj stazu
                                        </Link>

                                        <div className="crossing-actions">

                                            <button
                                                type="button"
                                                disabled={busy}
                                                onClick={() => {
                                                    setEditingId(
                                                        crossing.id
                                                    );
                                                    setSuccess("");
                                                }}
                                            >
                                                <Pencil size={16} />
                                                Izmijeni
                                            </button>

                                            <label className="crossing-upload">
                                                <Camera size={16} />

                                                {crossing.image
                                                    ? "Zamijeni sliku"
                                                    : "Dodaj sliku"}

                                                <input
                                                    type="file"
                                                    accept="image/jpeg,image/png,image/webp"
                                                    disabled={busy}
                                                    onChange={event =>
                                                        uploadImage(
                                                            crossing.id,
                                                            event
                                                        )
                                                    }
                                                />
                                            </label>

                                            <button
                                                type="button"
                                                className="crossing-danger"
                                                disabled={busy}
                                                onClick={() =>
                                                    deleteCrossing(
                                                        crossing.id
                                                    )
                                                }
                                            >
                                                <Trash2 size={16} />
                                                Obriši
                                            </button>

                                        </div>

                                        {editingId === crossing.id && (
                                            <CrossingForm
                                                key={crossing.id}
                                                crossing={crossing}
                                                trailId={crossing.trail_id}
                                                onSaved={handleSaved}
                                                onCancel={() =>
                                                    setEditingId(null)
                                                }
                                            />
                                        )}

                                    </div>
                                </article>
                            );
                        })}
                    </div>
                </>
            )}
        </main>
    );
}