import type { AnalysisListItem, AnalyzeOptions, NormalizedResult } from "../types";

// API kök adresi. Aynı sunucu frontend'i de servis ediyorsa boş bırakılır (göreli /api).
// Frontend ayrı (örn. Vercel) ve backend başka yerdeyse VITE_API_BASE ile mutlak URL verilir.
const API_ROOT = (import.meta.env.VITE_API_BASE ?? "").replace(/\/$/, "");
const BASE = `${API_ROOT}/api`;

async function jsonOrThrow<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const body = await res.json();
      detail = body.detail || detail;
    } catch {
      /* yoksay */
    }
    throw new Error(detail);
  }
  return (await res.json()) as T;
}

export interface AnalyzeResponse {
  analysis_id: string;
  status: string;
  result: NormalizedResult;
  download_urls: { json: string; md: string; html: string };
}

export const api = {
  async health(): Promise<{ ok: boolean; app: string; version: string; llm_configured: boolean }> {
    return jsonOrThrow(await fetch(`${BASE}/health`));
  },

  async analyze(file: File, opts: AnalyzeOptions): Promise<AnalyzeResponse> {
    const form = new FormData();
    form.append("file", file);
    form.append("enable_llm", String(opts.enableLlm));
    form.append("strict_mode", String(opts.strictMode));
    return jsonOrThrow(await fetch(`${BASE}/analyze`, { method: "POST", body: form }));
  },

  async listAnalyses(): Promise<AnalysisListItem[]> {
    return jsonOrThrow(await fetch(`${BASE}/analyses`));
  },

  async getAnalysis(id: string): Promise<NormalizedResult> {
    return jsonOrThrow(await fetch(`${BASE}/analyses/${id}`));
  },

  async deleteAnalysis(id: string): Promise<{ deleted: boolean; analysis_id: string }> {
    return jsonOrThrow(await fetch(`${BASE}/analyses/${id}`, { method: "DELETE" }));
  },

  downloadUrl(id: string, fmt: "json" | "md" | "html"): string {
    return `${BASE}/analyses/${id}/download/${fmt}`;
  },
};
