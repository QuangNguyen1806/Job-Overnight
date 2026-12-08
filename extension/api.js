// Keep in step with AUTH_API_URL in auth.js and host_permissions in manifest.json.
const API_BASE_URL = "https://job-overnight.onrender.com";


async function apiRequest(path, method = "GET", body = null) {
    const { accessToken } =
        await chrome.storage.session.get("accessToken");

    if (!accessToken) {
        throw new Error(
            "Sign in to Job-Overnight using the extension."
        );
    }

    const response = await fetch(`${API_BASE_URL}${path}`, {
        method,

        headers: {
            "Content-Type": "application/json",
            "Authorization": `Bearer ${accessToken}`
        },

        ...(body !== null && {
            body: JSON.stringify(body)
        })
    });

    const data = await response.json().catch(() => null);

    if (response.status === 401) {
        await chrome.storage.session.remove("accessToken");

        throw new Error(
            "Your session has expired. Please sign in again."
        );
    }

    if (!response.ok) {
        const detail = data?.detail;

        throw new Error(
            typeof detail === "string"
                ? detail
                : detail?.message
                    || (
                        detail
                            ? JSON.stringify(detail)
                            : `API request failed: ${response.status}`
                    )
        );
    }

    return data;
}

export async function prepareApplication(listingId) {
    return apiRequest(
        "/api/applications/prepare",
        "POST",
        {
            listing_id: listingId
        }
    );
}


export async function mapFields(
    applicationId,
    applicationUrl,
    fields
) {
    return apiRequest(
        `/api/applications/${applicationId}/map-fields`,
        "POST",
        {
            application_url: applicationUrl,
            fields: fields
        }
    );
}


export async function saveAutofillResults(
    applicationId,
    applicationUrl,
    resumeUploaded,
    fields
) {
    return apiRequest(
        `/api/applications/${applicationId}/results`,
        "POST",
        {
            application_url: applicationUrl,
            resume_uploaded: resumeUploaded,
            fields: fields
        }
    );
}


export async function getApplicationStatus(applicationId) {
    return apiRequest(
        `/api/applications/${applicationId}/status`
    );
}


export async function getApplicationFields(applicationId) {
    return apiRequest(
        `/api/applications/${applicationId}/fields`
    );
}


export async function confirmSubmission(applicationId) {
    return apiRequest(
        `/api/applications/${applicationId}/confirm-submission`,
        "POST",
        {
            confirmed: true
        }
    );
}
export async function resolveListing(applicationUrl) {
    return apiRequest("/api/applications/resolve-listing", "POST", {application_url: applicationUrl});
}
