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
          <div className="h-7 w-7 rounded-md bg-accent/15 border border-accent/40 flex items-center justify-center shrink-0">
            <Globe className="h-4 w-4 text-accent" />
          </div>
          {!collapsed && (
            <div className="truncate">
              <div className="text-sm font-semibold tracking-tight text-textPrimary">WebAgent</div>
              <div className="text-[10px] text-textSecondary">Control Center</div>
            </div>
          )}
        </div>
        <button
          onClick={onToggleCollapse}
          className="hidden lg:inline-flex p-1 rounded hover:bg-elevated text-textSecondary hover:text-textPrimary"
          title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
        >
          {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
        </button>
        <button
          onClick={onCloseMobile}
          className="lg:hidden p-1 rounded hover:bg-elevated text-textSecondary"
          aria-label="Close navigation"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      {/* Navigation */}
      <nav className="flex-1 p-2.5 space-y-1 overflow-y-auto">
        {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === "/"}
            onClick={onCloseMobile}
            className={({ isActive }) =>
              `flex items-center gap-2.5 px-2.5 py-2 rounded-md text-xs font-medium transition-colors ${
                isActive
                  ? "bg-accent/12 text-textPrimary border border-accent/30"
                  : "text-textSecondary hover:text-textPrimary hover:bg-elevated/60 border border-transparent"
              }`
            }
          >
            <Icon className="h-4 w-4 shrink-0" />
            {!collapsed && <span className="truncate">{label}</span>}
          </NavLink>
        ))}
      </nav>

      {/* Bottom status & theme */}
      <div className="p-3 border-t border-border text-xs">
        <div className="flex items-center justify-between px-1">
          <div className="flex items-center gap-2 min-w-0">
            <span
              className={`h-2 w-2 rounded-full shrink-0 ${
                isError ? "bg-error" : health ? "bg-success" : "bg-warning animate-pulse"
              }`}
            />
            {!collapsed && (
              <span className="truncate text-textSecondary">
                {isError ? "Offline" : health ? "Connected" : "Connecting..."}
              </span>
            )}
          </div>
          <button
            onClick={toggleTheme}
            className="p-1.5 rounded-md hover:bg-elevated text-textSecondary hover:text-textPrimary"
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
      {/* Desktop sidebar */}
      <aside
        className={`hidden lg:block shrink-0 transition-all duration-200 ${
          collapsed ? "w-16" : "w-60"
        }`}
      >
        {content}
      </aside>

      {/* Mobile drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="fixed inset-0 bg-black/60" onClick={onCloseMobile} />
          <aside className="relative w-64 max-w-[80vw] h-full z-10">{content}</aside>
        </div>
      )}
    </>
  );
};
