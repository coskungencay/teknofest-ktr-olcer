// Gerçek normalizer çıktısından üretilmiş örnek sonuç (test ve geliştirme için).
import type { AnalysisListItem, NormalizedResult } from "./types";
import data from "./mock.json";

export const mockResult = data as unknown as NormalizedResult;

export const mockHistory: AnalysisListItem[] = [
  {
    analysis_id: "demo_mock",
    filename: "ornek_ktr.docx",
    created_at: "2026-05-31T12:00:00",
    status: "completed",
    score_percent: mockResult.score.percent,
    score_earned: mockResult.score.earned,
    score_max: mockResult.score.max,
    confidence: mockResult.score.confidence,
    critical_risk_count: mockResult.stats.critical_risk_count,
    missing_count: mockResult.stats.missing_answer_count,
    category: mockResult.meta.category,
  },
];
