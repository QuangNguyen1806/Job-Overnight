const API_BASE_URL = "http://localhost:8000";

async function apiRequest(path, method = "GET", body = null) {
    const { userId } = await chrome.storage.local.get("userId");

    if (!userId) {
        throw new Error("User ID has not been configured.");
    }

    const headers = {
        "Content-Type": "application/json",
        "X-User-ID": userId
    };

    const response = await fetch(`${API_BASE_URL}${path}`, {
        method,
        headers,
        ...(body !== null && {
            body: JSON.stringify(body)
        })
    });

    const data = await response.json().catch(() => null);

    if (!response.ok) {
        const detail = data?.detail;

        throw new Error(
            typeof detail === "string"
                ? detail
                : detail
                    ? JSON.stringify(detail)
                    : `API request failed: ${response.status}`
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
