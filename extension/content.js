
console.log("Job-Overnight content script loaded.");

const UNSUPPORTED_TYPES = new Set([
    "hidden",
    "submit",
    "button",
    "reset",
    "image",
    "password"
]);

// ==========================================
// CHECK FIELD VISIBILITY
// ==========================================

function isVisible(element) {
    const style = window.getComputedStyle(element);

    return (
        element.getClientRects().length > 0 &&
        style.display !== "none" &&
        style.visibility !== "hidden" &&
        !element.disabled
    );
}

// ==========================================
// NORMALIZE TEXT
// ==========================================

function cleanText(value) {
    return (value || "").replace(/\s+/g, " ").trim();
}

// ==========================================
// RETRIEVE FIELD LABEL
// ==========================================

function getFieldLabel(element) {
    if (element.labels?.length) {
        return cleanText(
            Array.from(element.labels)
                .map(label => label.textContent)
                .join(" ")
        );
    }

    const labelledBy = element.getAttribute("aria-labelledby");

    if (labelledBy) {
        const label = labelledBy
            .split(/\s+/)
            .map(id => document.getElementById(id)?.textContent)
            .filter(Boolean)
            .join(" ");

        if (label) {
            return cleanText(label);
        }
    }

    return cleanText(
        element.getAttribute("aria-label") ||
        element.placeholder ||
        element.name ||
        element.id
    );
}

// ==========================================
// RETRIEVE GROUP LABEL
// ==========================================

function getGroupLabel(element) {
    const fieldset = element.closest("fieldset");

    if (fieldset) {
        const legend = fieldset.querySelector("legend");

        if (legend) {
            return cleanText(legend.textContent);
        }
    }

    return null;
}

// ==========================================
// CHECK REQUIRED FIELD
// ==========================================

function isRequired(element, label) {
    return (
        element.required ||
        element.getAttribute("aria-required") === "true" ||
        label.includes("*")
    );
}

// ==========================================
// RETRIEVE DROPDOWN OPTIONS
// ==========================================
function sleep(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
}

async function getDropdownOptions(element) {

    // Native HTML dropdown.
    if (element.tagName.toLowerCase() === "select") {
        return Array.from(element.options)
            .filter(option => !option.disabled)
            .map(option => cleanText(option.textContent))
            .filter(Boolean);
    }

    // Only inspect custom comboboxes.
    if (element.getAttribute("role") !== "combobox") {
        return [];
    }

    function readOptions() {
        const controlledId =
            element.getAttribute("aria-controls") ||
            element.getAttribute("aria-owns");

        if (!controlledId) {
            return [];
        }

        const listbox = document.getElementById(controlledId);

        if (!listbox) {
            return [];
        }

        const options = Array.from(
            listbox.querySelectorAll('[role="option"]')
        )
            .filter(option =>
                option.getAttribute("aria-disabled") !== "true"
            )
            .map(option => cleanText(option.textContent))
            .filter(Boolean);

        return [...new Set(options)];
    }

    const wasOpen =
        element.getAttribute("aria-expanded") === "true";

    try {
        if (!wasOpen) {
            const control = element.closest(".select__control");

            await clickWithCDP(control || element);

            await sleep(300);

            if (
                element.getAttribute("aria-expanded") !== "true"
            ) {
                element.dispatchEvent(
                    new KeyboardEvent("keydown", {
                        key: "ArrowDown",
                        code: "ArrowDown",
                        bubbles: true,
                        cancelable: true
                    })
                );
            }
        }

        // Wait up to approximately one second
        // for dynamically rendered options.
        for (let attempt = 0; attempt < 10; attempt++) {
            const options = readOptions();

            if (options.length > 0) {
                return options;
            }

            await sleep(100);
        }

        return [];

    } finally {
        // Close only dropdowns opened by the extension.
        if (!wasOpen) {
            element.dispatchEvent(
                new KeyboardEvent("keydown", {
                    key: "Escape",
                    code: "Escape",
                    bubbles: true,
                    cancelable: true
                })
            );

            element.blur();

            await sleep(100);
        }
    }
}


// ==========================================
// DETECT APPLICATION FIELDS
// ==========================================
async function detectFields() {
    const elements = document.querySelectorAll(
        "input, textarea, select"
    );

    const fields = [];
    const seenIds = new Set();

    for (const element of elements) {
        const tag = element.tagName.toLowerCase();
        const type = element.type || null;
        const role = element.getAttribute("role");

        if (!element.id || seenIds.has(element.id)) {
            continue;
        }

        if (UNSUPPORTED_TYPES.has(type)) {
            continue;
        }

        // File inputs can be visually hidden behind
        // custom upload buttons.
        if (
            type !== "file" &&
            !isVisible(element)
        ) {
            continue;
        }

        if (element.disabled) {
            continue;
        }

        const label = getFieldLabel(element);
        const options = await getDropdownOptions(element);

        console.log(
            `[Detection] ${element.id}: ${options.length} options`,
            options
        );

        const field = {
            id: element.id,
            name: element.name || null,
            tag: tag,
            type: type,
            role: role,
            label: label,
            group_label: getGroupLabel(element),
            placeholder: element.placeholder || null,
            autocomplete: element.getAttribute("autocomplete"),
            required: isRequired(element, label),
            options: options,

            typeahead:
                role === "combobox" &&
                (
                    element.id.startsWith("school--") ||
                    element.id === "candidate-location" ||
                    options.length === 0 ||
                    options.length >= 100
                )
        };

        fields.push(field);
        seenIds.add(element.id);
    }

    return fields;
}

function setNativeValue(element, value) {
    let prototype;

    if (element instanceof HTMLTextAreaElement) {
        prototype = HTMLTextAreaElement.prototype;
    } else if (element instanceof HTMLInputElement) {
        prototype = HTMLInputElement.prototype;
    } else {
        throw new Error("Unsupported element type.");
    }

    const setter = Object.getOwnPropertyDescriptor(
        prototype,
        "value"
    )?.set;

    if (!setter) {
        throw new Error("Native value setter not found.");
    }

    setter.call(element, String(value));

    element.dispatchEvent(
        new Event("input", {
            bubbles: true
        })
    );

    element.dispatchEvent(
        new Event("change", {
            bubbles: true
        })
    );
}

async function populateTextFields(mappedFields) {
    const results = [];

    const supportedTypes = new Set([
        "text",
        "email",
        "tel",
        "url",
        "number"
    ]);

    for (const [fieldId, value] of Object.entries(mappedFields)) {
        const element = document.getElementById(fieldId);

        if (!element) {
            results.push({
                field_id: fieldId,
                status: "not_found"
            });

            continue;
        }

        // Dropdowns will be handled separately
        if (
            element.getAttribute("role") === "combobox" ||
            element.tagName === "SELECT"
        ) {
            results.push({
                field_id: fieldId,
                status: "dropdown_skipped"
            });

            continue;
        }

        if (
            element.disabled ||
            element.readOnly ||
            !isVisible(element) ||
            (
                element.tagName !== "TEXTAREA" &&
                !supportedTypes.has(element.type)
            )
        ) {
            results.push({
                field_id: fieldId,
                status: "unsupported"
            });

            continue;
        }

        // Preserve answers already entered by the user
        if (element.value.trim() !== "") {
            results.push({
                field_id: fieldId,
                status: "existing_value_preserved"
            });

            continue;
        }

        try {
            element.focus();

            setNativeValue(element, value);

            element.blur();

            await sleep(100);

            const verified =
                element.value.trim() === String(value).trim();

            results.push({
                field_id: fieldId,
                status: verified
                    ? "populated"
                    : "verification_failed"
            });

        } catch (error) {
            results.push({
                field_id: fieldId,
                status: "error",
                error: error.message
            });
        }
    }

    console.table(results);

    return results;
}


async function waitForDropdownOptions(element) {
    for (let attempt = 0; attempt < 15; attempt++) {
        const input = document.getElementById(element.id);

        const listboxId =
            input?.getAttribute("aria-controls");

        const listbox = listboxId
            ? document.getElementById(listboxId)
            : null;

        if (listbox) {
            const options = Array.from(
                listbox.querySelectorAll('[role="option"]')
            ).filter(option =>
                option.getAttribute("aria-disabled") !== "true"
            );

            if (options.length > 0) {
                return options;
            }
        }

        await sleep(100);
    }

    return [];
}

async function selectDropdownOption(element, value) {
    const fieldId = element.id;
    const control = element.closest(".select__control");

    if (!control) {
        throw new Error("Dropdown control not found.");
    }

    const existingValue = control.querySelector(
        ".select__single-value, .select__multi-value"
    );

    if (existingValue) {
        return "existing_value_preserved";
    }

    try {
        await clickWithCDP(control);

        const options = await waitForDropdownOptions(element);

        const matchingOption = options.find(option =>
            cleanText(option.textContent).toLowerCase() ===
            cleanText(String(value)).toLowerCase()
        );

        if (!matchingOption) {
            return "option_not_found";
        }

        await clickWithCDP(matchingOption);

        await sleep(300);

        const currentInput =
            document.getElementById(fieldId);

        const currentControl =
            currentInput?.closest(".select__control");

        const selectedValue = currentControl?.querySelector(
            ".select__single-value"
        );

        const verified = fieldId === "country"
            ? Boolean(currentInput && validateCountrySelection(currentInput, value))
            : cleanText(selectedValue?.textContent).toLowerCase() ===
                cleanText(String(value)).toLowerCase();

        return verified
            ? "populated"
            : "verification_failed";

    } finally {
        const currentInput =
            document.getElementById(fieldId);

        if (
            currentInput?.getAttribute("aria-expanded") === "true"
        ) {
            currentInput.blur();
        }
    }
}

async function populateDropdownFields(mappedFields) {
    const results = [];

    for (const [fieldId, value] of Object.entries(mappedFields)) {
        const element = document.getElementById(fieldId);

        if (!element) {
            results.push({
                field_id: fieldId,
                status: "not_found"
            });

            continue;
        }

        if (element.getAttribute("role") !== "combobox") {
            continue;
        }

        if (
            element.disabled ||
            element.readOnly ||
            !isVisible(element)
        ) {
            results.push({
                field_id: fieldId,
                status: "unsupported"
            });

            continue;
        }

        try {
            const status = await selectDropdownOption(
                element,
                value
            );

            results.push({
                field_id: fieldId,
                status: status
            });

        } catch (error) {
            results.push({
                field_id: fieldId,
                status: "error",
                error: error.message
            });
        }
    }

    console.table(results);

    return results;
}

async function typeIntoDropdown(element, value) {
    await clickWithCDP(element);

    const response = await chrome.runtime.sendMessage({
        action: "CDP_TYPE",
        text: String(value)
    });

    if (!response?.success) {
        throw new Error(
            response?.error || "CDP typing failed."
        );
    }

    await sleep(800);
}

async function selectSearchableDropdownOption(
    element,
    searchValue,
    expectedValue = searchValue
) {
    const fieldId = element.id;

    const control = element.closest(".select__control");

    if (!control) {
        throw new Error("Dropdown control not found.");
    }

    const existingValue = control.querySelector(
        ".select__single-value, .select__multi-value"
    );

    if (existingValue || element.value.trim()) {
        return "existing_value_preserved";
    }

    try {
        await typeIntoDropdown(element, searchValue);

        let matchingOption = null;

        for (let attempt = 0; attempt < 20; attempt++) {
            const currentInput =
                document.getElementById(fieldId);

            const listboxId =
                currentInput?.getAttribute("aria-controls");

            const listbox = listboxId
                ? document.getElementById(listboxId)
                : null;

            const options = listbox
                ? Array.from(
                    listbox.querySelectorAll('[role="option"]')
                )
                : [];

            matchingOption = options.find(option =>
                option.getAttribute("aria-disabled") !== "true" &&
                cleanText(option.textContent).toLowerCase() ===
                cleanText(expectedValue).toLowerCase()
            );

            if (matchingOption) {
                break;
            }

            await sleep(200);
        }

        if (!matchingOption) {
            return "option_not_found";
        }

        await clickWithCDP(matchingOption);

        await sleep(300);

        const currentInput =
            document.getElementById(fieldId);

        const selectedValue = currentInput
            ?.closest(".select__control")
            ?.querySelector(".select__single-value");

        const verified = fieldId === "country"
            ? Boolean(currentInput && validateCountrySelection(currentInput, expectedValue))
            : cleanText(selectedValue?.textContent).toLowerCase() ===
                cleanText(expectedValue).toLowerCase();

        return verified
            ? "populated"
            : "verification_failed";

    } finally {
        const currentInput =
            document.getElementById(fieldId);

        if (
            currentInput?.getAttribute("aria-expanded") === "true"
        ) {
            currentInput.blur();
        }
    }
}

function verifyResumeAttachment() {
    // Case 1: The original file input still exists.
    const resumeInput = document.getElementById("resume");

    if (
        resumeInput &&
        resumeInput.type === "file" &&
        resumeInput.files?.length > 0
    ) {
        return {
            resume_uploaded: true,
            filename: resumeInput.files[0].name
        };
    }

    // Case 2: Greenhouse replaced the input with
    // an attachment display.
    const resumeContainer = document.querySelector(
        '[aria-labelledby="upload-label-resume"]'
    );

    if (resumeContainer) {
        const filenameContainer = resumeContainer.querySelector(
            ".file-upload__filename"
        );

        const filenameElement = filenameContainer?.querySelector(
            "p"
        );

        const removeButton = filenameContainer?.querySelector(
            'button[aria-label="Remove file"]'
        );

        const filename = filenameElement?.textContent.trim();

        if (filename && removeButton) {
            return {
                resume_uploaded: true,
                filename: filename
            };
        }
    }

    // No evidence of an attached resume.
    return {
        resume_uploaded: false,
        filename: null
    };
}

function validateCountrySelection(element, expectedValue) {
    const selectedValue = element
        .closest(".select__control")
        ?.querySelector(".select__single-value");

    if (!selectedValue) {
        return false;
    }

    const flag = selectedValue.querySelector(".iti__flag");

    const countryClass = Array.from(flag?.classList || [])
        .find(className => /^iti__[a-z]{2}$/.test(className));

    if (!countryClass) {
        return false;
    }

    const countryCode = countryClass
        .replace("iti__", "")
        .toUpperCase();

    const dialingCode = selectedValue
        .querySelector("span")
        ?.textContent.trim();

    if (!dialingCode) {
        return false;
    }

    const countryNames = new Intl.DisplayNames(
        ["en"],
        { type: "region" }
    );

    const countryName = countryNames.of(countryCode);

    const actualValue = `${countryName} ${dialingCode}`;

    return (
        cleanText(actualValue).toLowerCase() ===
        cleanText(String(expectedValue)).toLowerCase()
    );
}

function validateApplicationFields(
    detectedFields,
    mappedFields,
    manualReviewFieldIds = []
) {
    const results = [];
    const manualFields = new Set(manualReviewFieldIds);
    const resumeResult = verifyResumeAttachment();

    const normalizeValue = value =>
        cleanText(String(value ?? "")).toLowerCase();

    for (const field of detectedFields) {
        const fieldId = field.id;
        const element = document.getElementById(fieldId);

        const result = {
            field_id: fieldId,
            value: null,
            validation_status: "pending",
            review_reason: null
        };

        // Resume attachment verification.
        if (fieldId === "resume") {
            result.validation_status =
                resumeResult.resume_uploaded
                    ? "valid"
                    : "manual_entry_required";

            if (!resumeResult.resume_uploaded) {
                result.review_reason =
                    "Resume must be attached.";
            }

            results.push(result);
            continue;
        }

        // Do not collect sensitive or manually reviewed answers.
        if (manualFields.has(fieldId)) {
            result.validation_status = "manual_entry_required";
            result.review_reason = "Requires manual review.";

            results.push(result);
            continue;
        }

        // Other file attachments.
        if (field.type === "file") {
            if (field.required) {
                result.validation_status = "manual_entry_required";
                result.review_reason = "Attachment requires review.";
            }

            results.push(result);
            continue;
        }

        // Field no longer exists.
        if (!element) {
            result.validation_status = "manual_entry_required";
            result.review_reason = "Field could not be located.";

            results.push(result);
            continue;
        }

        // Unsupported input types.
        if (
            ["radio", "checkbox", "password"].includes(field.type)
        ) {
            result.validation_status = "manual_entry_required";
            result.review_reason = "Requires manual entry.";

            results.push(result);
            continue;
        }

        let actualValue = "";

        // React-style dropdown.
        if (field.role === "combobox") {
            const control = element.closest(".select__control");

            const selectedValue = control?.querySelector(
                ".select__single-value"
            );

            actualValue = selectedValue?.textContent.trim() || "";

        // Native HTML dropdown.
        } else if (element.tagName === "SELECT") {
            actualValue = element.value
                ? element.selectedOptions[0]?.textContent.trim() || ""
                : "";

        // Text input or textarea.
        } else {
            actualValue = element.value?.trim() || "";
        }

        const expectedValue = mappedFields[fieldId];

        // Empty fields.
        if (!actualValue) {
            if (field.required || expectedValue != null) {
                result.validation_status = "manual_entry_required";
                result.review_reason = "Field has not been populated.";
            }

            results.push(result);
            continue;
        }

        // Existing answers without a backend mapping
        // cannot be automatically verified.
        if (expectedValue == null) {
            result.validation_status = "manual_entry_required";
            result.review_reason = "Existing answer requires review.";

            results.push(result);
            continue;
        }

        result.value = actualValue;

        let matches;

        // Verify country identity as well as its dialing code.
        if (fieldId === "country" && field.role === "combobox") {
            matches = validateCountrySelection(element, expectedValue);
            if (matches) {
                result.value = String(expectedValue);
            }
        } else if (fieldId === "phone" || field.type === "tel") {
            matches =
                actualValue.replace(/\D/g, "") ===
                String(expectedValue).replace(/\D/g, "");
        } else {
            matches =
                normalizeValue(actualValue) ===
                normalizeValue(expectedValue);
        }

        if (matches && element.validity?.valid !== false &&
            element.getAttribute("aria-invalid") !== "true") {
            result.validation_status = "valid";
        } else {
            result.validation_status = "invalid";
            result.review_reason =
                "Actual value does not match the expected answer or fails input validation.";
        }

        results.push(result);
    }

    return {
        resume_uploaded: resumeResult.resume_uploaded,
        total_fields: results.length,

        populated_fields: results.filter(
            field => field.value !== null
        ).length,

        verified_fields: results.filter(
            field => field.validation_status === "valid"
        ).length,

        manual_review_count: results.filter(
            field =>
                field.validation_status === "manual_entry_required" ||
                field.validation_status === "invalid"
        ).length,

        fields: results
    };
}

// ==========================================
// HANDLE EXTENSION MESSAGES
// ==========================================

chrome.runtime.onMessage.addListener(
    (message, sender, sendResponse) => {
        if (sender.id !== chrome.runtime.id) return;

        if (message.action === "VERIFY_RESUME_ATTACHMENT") {
            try {
                const result = verifyResumeAttachment();

                sendResponse({
                    success: true,
                    ...result
                });
            } catch (error) {
                sendResponse({
                    success: false,
                    error: error.message
                });
            }

            return;
        }

        if (message.action === "VALIDATE_APPLICATION_FIELDS") {
            try {
                const result = validateApplicationFields(
                    message.detectedFields,
                    message.mappedFields,
                    message.manualReviewFieldIds || []
                );

                sendResponse({
                    success: true,
                    ...result
                });

            } catch (error) {
                sendResponse({
                    success: false,
                    error: error.message
                });
            }

            return;
        }
        if (message.action === "DETECT_FIELDS") {
            detectFields()
                .then(async fields => {
                    const result = {
                        success: true,
                        application_url: window.location.href,
                        total_fields: fields.length,
                        fields: fields
                    };

                    // Save results even if the popup closes
                    await chrome.storage.local.set({
                        lastDetectionResult: result
                    });

                    console.log("Field detection completed.");
                    console.log(result);

                    console.table(fields.map(field => ({
                        id: field.id,
                        label: field.label,
                        type: field.type,
                        options_count: field.options.length,
                        typeahead: field.typeahead
                    })));

                    sendResponse(result);
                })
                .catch(error => {
                    console.error("Detection failed:", error);

                    sendResponse({
                        success: false,
                        error: error.message
                    });
                });

            return true;
        }
        if (message.action === "POPULATE_TEXT_FIELDS") {
            populateTextFields(message.mappedFields)
                .then(results => {
                    sendResponse({
                        success: true,
                        results: results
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
        if (message.action === "POPULATE_DROPDOWN_FIELDS") {
            populateDropdownFields(message.mappedFields)
                .then(results => {
                    sendResponse({
                        success: true,
                        results: results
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
        if (message.action === "POPULATE_SEARCHABLE_DROPDOWN") {
            const element = document.getElementById(
                message.fieldId
            );

            if (!element) {
                sendResponse({
                    success: false,
                    error: "Field not found."
                });

                return;
            }

            selectSearchableDropdownOption(
                element,
                message.searchValue,
                message.expectedValue
            )
                .then(status => {
                    sendResponse({
                        success: true,
                        field_id: message.fieldId,
                        status: status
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
        if (message.action === "POPULATE_APPLICATION_FIELDS") {
            populateApplicationFields(
                message.mappedFields,
                message.detectedFields
            )
                .then(results => {
                    sendResponse({
                        success: true,
                        results: results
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

async function populateApplicationFields(
    mappedFields,
    detectedFields
) {
    const results = [];

    const fieldLookup = new Map(
        detectedFields.map(field => [field.id, field])
    );

    // Populate country before phone because changing
    // the country can affect phone number formatting.
    const entries = Object.entries(mappedFields).sort(
        ([a], [b]) =>
            Number(b === "country") -
            Number(a === "country")
    );

    for (const [fieldId, value] of entries) {
        const field = fieldLookup.get(fieldId);
        const element = document.getElementById(fieldId);

        if (!field || !element) {
            results.push({
                field_id: fieldId,
                status: "not_found"
            });

            continue;
        }

        if (
            element.disabled ||
            element.readOnly ||
            !isVisible(element)
        ) {
            results.push({
                field_id: fieldId,
                status: "unsupported"
            });

            continue;
        }

        if (value === null || value === undefined) {
            continue;
        }

        // Leave location for manual entry until the
        // backend returns city and state correctly.
        if (fieldId === "candidate-location") {
            results.push({
                field_id: fieldId,
                status: "manual_entry_required",
                reason: "Location requires manual selection."
            });

            continue;
        }

        try {
            let status;

            // Custom dropdowns.
            if (field.role === "combobox") {

                const knownOption = field.options?.some(
                    option =>
                        cleanText(option).toLowerCase() ===
                        cleanText(String(value)).toLowerCase()
                );

                if (knownOption) {
                    status = await selectDropdownOption(
                        element,
                        value
                    );
                } else if (field.typeahead) {
                    status = await selectSearchableDropdownOption(
                        element,
                        String(value),
                        String(value)
                    );
                } else {
                    status = "option_not_found";
                }

            // Native HTML dropdowns.
            } else if (element.tagName === "SELECT") {

                const matchingOption = Array.from(
                    element.options
                ).find(option =>
                    !option.disabled &&
                    cleanText(option.textContent).toLowerCase() ===
                    cleanText(String(value)).toLowerCase()
                );

                if (!matchingOption) {
                    status = "option_not_found";

                } else if (element.value !== "") {
                    status = "existing_value_preserved";

                } else {
                    element.value = matchingOption.value;

                    element.dispatchEvent(
                        new Event("input", { bubbles: true })
                    );

                    element.dispatchEvent(
                        new Event("change", { bubbles: true })
                    );

                    await sleep(100);

                    status =
                        element.value === matchingOption.value
                            ? "populated"
                            : "verification_failed";
                }

            // Regular text fields.
            } else {
                const textResults = await populateTextFields({
                    [fieldId]: value
                });

                status =
                    textResults[0]?.status || "error";
            }

            results.push({
                field_id: fieldId,
                status: status
            });

        } catch (error) {
            results.push({
                field_id: fieldId,
                status: "error",
                error: error.message
            });
        }
    }

    console.log("Application population completed.");
    console.table(results);

    return results;
}

async function clickWithCDP(element) {
    element.scrollIntoView({
        block: "center",
        behavior: "instant"
    });

    await sleep(200);

    const rect = element.getBoundingClientRect();

    const response = await chrome.runtime.sendMessage({
        action: "CDP_CLICK",
        x: rect.left + rect.width / 2,
        y: rect.top + rect.height / 2
    });

    if (!response?.success) {
        throw new Error(
            response?.error || "CDP click failed."
        );
    }
}