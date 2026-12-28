import {
  ArrowUpRight,
  BellRing,
  BookOpen,
  ChevronRight,
  Database,
  Target,
} from "lucide-react";
import Link from "next/link";
import { PageHeader } from "@/components/PageHeader";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import { Separator } from "@/components/ui/separator";
import type { AttentionItem } from "../types";

export interface DashboardHeroRowProps {
  greeting: string;
  firstName: string;
  showImportData: boolean;
  showGoals: boolean;
  showDivider: boolean;
  attentionItems: AttentionItem[];
  onOpenImport: () => void;
}

export function DashboardHeroRow({
  greeting,
  firstName,
  showImportData,
  showGoals,
  showDivider,
  attentionItems,
  onOpenImport,
}: DashboardHeroRowProps) {
  return (
    <section id="overview" aria-label="Overview">
      <PageHeader
        title={`${greeting}, ${firstName}`}
        subtitle="Here's how teaching and professional growth are progressing across your school."
        actions={
          showImportData ? (
            <Button
              type="button"
              size="sm"
              onClick={onOpenImport}
              className="h-8 gap-1.5 rounded-md bg-primary px-3 text-sm font-medium text-primary-foreground hover:bg-primary/90"
            >
              <Database className="h-4 w-4" aria-hidden="true" />
              Import Data
            </Button>
          ) : undefined
        }
      />

      {showGoals && (
        <div className="mt-6 grid grid-cols-1 gap-5 lg:grid-cols-2">
        <div className="flex min-h-[197px] flex-col justify-between rounded-xl border border-border bg-card p-5 shadow-xs">
          <div className="flex items-start justify-between gap-3">
            <div className="space-y-1">
              <h2 className="text-lg font-medium text-foreground">
                My Development
              </h2>
              <p className="text-base text-muted-foreground">
                Your growth this year
              </p>
            </div>
            <Button
              asChild
              variant="outline"
              size="sm"
              className="h-8 gap-1.5 rounded-md border-border text-sm font-normal text-muted-foreground"
            >
              <Link href="/dashboard#goals">
                View My Goals
                <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
              </Link>
            </Button>
          </div>

          <div className="mt-4 flex items-center gap-8">
            <div>
              <p className="text-2xl font-medium text-foreground">0</p>
              <p className="text-sm text-muted-foreground">Active goals</p>
            </div>
            <div>
              <p className="text-2xl font-medium text-foreground">0</p>
              <p className="text-sm text-muted-foreground">Completed</p>
            </div>
          </div>

          <div className="mt-4 space-y-1.5">
            <Progress
              value={0}
              aria-label="Goal completion progress"
              className="h-2 rounded-full bg-muted"
            />
            <p className="text-xs text-muted-foreground">
              No personal development goals assigned yet.
            </p>
          </div>
        </div>

        <div className="flex min-h-[197px] flex-col justify-between rounded-xl bg-secondary/50 p-5">
          <div className="flex items-center gap-2">
            <BellRing className="h-5 w-5 text-chart-5" aria-hidden="true" />
            <h2 className="text-sm font-normal uppercase tracking-wider text-muted-foreground">
              Needs your attention
            </h2>
          </div>

          <div className="mt-4 flex flex-col gap-3">
            {attentionItems.map((item, idx) => (
              <div key={item.id}>
                {idx > 0 && <Separator className="mb-3" />}
                <Link
                  href={item.href}
                  className="group flex items-center justify-between gap-3 rounded-lg py-0.5 transition-colors hover:bg-muted/50 focus-visible:outline-2 focus-visible:outline-ring"
                >
                  <div className="flex items-center gap-3">
                    <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-muted text-muted-foreground">
                      {item.icon === "review" ? (
                        <BookOpen className="h-4 w-4" aria-hidden="true" />
                      ) : (
                        <Target className="h-4 w-4" aria-hidden="true" />
                      )}
                    </span>
                    <div>
                      <p className="text-base font-medium text-foreground">
                        {item.title}
                      </p>
                      <p className="text-sm text-muted-foreground">
                        {item.subtitle}
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <Badge
                      variant="secondary"
                      className="min-w-6 justify-center rounded-full bg-warning-subtle px-2 py-0.5 text-xs font-normal text-warning hover:bg-warning-subtle"
                    >
                      {item.count}
                    </Badge>
                    <ChevronRight
                      className="h-4 w-4 text-muted-foreground transition-transform group-hover:translate-x-0.5"
                      aria-hidden="true"
                    />
                  </div>
                </Link>
              </div>
            ))}
          </div>
        </div>
        </div>
      )}

      {showDivider && (
        <div
          className="my-6 border-t-2 border-dashed border-border"
          aria-hidden="true"
        />
      )}
    </section>
  );
}
