import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Trophy, BookOpen, Clock, Route } from "lucide-react";

import api from "../services/api";
import { useAuth } from "../context/AuthContext";
import { getImageUrl } from "../services/images";

import CrossingForm, {
    weatherNames,
    formatDuration
} from "./CrossingForm";

import "./Crossings.css";

export default function TrailCrossings({ trail }) {
    const { user } = useAuth();

    const [crossings, setCrossings] = useState([]);
    const [fastest, setFastest] = useState(null);
    const [count, setCount] = useState(0);
    const [showForm, setShowForm] = useState(false);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");
    const [success, setSuccess] = useState("");

    const canAdd = ["hiker", "author"].includes(user.role);

    const loadCrossings = useCallback(async () => {
        setError("");

        try {
            const response = await api.get(
                `/trails/${trail.id}/crossings`
            );

            setCrossings(response.data.crossings);
            setFastest(response.data.fastest_crossing);
            setCount(response.data.count);

        } catch (error) {
            setError(
                error.response?.data?.message ||
                "Učitavanje prelazaka nije uspjelo."
            );
        } finally {
            setLoading(false);
        }
    }, [trail.id]);

    useEffect(() => {
        loadCrossings();
    }, [loadCrossings]);

    async function handleSaved() {
        setShowForm(false);
        setSuccess("Prelazak je uspješno evidentiran.");
        await loadCrossings();
    }

    return (
        <section className="panel crossing-section">

            <div className="crossing-heading">
                <div>
                    <span className="crossing-eyebrow">
                        DNEVNIK STAZE
                    </span>

                    <h2>Prelasci staze</h2>

                    <p>Ukupno evidentiranih prelazaka: {count}</p>
                </div>

                {canAdd && !showForm && (
                    <button
                        className="primary-button"
                        onClick={() => {
                            setShowForm(true);
                            setSuccess("");
                        }}
                    >
                        <BookOpen size={18} />
                        Evidentiraj prelazak
                    </button>
                )}
            </div>

            {error && (
                <p className="error-message">{error}</p>
            )}

            {success && (
                <p className="success-message">{success}</p>
            )}

            {showForm && (
                <CrossingForm
                    trailId={trail.id}
                    onSaved={handleSaved}
                    onCancel={() => setShowForm(false)}
                />
            )}

            {fastest && (
                <div className="crossing-record">
                    <Trophy size={38} strokeWidth={1.5} />

                    <div>
                        <span>NAJBRŽI EVIDENTIRANI PRELAZAK</span>

                        <strong>
                            {formatDuration(
                                fastest.duration_minutes
                            )}
                        </strong>

                        <p>
                            {fastest.distance_km} km
                            {" · "}
                            {fastest.crossing_date}
                        </p>
                    </div>
                </div>
            )}

            {loading ? (
                <p>Učitavanje prelazaka...</p>
            ) : crossings.length === 0 ? (
                <p>Još nema evidentiranih prelazaka.</p>
            ) : (
                <div className="crossing-list">
                    {crossings.map(crossing => (
                        <article
                            className="crossing-card"
                            key={crossing.id}
                        >
                            {crossing.image && (
                                <img
                                    src={getImageUrl(crossing.image)}
                                    alt="Fotografija prelaska"
                                />
                            )}

                            <div className="crossing-card-content">

                                <h3>{crossing.crossing_date}</h3>

                                {crossing.user_id === user.id && (
                                    <span className="crossing-own">
                                        Moj prelazak
                                    </span>
                                )}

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

                                {crossing.user_id === user.id && (
                                    <Link to="/diary">
                                        Uredi u mom dnevniku
                                    </Link>
                                )}
                            </div>
                        </article>
                    ))}
                </div>
            )}
        </section>
    );
}