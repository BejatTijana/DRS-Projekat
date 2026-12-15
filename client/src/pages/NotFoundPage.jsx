import { Link } from "react-router-dom";

export default function NotFoundPage() {
    return (
        <main className="page-container">
            <section className="panel">
                <h1>404</h1>

                <h2>Stranica nije pronađena</h2>

                <p>
                    Tražena stranica nije dostupna.
                </p>

                <Link
                    to="/"
                    className="primary-button"
                >
                    Povratak na početnu
                </Link>
            </section>
        </main>
    );
}