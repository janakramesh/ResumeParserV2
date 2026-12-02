
import re
from datetime import date
from urllib.parse import urlparse

from .contact_extractor import (
    extract_address,
    extract_phone_numbers,
)
from .heading_detector import detect_heading

EMAIL_PATTERN = re.compile(
    r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}",
    re.IGNORECASE
)

URL_PATTERN = re.compile(
    r"https?://[^\s<>]+",
    re.IGNORECASE
)

# Indian mobile numbers: supports +91, 91, and 10-digit formats.
INDIAN_PHONE_PATTERN = re.compile(
    r"(?<!\d)(?:\+91[\s.-]*|91[\s.-]*|0)?"
    r"[6-9]\d{4}[\s.-]?\d{5}(?!\d)"
)

NON_NAME_LABELS = {
    "about", "contents", "cv", "index",
    "portfolio", "profile", "resume", "volunteering",
}

ROLE_WORDS = {
    "analyst", "architect", "consultant",
    "developer", "director", "engineer",
    "executive", "leader", "manager",
    "mentor", "professional", "specialist",
    "strategist", "technologist",
    "administrator", "associate", "chief", "coordinator",
    "head", "intern", "junior", "lead", "officer", "principal",
    "professor", "researcher", "senior", "supervisor", "technician",
    "volunteer",
}

PAGE_MARKER_PATTERN = re.compile(
    r"^\s*(?:---\s*)?page\s+\d+(?:\s*---)?\s*$",
    re.IGNORECASE,
)

NAME_LABEL_PATTERN = re.compile(
    r"^\s*(?:candidate\s+)?name\s*[:=]\s*",
    re.IGNORECASE,
)

DATE_PATTERN = re.compile(
    r"(?<!\d)"
    r"(?:"
    r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|"
    r"jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|"
    r"dec(?:ember)?)[a-z]*\s*\d{4}"
    r"|(?:19|20)\d{2}"
    r"|present|current"
    r")"
    r"(?!\d)",
    re.IGNORECASE,
)

DATE_RANGE_PATTERN = re.compile(
    r"(?P<start>(?:(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|"
    r"jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|"
    r"nov(?:ember)?|dec(?:ember)?)[a-z]*\s*\d{4}|(?:19|20)\d{2}))"
    r"\s*(?:-|–|—|to)\s*"
    r"(?P<end>(?:(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|"
    r"jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|"
    r"nov(?:ember)?|dec(?:ember)?)[a-z]*\s*\d{4}|(?:19|20)\d{2}|"
    r"present|current))",
    re.IGNORECASE,
)

LOCATION_MARKER_PATTERN = re.compile(
    r"\b(?:remote|hybrid|onsite|[A-Z][A-Za-z .'-]+,\s*[A-Z]{2})\b",
    re.IGNORECASE,
)

ROLE_LINE_PATTERN = re.compile(
    r"\b(?:analyst|architect|assistant|consultant|coordinator|developer|"
    r"director|engineer|executive|intern|lead|manager|officer|operator|"
    r"specialist|supervisor|technician|representative|scientist|"
    r"administrator|designer|researcher|associate|volunteer|organizer|"
    r"teacher|coach|president|founder|owner|accountant|nurse|"
    r"officer|scientist|writer|editor|strategist|administrator|"
    r"cashier|clerk|instructor|educator|therapist|attorney|lawyer|"
    r"recruiter|designer|technologist|barista|photographer|"
    r"representative|secretary|mechanic|electrician|plumber|"
    r"technician|consultant|auditor|researcher|scientist|engineering)\b",
    re.IGNORECASE,
)

BULLET_PATTERN = re.compile(
    r"^\s*(?:[-*+•‣▪◦∙·○°�◼]\s*|\.\s+|\d+[.)]\s*)"
)

US_STATE_CODES = {
    "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "FL", "GA", "HI", "ID",
    "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD", "MA", "MI", "MN", "MS",
    "MO", "MT", "NE", "NV", "NH", "NJ", "NM", "NY", "NC", "ND", "OH", "OK",
    "OR", "PA", "RI", "SC", "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV",
    "WI", "WY", "DC",
}

US_STATE_NAMES = {
    "alabama", "alaska", "arizona", "arkansas", "california", "colorado",
    "connecticut", "delaware", "florida", "georgia", "hawaii", "idaho",
    "illinois", "indiana", "iowa", "kansas", "kentucky", "louisiana",
    "maine", "maryland", "massachusetts", "michigan", "minnesota",
    "mississippi", "missouri", "montana", "nebraska", "nevada",
    "new hampshire", "new jersey", "new mexico", "new york",
    "north carolina", "north dakota", "ohio", "oklahoma", "oregon",
    "pennsylvania", "rhode island", "south carolina", "south dakota",
    "tennessee", "texas", "utah", "vermont", "virginia", "washington",
    "west virginia", "wisconsin", "wyoming", "district of columbia",
}

NUMERIC_DATE_RANGE_PATTERN = re.compile(
    r"(?<!\d)\d{1,2}/(?:19|20)\d{2}\s*(?:-|–|—|to)\s*"
    r"(?:\d{1,2}/(?:19|20)\d{2}|present|current)(?!\d)",
    re.IGNORECASE,
)
NUMERIC_DATE_PATTERN = re.compile(
    r"(?<!\d)(?:\d{1,2}/(?:19|20)\d{2}|(?:19|20)\d{2})(?!\d)",
)

LOCATION_SUFFIXES = {
    "usa", "us", "u.s.", "u.s.a.", "uk", "united kingdom", "canada",
    "india", "australia", "germany", "france", "ireland", "singapore",
    "united arab emirates", "uae",
}

KNOWN_CITIES = {
    "Boston", "Denver", "Houston", "Seattle", "San Francisco", "San Jose",
    "Columbus", "Austin", "Redmond", "Chicago", "New York", "Los Angeles",
    "Atlanta", "Dallas", "Toronto", "London", "Dublin", "Singapore",
    "Bengaluru", "Bangalore", "Mumbai", "Delhi", "Chennai", "Pune",
    "Hyderabad", "Kochi", "Kozhikode", "Kannur",
}

COMPANY_SUFFIX_PATTERN = re.compile(
    r"\b(?:inc|incorporated|llc|ltd|limited|corp|corporation|company|"
    r"co|solutions|technologies|technology|systems|software|services|"
    r"labs|laboratories|group|holdings|consulting|university|college|"
    r"bank|health|healthcare|ventures|partners|industries|network)\b",
    re.IGNORECASE,
)

ROLE_VERB_START_PATTERN = re.compile(
    r"^(?:led|lead\s+(?:a|the|our|cross-functional|team)|managed|developed|implemented|designed|built|assisted|"
    r"worked|collaborated|created|supported|coordinated|participated|"
    r"executed|enhanced|engineered|optimized|integrated|authored|"
    r"delivered|facilitated|drove|oversaw|spearheaded|mentored|resolved|"
    r"analyzed|trained|provided|handled|wrote|responsible\s+for|"
    r"successfully|achieved|increased|reduced|improved|earned|won|"
    r"raised|secured|transformed|streamlined|launched|established|"
    r"introduced|contributed|participated|organized|increased|"
    r"reorganized)\b",
    re.IGNORECASE,
)

EXPERIENCE_LABEL_PATTERN = re.compile(
    r"^(?:responsibilities|key responsibilities|duties|key achievements|"
    r"achievements|highlights|selected accomplishments|additional details)"
    r"\s*:?\s*$",
    re.IGNORECASE,
)
ADDITIONAL_DETAILS_PATTERN = re.compile(
    r"^additional details\s*:?\s*(?P<value>.*)$",
    re.IGNORECASE,
)

EXPERIENCE_NOISE_PATTERNS = (
    re.compile(r"^(?:---\s*)?page\s+\d+(?:\s*---)?$", re.IGNORECASE),
    re.compile(r"^\d{1,3}$"),
    re.compile(r"^(?:powered by|connect to linkedin)\b", re.IGNORECASE),
    re.compile(r"^(?:https?://|www\.)\S+$", re.IGNORECASE),
)


def _clean_url(url: str) -> str:
    url = (url or "").strip().rstrip(".,;)")
    if url and not url.lower().startswith(("http://", "https://")):
        url = "https://" + url
    return url


def _link_kind(url: str, label: str = "") -> str | None:
    host = urlparse(_clean_url(url)).netloc.lower().removeprefix("www.")
    combined = f"{host} {label}".lower()

    if "linkedin.com" in combined or "linkedin" in combined:
        return "linkedin"

    if "github.com" in combined or "github" in combined:
        return "github"

    return None


def _extract_name(header: str) -> str:
    single_word_fallback = ""
    candidates = []

    for line in header.splitlines():
        candidate = NAME_LABEL_PATTERN.sub("", line.strip())
        candidate = candidate.strip("|•—–- .")

        if not candidate or PAGE_MARKER_PATTERN.fullmatch(candidate):
            continue

        if (
            candidate.casefold() in NON_NAME_LABELS
            or EMAIL_PATTERN.search(candidate)
            or INDIAN_PHONE_PATTERN.search(candidate)
            or re.search(r"https?://|@|[,;|/:]|\d", candidate, re.IGNORECASE)
            or detect_heading(candidate)
        ):
            candidates.append(None)
            continue

        tokens = candidate.split()

        normalized_tokens = [
            token.strip(".,'’").replace("-", "").replace("‐", "")
            for token in tokens
        ]

        is_name = (
            1 <= len(tokens) <= 5
            and all(token.isalpha() for token in normalized_tokens)
            and not any(token.casefold() in ROLE_WORDS for token in normalized_tokens)
        )
        if not is_name:
            candidates.append(None)
            continue

        candidates.append((candidate, tokens))

        if not single_word_fallback:
            single_word_fallback = candidate

    current_run = []
    for candidate in candidates:
        if candidate is None:
            if len(current_run) >= 2:
                return " ".join(current_run[:5])
            current_run = []
            continue

        name, tokens = candidate
        if len(tokens) >= 2:
            if len(current_run) >= 2:
                return " ".join(current_run[:5])
            return name

        if len(tokens) == 1:
            current_run.extend(candidate[1])

    if len(current_run) >= 2:
        return " ".join(current_run[:5])

    return single_word_fallback


def _extract_phone(text: str) -> str:
    """
    Extract and normalize an Indian mobile number.
    Returns an empty string if no valid number is found.
    """

    match = INDIAN_PHONE_PATTERN.search(text)

    if not match:
        return ""

    digits = re.sub(r"\D", "", match.group(0))

    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]

    elif len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]

    if len(digits) == 10 and digits[0] in "6789":
        return "+91 " + digits

    return ""


def _clean_experience_line(line: str) -> str:
    return re.sub(r"\s+", " ", line.strip()).strip(" |&")


def _experience_key(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", value.casefold()).strip()


def _strip_experience_dates(text: str) -> str:
    text = DATE_RANGE_PATTERN.sub("", text)
    text = NUMERIC_DATE_RANGE_PATTERN.sub("", text)
    text = DATE_PATTERN.sub("", text)
    text = NUMERIC_DATE_PATTERN.sub("", text)
    return _clean_experience_line(text)


def _strip_location_suffix(text: str, location: str) -> str:
    if not location:
        return text
    return re.sub(
        rf"(?:\s*,\s*|\s+){re.escape(location)}\s*$",
        "",
        text,
        flags=re.IGNORECASE,
    ).strip(" ,|")


def _extract_employment_dates(text: str) -> str:
    numeric_range = NUMERIC_DATE_RANGE_PATTERN.search(text)
    if numeric_range:
        return " ".join(numeric_range.group(0).split())
    date_range = DATE_RANGE_PATTERN.search(text)
    if date_range:
        return " ".join(date_range.group(0).split())
    numeric_dates = NUMERIC_DATE_PATTERN.findall(text)
    if len(numeric_dates) >= 2:
        return f"{numeric_dates[0]} - {numeric_dates[-1]}"
    if numeric_dates:
        return numeric_dates[0]

    matches = [
        match.group(0).strip()
        for match in DATE_PATTERN.finditer(text)
    ]
    if len(matches) >= 2:
        return f"{matches[0]} - {matches[-1]}"
    if matches:
        return matches[0]
    return ""


def _parse_duration_endpoint(value: str) -> tuple[int, int] | None:
    value = value.strip()
    if value.casefold() in {"present", "current"}:
        today = date.today()
        return today.year, today.month

    numeric_month = re.fullmatch(r"(\d{1,2})/((?:19|20)\d{2})", value)
    if numeric_month:
        month = int(numeric_month.group(1))
        if 1 <= month <= 12:
            return int(numeric_month.group(2)), month
        return None

    named_month = re.fullmatch(r"([a-z]+)\s*((?:19|20)\d{2})", value, re.IGNORECASE)
    if named_month:
        month_number = {
            "jan": 1,
            "feb": 2,
            "mar": 3,
            "apr": 4,
            "may": 5,
            "jun": 6,
            "jul": 7,
            "aug": 8,
            "sep": 9,
            "oct": 10,
            "nov": 11,
            "dec": 12,
        }.get(named_month.group(1).casefold()[:3])
        if month_number:
            return int(named_month.group(2)), month_number
        return None

    year = re.fullmatch(r"(?:19|20)\d{2}", value)
    if year:
        return int(value), 1
    return None


def _calculate_duration_years(employment_dates: str) -> float | None:
    endpoints = re.split(
        r"\s*(?:-|–|—|\bto\b)\s*",
        employment_dates,
        maxsplit=1,
        flags=re.IGNORECASE,
    )
    if len(endpoints) != 2:
        return None

    start = _parse_duration_endpoint(endpoints[0])
    end = _parse_duration_endpoint(endpoints[1])
    if not start or not end:
        return None

    elapsed_months = (end[0] - start[0]) * 12 + end[1] - start[1]
    if elapsed_months < 0:
        return None
    return round(elapsed_months / 12, 1)


def _is_role_header(line: str) -> bool:
    cleaned = _clean_experience_line(line)
    if not cleaned or BULLET_PATTERN.match(cleaned):
        return False
    if _is_noise_experience_line(cleaned) or EXPERIENCE_LABEL_PATTERN.match(cleaned):
        return False
    if ROLE_VERB_START_PATTERN.match(cleaned):
        return False
    if len(cleaned) > 70 or len(cleaned.split()) > 10:
        return False
    if cleaned.endswith((".", "!", "?", ";")):
        return False
    if re.match(r"^(?:a|an|the|with|for|by|to|of|our|their|my|we|they)\b", cleaned, re.IGNORECASE):
        return False
    if DATE_PATTERN.search(cleaned):
        return bool(ROLE_LINE_PATTERN.search(cleaned))
    return bool(ROLE_LINE_PATTERN.search(cleaned))


def _extract_role_title(line: str, location: str) -> str:
    cleaned = _strip_location_suffix(
        _strip_experience_dates(line),
        location,
    )
    if not cleaned or ROLE_VERB_START_PATTERN.match(cleaned):
        return ""
    if _is_role_header(cleaned):
        matches = list(ROLE_LINE_PATTERN.finditer(cleaned))
        if matches and "," in cleaned[matches[-1].end():]:
            title = cleaned[:matches[-1].end()].strip(" ,|-")
            if _is_role_header(title):
                return title
        return cleaned

    matches = list(ROLE_LINE_PATTERN.finditer(cleaned))
    if not matches:
        return ""
    title = cleaned[:matches[-1].end()].strip(" ,|-")
    return title if _is_role_header(title) else ""


def _is_noise_experience_line(line: str) -> bool:
    cleaned = _clean_experience_line(line)
    if not cleaned or EXPERIENCE_LABEL_PATTERN.match(cleaned):
        return not cleaned
    return any(pattern.match(cleaned) for pattern in EXPERIENCE_NOISE_PATTERNS)


def _is_location_line(line: str) -> bool:
    cleaned = _clean_experience_line(line)
    location = _extract_location(cleaned, [])
    return bool(location and _experience_key(location) == _experience_key(cleaned))


def _is_company_header(line: str) -> bool:
    cleaned = _clean_experience_line(line)
    if not cleaned or _is_location_line(cleaned) or DATE_PATTERN.search(cleaned):
        return False
    if _is_noise_experience_line(cleaned) or BULLET_PATTERN.match(cleaned):
        return False
    if COMPANY_SUFFIX_PATTERN.search(cleaned):
        return True
    if _is_role_header(cleaned):
        return False
    known_companies = (
        "amazon", "amazon web services", "microsoft", "google", "google llc",
        "ibm", "sysco", "exxonmobil", "cognizant", "infosys", "accenture",
        "nucleus connect", "tech aid worldwide", "nuro", "neurotech",
    )
    lower = cleaned.lower().strip(" ,.")
    return any(lower == name or lower.startswith(name + " ") for name in known_companies)


def _has_structured_entry_evidence(lines: list[str]) -> bool:
    text = "\n".join(lines)
    if DATE_PATTERN.search(text):
        return True
    if any(BULLET_PATTERN.match(line) for line in lines):
        return True
    if any(COMPANY_SUFFIX_PATTERN.search(line) for line in lines):
        return True
    return len(lines) >= 2


def _split_experience_blocks(experience_text: str) -> list[str]:
    text = experience_text.replace("\r\n", "\n").replace("\r", "\n").strip()
    if not text:
        return []

    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]

    blocks = []
    current = []
    for line in lines:
        starts_new_entry = (
            current
            and _is_role_header(line)
            and _has_structured_entry_evidence(current)
        )
        if starts_new_entry:
            blocks.append("\n".join(current).strip())
            current = []
        current.append(line)

    if current:
        blocks.append("\n".join(current).strip())
    return [block for block in blocks if block]


def _extract_location(header_text: str, pipe_tokens: list[str]) -> str:
    header_lines = header_text.splitlines()
    wrapped_locations = [
        f"{line.rstrip().rstrip(',')}, {next_line.strip()}"
        for line, next_line in zip(header_lines, header_lines[1:])
        if line.rstrip().endswith(",")
    ]
    candidates = pipe_tokens + header_lines + wrapped_locations
    for candidate in candidates:
        cleaned = _clean_experience_line(candidate)
        if re.search(r"\b(?:remote|hybrid|onsite)\b", cleaned, re.IGNORECASE):
            return re.search(
                r"\b(?:remote|hybrid|onsite)\b",
                cleaned,
                re.IGNORECASE,
            ).group(0).title()

        if "," not in cleaned:
            continue
        left, region = [part.strip() for part in cleaned.rsplit(",", 1)]
        region_key = region.casefold().rstrip(".")
        known_region = (
            region.upper() in US_STATE_CODES
            or region_key in US_STATE_NAMES
            or region_key in LOCATION_SUFFIXES
        )
        if not known_region:
            continue

        left = _strip_experience_dates(left).strip(" ,&")
        if not left:
            continue
        if "&" in left:
            left = left.rsplit("&", 1)[-1].strip()
        left = re.sub(r"\b\d{1,2}\b", "", left)
        role_matches = list(ROLE_LINE_PATTERN.finditer(left))
        if role_matches:
            role_end = role_matches[-1].end()
            suffix = left[role_end:].strip(" ,")
            if suffix:
                left = suffix
        if "," in left:
            left = left.rsplit(",", 1)[-1].strip()
        city_words = left.split()
        if not city_words or len(city_words) > 4:
            continue
        return f"{' '.join(city_words)}, {region}"

    for candidate in candidates:
        cleaned = _strip_experience_dates(_clean_experience_line(candidate))
        role_matches = list(ROLE_LINE_PATTERN.finditer(cleaned))
        if not role_matches:
            continue
        trailing_text = cleaned[role_matches[-1].end():]
        for city in sorted(KNOWN_CITIES, key=len, reverse=True):
            city_match = re.search(rf"\b{re.escape(city)}\b", trailing_text, re.IGNORECASE)
            if city_match:
                return city_match.group(0)

    for line in header_text.splitlines():
        cleaned = _clean_experience_line(line)
        if re.search(r"^[A-Za-z][A-Za-z .'-]{1,40},\s*[A-Za-z][A-Za-z .'-]{1,40}$", cleaned):
            parts = [part.strip() for part in cleaned.split(",", 1)]
            if parts[1].lower() in LOCATION_SUFFIXES:
                return cleaned
    return ""


def _extract_experience_details(block: str) -> dict:
    lines = [
        _clean_experience_line(line.replace("\t", " | "))
        for line in block.splitlines()
        if _clean_experience_line(line.replace("\t", " | "))
        and not _is_noise_experience_line(line)
    ]
    header_candidates = []
    detail_start = len(lines)
    for index, line in enumerate(lines):
        if (
            BULLET_PATTERN.match(line)
            or ROLE_VERB_START_PATTERN.match(line)
            or EXPERIENCE_LABEL_PATTERN.match(line)
        ):
            detail_start = index
            break
        if index >= 7:
            detail_start = index
            break
        header_candidates.append(line)

    employment_dates = _extract_employment_dates("\n".join(header_candidates))
    header_text = "\n".join(header_candidates)
    tokens = [
        _clean_experience_line(token)
        for line in header_candidates
        for token in re.split(r"\s*\|\s*", line)
        if _clean_experience_line(token)
    ]
    location = _extract_location(header_text, tokens)

    role_title = ""
    company_name = ""

    for token in tokens:
        candidate = _strip_location_suffix(_strip_experience_dates(token), location)
        at_match = re.match(
            r"^(?P<title>.+?)\s+(?:at|@)\s+(?P<company>.+)$",
            candidate,
            re.IGNORECASE,
        )
        if at_match:
            role_title = _clean_experience_line(at_match.group("title"))
            company_name = _clean_experience_line(at_match.group("company"))
            break

    for token in tokens:
        without_dates = _strip_location_suffix(
            _strip_experience_dates(token),
            location,
        )
        if not without_dates or _is_location_line(without_dates):
            continue

        comma_parts = [
            _clean_experience_line(part)
            for part in without_dates.split(",")
            if _clean_experience_line(part)
        ]
        if (
            len(comma_parts) > 1
            and DATE_PATTERN.search(token)
            and ROLE_LINE_PATTERN.search(comma_parts[0])
        ):
            role_title = role_title or _extract_role_title(
                comma_parts[0],
                location,
            )
            possible_company = ", ".join(comma_parts[1:])
            if (
                not _is_location_line(possible_company)
                and not _is_noise_experience_line(possible_company)
                and not ROLE_VERB_START_PATTERN.match(possible_company)
            ):
                company_name = company_name or possible_company
            continue

        if _is_role_header(without_dates) and not role_title:
            role_title = _extract_role_title(without_dates, location) or without_dates
        elif _is_company_header(without_dates) and not company_name:
            company_name = without_dates

    if not role_title:
        for token in tokens:
            cleaned = _strip_location_suffix(
                _strip_experience_dates(token),
                location,
            )
            if _is_role_header(cleaned):
                role_title = cleaned
                break

    if not company_name:
        for token in tokens:
            cleaned = _strip_location_suffix(
                _strip_experience_dates(token),
                location,
            )
            cleaned = re.sub(r"\s*[&-]+\s*$", "", cleaned).strip()
            if (
                cleaned
                and cleaned != role_title
                and not _is_location_line(cleaned)
                and not _is_noise_experience_line(cleaned)
                and len(cleaned.split()) <= 8
                and len(cleaned) <= 80
                and not cleaned.endswith((".", "!", "?", ";"))
                and not _is_role_header(cleaned)
                and not ROLE_VERB_START_PATTERN.match(cleaned)
            ):
                company_name = cleaned
                break

    company_name = _strip_location_suffix(company_name, location)
    company_name = re.sub(r"\s*&\s*\d{1,2}\s*$", "", company_name)
    company_name = re.sub(r"\s*[&-]+\s*$", "", company_name).strip()

    description_lines = []
    detail_lines = []
    current_description = ""
    in_additional_details = False
    for line in lines[detail_start:]:
        if line == employment_dates or not line or _is_noise_experience_line(line):
            continue
        cleaned = BULLET_PATTERN.sub("", line).strip()
        additional_details_match = ADDITIONAL_DETAILS_PATTERN.match(cleaned)
        if additional_details_match:
            if current_description:
                description_lines.append(current_description)
                current_description = ""
            value = additional_details_match.group("value").strip()
            if value:
                detail_lines.append(cleaned)
            in_additional_details = not value
            continue
        if in_additional_details:
            if EXPERIENCE_LABEL_PATTERN.match(cleaned):
                in_additional_details = False
            else:
                detail_lines.append(cleaned)
                continue
        if EXPERIENCE_LABEL_PATTERN.match(cleaned):
            continue
        if re.match(
            r"^(?:team size|reports to|employment type|department|industry|"
            r"work arrangement|contract type)\s*:",
            cleaned,
            re.IGNORECASE,
        ):
            if current_description:
                description_lines.append(current_description)
                current_description = ""
            detail_lines.append(cleaned)
        elif BULLET_PATTERN.match(line):
            if current_description:
                description_lines.append(current_description)
            current_description = cleaned
        elif ROLE_VERB_START_PATTERN.match(cleaned) and current_description:
            description_lines.append(current_description)
            current_description = cleaned
        elif current_description:
            current_description = f"{current_description} {cleaned}"
        elif cleaned:
            current_description = cleaned

    if current_description:
        description_lines.append(current_description)

    unique_description = []
    seen_description = set()
    for line in description_lines:
        key = _experience_key(line)
        if key and key not in seen_description:
            unique_description.append(line)
            seen_description.add(key)

    unique_details = []
    seen_details = set()
    for line in detail_lines:
        key = _experience_key(line)
        if key and key not in seen_details:
            unique_details.append(line)
            seen_details.add(key)

    description = "\n".join(unique_description).strip()
    additional_details = "\n".join(unique_details).strip()

    company_location = company_name
    if location:
        if company_name and location.casefold() not in company_name.casefold():
            company_location = f"{company_name}, {location}"
        elif not company_name:
            company_location = location

    return {
        "company_name": company_location,
        "job_title": role_title,
        "employment_dates": employment_dates,
        "duration": _calculate_duration_years(employment_dates),
        "description": description,
        "additional_details": additional_details,
    }


def extract_work_experience(experience_text: str) -> list[dict]:
    if not isinstance(experience_text, str) or not experience_text.strip():
        return []

    records = []
    seen = {}
    for block in _split_experience_blocks(experience_text):
        record = _extract_experience_details(block)
        if not any(record.values()):
            continue
        core_fields = (
            record["job_title"],
            record["company_name"],
            record["employment_dates"],
        )
        populated_core_fields = sum(bool(value) for value in core_fields)
        if populated_core_fields < 2 and not (
            populated_core_fields == 1 and record["description"]
        ):
            continue

        company = _experience_key(record["company_name"])
        title = _experience_key(record["job_title"])
        dates = _experience_key(record["employment_dates"])
        if dates and (company or title):
            key = ("dated", company, title, dates)
        else:
            key = (
                "full",
                company,
                title,
                dates,
                _experience_key(record["description"]),
                _experience_key(record["additional_details"]),
            )

        if key not in seen:
            seen[key] = record
            records.append(record)
            continue

        existing = seen[key]
        for field in ("description", "additional_details"):
            combined = [
                line for line in (existing[field] + "\n" + record[field]).splitlines()
                if line.strip()
            ]
            unique_lines = []
            line_keys = set()
            for line in combined:
                line_key = _experience_key(line)
                if line_key and line_key not in line_keys:
                    unique_lines.append(line.strip())
                    line_keys.add(line_key)
            existing[field] = "\n".join(unique_lines)

    return records


def extract_structured_fields(
    sections: dict,
    hyperlinks: list | None = None
) -> dict:
    """
    Extract structured resume information.
    """

    header = sections.get("header", "") or ""

    all_text = "\n".join(
        str(value) for value in sections.values()
    )

    # Name
    name = _extract_name(header)
    if not name:
        name = _extract_name(
            "\n".join(
                sections.get(section, "") or ""
                for section in ("summary", "personal_information", "objective")
            )
        )

    # Phone number: use the new validated phone extractor.
    phone_numbers = extract_phone_numbers(all_text)

    # Keep section boundaries so labelled addresses can be searched
    # throughout the resume without letting header fallback scan later sections.
    address_text = "\n\n".join(
        value if section == "header"
        else f"{section.replace('_', ' ')}\n{value}"
        for section, value in sections.items()
        if value
    )
    address = extract_address(address_text)
    # Email
    email_match = EMAIL_PATTERN.search(all_text)
    email = email_match.group(0) if email_match else ""

    # GitHub and LinkedIn
    found = {
        "github": "",
        "linkedin": ""
    }

    candidates = []

    for item in hyperlinks or []:
        if isinstance(item, str):
            candidates.append((item, ""))

        elif isinstance(item, dict):
            candidates.append((
                item.get("url", ""),
                item.get("text", "")
            ))

    for match in URL_PATTERN.findall(all_text):
        candidates.append((match, ""))

    for url, label in candidates:
        kind = _link_kind(url, label)
        clean = _clean_url(url)

        if kind and clean and not found[kind]:
            found[kind] = clean

    # Education
    education = (
        sections.get("education", "") or ""
    ).strip()

    # Technical skills
    technical_skills = (
        sections.get("technical_skills", "") or ""
    ).strip()

    # Experience
    experience_text = (
        sections.get("experience", "") or ""
    ).strip()
    work_experience = extract_work_experience(experience_text)

    return {
        "name": name,
        "phone_numbers": phone_numbers,
        "address": address,
        "email": email,
        "github": found["github"],
        "linkedin": found["linkedin"],
        "education": education,
        "technical_skills": technical_skills,
        "experience": experience_text,
        "work_experience": work_experience,
    }
