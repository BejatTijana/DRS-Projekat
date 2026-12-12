import { useEffect, useState } from "react";
import api from "../services/api";

function HomePage() {
    const [status, setStatus] = useState(null);
    const [error, setError] = useState("");

    useEffect(() => {
        api.get("/health")
            .then((response) => {
                setStatus(response.data);
            })
            .catch(() => {
                setError("Komunikacija sa Engine-om nije uspjela.");
            });
    }, []);

    return (
        <main>
            <h1>Platforma za planinarske staze i uspone</h1>

            <h2>Status sistema</h2>

            {error && <p>{error}</p>}

            {!status && !error && <p>Učitavanje...</p>}

            {status && (
                <div>
                    <p>Engine: {status.engine ? "Radi" : "Ne radi"}</p>
                    <p>PostgreSQL: {status.database ? "Radi" : "Ne radi"}</p>
                    <p>Redis: {status.redis ? "Radi" : "Ne radi"}</p>
                </div>
            )}
        </main>
    );
}

export default HomePage;