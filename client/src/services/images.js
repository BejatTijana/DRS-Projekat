import api from "./api";

export function getImageUrl(imagePath) {
    if (!imagePath) {
        return null;
    }

    const baseURL = api.defaults.baseURL.replace(
        /\/$/,
        ""
    );

    return `${baseURL}/images/${imagePath}`;
}