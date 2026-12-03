
import re
from datetime import date
from typing import TypedDict
from urllib.parse import urlparse

from .contact_extractor import (
    extract_address,
    extract_phone_numbers,
)
from .heading_detector import detect_heading
from .structured_field_patterns import (
    EMAIL_PATTERN,
    URL_PATTERN,
    INDIAN_PHONE_PATTERN,
    NON_NAME_LABELS,
    ROLE_WORDS,
    PAGE_MARKER_PATTERN,
    NAME_LABEL_PATTERN,
    DATE_PATTERN,
    DATE_RANGE_PATTERN,
    LOCATION_MARKER_PATTERN,
    ROLE_LINE_PATTERN,
    BULLET_PATTERN,
    NUMERIC_DATE_RANGE_PATTERN,
    NUMERIC_DATE_PATTERN,
    LOCATION_SUFFIXES,
    KNOWN_CITIES,
    COMPANY_SUFFIX_PATTERN,
    COMPANY_LEGAL_SUFFIX_PATTERN,
    COMPANY_NAME_ENDING_PATTERN,
    NON_ROLE_ACHIEVEMENT_PATTERN,
    ROLE_VERB_START_PATTERN,
    EXPERIENCE_LABEL_PATTERN,
    EXPERIENCE_NOISE_PATTERNS,
)



DAY_DATE_PATTERN = re.compile(
    r"(?<!\d)(?:0?[1-9]|[12]\d|3[01])/(?:0?[1-9]|1[0-2])/(?:19|20)\d{2}(?!\d)"
)
DAY_DATE_RANGE_PATTERN = re.compile(
    r"(?P<start>(?:0?[1-9]|[12]\d|3[01])/(?:0?[1-9]|1[0-2])/(?:19|20)\d{2})"
    r"\s*(?:-|to)\s*"
    r"(?P<end>(?:(?:0?[1-9]|[12]\d|3[01])/(?:0?[1-9]|1[0-2])/(?:19|20)\d{2}|"
    r"present|current|ongoing))",
    re.IGNORECASE,
)
EXPERIENCE_TAIL_HEADINGS = {
    "additional qualification",
    "additional qualifications",
    "personal skills",
    "technical skills",
    "education",
    "education qualification",
    "project details",
    "references",
}


class ExperienceRecord(TypedDict):
    company_name: str
    job_title: str
    employment_dates: str
    duration: float | None
    description: str


def _clean_url(url: str) -> str:
    url = (url or "").strip().rstrip(".,;)")
    if url and not url.lower().startswith(("http://", "https://")):
        url = "https://" + url
    return url


def _link_kind(url: str, label: str = "") -> str | None:
    host = urlparse(_clean_url(url)).netloc.lower().removeprefix("www.")
    label = label.casefold()

    if host == "linkedin.com" or host.endswith(".linkedin.com") or "linkedin" in label:
        return "linkedin"

    if host == "github.com" or host.endswith(".github.com") or "github" in label:
        return "github"

    return None


def _extract_name(header: str) -> str:
    explicitly_labeled_fallback = ""
    candidates = []

    for line in header.splitlines():
        explicitly_labeled = bool(NAME_LABEL_PATTERN.match(line.strip()))
        candidate = NAME_LABEL_PATTERN.sub("", line.strip())
        candidate = candidate.strip("|•—–- .")

        if not candidate or PAGE_MARKER_PATTERN.fullmatch(candidate):
            continue

        if (
            candidate.casefold() in NON_NAME_LABELS | {
                "contact", "email", "phone", "telephone", "address", "language",
            }
            or EMAIL_PATTERN.search(candidate)
            or INDIAN_PHONE_PATTERN.search(candidate)
            or re.search(r"https?://|@|[,;|/:]|\d", candidate, re.IGNORECASE)
            or detect_heading(candidate)
        ):
            candidates.append(None)
            continue

        tokens = candidate.split()

        normalized_tokens = [
            token.strip(".,'\u2019\u02bc").replace("-", "").replace("\u2010", "")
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

        if explicitly_labeled and len(tokens) == 1:
            explicitly_labeled_fallback = candidate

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

    return explicitly_labeled_fallback


def _clean_experience_line(line: str) -> str:
    # Normalize dash and bullet variants emitted by PDF text extraction.
    line = (
        line.replace("\u00e2\u20ac\u201c", "-")
        .replace("\u00e2\u20ac\u201d", "-")
        .replace("\u00e2\u20ac\u2122", "\u2019")
        .replace("\u00e2\u20ac\u00a2", "\u2022")
    )
    line = re.sub(r"[\u2012-\u2015\u2212]", "-", line)
    line = re.sub(r"^\s*(?:[-*+]\s*|[\u2022\u25aa\u25fc\u25cf\u25cb\u25c6\u25ba\u2023\u2043]\s*)", "- ", line)
    # U+FFFD commonly replaces an unrecognized PDF bullet. Its placement at
    # the start of a line is strong enough evidence to normalize as a bullet.
    line = re.sub(r"^\s*\ufffd\s*", "- ", line)
    line = re.sub(r"^\s*\?{2,}\s*", "- ", line)
    line = line.replace("\t", " | ")
    return re.sub(r"\s+", " ", line.strip()).strip()


def _experience_key(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", value.casefold()).strip()


def _strip_leading_bullet(line: str) -> str:
    return BULLET_PATTERN.sub("", _clean_experience_line(line)).strip()


def _strip_experience_dates(text: str) -> str:
    text = _clean_experience_line(text)
    text = DAY_DATE_RANGE_PATTERN.sub("", text)
    text = DAY_DATE_PATTERN.sub("", text)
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
    text = _clean_experience_line(text)
    day_date_range = DAY_DATE_RANGE_PATTERN.search(text)
    if day_date_range:
        return " ".join(day_date_range.group(0).split())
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
    if value.casefold() in {"present", "current", "ongoing"}:
        today = date.today()
        return today.year, today.month

    day_date = re.fullmatch(r"\d{1,2}/(\d{1,2})/((?:19|20)\d{2})", value)
    if day_date:
        month = int(day_date.group(1))
        if 1 <= month <= 12:
            return int(day_date.group(2)), month
        return None

    numeric_month = re.fullmatch(r"(\d{1,2})/((?:19|20)\d{2})", value)
    if numeric_month:
        month = int(numeric_month.group(1))
        if 1 <= month <= 12:
            return int(numeric_month.group(2)), month
        return None

    named_month = re.fullmatch(
        r"([a-z]+)\s*['\u2019]?\s*((?:19|20)\d{2}|\d{2})",
        value,
        re.IGNORECASE,
    )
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
            year_text = named_month.group(2)
            year = int(year_text)
            if len(year_text) == 2:
                year += 2000 if year <= 69 else 1900
            return year, month_number
        return None

    year = re.fullmatch(r"(?:19|20)\d{2}", value)
    if year:
        return int(value), 1
    return None


def _calculate_duration_years(employment_dates: str) -> float | None:
    employment_dates = _clean_experience_line(employment_dates)
    stated_duration = re.search(
        r"\b(?:(\d+)\s*years?\s*)?(?:(\d+)\s*months?)\b",
        employment_dates,
        re.IGNORECASE,
    )
    if stated_duration and any(stated_duration.groups()):
        years = int(stated_duration.group(1) or 0)
        months = int(stated_duration.group(2) or 0)
        return round(years + months / 12, 1)

    endpoints = re.split(
        r"\s*(?:-|\bto\b)\s*",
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
    cleaned = _strip_leading_bullet(line)
    if not cleaned or BULLET_PATTERN.match(cleaned):
        return False
    if re.search(r"\binternship\b", cleaned, re.IGNORECASE):
        return True
    if _is_noise_experience_line(cleaned) or EXPERIENCE_LABEL_PATTERN.match(cleaned):
        return False
    if ROLE_VERB_START_PATTERN.match(cleaned) or re.match(
        r"^(?:responsible|focused|oversee|handling|setting|creating|solving|ownership|service\s+delivery|project\s+management|data\s+management)\b",
        cleaned,
        re.IGNORECASE,
    ):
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
    internship = re.search(
        r"\b(?:(?P<specialty>[A-Za-z][\w&/-]*)\s+)?internship\b",
        cleaned,
        re.IGNORECASE,
    )
    if internship:
        specialty = internship.group("specialty")
        return f"{specialty.title()} Intern" if specialty else "Intern"
    cleaned = DATE_RANGE_PATTERN.sub("", cleaned)
    cleaned = NUMERIC_DATE_RANGE_PATTERN.sub("", cleaned).strip(" ,|- ")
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
    has_bullet = line.startswith("- ") or bool(BULLET_PATTERN.match(line))
    cleaned = _strip_leading_bullet(line)
    if not cleaned or _is_location_line(cleaned) or DATE_PATTERN.search(cleaned):
        return False
    company_suffix_at_end = bool(
        COMPANY_LEGAL_SUFFIX_PATTERN.search(cleaned)
        and COMPANY_LEGAL_SUFFIX_PATTERN.search(cleaned).end() == len(cleaned.rstrip(" .,!;"))
        or COMPANY_NAME_ENDING_PATTERN.search(cleaned)
    )
    if has_bullet and (not company_suffix_at_end or len(cleaned.split()) > 8):
        return False
    if ROLE_VERB_START_PATTERN.match(cleaned):
        return False
    if _is_noise_experience_line(cleaned):
        return False
    if (
        COMPANY_LEGAL_SUFFIX_PATTERN.search(cleaned)
        or COMPANY_NAME_ENDING_PATTERN.search(cleaned)
    ):
        if cleaned.endswith((".", "!", "?", ";")):
            return bool(
                re.search(
                    r"\b(?:inc|incorporated|corp|corporation|ltd|limited|co|"
                    r"group|company|enterprises|consultants|consulting|technologies|"
                    r"systems|software|solutions|services|informatics|industries|holdings|labs)\.$",
                    cleaned,
                    re.IGNORECASE,
                )
            )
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


def _is_experience_company_header(line: str) -> bool:
    cleaned = _clean_experience_line(line)
    if (
        not _is_company_header(cleaned)
        or _is_role_header(cleaned)
        or ROLE_VERB_START_PATTERN.match(cleaned)
        or len(cleaned.split()) > 8
    ):
        return False
    return not cleaned.endswith((".", "!", "?", ";")) or bool(
        re.search(
            r"\b(?:inc|incorporated|corp|corporation|ltd|limited|co)\.$",
            cleaned,
            re.IGNORECASE,
        )
    )


def _has_structured_entry_evidence(lines: list[str]) -> bool:
    text = "\n".join(lines)
    if DATE_PATTERN.search(text):
        return True
    if DAY_DATE_RANGE_PATTERN.search(text):
        return True
    if any(BULLET_PATTERN.match(line) for line in lines):
        return True
    if any(
        _is_experience_company_header(_clean_experience_line(line))
        for line in lines
    ):
        return True
    return len(lines) >= 2


def _split_experience_blocks(experience_text: str) -> list[str]:
    text = experience_text.replace("\r\n", "\n").replace("\r", "\n").strip()
    if not text:
        return []

    lines = []
    for raw_line in text.splitlines():
        if not raw_line.strip():
            continue
        cleaned_line = _clean_experience_line(raw_line)
        heading = _strip_leading_bullet(cleaned_line).strip(": ").casefold()
        if heading in EXPERIENCE_TAIL_HEADINGS:
            break
        lines.append(cleaned_line)
    blocks = []
    current = []
    for line in lines:
        cleaned = _clean_experience_line(line)
        current_role = any(_is_role_header(_clean_experience_line(item)) for item in current)
        current_date = any(
            DATE_RANGE_PATTERN.search(_clean_experience_line(item))
            or NUMERIC_DATE_RANGE_PATTERN.search(_clean_experience_line(item))
            or DAY_DATE_RANGE_PATTERN.search(_clean_experience_line(item))
            for item in current
        )
        current_company = any(
            _is_experience_company_header(_clean_experience_line(item))
            for item in current
        )
        current_details = any(
            _clean_experience_line(item).startswith("-")
            or ROLE_VERB_START_PATTERN.match(_clean_experience_line(item))
            for item in current
        )
        is_company = _is_experience_company_header(cleaned)
        is_role = _is_role_header(cleaned)
        starts_new = bool(current) and _has_structured_entry_evidence(current) and (
            (is_company and current_role and current_details and (current_company or current_date))
            or (is_role and current_role and current_details)
        )
        if starts_new:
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
        known_region = region_key in LOCATION_SUFFIXES
        if not known_region:
            continue

        if region_key == "india" and "," in left:
            return f"{left}, {region}"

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


def _extract_experience_details(block: str) -> ExperienceRecord:
    lines = [
        _clean_experience_line(line)
        for line in block.splitlines()
        if _clean_experience_line(line)
        and not _is_noise_experience_line(line)
    ]
    header_candidates = []
    detail_start = len(lines)
    for index, line in enumerate(lines):
        candidate_line = _strip_leading_bullet(line)
        if not candidate_line:
            continue
        has_date = bool(
            DAY_DATE_RANGE_PATTERN.search(candidate_line)
            or NUMERIC_DATE_RANGE_PATTERN.search(candidate_line)
            or DATE_RANGE_PATTERN.search(candidate_line)
            or DATE_PATTERN.search(candidate_line)
        )
        has_bullet = line.startswith("- ") or bool(BULLET_PATTERN.match(line))
        has_company = bool(
            (not has_bullet and COMPANY_LEGAL_SUFFIX_PATTERN.search(candidate_line))
            or COMPANY_NAME_ENDING_PATTERN.search(candidate_line)
            or re.search(r"\binternship\s+from\s+[\w&.-]+", candidate_line, re.IGNORECASE)
        )
        has_role = _is_role_header(candidate_line) and (
            not has_bullet or "internship" in candidate_line.casefold()
        )
        if has_date or has_company or has_role:
            header_candidates.append(candidate_line)
            if (
                len(candidate_line) > 110
                or candidate_line.endswith((".", "!", "?"))
                or ("internship" in candidate_line.casefold() and len(candidate_line) > 40)
            ):
                detail_start = min(detail_start, index)
            continue
        if (
            has_bullet
            or ROLE_VERB_START_PATTERN.match(line)
            or EXPERIENCE_LABEL_PATTERN.match(line)
        ):
            detail_start = index
            break
        if re.match(r"^(?:development|strategy|resourcing|budget|client communications|presales)\b", line, re.IGNORECASE):
            detail_start = index
            break
        if len(line) > 110 or line.endswith((".", "!", "?")):
            detail_start = index
            break
        header_candidates.append(candidate_line)

    for index, line in enumerate(lines):
        if index < detail_start:
            continue
        if line.startswith("- ") or BULLET_PATTERN.match(line):
            continue
        candidate_line = _strip_leading_bullet(line)
        if (
            candidate_line
            and _is_role_header(candidate_line)
            and not ROLE_VERB_START_PATTERN.match(candidate_line)
        ):
            header_candidates.append(candidate_line)

    employment_dates = _extract_employment_dates("\n".join(header_candidates))
    # Remove only an actual date range or date-only header from descriptions;
    # a year mentioned in prose (for example, ?the 2024 migration?) is content.
    employment_date_lines = {
        line for line in lines
        if _extract_employment_dates(line)
        and _experience_key(_strip_experience_dates(line)) == ""
    }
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

        company_suffixes = list(COMPANY_LEGAL_SUFFIX_PATTERN.finditer(without_dates))
        company_ending = COMPANY_NAME_ENDING_PATTERN.search(without_dates)
        suffix_end = (
            company_suffixes[-1].end()
            if company_suffixes
            else company_ending.end() if company_ending else 0
        )
        if suffix_end and not company_name:
            company_fragment = without_dates[:suffix_end]
            company_fragment = re.split(
                r"\b(?:at|in|with|from)\s+",
                company_fragment,
                flags=re.IGNORECASE,
            )[-1].strip(" ,.-")
            if company_fragment and not _is_role_header(company_fragment):
                company_name = company_fragment

        internship_employer = re.search(
            r"\binternship\s+from\s+(?P<company>[^().,]+(?:\s+[^().,]+)?)",
            without_dates,
            re.IGNORECASE,
        )
        if internship_employer and not company_name:
            company_name = internship_employer.group("company").strip()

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
                and not cleaned.startswith("- ")
                and not ROLE_VERB_START_PATTERN.match(cleaned)
                and not re.match(
                    r"^(?:responsible|focused|oversee|handling|setting|creating|solving|ownership|service\s+delivery|project\s+management|data\s+management)\b",
                    cleaned,
                    re.IGNORECASE,
                )
            ):
                company_name = cleaned
                break

    company_name = _strip_location_suffix(company_name, location)
    company_name = company_name.rstrip(" ,")
    company_name = re.sub(r"\s*&\s*\d{1,2}\s*$", "", company_name)
    company_name = re.sub(r"\s*[&-]+\s*$", "", company_name).strip()

    description_lines = []
    current_description = ""
    for line in lines[detail_start:]:
        if (
            not line
            or line in employment_date_lines
            or _is_noise_experience_line(line)
        ):
            continue
        cleaned = BULLET_PATTERN.sub("", line).strip()
        cleaned = re.sub(
            r"^additional details\s*:?\s*",
            "",
            cleaned,
            flags=re.IGNORECASE,
        ).strip()
        if EXPERIENCE_LABEL_PATTERN.match(cleaned):
            continue
        if line.startswith("- ") or BULLET_PATTERN.match(line):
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

    description = "\n".join(unique_description).strip()
    duration = _calculate_duration_years(employment_dates or block)
    if not employment_dates and duration is not None:
        employment_dates = f"{duration:g} years"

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
        "duration": duration,
        "description": description,
    }


def extract_work_experience(experience_text: str) -> list[ExperienceRecord]:
    if not isinstance(experience_text, str) or not experience_text.strip():
        return []

    records: list[ExperienceRecord] = []
    seen: dict[tuple, ExperienceRecord] = {}
    for block in _split_experience_blocks(experience_text):
        record = _extract_experience_details(block)
        if not any(record.values()):
            continue
        if (
            not record["job_title"]
            and NON_ROLE_ACHIEVEMENT_PATTERN.search(block)
        ):
            continue
        if not record["job_title"] and not record["company_name"]:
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
            )

        if key not in seen:
            seen[key] = record
            records.append(record)
            continue

        existing = seen[key]
        combined = [
            line for line in (existing["description"] + "\n" + record["description"]).splitlines()
            if line.strip()
        ]
        unique_lines = []
        line_keys = set()
        for line in combined:
            line_key = _experience_key(line)
            if line_key and line_key not in line_keys:
                unique_lines.append(line.strip())
                line_keys.add(line_key)
        existing["description"] = "\n".join(unique_lines)

    if not records:
        # Keep the experience section available even when its layout or wording
        # does not provide enough evidence to identify a role, company, or date.
        records.append({
            "company_name": "",
            "job_title": "",
            "employment_dates": "",
            "duration": None,
            "description": experience_text.strip(),
        })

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

    text_urls = re.findall(
        r"(?i)(?:https?://|www\.)[^\s<>]+|(?:linkedin\.com|github\.com)/[^\s<>]+",
        all_text,
    )
    for match in [*URL_PATTERN.findall(all_text), *text_urls]:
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
    total_experience = round(
        sum(
            record["duration"]
            for record in work_experience
            if record["duration"] is not None
        ),
        1,
    )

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
        "total_experience": total_experience,
        "work_experience": work_experience,
    }
