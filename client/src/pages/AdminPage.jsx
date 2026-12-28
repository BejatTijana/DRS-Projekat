import { useEffect, useState, useCallback } from "react";

import api from "../services/api";
import { useAuth } from "../context/AuthContext";
import { connectAdminSocket } from "../services/adminSocket";

import "./AdminPage.css";

export default function AdminPage() {
    const { user } = useAuth();

    const [users, setUsers] = useState([]);
    const [requests, setRequests] = useState([]);
    const [statistics, setStatistics] = useState(null);
    const [reasons, setReasons] = useState({});

    const [loading, setLoading] = useState(true);
    const [busy, setBusy] = useState(false);
    const [reportLoading, setReportLoading] = useState(false);

    const [error, setError] = useState("");
    const [success, setSuccess] = useState("");
    const [notification, setNotification] = useState("");

    const [socketStatus, setSocketStatus] =
        useState("connecting");

    const loadData = useCallback(async () => {
        try {
            const [
                usersResponse,
                requestsResponse,
                statisticsResponse
            ] = await Promise.all([
                api.get("/admin/users"),
                api.get("/admin/role-requests"),
                api.get("/admin/statistics")
            ]);

            setUsers(usersResponse.data);
            setRequests(requestsResponse.data);
            setStatistics(statisticsResponse.data);

        } catch (error) {
            setError(
                error.response?.data?.message ||
                "Učitavanje podataka nije uspjelo."
            );
        } finally {
            setLoading(false);
        }
    }, []);

    useEffect(() => {
        loadData();
    }, [loadData]);

    useEffect(() => {
        const disconnect = connectAdminSocket({
            onNotification: () => {
                setNotification(
                    "Stigao je novi zahtjev za ulogu autora!"
                );

                loadData();
            },

            onStatusChange: status => {
                setSocketStatus(status);

                if (status === "connected") {
                    loadData();
                }
            }
        });

        return disconnect;

    }, [loadData]);

    async function reviewRequest(requestId, approved) {
        setError("");
        setSuccess("");

        const reason = reasons[requestId]?.trim();

        if (!approved && !reason) {
            setError(
                "Unesite razlog odbijanja zahtjeva."
            );
            return;
        }

        setBusy(true);

        try {
            const action = approved
                ? "approve"
                : "reject";

            await api.post(
                `/admin/role-requests/${requestId}/${action}`,
                approved ? {} : { reason }
            );

            setSuccess(
                approved
                    ? "Zahtjev je odobren."
                    : "Zahtjev je odbijen."
            );

            await loadData();

        } catch (error) {
            setError(
                error.response?.data?.message ||
                "Obrada zahtjeva nije uspjela."
            );
        } finally {
            setBusy(false);
        }
    }

    async function downloadReport() {

    setError("");
    setSuccess("");
    setReportLoading(true);

    try {
        const response = await api.get(
            "/admin/report",
            {
                responseType: "blob",
                timeout: 40000
            }
        );

        const url = URL.createObjectURL(
            response.data
        );

        const link = document.createElement("a");

        link.href = url;
        link.download = "TRAG-izvjestaj.pdf";

        document.body.appendChild(link);

        link.click();
        link.remove();

        setTimeout(() => {
            URL.revokeObjectURL(url);
        }, 1000);

        setSuccess("PDF izvještaj je generisan.");

    } catch {
        setError(
            "Generisanje PDF izvještaja nije uspjelo."
        );

    } finally {
        setReportLoading(false);
    }
}

    async function deleteUser(userId) {
        if (!window.confirm(
            "Da li sigurno želite obrisati korisnika?"
        )) {
            return;
        }

        setBusy(true);
        setError("");
        setSuccess("");

        try {
            await api.delete(
                `/admin/users/${userId}`
            );

            setSuccess("Korisnik je obrisan.");

            await loadData();

        } catch (error) {
            setError(
                error.response?.data?.message ||
                "Brisanje korisnika nije uspjelo."
            );
        } finally {
            setBusy(false);
        }
    }

    const roleNames = {
        admin: "Administrator",
        hiker: "Planinar",
        author: "Autor"
    };

    const statusNames = {
        pending: "Na čekanju",
        approved: "Odobren",
        rejected: "Odbijen"
    };

    const pendingCount = requests.filter(
        item => item.status === "pending"
    ).length;

    return (
        <main className="page-container">
            <h1>Administracija</h1>

            {success && (
                <p className="success-message">{success}</p>
            )}

        <section className="panel admin-report-panel">

            <div>
                <h2>Statistički izvještaj</h2>

                <p>
                    Pregled najbolje ocijenjenih autora,
                    najposjećenijeg planinskog masiva
                    i evidentiranih prelazaka.
                </p>
            </div>

            <button
                className="primary-button"
                disabled={reportLoading}
                onClick={downloadReport}
            >
                {reportLoading
                    ? "Generisanje izvještaja..."
                    : "Generiši PDF izvještaj"}
            </button>

        </section>

        <div className="admin-statistics">

        <div className="panel admin-stat-card">
            <h3>Planinari i autori</h3>
            <strong>
                {statistics?.total_users ?? "—"}
            </strong>
            <p>Ukupan broj članova</p>
        </div>

        <div className="panel admin-stat-card">
            <h3>Planinari</h3>
            <strong>
                {statistics?.total_hikers ?? "—"}
            </strong>
            <p>Registrovani planinari</p>
        </div>

        <div className="panel admin-stat-card">
            <h3>Autori</h3>
            <strong>
                {statistics?.total_authors ?? "—"}
            </strong>
            <p>Registrovani autori staza</p>
        </div>

        <div className="panel admin-stat-card">
            <h3>Planinarske staze</h3>
            <strong>
                {statistics?.total_trails ?? "—"}
            </strong>
            <p>Ukupno objavljenih staza</p>
        </div>

        <div className="panel admin-stat-card">
            <h3>Zahtjevi na čekanju</h3>
            <strong>{pendingCount}</strong>
            <p>Zahtjevi za ulogu autora</p>
        </div>

        <div className="panel admin-stat-card">
            <h3>WebSocket</h3>

            <p className={
                socketStatus === "connected"
                    ? "success-message"
                    : "error-message"
            }>
                {socketStatus === "connected"
                    ? "Povezan"
                    : socketStatus === "connecting"
                        ? "Povezivanje..."
                        : "Veza prekinuta"}
            </p>

            <p>Obavještenja u realnom vremenu</p>
        </div>

    </div>

            {notification && (
                <div className="admin-notification">
                    {notification}

                    <button
                        onClick={() => setNotification("")}
                    >
                        Zatvori
                    </button>
                </div>
            )}

            {error && (
                <p className="error-message">{error}</p>
            )}

            {loading ? (
                <p>Učitavanje podataka...</p>
            ) : (
                <>
                    <section className="panel">
                        <h2>Zahtjevi za ulogu autora</h2>

                        {requests.length === 0 && (
                            <p>Nema zahtjeva.</p>
                        )}

                        {requests.map(item => {
                            const applicant = users.find(
                                person =>
                                    person.id === item.user_id
                            );

                            return (
                                <article
                                    className="admin-request"
                                    key={item.id}
                                >
                                    <h3>
                                        {applicant
                                            ? `${applicant.first_name} ${applicant.last_name}`
                                            : `Korisnik #${item.user_id}`}
                                    </h3>

                                    <p>{applicant?.email}</p>

                                    <p>
                                        Status:{" "}
                                        <strong>
                                            {statusNames[item.status]}
                                        </strong>
                                    </p>

                                    <p>
                                        Datum:{" "}
                                        {new Date(
                                            item.created_at
                                        ).toLocaleString("sr-Latn-RS")}
                                    </p>

                                    {item.rejection_reason && (
                                        <p>
                                            Razlog odbijanja:{" "}
                                            {item.rejection_reason}
                                        </p>
                                    )}

                                    {item.status === "pending" && (
                                        <>
                                            <textarea
                                                placeholder="Razlog odbijanja zahtjeva"
                                                maxLength={2000}
                                                value={
                                                    reasons[item.id] || ""
                                                }
                                                onChange={event =>
                                                    setReasons(previous => ({
                                                        ...previous,
                                                        [item.id]:
                                                            event.target.value
                                                    }))
                                                }
                                            />

                                            <div className="admin-actions">
                                                <button
                                                    className="primary-button"
                                                    disabled={busy}
                                                    onClick={() =>
                                                        reviewRequest(
                                                            item.id,
                                                            true
                                                        )
                                                    }
                                                >
                                                    Odobri
                                                </button>

                                                <button
                                                    className="admin-danger-button"
                                                    disabled={busy}
                                                    onClick={() =>
                                                        reviewRequest(
                                                            item.id,
                                                            false
                                                        )
                                                    }
                                                >
                                                    Odbij
                                                </button>
                                            </div>
                                        </>
                                    )}
                                </article>
                            );
                        })}
                    </section>

                    <section className="panel">
                        <h2>Registrovani korisnici</h2>

                        <div className="admin-table-wrapper">
                            <table className="admin-table">
                                <thead>
                                    <tr>
                                        <th>ID</th>
                                        <th>Ime i prezime</th>
                                        <th>Email</th>
                                        <th>Uloga</th>
                                        <th>Akcije</th>
                                    </tr>
                                </thead>

                                <tbody>
                                    {users.map(person => (
                                        <tr key={person.id}>
                                            <td>{person.id}</td>

                                            <td>
                                                {person.first_name}{" "}
                                                {person.last_name}
                                            </td>

                                            <td>{person.email}</td>

                                            <td>
                                                {roleNames[person.role]}
                                            </td>

                                            <td>
                                                {person.id !== user.id &&
                                                person.role !== "admin" && (
                                                    <button
                                                        className="admin-danger-button"
                                                        disabled={busy}
                                                        onClick={() =>
                                                            deleteUser(person.id)
                                                        }
                                                    >
                                                        Obriši
                                                    </button>
                                                )}
                                            </td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>
                    </section>
                </>
            )}
        </main>
    );
}