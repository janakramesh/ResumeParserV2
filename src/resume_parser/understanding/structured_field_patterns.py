"""Patterns and lookup sets used by structured resume field extraction."""

import re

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
    r"\s*(?:-|â€“|â€”|to)\s*"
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
    r"technician|consultant|auditor|researcher|scientist|engineering|"
    r"vp|ceo|cto|cfo|cio|coo|cmo|cpo|chro|ciso|chief\s+(?:executive|technology|financial|information|operating|marketing|product|human\s+resources|information\s+security)\s+officer|"
    r"president|vice\s+president|vp|svp|evp|owner|co-owner|partner|managing\s+director|general\s+manager|team\s+lead|team\s+leader|superintendent|foreman|foreperson|"
    r"apprentice|trainee|student\s+intern|summer\s+intern|graduate\s+trainee|entry[- ]level|junior|senior|principal|staff|associate|fellow|resident|postdoctoral\s+fellow|"
    r"physician|doctor|surgeon|pediatrician|psychiatrist|dentist|pharmacist|midwife|paramedic|emt|medical\s+assistant|nursing\s+assistant|caregiver|healthcare\s+worker|"
    r"registered\s+nurse|practical\s+nurse|nurse\s+practitioner|physician\s+assistant|physical\s+therapist|occupational\s+therapist|speech\s+therapist|social\s+worker|counselor|counsellor|"
    r"teacher|professor|lecturer|principal|vice\s+principal|teaching\s+assistant|tutor|coach|trainer|librarian|academic|research\s+assistant|"
    r"judge|magistrate|prosecutor|public\s+defender|police\s+officer|detective|sheriff|firefighter|fire\s+fighter|correctional\s+officer|civil\s+servant|policy\s+analyst|government\s+official|"
    r"chef|cook|server|waiter|waitress|bartender|host|hostess|hotel\s+manager|concierge|housekeeper|front\s+desk\s+(?:agent|clerk|manager)|event\s+planner|caterer|"
    r"salesperson|sales\s+associate|account\s+executive|real\s+estate\s+agent|realtor|customer\s+service\s+(?:agent|representative|associate)|call\s+center\s+(?:agent|representative)|"
    r"delivery\s+driver|truck\s+driver|bus\s+driver|taxi\s+driver|chauffeur|pilot|flight\s+attendant|dispatcher|logistics\s+coordinator|warehouse\s+worker|forklift\s+operator|"
    r"carpenter|welder|mason|roofer|painter|construction\s+worker|laborer|labourer|machinist|auto\s+mechanic|automotive\s+technician|hvac\s+technician|工人|"
    r"farmer|agricultural\s+worker|rancher|veterinarian|vet|animal\s+caretaker|landscaper|gardener|cleaner|janitor|security\s+guard|maintenance\s+worker|"
    r"accountant|bookkeeper|auditor|financial\s+advisor|financial\s+planner|banker|loan\s+officer|insurance\s+agent|underwriter|actuary|"
    r"journalist|reporter|editor|copywriter|writer|author|translator|interpreter|public\s+relations\s+(?:officer|specialist|manager)|marketing\s+(?:assistant|specialist|manager)|"
    r"artist|musician|actor|performer|dancer|photographer|videographer|film\s+director|producer|graphic\s+artist|fashion\s+designer|florist|hairdresser|barber|beautician|"
    r"consultant|contractor|freelancer|self[- ]employed|business\s+owner|entrepreneur|volunteer|board\s+member|trustee|minister|pastor|priest|"
    r"assistant\s+manager|deputy\s+director|regional\s+manager|operations\s+manager|project\s+manager|program\s+manager|product\s+manager|quality\s+manager|site\s+manager|shift\s+manager|"
    r"researcher|analyst|architect|engineer|designer|developer|administrator|coordinator|specialist|technician|operator|representative|scientist)\b",
    re.IGNORECASE,
)

BULLET_PATTERN = re.compile(
    r"^\s*(?:[-*+â€¢â€£â–ªâ—¦âˆ™Â·â—‹Â°ï¿½â—¼]\s*|\.\s+|\d+[.)]\s*)"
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
    r"(?<!\d)\d{1,2}/(?:19|20)\d{2}\s*(?:-|â€“|â€”|to)\s*"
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
