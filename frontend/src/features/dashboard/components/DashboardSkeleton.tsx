import { AlertCircle, RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";

export function DashboardSkeleton() {
  return (
    <div className="flex min-h-screen bg-background">
      <div className="w-[60px] shrink-0 bg-primary px-3 py-5">
        <div className="flex flex-col gap-2">
          <Skeleton className="h-9 w-9 rounded-md bg-primary-foreground/20" />
          <Skeleton className="h-9 w-9 rounded-md bg-primary-foreground/30" />
          <Skeleton className="h-9 w-9 rounded-md bg-primary-foreground/20" />
        </div>
      </div>
      <div className="flex flex-1 flex-col bg-card">
        <div className="flex h-[54px] items-center justify-between border-b border-border px-5">
          <Skeleton className="h-7 w-28" />
          <div className="flex items-center gap-3">
            <Skeleton className="h-8 w-8 rounded-md" />
            <Skeleton className="h-8 w-8 rounded-full" />
          </div>
        </div>
        <div className="space-y-6 p-5">
          <div className="space-y-2">
            <Skeleton className="h-7 w-64" />
            <Skeleton className="h-5 w-96 max-w-full" />
          </div>
          <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
            <Skeleton className="h-[197px] rounded-xl" />
            <Skeleton className="h-[197px] rounded-xl" />
          </div>
          <div className="grid grid-cols-1 gap-3.5 md:grid-cols-3">
            <Skeleton className="h-[193px] rounded-xl" />
            <Skeleton className="h-[193px] rounded-xl" />
            <Skeleton className="h-[193px] rounded-xl" />
          </div>
        </div>
      </div>
    </div>
  );
}

export function DashboardErrorState({ onRetry }: { onRetry: () => void }) {
  return (
    <div className="flex min-h-screen items-center justify-center bg-background px-4">
      <div className="w-full max-w-md space-y-4 rounded-xl border border-border bg-card p-6 text-center shadow-xs">
        <div className="mx-auto flex h-11 w-11 items-center justify-center rounded-full bg-destructive/10 text-destructive">
          <AlertCircle className="h-5 w-5" aria-hidden="true" />
        </div>
        <div className="space-y-1">
          <h1 className="text-lg font-medium text-foreground">
            Unable to load your dashboard
          </h1>
          <p className="text-sm text-muted-foreground">
            We couldn&apos;t verify your school session. Please try again.
          </p>
        </div>
        <Button type="button" onClick={onRetry} className="gap-2">
          <RefreshCw className="h-4 w-4" aria-hidden="true" />
          Retry
        </Button>
      </div>
    </div>
  );
}
