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
  <header className="h-14 border-b border-border bg-bg/90 backdrop-blur-sm px-4 lg:px-6 flex items-center justify-between gap-4 sticky top-0 z-30">
    <div className="flex items-center gap-3 min-w-0">
      <button
        onClick={onOpenMobileMenu}
        className="lg:hidden p-1.5 rounded-md border border-border bg-card text-textSecondary hover:text-textPrimary"
        aria-label="Open menu"
      >
        <Menu className="h-4 w-4" />
      </button>
      <div className="min-w-0">
        {breadcrumb && <div className="text-[11px] text-textSecondary truncate">{breadcrumb}</div>}
        <div className="flex items-center gap-2">
          <h1 className="text-sm font-semibold text-textPrimary truncate">{title}</h1>
          {subtitle && (
            <span className="hidden md:inline text-xs text-textSecondary truncate">— {subtitle}</span>
          )}
        </div>
      </div>
    </div>

    <div className="flex items-center gap-2 shrink-0">
      {actions}
      <Link
        to="/new-task"
        className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium bg-accent hover:bg-accent/90 text-white transition-colors"
      >
        <Plus className="h-3.5 w-3.5" />
        <span className="hidden sm:inline">New Task</span>
      </Link>
    </div>
  </header>
);
