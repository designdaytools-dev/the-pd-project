# Code Templates — The PD Project

Copy-ready templates for each frontend and backend layer. Adapt names to your feature domain.

---

## Frontend

### API Client (`src/lib/api/client.ts`)

```ts
import createClient from "openapi-fetch";
import type { paths } from "./schema";

export const apiClient = createClient<paths>({
  baseUrl: process.env.NEXT_PUBLIC_API_URL,
  credentials: "include",
});
```

### Layer 1: API (`features/insights/api/insights-api.ts`)

```ts
import { apiClient } from "@/lib/api/client";

export async function fetchTeacherInsights(teacherId: string, termId: string) {
  const { data, error } = await apiClient.GET(
    "/api/v1/analytics/teachers/{teacher_id}/summary",
    { params: { path: { teacher_id: teacherId }, query: { term_id: termId } } },
  );
  if (error) throw error;
  return data;
}
```

### Layer 2: Model (`features/insights/model/score-formatters.ts`)

```ts
export function formatDelta(delta: number): string {
  const rounded = delta.toFixed(2);
  return delta > 0 ? `+${rounded}` : rounded;
}

export function scoreTier(score: number, maxScale = 5): "high" | "mid" | "low" {
  const pct = (score / maxScale) * 100;
  if (pct >= 80) return "high";
  if (pct >= 60) return "mid";
  return "low";
}
```

### Layer 3: Hook (`features/insights/hooks/use-teacher-insights.ts`)

```ts
import { useQuery } from "@tanstack/react-query";
import { fetchTeacherInsights } from "../api/insights-api";

export const teacherInsightsKey = (teacherId: string, termId: string) =>
  ["insights", "teacher", teacherId, termId] as const;

export function useTeacherInsights(teacherId: string, termId: string) {
  return useQuery({
    queryKey: teacherInsightsKey(teacherId, termId),
    queryFn: () => fetchTeacherInsights(teacherId, termId),
    staleTime: 60_000,
  });
}
```

### Layer 4: Container (`features/insights/containers/TeacherInsightsContainer.tsx`)

```tsx
"use client";

import { useTeacherInsights } from "../hooks/use-teacher-insights";
import { ScorecardGrid } from "../components/ScorecardGrid";
import { ErrorState } from "@/components/feedback/ErrorState";
import { EmptyState } from "@/components/feedback/EmptyState";
import { Skeleton } from "@/components/ui/skeleton";

type Props = { teacherId: string; termId: string };

export function TeacherInsightsContainer({ teacherId, termId }: Props) {
  const { data, isLoading, isError, refetch } = useTeacherInsights(teacherId, termId);

  if (isLoading) return <Skeleton className="h-48 w-full rounded-lg" />;
  if (isError) return <ErrorState onRetry={refetch} />;
  if (!data || data.metrics.length === 0) return <EmptyState message="No insights for this term yet." />;
  return <ScorecardGrid metrics={data.metrics} />;
}
```

### Layer 5: Presentational Component (`features/insights/components/ScorecardGrid.tsx`)

Built on `shadcn/ui` primitives + semantic tokens only.

```tsx
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { formatDelta } from "../model/score-formatters";

type Metric = { label: string; score: number; deptDelta: number };

export function ScorecardGrid({ metrics }: { metrics: Metric[] }) {
  return (
    <div className="grid gap-4 md:grid-cols-3">
      {metrics.map((m) => (
        <Card key={m.label}>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">{m.label}</CardTitle>
          </CardHeader>
          <CardContent className="flex items-baseline justify-between">
            <span className="text-2xl font-bold text-foreground">{m.score.toFixed(2)}</span>
            <Badge variant="secondary">{formatDelta(m.deptDelta)} vs Dept</Badge>
          </CardContent>
        </Card>
      ))}
    </div>
  );
}
```

---

## Backend

### Permission & Column Stripping (`apps/analytics/permissions.py`)

```python
from apps.rbac.models import DataScope, RoleColumnPolicy


def can_view_teacher_summary(user, target_teacher_id: int) -> bool:
    scope = user.role.data_scope
    if scope == DataScope.SCHOOL:
        return True
    if scope == DataScope.OWN:
        return user.id == target_teacher_id
    if scope == DataScope.DEPARTMENT:
        return target_teacher_id in user.managed_teacher_ids()
    return False


def strip_hidden_columns(metrics: list[dict], *, role_id: int, definition_id: int) -> list[dict]:
    policy = RoleColumnPolicy.objects.filter(
        role_id=role_id, dataset_definition_id=definition_id
    ).first()
    hidden = set(policy.hidden_columns) if policy else set()
    return [m for m in metrics if m["column_key"] not in hidden]
```

### Selector (`apps/analytics/selectors.py`)

```python
from apps.analytics.models import DatasetSummary


def get_teacher_summary(*, school_id: int, teacher_id: int, term_id: int) -> DatasetSummary | None:
    return DatasetSummary.objects.filter(
        school_id=school_id,
        scope_type="teacher",
        scope_id=teacher_id,
        term_id=term_id,
    ).first()
```

### Thin Endpoint (`apps/analytics/api.py`)

```python
from ninja import Router
from common.errors import RuleViolation
from apps.analytics import selectors
from apps.analytics.permissions import can_view_teacher_summary, strip_hidden_columns
from apps.analytics.schemas import TeacherSummaryOut

router = Router(tags=["analytics"])


@router.get("/teachers/{teacher_id}/summary", response=TeacherSummaryOut)
def teacher_summary(request, teacher_id: int, term_id: int):
    if not can_view_teacher_summary(request.user, teacher_id):
        raise RuleViolation("forbidden", "You do not have access to this teacher's summary.", status=403)
    summary = selectors.get_teacher_summary(
        school_id=request.user.school_id, teacher_id=teacher_id, term_id=term_id
    )
    if not summary:
        raise RuleViolation("not_found", "Summary not found.", status=404)
    visible_metrics = strip_hidden_columns(
        summary.metrics_json, role_id=request.user.role_id, definition_id=summary.definition_id
    )
    return TeacherSummaryOut(teacher_id=teacher_id, term_id=term_id, metrics=visible_metrics)
```

### Permission Test (`apps/analytics/tests/test_permissions.py`)

```python
import pytest


@pytest.mark.django_db
def test_teacher_cannot_view_other_teacher_summary(api_client, teacher_a, teacher_b, term):
    api_client.force_login(teacher_a)
    res = api_client.get(f"/api/v1/analytics/teachers/{teacher_b.id}/summary?term_id={term.id}")
    assert res.status_code == 403
```
