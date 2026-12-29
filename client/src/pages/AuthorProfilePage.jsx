import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
    Route,
    Star,
    Mountain,
    CalendarDays,
    MapPin
} from "lucide-react";

import api from "../services/api";
import { getImageUrl } from "../services/images";

import "./TrailsPage.css";
import "./AuthorProfilePage.css";


export default function AuthorProfilePage() {

    const { id } = useParams();

    const [author, setAuthor] = useState(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");

    useEffect(() => {

        let active = true;

        setLoading(true);
        setError("");
        setAuthor(null);

        async function loadAuthor() {

            try {
                const response = await api.get(
                    `/authors/${id}`
                );

                if (active) {
                    setAuthor(response.data);
                }

            } catch (error) {

                if (active) {
                    setError(
                        error.response?.data?.message ||
                        "Profil autora nije pronađen."
                    );
                }

            } finally {

                if (active) {
                    setLoading(false);
                }
            }
        }

        loadAuthor();

        return () => {
            active = false;
        };

    }, [id]);


    if (loading) {
        return (
            <main className="page-container">
                <p>Učitavanje profila autora...</p>
            </main>
        );
    }

    if (!author) {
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

    const statistics = author.statistics;

    const joinedDate = new Date(
        author.created_at
    ).toLocaleDateString("sr-Latn-RS");

    const highestPeak = statistics.highest_peak;

    const metrics = [
        {
            icon: Route,
            value: statistics.total_trails,
            label: "Objavljene staze"
        },
        {
            icon: Star,
            value: statistics.average_rating === null
                ? "—"
                : Number(
                    statistics.average_rating
                ).toFixed(1),
            label: "Prosječna ocjena",
            description:
                `${statistics.rating_count} ocjena`
        },
        {
            icon: Mountain,
            value: highestPeak
                ? `${highestPeak.highest_point_m} m`
                : "—",
            label: "Najviši osvojeni vrh",
            description: !statistics.diary_available
                ? "Dnevnik još nije povezan"
                : highestPeak
                    ? highestPeak.name
                    : "Nema zabilježenih prelazaka"
        }
    ];

    return (
        <main className="page-container author-page">

            <Link to="/trails">
                Povratak na staze
            </Link>

            <header className="author-hero">

                <span className="author-eyebrow">
                    TRAG. / AUTORI STAZA
                </span>

                <div className="author-identity">

                    {author.profile_image ? (

                        <img
                            className="author-avatar"
                            src={getImageUrl(
                                author.profile_image
                            )}
                            alt={`${author.first_name} ${author.last_name}`}
                        />

                    ) : (

                        <div className="author-avatar author-initials">
                            {author.first_name[0]}
                            {author.last_name[0]}
                        </div>

                    )}

                    <div>

                        <h1>
                            {author.first_name}{" "}
                            {author.last_name}
                        </h1>

                        <p className="author-role">
                            Autor planinarskih staza
                        </p>

                        <div className="author-meta">

                            <span>
                                <MapPin size={16} />
                                {author.country}
                            </span>

                            <span>
                                <CalendarDays size={16} />
                                Član od {joinedDate}
                            </span>

                        </div>

                    </div>

                </div>

            </header>

            <section className="author-statistics">

                {metrics.map(metric => {

                    const Icon = metric.icon;

                    return (
                        <article
                            className="author-stat-card"
                            key={metric.label}
                        >

                            <Icon size={30} strokeWidth={1.5} />

                            <strong>{metric.value}</strong>

                            <span>{metric.label}</span>

                            {metric.description && (
                                <small>
                                    {metric.description}
                                </small>
                            )}

                        </article>
                    );
                })}

            </section>

            <section className="author-published">

                <div className="author-section-heading">

                    <h2>Objavljene staze</h2>

                    <span>
                        {author.trails.length} staza
                    </span>

                </div>

                {author.trails.length === 0 ? (

                    <section className="panel">
                        <p>
                            Autor još nije objavio nijednu stazu.
                        </p>
                    </section>

                ) : (

                    <div className="trails-grid">

                        {author.trails.map(trail => (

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

                                    <Link
                                        className="primary-button"
                                        to={`/trails/${trail.id}`}
                                    >
                                        Pogledaj stazu
                                    </Link>

                                </div>

                            </article>

                        ))}

                    </div>

                )}

            </section>

        </main>
    );
}