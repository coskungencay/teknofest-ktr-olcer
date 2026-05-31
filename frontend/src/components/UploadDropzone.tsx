import { useCallback, useRef, useState } from "react";
import type { DragEvent, ChangeEvent } from "react";
import type { UploadDropzoneProps } from "../types";

const ACCEPTED_EXTENSIONS = [".docx", ".pdf"] as const;

function hasValidExtension(name: string): boolean {
  const lower = name.toLowerCase();
  return ACCEPTED_EXTENSIONS.some((ext) => lower.endsWith(ext));
}

export default function UploadDropzone({
  onAnalyze,
  loading,
  progressLabel,
  error,
}: UploadDropzoneProps) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [enableLlm, setEnableLlm] = useState<boolean>(false);
  const [strictMode, setStrictMode] = useState<boolean>(true);
  const [isDragging, setIsDragging] = useState<boolean>(false);
  const [localError, setLocalError] = useState<string | null>(null);

  const acceptFile = useCallback((file: File) => {
    if (!hasValidExtension(file.name)) {
      setSelectedFile(null);
      setLocalError(
        "Geçersiz dosya türü. Lütfen yalnızca .docx veya .pdf uzantılı bir KTR dosyası seçin.",
      );
      return;
    }
    setLocalError(null);
    setSelectedFile(file);
  }, []);

  const handleInputChange = useCallback(
    (e: ChangeEvent<HTMLInputElement>) => {
      const file = e.target.files?.[0];
      if (file) acceptFile(file);
    },
    [acceptFile],
  );

  const handleDragOver = useCallback(
    (e: DragEvent<HTMLDivElement>) => {
      e.preventDefault();
      if (loading) return;
      setIsDragging(true);
    },
    [loading],
  );

  const handleDragLeave = useCallback((e: DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setIsDragging(false);
  }, []);

  const handleDrop = useCallback(
    (e: DragEvent<HTMLDivElement>) => {
      e.preventDefault();
      setIsDragging(false);
      if (loading) return;
      const file = e.dataTransfer.files?.[0];
      if (file) acceptFile(file);
    },
    [acceptFile, loading],
  );

  const openPicker = useCallback(() => {
    if (loading) return;
    inputRef.current?.click();
  }, [loading]);

  const handleSubmit = useCallback(() => {
    if (!selectedFile || loading) return;
    onAnalyze(selectedFile, { enableLlm, strictMode });
  }, [selectedFile, loading, onAnalyze, enableLlm, strictMode]);

  const shownError = error ?? localError;
  const canSubmit = !!selectedFile && !loading;

  return (
    <div className="card card-pad flex flex-col gap-5">
      <div className="flex flex-col gap-1">
        <h2 className="text-lg font-semibold text-white">KTR Raporu Yükle</h2>
        <p className="label-muted">
          DOCX veya PDF formatındaki KTR raporunu yükleyerek ön değerlendirmeyi
          başlat.
        </p>
      </div>

      {/* Drop alanı — klavye erişimi içteki "Dosya Seç" düğmesiyle sağlanır;
          burada iç içe interaktif kontrol (role=button) kullanılmaz. */}
      <div
        onClick={openPicker}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
        className={[
          "flex flex-col items-center justify-center gap-4 rounded-2xl border-2 border-dashed px-6 py-12 text-center transition-colors",
          loading
            ? "cursor-not-allowed border-line bg-ink-800 opacity-60"
            : "cursor-pointer",
          isDragging
            ? "border-accent-cyan bg-ink-700"
            : "border-line bg-ink-800 hover:border-accent-blue hover:bg-ink-700",
        ].join(" ")}
      >
        <input
          ref={inputRef}
          type="file"
          accept=".docx,.pdf"
          className="hidden"
          disabled={loading}
          onChange={handleInputChange}
        />

        {loading ? (
          <svg
            className="h-12 w-12 animate-spin text-accent-cyan"
            viewBox="0 0 24 24"
            fill="none"
            aria-hidden="true"
          >
            <circle
              className="opacity-25"
              cx="12"
              cy="12"
              r="10"
              stroke="currentColor"
              strokeWidth="4"
            />
            <path
              className="opacity-90"
              fill="currentColor"
              d="M4 12a8 8 0 0 1 8-8v4a4 4 0 0 0-4 4H4z"
            />
          </svg>
        ) : (
          <svg
            className="h-12 w-12 text-accent-cyan"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.6"
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-hidden="true"
          >
            <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
            <path d="M17 8l-5-5-5 5" />
            <path d="M12 3v12" />
          </svg>
        )}

        {loading ? (
          <div className="flex flex-col gap-1">
            <span className="font-medium text-white">
              {progressLabel ?? "Analiz ediliyor…"}
            </span>
            <span className="label-muted">Lütfen bekleyin.</span>
          </div>
        ) : (
          <div className="flex flex-col gap-1">
            <span className="font-medium text-white">
              KTR DOCX/PDF dosyanı buraya bırak veya seç
            </span>
            <span className="label-muted">Desteklenen formatlar: .docx, .pdf</span>
          </div>
        )}

        {!loading && (
          <button
            type="button"
            className="btn btn-ghost"
            onClick={(e) => {
              e.stopPropagation();
              openPicker();
            }}
          >
            Dosya Seç
          </button>
        )}
      </div>

      {/* Seçilen dosya */}
      {selectedFile && (
        <div className="flex items-center gap-2">
          <span className="chip">
            <svg
              className="mr-1 inline h-3.5 w-3.5 text-accent-cyan"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.8"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
              <path d="M14 2v6h6" />
            </svg>
            <span className="font-mono">{selectedFile.name}</span>
          </span>
        </div>
      )}

      {/* Seçenek toggle'ları */}
      <div className="flex flex-col gap-3 sm:flex-row sm:gap-6">
        <label
          className={[
            "flex cursor-pointer items-center gap-2 text-sm text-muted",
            loading ? "cursor-not-allowed opacity-60" : "",
          ].join(" ")}
        >
          <input
            type="checkbox"
            checked={enableLlm}
            disabled={loading}
            onChange={(e) => setEnableLlm(e.target.checked)}
            className="h-4 w-4 rounded border-line bg-ink-700 accent-accent-purple"
          />
          <span>LLM ile derin değerlendirme</span>
        </label>

        <label
          className={[
            "flex cursor-pointer items-center gap-2 text-sm text-muted",
            loading ? "cursor-not-allowed opacity-60" : "",
          ].join(" ")}
        >
          <input
            type="checkbox"
            checked={strictMode}
            disabled={loading}
            onChange={(e) => setStrictMode(e.target.checked)}
            className="h-4 w-4 rounded border-line bg-ink-700 accent-accent-cyan"
          />
          <span>Sıkı mod</span>
        </label>
      </div>

      {/* Hata bandı */}
      {shownError && (
        <div className="flex items-start gap-2 rounded-xl border border-danger/40 bg-danger/10 px-4 py-3 text-sm text-danger">
          <svg
            className="mt-0.5 h-4 w-4 shrink-0"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.8"
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-hidden="true"
          >
            <circle cx="12" cy="12" r="10" />
            <path d="M12 8v5" />
            <path d="M12 16h.01" />
          </svg>
          <span>{shownError}</span>
        </div>
      )}

      {/* Aksiyon */}
      <div className="flex items-center justify-end gap-3">
        {loading && (
          <span className="flex items-center gap-2 text-sm text-muted">
            <svg
              className="h-4 w-4 animate-spin text-accent-cyan"
              viewBox="0 0 24 24"
              fill="none"
              aria-hidden="true"
            >
              <circle
                className="opacity-25"
                cx="12"
                cy="12"
                r="10"
                stroke="currentColor"
                strokeWidth="4"
              />
              <path
                className="opacity-90"
                fill="currentColor"
                d="M4 12a8 8 0 0 1 8-8v4a4 4 0 0 0-4 4H4z"
              />
            </svg>
            <span>{progressLabel ?? "Analiz ediliyor…"}</span>
          </span>
        )}
        <button
          type="button"
          className="btn btn-primary disabled:cursor-not-allowed disabled:opacity-50"
          disabled={!canSubmit}
          onClick={handleSubmit}
        >
          Analiz Başlat
        </button>
      </div>
    </div>
  );
}
