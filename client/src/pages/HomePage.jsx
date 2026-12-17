
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import api from "../services/api";
import heroImage from "../assets/hero.png";
import "./HomePage.css";


const roleContent = {
    hiker: {
        role: "Planinar",
        title: "Sačuvani tragovi",
        description: "Mjesta kojima želiš ponovo da se vratiš.",
        link: "/favorites",
        number: "02"
    },
    author: {
        role: "Autor",
        title: "Ostavi svoj trag",
        description: "Podijeli put kojim si već prošao.",
        link: "/trails/new",
        number: "02"
    },
    admin: {
        role: "Administrator",
        title: "Kontrolni centar",
        description: "Upravljaj planinarskom zajednicom.",
        link: "/admin",
        number: "02"
    }
};


function TopographicMap() {
    return (
        <svg
            viewBox="0 0 320 320"
            className="topographic-map"
            aria-hidden="true"
        >
            <defs>
                <pattern
                    id="map-grid"
                    width="25"
                    height="25"
                    patternUnits="userSpaceOnUse"
                >
                    <path
                        d="M25 0 H0 V25"
                        fill="none"
                        stroke="#788a72"
                        strokeWidth="0.4"
                        opacity="0.35"
                    />
                </pattern>
            </defs>

            <rect
                width="320"
                height="320"
                fill="url(#map-grid)"
            />

            {Array.from({ length: 18 }, (_, i) => (
                <path
                    key={i}
                    d="M -90 10
                       C -35 -75, 85 -65, 120 -15
                       S 195 40, 165 105
                       S 205 185, 130 210
                       S -20 270, -70 180
                       S -145 75, -90 10 Z"
                    transform={`
                        translate(${155 + i * 2}, ${100 + i})
                        scale(${0.35 + i * 0.085})
                        rotate(-22)
                    `}
                    fill="none"
                    stroke="#82947b"
                    strokeWidth="0.8"
                    opacity="0.8"
                />
            ))}

            <path
                className="atlas-route"
                d="M35 280
                   L65 240
                   L55 208
                   L110 185
                   L130 130
                   L185 110
                   L205 65
                   L260 35"
                fill="none"
                stroke="#a85836"
                strokeWidth="3"
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeDasharray="7 7"
            />

            <circle
                cx="35"
                cy="280"
                r="7"
                fill="#192e29"
            />

            <circle
                cx="260"
                cy="35"
                r="13"
                fill="none"
                stroke="#a85836"
                strokeWidth="1"
            />

            <circle
                cx="260"
                cy="35"
                r="6"
                fill="#a85836"
            />

            <g
                fontSize="10"
                fill="#192e29"
                fontFamily="monospace"
            >
                <text x="48" y="296">START</text>
                <text x="230" y="15">CILJ</text>
                <text x="18" y="20">N</text>
            </g>

            <path
                d="M22 30 L15 50 L22 45 L29 50 Z"
                fill="#192e29"
            />

            <path
                d="M245 290 H295 M245 285 V295 M295 285 V295"
                stroke="#192e29"
                strokeWidth="1.5"
            />

            <text
                x="270"
                y="307"
                fontSize="8"
                textAnchor="middle"
                fill="#192e29"
            >
                TRAG / 01
            </text>
        </svg>
    );
}


export default function HomePage() {

    const { user } = useAuth();

    const [health, setHealth] = useState(null);
    const [error, setError] = useState("");

    const content =
        roleContent[user.role] || roleContent.hiker;

    useEffect(() => {
        api.get("/health")
            .then(response => setHealth(response.data))
            .catch(error => {
                if (
                    error.response?.data?.engine !== undefined
                ) {
                    setHealth(error.response.data);
                } else {
                    setError(
                        "Engine trenutno nije dostupan."
                    );
                }
            });
    }, []);

    return (
        <main className="atlas-home">

            <div className="atlas-edition">
                <span>TRAG — TERENSKO IZDANJE</span>
                <span className="edition-center">
                    DIGITALNI PLANINARSKI ATLAS
                </span>
                <span>VOL. 01 / 2026</span>
            </div>

            <header className="atlas-heading">

                <div className="atlas-kicker">
                    <span className="atlas-dot" />
                    VIŠE OD TAČKE NA MAPI
                </div>

                <h1>
                    <span>Izvan koordinata.</span>
                    <em>Unutar prirode.</em>
                </h1>

                <div className="atlas-heading-bottom">
                    <p>
                        Nije svaki put ucrtan.
                        Nije svaki doživljaj mjerljiv.
                    </p>

                    <span className="atlas-scroll">
                        ISTRAŽI DALJE ↓
                    </span>
                </div>

            </header>

            <section className="atlas-composition">

                <figure className="atlas-photo">

                    <img
                        src={heroImage}
                        alt="Planinski pejzaž"
                    />

                    <span className="photo-corner top-left" />
                    <span className="photo-corner top-right" />
                    <span className="photo-corner bottom-left" />
                    <span className="photo-corner bottom-right" />

                    <div className="photo-stamp">
                        <span>OFF THE</span>
                        <strong>GRID.</strong>
                        <span>TRAG / 001</span>
                    </div>

                    <figcaption>
                        <span>FIG. 01 — IZVAN ASFALTA</span>
                        <span>PRIRODA BEZ FILTERA</span>
                    </figcaption>

                </figure>

                <aside className="atlas-sidebar">

                    <div className="map-sheet">

                        <div className="map-sheet-header">
                            <span>TERENSKA SKICA</span>
                            <span>01 / A</span>
                        </div>

                        <TopographicMap />

                        <div className="map-sheet-footer">
                            <span>FIG. 02</span>
                            <span>ILUSTRACIJA PUTANJE</span>
                        </div>

                    </div>

                    <div className="atlas-editorial">

                        <span className="editorial-number">
                            01.
                        </span>

                        <h2>
                            Pravac nije isto
                            što i destinacija.
                        </h2>

                        <p>
                            Koordinate određuju mjesto,
                            ali ne i doživljaj.
                            Pronađi svoj ritam,
                            istraži nepoznate predjele
                            i ostavi svoj trag.
                        </p>

                        <Link
                            to="/trails"
                            className="atlas-action"
                        >
                            Pronađi svoj pravac
                            <span>↗</span>
                        </Link>

                    </div>

                </aside>

            </section>

            <div className="atlas-divider">
                <span>01 — ISTRAŽIVANJE</span>
                <span>02 — DOŽIVLJAJ</span>
                <span>03 — TRAG</span>
            </div>

            <section className="atlas-personal">

                <div className="personal-intro">

                    <span className="personal-label">
                        TVOJ TERENSKI DNEVNIK
                    </span>

                    <h2>
                        Gdje idemo danas,
                        <em> {user.first_name}?</em>
                    </h2>

                    <span className="personal-role">
                        {content.role}
                    </span>

                </div>

                <div className="personal-links">

                    <Link
                        to="/trails"
                        className="personal-card"
                    >
                        <div className="personal-card-top">
                            <span>01 / ATLAS</span>
                            <span>↗</span>
                        </div>

                        <svg
                            viewBox="0 0 80 50"
                            fill="none"
                            aria-hidden="true"
                        >
                            <path
                                d="M2 45 L27 5 L43 30
                                   L57 12 L78 45 Z"
                                stroke="currentColor"
                                strokeWidth="1.5"
                            />
                            <path
                                d="M19 18 L27 5 L35 18"
                                stroke="currentColor"
                            />
                        </svg>

                        <h3>Istraži teren</h3>

                        <p>
                            Pronađi stazu za svoju
                            sljedeću avanturu.
                        </p>

                    </Link>

                    <Link
                        to={content.link}
                        className="personal-card"
                    >
                        <div className="personal-card-top">
                            <span>
                                {content.number} / TVOJ PROSTOR
                            </span>
                            <span>↗</span>
                        </div>

                        <svg
                            viewBox="0 0 80 50"
                            fill="none"
                            aria-hidden="true"
                        >
                            <circle
                                cx="40"
                                cy="25"
                                r="22"
                                stroke="currentColor"
                                strokeDasharray="2 3"
                            />
                            <path
                                d="M40 7 L47 25 L40 43
                                   L33 25 Z"
                                stroke="currentColor"
                                strokeWidth="1.5"
                            />
                            <path
                                d="M40 7 L47 25 L40 25 Z"
                                fill="currentColor"
                            />
                        </svg>

                        <h3>{content.title}</h3>
                        <p>{content.description}</p>

                    </Link>

                </div>

            </section>

            <section className="atlas-system">

                <div>
                    <span className="atlas-kicker">
                        TEHNIČKI PODACI / 03
                    </span>

                    <h2>Status sistema</h2>
                </div>

                {error && (
                    <p className="error-message">
                        {error}
                    </p>
                )}

                {!health && !error && (
                    <p>Provjera sistema...</p>
                )}

                {health && (
                    <div className="atlas-system-grid">
                        {[
                            ["Engine", health.engine],
                            ["PostgreSQL", health.database],
                            ["Redis", health.redis]
                        ].map(([name, active]) => (
                            <div
                                className="atlas-system-item"
                                key={name}
                            >
                                <strong>{name}</strong>

                                <span className={
                                    active
                                        ? "status-online"
                                        : "status-offline"
                                }>
                                    {active ? "Radi" : "Ne radi"}
                                </span>
                            </div>
                        ))}
                    </div>
                )}

            </section>

            <footer className="atlas-footer">
                <strong>TRAG.</strong>
                <span>PRIRODA. KRETANJE. SLOBODA.</span>
                <span>DRS / 2026–2027</span>
            </footer>

        </main>
    );
}
