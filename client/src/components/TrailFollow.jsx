import { useEffect, useState } from "react";
import { Bell, BellRing } from "lucide-react";

import api from "../services/api";
import { useAuth } from "../context/AuthContext";

import "./TrailFollow.css";


export default function TrailFollow({ trail }) {

    const { user } = useAuth();

    const [following, setFollowing] = useState(false);
    const [loading, setLoading] = useState(true);
    const [busy, setBusy] = useState(false);
    const [error, setError] = useState("");
    const [success, setSuccess] = useState("");

    const canFollow = ["hiker", "author"].includes(
        user?.role
    );

    useEffect(() => {

        if (!canFollow) return;

        let active = true;

        async function loadStatus() {

            setLoading(true);
            setError("");
            setSuccess("");

            try {
                const response = await api.get(
                    `/trails/${trail.id}/follow`
                );

                if (active) {
                    setFollowing(response.data.following);
                }

            } catch (error) {

                if (active) {
                    setError(
                        error.response?.data?.message ||
                        "Učitavanje statusa praćenja nije uspjelo."
                    );
                }

            } finally {

                if (active) {
                    setLoading(false);
                }
            }
        }

        loadStatus();

        return () => {
            active = false;
        };

    }, [trail.id, user?.id, canFollow]);


    async function toggleFollow() {

        setBusy(true);
        setError("");
        setSuccess("");

        try {

            const response = following
                ? await api.delete(
                    `/trails/${trail.id}/follow`
                )
                : await api.post(
                    `/trails/${trail.id}/follow`
                );

            setFollowing(response.data.following);

            setSuccess(
                response.data.following
                    ? "Sada pratiš ovu stazu."
                    : "Više ne pratiš ovu stazu."
            );

        } catch (error) {

            setError(
                error.response?.data?.message ||
                "Izmjena statusa praćenja nije uspjela."
            );

        } finally {
            setBusy(false);
        }
    }

    if (!canFollow) return null;

    return (
        <section className="trail-follow-panel">

            <div className="trail-follow-description">

                <span className="trail-follow-eyebrow">
                    OSTANI U TOKU
                </span>

                <h2>Prati ovu stazu</h2>

                <p>
                    Prati nove prelaske i vremenska
                    upozorenja za ovu planinarsku stazu.
                </p>

            </div>

            <div className="trail-follow-actions">

                <button
                    type="button"
                    className={
                        following
                            ? "trail-follow-button following"
                            : "trail-follow-button"
                    }
                    onClick={toggleFollow}
                    disabled={loading || busy || Boolean(error && !success)}
                    aria-pressed={following}
                >

                    {following
                        ? <BellRing size={19} />
                        : <Bell size={19} />
                    }

                    {loading
                        ? "Učitavanje..."
                        : busy
                            ? "Sačekaj..."
                            : following
                                ? "Prestani pratiti"
                                : "Prati stazu"
                    }

                </button>

                {following && !loading && (
                    <span className="trail-follow-status">
                        Pratiš ovu stazu
                    </span>
                )}

            </div>

            {error && (
                <p className="error-message">
                    {error} Osvježi stranicu i pokušaj ponovo.
                </p>
            )}

            {success && (
                <p className="success-message">
                    {success}
                </p>
            )}

        </section>
    );
}