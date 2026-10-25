from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass
from pathlib import Path

from docx import Document

BASE_DIR = Path(__file__).resolve().parents[1]
LATEST_FILES_DIR = BASE_DIR / "LATEST FILES"
QUALITY_COMPENDIUM_NAME = "Quality Assurance.docx"


@dataclass(frozen=True)
class StandardSource:
    id: str
    title_ar: str
    title_en: str


PROGRAM_STANDARDS = [
    StandardSource("PROG-01", "رسالة وإدارة البرنامج", "Program Mission and Management"),
    StandardSource("PROG-02", "تصميم البرنامج", "Program Design"),
    StandardSource("PROG-03", "التعليم والتعلم والتقييم", "Teaching, Learning and Assessment"),
    StandardSource("PROG-04", "الطلاب والخريجون", "Students and Graduates"),
    StandardSource("PROG-05", "أعضاء هيئة التدريس والهيئة المعاونة", "Academic and Supporting Staff"),
    StandardSource("PROG-06", "الموارد ومصادر التعلم والتسهيلات الداعمة", "Resources and Learning Facilities"),
    StandardSource("PROG-07", "ضمان الجودة وتقييم البرنامج", "Quality Assurance and Program Evaluation"),
]

INSTITUTIONAL_STANDARDS = [
    StandardSource("INST-01", "التخطيط الاستراتيجي", "Strategic Planning"),
    StandardSource("INST-02", "القيادة والحوكمة", "Leadership and Governance"),
    StandardSource("INST-03", "إدارة الجودة والتطوير", "Quality Management and Development"),
    StandardSource("INST-04", "أعضاء هيئة التدريس والهيئة المعاونة", "Academic and Supporting Staff"),
    StandardSource("INST-05", "الجهاز الإداري", "Administrative Staff"),
    StandardSource("INST-06", "الموارد المالية والمادية", "Financial and Physical Resources"),
    StandardSource("INST-07", "المعايير الأكاديمية والبرامج التعليمية", "Academic Standards and Programs"),
    StandardSource("INST-08", "التدريس والتعلم", "Teaching and Learning"),
    StandardSource("INST-09", "الطلاب والخريجون", "Students and Graduates"),
    StandardSource("INST-10", "البحث العلمي والأنشطة العلمية", "Scientific Research and Activities"),
    StandardSource("INST-11", "الدراسات العليا", "Postgraduate Studies"),
    StandardSource("INST-12", "المشاركة المجتمعية وتنمية البيئة", "Community Engagement and Development"),
]

PROGRAM_ENGLISH_TITLES = {
    "PROG-01-01": "The program has a clear, approved, published and periodically reviewed mission.",
    "PROG-01-02": "Qualified program leadership is selected and evaluated using approved criteria.",
    "PROG-01-03": "The program publishes comprehensive and current information that highlights its competitive features.",
    "PROG-01-04": "International partnerships define responsibilities and document their benefits when applicable.",
    "PROG-02-01": "The program adopts approved national or other academic reference standards.",
    "PROG-02-02": "The program structure is integrated, balanced and aligned with its objectives.",
    "PROG-02-03": "The program has an approved and published program specification.",
    "PROG-02-04": "Program courses have approved and published course specifications.",
    "PROG-03-01": "The program applies varied teaching and learning methods that achieve course outcomes.",
    "PROG-03-02": "Teaching practices promote active learning, self-learning and higher-order skills.",
    "PROG-03-03": "Field training is planned, supervised and evaluated with relevant external partners.",
    "PROG-03-04": "Students are evaluated through varied and appropriately weighted assessment methods.",
    "PROG-03-05": "Approved exam-setting and blueprint procedures verify content and outcome coverage.",
    "PROG-03-06": "Assessment management ensures fairness, confidentiality and reliable result documentation.",
    "PROG-03-07": "Student assessment results are analyzed and used to improve the program.",
    "PROG-03-08": "Students receive timely feedback that supports learning and improvement.",
    "PROG-04-01": "An effective academic support system monitors and supports all enrolled students.",
    "PROG-04-02": "The program supports student activities, research exposure and career guidance.",
    "PROG-04-03": "The program communicates with graduates and monitors their professional progress.",
    "PROG-05-01": "The program has sufficient academic staff with appropriate workloads.",
    "PROG-05-02": "The program has sufficient supporting staff with appropriate workloads.",
    "PROG-05-03": "Staff qualifications and experience are appropriate for the courses they teach.",
    "PROG-05-04": "Staff selection is fair, transparent and responsive to surplus or shortage.",
    "PROG-05-05": "Staff participate regularly in continuing professional development.",
    "PROG-05-06": "Academic staff research, professional and community activities are documented.",
    "PROG-06-01": "The program has sufficient and diverse financial resources.",
    "PROG-06-02": "Teaching spaces, training facilities and learning resources are adequate.",
    "PROG-06-03": "Occupational health, safety and emergency requirements are implemented.",
    "PROG-06-04": "The program has an adequate digital infrastructure that is actively used.",
    "PROG-07-01": "Student and staff feedback is analyzed and used for continuous improvement.",
    "PROG-07-02": "Graduate and employer feedback informs program development.",
    "PROG-07-03": "Periodic course reports analyze delivery, results, feedback and improvement plans.",
    "PROG-07-04": "Annual program reports evaluate delivery, learning achievement and enhancement plans.",
    "PROG-07-05": "The impact of program improvement and corrective actions is reviewed periodically.",
}

COURSE_FILE_INDICATORS = {
    "PROG-02-04",
    "PROG-03-01",
    "PROG-03-04",
    "PROG-03-05",
    "PROG-03-07",
    "PROG-07-01",
    "PROG-07-03",
    "INST-07-01",
    "INST-07-02",
    "INST-08-01",
    "INST-08-02",
}

GENERATED_INDICATORS = {"PROG-02-04", "PROG-03-05", "PROG-07-03"}


def normalize_text(value: str) -> str:
    return " ".join(value.replace("\u00a0", " ").replace("\u200e", "").split())


def strip_indicator_number(value: str) -> str:
    return re.sub(r"^\s*\d+\s*[-.)]?\s*", "", value).strip()


def strip_requirement_marker(value: str) -> str:
    return re.sub(r"^[•*-]\s*", "", value).strip()


def cell_lines(cell) -> list[str]:
    return [normalize_text(line) for line in cell.text.splitlines() if normalize_text(line)]


def build_framework(
    source: Path,
    framework_type: str,
    standards_source: list[StandardSource],
    expected_indicator_count: int,
    expected_requirement_count: int,
    verification_source: Path,
) -> dict[str, object]:
    document = Document(source)
    if len(document.tables) != len(standards_source):
        raise ValueError(
            f"Expected {len(standards_source)} standards in {source.name}, found {len(document.tables)}."
        )

    standards: list[dict[str, object]] = []
    indicator_total = 0
    requirement_total = 0
    for standard_order, (table, standard_source) in enumerate(
        zip(document.tables, standards_source, strict=True), start=1
    ):
        indicators: list[dict[str, object]] = []
        for indicator_order, row in enumerate(table.rows[1:], start=1):
            lines = cell_lines(row.cells[0])
            if not lines:
                continue
            indicator_id = f"{standard_source.id}-{indicator_order:02d}"
            title_ar = strip_indicator_number(lines[0])
            guidance_ar = [strip_requirement_marker(line) for line in lines[1:] if strip_requirement_marker(line)]
            guidance_ar = guidance_ar or ["إرفاق المستندات والأدلة التي تثبت استيفاء هذا المؤشر."]
            mode = "generated" if indicator_id in GENERATED_INDICATORS else "hybrid"
            requirements = []
            for requirement_order, label_ar in enumerate(guidance_ar, start=1):
                requirements.append(
                    {
                        "id": f"{indicator_id}-R{requirement_order:02d}",
                        "labelAr": label_ar,
                        "labelEn": label_ar,
                        "inputMode": mode,
                        "required": True,
                        "repeatable": True,
                        "allowedFileTypes": [".pdf", ".doc", ".docx", ".xls", ".xlsx", ".csv", ".png", ".jpg", ".jpeg", ".zip"],
                    }
                )
                requirement_total += 1

            indicators.append(
                {
                    "id": indicator_id,
                    "code": f"{standard_order}.{indicator_order}",
                    "order": indicator_order,
                    "titleAr": title_ar,
                    "titleEn": PROGRAM_ENGLISH_TITLES.get(indicator_id, title_ar),
                    "guidanceAr": guidance_ar,
                    "guidanceEn": list(guidance_ar),
                    "requirements": requirements,
                    "linkedModules": ["course-file"] if indicator_id in COURSE_FILE_INDICATORS else [],
                    "sourceReference": f"{source.name}, standard {standard_order}, indicator {indicator_order}",
                }
            )
            indicator_total += 1

        standards.append(
            {
                "id": standard_source.id,
                "code": str(standard_order),
                "order": standard_order,
                "titleAr": standard_source.title_ar,
                "titleEn": standard_source.title_en,
                "indicators": indicators,
            }
        )

    if indicator_total != expected_indicator_count or requirement_total != expected_requirement_count:
        raise ValueError(
            f"Incomplete extraction for {source.name}: expected "
            f"{expected_indicator_count} indicators/{expected_requirement_count} requirements, found "
            f"{indicator_total}/{requirement_total}."
        )

    return {
        "id": f"naqaae-{framework_type}-accreditation-2025",
        "type": framework_type,
        "version": "2025.2",
        "titleAr": "معايير الاعتماد البرامجي" if framework_type == "program" else "معايير الاعتماد المؤسسي",
        "titleEn": "Program Accreditation Standards" if framework_type == "program" else "Institutional Accreditation Standards",
        "source": f"LATEST FILES/{source.name}",
        "verificationSources": [f"LATEST FILES/{verification_source.name}"],
        "standardCount": len(standards),
        "indicatorCount": indicator_total,
        "requirementCount": requirement_total,
        "standards": standards,
    }


def verify_quality_compendium(source: Path) -> None:
    document = Document(source)
    if len(document.tables) != 19:
        raise ValueError(f"Expected 19 standards tables in {source.name}, found {len(document.tables)}.")

    indicator_counts = [
        sum(1 for row in table.rows[1:] if normalize_text(row.cells[0].text))
        for table in document.tables
    ]
    institutional_counts = indicator_counts[: len(INSTITUTIONAL_STANDARDS)]
    program_counts = indicator_counts[len(INSTITUTIONAL_STANDARDS) :]
    if sum(institutional_counts) != 54 or sum(program_counts) != 34:
        raise ValueError(
            f"Incomplete consolidated QA source {source.name}: expected 54 institutional and "
            f"34 programme indicators, found {sum(institutional_counts)} and {sum(program_counts)}."
        )


def write_framework(output: Path, framework: dict[str, object]) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(framework, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {output}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract complete NAQAAE accreditation frameworks.")
    parser.add_argument("--latest-dir", default=str(LATEST_FILES_DIR))
    parser.add_argument("--output-dir", default=str(BASE_DIR / "frameworks"))
    args = parser.parse_args()

    latest_dir = Path(args.latest_dir)
    output_dir = Path(args.output_dir)
    verification_source = latest_dir / QUALITY_COMPENDIUM_NAME
    program_source = latest_dir / "الوثائق أو المستندات الهامة لمعايير الاعتماد البرامجى.docx"
    institutional_source = latest_dir / "الوثائق أو المستندات الهامة لمعايير الاعتماد المؤسسي.docx"

    verify_quality_compendium(verification_source)

    write_framework(
        output_dir / "program-accreditation-2025.json",
        build_framework(program_source, "program", PROGRAM_STANDARDS, 34, 110, verification_source),
    )
    write_framework(
        output_dir / "institutional-accreditation-2025.json",
        build_framework(
            institutional_source,
            "institutional",
            INSTITUTIONAL_STANDARDS,
            54,
            151,
            verification_source,
        ),
    )


if __name__ == "__main__":
    main()
