# Frontend Structure Reference (Next.js + TypeScript + shadcn/ui)

## Full Tree

```text
frontend/
└── src/
    ├── app/                              # ROUTING ONLY: thin page shells, layouts, metadata
    │   ├── layout.tsx
    │   ├── page.tsx                      # redirect / role-based dashboard entry
    │   ├── (auth)/                       # Google SSO login, demo-gated callback
    │   ├── dashboard/                    # Teacher / Supervisor home dashboard
    │   ├── insights/                     # Snapshots, Pivot Matrices, Trends, Text Insights
    │   ├── goals/                        # Goal Planner & Action Steps
    │   ├── pd-log/                       # PD Portfolio & Budget/Approval Log
    │   ├── observations/                 # Classroom Observation Notes
    │   ├── feedback/                     # Peer & Supervisor Feedback
    │   ├── data-studio/                  # Admin: Roster & Reusable Dataset Uploads
    │   └── settings/                     # Admin: Custom Roles, Column Policies, Feature Flags
    │
    ├── features/                         # DOMAIN MODULES (one folder per domain)
    │   ├── auth/
    │   ├── dashboard/
    │   ├── insights/
    │   ├── goals/
    │   ├── pd-log/
    │   ├── observations/
    │   ├── feedback/
    │   ├── data-studio/
    │   └── rbac/
    │
    ├── components/                       # SHARED, DOMAIN-FREE UI
    │   ├── ui/                           # raw shadcn/ui primitives (Button, Card, Table, Dialog, Select...)
    │   ├── charts/                       # reusable Recharts/ECharts/Plotly chart wrappers
    │   ├── layout/                       # AppShell, Sidebar, TopBar, MobileNav
    │   └── feedback/                     # Skeletons, ErrorState, EmptyState, ErrorBoundary
    │
    ├── lib/                              # CORE UTILITIES AND SINGLETONS
    │   ├── api/
    │   │   ├── client.ts                 # configured openapi-fetch client
    │   │   └── schema.d.ts               # GENERATED from Django Ninja OpenAPI. Never edit by hand.
    │   ├── query/
    │   │   ├── get-query-client.ts
    │   │   └── query-keys.ts
    │   ├── utils.ts                      # cn() helper
    │   └── env.ts                        # validated environment variables
    │
    ├── providers/                        # query-provider, theme-provider
    ├── styles/                           # globals.css, semantic design tokens
    └── config/                           # constants, route helpers, module keys
```

## One Feature Module

```text
features/insights/
├── api/
│   └── insights-api.ts                   # Layer 1: HTTP only
├── model/
│   ├── score-formatters.ts               # Layer 2: pure rules (delta badge, color tier, scale %)
│   ├── score-formatters.test.ts
│   └── filter-schemas.ts                 # zod schemas
├── hooks/
│   └── use-teacher-insights.ts           # Layer 3: React Query + model
├── containers/
│   └── TeacherInsightsContainer.tsx      # Layer 4: calls hooks, picks loading/error/empty/data
├── components/
│   ├── ScorecardGrid.tsx                 # Layer 5: props only, built on shadcn Card/Badge
│   ├── PivotMatrixTable.tsx              # built on shadcn Table
│   └── InsightSummaryCard.tsx
├── types.ts                              # UI-only types (props, view models)
└── index.ts                              # PUBLIC API of the feature
```

## Import Boundaries

Allowed directions only:

```text
app  ->  features (via index.ts)  ->  components, lib, providers, config
features/<a>  ->  features/<b> ONLY through features/<b>/index.ts
components   ->  lib, config          (never features)
lib          ->  nothing in this app
```

Inside a feature:

```text
containers -> hooks, components, model (types only)
components -> other components, components/ui, components/charts, model (pure helpers only)
hooks      -> api, model
model      -> nothing (pure TypeScript)
api        -> lib/api/client, generated types
```

`api/` and `model/` must **never** import React.

## Shared Components Rule
`components/` must stay domain-free. All UI primitives come from `components/ui/` (`shadcn/ui`). If a component knows about teachers, goals, surveys, or departments, it belongs inside `features/<domain>/components/`.
