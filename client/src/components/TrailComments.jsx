import { useEffect, useRef, useState } from "react";

import {
    Camera,
    MessageSquare,
    Send,
    X
} from "lucide-react";

import api from "../services/api";
import { useAuth } from "../context/AuthContext";
import { getImageUrl } from "../services/images";

import "./TrailComments.css";


export default function TrailComments({ trail }) {

    const { user } = useAuth();

    const [comments, setComments] = useState([]);
    const [title, setTitle] = useState("");
    const [text, setText] = useState("");
    const [image, setImage] = useState(null);
    const [preview, setPreview] = useState("");

    const [error, setError] = useState("");
    const [success, setSuccess] = useState("");

    const [loading, setLoading] = useState(true);
    const [busy, setBusy] = useState(false);

    const fileInput = useRef(null);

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


    useEffect(() => {

        if (!image) {
            setPreview("");
            return;
        }

        const url = URL.createObjectURL(image);

        setPreview(url);

        return () => {
            URL.revokeObjectURL(url);
        };

    }, [image]);


    function removeImage() {

        setImage(null);

        if (fileInput.current) {
            fileInput.current.value = "";
        }
    }


    function handleImageChange(event) {

        const file = event.target.files[0];

        setError("");

        if (!file) return;

        if (file.size > 5 * 1024 * 1024) {

            setError(
                "Fotografija ne smije biti veća od 5 MB."
            );

            removeImage();
            return;
        }

        const allowedTypes = [
            "image/jpeg",
            "image/png",
            "image/webp"
        ];

        if (!allowedTypes.includes(file.type)) {

            setError(
                "Dozvoljeni formati su JPG, PNG i WEBP."
            );

            removeImage();
            return;
        }

        setImage(file);
    }


    async function handleSubmit(event) {

        event.preventDefault();

        setError("");
        setSuccess("");

        if (!title.trim() || !text.trim()) {

            setError("Popunite sva obavezna polja.");
            return;
        }

        setBusy(true);

        try {

            const body = new FormData();

            body.append("title", title.trim());
            body.append("text", text.trim());

            if (image) {
                body.append("image", image);
            }

            const response = await api.post(
                `/trails/${trail.id}/comments`,
                body,
                {
                    headers: {
                        "Content-Type": "multipart/form-data"
                    }
                }
            );

            setComments(previous => [
                response.data.comment,
                ...previous
            ]);

            setTitle("");
            setText("");

            removeImage();

            setSuccess(
                "Komentar je uspješno objavljen."
            );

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
        <section className="panel trail-comments-section">

            <div className="comments-heading">

                <MessageSquare
                    size={28}
                    strokeWidth={1.5}
                />

                <div>
                    <span className="comments-eyebrow">
                        ISKUSTVA PLANINARA
                    </span>

                    <h2>Komentari</h2>

                    <p>
                        Podijeli svoje iskustvo sa staze.
                    </p>
                </div>

                <span className="comments-count">
                    {comments.length}
                </span>

            </div>

            {error && (
                <p className="error-message">
                    {error}
                </p>
            )}

            {success && (
                <p className="success-message">
                    {success}
                </p>
            )}

            {canComment && (

                <form
                    className="comment-form enhanced-comment-form"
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
                            disabled={busy}
                            placeholder="Naslov tvog iskustva"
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
                            rows={5}
                            maxLength={5000}
                            disabled={busy}
                            placeholder="Kako je izgledao tvoj prelazak?"
                            required
                        />

                    </label>

                    <label className="comment-image-upload">

                        <Camera size={23} />

                        <span>
                            <strong>
                                Dodaj fotografiju
                            </strong>

                            <small>
                                JPG, PNG ili WEBP – do 5 MB
                            </small>
                        </span>

                        <input
                            ref={fileInput}
                            type="file"
                            accept="image/jpeg,image/png,image/webp"
                            disabled={busy}
                            onChange={handleImageChange}
                        />

                    </label>

                    {preview && (

                        <div className="comment-image-preview">

                            <img
                                src={preview}
                                alt="Pregled odabrane fotografije"
                            />

                            <button
                                type="button"
                                disabled={busy}
                                onClick={removeImage}
                                aria-label="Ukloni fotografiju"
                            >
                                <X size={20} />
                            </button>

                        </div>
                    )}

                    <button
                        type="submit"
                        className="primary-button comment-submit"
                        disabled={busy}
                    >

                        <Send size={17} />

                        {busy
                            ? "Objavljivanje..."
                            : "Objavi komentar"}

                    </button>

                </form>
            )}

            {loading ? (

                <p>Učitavanje komentara...</p>

            ) : comments.length === 0 ? (

                <div className="comments-empty">

                    <MessageSquare
                        size={35}
                        strokeWidth={1.2}
                    />

                    <h3>Još nema komentara.</h3>

                    <p>
                        Ovdje će biti prikazana iskustva planinara.
                    </p>

                </div>

            ) : (

                <div className="comments-list">

                    {comments.map(comment => (

                        <article
                            className="comment-card enhanced-comment-card"
                            key={comment.id}
                        >

                            <div className="comment-author">

                                <div className="comment-avatar">
                                    {comment.user_id === user.id
                                        ? "JA"
                                        : "#"}
                                </div>

                                <div>

                                    <strong>
                                        {comment.user_id === user.id
                                            ? "Moj komentar"
                                            : `Korisnik #${comment.user_id}`}
                                    </strong>

                                    <small>
                                        {new Date(
                                            comment.created_at
                                        ).toLocaleString("sr-Latn-RS")}
                                    </small>

                                </div>

                            </div>

                            <h3>{comment.title}</h3>

                            <p className="comment-text">
                                {comment.text}
                            </p>

                            {comment.image && (

                                <a
                                    href={getImageUrl(comment.image)}
                                    target="_blank"
                                    rel="noopener noreferrer"
                                >

                                    <img
                                        className="comment-photo"
                                        src={getImageUrl(comment.image)}
                                        alt="Fotografija uz komentar"
                                        loading="lazy"
                                    />

                                </a>

                            )}

                        </article>

                    ))}

                </div>

            )}

        </section>
    );
}