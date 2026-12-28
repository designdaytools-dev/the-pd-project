import type { ReactNode } from "react";
import { cn } from "@/lib/utils";

export interface StatCardProps {
  label: string;
  value: string | number;
  icon: ReactNode;
  iconContainerClassName?: string;
  footer?: ReactNode;
  className?: string;
}

export function StatCard({
  label,
  value,
  icon,
  iconContainerClassName,
  footer,
  className,
}: StatCardProps) {
  return (
    <div
      className={cn(
        "flex min-h-[140px] flex-col justify-between rounded-xl bg-secondary/50 p-1",
        className,
      )}
    >
      <div className="flex items-center gap-3 rounded-[10px] bg-card px-3.5 py-4">
        <span
          className={cn(
            "flex h-[46px] w-[46px] shrink-0 items-center justify-center rounded-full bg-primary/10 text-primary",
            iconContainerClassName,
          )}
        >
          {icon}
        </span>
        <div className="min-w-0 space-y-1">
          <p className="truncate text-sm font-normal uppercase tracking-wider text-muted-foreground">
            {label}
          </p>
          <p className="text-2xl font-medium tracking-tight text-foreground">
            {value}
          </p>
        </div>
      </div>

      {footer && (
        <div className="flex items-center gap-1.5 px-3.5 py-2.5 text-sm text-muted-foreground">
          {footer}
        </div>
      )}
    </div>
  );
}
