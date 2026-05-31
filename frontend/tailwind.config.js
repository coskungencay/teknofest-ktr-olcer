/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: { 900: "#070b14", 800: "#0b1020", 700: "#111827", 600: "#1e293b" },
        line: "rgba(255,255,255,0.08)",
        accent: { cyan: "#38bdf8", blue: "#3b82f6", purple: "#a855f7" },
        ok: "#22c55e",
        warn: "#eab308",
        danger: "#ef4444",
        muted: "#94a3b8",
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "-apple-system", "Segoe UI", "Roboto", "sans-serif"],
        mono: ["ui-monospace", "SFMono-Regular", "Menlo", "monospace"],
      },
      boxShadow: {
        card: "0 1px 0 rgba(255,255,255,0.04) inset, 0 8px 24px rgba(0,0,0,0.35)",
      },
    },
  },
  plugins: [],
};
