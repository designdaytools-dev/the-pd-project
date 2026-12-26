---
trigger: glob
globs: "frontend/**/*.ts, frontend/**/*.tsx, frontend/**/*.css"
description: "The PD Project frontend rules: shadcn/ui only, semantic design tokens, 5-layer structure, React patterns, WCAG accessibility"
---

# Frontend Rules (Next.js + TypeScript + shadcn/ui)

Full architecture: skill `pd-project-code-standards` (read its `references/` only when you need detail).

## Components and Styling
- **shadcn/ui first:** Always build UI on top of `src/components/ui/` primitives. If one is missing: `cd frontend && pnpm dlx shadcn@latest add <name>`. Never hand-build `Input`, `Textarea`, `Dialog`, `Tooltip`, `Select`, `Table`, `DropdownMenu`, `Tabs`, etc.
- **Semantic design tokens only** from `src/app/globals.css`: `bg-background`, `bg-card`, `text-card-foreground`, `bg-secondary`, `bg-muted`, `text-muted-foreground`, `border-border`, `text-primary`, `bg-primary`, `text-destructive`.
- Never write raw hex/rgb/hsl literals (`bg-[#...]`, `shadow-[...rgba(...)]`, inline `style={{ color }}`). Use Tailwind tokens, opacity modifiers (`bg-primary/15`), or add a semantic token in `globals.css`.
- Radii: `rounded-lg`, `rounded-md`, `rounded-sm`.
- **Accessibility (ages 20–70, WCAG AA):** Clickable elements must be `<Button>`, `<button>`, or `<Link>` (never a bare `<div onClick>`). Every input needs a `<Label>` or `aria-label`. Keep contrast high and text readable.

## Layers (One Direction Only)
`api/` → `model/` → `hooks/` → `containers/` → `components/`; pages in `app/` only arrange containers.
- HTTP only in `features/<f>/api/`, using `apiClient` from `src/lib/api/client.ts`. Never call `fetch` or `axios` inside hooks, containers, or components.
- API data types come from `src/lib/api/schema.d.ts` (generated from Django Ninja OpenAPI). Do not hand-write duplicate API shapes.
- `components/` = props in, JSX out. No API calls, no data hooks. A component that calls a data hook is a container (`containers/`).
- Containers call hooks, never `api/` directly.
- Cross-feature imports only through the feature's `index.ts`.

## Charts & Visualizations
- Render standard dashboard charts using **Recharts / shadcn Charts** (or **Apache ECharts** for heatmaps/box plots) fed by JSON from Django `DatasetSummary`.
- If a specialized statistical/ML plot is missing from JS libraries, render Python `plotly` JSON via `react-plotly.js` (or SVG fallback). Never embed raw Matplotlib PNGs on live dashboards.
- Charts must gracefully handle optional missing dimensions (`Z` defaults cleanly) and auto-hide when required dimensions are not mapped.

## React Patterns (Enforced in CI)
- No `any`. Use generated types, `unknown` + narrowing, or explicit interfaces.
- No synchronous `setState` in `useEffect` body. Derive from props, use `key` to reset state, or React Query.
- No impure calls during render (`Date.now()`, `Math.random()`, `new Date()`); compute in an effect, event handler, or memoized value.
- Server data uses React Query (`@tanstack/react-query`). On logout or school switch, clear the entire query cache.
- Never use optimistic updates for role/permission changes, goal approvals, PD budget approvals, or CSV imports. Show pending state and update on server confirmation.
- Every container handles **loading** (skeleton), **error** (with retry), and **empty** states cleanly.

## Data & File Size
- Never mix mock/sample data into routes wired to the real API. Never expose hidden columns or other teachers' data in client state.
- Forms use `react-hook-form` + `zod` (schemas live in `features/<f>/model/`).
- Split any file over ~200 lines.
