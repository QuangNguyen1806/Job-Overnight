import json
import re
from concurrent.futures import ThreadPoolExecutor, wait
import phonenumbers
from uuid import UUID
from sqlalchemy import select
from app.database import SessionLocal
from app.models import UserProfile
from pathlib import Path
from playwright.sync_api import sync_playwright

from app.prompts.autofill_mapping import (
    generate_field_mapping,
    AutofillResponse
)
from app.services.field_matcher import (
    SENSITIVE_RE,
    accept_ai_answer,
    normalize,
    resolve_fields,
    select_by_typing,
)

# Input types we never try to autofill (radios/checkboxes go to manual review)
UNSUPPORTED_TYPES = {
    "file", "hidden", "search", "radio", "checkbox", "submit", "button"
}

# Greenhouse renders at most ~100 options and expects you to type to filter
TYPEAHEAD_CAP = 100

# Keep AI requests small and reliable
AI_CHUNK_SIZE = 12
# Batches sent to the AI model at the same time; free tiers allow only a few requests a minute.
AI_MAX_PARALLEL = 4
# Batches still running after this many seconds are dropped and their fields left for manual
# review, so mapping finishes well inside the extension's ~5 minute limit.
AI_DEADLINE_SECONDS = 90
AI_MAX_OPTIONS = 60

PROFILE_KEYS_FOR_AI = (
    "name", "first_name", "last_name", "email", "phone", "location",
    "address", "linkedin", "github", "portfolio", "education",
    "experience", "application_preferences",
)


class AutoFillService:

    # ------------------------------------------------------------------
    # Data loading
    # ------------------------------------------------------------------

    def basePath(self):
        return Path(__file__).resolve().parent.parent

    def retrieveProfileData(self, user_id=None):

        if user_id is None:
            raise ValueError("A user ID is required.")

        user_id = UUID(str(user_id))

        with SessionLocal() as db:

            profile = db.scalar(
                select(UserProfile).where(
                    UserProfile.user_id == user_id
                )
            )

            if profile is None:
                raise ValueError("No profile found for this user.")

            if not profile.extracted_data:
                raise ValueError("No resume found for this user.")

            user_profile = dict(profile.extracted_data)

        from app.schemas.application_preferences_schema import (
            preferences_from_extracted,
        )

        user_profile["application_preferences"] = (
            preferences_from_extracted(profile.extracted_data or {})
        )

        print("Resume profile retrieved from PostgreSQL.")

        return user_profile

    def loadSavedAnswers(self):
        """
        Optional file: app/saved_answers.json

        [
          {"pattern": "legally authorized to work",
           "answer": "I am authorized to work in the United States for any employer"}
        ]

        Patterns are regexes matched against the NORMALIZED label
        (lowercase, no punctuation). Answers must match an option exactly
        (case/punctuation-insensitive) for dropdowns.
        """

        path = self.basePath() / "saved_answers.json"

        if not path.is_file():
            return []

        with open(path, "r") as file:
            data = json.load(file)

        return [
            (item["pattern"], item["answer"])
            for item in data
            if item.get("pattern") and item.get("answer")
        ]

    def slimProfile(self, profile):

        slim = {
            key: profile[key]
            for key in PROFILE_KEYS_FOR_AI
            if key in profile
        }

        preferences = dict(slim.get("application_preferences", {}))

        # Sensitive data is never answered by the AI
        for key in ("demographics", "legal", "work_authorization"):
            preferences.pop(key, None)

        slim["application_preferences"] = preferences

        return slim

    # ------------------------------------------------------------------
    # Detection
    # ------------------------------------------------------------------

    def isDropdown(self, field_data):

        return (
            field_data.get("role") == "combobox"
            or field_data.get("tag") == "select"
        )

    def detectFields(self, page):

        application_fields = []

        inputs = page.locator("input, textarea, select")

        for field in inputs.all():

            if not field.is_visible():
                continue

            field_data = field.evaluate("""
                element => {
                    const labels = Array.from(
                        element.labels || []
                    ).map(label => label.innerText.trim());

                    const labelledBy = (
                        element.getAttribute("aria-labelledby") || ""
                    ).split(/\\s+/).filter(Boolean);

                    const ariaLabels = labelledBy.map(id =>
                        document.getElementById(id)?.innerText.trim() || ""
                    );

                    const groupLabel = (
                        element.closest("fieldset")
                            ?.querySelector("legend")?.innerText ||
                        element.closest('[role="group"]')
                            ?.getAttribute("aria-label") ||
                        ""
                    ).trim();

                    return {
                        id: element.id || null,
                        name: element.getAttribute("name"),
                        tag: element.tagName.toLowerCase(),
                        type: element.getAttribute("type"),
                        autocomplete: element.getAttribute("autocomplete"),
                        label: labels.join(" ") ||
                            element.getAttribute("aria-label") ||
                            ariaLabels.join(" ") ||
                            null,
                        group_label: groupLabel || null,
                        placeholder: element.getAttribute("placeholder"),
                        role: element.getAttribute("role"),
                        required: element.required ||
                            element.getAttribute("aria-required") === "true"
                    };
                }
            """)

            # Ignore anonymous inputs
            if not field_data.get("id"):
                continue

            if field_data.get("type") in UNSUPPORTED_TYPES:
                continue

            field_data["options"] = []
            field_data["typeahead"] = False

            # Retrieve dropdown options
            if self.isDropdown(field_data):

                print(
                    f"Retrieving options for: "
                    f"{field_data['label']}"
                )

                field_data["options"] = self.getDropdownOptions(
                    page,
                    field_data
                )

                # Empty or capped lists mean the dropdown is searched by
                # typing (school, location, ...), not browsed.
                if field_data.get("role") == "combobox":
                    option_count = len(field_data["options"])

                    field_data["typeahead"] = (
                        option_count == 0
                        or option_count >= TYPEAHEAD_CAP
                    )

            application_fields.append(field_data)

        return application_fields

    # ------------------------------------------------------------------
    # Mapping
    # ------------------------------------------------------------------

    def getNationalNumber(self, phone, region=None):

        if not phone:
            return None

        try:
            parsed = phonenumbers.parse(phone, region)
            return str(parsed.national_number)

        except phonenumbers.NumberParseException:
            return phone

    def mapFields(self, user_profile, application_fields):
        """Exact-ID mapping for the standard Greenhouse fields."""

        first_name = user_profile.get("first_name")
        last_name = user_profile.get("last_name")

        if not first_name:
            name = user_profile["name"].strip().split(maxsplit=1)
            first_name = name[0].title()
            last_name = name[1].title() if len(name) > 1 else ""

        profile_mapping = {
            "first_name": first_name,
            "last_name": last_name,
            "email": user_profile.get("email"),
            # The country dropdown already carries the dial code, so only
            # the national number goes into the phone box.
            "phone": self.getNationalNumber(
                user_profile.get("phone"),
                user_profile.get("phone_region")
            ),
        }

        mapped_fields = {}

        for field in application_fields:

            field_id = field["id"]

            if field_id == "country":
                country = self.getPhoneCountry(
                    user_profile.get("phone"),
                    field.get("options", []),
                    user_profile.get("phone_region")
                )

                print(f"Detected phone country: {country}")

                if country:
                    mapped_fields["country"] = country

                continue

            if field_id in profile_mapping:

                value = profile_mapping[field_id]

                if value:
                    mapped_fields[field_id] = value

        return mapped_fields

    def mapFieldsByRules(self, user_profile, application_fields, mapped_fields, saved_answers=None):

        if saved_answers is None:
            saved_answers = self.loadSavedAnswers()

        rule_mapped, report, unresolved = resolve_fields(
            user_profile,
            application_fields,
            mapped_fields,
            saved_answers
        )

        return rule_mapped, unresolved

    def trimForAI(self, field):

        trimmed = dict(field)

        # Truncated type-ahead lists are misleading; don't send them
        if trimmed.get("typeahead"):
            trimmed["options"] = []

        return trimmed

    def mapFieldsWithAI(self, user_profile, unresolved_fields):

        candidates = []

        for field in unresolved_fields:

            label = field.get("label")

            if not field.get("id") or not label:
                continue

            # Legal / demographic / certification questions are never AI-filled
            if SENSITIVE_RE.search(normalize(label)):
                continue

            # Long lists (SAT, GRE, ...) are not worth guessing
            if (
                len(field.get("options", [])) > AI_MAX_OPTIONS
                and not field.get("typeahead")
            ):
                continue

            candidates.append(self.trimForAI(field))

        if not candidates:
            return AutofillResponse(fields=[])

        slim_profile = self.slimProfile(user_profile)

        chunks = [
            candidates[start:start + AI_CHUNK_SIZE]
            for start in range(0, len(candidates), AI_CHUNK_SIZE)
        ]

        def mapBatch(chunk):
            try:
                response = generate_field_mapping(slim_profile, chunk)

            except Exception as error:
                print(f"AI mapping failed for a batch: {error}")
                return []

            if response is None:
                print("AI mapping returned no parsable response for a batch.")
                return []

            return response.fields

        # Send up to AI_MAX_PARALLEL batches at once, so the wait is about the slowest
        # batch instead of all of them added together.
        pool = ThreadPoolExecutor(max_workers=min(AI_MAX_PARALLEL, len(chunks)))

        try:
            futures = [pool.submit(mapBatch, chunk) for chunk in chunks]
            done, late = wait(futures, timeout=AI_DEADLINE_SECONDS)

            if late:
                print(f"AI mapping: {len(late)} batch(es) missed the deadline; their fields need manual review.")

        finally:
            # Do not wait for late batches; queued ones are cancelled.
            pool.shutdown(wait=False, cancel_futures=True)

        all_results = []

        # Batches in their original order, so the result does not depend on timing.
        for future in futures:
            if future in done:
                all_results.extend(future.result())

        return AutofillResponse(fields=all_results)

    def mergeMappedFields(
        self,
        mapped_fields,
        ai_response,
        application_fields,
        user_profile
    ):

        allowed_fields = {
            field["id"]: field
            for field in application_fields
            if field.get("id")
        }

        merged_fields = mapped_fields.copy()

        for ai_field in ai_response.fields:

            original_field = allowed_fields.get(ai_field.field_id)

            if not original_field:
                continue

            if ai_field.field_id in merged_fields:
                continue

            if ai_field.status != "autofill" or not ai_field.answer:
                continue

            # Truncated option lists can't validate the answer
            check_field = original_field

            if original_field.get("typeahead"):
                check_field = {**original_field, "options": []}

            if not accept_ai_answer(check_field, ai_field, user_profile):

                print(
                    f"AI answer rejected, manual review: "
                    f"{original_field.get('label')}"
                )

                continue

            if (
                not self.isDropdown(original_field)
                and original_field.get("type") not in [
                    "text", "tel", "email", "url", None
                ]
                and original_field.get("tag") != "textarea"
            ):
                continue

            merged_fields[ai_field.field_id] = ai_field.answer

        return merged_fields


    def prepareFieldMappings(
        self,
        user_profile,
        application_fields
    ):
        """
        Map application fields using stored profile data.

        This method does not require Playwright or a browser.
        It can be used by both the existing autofill service
        and the browser extension API.
        """

        # STEP 1: Exact-ID mapping
        mapped_fields = self.mapFields(
            user_profile,
            application_fields
        )

        print("\nID-mapped fields:")
        print(list(mapped_fields.keys()))

        # STEP 2: Rule-based mapping
        rule_mapped, unresolved = self.mapFieldsByRules(
            user_profile,
            application_fields,
            mapped_fields,
            saved_answers=[]
        )

        mapped_fields.update(rule_mapped)

        # STEP 3: AI mapping
        ai_response = self.mapFieldsWithAI(
            user_profile,
            unresolved
        )

        print(
            f"AI returned {len(ai_response.fields)} field mappings."
        )

        # STEP 4: Merge validated AI answers
        mapped_fields = self.mergeMappedFields(
            mapped_fields,
            ai_response,
            application_fields,
            user_profile
        )

        print("\nFinal mapped field IDs:")
        print(list(mapped_fields.keys()))

        return mapped_fields

    # ------------------------------------------------------------------
    # Dropdowns
    # ------------------------------------------------------------------

    def getDropdownOptions(self, page, field_data):

        field_id = field_data.get("id")

        if not field_id:
            return []

        field = page.locator(f'[id="{field_id}"]').first

        try:

            # Native HTML dropdown
            if field_data.get("tag") == "select":

                values = field.locator(
                    "option:not([disabled])"
                ).all_text_contents()

                return [
                    value.strip()
                    for value in values
                    if value.strip()
                ]

            # Custom JavaScript dropdown
            if field_data.get("role") == "combobox":

                print(f"Opening dropdown: {field_id}")

                field.click(timeout=3000)

                options = page.locator(
                    '[role="option"]:visible'
                )

                options.first.wait_for(
                    state="visible",
                    timeout=3000
                )

                values = options.all_inner_texts()

                values = [
                    value.strip()
                    for value in values
                    if value.strip()
                ]

                print(f"Found {len(values)} options")

                return values

        except Exception as error:

            # Usually an async dropdown that needs typing first
            print(f"No options listed for {field_id} (will use typeahead)")
            print(str(error).splitlines()[0])

        finally:

            if field_data.get("role") == "combobox":
                page.keyboard.press("Escape")

        return []

    def selectDropdownOption(self, page, field, answer):

        tag = field.evaluate(
            "element => element.tagName.toLowerCase()"
        )

        # Native HTML dropdown
        if tag == "select":

            field.select_option(
                label=answer,
                timeout=3000
            )

            print(f"Selected dropdown option: {answer}")

            return

        # Custom JavaScript dropdown
        try:

            field.click(timeout=3000)

            options = page.locator('[role="option"]:visible')

            options.first.wait_for(
                state="visible",
                timeout=3000
            )

            # Match on the same inner text we collected earlier, then click
            # by index. Accessible names can differ from inner text.
            texts = [text.strip() for text in options.all_inner_texts()]

            if answer not in texts:
                raise ValueError(
                    f"Option {answer!r} not found in dropdown"
                )

            options.nth(texts.index(answer)).click(timeout=3000)

            print(f"Selected dropdown option: {answer}")

        except Exception:

            page.keyboard.press("Escape")
            raise

    # ------------------------------------------------------------------
    # Populate / upload / validate
    # ------------------------------------------------------------------

    def populateFields(self, page, mapped_fields, fields_by_id):

        populated_fields = {}

        # Select phone country before filling phone number
        ordered_fields = sorted(
            mapped_fields.items(),
            key=lambda item: item[0] != "country"
        )

        for field_id, value in ordered_fields:

            meta = fields_by_id.get(field_id, {})

            try:

                field = page.locator(f'[id="{field_id}"]').first

                if meta.get("typeahead"):

                    chosen = select_by_typing(page, field, value)

                    print(f"Selected via typeahead: {chosen}")

                elif self.isDropdown(meta):

                    self.selectDropdownOption(
                        page,
                        field,
                        value
                    )

                else:

                    field.fill(
                        str(value),
                        timeout=3000
                    )

                populated_fields[field_id] = value

                print(
                    f"Successfully populated: "
                    f"{field_id}"
                )

                page.wait_for_timeout(150)

            except Exception as error:

                print(
                    f"Failed to populate "
                    f"{field_id}: {error}"
                )

                page.keyboard.press("Escape")

        return populated_fields

    def uploadResume(self, page, resume_path):

        resume_path = Path(
            resume_path
        ).expanduser().resolve()

        if not resume_path.is_file():
            raise FileNotFoundError(resume_path)

        page.locator("#resume").first.set_input_files(
            str(resume_path)
        )

        print("Resume attached.")

    def readComboboxText(self, field):
        """react-select keeps the chosen value outside the <input>."""

        return field.evaluate("""
            el => {
                const control =
                    el.closest('[class*="control"]') ||
                    el.parentElement?.parentElement;

                return control
                    ? control.innerText.trim()
                    : (el.value || "");
            }
        """)

    def validateFields(self, page, populated_fields, fields_by_id):

        validation_results = {}

        for field_id, expected_value in populated_fields.items():

            meta = fields_by_id.get(field_id, {})

            try:

                field = page.locator(f'[id="{field_id}"]').first

                # Native HTML dropdown validation
                if meta.get("tag") == "select":

                    actual_value = field.locator(
                        "option:checked"
                    ).inner_text().strip()

                    validation_results[field_id] = (
                        actual_value == expected_value
                    )

                # Custom dropdown validation
                elif meta.get("role") == "combobox":

                    actual = normalize(self.readComboboxText(field))
                    expected = normalize(str(expected_value))

                    if not actual:
                        validation_results[field_id] = False

                    elif expected in actual:
                        validation_results[field_id] = True

                    elif (
                        meta.get("typeahead")
                        and normalize(
                            str(expected_value).split(",")[0]
                        ) in actual
                    ):
                        validation_results[field_id] = True

                    else:
                        validation_results[field_id] = (
                            "manual_verification_required"
                        )

                # Phone: the widget may add formatting, compare digits
                elif field_id == "phone":

                    digits = re.sub(r"\D", "", field.input_value())

                    validation_results[field_id] = digits.endswith(
                        re.sub(r"\D", "", str(expected_value))
                    )

                # Ordinary text input validation
                else:

                    actual_value = field.input_value()

                    validation_results[field_id] = (
                        actual_value == str(expected_value)
                    )

            except Exception as error:

                print(
                    f"Validation failed for "
                    f"{field_id}: {error}"
                )

                validation_results[field_id] = False

        return validation_results

    # ------------------------------------------------------------------
    # Reporting
    # ------------------------------------------------------------------

    def findManualReviewFields(
        self,
        application_fields,
        populated_fields,
        validation_results
    ):

        manual_review_fields = []

        for field in application_fields:

            field_id = field["id"]

            if field.get("type") == "file":
                continue

            if (
                field.get("required")
                and field_id not in populated_fields
            ):

                manual_review_fields.append(
                    (field, "not filled")
                )

            elif (
                field_id in populated_fields
                and validation_results.get(field_id) is not True
            ):

                manual_review_fields.append(
                    (field, "could not verify")
                )

        return manual_review_fields

    def logOutcomes(
        self,
        application_url,
        application_fields,
        populated_fields,
        validation_results
    ):
        """
        Append one JSON line per field. Labels that keep landing in manual
        review are candidates for new rules or saved answers.
        """

        log_path = self.basePath() / "autofill_log.jsonl"

        with open(log_path, "a") as log:

            for field in application_fields:

                field_id = field["id"]

                if field_id in populated_fields:
                    outcome = (
                        "verified"
                        if validation_results.get(field_id) is True
                        else "unverified"
                    )
                else:
                    outcome = "unfilled"

                log.write(json.dumps({
                    "url": application_url,
                    "id": field_id,
                    "label": field.get("label"),
                    "required": field.get("required"),
                    "outcome": outcome,
                }) + "\n")

    def notifyCompletion(self, application_id=None):

        print("Autofill process completed.")
        print("Application is ready for manual review.")

    def getPhoneCountry(self, phone, options, region=None):

        if not phone:
            return None

        try:

            parsed_number = phonenumbers.parse(phone, region)

            if not phonenumbers.is_valid_number(parsed_number):
                return None

            country_code = parsed_number.country_code

            detected_region = phonenumbers.region_code_for_number(
                parsed_number
            )

            matching_options = [
                option for option in options
                if option.strip().endswith(f"+{country_code}")
            ]

            if len(matching_options) == 1:
                return matching_options[0]

            region_names = {
                "US": "United States",
                "CA": "Canada",
                "KE": "Kenya",
                "GB": "United Kingdom"
            }

            country_name = region_names.get(detected_region)

            if country_name:

                expected_option = (
                    f"{country_name} +{country_code}"
                )

                if expected_option in matching_options:
                    return expected_option

        except phonenumbers.NumberParseException as error:

            print(f"Phone parsing failed: {error}")

        return None

    # ------------------------------------------------------------------
    # Orchestration
    # ------------------------------------------------------------------

    def run(self, application_url, resume_path, user_id=None, user_profile=None, interactive=True):

        if user_profile is None:
            if not interactive:
                raise ValueError("A user profile is required.")

            user_profile = self.retrieveProfileData(user_id)

        with sync_playwright() as p:

            browser = p.chromium.launch(headless=not interactive)

            page = browser.new_page()

            try:

                page.goto(
                    application_url,
                    wait_until="domcontentloaded"
                )

                # Wait automatically for the application form
                page.locator("#first_name").wait_for(
                    state="visible",
                    timeout=30000
                )

                form_count = page.locator("form").count()

                if form_count > 1:
                    print(
                        f"Warning: {form_count} <form> elements found. "
                        f"Duplicated sections may be present."
                    )

                # STEP 1: Detect application fields
                application_fields = self.detectFields(page)

                fields_by_id = {
                    field["id"]: field
                    for field in application_fields
                }

                print("\nDetected fields:")

                for field in application_fields:

                    suffix = ""

                    if field.get("options"):
                        suffix = f" ({len(field['options'])} options)"

                    if field.get("typeahead"):
                        suffix += " [typeahead]"

                    print(
                        f"{field['id']}: "
                        f"{field.get('label')}{suffix}"
                    )

                # STEPS 2-5: Prepare field mappings
                mapped_fields = self.prepareFieldMappings(
                    user_profile=user_profile,
                    application_fields=application_fields
                )

                # STEP 6: Populate fields
                populated_fields = self.populateFields(
                    page,
                    mapped_fields,
                    fields_by_id
                )

                # STEP 7: Upload resume
                resume_uploaded = False
                try:

                    self.uploadResume(page, resume_path)

                    resume_uploaded = True

                except Exception:

                    print("Resume upload failed.")

                # STEP 8: Validate populated fields
                validation_results = self.validateFields(
                    page,
                    populated_fields,
                    fields_by_id
                )

                print("\nValidation results:")
                print(
                    json.dumps(
                        validation_results,
                        indent=4
                    )
                )

                # STEP 9: Fields requiring manual review
                manual_review_fields = self.findManualReviewFields(
                    application_fields,
                    populated_fields,
                    validation_results
                )

                print("\nFields requiring manual review:")

                for field, reason in manual_review_fields:

                    print(f"\n[{reason}] {field.get('label')}")

                    options = field.get("options") or []

                    if options and not field.get("typeahead"):
                        preview = options[:8]
                        more = len(options) - len(preview)

                        print(
                            f"  Options: {preview}"
                            + (f" ... +{more} more" if more > 0 else "")
                        )

                if interactive:
                    self.logOutcomes(
                        application_url,
                        application_fields,
                        populated_fields,
                        validation_results
                    )

                
                # STEP 10: Prepare structured results

                fields = []

                manual_review_lookup = {
                    field["id"]: reason
                    for field, reason in manual_review_fields
                }

                for field in application_fields:

                    field_id = field["id"]

                    if field_id in manual_review_lookup:

                        validation_status = "manual_entry_required"

                    elif validation_results.get(field_id) is True:

                        validation_status = "valid"

                    elif field_id in populated_fields:

                        validation_status = "invalid"

                    else:

                        validation_status = "pending"

                    fields.append({
                        "field_id": field_id,

                        "field_name": (
                            field.get("label") or field_id
                        ),

                        "type": field.get("type"),

                        "role": field.get("role"),

                        "required_field": field.get("required", False),

                        "options": field.get("options", []),

                        "typeahead": field.get("typeahead", False),

                        "value": populated_fields.get(field_id),

                        "validation_status": validation_status,

                        "review_reason": manual_review_lookup.get(
                            field_id
                        )
                    })


                result = {
                    "application_url": application_url,

                    "autofill_status": (
                        "review_required"
                        if manual_review_fields or not resume_uploaded
                        else "ready_for_review"
                    ),

                    "submission_status": "not_submitted",

                    "resume_uploaded": resume_uploaded,

                    "total_fields": len(application_fields),

                    "populated_fields": len(populated_fields),

                    "verified_fields": sum(
                        value is True
                        for value in validation_results.values()
                    ),

                    "manual_review_count": len(manual_review_fields),

                    "fields": fields,

                    "browser_session_active": False,

                    "message": (
                        "Autofill preview completed. "
                        "Application has not been submitted."
                    )
                }


                if interactive:

                    self.notifyCompletion()

                    input(
                        "\nReview and complete the application "
                        "in the browser. Press Enter to close..."
                    )


                return result


            finally:

                browser.close()

if __name__ == "__main__":

    service = AutoFillService()

    user_id = input(
        "Enter user ID: "
    ).strip()

    application_url = input(
        "Enter Greenhouse application URL: "
    ).strip()

    resume_path = (
        Path(__file__).resolve().parent.parent
        / "prompts"
        / "resume.pdf"
    )

    service.run(
        application_url=application_url,
        resume_path=resume_path,
        user_id=user_id,
        interactive=True
    )


# # https://job-boards.greenhouse.io/spacex/jobs/8962799002?gh_jid=8962799002