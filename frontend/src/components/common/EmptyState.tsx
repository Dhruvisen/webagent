import React from "react";
import type { LucideIcon } from "lucide-react";

interface EmptyStateProps {
  icon: LucideIcon;
  title: string;
  description: string;
  action?: React.ReactNode;
}

export const EmptyState: React.FC<EmptyStateProps> = ({ icon: Icon, title, description, action }) => (
  <div className="flex flex-col items-center justify-center text-center py-12 px-6 border border-dashed border-border rounded-lg bg-card/50">
    <div className="h-10 w-10 rounded-lg bg-elevated border border-border flex items-center justify-center mb-3 text-textSecondary">
      <Icon className="h-5 w-5" />
    </div>
    <h3 className="text-sm font-medium text-textPrimary mb-1">{title}</h3>
    <p className="text-xs text-textSecondary max-w-sm mb-4">{description}</p>
    {action}
  </div>
);
