import React from "react";
import { AlertTriangle, RefreshCw } from "lucide-react";

interface ErrorStateProps {
  title?: string;
  message: string;
  onRetry?: () => void;
}

export const ErrorState: React.FC<ErrorStateProps> = ({
  title = "Unable to load data",
  message,
  onRetry,
}) => (
  <div className="flex flex-col items-center justify-center text-center py-10 px-6 border border-error/30 rounded-lg bg-error/5">
    <AlertTriangle className="h-6 w-6 text-error mb-2" />
    <h3 className="text-sm font-medium text-textPrimary mb-1">{title}</h3>
    <p className="text-xs text-textSecondary max-w-md mb-4">{message}</p>
    {onRetry && (
      <button
        onClick={onRetry}
        className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium rounded-md border border-border bg-card hover:bg-elevated text-textPrimary transition-colors"
      >
        <RefreshCw className="h-3.5 w-3.5" />
        Retry
      </button>
    )}
  </div>
);
