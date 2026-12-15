import {
    createContext,
    useContext,
    useState,
    useEffect,
    useCallback
} from "react";

import api from "../services/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
    const [token, setToken] = useState(
        () => sessionStorage.getItem("access_token")
    );

    const [user, setUser] = useState(() => {
        try {
            return JSON.parse(
                sessionStorage.getItem("user")
            );
        } catch {
            return null;
        }
    });

    const [loading, setLoading] = useState(true);

    const clearSession = useCallback(() => {
        sessionStorage.removeItem("access_token");
        sessionStorage.removeItem("user");

        setToken(null);
        setUser(null);
    }, []);

    const updateUser = useCallback((updatedUser) => {
        sessionStorage.setItem(
            "user",
            JSON.stringify(updatedUser)
        );

        setUser(previous => {
            if (
                JSON.stringify(previous) ===
                JSON.stringify(updatedUser)
            ) {
                return previous;
            }

            return updatedUser;
        });
    }, []);

    useEffect(() => {
        window.addEventListener(
            "auth-expired",
            clearSession
        );

        return () => {
            window.removeEventListener(
                "auth-expired",
                clearSession
            );
        };
    }, [clearSession]);

    useEffect(() => {
        let active = true;

        async function verifySession() {
            const currentToken =
                sessionStorage.getItem("access_token");

            if (!currentToken) {
                if (active) {
                    clearSession();
                    setLoading(false);
                }

                return;
            }

            try {
                const response = await api.get("/users/me");

                if (
                    active &&
                    sessionStorage.getItem("access_token")
                        === currentToken
                ) {
                    updateUser(response.data);
                }

            } catch {
                if (
                    active &&
                    sessionStorage.getItem("access_token")
                        === currentToken
                ) {
                    clearSession();
                }
            } finally {
                if (active) {
                    setLoading(false);
                }
            }
        }

        verifySession();

        return () => {
            active = false;
        };
    }, [clearSession, updateUser]);

    useEffect(() => {
        if (!token) return;

        let active = true;
        let refreshing = false;

        async function refreshUser() {
            if (
                refreshing ||
                sessionStorage.getItem("access_token") !== token
            ) {
                return;
            }

            refreshing = true;

            try {
                const response = await api.get("/users/me");

                if (
                    active &&
                    sessionStorage.getItem("access_token") === token
                ) {
                    updateUser(response.data);
                }

            } catch {
                // Invalid tokens are handled by the interceptor.
                // Temporary network errors do not end the session.
            } finally {
                refreshing = false;
            }
        }

        const interval = setInterval(
            refreshUser,
            30000
        );

        window.addEventListener(
            "focus",
            refreshUser
        );

        return () => {
            active = false;

            clearInterval(interval);

            window.removeEventListener(
                "focus",
                refreshUser
            );
        };
    }, [token, updateUser]);

    async function login(email, password) {
        const response = await api.post("/auth/login", {
            email,
            password
        });

        const { access_token, user } = response.data;

        sessionStorage.setItem(
            "access_token",
            access_token
        );

        setToken(access_token);
        updateUser(user);

        return user;
    }

    async function logout() {
        if (token) {
            await api.post("/auth/logout");
        }

        clearSession();
    }

    return (
        <AuthContext.Provider
            value={{
                token,
                user,
                login,
                logout,
                updateUser,
                loading,
                isAuthenticated: Boolean(token && user)
            }}
        >
            {children}
        </AuthContext.Provider>
    );
}

export function useAuth() {
    return useContext(AuthContext);
}