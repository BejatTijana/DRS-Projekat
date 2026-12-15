import api from "./api";

export function connectAdminSocket({
    onNotification,
    onStatusChange
}) {
    let socket = null;
    let reconnectTimer = null;
    let stopped = false;

    function connect() {
        if (stopped) return;

        const token = sessionStorage.getItem(
            "access_token"
        );

        if (!token) {
            onStatusChange("disconnected");
            return;
        }

        const url = new URL(api.defaults.baseURL);

        url.protocol =
            url.protocol === "https:" ? "wss:" : "ws:";

        url.pathname = "/ws/admin";
        url.search = "";
        url.hash = "";

        onStatusChange("connecting");

        socket = new WebSocket(url.toString());

        socket.onopen = () => {
            socket.send(JSON.stringify({ token }));
        };

        socket.onmessage = event => {
            try {
                const data = JSON.parse(event.data);

                if (data.type === "connected") {
                    onStatusChange("connected");
                }

                if (data.type === "new_role_request") {
                    onNotification(data.request);
                }

                if (data.type === "error") {
                    stopped = true;
                    onStatusChange("disconnected");
                    socket.close();
                }

            } catch (error) {
                console.error(
                    "Invalid WebSocket message",
                    error
                );
            }
        };

        socket.onerror = () => {
            onStatusChange("disconnected");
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