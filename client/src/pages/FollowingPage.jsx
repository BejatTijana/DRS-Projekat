import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { BellOff, Bell } from "lucide-react";

import api from "../services/api";
import { getImageUrl } from "../services/images";

import "./TrailsPage.css";
import "./FollowingPage.css";


export default function FollowingPage() {

    const [trails, setTrails] = useState([]);
    const [loading, setLoading] = useState(true);
    const [busy, setBusy] = useState(false);
    const [error, setError] = useState("");

    useEffect(() => {

        let active = true;

        async function loadFollowing() {

            try {
                const response = await api.get(
                    "/users/me/following"
                );

                if (active) {
                    setTrails(response.data);
                }

            } catch (error) {

                if (active) {
                    setError(
                        error.response?.data?.message ||
                        "Učitavanje praćenih staza nije uspjelo."
                    );
                }

            } finally {

                if (active) {
                    setLoading(false);
                }
            }
        }

        loadFollowing();

        return () => {
            active = false;
        };

    }, []);


    async function unfollowTrail(trailId) {

        setBusy(true);
        setError("");

        try {
            await api.delete(
                `/trails/${trailId}/follow`
            );

            setTrails(previous =>
                previous.filter(
                    trail => trail.id !== trailId
                )
            );

        } catch (error) {

            setError(
                error.response?.data?.message ||
                "Prestanak praćenja nije uspio."
            );

        } finally {
            setBusy(false);
        }
    }

    return (
        <main className="page-container following-page">

            <header className="following-heading">

                <span>MOJ PLANINARSKI ATLAS</span>

                <h1>Staze koje pratim</h1>

                <p>
                    Budi u toku sa novim prelascima i
                    vremenskim uslovima na odabranim stazama.
                </p>

            </header>

            {error && (
                <p className="error-message">
                    {error}
                </p>
            )}

            {loading ? (

                <p>Učitavanje...</p>

            ) : trails.length === 0 ? (

                <section className="following-empty">

                    <Bell size={38} />

                    <h2>Još ne pratiš nijednu stazu</h2>

                    <p>
                        Istraži planinarske staze i odaberi
                        one za koje želiš primati obavještenja.
                    </p>

                    <Link to="/trails">
                        Istraži staze
                    </Link>

                </section>

            ) : (

                <>
                    <p className="following-count">
                        Broj praćenih staza: {trails.length}
                    </p>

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

                                    <span className="following-label">
                                        <Bell size={14} />
                                        Pratiš ovu stazu
                                    </span>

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
                                        className="following-remove-button"
                                        onClick={() =>
                                            unfollowTrail(trail.id)
                                        }
                                        disabled={busy}
                                    >
                                        <BellOff size={17} />
                                        Prestani pratiti
                                    </button>

                                </div>

                            </article>

                        ))}

                    </div>
                </>

            )}

        </main>
    );
}