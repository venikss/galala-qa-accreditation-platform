from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from docx import Document
from pypdf import PdfReader

BASE_DIR = Path(__file__).resolve().parents[1]

FACULTY_NAME = "Faculty of Computer Science & Engineering"
UNIVERSITY_NAME = "Galala University"


@dataclass(frozen=True)
class ProgramSpec:
    file_name: str
    program_id: str
    program_name: str
    department: str
    course_pages: range
    standards_matrix_page: int
    standards_definition_pages: list[int]
    track_names: tuple[str, ...] = ()


@dataclass(frozen=True)
class QualificationSpec:
    file_name: str
    program_id: str
    program_name: str
    department: str
    academic_levels_count: str


PROGRAM_SPECS = [
    ProgramSpec(
        file_name="AIE Program Specification 2026.pdf",
        program_id="aie",
        program_name="Artificial Intelligence Engineering Program",
        department="Department of Artificial Intelligence Science & Engineering",
        course_pages=range(2, 8),
        standards_matrix_page=9,
        standards_definition_pages=[17, 18, 19, 20, 21],
    ),
    ProgramSpec(
        file_name="BDI Program Specification 2026.pdf",
        program_id="bdi",
        program_name="Biomedical Informatics Program",
        department="Department of Biomedical Informatics",
        course_pages=range(2, 5),
        standards_matrix_page=7,
        standards_definition_pages=[10, 11, 12],
    ),
    ProgramSpec(
        file_name="CE Program Specification 2026.pdf",
        program_id="ce",
        program_name="Computer Engineering Program",
        department="Department of Computer Engineering",
        course_pages=range(2, 12),
        standards_matrix_page=19,
        standards_definition_pages=[27, 28, 29],
        track_names=("Embedded Systems", "Cloud Computing", "High Performance Computing", "Cyber Security"),
    ),
]

LATEST_FILES_DIR = BASE_DIR / "LATEST FILES"

QUALIFICATION_SPECS = [
    QualificationSpec(
        file_name="Full Qualification Description of Artificial Intelligence Engineering Program (AIE).docx",
        program_id="aie",
        program_name="Artificial Intelligence Engineering Program",
        department="Department of Artificial Intelligence Science & Engineering",
        academic_levels_count="5",
    ),
    QualificationSpec(
        file_name="Full Qualification Description of Artificial Intelligence Science Program (AIS).docx",
        program_id="ais",
        program_name="Artificial Intelligence Science Program",
        department="Department of Artificial Intelligence Science & Engineering",
        academic_levels_count="4",
    ),
    QualificationSpec(
        file_name="full qualification description of Biomedical informatics program BDI.docx",
        program_id="bdi",
        program_name="Biomedical Informatics Program",
        department="Department of Biomedical Informatics",
        academic_levels_count="4",
    ),
    QualificationSpec(
        file_name="full qualification description of Computer Engineering Program CE.docx",
        program_id="ce",
        program_name="Computer Engineering Program",
        department="Department of Computer Engineering",
        academic_levels_count="5",
    ),
    QualificationSpec(
        file_name="full qualification description of Computer Science Program CS.docx",
        program_id="cs",
        program_name="Computer Science Program",
        department="Department of Computer Science",
        academic_levels_count="4",
    ),
    QualificationSpec(
        file_name="full qualification description of Graphic Information of Technology GIT ASU.docx",
        program_id="git",
        program_name="Graphic Information Technology (Dual Degree Arizona State University)",
        department="Department of Computer Science",
        academic_levels_count="4",
    ),
    QualificationSpec(
        file_name="full qualification description of Software Engineering SE ASU.docx",
        program_id="se",
        program_name="Software Engineering Program (Dual Degree Arizona State University)",
        department="Department of Computer Science",
        academic_levels_count="4",
    ),
]

SECTION_LABELS = {
    "common courses according to the expected study plan": ("Common", ""),
    "elective courses according to the expected study plan": ("Elective", ""),
}

COURSE_MATRIX_GROUP_LABELS = {
    "A": "Knowledge & Understanding",
    "B": "Intellectual Skills",
    "C": "Professional & Practical Skills",
    "D": "General & Transferable Skills",
}

COURSE_LEVELS = {
    "First": "Level 1",
    "Second": "Level 2",
    "Third": "Level 3",
    "Fourth": "Level 4",
    "Fifth": "Level 5",
    "Sixth": "Level 6",
}

COURSE_ROW_RE = re.compile(
    r"^(First|Second|Third|Fourth|Fifth|Sixth)\s+"
    r"(Fall|Spring|Summer)\s+"
    r"(.+?)\s+"
    r"(Compulsory|Elective)\s+"
    r"(Program|University)?\s*"
    r"(\d+)\s+(\d+)\s+(\d+)\s+(\d+)$",
    re.IGNORECASE,
)
COURSE_ROW_START_RE = re.compile(r"^(First|Second|Third|Fourth|Fifth|Sixth)\s+(Fall|Spring|Summer)\b", re.IGNORECASE)
COURSE_ROW_COMPLETE_RE = re.compile(
    r"^(First|Second|Third|Fourth|Fifth|Sixth)\s+(Fall|Spring|Summer)\s+.+?\s+"
    r"(Compulsory|Elective)\s+(Program|University)?\s*\d+\s+\d+\s+\d+\s+\d+$",
    re.IGNORECASE,
)
STANDARDS_INLINE_RE = re.compile(r"\b([ABCD]\d{1,2}(?:\s*/\s*[ABCD]\d{1,2})*\s*(?:/\s*)?)\b")

TITLE_OVERRIDES = {
    "AIE342": "Advanced Methods for Data Analysis",
    "AIE343": "Machine Learning for Text Mining",
    "AIE417": "Selected Topics in Artificial Intelligence 1",
    "AIE418": "Selected Topics in Artificial Intelligence 2",
    "AIE453": "Planning Techniques for Robotics",
    "BMD311": "Introduction to Bioinformatics",
    "CSE112": "Design & Analysis of Algorithms",
    "CSE352": "Systems Analysis & Design",
    "CSE427": "Selected Topics in Big Data",
    "CSE464": "Internet of Things",
    "CSE479": "Selected Topics in High Performance Computing",
}

TITLE_REPLACEMENTS = {
    "Introductionto": "Introduction to",
    "Methodsfor": "Methods for",
    "Learningfor": "Learning for",
    "Topicsin": "Topics in",
    "Internetof": "Internet of",
    "Analysisof": "Analysis of",
    "Theoryof": "Theory of",
    "Securityof": "Security of",
}


def normalize_space(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip(" \t\r\n,.;:")


def option_records(values: Iterable[str]) -> list[dict[str, str]]:
    records = []
    for value in sorted({normalize_space(item) for item in values if normalize_space(item)}):
        records.append({"value": value, "label": value})
    return records


def reader_for(path: Path) -> PdfReader:
    return PdfReader(str(path))


def extract_program_basic_info(reader: PdfReader, config: ProgramSpec) -> dict[str, str]:
    text = reader.pages[0].extract_text() or ""
    compact = normalize_space(text)

    total_credit_hours_match = re.search(r"Total number of credit hours of the program:\s*(\d+)", compact)
    academic_levels_match = re.search(r"Number of academic levels:\s*(\d+)", compact)

    return {
        "id": config.program_id,
        "name": config.program_name,
        "faculty": FACULTY_NAME,
        "department": config.department,
        "university": UNIVERSITY_NAME,
        "totalCreditHours": total_credit_hours_match.group(1) if total_credit_hours_match else "",
        "academicLevelsCount": academic_levels_match.group(1) if academic_levels_match else "",
        "trackNames": list(config.track_names),
    }


def fix_wrapped_words(text: str) -> str:
    parts = text.split()
    merged: list[str] = []
    index = 0
    while index < len(parts):
        current = parts[index]
        while (
            index + 1 < len(parts)
            and parts[index + 1]
            and parts[index + 1][0].islower()
            and current
            and current[-1].isalpha()
        ):
            current += parts[index + 1]
            index += 1
        merged.append(current)
        index += 1
    return " ".join(merged)


def normalize_course_title(title: str) -> str:
    cleaned = fix_wrapped_words(normalize_space(title))
    for source, target in TITLE_REPLACEMENTS.items():
        cleaned = cleaned.replace(source, target)
    cleaned = re.sub(r"\s+\(", " (", cleaned)
    cleaned = re.sub(r"\s*&\s*", " & ", cleaned)
    return normalize_space(cleaned)


def normalize_course_code(raw: str) -> str:
    value = re.sub(r"[^A-Z0-9]", "", raw.upper())
    if value.startswith("BOI"):
        value = "BIO" + value[3:]
    if len(value) >= 4:
        prefix = "".join({"0": "O", "1": "I"}.get(ch, ch) for ch in value[:-3])
        suffix = "".join(
            {"O": "0", "Q": "0", "D": "0", "I": "1", "L": "1", "Z": "2", "S": "5", "B": "8"}.get(ch, ch)
            for ch in value[-3:]
        )
        value = prefix + suffix
    return value


def split_code_and_title(blob: str) -> tuple[str, str]:
    tokens = blob.split()
    if len(tokens) >= 2 and re.fullmatch(r"[A-Z]{2,4}\d*", tokens[0].upper()) and re.fullmatch(r"\d{1,3}", tokens[1]):
        combined = normalize_course_code(tokens[0] + tokens[1])
        if re.fullmatch(r"[A-Z]{2,4}\d{1,3}", combined):
            return combined, " ".join(tokens[2:])
    if tokens:
        first = normalize_course_code(tokens[0])
        if re.fullmatch(r"[A-Z]{2,4}\d{1,3}", first):
            return first, " ".join(tokens[1:])
    return "", blob


def is_header_line(line: str) -> bool:
    lowered = line.lower()
    if lowered.startswith("•"):
        return True
    if "expected study plan" in lowered or "track courses according to" in lowered:
        return True
    if any(phrase in lowered for phrase in ["number of weekly hours", "number of credit", "code course title"]):
        return True
    if lowered in {
        "acade",
        "mic",
        "level",
        "semester",
        "course",
        "code",
        "cours",
        "e code",
        "course title",
        "course type",
        "number",
        "hours",
        "theoretical",
        "teaching",
        "practical",
        "training",
        "other",
        "theoret",
        "ical",
        "teachin",
        "g",
        "practic",
        "al",
        "trainin",
        "oth",
        "er",
        "type",
        "category/",
        "/",
        "elective)",
        "compulsory)",
        "requirem",
        "ent",
        "cour",
        "se",
    }:
        return True
    return False


def extract_course_section(line: str) -> tuple[str, str] | None:
    cleaned = normalize_space(line.lstrip("•").strip())
    lowered = cleaned.lower()
    if lowered in SECTION_LABELS:
        return SECTION_LABELS[lowered]
    match = re.search(r"(.+?)\s+track courses according to the expected study plan", cleaned, flags=re.IGNORECASE)
    if match:
        raw_track = normalize_space(match.group(1)).title()
        return ("Track", raw_track)
    return None


def block_complete(lines: list[str]) -> bool:
    joined = normalize_space(" ".join(lines))
    return bool(COURSE_ROW_COMPLETE_RE.match(joined))


def clean_course_block(text: str) -> str:
    cleaned = normalize_space(text)
    patterns = [
        r"\s+\(Compulsory\s+/\s+Elective\).*$",
        r"\s+Title\s+\(Compulsory.*$",
        r"\s+Course\s+Code\s+Course\s+Title.*$",
        r"\s+Code\s+Course\s+Title.*$",
        r"\s+Academic\s+Level\s+Semester.*$",
        r"\s+of\s+Credit\s+Numberof\s+Weekly\s+Hours.*$",
        r"\s+Title$",
    ]
    for pattern in patterns:
        cleaned = re.sub(pattern, "", cleaned, flags=re.IGNORECASE)
    return normalize_space(cleaned)


def parse_course_rows(reader: PdfReader, config: ProgramSpec) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    current_block: list[str] = []
    current_section = "Common"
    current_track = ""

    for page_index in config.course_pages:
        page_lines = [normalize_space(line) for line in (reader.pages[page_index].extract_text() or "").splitlines()]
        for raw_line in page_lines:
            line = normalize_space(raw_line)
            if not line:
                continue

            section = extract_course_section(line)
            if section:
                if current_block and block_complete(current_block):
                    rows.append(
                        {
                            "section": current_section,
                            "track": current_track,
                            "text": clean_course_block(fix_wrapped_words(" ".join(current_block))),
                        }
                    )
                    current_block = []
                current_section, current_track = section
                continue

            if COURSE_ROW_START_RE.match(line):
                if current_block:
                    rows.append(
                        {
                            "section": current_section,
                            "track": current_track,
                            "text": clean_course_block(fix_wrapped_words(" ".join(current_block))),
                        }
                    )
                current_block = [line]
                continue

            if not current_block:
                if is_header_line(line) or re.fullmatch(r"\d+", line):
                    continue
            else:
                if block_complete(current_block) and (is_header_line(line) or re.fullmatch(r"\d+", line)):
                    continue
                if is_header_line(line):
                    continue

            if current_block:
                current_block.append(line)

    if current_block:
        rows.append(
            {
                "section": current_section,
                "track": current_track,
                "text": clean_course_block(fix_wrapped_words(" ".join(current_block))),
            }
        )

    parsed_rows: list[dict[str, object]] = []
    for row in rows:
        text = str(row["text"])
        match = COURSE_ROW_RE.match(text)
        if not match:
            continue
        course_code, raw_title = split_code_and_title(match.group(3))
        if not course_code:
            continue
        title = TITLE_OVERRIDES.get(course_code, normalize_course_title(raw_title))
        parsed_rows.append(
            {
                "course_code": course_code,
                "course_name": title,
                "academic_level": COURSE_LEVELS[match.group(1).title()],
                "semester": match.group(2).title(),
                "course_type": match.group(4).title(),
                "requirement_category": (match.group(5) or "Program").title(),
                "credit_hours": match.group(6),
                "weekly_theoretical_hours": match.group(7),
                "weekly_practical_hours": match.group(8),
                "weekly_other_hours": match.group(9),
                "weekly_total_hours": str(int(match.group(7)) + int(match.group(8)) + int(match.group(9))),
                "plan_section": row["section"],
                "track": row["track"],
            }
        )

    deduped: dict[str, dict[str, object]] = {}
    for row in parsed_rows:
        key = str(row["course_code"])
        existing = deduped.get(key)
        if existing is None:
            deduped[key] = {
                **row,
                "plan_sections": [row["plan_section"]] if row["plan_section"] else [],
                "tracks": [row["track"]] if row["track"] else [],
            }
            continue

        for field in (
            "course_name",
            "academic_level",
            "semester",
            "course_type",
            "requirement_category",
            "credit_hours",
            "weekly_theoretical_hours",
            "weekly_practical_hours",
            "weekly_other_hours",
            "weekly_total_hours",
        ):
            if not existing.get(field) and row.get(field):
                existing[field] = row[field]
        if row["plan_section"] and row["plan_section"] not in existing["plan_sections"]:
            existing["plan_sections"].append(row["plan_section"])
        if row["track"] and row["track"] not in existing["tracks"]:
            existing["tracks"].append(row["track"])

    return list(deduped.values())


def extract_standards_code_order(reader: PdfReader, page_index: int) -> list[str]:
    lines = [line for line in (reader.pages[page_index].extract_text(extraction_mode="layout") or "").splitlines() if line.strip()]
    letters_line = ""
    numbers_line = ""

    for index, line in enumerate(lines):
        if "(Name" in line or "and code" in line or "code)" in line:
            letters_line = line
            numbers_line = lines[index + 1] if index + 1 < len(lines) else ""
            break

    if not letters_line:
        return []

    codes: list[str] = []
    if sum(token.isdigit() for token in numbers_line.split()) >= 5:
        letter_tokens = letters_line.split()
        number_tokens = numbers_line.split()
        letter_start = next(
            (index for index, token in enumerate(letter_tokens) if re.fullmatch(r"[ABCD]|[ABCD]\d{1,2}", token)),
            None,
        )
        number_start = next((index for index, token in enumerate(number_tokens) if token.isdigit()), None)
        if letter_start is not None and number_start is not None:
            left = letter_tokens[letter_start:]
            right = number_tokens[number_start:]
            while left and right:
                letter = left.pop(0)
                number = right.pop(0)
                if re.fullmatch(r"[ABCD]", letter) and number.isdigit():
                    codes.append(f"{letter}{number}")
                elif re.fullmatch(r"[ABCD]\d{1,2}", letter) and number.isdigit():
                    codes.append(f"{letter}{number}")
    else:
        for match in re.finditer(r"([ABCD])\s*([0-9]{1,2})", letters_line):
            codes.append(f"{match.group(1)}{match.group(2)}")

    ordered: list[str] = []
    for code in codes:
        if code not in ordered:
            ordered.append(code)
    return ordered


def standards_group_for_line(line: str) -> str | None:
    lowered = line.lower()
    if "knowledge and understanding" in lowered:
        return COURSE_MATRIX_GROUP_LABELS["A"]
    if "intellectual skills" in lowered:
        return COURSE_MATRIX_GROUP_LABELS["B"]
    if "professional and practical skills" in lowered:
        return COURSE_MATRIX_GROUP_LABELS["C"]
    if "transferable skills" in lowered:
        return COURSE_MATRIX_GROUP_LABELS["D"]
    return None


def clean_standard_description(text: str) -> str:
    cleaned = normalize_space(text.replace("high -performance", "high-performance").replace("computer - based", "computer-based"))
    return cleaned


def extract_standards_descriptions(reader: PdfReader, config: ProgramSpec, code_order: list[str]) -> tuple[dict[str, str], dict[str, str]]:
    lines: list[str] = []
    for page_index in config.standards_definition_pages:
        lines.extend([normalize_space(line) for line in (reader.pages[page_index].extract_text() or "").splitlines() if normalize_space(line)])

    descriptions: dict[str, list[str]] = {}
    groups: dict[str, str] = {}
    current_group = ""
    index = 0

    while index < len(lines):
        line = lines[index]
        section_group = standards_group_for_line(line)
        if section_group:
            current_group = section_group
            index += 1
            continue
        if re.fullmatch(r"\d+", line) or line.startswith("NARS") or line.startswith("ARS") or line.startswith("This matrix") or line.startswith("This mapping"):
            index += 1
            continue

        match = STANDARDS_INLINE_RE.search(line)
        if not match:
            index += 1
            continue

        codes_text = match.group(1).strip()
        description_start = normalize_space(line[match.end() :])

        if codes_text.endswith("/"):
            index += 1
            if index < len(lines):
                next_line = lines[index]
                next_match = re.match(r"^([ABCD]\d{1,2})(?:\s+(.*))?$", next_line)
                if next_match:
                    codes_text = f"{codes_text} {next_match.group(1)}"
                    description_start = normalize_space(next_match.group(2) or "")

        description_parts = [description_start] if description_start else []
        index += 1
        while index < len(lines):
            next_line = lines[index]
            if standards_group_for_line(next_line):
                break
            if re.fullmatch(r"\d+", next_line) or next_line.startswith("NARS") or next_line.startswith("ARS") or next_line.startswith("This matrix") or next_line.startswith("This mapping"):
                break
            next_match = STANDARDS_INLINE_RE.search(next_line)
            if next_match:
                break
            if re.match(r"^[KIPT]\d+\b", next_line) or re.match(r"^\d+\s+\w+", next_line):
                break
            description_parts.append(next_line)
            index += 1

        description = clean_standard_description(" ".join(part for part in description_parts if part))
        code_values = [normalize_space(part).upper() for part in codes_text.replace(" /", "/").split("/") if normalize_space(part)]
        for code in code_values:
            if code not in code_order:
                continue
            descriptions.setdefault(code, [])
            if description and description not in descriptions[code]:
                descriptions[code].append(description)
            if current_group:
                groups.setdefault(code, current_group)

    flat_descriptions = {code: "; ".join(values) for code, values in descriptions.items()}
    return flat_descriptions, groups


def build_program_record(reader: PdfReader, config: ProgramSpec) -> tuple[dict[str, object], list[dict[str, object]]]:
    program = extract_program_basic_info(reader, config)
    code_order = extract_standards_code_order(reader, config.standards_matrix_page)
    descriptions, groups = extract_standards_descriptions(reader, config, code_order)

    grouped_codes: dict[str, list[dict[str, str]]] = {label: [] for label in COURSE_MATRIX_GROUP_LABELS.values()}
    for code in code_order:
        group_label = groups.get(code, COURSE_MATRIX_GROUP_LABELS.get(code[0], ""))
        if not group_label:
            continue
        grouped_codes[group_label].append(
            {
                "key": code.lower(),
                "label": code,
                "description": descriptions.get(code, ""),
            }
        )

    program["standards"] = [
        {"key": group_key.lower(), "label": group_label, "codes": grouped_codes[group_label]}
        for group_key, group_label in COURSE_MATRIX_GROUP_LABELS.items()
        if grouped_codes[group_label]
    ]
    program["missingStandardDescriptions"] = [
        code["label"]
        for group in program["standards"]
        for code in group["codes"]
        if not code["description"]
    ]

    courses: list[dict[str, object]] = []
    for course in parse_course_rows(reader, config):
        courses.append(
            {
                "id": f"{course['course_code']}::{config.program_id}",
                "label": f"{course['course_code']} - {course['course_name']} ({config.program_name})",
                "program_id": config.program_id,
                "course_code": course["course_code"],
                "course_name": course["course_name"],
                "faculty": FACULTY_NAME,
                "department": config.department,
                "university": UNIVERSITY_NAME,
                "academic_program": config.program_name,
                "academic_level": course["academic_level"],
                "semester": course["semester"],
                "course_type": course["course_type"],
                "requirement_category": course["requirement_category"],
                "credit_hours": course["credit_hours"],
                "weekly_theoretical_hours": course["weekly_theoretical_hours"],
                "weekly_practical_hours": course["weekly_practical_hours"],
                "weekly_other_hours": course["weekly_other_hours"],
                "weekly_total_hours": course["weekly_total_hours"],
                "plan_sections": course["plan_sections"],
                "tracks": course["tracks"],
            }
        )

    return program, courses


QUALIFICATION_GROUPS = {
    "8.3.1": ("A", "Knowledge & Understanding"),
    "8.3.2": ("B", "Intellectual Skills"),
    "8.3.3": ("C", "Professional & Practical Skills"),
    "2.4.1": ("A", "Knowledge & Understanding"),
    "2.4.2": ("B", "Intellectual Skills"),
    "2.4.3": ("C", "Professional & Practical Skills"),
}


def split_qualification_outcome_items(text: str, source_group: str) -> list[tuple[str, str]]:
    if source_group.startswith("8.3"):
        pattern = re.compile(r"(?:^|\s)([a-z])\)\s+", re.IGNORECASE)
    else:
        pattern = re.compile(r"(?:^|\s)(\d{1,2})\.\s+")

    matches = list(pattern.finditer(text))
    items: list[tuple[str, str]] = []
    for index, match in enumerate(matches):
        description_start = match.end()
        description_end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        description = clean_standard_description(text[description_start:description_end])
        if description:
            items.append((match.group(1).lower(), description))
    return items


def extract_qualification_standards(document: Document) -> tuple[list[dict[str, object]], dict[str, str]]:
    grouped: dict[str, list[dict[str, str]]] = {}
    group_labels: dict[str, str] = {}
    source_to_label: dict[str, str] = {}
    current_group = ""

    for paragraph in document.paragraphs:
        text = normalize_space(paragraph.text.replace("\u200e", ""))
        if not text:
            continue
        if text.startswith("3- Qualification Structure"):
            break
        group_match = re.match(r"^(8\.3\.[123]|2\.4\.[123])\s+", text)
        if group_match:
            current_group = group_match.group(1)
            continue
        if not current_group:
            continue

        prefix, group_label = QUALIFICATION_GROUPS[current_group]
        for item_code, description in split_qualification_outcome_items(text, current_group):
            item_number = ord(item_code) - ord("a") + 1 if item_code.isalpha() else int(item_code)
            label = f"{prefix}{item_number}"
            source_code = f"{current_group}-{item_code}"
            grouped.setdefault(group_label, [])
            group_labels[group_label] = prefix
            if any(item["label"] == label for item in grouped[group_label]):
                continue
            grouped[group_label].append(
                {
                    "key": label.lower(),
                    "label": label,
                    "description": description,
                    "sourceCode": source_code,
                }
            )
            source_to_label[source_code.lower()] = label

    standards = [
        {
            "key": group_labels[label].lower(),
            "label": label,
            "codes": grouped[label],
        }
        for label in COURSE_MATRIX_GROUP_LABELS.values()
        if grouped.get(label)
    ]
    return standards, source_to_label


def parse_course_outcome_codes(value: str, source_to_label: dict[str, str]) -> tuple[list[str], list[str]]:
    normalized = normalize_space(value.replace("\u200e", ""))
    group_matches = list(re.finditer(r"(8\.3\.[123]|2\.4\.[123])", normalized))
    labels: list[str] = []
    source_codes: list[str] = []

    for index, match in enumerate(group_matches):
        source_group = match.group(1)
        segment_end = group_matches[index + 1].start() if index + 1 < len(group_matches) else len(normalized)
        segment = normalized[match.end():segment_end]
        if source_group.startswith("8.3"):
            item_values = re.findall(r"[a-z]", segment, flags=re.IGNORECASE)
        else:
            item_values = re.findall(r"\d{1,2}", segment)
        for item_value in item_values:
            source_code = f"{source_group}-{item_value.lower()}"
            label = source_to_label.get(source_code.lower())
            if not label:
                continue
            if label not in labels:
                labels.append(label)
            if source_code not in source_codes:
                source_codes.append(source_code)
    return labels, source_codes


def clean_prerequisites(value: str) -> str:
    cleaned = normalize_space(value.replace("\u200e", ""))
    if not cleaned or not re.search(r"[A-Za-z0-9]", cleaned):
        return ""
    return re.sub(r"\s+", " ", cleaned)


def infer_level_from_course_code(course_code: str) -> str:
    match = re.search(r"(\d{3})$", course_code)
    if not match:
        return ""
    leading = int(match.group(1)[0])
    return f"Level {leading if leading else 1}"


def qualification_course_rows(
    document: Document,
    config: QualificationSpec,
    source_to_label: dict[str, str],
    legacy_courses: dict[str, dict[str, object]],
) -> list[dict[str, object]]:
    if len(document.tables) < 2:
        return []

    table = document.tables[1]
    current_semester_number: int | None = None
    records: list[dict[str, object]] = []
    seen_rows: set[tuple[str, str]] = set()

    for source_row, row in enumerate(table.rows[1:], start=1):
        values = [normalize_space(cell.text.replace("\u200e", "")) for cell in row.cells]
        if len(values) < 6:
            continue
        semester_match = re.fullmatch(r"Semester\s+(\d+)", values[0], flags=re.IGNORECASE)
        if semester_match and len(set(values)) == 1:
            current_semester_number = int(semester_match.group(1))
            continue
        if len(set(values)) == 1:
            continue

        course_code = normalize_course_code(values[0])
        if not re.fullmatch(r"[A-Z]{1,5}\d{1,3}", course_code):
            continue
        title = normalize_course_title(values[1])
        if title.upper().startswith(f"{course_code} "):
            title = normalize_space(title[len(course_code):])
        if not title:
            continue

        row_key = (course_code, title.casefold())
        if row_key in seen_rows:
            continue
        seen_rows.add(row_key)

        raw_type = values[2]
        course_type = "Elective" if raw_type.lower().startswith("elective") else "Compulsory"
        plan_section = raw_type if raw_type and raw_type.lower() != course_type.lower() else course_type
        outcome_labels, source_codes = parse_course_outcome_codes(values[5], source_to_label)
        legacy = legacy_courses.get(course_code, {})

        if current_semester_number:
            academic_level = f"Level {(current_semester_number + 1) // 2}"
            semester = "Fall" if current_semester_number % 2 else "Spring"
        else:
            academic_level = str(legacy.get("academic_level") or infer_level_from_course_code(course_code))
            semester = str(legacy.get("semester") or "")

        requirement_category = str(legacy.get("requirement_category") or "")
        if not requirement_category:
            requirement_category = "University" if re.match(r"^(UC|UE|UR)\d", course_code) else "Program"

        records.append(
            {
                "source_row": source_row,
                "course_code": course_code,
                "course_name": title,
                "academic_level": academic_level,
                "semester": semester,
                "course_type": course_type,
                "requirement_category": requirement_category,
                "credit_hours": values[3],
                "weekly_theoretical_hours": str(legacy.get("weekly_theoretical_hours") or ""),
                "weekly_practical_hours": str(legacy.get("weekly_practical_hours") or ""),
                "weekly_other_hours": str(legacy.get("weekly_other_hours") or ""),
                "weekly_total_hours": str(legacy.get("weekly_total_hours") or ""),
                "plan_sections": [plan_section] if plan_section else [],
                "tracks": list(legacy.get("tracks") or []),
                "prerequisites": clean_prerequisites(values[4]),
                "qualification_outcomes": outcome_labels,
                "qualification_outcome_source_codes": source_codes,
                "source": config.file_name,
            }
        )
    return records


def build_qualification_program(
    config: QualificationSpec,
    legacy_program: dict[str, object] | None,
    legacy_course_values: list[dict[str, object]],
) -> tuple[dict[str, object], list[dict[str, object]]]:
    path = LATEST_FILES_DIR / config.file_name
    document = Document(path)
    standards, source_to_label = extract_qualification_standards(document)
    if not standards or any(not code.get("description") for group in standards for code in group["codes"]):
        raise ValueError(f"Incomplete qualification outcomes in {config.file_name}")

    legacy_courses = {str(course["course_code"]): course for course in legacy_course_values}
    parsed_courses = qualification_course_rows(document, config, source_to_label, legacy_courses)
    duplicate_counts: dict[str, int] = {}
    courses: list[dict[str, object]] = []
    for course in parsed_courses:
        course_code = str(course["course_code"])
        duplicate_counts[course_code] = duplicate_counts.get(course_code, 0) + 1
        suffix = f"::{duplicate_counts[course_code]}" if duplicate_counts[course_code] > 1 else ""
        courses.append(
            {
                "id": f"{course_code}::{config.program_id}{suffix}",
                "label": f"{course_code} - {course['course_name']} ({config.program_name})",
                "program_id": config.program_id,
                "course_code": course_code,
                "course_name": course["course_name"],
                "faculty": FACULTY_NAME,
                "department": config.department,
                "university": UNIVERSITY_NAME,
                "academic_program": config.program_name,
                **{key: value for key, value in course.items() if key not in {"source_row", "course_code", "course_name"}},
            }
        )

    program = {
        "id": config.program_id,
        "name": config.program_name,
        "faculty": FACULTY_NAME,
        "department": config.department,
        "university": UNIVERSITY_NAME,
        "totalCreditHours": str((legacy_program or {}).get("totalCreditHours") or ""),
        "academicLevelsCount": config.academic_levels_count,
        "trackNames": list((legacy_program or {}).get("trackNames") or []),
        "standards": standards,
        "missingStandardDescriptions": [],
        "source": config.file_name,
    }
    return program, courses


def fill_missing_standard_descriptions(programs: list[dict[str, object]]) -> None:
    descriptions_by_code: dict[str, list[str]] = {}
    for program in programs:
        for group in program.get("standards", []):
            for code in group.get("codes", []):
                description = normalize_space(code.get("description", ""))
                if not description:
                    continue
                descriptions_by_code.setdefault(code["label"], [])
                if description not in descriptions_by_code[code["label"]]:
                    descriptions_by_code[code["label"]].append(description)

    for program in programs:
        missing: list[str] = []
        for group in program.get("standards", []):
            for code in group.get("codes", []):
                if normalize_space(code.get("description", "")):
                    continue
                fallback_descriptions = descriptions_by_code.get(code["label"], [])
                if fallback_descriptions:
                    code["description"] = fallback_descriptions[0]
                if not normalize_space(code.get("description", "")):
                    missing.append(code["label"])
        program["missingStandardDescriptions"] = missing


def build_catalogs(*, include_supplemental: bool = True) -> dict[str, object]:
    legacy_programs: dict[str, dict[str, object]] = {}
    legacy_courses: dict[str, list[dict[str, object]]] = {}
    supplemental_sources: list[str] = []

    for config in PROGRAM_SPECS if include_supplemental else []:
        path = BASE_DIR / config.file_name
        if not path.exists():
            continue
        reader = reader_for(path)
        program, program_courses = build_program_record(reader, config)
        legacy_programs[config.program_id] = program
        legacy_courses[config.program_id] = program_courses
        supplemental_sources.append(config.file_name)

    programs: list[dict[str, object]] = []
    courses: list[dict[str, object]] = []
    sources: list[str] = []

    for config in QUALIFICATION_SPECS:
        path = LATEST_FILES_DIR / config.file_name
        if not path.exists():
            raise FileNotFoundError(f"Required qualification file is missing: {path}")
        program, program_courses = build_qualification_program(
            config,
            legacy_programs.get(config.program_id),
            legacy_courses.get(config.program_id, []),
        )
        programs.append(program)
        courses.extend(program_courses)
        sources.append(f"LATEST FILES/{config.file_name}")

    fill_missing_standard_descriptions(programs)

    courses.sort(
        key=lambda item: (
            item["academic_program"],
            item["academic_level"],
            item["semester"],
            item["course_code"],
        )
    )

    return {
        "version": 3,
        "sources": sources,
        "supplementalSources": supplemental_sources,
        "faculties": option_records({program["faculty"] for program in programs}),
        "departments": option_records({program["department"] for program in programs}),
        "academicPrograms": option_records({program["name"] for program in programs}),
        "programs": programs,
        "courses": courses,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default=str(BASE_DIR / "frontend" / "public" / "catalogs.json"),
        help="Output JSON path",
    )
    parser.add_argument('--latest-only', action='store_true', help='Use LATEST FILES only, without supplemental older PDFs')
    args = parser.parse_args()
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(build_catalogs(include_supplemental=not args.latest_only), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
