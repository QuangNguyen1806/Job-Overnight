// The backend the extension signs in to. Keep in step with API_BASE_URL in api.js and
// host_permissions in manifest.json (use http://localhost:8000 for a local backend).
const AUTH_API_URL = "https://job-overnight.onrender.com";

async function loginExtension(email, password) {

    const response = await fetch(
        `${AUTH_API_URL}/api/auth/login`,
        {
            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                email,
                password
            })
        }
    );

    const data = await response.json().catch(() => null);

    if (!response.ok) {
        throw new Error(
            typeof data?.detail === "string"
                ? data.detail
                : "Login failed."
        );
    }

    if (!data?.access_token) {
        throw new Error(
            "The server did not return an access token."
        );
    }

    await chrome.storage.session.set({
        accessToken: data.access_token
    });

    return data;
}


async function logoutExtension() {
    await chrome.storage.session.clear();
}


async function isExtensionAuthenticated() {

    const { accessToken } =
        await chrome.storage.session.get("accessToken");

    return Boolean(accessToken);
}