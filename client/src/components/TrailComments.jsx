import { useEffect, useState } from "react";

import api from "../services/api";
import { useAuth } from "../context/AuthContext";

export default function TrailComments({ trail }) {
    const { user } = useAuth();

    const [comments, setComments] = useState([]);
    const [title, setTitle] = useState("");
    const [text, setText] = useState("");
    const [error, setError] = useState("");
    const [loading, setLoading] = useState(true);
    const [busy, setBusy] = useState(false);

    const canComment =
        ["hiker", "author"].includes(user.role) &&
        user.id !== trail.author_id;

    useEffect(() => {
        let active = true;

        async function loadComments() {
            try {
                const response = await api.get(
                    `/trails/${trail.id}/comments`
                );

                if (active) {
                    setComments(response.data);
                }

            } catch (error) {
                if (active) {
                    setError(
                        error.response?.data?.message ||
                        "Učitavanje komentara nije uspjelo."
                    );
                }
            } finally {
                if (active) {
                    setLoading(false);
                }
            }
        }

        loadComments();

        return () => {
            active = false;
        };

    }, [trail.id]);

    async function handleSubmit(event) {
        event.preventDefault();

        setError("");

        if (!title.trim() || !text.trim()) {
            setError("Popunite sva polja.");
            return;
        }

        setBusy(true);

        try {
            const response = await api.post(
                `/trails/${trail.id}/comments`,
                {
                    title: title.trim(),
                    text: text.trim()
                }
            );

            setComments(previous => [
                response.data.comment,
                ...previous
            ]);

            setTitle("");
            setText("");

        } catch (error) {
            setError(
                error.response?.data?.message ||
                "Dodavanje komentara nije uspjelo."
            );
        } finally {
            setBusy(false);
        }
    }

    return (
        <section className="panel">
            <h2>Komentari</h2>

            {error && (
                <p className="error-message">
                    {error}
                </p>
            )}

            {canComment && (
                <form
                    className="comment-form"
                    onSubmit={handleSubmit}
                >
                    <label>
                        Naslov komentara

                        <input
                            value={title}
                            onChange={event =>
                                setTitle(event.target.value)
                            }
                            maxLength={150}
                            required
                        />
                    </label>

                    <label>
                        Komentar

                        <textarea
                            value={text}
                            onChange={event =>
                                setText(event.target.value)
                            }
                            rows={4}
                            maxLength={5000}
                            required
                        />
                    </label>

                    <button
                        type="submit"
                        className="primary-button"
                        disabled={busy}
                    >
                        Objavi komentar
                    </button>
                </form>
            )}

            {loading ? (
                <p>Učitavanje komentara...</p>
            ) : comments.length === 0 ? (
                <p>Još nema komentara.</p>
            ) : (
                <div className="comments-list">
                    {comments.map(comment => (
                        <article
                            className="comment-card"
                            key={comment.id}
                        >
                            <h3>{comment.title}</h3>

                            <p>{comment.text}</p>

                            <small>
                                Korisnik #{comment.user_id}
                                {" · "}
                                {new Date(
                                    comment.created_at
                                ).toLocaleString("sr-Latn-RS")}
                            </small>
                        </article>
                    ))}
                </div>
            )}
        </section>
    );
}