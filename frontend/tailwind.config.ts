import type { Config } from "tailwindcss";

export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["Inter", "system-ui", "-apple-system", "sans-serif"],
        mono: ["JetBrains Mono", "ui-monospace", "SFMono-Regular", "monospace"],
      },
      colors: {
        bg: "var(--bg-main)",
        sidebar: "var(--bg-sidebar)",
        card: "var(--bg-card)",
        elevated: "var(--bg-elevated)",
        border: "var(--border-subtle)",
        accent: "var(--accent-primary)",
        success: "var(--status-success)",
        warning: "var(--status-warning)",
        error: "var(--status-error)",
        textPrimary: "var(--text-primary)",
        textSecondary: "var(--text-secondary)",
      },
    },
  },
  plugins: [],
} satisfies Config;
