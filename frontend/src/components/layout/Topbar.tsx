import React from "react";
import { Menu, Plus } from "lucide-react";
import { Link } from "react-router-dom";

interface TopbarProps {
  title: string;
  subtitle?: string;
  breadcrumb?: string;
  onOpenMobileMenu: () => void;
  actions?: React.ReactNode;
}

export const Topbar: React.FC<TopbarProps> = ({
  title,
  subtitle,
  breadcrumb,
  onOpenMobileMenu,
  actions,
}) => (
  <header className="h-14 border-b border-border bg-bg/85 backdrop-blur-md px-4 lg:px-6 flex items-center justify-between gap-4 sticky top-0 z-30">
    <div className="flex items-center gap-3 min-w-0">
      <button
        onClick={onOpenMobileMenu}
        className="lg:hidden p-1.5 rounded-lg border border-border bg-card text-textSecondary hover:text-textPrimary"
        aria-label="Open menu"
      >
        <Menu className="h-4 w-4" />
      </button>
      <div className="min-w-0">
        {breadcrumb && <div className="text-[10px] font-medium uppercase tracking-wider text-textSecondary truncate">{breadcrumb}</div>}
        <div className="flex items-center gap-2">
          <h1 className="text-sm font-semibold tracking-tight text-textPrimary truncate">{title}</h1>
          {subtitle && (
            <span className="hidden md:inline text-xs text-textSecondary truncate">· {subtitle}</span>
          )}
        </div>
      </div>
    </div>

    <div className="flex items-center gap-2.5 shrink-0">
      {actions}
      <Link
        to="/new-task"
        className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg text-xs font-medium bg-accent hover:bg-accent/90 text-white shadow-[0_1px_12px_rgba(124,107,255,0.35)] transition-all"
      >
        <Plus className="h-3.5 w-3.5" />
        <span className="hidden sm:inline">New Task</span>
      </Link>
    </div>
  </header>
);
