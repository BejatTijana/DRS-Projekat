import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Star, Heart, TrendingUp } from "lucide-react";

import api from "../services/api";
import { getImageUrl } from "../services/images";

import "./PopularTrails.css";

export default function PopularTrails() {

    const [trails, setTrails] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");

    useEffect(() => {

        const controller = new AbortController();

        api.get("/trails/popular", {
            signal: controller.signal
        })
            .then(response => {
                setTrails(response.data);
            })
            .catch(error => {
                if (error.code !== "ERR_CANCELED") {
                    setError(
                        "Popularne staze trenutno nisu dostupne."
                    );
                }
            })
            .finally(() => {
                if (!controller.signal.aborted) {
                    setLoading(false);
                }
            });

        return () => controller.abort();

    }, []);

    return (
        <section className="popular-section">

            <div className="popular-heading">
                <TrendingUp size={25} />

                <div>
                    <h2>Popularne staze</h2>
                    <p>
                        Omiljeni izbori naše planinarske zajednice.
                    </p>
                </div>
            </div>

            {loading && (
                <p>Učitavanje popularnih staza...</p>
            )}

            {error && <p>{error}</p>}

            {!loading && !error && trails.length === 0 && (
                <p>Još nema ocijenjenih ili omiljenih staza.</p>
            )}

            <div className="popular-grid">

                {trails.map((trail, index) => (

                    <Link
                        key={trail.id}
                        to={`/trails/${trail.id}`}
                        className="popular-card"
                    >

                        <div className="popular-image-wrapper">

                            {trail.image ? (
                                <img
                                    src={getImageUrl(trail.image)}
                                    alt={trail.name}
                                />
                            ) : (
                                <div className="popular-placeholder">
                                    Nema slike
                                </div>
                            )}

                            <span className="popular-rank">
                                #{index + 1}
                            </span>

                        </div>

                        <div className="popular-content">

                            <p className="popular-mountain">
                                {trail.mountain_massif}
                            </p>

                            <h3>{trail.name}</h3>

                            <div className="popular-metrics">

                                <span>
                                    <Star size={16} />

                                    {trail.rating_count > 0
                                        ? trail.average_rating.toFixed(1)
                                        : "Bez ocjene"}

                                    ({trail.rating_count})
                                </span>

                                <span>
                                    <Heart size={16} />
                                    {trail.favorite_count}
                                </span>

                            </div>

                        </div>

                    </Link>

                ))}

            </div>

        </section>
    );
}
