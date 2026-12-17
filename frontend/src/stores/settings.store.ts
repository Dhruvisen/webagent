import { create } from "zustand";

export type ThemeMode = "dark" | "light";

interface SettingsStore {
  theme: ThemeMode;
  timeFormat: "relative" | "absolute";
  toggleTheme: () => void;
  setTheme: (theme: ThemeMode) => void;
  setTimeFormat: (fmt: "relative" | "absolute") => void;
}

const initialTheme = (localStorage.getItem("webagent_theme") as ThemeMode) || "dark";
if (typeof document !== "undefined") {
  document.documentElement.classList.toggle("dark", initialTheme === "dark");
  document.documentElement.classList.toggle("light", initialTheme === "light");
}

export const useSettingsStore = create<SettingsStore>((set) => ({
  theme: initialTheme,
  timeFormat: (localStorage.getItem("webagent_time_format") as "relative" | "absolute") || "relative",

  toggleTheme: () =>
    set((state) => {
      const next: ThemeMode = state.theme === "dark" ? "light" : "dark";
      localStorage.setItem("webagent_theme", next);
      document.documentElement.classList.toggle("dark", next === "dark");
      document.documentElement.classList.toggle("light", next === "light");
      return { theme: next };
    }),

  setTheme: (theme) => {
    localStorage.setItem("webagent_theme", theme);
    document.documentElement.classList.toggle("dark", theme === "dark");
    document.documentElement.classList.toggle("light", theme === "light");
    set({ theme });
  },

  setTimeFormat: (timeFormat) => {
    localStorage.setItem("webagent_time_format", timeFormat);
    set({ timeFormat });
  },
}));
