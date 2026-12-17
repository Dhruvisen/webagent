import React from "react";

const STATUS_STYLES: Record<string, string> = {
  RUNNING: "bg-[#8B7CFF]/15 text-[#A598FF] border-[#8B7CFF]/30",
  STARTING: "bg-[#8B7CFF]/15 text-[#A598FF] border-[#8B7CFF]/30",
  WAITING_FOR_CONFIRMATION: "bg-[#F59E0B]/15 text-[#FBBF24] border-[#F59E0B]/30",
  WAITING_FOR_USER: "bg-[#F59E0B]/15 text-[#FBBF24] border-[#F59E0B]/30",
  COMPLETED: "bg-[#22C55E]/15 text-[#4ADE80] border-[#22C55E]/30",
  FAILED: "bg-[#EF4444]/15 text-[#F87171] border-[#EF4444]/30",
  CANCELLED: "bg-slate-500/15 text-slate-400 border-slate-500/30",
  CANCELLING: "bg-slate-500/15 text-slate-400 border-slate-500/30",
};

const LABELS: Record<string, string> = {
  WAITING_FOR_CONFIRMATION: "Waiting for Approval",
  WAITING_FOR_USER: "Waiting for User",
  RUNNING: "Running",
  STARTING: "Starting",
  COMPLETED: "Completed",
  FAILED: "Failed",
  CANCELLED: "Cancelled",
  CANCELLING: "Cancelling",
};

export const StatusBadge: React.FC<{ status: string; pulse?: boolean }> = ({ status, pulse }) => {
  const key = status.toUpperCase();
  const style = STATUS_STYLES[key] || "bg-slate-500/15 text-slate-400 border-slate-500/30";
  const label = LABELS[key] || status;
  const isLive = key === "RUNNING" || key === "STARTING" || key.startsWith("WAITING");

  return (
    <span
      className={`inline-flex items-center gap-1.5 px-2 py-0.5 text-xs font-medium rounded-md border ${style}`}
    >
      {isLive && (
        <span
          className={`h-1.5 w-1.5 rounded-full bg-current ${pulse !== false ? "animate-pulse" : ""}`}
        />
      )}
      {label}
    </span>
  );
};
