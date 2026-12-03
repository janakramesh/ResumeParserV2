import re
from dataclasses import dataclass, field


# Patterns that indicate content commonly found in each section.
SECTION_PATTERNS = {
    "personal_information": [
        r"\b[\w.+-]+@[\w.-]+\.\w+\b",
        r"\b(?:phone|mobile|contact)\b",
        r"\blinkedin\b",
        r"\bgithub\b",
        r"\+?\d[\d\s().-]{8,}\d",
    ],
    "summary": [
        r"\b(?:experienced|skilled|motivated|professional|specialist)\b",
        r"\b(?:years of experience|background in|expertise in)\b",
    ],
    "objective": [
        r"\b(?:seeking|looking for|career objective|to obtain)\b",
        r"\b(?:opportunity|position|role)\b",
    ],
    "technical_skills": [
        r"\b(?:technical skills|personal skills|digital skills|computer skills|"
        r"professional skills|programming languages|tools and technologies|"
        r"technical expertise|technical proficiencies|technology stack|"
        r"frameworks and libraries|frameworks|libraries|development tools|"
        r"software tools|platforms and tools|cloud platforms|cloud services|"
        r"database technologies|databases|operating systems|"
        r"data analysis tools|design tools|testing tools|software proficiency)\b",
        r"\b(?:proficient|proficiency|familiarity|expertise)\s+"
        r"(?:with|in|using)\s+(?:a range of |various )?"
        r"(?:tools|technologies|frameworks|platforms|systems)\b",
    ],
    "experience": [
        r"\b(?:developer|engineer|manager|intern|analyst|designer|"
        r"consultant|technician)\s+(?:at|with)\s+[\w&.-]+",
        r"\b(?:employment history|work history|job responsibilities|"
        r"promoted to|full[- ]time|part[- ]time|contract role)\b",
        r"\b(?:responsibilities|developed|managed|implemented|worked|"
        r"led|delivered|supervised|coordinated|achieved)\b",
        r"\b(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|"
        r"jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|"
        r"nov(?:ember)?|dec(?:ember)?)\s*[\x27\u2019]?\s*"
        r"(?:\d{2}|(?:19|20)\d{2})\s*(?:-|to)\s*"
        r"(?:(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|"
        r"jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|"
        r"nov(?:ember)?|dec(?:ember)?)\s*[\x27\u2019]?\s*"
        r"(?:\d{2}|(?:19|20)\d{2})|present|current|ongoing)\b",
    ],
    "education": [
        r"\b(?:b\.?tech|m\.?tech|bachelor|master|ph\.?d\.?|diploma|"
        r"degree|b\.?sc|m\.?sc|b\.?a|m\.?a|b\.?com|m\.?com|"
        r"b\.?e|m\.?e|mba|associate degree|high school diploma)\b",
        r"\b(?:university|college|school|institute)\b",
        r"\b(?:cgpa|gpa|percentage|graduation|graduated|class of|"
        r"expected graduation|academic year|major in|minor in|coursework)\b",
    ],
    "projects": [
        r"\b(?:developed|built|designed|created|implemented)\b",
        r"\b(?:project|application|system|platform|website)\b",
        r"\b(?:using|technologies|tech stack)\b",
    ],
    "certifications": [
        r"\b(?:certified|certification|certificate|license|licensed)\b",
        r"\b(?:course|completed|issued by)\b",
    ],
    "achievements": [
        r"\b(?:award|achievement|won|winner|rank|recognized|"
        r"honored|honoured)\b",
    ],
    "languages": [
        r"\b(?:english|hindi|tamil|telugu|malayalam|kannada|"
        r"french|german|spanish)\b",
        r"\b(?:fluent|proficient|beginner|intermediate|native)\b",
    ],
    "publications": [
        r"\b(?:published|publication|journal|research paper|conference)\b",
        r"\bdoi\b",
    ],
    "interests": [
        r"\b(?:reading|writing|traveling|travelling|music|sports|"
        r"photography|volunteering|hiking)\b",
    ],
    "references": [
        r"\b(?:reference|referee|available upon request)\b",
        r"\b[\w.+-]+@[\w.-]+\.\w+\b",
    ],
}


@dataclass
class SectionValidation:
    section_name: str
    confidence: int
    is_valid: bool
    warnings: list[str] = field(default_factory=list)


def validate_section(section_name: str, content: str) -> SectionValidation:
    """
    Validate one extracted resume section.

    Confidence is a heuristic quality score from 0 to 100.
    It is not a probability.
    """

    if not isinstance(section_name, str):
        raise TypeError("section_name must be a string")

    if not isinstance(content, str):
        raise TypeError("content must be a string")

    section_name = section_name.strip().casefold()
    content = content.strip()

    if section_name not in SECTION_PATTERNS:
        return SectionValidation(
            section_name=section_name,
            confidence=0,
            is_valid=False,
            warnings=["Unrecognized section name"],
        )

    if not content:
        return SectionValidation(
            section_name=section_name,
            confidence=0,
            is_valid=False,
            warnings=["Section has no content"],
        )

    score = 40
    validation_warnings = []

    # Check for section-specific content indicators.
    patterns = SECTION_PATTERNS[section_name]
    has_matching_content = any(
        re.search(pattern, content, re.IGNORECASE)
        for pattern in patterns
    )

    if has_matching_content:
        score += 30
    else:
        validation_warnings.append(
            "No strong content indicators found for this section"
        )

    # Check whether the section contains enough meaningful content.
    non_empty_lines = [
        line.strip()
        for line in content.splitlines()
        if line.strip()
    ]

    has_structure = (
        len(non_empty_lines) >= 2
        or "," in content
        or ";" in content
        or "|" in content
    )

    if has_structure:
        score += 15
    else:
        validation_warnings.append(
            "Section contains very little structured content"
        )

    if len(content) >= 20:
        score += 15
    else:
        validation_warnings.append("Section content is unusually short")

    # Very short content should not be considered reliable.
    if len(content) < 10:
        score = min(score, 50)

    return SectionValidation(
        section_name=section_name,
        confidence=score,
        is_valid=score >= 60,
        warnings=validation_warnings,
    )


def validate_sections(
    sections: dict[str, str]
) -> dict[str, SectionValidation]:
    """Validate all sections returned by the section splitter."""

    if not isinstance(sections, dict):
        raise TypeError("sections must be a dictionary")

    results = {}

    for section_name, content in sections.items():
        results[section_name] = validate_section(
            section_name,
            content,
        )

    return results
