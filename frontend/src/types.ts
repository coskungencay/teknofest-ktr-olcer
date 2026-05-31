// Backend result_normalizer.py ile birebir uyumlu tipler + bileşen prop sözleşmeleri.
// Bu dosya frontend'in TEK doğruluk kaynağıdır; tüm bileşenler buradan import eder.

export type RiskLevel = "critical" | "high" | "medium" | "low" | "none" | "info";
export type ReqStatus =
  | "full"
  | "partial"
  | "weak"
  | "missing"
  | "not_applicable"
  | "critical_risk";
export type SectionStatus = "critical" | "poor" | "risky" | "fair" | "strong" | "info";

export interface Meta {
  analysis_id: string;
  filename: string;
  created_at: string;
  category: string;
  max_points: number;
  rubric_version: string;
  tool_version: string;
  llm_used: boolean;
  disclaimer: string;
  strict_mode?: boolean;
  enable_llm?: boolean;
}

export interface Score {
  earned: number;
  max: number;
  percent: number;
  confidence: number; // 0-100
}

export interface Stats {
  critical_risk_count: number;
  missing_answer_count: number;
  placeholder_count: number;
}

export interface Section {
  code: string;
  title: string;
  earned: number;
  max: number;
  percent: number | null;
  status: SectionStatus;
  requirement_count: number;
  missing_count: number;
  critical_count: number;
}

export interface Requirement {
  id: string;
  section_code: string;
  section_title: string;
  title: string;
  earned: number;
  max: number;
  percent: number | null;
  status: ReqStatus;
  is_unscored: boolean;
  confidence: number; // 0-1
  risk_level: RiskLevel;
  finding: string;
  evidence: string[];
  missing_evidence: string[];
  recommendation: string;
  critical_risks: string[];
  scored_by: string;
}

export interface Risk {
  level: RiskLevel;
  requirement_id: string;
  title: string;
  message: string;
  recommendation: string;
}

export interface ActionItem {
  priority: number;
  requirement_id: string;
  title: string;
  impact: string;
  suggestion: string;
}

export interface FilenameChecks {
  valid: boolean;
  detected: string;
  issues: string[];
}

export interface AttachmentsChecks {
  checklist_found: boolean;
  mass_budget_found: boolean;
  openrocket_output_found: boolean;
  issues: string[];
}

export interface Downloads {
  json: string;
  md: string;
  html: string;
}

export interface NormalizedResult {
  meta: Meta;
  score: Score;
  stats: Stats;
  sections: Section[];
  requirements: Requirement[];
  risks: Risk[];
  actions: ActionItem[];
  filename_checks: FilenameChecks;
  attachments_checks: AttachmentsChecks;
  executive_summary: string;
  downloads: Downloads;
}

export interface AnalysisListItem {
  analysis_id: string;
  filename: string;
  created_at: string;
  status: string;
  score_percent: number;
  score_earned: number;
  score_max: number;
  confidence: number;
  critical_risk_count: number;
  missing_count: number;
  category: string;
}

// ----------------------------------------------------------------------------
// Bileşen prop sözleşmeleri (fan-out tutarlılığı için).
// ----------------------------------------------------------------------------

export type AnalyzeOptions = { enableLlm: boolean; strictMode: boolean };

export interface UploadDropzoneProps {
  onAnalyze: (file: File, opts: AnalyzeOptions) => void;
  loading: boolean;
  /** Analiz sırasında gösterilecek aşama metni (örn. "Puanlama yapılıyor"). */
  progressLabel?: string;
  error?: string | null;
}

export interface KpiCardProps {
  label: string;
  value: string;
  sub?: string;
  /** Renk tonu; varsayılan accent. */
  tone?: "accent" | "ok" | "warn" | "danger" | "muted";
  /** 0-100 arası ilerleme çubuğu (opsiyonel). */
  progress?: number;
}

export interface ScoreGaugeProps {
  percent: number; // 0-100
  earned: number;
  max: number;
  confidence: number; // 0-100
}

export interface SectionScoreChartProps {
  sections: Section[];
  onSelectSection: (code: string) => void;
}

export interface RiskPanelProps {
  risks: Risk[];
}

export interface RequirementTableProps {
  requirements: Requirement[];
  onSelect: (req: Requirement) => void;
  /** Dışarıdan ayarlanan bölüm filtresi (chart tıklamasıyla); "" = tümü. */
  sectionFilter?: string;
  onSectionFilterChange?: (code: string) => void;
}

export interface RequirementDrawerProps {
  requirement: Requirement | null;
  onClose: () => void;
}

export interface ActionListProps {
  actions: ActionItem[];
}

export interface AnalysisHistoryProps {
  items: AnalysisListItem[];
  onOpen: (analysisId: string) => void;
  onDelete: (analysisId: string) => void;
  loading?: boolean;
}

// Durum -> renk/etiket yardımcıları (bileşenler ortak kullansın).
export const STATUS_LABEL_TR: Record<ReqStatus, string> = {
  full: "Tam",
  partial: "Kısmi",
  weak: "Zayıf",
  missing: "Eksik",
  not_applicable: "Uygulanamaz",
  critical_risk: "Kritik Risk",
};

export const RISK_LABEL_TR: Record<RiskLevel, string> = {
  critical: "Kritik",
  high: "Yüksek",
  medium: "Orta",
  low: "Düşük",
  none: "—",
  info: "Bilgi",
};
