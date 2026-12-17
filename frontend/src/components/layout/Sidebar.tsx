import React from "react";
import { NavLink } from "react-router-dom";
import {
  Activity,
  BarChart3,
  ChevronLeft,
  ChevronRight,
  Globe,
  History,
  LayoutDashboard,
  Moon,
  PlusCircle,
  Sun,
  X,
} from "lucide-react";
import { useBackendHealth } from "@/hooks/useRunHistory";
import { useSettingsStore } from "@/stores/settings.store";

interface SidebarProps {
  collapsed: boolean;
  onToggleCollapse: () => void;
  mobileOpen: boolean;
  onCloseMobile: () => void;
}

const NAV_ITEMS = [
  { to: "/", label: "Overview", icon: LayoutDashboard },
  { to: "/new-task", label: "New Task", icon: PlusCircle },
  { to: "/sessions", label: "Live Sessions", icon: Activity },
  { to: "/history", label: "Execution History", icon: History },
  { to: "/analytics", label: "Analytics", icon: BarChart3 },
];

export const Sidebar: React.FC<SidebarProps> = ({
  collapsed,
  onToggleCollapse,
  mobileOpen,
  onCloseMobile,
}) => {
  const { data: health, isError } = useBackendHealth();
  const { theme, toggleTheme } = useSettingsStore();

  const content = (
    <div className="flex flex-col h-full bg-sidebar border-r border-border select-none">
      {/* Brand header */}
      <div className="h-14 flex items-center justify-between px-4 border-b border-border">
        <div className="flex items-center gap-2.5 overflow-hidden">
          <div className="h-8 w-8 rounded-lg bg-gradient-to-br from-[#7C6BFF]/25 to-[#7C6BFF]/5 border border-[#7C6BFF]/40 shadow-[0_0_15px_rgba(124,107,255,0.2)] flex items-center justify-center shrink-0">
            <Globe className="h-4 w-4 text-accent" />
          </div>
          {!collapsed && (
            <div className="truncate">
              <div className="text-sm font-semibold tracking-tight text-textPrimary leading-none">
                WebAgent
              </div>
              <div className="text-[10px] text-textSecondary mt-1">Browser Automation</div>
            </div>
          )}
        </div>
        <button
          onClick={onToggleCollapse}
          className="hidden lg:inline-flex p-1.5 rounded-md hover:bg-elevated text-textSecondary hover:text-textPrimary transition-colors"
          title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
        >
          {collapsed ? <ChevronRight className="h-3.5 w-3.5" /> : <ChevronLeft className="h-3.5 w-3.5" />}
        </button>
        <button
          onClick={onCloseMobile}
          className="lg:hidden p-1.5 rounded-md hover:bg-elevated text-textSecondary"
          aria-label="Close navigation"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      {/* Navigation */}
      <nav className="flex-1 p-3 space-y-1 overflow-y-auto">
        {!collapsed && (
          <div className="px-2.5 pb-1.5 text-[10px] font-semibold uppercase tracking-wider text-textSecondary/70">
            Workspace
          </div>
        )}
        {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === "/"}
            onClick={onCloseMobile}
            className={({ isActive }) =>
              `relative flex items-center gap-2.5 px-2.5 py-2 rounded-lg text-xs font-medium transition-all ${
                isActive
                  ? "bg-elevated text-textPrimary shadow-[inset_0_1px_0_0_rgba(255,255,255,0.06)] border border-border"
                  : "text-textSecondary hover:text-textPrimary hover:bg-elevated/50 border border-transparent"
              }`
            }
          >
            {({ isActive }) => (
              <>
                {isActive && (
                  <span className="absolute left-0 top-1.5 bottom-1.5 w-0.5 rounded-r bg-accent" />
                )}
                <Icon className={`h-4 w-4 shrink-0 ${isActive ? "text-accent" : ""}`} />
                {!collapsed && <span className="truncate">{label}</span>}
              </>
            )}
          </NavLink>
        ))}
      </nav>

      {/* Bottom status & theme */}
      <div className="p-3 border-t border-border text-xs">
        <div className="flex items-center justify-between px-2 py-1.5 rounded-lg bg-card/70 border border-border">
          <div className="flex items-center gap-2 min-w-0">
            <span
              className={`h-2 w-2 rounded-full shrink-0 ${
                isError
                  ? "bg-error"
                  : health
                  ? "bg-success shadow-[0_0_8px_rgba(34,197,94,0.6)]"
                  : "bg-warning animate-pulse"
              }`}
            />
            {!collapsed && (
              <span className="truncate text-[11px] font-medium text-textSecondary">
                {isError ? "Disconnected" : health ? "Connected" : "Connecting..."}
              </span>
            )}
          </div>
          <button
            onClick={toggleTheme}
            className="p-1 rounded-md hover:bg-elevated text-textSecondary hover:text-textPrimary transition-colors"
            title="Toggle theme"
          >
            {theme === "dark" ? <Sun className="h-3.5 w-3.5" /> : <Moon className="h-3.5 w-3.5" />}
          </button>
        </div>
      </div>
    </div>
  );

  return (
    <>
      <aside
        className={`hidden lg:block shrink-0 transition-all duration-200 ${
          collapsed ? "w-16" : "w-60"
        }`}
      >
        {content}
      </aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="fixed inset-0 bg-black/70 backdrop-blur-sm" onClick={onCloseMobile} />
          <aside className="relative w-64 max-w-[80vw] h-full z-10">{content}</aside>
        </div>
      )}
    </>
  );
};
