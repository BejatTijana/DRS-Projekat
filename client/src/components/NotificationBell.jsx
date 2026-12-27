import { Bell } from "lucide-react";
import { NavLink } from "react-router-dom";

import {
    useNotifications
} from "../context/NotificationContext";

import "./NotificationBell.css";


export default function NotificationBell() {

    const { unreadCount } = useNotifications();

    return (
        <NavLink
            to="/notifications"
            className="notification-bell"
            title="Obavještenja"
            aria-label={`Obavještenja: ${unreadCount} nepročitanih`}
        >

            <Bell size={22} strokeWidth={1.7} />

            {unreadCount > 0 && (

                <span className="notification-bell-count">
                    {unreadCount > 99 ? "99+" : unreadCount}
                </span>

            )}

        </NavLink>
    );
}