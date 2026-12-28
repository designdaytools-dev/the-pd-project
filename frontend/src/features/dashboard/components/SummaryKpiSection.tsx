import {
  BarChart3,
  Building2,
  Calendar,
  Heart,
  TrendingUp,
  Users,
} from "lucide-react";
import { FilterTriggerButton } from "@/components/FilterTriggerButton";
import { Separator } from "@/components/ui/separator";

export function SummaryKpiSection() {
  return (
    <section id="insights" aria-label="School teaching summary" className="space-y-5">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="flex items-center gap-4">
          <div className="flex h-[50px] w-[50px] shrink-0 items-center justify-center rounded-xl border border-border bg-card shadow-xs">
            <BarChart3 className="h-6 w-6 text-primary" aria-hidden="true" />
          </div>
          <div className="space-y-1">
            <h2 className="text-lg font-medium text-foreground">
              Teaching summary
            </h2>
            <p className="text-base text-muted-foreground">
              Import student survey responses to compare overall teaching scores
              across terms.
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <FilterTriggerButton
            disabled
            aria-label="Department filter"
            label="All Departments"
            leadingIcon={
              <Building2 className="h-3.5 w-3.5 text-primary" aria-hidden="true" />
            }
          />
          <FilterTriggerButton
            disabled
            aria-label="Academic term filter"
            label="Current Term"
            leadingIcon={
              <Calendar className="h-3.5 w-3.5 text-chart-4" aria-hidden="true" />
            }
          />
        </div>
      </div>

      <div className="grid grid-cols-1 gap-3.5 md:grid-cols-3">
        <div className="flex min-h-[193px] flex-col justify-between rounded-xl border border-border bg-card p-5 shadow-xs">
          <div className="space-y-2">
            <div className="flex items-center gap-1.5">
              <TrendingUp
                className="h-5 w-5 text-success"
                aria-hidden="true"
              />
              <span className="text-sm font-normal uppercase tracking-wider text-muted-foreground">
                Overall Teaching Index
              </span>
            </div>
            <p className="text-[32px] leading-[42px] font-medium text-foreground">
              —
            </p>
            <p className="text-sm text-muted-foreground">
              No survey data imported yet
            </p>
          </div>
          <div
            className="mt-4 flex h-10 items-center justify-center rounded-md border border-dashed border-border bg-secondary/50 text-xs text-muted-foreground"
            aria-label="Teaching index sparkline placeholder"
          >
            Trend sparkline appears after import
          </div>
        </div>

        <div className="flex min-h-[193px] flex-col justify-between rounded-xl border border-border bg-card p-5 shadow-xs">
          <div className="space-y-2">
            <div className="flex items-center gap-1.5">
              <Heart className="h-5 w-5 text-chart-4" aria-hidden="true" />
              <span className="text-sm font-normal uppercase tracking-wider text-muted-foreground">
                Positive Responses
              </span>
            </div>
            <p className="text-[32px] leading-[42px] font-medium text-foreground">
              —
            </p>
            <p className="text-sm text-muted-foreground">
              No responses recorded yet
            </p>
          </div>
          <div className="mt-4 space-y-2">
            <div
              className="h-5 w-full rounded-sm bg-secondary"
              aria-label="Positive response comparison bar placeholder"
            />
            <p className="text-xs text-muted-foreground">
              Previous term comparison unavailable
            </p>
          </div>
        </div>

        <div className="flex min-h-[193px] flex-col justify-between rounded-xl border border-border bg-card p-5 shadow-xs">
          <div className="space-y-2">
            <div className="flex items-center gap-1.5">
              <Users className="h-5 w-5 text-chart-4" aria-hidden="true" />
              <span className="text-sm font-normal uppercase tracking-wider text-muted-foreground">
                Students Represented
              </span>
            </div>
            <p className="text-[32px] leading-[42px] font-medium text-foreground">
              —
            </p>
            <p className="text-sm text-muted-foreground">
              0 teachers · 0 courses
            </p>
          </div>
          <div className="mt-4 space-y-2">
            <Separator />
            <p className="text-xs text-muted-foreground">
              Awaiting survey import
            </p>
          </div>
        </div>
      </div>
    </section>
  );
}
