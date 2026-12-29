import type { ReactNode } from "react";
import { AlertCircle, RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";

export interface SchoolSettingsQueryShellProps {
  isLoading: boolean;
  isError: boolean;
  hasData: boolean;
  onRetry: () => void;
  children: ReactNode;
}

export function SchoolSettingsQueryShell({
  isLoading,
  isError,
  hasData,
  onRetry,
  children,
}: SchoolSettingsQueryShellProps) {
  if (isLoading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-12 w-72" />
        <Skeleton className="h-64 rounded-xl" />
      </div>
    );
  }

  if (isError || !hasData) {
    return (
      <div className="rounded-xl border border-border bg-card p-8 text-center">
        <AlertCircle
          className="mx-auto h-8 w-8 text-destructive"
          aria-hidden="true"
        />
        <p className="mt-3 text-base font-medium text-foreground">
          Unable to load school settings
        </p>
        <Button
          type="button"
          variant="outline"
          className="mt-4 gap-2"
          onClick={onRetry}
        >
          <RefreshCw className="h-4 w-4" aria-hidden="true" />
          Retry
        </Button>
      </div>
    );
  }

  return <>{children}</>;
}
