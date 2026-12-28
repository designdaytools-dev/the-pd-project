import {
  ArrowUpRight,
  ChevronRight,
  Minus,
  TrendingDown,
  TrendingUp,
} from "lucide-react";
import Link from "next/link";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Separator } from "@/components/ui/separator";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import type { PdStatusRow, TrendRow, TrendTab } from "../types";

export interface DashboardMainGridProps {
  showInsights: boolean;
  showGoals: boolean;
  trendTab: TrendTab;
  onTrendTabChange: (tab: TrendTab) => void;
  trendRows: TrendRow[];
  pdStatusRows: PdStatusRow[];
}

function TrendIconTile({ id }: { id: TrendRow["id"] }) {
  if (id === "increased") {
    return (
      <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-success-subtle text-success">
        <TrendingUp className="h-4 w-4" aria-hidden="true" />
      </span>
    );
  }
  if (id === "decreased") {
    return (
      <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-destructive/10 text-destructive">
        <TrendingDown className="h-4 w-4" aria-hidden="true" />
      </span>
    );
  }
  return (
    <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-muted text-muted-foreground">
      <Minus className="h-4 w-4" aria-hidden="true" />
    </span>
  );
}

export function DashboardMainGrid({
  showInsights,
  showGoals,
  trendTab,
  onTrendTabChange,
  trendRows,
  pdStatusRows,
}: DashboardMainGridProps) {
  if (!showInsights && !showGoals) {
    return null;
  }

  return (
    <section
      aria-label="Detailed analytics and professional development"
      className={
        showInsights && showGoals
          ? "mt-5 grid grid-cols-1 gap-4 lg:grid-cols-[minmax(0,2fr)_minmax(0,1fr)]"
          : "mt-5 grid grid-cols-1 gap-4"
      }
    >
      {showInsights && (
        <div className="flex flex-col gap-4">
        <div className="rounded-xl border border-border bg-card p-5 shadow-xs">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div className="space-y-1">
              <h2 className="text-lg font-medium text-foreground">
                Teaching practice overview
              </h2>
              <p className="text-base text-muted-foreground">
                Understand how individual teaching practices have changed this
                term.
              </p>
            </div>
            <Button
              asChild
              variant="outline"
              size="sm"
              className="h-8 gap-1.5 rounded-md border-border text-sm font-normal text-muted-foreground"
            >
              <Link href="/dashboard#insights">
                Explore teaching insights
                <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
              </Link>
            </Button>
          </div>

          <div className="mt-4 flex items-center gap-5 text-sm text-muted-foreground">
            <span className="flex items-center gap-1.5">
              <span
                className="h-1 w-2.5 rounded-full bg-chart-2"
                aria-hidden="true"
              />
              Current term
            </span>
            <span className="flex items-center gap-1.5">
              <span
                className="h-1 w-2.5 rounded-full bg-primary"
                aria-hidden="true"
              />
              Previous term
            </span>
          </div>

          <div className="mt-4">
            <Table>
              <TableHeader>
                <TableRow className="border-border hover:bg-transparent">
                  <TableHead className="text-xs font-normal uppercase tracking-wider text-muted-foreground">
                    Teaching Practice
                  </TableHead>
                  <TableHead className="text-xs font-normal uppercase tracking-wider text-muted-foreground">
                    Term Comparison
                  </TableHead>
                  <TableHead className="text-right text-xs font-normal uppercase tracking-wider text-muted-foreground">
                    Score Change
                  </TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                <TableRow className="hover:bg-transparent">
                  <TableCell
                    colSpan={3}
                    className="py-10 text-center text-sm text-muted-foreground"
                  >
                    No survey data imported yet. Practice scores and term
                    comparisons will appear once a dataset is uploaded.
                  </TableCell>
                </TableRow>
              </TableBody>
            </Table>
          </div>
        </div>

        <div className="rounded-xl border border-border bg-card p-5 shadow-xs">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div className="space-y-1">
              <h2 className="text-lg font-medium text-foreground">
                Changes worth exploring
              </h2>
              <p className="text-base text-muted-foreground">
                Teacher and course trends since the previous term
              </p>
            </div>
            <Button
              asChild
              variant="outline"
              size="sm"
              className="h-8 gap-1.5 rounded-md border-border text-sm font-normal text-muted-foreground"
            >
              <Link href="/dashboard#insights">
                Explore trends
                <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
              </Link>
            </Button>
          </div>

          <Tabs
            value={trendTab}
            onValueChange={(value) => {
              if (value === "teachers" || value === "courses") {
                onTrendTabChange(value);
              }
            }}
            className="mt-4"
          >
            <TabsList className="h-auto w-full justify-start gap-5 rounded-none border-b border-border bg-transparent p-0">
              <TabsTrigger
                value="teachers"
                className="relative rounded-none border-b-2 border-transparent bg-transparent px-2.5 py-2.5 text-base font-normal text-muted-foreground shadow-none data-[state=active]:border-primary data-[state=active]:bg-transparent data-[state=active]:font-medium data-[state=active]:text-foreground data-[state=active]:shadow-none"
              >
                Teachers
              </TabsTrigger>
              <TabsTrigger
                value="courses"
                className="relative rounded-none border-b-2 border-transparent bg-transparent px-2.5 py-2.5 text-base font-normal text-muted-foreground shadow-none data-[state=active]:border-primary data-[state=active]:bg-transparent data-[state=active]:font-medium data-[state=active]:text-foreground data-[state=active]:shadow-none"
              >
                Courses
              </TabsTrigger>
            </TabsList>

            <TabsContent value={trendTab} className="mt-5 space-y-5">
              <div className="space-y-3">
                <p className="text-xl font-medium tracking-tight text-foreground">
                  No term-over-term trends yet
                </p>
                <div
                  className="flex h-3 w-full gap-1"
                  aria-label="Trend distribution bar"
                >
                  <div className="h-full flex-1 rounded-sm bg-success/20" />
                  <div className="h-full flex-1 rounded-sm bg-destructive/20" />
                  <div className="h-full flex-1 rounded-sm bg-muted" />
                </div>
              </div>

              <div className="space-y-4">
                {trendRows.map((row) => (
                  <div
                    key={row.id}
                    className="flex items-center justify-between gap-3"
                  >
                    <div className="flex items-center gap-3">
                      <TrendIconTile id={row.id} />
                      <div>
                        <p className="text-base font-medium text-foreground">
                          {row.title}
                        </p>
                        <p className="text-sm text-muted-foreground">
                          {row.subtitle}
                        </p>
                      </div>
                    </div>
                    <div className="flex items-center gap-1.5">
                      <Badge
                        variant="secondary"
                        className="min-w-6 justify-center rounded-full bg-warning-subtle px-2 py-0.5 text-xs font-normal text-warning hover:bg-warning-subtle"
                      >
                        {row.count}
                      </Badge>
                      <ChevronRight
                        className="h-4 w-4 text-muted-foreground"
                        aria-hidden="true"
                      />
                    </div>
                  </div>
                ))}
              </div>
            </TabsContent>
          </Tabs>
        </div>
        </div>
      )}

      {showGoals && (
        <div className="flex flex-col gap-4">
        <div id="goals" className="rounded-xl bg-accent p-5">
          <div className="flex items-start justify-between gap-3">
            <div className="space-y-1">
              <h2 className="text-lg font-medium text-foreground">
                Professional development
              </h2>
              <p className="text-base text-muted-foreground">
                Current academic year
              </p>
            </div>
            <Button
              asChild
              variant="outline"
              size="sm"
              className="h-8 gap-1.5 rounded-md border-border bg-card text-sm font-normal text-muted-foreground"
            >
              <Link href="/dashboard#goals">
                View All PD Goals
                <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
              </Link>
            </Button>
          </div>

          <div className="mt-5 space-y-1">
            <p className="flex items-baseline gap-1">
              <span className="text-[32px] leading-[42px] font-medium text-foreground">
                0
              </span>
              <span className="text-base text-muted-foreground">/ 0</span>
            </p>
            <p className="text-base text-muted-foreground">
              Teachers with PD goals
            </p>
          </div>

          <div
            className="mt-5 flex h-4 w-full gap-1"
            aria-label="Professional development status bar"
          >
            <div className="h-full flex-1 rounded-sm bg-primary/25" />
            <div className="h-full flex-1 rounded-sm bg-chart-2/25" />
            <div className="h-full flex-1 rounded-sm bg-chart-3/25" />
            <div className="h-full flex-1 rounded-sm border border-border bg-card" />
          </div>

          <div className="mt-5 space-y-3.5">
            {pdStatusRows.map((row) => (
              <div
                key={row.id}
                className="flex items-center justify-between text-base text-foreground"
              >
                <span className="flex items-center gap-2">
                  <span
                    className={`h-1 w-2.5 rounded-full ${row.indicatorClass}`}
                    aria-hidden="true"
                  />
                  {row.label}
                </span>
                <span className="tabular-nums">{row.count}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="rounded-xl border border-border bg-card p-5 shadow-xs">
          <div className="flex items-start justify-between gap-3">
            <div className="space-y-1">
              <h2 className="text-lg font-medium text-foreground">Coming Up</h2>
              <p className="text-base text-muted-foreground">
                Academic and development calendar
              </p>
            </div>
            <Button
              asChild
              variant="outline"
              size="sm"
              className="h-8 gap-1.5 rounded-md border-border text-sm font-normal text-muted-foreground"
            >
              <Link href="/dashboard#goals">
                Calendar
                <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
              </Link>
            </Button>
          </div>

          <div className="mt-5 space-y-4">
            <div className="flex items-center justify-between gap-3">
              <div className="flex items-center gap-3">
                <div
                  className="flex h-12 w-10 shrink-0 flex-col overflow-hidden rounded-md border border-input bg-card text-center"
                  aria-hidden="true"
                >
                  <span className="bg-secondary py-0.5 text-[10px] font-medium uppercase tracking-wider text-muted-foreground">
                    —
                  </span>
                  <span className="flex flex-1 items-center justify-center text-base font-medium text-foreground">
                    —
                  </span>
                </div>
                <div>
                  <p className="text-base font-medium text-foreground">
                    No upcoming events scheduled
                  </p>
                  <p className="text-sm text-muted-foreground">
                    PD reflections and observation dates will appear here.
                  </p>
                </div>
              </div>
            </div>
            <Separator />
            <p className="text-xs text-muted-foreground">
              Calendar sync activates once academic terms and goal milestones
              are configured.
            </p>
          </div>
        </div>
        </div>
      )}
    </section>
  );
}
