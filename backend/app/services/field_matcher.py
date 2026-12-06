"""
field_matcher.py

Deterministic, score-based field matching that sits between the exact-ID
mapping and the AI fallback.

Pipeline:  signals -> rules -> score -> ambiguity check -> option resolution
"""
import re
from dataclasses import dataclass, field as dc_field
from difflib import SequenceMatcher
from typing import Any, Callable, Optional


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------

def normalize(text: Optional[str]) -> str:
    """Lowercase, strip punctuation / '(optional)' / curly quotes."""
    text = (text or "").lower()
    text = text.replace("’", "'").replace("‘", "'").replace("'", "")
    text = re.sub(r"\(\s*optional\s*\)", " ", text)
    text = re.sub(r"[^a-z0-9+]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def get(profile: dict, path: str, default=None):
    """Safe dotted-path lookup: get(p, 'education.0.institution')."""
    cur: Any = profile
    for part in path.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        elif isinstance(cur, list) and part.isdigit() and int(part) < len(cur):
            cur = cur[int(part)]
        else:
            return default
    return cur


# --------------------------------------------------------------------------
# Rules
# --------------------------------------------------------------------------

@dataclass
class Rule:
    key: str
    patterns: list                      # regexes tested on normalized text
    resolve: Callable[[dict], Any]      # profile -> value (or None)
    exclude: list = dc_field(default_factory=list)
    autocomplete: tuple = ()            # HTML autocomplete tokens
    sensitive: bool = False             # legal / demographic: never AI-filled

    def score(self, signals: dict) -> float:
        if signals["autocomplete"] in self.autocomplete:
            return 1.0

        label, ident = signals["label"], signals["ident"]

        for pattern in self.exclude:
            if re.search(pattern, label) or re.search(pattern, ident):
                return 0.0

        best = 0.0
        if any(re.search(p, ident) for p in self.patterns):
            best = 0.9
        if any(re.search(p, label) for p in self.patterns):
            best = max(best, 0.85)
        return best


def _sponsorship(p):
    now = get(p, "application_preferences.work_authorization.requires_sponsorship_now")
    later = get(p, "application_preferences.work_authorization.requires_sponsorship_in_future")
    if now is None and later is None:
        return None
    # "Now or in the future" questions are the common phrasing
    return bool(now) or bool(later)


PREF = "application_preferences."
DECLINE_TEXT = "Prefer not to answer"

RULES = [
    Rule("first_name", [r"\bfirst name\b", r"\bgiven name\b"],
         lambda p: get(p, "first_name"), autocomplete=("given-name",)),
    Rule("last_name", [r"\blast name\b", r"\bsurname\b", r"\bfamily name\b"],
         lambda p: get(p, "last_name"), autocomplete=("family-name",)),
    Rule("preferred_name", [r"\bpreferred (first )?name\b", r"\bnickname\b"],
         lambda p: get(p, "preferred_name") or get(p, "first_name")),
    Rule("email", [r"\be ?mail\b"], lambda p: get(p, "email"),
         exclude=[r"\bconfirm\b"], autocomplete=("email",)),
    Rule("phone", [r"\bphone\b", r"\bmobile\b", r"\btel\b"],
         lambda p: get(p, "phone"),
         exclude=[r"\bcountry\b", r"\bextension\b", r"\btype\b"],
         autocomplete=("tel", "tel-national")),
    Rule("linkedin", [r"\blinkedin\b"], lambda p: get(p, "linkedin")),
    Rule("github", [r"\bgithub\b"], lambda p: get(p, "github")),
    Rule("portfolio", [r"\bportfolio\b", r"\bwebsite\b", r"\bpersonal (site|url|link)\b"],
         lambda p: get(p, "portfolio"), exclude=[r"\blinkedin\b", r"\bgithub\b"]),
    Rule("location", [r"\bcandidate location\b", r"\blocation\b", r"\bcurrent city\b", r"\bcity\b"],
         lambda p: get(p, "location"),
         exclude=[r"\bpreferred\b", r"\brelocat", r"\bwork location\b", r"\boffice\b"]),
    Rule("zip", [r"\bzip\b", r"\bpostal\b"], lambda p: get(p, "address.zip_code"),
         autocomplete=("postal-code",)),
    Rule("school", [r"\bschool\b", r"\buniversity\b", r"\bcollege\b", r"\binstitution\b"],
         lambda p: get(p, "education.0.institution")),
    Rule("degree", [r"\bdegree\b"], lambda p: get(p, "education.0.degree")),
    Rule("discipline", [r"\bdiscipline\b", r"\bfield of study\b", r"\bmajor\b"],
         lambda p: get(p, "education.0.field_of_study")),
    Rule("gpa", [r"\bgpa\b", r"\bgrade point\b"],
         lambda p: (get(p, "education.0.gpa") or "").split("/")[0] or None,
         exclude=[r"\bgraduate\b", r"\bdoctora"]),
    Rule("salary", [r"\bsalary\b", r"\bcompensation\b", r"\bpay expectations?\b"],
         lambda p: get(p, PREF + "compensation.desired_annual_salary")),
    Rule("start_date", [r"\bstart date\b", r"\bavailab\w* (to start|date)\b", r"\bearliest\b"],
         lambda p: get(p, PREF + "availability.available_start_date")),
    Rule("source", [r"\bhow did you (hear|find)\b", r"\bsource\b"],
         lambda p: get(p, PREF + "application_source.source_details")
         or get(p, PREF + "application_source.source")),

    # ---- facts from preferences / background ----
    Rule("relocate", [r"\brelocat"],
         lambda p: get(p, PREF + "work_arrangement.willing_to_relocate")),
    Rule("commute", [r"\bcommute\b"],
         lambda p: get(p, PREF + "work_arrangement.able_to_commute")),
    Rule("travel", [r"\btravel\b"],
         lambda p: get(p, PREF + "work_arrangement.willing_to_travel")),
    Rule("enrolled", [r"\bcurrently (enrolled|attending)\b"],
         lambda p: get(p, PREF + "qualifications.currently_enrolled")),
    Rule("years_experience",
         [r"\byears of (professional |relevant |work )?experience\b"],
         lambda p: get(p, PREF + "qualifications.years_of_professional_experience")),
    Rule("notice_period", [r"\bnotice period\b"],
         lambda p: get(p, PREF + "availability.notice_period")),
    # An explicit "did not take" is an answer; a missing score is not.
    Rule("sat", [r"\bsat\b"],
         lambda p: "Did not take" if get(p, PREF + "background.took_sat") is False else None),
    Rule("act", [r"\bact score\b", r"\bact composite\b"],
         lambda p: "Did not take" if get(p, PREF + "background.took_act") is False else None),
    Rule("gre", [r"\bgre\b"],
         lambda p: "Did not take" if get(p, PREF + "background.took_gre") is False else None),
    Rule("gpa_graduate", [r"\bgpa\b.*\bgraduate\b"],
         lambda p: "Not applicable" if get(p, PREF + "background.has_graduate_degree") is False else None),
    Rule("gpa_doctorate", [r"\bgpa\b.*\bdoctora"],
         lambda p: "Not applicable" if get(p, PREF + "background.has_doctorate") is False else None),

    # ---- sensitive: deterministic only, from explicit preferences ----
    Rule("sponsorship", [r"\bsponsor"], _sponsorship, sensitive=True),
    Rule("authorized", [r"\bauthori[sz]ed to work\b", r"\blegally (eligible|authori[sz]ed)\b",
                        r"\beligible to work\b"],
         lambda p: get(p, PREF + "work_authorization.legally_authorized_to_work"),
         sensitive=True),
    Rule("clearance", [r"\bsecurity clearance"],
         lambda p: {"none": "Never held a clearance"}.get(
             get(p, PREF + "background.security_clearance")),
         sensitive=True),
    Rule("essential_functions", [r"\bessential functions\b"],
         lambda p: get(p, PREF + "background.can_perform_essential_functions"),
         sensitive=True),
    Rule("over_18", [r"\bat least 18\b", r"\bover 18\b", r"\b18 years\b"],
         lambda p: get(p, PREF + "additional_information.over_18"), sensitive=True),
    Rule("gender", [r"\bgender\b"], lambda p: get(p, PREF + "demographics.gender"), sensitive=True),
    Rule("hispanic", [r"\bhispanic\b", r"\blatino\b"],
         lambda p: get(p, PREF + "demographics.hispanic_or_latino"), sensitive=True),
    Rule("ethnicity", [r"\brace\b", r"\bethnic"],
         lambda p: get(p, PREF + "demographics.ethnicity"),
         exclude=[r"\bhispanic\b", r"\blatino\b"], sensitive=True),
    Rule("veteran", [r"\bveteran\b", r"\bmilitary\b"],
         lambda p: get(p, PREF + "demographics.veteran_status"), sensitive=True),
    Rule("disability", [r"\bdisabilit"],
         lambda p: get(p, PREF + "demographics.disability_status"), sensitive=True),
]


# --------------------------------------------------------------------------
# Matching
# --------------------------------------------------------------------------

@dataclass
class Match:
    key: str
    value: Any
    score: float
    sensitive: bool


def field_signals(f: dict) -> dict:
    """Collapse a detected field into the strings we match against."""
    return {
        "autocomplete": (f.get("autocomplete") or "").lower().strip(),
        "ident": normalize(f"{f.get('id') or ''} {f.get('name') or ''}"),
        # `group_label` = fieldset legend / question text for radios, if you capture it
        "label": normalize(
            f"{f.get('label') or ''} {f.get('group_label') or ''} {f.get('placeholder') or ''}"
        ),
    }


def match_field(f: dict, profile: dict, min_score: float = 0.8) -> Optional[Match]:
    signals = field_signals(f)
    hits = []

    for rule in RULES:
        score = rule.score(signals)
        if score >= min_score:
            hits.append(Match(rule.key, rule.resolve(profile), score, rule.sensitive))

    if not hits:
        return None

    hits.sort(key=lambda m: m.score, reverse=True)

    # Two different rules matching about equally = compound or unclear
    # question ("authorized to work and require sponsorship?"): don't guess.
    if len(hits) > 1 and hits[0].score - hits[1].score < 0.05 and hits[0].key != hits[1].key:
        return None

    return hits[0]


# --------------------------------------------------------------------------
# Option resolution (dropdowns / radios)
# --------------------------------------------------------------------------

DECLINE_RE = re.compile(
    r"decline|prefer not|do not wish|dont wish|not to (say|answer|disclose|identify)|rather not"
)


def choose_option(value: Any, options: list) -> Optional[str]:
    """Map a profile value to exactly one option label, or None if unsure."""
    opts = [(o, normalize(o)) for o in options if o and o.strip()]
    if not opts:
        return None

    if isinstance(value, bool):
        wanted = "yes" if value else "no"
        hits = [o for o, n in opts if n == wanted or n.startswith(wanted + " ")]
        return hits[0] if len(hits) == 1 else None

    norm = normalize(str(value))

    if DECLINE_RE.search(norm):
        hits = [o for o, n in opts if DECLINE_RE.search(n)]
        return hits[0] if hits else None

    exact = [o for o, n in opts if n == norm]
    if exact:
        return exact[0]

    contains = [o for o, n in opts if len(n) >= 4 and (norm in n or n in norm)]
    if len(contains) == 1:
        return contains[0]

    best, ratio = max(
        ((o, SequenceMatcher(None, norm, n).ratio()) for o, n in opts),
        key=lambda x: x[1],
    )
    return best if ratio >= 0.85 else None


def resolve_fields(profile: dict, fields: list, already_mapped: dict, saved_answers=()):
    """
    Returns (mapped, report, unresolved).
      mapped:     {field_id: value} ready for populateFields
      report:     [(field_id, label, rule_key, score)] for logging
      unresolved: fields to hand to the AI / manual review
    """
    mapped, report, unresolved = {}, [], []

    for f in fields:
        fid = f.get("id")
        if not fid or fid in already_mapped:
            continue
        if f.get("type") in ("file", "hidden", "search"):
            continue
        if fid.startswith("g-recaptcha"):
            continue

        # 1) answers the user wrote themselves always win (legal / multi-choice questions)
        label_norm = field_signals(f)["label"]
        saved = next((a for pat, a in saved_answers if re.search(pat, label_norm)), None)
        if saved is not None:
            opts = f.get("options") or []
            chosen = choose_option(saved, opts) if opts and not f.get("typeahead") else saved
            if chosen:
                mapped[fid] = chosen
                report.append((fid, f.get("label"), "saved_answer", 1.0))
                continue

        m = match_field(f, profile)

        if not m or m.value in (None, ""):
            unresolved.append(f)
            continue

        value = m.value
        options = f.get("options") or []

        if m.key == "gpa" and options and not f.get("typeahead"):
            value = gpa_to_option(value, options)
            if value is None:
                unresolved.append(f)
                continue
        elif options and not f.get("typeahead"):
            value = choose_option(value, options)
            if value is None:
                unresolved.append(f)
                continue
        elif isinstance(value, bool):
            # boolean into a free-text box makes no sense
            unresolved.append(f)
            continue

        mapped[fid] = value
        report.append((fid, f.get("label"), m.key, m.score))

    return mapped, report, unresolved


# --------------------------------------------------------------------------
# Validating AI answers (replaces the exact-match safe_labels list)
# --------------------------------------------------------------------------

SENSITIVE_RE = re.compile(
    r"sponsor|authori[sz]ed|eligib|gender|race|ethnic|hispanic|veteran|disabilit|"
    r"certif|attest|accura|criminal|convict|citizen|visa|salary|compensation|"
    r"relative|non compete|restrictive"
)


def accept_ai_answer(f: dict, ai_field, profile: dict) -> bool:
    """
    The AI must cite `source_path` (e.g. 'education.0.institution').
    We verify the path exists and the answer is derived from it.
    """
    if ai_field.status != "autofill" or not ai_field.answer:
        return False

    if SENSITIVE_RE.search(normalize(f.get("label"))):
        return False

    source = get(profile, getattr(ai_field, "source_path", None) or "")
    if source is None:
        return False

    options = f.get("options") or []
    if options:
        return ai_field.answer in options

    answer, src = normalize(str(ai_field.answer)), normalize(str(source))
    return bool(answer) and (answer in src or src in answer)


# --------------------------------------------------------------------------
# GPA, type-ahead dropdowns
# --------------------------------------------------------------------------

def gpa_to_option(gpa, options):
    """Largest 'X out of 4.0' option <= the real GPA (never overstates)."""
    try:
        g = float(gpa)
    except (TypeError, ValueError):
        return None
    best = None
    for o in options:
        m = re.match(r"\s*(\d(?:\.\d+)?) out of 4(?:\.0)?\b", o)
        if m and float(m.group(1)) <= g + 1e-9:
            if best is None or float(m.group(1)) > best[0]:
                best = (float(m.group(1)), o)
    return best[1] if best else None


def pick_typeahead_option(value, texts):
    hit = choose_option(value, texts)
    if hit:
        return hit
    q = normalize(str(value).split(",")[0])
    matches = [t for t in texts if q and q in normalize(t)]
    return matches[0] if matches else None


def select_by_typing(page, field, value, timeout=5000):
    """For async / truncated comboboxes (location, school): type, then click."""
    query = str(value).split(",")[0].strip()
    field.click(timeout=3000)
    field.press_sequentially(query, delay=40)
    options = page.locator('[role="option"]:visible')
    try:
        options.first.wait_for(state="visible", timeout=timeout)
        texts = [t.strip() for t in options.all_inner_texts()]
        choice = pick_typeahead_option(value, texts)
        if choice is None:
            raise ValueError(f"No matching option for {value!r} in {texts[:5]}")
        options.nth(texts.index(choice)).click(timeout=3000)
        return choice
    except Exception:
        page.keyboard.press("Escape")
        raise