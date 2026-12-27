import api from "./api";

export function connectNotificationSocket({
    token,
    onNotification,
    onStatusChange
}) {
    let socket = null;
    let reconnectTimer = null;
    let stopped = false;

    function connect() {
        if (
            stopped ||
            sessionStorage.getItem("access_token") !== token
        ) {
            return;
        }

        const url = new URL(api.defaults.baseURL);

        url.protocol =
            url.protocol === "https:" ? "wss:" : "ws:";

        url.pathname = "/ws/notifications";
        url.search = "";
        url.hash = "";

        onStatusChange("connecting");

        socket = new WebSocket(url.toString());

        socket.onopen = () => {
            if (!stopped) {
                socket.send(JSON.stringify({ token }));
            }
        };

        socket.onmessage = event => {
            if (stopped) return;

            try {
                const data = JSON.parse(event.data);

                if (data.type === "connected") {
                    onStatusChange("connected");
                }

                if (data.type === "new_notification") {
                    onNotification(data.notification);
                }

                if (data.type === "error") {
                    stopped = true;
                    onStatusChange("disconnected");
                    socket.close();
                }

            } catch (error) {
                console.error(
                    "Invalid notification message",
                    error
                );
            }
        };

        socket.onerror = () => {
            if (!stopped) {
                onStatusChange("disconnected");
            }
        };

        socket.onclose = () => {
            if (stopped) return;

            onStatusChange("disconnected");

            reconnectTimer = setTimeout(
                connect,
                3000
            );
        };
    }

    connect();

    return function disconnect() {
        stopped = true;

        clearTimeout(reconnectTimer);

        if (socket) {
            socket.close();
        }
    };
}