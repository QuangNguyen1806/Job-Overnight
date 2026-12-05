import * as api from "./api.js";

globalThis.api = api;


const activeOperations = new Set();

function isSupportedURL(url) {
    try {
        const parsed = new URL(url);

        return (
            parsed.protocol === "https:" &&
            [
                "job-boards.greenhouse.io",
                "boards.greenhouse.io"
            ].includes(parsed.hostname)
        );
    } catch {
        return false;
    }
}

function normalizeApplicationURL(url) {
    const parsed = new URL(url);

    return (
        parsed.origin +
        parsed.pathname.replace(/\/+$/, "")
    );
}

async function getSupportedTab(tabId) {
    const tab = await chrome.tabs.get(tabId);

    if (!tab.url || !isSupportedURL(tab.url)) {
        throw new Error(
            "Open a supported Greenhouse application page."
        );
    }

    return tab;
}

// ==========================================
// CONTENT SCRIPT INJECTION
// ==========================================

async function ensureContentScript(tabId) {
    await getSupportedTab(tabId);

    const check = await chrome.scripting.executeScript({
        target: { tabId },
        func: () =>
            typeof validateApplicationFields === "function"
    });

    if (!check[0]?.result) {
        await chrome.scripting.executeScript({
            target: { tabId },
            files: ["content.js"]
        });
    }
}

async function sendToContent(tabId, message) {
    const response = await chrome.tabs.sendMessage(
        tabId,
        message
    );

    if (!response?.success) {
        throw new Error(
            response?.error || "Content script operation failed."
        );
    }

    return response;
}

// ==========================================
// WORKFLOW STATE
// ==========================================

function getStateKey(tabId) {
    return `autofill_state_${tabId}`;
}

async function getWorkflowState(tabId) {
    const key = getStateKey(tabId);
    const data = await chrome.storage.session.get(key);

    return data[key] || null;
}

async function updateWorkflowState(tabId, changes) {
    const key = getStateKey(tabId);
    const current = await getWorkflowState(tabId);

    const updated = {
        ...current,
        ...changes,
        tabId,
        updatedAt: new Date().toISOString()
    };

    await chrome.storage.session.set({
        [key]: updated
    });

    return updated;
}

async function verifyWorkflowTab(tabId, state) {
    const tab = await getSupportedTab(tabId);

    if (
        normalizeApplicationURL(tab.url) !==
        normalizeApplicationURL(state.applicationUrl)
    ) {
        throw new Error(
            "The application page has changed. Start autofill again."
        );
    }

    return tab;
}

// ==========================================
// PREVENT CONCURRENT OPERATIONS
// ==========================================

async function runExclusive(tabId, operation) {
    if (activeOperations.has(tabId)) {
        throw new Error(
            "An autofill operation is already running."
        );
    }

    activeOperations.add(tabId);

    try {
        return await operation();
    } catch (error) {
        await updateWorkflowState(tabId, {
            stage: "error",
            error: error.message
        });

        throw error;
    } finally {
        activeOperations.delete(tabId);
    }
}

// ==========================================
// START AUTOFILL
// ==========================================

async function startAutofill(tabId) {
    return runExclusive(tabId, async () => {
        const tab = await getSupportedTab(tabId);


        await chrome.storage.session.remove(
            getStateKey(tabId)
        );

        await updateWorkflowState(tabId, {
            stage: "preparing",
            applicationUrl: normalizeApplicationURL(tab.url),
            error: null
        });

        const listing = await api.resolveListing(normalizeApplicationURL(tab.url));
        const listingId = listing.listing_id;
        await verifyWorkflowTab(tabId, {applicationUrl: listing.application_url});
        await updateWorkflowState(tabId, {listingId, listingTitle: listing.title});

        // Step 1: Prepare application.
        const application =
            await api.prepareApplication(listingId);

        if (
            normalizeApplicationURL(tab.url) !==
            normalizeApplicationURL(
                application.application_url
            )
        ) {
            throw new Error(
                "The selected listing does not match this page."
            );
        }

        await updateWorkflowState(tabId, {
            applicationId: application.application_id,
            applicationUrl: application.application_url,
            stage: "detecting"
        });

        // Step 2: Ensure content script exists.
        await ensureContentScript(tabId);

        // Step 3: Detect fields.
        const detection = await sendToContent(tabId, {
            action: "DETECT_FIELDS"
        });

        if (!detection.fields?.length) {
            throw new Error(
                "No application fields were detected."
            );
        }

        if (
            normalizeApplicationURL(
                detection.application_url
            ) !==
            normalizeApplicationURL(
                application.application_url
            )
        ) {
            throw new Error(
                "Application page changed during detection."
            );
        }

        await updateWorkflowState(tabId, {
            stage: "mapping",
            detectedFields: detection.fields,
            totalFields: detection.total_fields
        });

        // Step 4: Map fields using backend.
        const mapping = await api.mapFields(
            application.application_id,
            detection.application_url,
            detection.fields
        );

        await updateWorkflowState(tabId, {
            stage: "populating",
            mappedFields: mapping.mapped_fields,
            manualReviewFieldIds:
                mapping.manual_review_field_ids,
            mappedCount: Object.keys(
                mapping.mapped_fields
            ).length
        });

        await verifyWorkflowTab(tabId, {
            applicationUrl: application.application_url
        });

        // Step 5: Populate application.
        const population = await sendToContent(tabId, {
            action: "POPULATE_APPLICATION_FIELDS",
            mappedFields: mapping.mapped_fields,
            detectedFields: detection.fields
        });

        const state = await updateWorkflowState(tabId, {
            stage: "awaiting_review",
            populationResults: population.results,
            message:
                "Autofill complete. Attach your resume and review the application."
        });

        console.log("Autofill completed:", {
            applicationId: state.applicationId,
            totalFields: state.totalFields,
            mappedCount: state.mappedCount,
            stage: state.stage
        });

        return state;
    });
}

// ==========================================
// VALIDATE AND SAVE RESULTS
// ==========================================

async function validateAndSave(tabId) {
    return runExclusive(tabId, async () => {
        const state = await getWorkflowState(tabId);

        if (
            !state?.applicationId ||
            !state.detectedFields ||
            !state.mappedFields
        ) {
            throw new Error(
                "Start autofill before validating."
            );
        }

        if (
            ![
                "awaiting_review",
                "review_required",
                "ready_for_review"
            ].includes(state.stage)
        ) {
            throw new Error(
                "Autofill has not reached the review stage."
            );
        }

        await verifyWorkflowTab(tabId, state);
        await ensureContentScript(tabId);

        await updateWorkflowState(tabId, {
            stage: "validating",
            error: null
        });

        // Validate current browser fields.
        const validation = await sendToContent(tabId, {
            action: "VALIDATE_APPLICATION_FIELDS",
            detectedFields: state.detectedFields,
            mappedFields: state.mappedFields,
            manualReviewFieldIds:
                state.manualReviewFieldIds || []
        });

        await verifyWorkflowTab(tabId, state);

        await updateWorkflowState(tabId, {
            stage: "saving"
        });

        // Save results to PostgreSQL.
        const saved = await api.saveAutofillResults(
            state.applicationId,
            state.applicationUrl,
            validation.resume_uploaded,
            validation.fields
        );

        const updated = await updateWorkflowState(
            tabId,
            {
                stage: saved.autofill_status,
                resumeUploaded: saved.resume_uploaded,
                totalFields: saved.total_fields,
                populatedFields: saved.populated_fields,
                verifiedFields: saved.verified_fields,
                manualReviewCount:
                    saved.manual_review_count,
                submissionStatus:
                    saved.submission_status,
                message: saved.message
            }
        );

        console.log("Validation and save completed:", {
            applicationId: updated.applicationId,
            stage: updated.stage,
            verifiedFields: updated.verifiedFields,
            manualReviewCount:
                updated.manualReviewCount
        });

        return updated;
    });
}

// ==========================================
// CONFIRM MANUAL SUBMISSION
// ==========================================

async function confirmManualSubmission(
    tabId,
    confirmed = false
) {
    if (confirmed !== true) {
        throw new Error(
            "Explicit submission confirmation is required."
        );
    }

    return runExclusive(tabId, async () => {
        const state = await getWorkflowState(tabId);

        if (!state?.applicationId) {
            throw new Error("No application found.");
        }

        if (
            ![
                "review_required",
                "ready_for_review",
                "completed"
            ].includes(state.stage)
        ) {
            throw new Error(
                "Validate and save the application first."
            );
        }

        const saved = await api.confirmSubmission(
            state.applicationId
        );

        return updateWorkflowState(tabId, {
            stage: "completed",
            submissionStatus: saved.submission_status,
            message: saved.message,
            error: null
        });
    });
}

// Remove workflow data when a tab closes.
chrome.tabs.onRemoved.addListener(tabId => {
    chrome.storage.session.remove(
        getStateKey(tabId)
    ).catch(console.error);
});

// Temporary development access.
globalThis.startAutofill = startAutofill;
globalThis.validateAndSave = validateAndSave;
globalThis.getWorkflowState = getWorkflowState;
globalThis.confirmManualSubmission =
    confirmManualSubmission;


chrome.runtime.onInstalled.addListener(() => {
    console.log("Job-Overnight extension installed.");
});

async function clickAtPosition(tabId, x, y) {
    const target = { tabId };

    await chrome.debugger.attach(target, "1.3");

    try {
        await chrome.debugger.sendCommand(
            target,
            "Input.dispatchMouseEvent",
            {
                type: "mousePressed",
                x,
                y,
                button: "left",
                clickCount: 1
            }
        );

        await chrome.debugger.sendCommand(
            target,
            "Input.dispatchMouseEvent",
            {
                type: "mouseReleased",
                x,
                y,
                button: "left",
                clickCount: 1
            }
        );
    } finally {
        await chrome.debugger.detach(target);
    }
}

async function typeWithCDP(tabId, text) {
    const target = { tabId };

    await chrome.debugger.attach(target, "1.3");

    try {
        await chrome.debugger.sendCommand(
            target,
            "Input.insertText",
            {
                text: String(text)
            }
        );
    } finally {
        await chrome.debugger.detach(target);
    }
}

chrome.runtime.onMessage.addListener(
    (message, sender, sendResponse) => {
        if (sender.id !== chrome.runtime.id) {
            return;
        }

        const workflowActions = [
            "START_AUTOFILL",
            "VALIDATE_AND_SAVE",
            "GET_WORKFLOW_STATE",
            "CONFIRM_MANUAL_SUBMISSION"
        ];

        if (workflowActions.includes(message.action)) {
            // Only extension pages should initiate workflows.
            if (
                !sender.url?.startsWith(
                    chrome.runtime.getURL("")
                )
            ) {
                sendResponse({
                    success: false,
                    error: "Unauthorized workflow request."
                });

                return;
            }

            const tabId = message.tabId;

            if (!Number.isInteger(tabId)) {
                sendResponse({
                    success: false,
                    error: "Invalid tab ID."
                });

                return;
            }

            async function handleWorkflow() {
                switch (message.action) {
                    case "START_AUTOFILL":
                        return startAutofill(tabId);

                    case "VALIDATE_AND_SAVE":
                        return validateAndSave(tabId);

                    case "GET_WORKFLOW_STATE":
                        return getWorkflowState(tabId);

                    case "CONFIRM_MANUAL_SUBMISSION":
                        return confirmManualSubmission(
                            tabId,
                            message.confirmed
                        );
                }
            }

            handleWorkflow()
                .then(result => {
                    sendResponse({
                        success: true,
                        result
                    });
                })
                .catch(error => {
                    sendResponse({
                        success: false,
                        error: error.message
                    });
                });

            return true;
        }


        if (message.action === "CDP_CLICK") {
            const tabId = sender.tab?.id;

            if (!tabId) {
                sendResponse({
                    success: false,
                    error: "No tab ID available."
                });
                return;
            }

            clickAtPosition(tabId, message.x, message.y)
                .then(() => {
                    sendResponse({ success: true });
                })
                .catch(error => {
                    sendResponse({
                        success: false,
                        error: error.message
                    });
                });

            return true;
        }
        if (message.action === "CDP_TYPE") {
            const tabId = sender.tab?.id;

            if (!tabId) {
                sendResponse({
                    success: false,
                    error: "No tab ID available."
                });

                return;
            }

            typeWithCDP(tabId, message.text)
                .then(() => {
                    sendResponse({
                        success: true
                    });
                })
                .catch(error => {
                    sendResponse({
                        success: false,
                        error: error.message
                    });
                });

            return true;
        }
    }
);
