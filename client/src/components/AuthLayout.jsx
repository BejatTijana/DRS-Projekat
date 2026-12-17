
import heroImage from "../assets/hero.png";
import "../pages/AuthPage.css";

export default function AuthLayout({
    mode,
    children
}) {
    const isRegister = mode === "register";

    return (
        <main className={`auth-atlas auth-${mode}`}>

            <aside
                className="auth-landscape"
                style={{
                    backgroundImage: `url(${heroImage})`
                }}
            >
                <div className="auth-landscape-top">
                    <span>TRAG. / TERENSKO IZDANJE</span>
                    <span>2026</span>
                </div>

                <div className="auth-landscape-content">

                    <span className="auth-coordinate">
                        IZVAN UOBIČAJENIH PUTEVA
                    </span>

                    <h2>
                        {isRegister
                            ? "Nepoznati pravci."
                            : "Poznati osjećaj."}

                        <em>
                            {isRegister
                                ? "Novi horizonti."
                                : "Novi horizonti."}
                        </em>
                    </h2>

                    <p>
                        {isRegister
                            ? "Svaka velika avantura počinje jednim korakom."
                            : "Priroda ne poznaje granice. Zašto bi ih poznavao tvoj put?"}
                    </p>

                </div>

                <div className="auth-landscape-bottom">
                    <span>PRIRODA / KRETANJE / SLOBODA</span>
                    <span>↗</span>
                </div>
            </aside>

            <section className="auth-form-side">

                <div className="auth-edition">
                    <span>
                        {isRegister
                            ? "02 / NOVI ČLAN"
                            : "01 / PRISTUP ATLASU"}
                    </span>

                    <span>TRAG.</span>
                </div>

                {children}

                <footer className="auth-footer">
                    <span>DIGITALNI PLANINARSKI ATLAS</span>
                    <span>DRS / 2026–2027</span>
                </footer>

            </section>

        </main>
    );
}
