import { useState } from "react";
import { Link } from "react-router-dom";

import {
    Bell,
    Mountain,
    CloudLightning,
    Check,
    CheckCheck,
    RefreshCw
} from "lucide-react";

import {
    useNotifications
} from "../context/NotificationContext";

import "./NotificationsPage.css";


export default function NotificationsPage() {

    const {
        notifications,
        unreadCount,
        loading,
        error,
        socketStatus,
        refreshNotifications,
        markAsRead,
        markAllAsRead
    } = useNotifications();

    const [filter, setFilter] = useState("all");
    const [busy, setBusy] = useState(false);

    const visibleNotifications = notifications.filter(
        notification => {
            if (filter === "unread") {
                return !notification.is_read;
            }

            if (filter === "weather") {
                return notification.notification_type
                    === "weather_alert";
            }

            if (filter === "crossings") {
                return notification.notification_type
                    === "new_crossing";
            }

            return true;
        }
    );

    async function handleReadAll() {

        setBusy(true);

        try {
            await markAllAsRead();
        } finally {
            setBusy(false);
        }
    }

    function formatDate(value) {

        return new Date(value).toLocaleString("sr-Latn-RS", {
            day: "2-digit",
            month: "2-digit",
            year: "numeric",
            hour: "2-digit",
            minute: "2-digit"
        });
    }

    return (
        <main className="notifications-page">

            <header className="notifications-heading">

                <div>
                    <span className="notifications-eyebrow">
                        TVOJ PLANINARSKI ATLAS
                    </span>

                    <h1>Obavještenja</h1>

                    <p>
                        Prati nove prelaske staza i vremenska
                        upozorenja na jednom mjestu.
                    </p>
                </div>

                <button
                    className="notification-primary-button"
                    onClick={handleReadAll}
                    disabled={unreadCount === 0 || busy}
                >
                    <CheckCheck size={18} />
                    Označi sva kao pročitana
                </button>

            </header>

            <section className="notifications-summary">

                <div>
                    <span>Ukupno obavještenja</span>
                    <strong>{notifications.length}</strong>
                </div>

                <div>
                    <span>Nepročitana</span>
                    <strong>{unreadCount}</strong>
                </div>

                <div>
                    <span>Veza sa serverom</span>

                    <strong className={
                        socketStatus === "connected"
                            ? "notification-connected"
                            : "notification-disconnected"
                    }>
                        {socketStatus === "connected"
                            ? "Uživo"
                            : socketStatus === "connecting"
                                ? "Povezivanje"
                                : "Van mreže"}
                    </strong>
                </div>

            </section>

            <div className="notifications-toolbar">

                <div className="notifications-filters">

                    {[
                        ["all", "Sva"],
                        ["unread", "Nepročitana"],
                        ["weather", "Vremenska upozorenja"],
                        ["crossings", "Prelasci staza"]
                    ].map(([value, label]) => (

                        <button
                            key={value}
                            className={
                                filter === value
                                    ? "notification-filter active"
                                    : "notification-filter"
                            }
                            onClick={() => setFilter(value)}
                        >
                            {label}
                        </button>

                    ))}

                </div>

                <button
                    className="notification-refresh"
                    onClick={refreshNotifications}
                    aria-label="Osvježi obavještenja"
                    title="Osvježi obavještenja"
                >
                    <RefreshCw size={19} />
                </button>

            </div>

            {error && (
                <p className="error-message">
                    {error}
                </p>
            )}

            {loading ? (

                <p>Učitavanje obavještenja...</p>

            ) : visibleNotifications.length === 0 ? (

                <div className="notifications-empty">

                    <Bell size={38} />

                    <h2>Nema obavještenja</h2>

                    <p>
                        Trenutno nema obavještenja
                        za odabrani filter.
                    </p>

                    <Link to="/trails">
                        Istraži staze
                    </Link>

                </div>

            ) : (

                <section className="notifications-list">

                    {visibleNotifications.map(notification => (

                        <article
                            key={notification.id}
                            className={
                                `notification-card ${
                                    !notification.is_read
                                        ? "unread"
                                        : ""
                                }`
                            }
                        >

                            <div className={
                                `notification-type-icon ${
                                    notification.notification_type
                                        === "weather_alert"
                                        ? "weather"
                                        : "crossing"
                                }`
                            }>

                                {notification.notification_type
                                    === "weather_alert"
                                    ? <CloudLightning size={25} />
                                    : <Mountain size={25} />
                                }

                            </div>

                            <div className="notification-content">

                                <span className="notification-type">

                                    {notification.notification_type
                                        === "weather_alert"
                                        ? "Vremensko upozorenje"
                                        : "Novi prelazak staze"}

                                </span>

                                <h2>{notification.title}</h2>

                                <p>{notification.message}</p>

                                <time dateTime={notification.created_at}>
                                    {formatDate(notification.created_at)}
                                </time>

                                {notification.trail_id && (

                                    <Link
                                        className="notification-trail-link"
                                        to={`/trails/${notification.trail_id}`}
                                    >
                                        Pogledaj stazu
                                    </Link>

                                )}

                            </div>

                            <div className="notification-actions">

                                {!notification.is_read ? (

                                    <>
                                        <span className="notification-dot" />

                                        <button
                                            onClick={() =>
                                                markAsRead(notification.id)
                                            }
                                            title="Označi kao pročitano"
                                            aria-label="Označi kao pročitano"
                                        >
                                            <Check size={19} />
                                        </button>
                                    </>

                                ) : (

                                    <span className="notification-read-label">
                                        Pročitano
                                    </span>

                                )}

                            </div>

                        </article>

                    ))}

                </section>

            )}

        </main>
    );
}