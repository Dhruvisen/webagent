import React from "react";

export const LoadingSkeleton: React.FC<{ rows?: number }> = ({ rows = 4 }) => (
  <div className="space-y-3 animate-pulse">
    {Array.from({ length: rows }).map((_, idx) => (
      <div key={idx} className="h-12 rounded-lg bg-card border border-border/60" />
    ))}
  </div>
);
