"""Tüm veri modelleri (Pydantic v2).

Bu modeller sistemin sözleşmesidir: loader, sectionizer, evidence extractor,
scoring ve report writer aynı alan adlarını kullanır. `id` alanları manifest
sürümleri arasında değişmemelidir.
"""

from __future__ import annotations

from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


# --------------------------------------------------------------------------- #
# Sabit kümeler
# --------------------------------------------------------------------------- #

class EvidenceType(str, Enum):
    TEXT = "text"
    TABLE = "table"
    EQUATION = "equation"
    FIGURE = "figure"
    CAD = "cad"
    SCREENSHOT = "screenshot"
    VIDEO = "video"
    FILE_ATTACHMENT = "file_attachment"
    CALCULATION = "calculation"
    WRITTEN_CONFIRMATION = "written_confirmation"
    REFERENCE = "reference"


class RequirementStatus(str, Enum):
    FULL = "full"
    PARTIAL = "partial"
    WEAK = "weak"
    MISSING = "missing"
    NOT_APPLICABLE = "not_applicable"
    CRITICAL_RISK = "critical_risk"


class RiskSeverity(str, Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"  # eleme / diskalifiye / değerlendirmeye alınmama


# --------------------------------------------------------------------------- #
# Normalized document
# --------------------------------------------------------------------------- #

class NormalizedBlock(BaseModel):
    type: str  # "paragraph" | "table" | "image"
    text: str = ""
    page: Optional[int] = None
    index: int = 0
    alt: str = ""
    near_text: str = ""


class NormalizedDocument(BaseModel):
    source_path: str
    file_type: str  # "docx" | "pdf"
    blocks: list[NormalizedBlock] = Field(default_factory=list)
    full_text: str = ""
    image_count: int = 0
    table_count: int = 0
    page_count: Optional[int] = None
    warnings: list[str] = Field(default_factory=list)


# --------------------------------------------------------------------------- #
# Rubric
# --------------------------------------------------------------------------- #

class ScoringWeights(BaseModel):
    """Alt puanlama bileşen ağırlıkları (toplam ~1.0). Madde bazında override edilebilir."""

    coverage: float = 0.30      # kapsam
    evidence: float = 0.25      # kanıt
    technical: float = 0.25     # teknik doğruluk
    template: float = 0.10      # şablon uyumu
    writing: float = 0.10       # yazım / ikna


class RubricRequirement(BaseModel):
    id: str                      # örn. "V.xi"
    # section_id / section_title manifestte yazılmaz; rubric_loader bunları
    # üst bölümden otomatik doldurur.
    section_id: str = ""         # örn. "V"
    section_title: str = ""
    label: str                   # kısa başlık
    full_text: str = ""          # şablondaki tam gereksinim metni
    points: Optional[float] = None
    is_unscored: bool = False
    is_required: bool = False
    elimination_risk: bool = False
    keywords: list[str] = Field(default_factory=list)
    required_evidence_types: list[EvidenceType] = Field(default_factory=list)
    hard_constraints: list[str] = Field(default_factory=list)
    weights: Optional[ScoringWeights] = None
    rubric_notes: str = ""

    @property
    def max_points(self) -> float:
        return float(self.points or 0.0)


class CounterCheck(BaseModel):
    """'Bu kısımdaki toplam X adet gereksinimden ...' sayaç satırı kontrolü."""

    section_id: str
    expected_total: int
    note: str = ""


class FilenameRules(BaseModel):
    ktr_pattern_note: str = ""
    allowed_categories: list[str] = Field(default_factory=list)
    require_pdf_for_ktr: bool = True


class AttachmentRule(BaseModel):
    key: str                     # "mass_budget" | "openrocket_output" | "checklist"
    label: str
    points: Optional[float] = None
    filename_keyword: str = ""   # dosya adında aranan ek
    required_extension: str = "" # ".xlsx" | ".pdf"
    note: str = ""


class RubricSection(BaseModel):
    id: str                      # "V"
    title: str                   # "Kurtarma Sistemi"
    order: int = 0
    notes: str = ""
    requirements: list[RubricRequirement] = Field(default_factory=list)
    counter_check: Optional[CounterCheck] = None

    @property
    def max_points(self) -> float:
        return sum(r.max_points for r in self.requirements)


class Rubric(BaseModel):
    version: str = "a1_ktr_2026"
    title: str = "TEKNOFEST 2026 Roket Yarışması A1 Lise KTR"
    category: str = "A1"
    global_rules: list[str] = Field(default_factory=list)
    sections: list[RubricSection] = Field(default_factory=list)
    filename_rules: FilenameRules = Field(default_factory=FilenameRules)
    attachments: list[AttachmentRule] = Field(default_factory=list)

    @property
    def max_points(self) -> float:
        return sum(s.max_points for s in self.sections)

    def all_requirements(self) -> list[RubricRequirement]:
        return [r for s in self.sections for r in s.requirements]

    def requirement_by_id(self, rid: str) -> Optional[RubricRequirement]:
        for r in self.all_requirements():
            if r.id == rid:
                return r
        return None


# --------------------------------------------------------------------------- #
# Analiz (cevap + kanıt)
# --------------------------------------------------------------------------- #

class RequirementAnswer(BaseModel):
    requirement_id: str
    raw_answer_text: str = ""
    clean_answer_text: str = ""
    char_count: int = 0
    word_count: int = 0
    has_placeholder: bool = False
    is_empty: bool = True
    detected_numbers: list[str] = Field(default_factory=list)
    detected_units: list[str] = Field(default_factory=list)
    detected_figures_nearby: int = 0
    detected_tables_nearby: int = 0
    detected_references: list[str] = Field(default_factory=list)
    present_evidence_types: list[EvidenceType] = Field(default_factory=list)
    evidence_snippets: list[str] = Field(default_factory=list)
    match_confidence: float = 1.0   # sectionizer eşleşme güveni


# --------------------------------------------------------------------------- #
# Skor
# --------------------------------------------------------------------------- #

class RiskFinding(BaseModel):
    requirement_id: str
    severity: RiskSeverity
    message: str
    action: str = ""


class RequirementScore(BaseModel):
    requirement_id: str
    section_id: str
    label: str
    max_points: float
    estimated_points: float
    confidence: float = 0.0
    status: RequirementStatus = RequirementStatus.MISSING
    reasons: list[str] = Field(default_factory=list)
    missing_items: list[str] = Field(default_factory=list)
    improvement_suggestions: list[str] = Field(default_factory=list)
    critical_risks: list[str] = Field(default_factory=list)
    evidence_snippets: list[str] = Field(default_factory=list)
    is_unscored: bool = False
    scored_by: str = "heuristic"   # "heuristic" | "llm" | "heuristic+llm"


class SectionScore(BaseModel):
    section_id: str
    title: str
    estimated_points: float = 0.0
    max_points: float = 0.0
    requirements: list[RequirementScore] = Field(default_factory=list)

    @property
    def percentage(self) -> float:
        return round(100.0 * self.estimated_points / self.max_points, 1) if self.max_points else 0.0


class FilenameChecks(BaseModel):
    ktr_filename_valid: bool = True
    detected_filename: str = ""
    issues: list[str] = Field(default_factory=list)


class AttachmentsChecks(BaseModel):
    mass_budget_found: bool = False
    openrocket_output_found: bool = False
    checklist_found: bool = False
    issues: list[str] = Field(default_factory=list)


class ReportMetadata(BaseModel):
    source_file: str
    analyzed_at: str
    rubric_version: str = "a1_ktr_2026"
    official_score_disclaimer: bool = True
    llm_used: bool = False
    tool_version: str = "0.1.0"


class ReportSummary(BaseModel):
    estimated_points: float = 0.0
    max_points: float = 0.0
    percentage: float = 0.0
    confidence: float = 0.0
    critical_risk_count: int = 0
    missing_answer_count: int = 0
    placeholder_count: int = 0
    category_detected: str = "A1"


class ScoreReport(BaseModel):
    metadata: ReportMetadata
    summary: ReportSummary
    sections: list[SectionScore] = Field(default_factory=list)
    critical_risks: list[RiskFinding] = Field(default_factory=list)
    quick_wins: list[str] = Field(default_factory=list)
    filename_checks: FilenameChecks = Field(default_factory=FilenameChecks)
    attachments_checks: AttachmentsChecks = Field(default_factory=AttachmentsChecks)
    executive_summary: str = ""

    def to_json_dict(self) -> dict[str, Any]:
        return self.model_dump(mode="json")
