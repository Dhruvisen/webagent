import React from "react";
import type { LucideIcon } from "lucide-react";

interface MetricCardProps {
  label: string;
  value: string | number;
  hint?: string;
  icon: LucideIcon;
  tone?: "default" | "success" | "error" | "accent";
}

const TONE_MAP = {
  default: "text-textSecondary",
  success: "text-success",
  error: "text-error",
  accent: "text-accent",
};

export const MetricCard: React.FC<MetricCardProps> = ({
  label,
  value,
  hint,
  icon: Icon,
  tone = "default",
}) => (
  <div className="bg-card border border-border rounded-lg p-4 flex flex-col justify-between gap-2">
    <div className="flex items-center justify-between">
      <span className="text-xs font-medium text-textSecondary">{label}</span>
      <Icon className={`h-4 w-4 ${TONE_MAP[tone]}`} />
    </div>
    <div className="text-xl font-semibold tracking-tight text-textPrimary font-mono">{value}</div>
    {hint && <div className="text-[11px] text-textSecondary truncate">{hint}</div>}
  </div>
);
