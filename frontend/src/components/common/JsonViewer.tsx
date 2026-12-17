import React, { useState } from "react";
import { Check, ChevronDown, ChevronRight, Copy } from "lucide-react";

export const JsonViewer: React.FC<{ data: unknown; title?: string; defaultOpen?: boolean }> = ({
  data,
  title = "JSON Payload",
  defaultOpen = false,
}) => {
  const [open, setOpen] = useState(defaultOpen);
  const [copied, setCopied] = useState(false);
  const serialized = JSON.stringify(data, null, 2);

  const handleCopy = (e: React.MouseEvent) => {
    e.stopPropagation();
    navigator.clipboard.writeText(serialized);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };

  return (
    <div className="border border-border rounded-lg bg-bg overflow-hidden">
      <div
        role="button"
        tabIndex={0}
        onClick={() => setOpen(!open)}
        onKeyDown={(e) => e.key === "Enter" && setOpen(!open)}
        className="flex items-center justify-between px-3 py-2 bg-card/70 hover:bg-elevated/60 cursor-pointer text-xs text-textSecondary"
      >
        <span className="inline-flex items-center gap-1.5 font-medium text-textPrimary">
          {open ? <ChevronDown className="h-3.5 w-3.5" /> : <ChevronRight className="h-3.5 w-3.5" />}
          {title}
        </span>
        <button
          type="button"
          onClick={handleCopy}
          className="inline-flex items-center gap-1 px-2 py-0.5 rounded hover:bg-elevated text-textSecondary hover:text-textPrimary"
        >
          {copied ? <Check className="h-3 w-3 text-success" /> : <Copy className="h-3 w-3" />}
          {copied ? "Copied" : "Copy"}
        </button>
      </div>
      {open && (
        <pre className="p-3 text-xs font-mono text-textSecondary overflow-x-auto max-h-80">
          {serialized}
        </pre>
      )}
    </div>
  );
};
