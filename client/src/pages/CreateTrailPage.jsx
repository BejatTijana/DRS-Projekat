import { useEffect, useState } from "react";
import {
    Link,
    useNavigate,
    useParams
} from "react-router-dom";

import api from "../services/api";
import { getImageUrl } from "../services/images";
import { useAuth } from "../context/AuthContext";

import "./CreateTrailPage.css";

const initialForm = {
    name: "",
    mountain_massif: "",
    trail_type: "circular",
    distance_km: "",
    elevation_gain_m: "",
    highest_point_m: "",
    latitude: "",
    longitude: "",
    recommended_season: "",
    departure_time: "",
    estimated_duration_minutes: "",
    difficulty: "easy",
    recommended_group_size: "",
    equipment: "",
    route_description: "",
    is_marked: false,
    has_water_source: false,
    has_mountain_hut: false,
    child_friendly: false,
    pets_allowed: false
};

const numericFields = [
    "distance_km",
    "elevation_gain_m",
    "highest_point_m",
    "latitude",
    "longitude",
    "estimated_duration_minutes",
    "recommended_group_size"
];

const numberInputs = [
    ["distance_km", "Dužina staze (km)", 0.001, undefined, "any"],
    ["elevation_gain_m", "Ukupan uspon (m)", 0, undefined, 1],
    ["highest_point_m", "Najviša tačka (m)", undefined, undefined, 1],
    ["latitude", "Geografska širina", -90, 90, "any"],
    ["longitude", "Geografska dužina", -180, 180, "any"],
    ["estimated_duration_minutes", "Trajanje (min)", 1, undefined, 1],
    ["recommended_group_size", "Veličina grupe", 1, undefined, 1]
];

const tags = [
    ["is_marked", "Markirana staza"],
    ["has_water_source", "Izvor vode"],
    ["has_mountain_hut", "Planinarski dom"],
    ["child_friendly", "Pogodno za djecu"],
    ["pets_allowed", "Dozvoljeni kućni ljubimci"]
];

export default function CreateTrailPage() {
    const navigate = useNavigate();
    const { id } = useParams();
    const { user } = useAuth();

    const isEditing = Boolean(id);

    const [form, setForm] = useState(initialForm);
    const [image, setImage] = useState(null);
    const [existingImage, setExistingImage] = useState(null);

    const [error, setError] = useState("");
    const [loading, setLoading] = useState(false);

    const [fetching, setFetching] = useState(isEditing);
    const [canEdit, setCanEdit] = useState(!isEditing);

    const [savedTrailId, setSavedTrailId] = useState(null);

    useEffect(() => {
        let active = true;

        setForm({ ...initialForm });
        setImage(null);
        setExistingImage(null);
        setSavedTrailId(null);
        setError("");
        setFetching(isEditing);
        setCanEdit(!isEditing);

        if (!isEditing) {
            return;
        }

        async function loadTrail() {
            try {
                const response = await api.get(
                    `/trails/${id}`
                );

                if (!active) return;

                const trail = response.data;

                if (
                    user.role !== "author" ||
                    trail.author_id !== user.id
                ) {
                    setCanEdit(false);

                    setError(
                        "Nemate dozvolu za uređivanje ove staze."
                    );

                    return;
                }

                const loadedForm = {};

                for (const field of Object.keys(initialForm)) {
                    loadedForm[field] =
                        trail[field] ?? initialForm[field];
                }

                setForm(loadedForm);
                setExistingImage(trail.image);
                setCanEdit(true);

            } catch (error) {
                if (active) {
                    setError(
                        error.response?.data?.message ||
                        "Učitavanje staze nije uspjelo."
                    );
                }
            } finally {
                if (active) {
                    setFetching(false);
                }
            }
        }

        loadTrail();

        return () => {
            active = false;
        };

    }, [id, isEditing, user.id, user.role]);

    function handleChange(event) {
        const {
            name,
            value,
            type,
            checked
        } = event.target;

        setForm(previous => ({
            ...previous,
            [name]: type === "checkbox"
                ? checked
                : value
        }));
    }

async function handleSubmit(event) {
    event.preventDefault();

    if (!canEdit || loading) return;

    setError("");

    if (!existingImage && !image) {
        setError("Slika staze je obavezna.");
        return;
    }

    if (image && image.size > 5 * 1024 * 1024) {
        setError(
            "Slika ne smije biti veća od 5 MB."
        );
        return;
    }

    const data = { ...form };

    for (const field of numericFields) {
        if (
            data[field] === "" ||
            data[field] === null
        ) {
            setError(
                "Popunite sva numerička polja."
            );
            return;
        }

        data[field] = Number(data[field]);

        if (!Number.isFinite(data[field])) {
            setError(
                "Numerički podaci nisu ispravni."
            );
            return;
        }
    }

    setLoading(true);

    let trailId = savedTrailId;

    try {
        if (!isEditing) {
            const formData = new FormData();

            formData.append(
                "data",
                JSON.stringify(data)
            );

            formData.append("image", image);

            const response = await api.post(
                "/trails",
                formData,
                {
                    headers: {
                        "Content-Type":
                            "multipart/form-data"
                    }
                }
            );

            navigate(
                `/trails/${response.data.trail.id}`,
                { replace: true }
            );

            return;
        }

        if (!trailId) {
            await api.put(
                `/trails/${id}`,
                data
            );

            trailId = id;
            setSavedTrailId(trailId);
        }

        if (image) {
            const imageData = new FormData();

            imageData.append("image", image);

            await api.post(
                `/trails/${trailId}/image`,
                imageData,
                {
                    headers: {
                        "Content-Type":
                            "multipart/form-data"
                    }
                }
            );
        }

        navigate(`/trails/${trailId}`, {
            replace: true
        });

    } catch (error) {
        const message =
            error.response?.data?.message ||
            "Došlo je do greške.";

        if (isEditing && trailId) {
            setError(
                "Podaci staze su sačuvani, ali slika " +
                "nije postavljena. " + message
            );
        } else {
            setError(message);
        }

    } finally {
        setLoading(false);
    }
}

    if (fetching) {
        return (
            <main className="page-container">
                <p>Učitavanje staze...</p>
            </main>
        );
    }

    if (!canEdit) {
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

    return (
        <main className="page-container">
            <Link to={
                isEditing
                    ? `/trails/${id}`
                    : "/trails"
            }>
                ← Povratak
            </Link>

            <section className="form-card trail-form">
                <h1>
                    {isEditing
                        ? "Uređivanje planinarske staze"
                        : "Nova planinarska staza"}
                </h1>

                {error && (
                    <p className="error-message">
                        {error}
                    </p>
                )}

                <form onSubmit={handleSubmit}>
                    <fieldset disabled={
                        loading || Boolean(savedTrailId)
                    }>
                        <legend>Osnovni podaci</legend>

                        <div className="trail-form-grid">
                            <label>
                                Naziv staze

                                <input
                                    name="name"
                                    value={form.name}
                                    onChange={handleChange}
                                    maxLength={150}
                                    required
                                />
                            </label>

                            <label>
                                Planinski masiv

                                <input
                                    name="mountain_massif"
                                    value={form.mountain_massif}
                                    onChange={handleChange}
                                    maxLength={150}
                                    required
                                />
                            </label>

                            <label>
                                Tip staze

                                <select
                                    name="trail_type"
                                    value={form.trail_type}
                                    onChange={handleChange}
                                >
                                    <option value="circular">
                                        Kružna
                                    </option>

                                    <option value="one-way">
                                        Jednosmjerna
                                    </option>

                                    <option value="summit">
                                        Uspon na vrh
                                    </option>

                                    <option value="ridge">
                                        Grebenska
                                    </option>

                                    <option value="riverside">
                                        Staza uz rijeku
                                    </option>

                                    <option value="other">
                                        Ostalo
                                    </option>
                                </select>
                            </label>

                            <label>
                                Težina

                                <select
                                    name="difficulty"
                                    value={form.difficulty}
                                    onChange={handleChange}
                                >
                                    <option value="easy">
                                        Laka
                                    </option>

                                    <option value="medium">
                                        Srednja
                                    </option>

                                    <option value="demanding">
                                        Zahtjevna
                                    </option>
                                </select>
                            </label>

                            {numberInputs.map(
                                ([name, label, min, max, step]) => (
                                    <label key={name}>
                                        {label}

                                        <input
                                            name={name}
                                            type="number"
                                            value={form[name]}
                                            onChange={handleChange}
                                            min={min}
                                            max={max}
                                            step={step}
                                            required
                                        />
                                    </label>
                                )
                            )}

                            <label>
                                Preporučena sezona

                                <input
                                    name="recommended_season"
                                    value={form.recommended_season}
                                    onChange={handleChange}
                                    maxLength={100}
                                    required
                                />
                            </label>

                            <label>
                                Vrijeme polaska

                                <input
                                    name="departure_time"
                                    type="time"
                                    value={form.departure_time}
                                    onChange={handleChange}
                                    required
                                />
                            </label>
                        </div>

                        <label>
                            Potrebna oprema

                            <textarea
                                name="equipment"
                                value={form.equipment}
                                onChange={handleChange}
                                maxLength={5000}
                                rows={4}
                                required
                            />
                        </label>

                        <label>
                            Opis rute po dionicama

                            <textarea
                                name="route_description"
                                value={form.route_description}
                                onChange={handleChange}
                                maxLength={10000}
                                rows={6}
                                required
                            />
                        </label>

                        <h3>Dodatne oznake</h3>

                        <div className="trail-checkboxes">
                            {tags.map(([name, label]) => (
                                <label key={name}>
                                    <input
                                        type="checkbox"
                                        name={name}
                                        checked={form[name]}
                                        onChange={handleChange}
                                    />

                                    {label}
                                </label>
                            ))}
                        </div>
                    </fieldset>

                    {existingImage && (
                        <div className="existing-trail-image">
                            <p>Trenutna slika staze</p>

                            <img
                                src={getImageUrl(existingImage)}
                                alt="Trenutna slika staze"
                            />

                            <small>
                                Ako ne izaberete novu sliku,
                                postojeća će biti zadržana.
                            </small>
                        </div>
                    )}

                    <label>
                        {isEditing
                            ? "Nova slika staze (opciono)"
                            : "Slika staze"}

                        <input
                            key={id || "new"}
                            type="file"
                            accept="image/jpeg,image/png,image/webp"
                            onChange={event =>
                                setImage(
                                    event.target.files[0] || null
                                )
                            }
                            disabled={loading}
                        />
                    </label>

                    <button
                        type="submit"
                        disabled={loading}
                    >
                        {loading
                            ? "Čuvanje..."
                            : savedTrailId
                                ? "Ponovi dodavanje slike"
                                : isEditing
                                    ? "Sačuvaj izmjene"
                                    : "Objavi stazu"}
                    </button>

                    {savedTrailId && existingImage && (
                        <Link to={`/trails/${savedTrailId}`}>
                            Nastavi bez nove slike
                        </Link>
                    )}
                </form>
            </section>
        </main>
    );
}