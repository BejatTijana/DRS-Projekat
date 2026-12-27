import { useEffect, useState } from "react";

import {
    Sun,
    Cloud,
    CloudSun,
    CloudFog,
    CloudRain,
    CloudSnow,
    CloudLightning,
    Wind,
    Droplets,
    Eye,
    Thermometer,
    RefreshCw,
    AlertTriangle
} from "lucide-react";

import api from "../services/api";
import "./TrailWeather.css";


function getWeatherCondition(code) {
    if (code === 0) {
        return { label: "Vedro", Icon: Sun };
    }

    if (code === 1 || code === 2) {
        return {
            label: "Djelimično oblačno",
            Icon: CloudSun
        };
    }

    if (code === 3) {
        return { label: "Oblačno", Icon: Cloud };
    }

    if (code === 45 || code === 48) {
        return { label: "Magla", Icon: CloudFog };
    }

    if ([51, 53, 55, 56, 57].includes(code)) {
        return {
            label: "Rosulja",
            Icon: CloudRain
        };
    }

    if (
        [61, 63, 65, 66, 67, 80, 81, 82].includes(code)
    ) {
        return {
            label: "Kiša",
            Icon: CloudRain
        };
    }

    if (
        [71, 73, 75, 77, 85, 86].includes(code)
    ) {
        return {
            label: "Snijeg",
            Icon: CloudSnow
        };
    }

    if ([95, 96, 99].includes(code)) {
        return {
            label: "Grmljavina",
            Icon: CloudLightning
        };
    }

    return {
        label: "Nepoznati uslovi",
        Icon: Cloud
    };
}


function formatValue(value, unit) {
    if (value === null || value === undefined) {
        return "Nije dostupno";
    }

    return `${value.toLocaleString("sr-Latn")} ${unit}`;
}


function formatVisibility(value) {
    if (value === null || value === undefined) {
        return "Nije dostupno";
    }

    if (value >= 1000) {
        return formatValue(value / 1000, "km");
    }

    return formatValue(value, "m");
}


function formatDay(value) {
    return new Date(
        `${value}T12:00:00Z`
    ).toLocaleDateString("sr-Latn", {
        weekday: "long",
        day: "numeric",
        month: "short",
        timeZone: "UTC"
    });
}


export default function TrailWeather({ trail }) {
    const [weather, setWeather] = useState(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");
    const [refresh, setRefresh] = useState(0);

    useEffect(() => {
        let active = true;

        const controller = new AbortController();

        async function loadWeather() {
            setLoading(true);
            setError("");
            setWeather(null);

            try {
                const response = await api.get(
                    `/trails/${trail.id}/weather`,
                    {
                        signal: controller.signal,
                        timeout: 15000
                    }
                );

                if (active) {
                    setWeather(response.data.weather);
                }

            } catch {
                if (active) {
                    setError(
                        "Vremenska prognoza trenutno nije dostupna."
                    );
                }

            } finally {
                if (active) {
                    setLoading(false);
                }
            }
        }

        loadWeather();

        return () => {
            active = false;
            controller.abort();
        };

    }, [
        trail.id,
        trail.latitude,
        trail.longitude,
        refresh
    ]);


    return (
        <section className="trail-weather">

            <div className="weather-heading">
                <div>
                    <span className="weather-eyebrow">
                        PLANIRAJ SVOJ USPON
                    </span>

                    <h2>Vremenski uslovi na vrhu</h2>

                    <p>
                        {trail.name} · {trail.highest_point_m} m
                    </p>
                </div>

                <button
                    type="button"
                    className="weather-refresh"
                    disabled={loading}
                    onClick={() => setRefresh(
                        value => value + 1
                    )}
                    aria-label="Osvježi prognozu"
                    title="Osvježi prognozu"
                >
                    <RefreshCw
                        size={19}
                        className={
                            loading ? "weather-spinning" : ""
                        }
                    />
                </button>
            </div>

            {loading && (
                <div className="weather-status">
                    Učitavanje vremenske prognoze...
                </div>
            )}

            {error && (
                <div className="weather-status weather-error">
                    <AlertTriangle size={22} />
                    <div>
                        <strong>{error}</strong>
                        <p>
                            Ostale informacije o stazi
                            su i dalje dostupne.
                        </p>
                    </div>
                </div>
            )}

            {!loading && weather && (
                <>
                    {weather.stale && (
                        <div className="weather-status weather-error">
                            <AlertTriangle size={20} />
                            Prikazani su posljednji dostupni podaci.
                            Prognoza možda nije ažurna.
                        </div>
                    )}

                    <CurrentWeather
                        current={weather.current}
                    />

                    <div className="weather-forecast">
                        <h3>Trodnevna prognoza</h3>

                        <div className="weather-days">
                            {weather.daily.time.map(
                                (day, index) => (
                                    <ForecastDay
                                        key={day}
                                        day={day}
                                        index={index}
                                        daily={weather.daily}
                                    />
                                )
                            )}
                        </div>
                    </div>

                    <div className="weather-footer">
                        <span>
                            Izvor:{" "}
                            <a
                                href="https://open-meteo.com/"
                                target="_blank"
                                rel="noreferrer"
                            >
                                Open-Meteo
                            </a>
                        </span>

                        <span>
                            Ažurirano:{" "}
                            {new Date(
                                weather.fetched_at
                            ).toLocaleString("sr-Latn")}
                        </span>
                    </div>

                    <p className="weather-disclaimer">
                        Prognoza je procjena za područje
                        najviše tačke staze. Vremenski
                        uslovi na planini mogu se brzo
                        promijeniti.
                    </p>
                </>
            )}

        </section>
    );
}


function CurrentWeather({ current }) {
    const { label, Icon } = getWeatherCondition(
        current.weather_code
    );

    const metrics = [
        [
            Wind,
            "Brzina vjetra",
            formatValue(current.wind_speed_10m, "km/h")
        ],
        [
            Droplets,
            "Padavine",
            formatValue(current.precipitation, "mm")
        ],
        [
            Eye,
            "Vidljivost",
            formatVisibility(current.visibility)
        ]
    ];

    return (
        <div className="weather-current">

            <div className="weather-temperature">
                <Icon size={76} strokeWidth={1.3} />

                <div>
                    <strong>
                        {formatValue(
                            current.temperature_2m,
                            "°C"
                        )}
                    </strong>

                    <span>{label}</span>
                </div>
            </div>

            <div className="weather-metrics">
                {metrics.map(([MetricIcon, name, value]) => (
                    <div
                        className="weather-metric"
                        key={name}
                    >
                        <MetricIcon
                            size={23}
                            strokeWidth={1.6}
                        />

                        <span>{name}</span>

                        <strong>{value}</strong>
                    </div>
                ))}
            </div>

        </div>
    );
}


function ForecastDay({ day, index, daily }) {
    const { label, Icon } = getWeatherCondition(
        daily.weather_code[index]
    );

    return (
        <article className="weather-day">

            <h4>{formatDay(day)}</h4>

            <Icon
                size={43}
                strokeWidth={1.5}
                className="weather-day-icon"
            />

            <p>{label}</p>

            <div className="weather-day-temperatures">
                <Thermometer size={17} />

                <strong>
                    {formatValue(
                        daily.temperature_2m_max[index],
                        "°C"
                    )}
                </strong>

                <span>
                    {formatValue(
                        daily.temperature_2m_min[index],
                        "°C"
                    )}
                </span>
            </div>

            <div className="weather-day-detail">
                <Wind size={16} />

                {formatValue(
                    daily.wind_speed_10m_max[index],
                    "km/h"
                )}
            </div>

            <div className="weather-day-detail">
                <Droplets size={16} />

                {formatValue(
                    daily.precipitation_sum[index],
                    "mm"
                )}
            </div>

        </article>
    );
}