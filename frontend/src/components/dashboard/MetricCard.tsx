import React from "react";
import type { LucideIcon } from "lucide-react";

interface MetricCardProps {
  label: string;
  value: string | number;
  hint?: string;
  icon: LucideIcon;
  tone?: "default" | "success" | "error" | "accent";
}

const ICON_TONE = {
  default: "bg-elevated text-textSecondary border-border",
  success: "bg-success/10 text-success border-success/25",
  error: "bg-error/10 text-error border-error/25",
  accent: "bg-accent/15 text-accent border-accent/30",
};

export const MetricCard: React.FC<MetricCardProps> = ({
  label,
  value,
  hint,
  icon: Icon,
  tone = "default",
}) => (
  <div className="surface-card rounded-xl p-4 flex flex-col justify-between gap-3 hover:border-white/15 transition-colors">
    <div className="flex items-center justify-between">
      <span className="text-xs font-medium text-textSecondary">{label}</span>
      <div className={`h-7 w-7 rounded-lg border flex items-center justify-center ${ICON_TONE[tone]}`}>
        <Icon className="h-3.5 w-3.5" />
      </div>
    </div>
    <div>
      <div className="text-2xl font-semibold tracking-tight text-textPrimary tabular-nums">
        {value}
      </div>
      {hint && <div className="text-[11px] text-textSecondary mt-0.5 truncate">{hint}</div>}
    </div>
  </div>
);
