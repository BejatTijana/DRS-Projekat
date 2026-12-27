import {
    createContext,
    useContext,
    useState,
    useEffect,
    useCallback,
    useRef
} from "react";

import { useAuth } from "./AuthContext";
import api from "../services/api";

import {
    connectNotificationSocket
} from "../services/notificationSocket";


const NotificationContext = createContext(null);


export function NotificationProvider({ children }) {

    const { user, token, loading: authLoading } = useAuth();

    const [notifications, setNotifications] = useState([]);
    const [unreadCount, setUnreadCount] = useState(0);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");
    const [socketStatus, setSocketStatus] = useState(
        "disconnected"
    );

    const requestId = useRef(0);

    const allowed = Boolean(
        !authLoading &&
        token &&
        user &&
        ["hiker", "author"].includes(user.role)
    );

    const refreshNotifications = useCallback(async () => {

        if (!allowed) return;

        const currentRequest = ++requestId.current;

        try {
            const response = await api.get(
                "/notifications"
            );

            if (
                currentRequest !== requestId.current ||
                sessionStorage.getItem("access_token") !== token
            ) {
                return;
            }

            setNotifications(
                response.data.notifications
            );

            setUnreadCount(
                response.data.unread_count
            );

            setError("");

        } catch {

            if (
                currentRequest === requestId.current &&
                sessionStorage.getItem("access_token") === token
            ) {
                setError(
                    "Obavještenja nije moguće učitati."
                );
            }

        } finally {

            if (
                currentRequest === requestId.current &&
                sessionStorage.getItem("access_token") === token
            ) {
                setLoading(false);
            }
        }

    }, [allowed, token]);


    useEffect(() => {

        setNotifications([]);
        setUnreadCount(0);
        setError("");
        setSocketStatus("disconnected");

        if (!allowed) {
            setLoading(false);
            return;
        }

        setLoading(true);

        refreshNotifications();

        const disconnect = connectNotificationSocket({

            token,

            onNotification: () => {
                refreshNotifications();
            },

            onStatusChange: status => {

                setSocketStatus(status);

                if (status === "connected") {
                    refreshNotifications();
                }
            }
        });

        const interval = setInterval(
            refreshNotifications,
            30000
        );

        window.addEventListener(
            "focus",
            refreshNotifications
        );

        return () => {

            requestId.current += 1;

            disconnect();

            clearInterval(interval);

            window.removeEventListener(
                "focus",
                refreshNotifications
            );
        };

    }, [allowed, token, refreshNotifications]);


    async function markAsRead(notificationId) {

        if (!allowed) return;

        try {
            await api.put(
                `/notifications/${notificationId}/read`
            );

            await refreshNotifications();

        } catch {

            if (
                sessionStorage.getItem("access_token") === token
            ) {
                setError(
                    "Obavještenje nije moguće označiti kao pročitano."
                );
            }
        }
    }


    async function markAllAsRead() {

        if (!allowed) return;

        try {
            await api.put(
                "/notifications/read-all"
            );

            await refreshNotifications();

        } catch {

            if (
                sessionStorage.getItem("access_token") === token
            ) {
                setError(
                    "Obavještenja nije moguće označiti kao pročitana."
                );
            }
        }
    }


    return (
        <NotificationContext.Provider
            value={{
                notifications: allowed ? notifications : [],
                unreadCount: allowed ? unreadCount : 0,
                loading,
                error,
                socketStatus,
                refreshNotifications,
                markAsRead,
                markAllAsRead
            }}
        >
            {children}
        </NotificationContext.Provider>
    );
}


export function useNotifications() {

    return useContext(NotificationContext);
}