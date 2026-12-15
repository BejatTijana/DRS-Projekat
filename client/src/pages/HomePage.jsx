import { useEffect, useState } from "react";
import { useAuth } from "../context/AuthContext";
import api from "../services/api";

export default function HomePage() {
    const { user } = useAuth();

    const [health, setHealth] = useState(null);
    const [error, setError] = useState("");

    useEffect(() => {
        api.get("/health")
            .then(response => setHealth(response.data))
            .catch(() => {
                setError("Engine trenutno nije dostupan.");
            });
    }, []);

    const roles = {
        hiker: "Planinar",
        author: "Autor",
        admin: "Administrator"
    };

    return (
        <main className="page-container">
            <section className="hero">
                <p className="hero-label">
                    ISTRAŽI PRIRODU
                </p>

                <h1>Planinarske staze i usponi</h1>

                <p>
                    Otkrij nove planinarske staze,
                    podijeli iskustva i pronađi
                    inspiraciju za sljedeću avanturu.
                </p>
            </section>

            <section className="panel">
                <h2>Dobro došli, {user.first_name}!</h2>

                <p>
                    Vaša uloga: <strong>
                        {roles[user.role]}
                    </strong>
                </p>

                {user.role === "hiker" && (
                    <p>
                        Istražujte staze, ocjenjujte ih
                        i sačuvajte omiljene.
                    </p>
                )}

                {user.role === "author" && (
                    <p>
                        Objavljujte nove staze i
                        podijelite svoja iskustva.
                    </p>
                )}

                {user.role === "admin" && (
                    <p>
                        Upravljajte korisnicima i
                        zahtjevima za promjenu uloge.
                    </p>
                )}
            </section>

            <section className="panel">
                <h2>Status sistema</h2>

                {error && (
                    <p className="error-message">
                        {error}
                    </p>
                )}

                {!health && !error && (
                    <p>Provjera sistema...</p>
                )}

                {health && (
                    <div className="status-grid">
                        {[
                            ["Engine", health.engine],
                            ["PostgreSQL", health.database],
                            ["Redis", health.redis]
                        ].map(([name, active]) => (
                            <div
                                className="status-item"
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
        </main>
    );
}