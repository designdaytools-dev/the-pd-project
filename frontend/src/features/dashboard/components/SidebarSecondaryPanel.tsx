import Link from "next/link";
import {
  BookOpen,
  Building2,
  Calendar,
  ChevronsLeft,
  Home,
  KeyRound,
  MessageSquare,
  Receipt,
  Search,
  Settings,
  Shield,
  SlidersHorizontal,
  Target,
  TrendingUp,
  Upload,
  User,
  Users,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { cn } from "@/lib/utils";
import type { SidebarSectionGroup, SidebarSubIcon } from "../types";

export interface SidebarSecondaryPanelProps {
  heading: string;
  groups: SidebarSectionGroup[];
  activeSubItemId: string;
  searchQuery: string;
  onSearchChange: (value: string) => void;
  onSelectSubItem: (id: string) => void;
  onCollapse: () => void;
}

function SubNavIcon({ icon }: { icon: SidebarSubIcon }) {
  const cls = "h-4 w-4 shrink-0";
  switch (icon) {
    case "home":
      return <Home className={cls} aria-hidden="true" />;
    case "user":
      return <User className={cls} aria-hidden="true" />;
    case "users":
      return <Users className={cls} aria-hidden="true" />;
    case "building":
      return <Building2 className={cls} aria-hidden="true" />;
    case "trending":
      return <TrendingUp className={cls} aria-hidden="true" />;
    case "course":
      return <BookOpen className={cls} aria-hidden="true" />;
    case "sliders":
      return <SlidersHorizontal className={cls} aria-hidden="true" />;
    case "message":
      return <MessageSquare className={cls} aria-hidden="true" />;
    case "peer":
      return <Users className={cls} aria-hidden="true" />;
    case "target":
      return <Target className={cls} aria-hidden="true" />;
    case "calendar":
      return <Calendar className={cls} aria-hidden="true" />;
    case "upload":
      return <Upload className={cls} aria-hidden="true" />;
    case "key":
      return <KeyRound className={cls} aria-hidden="true" />;
    case "shield":
      return <Shield className={cls} aria-hidden="true" />;
    case "settings":
      return <Settings className={cls} aria-hidden="true" />;
    case "receipt":
      return <Receipt className={cls} aria-hidden="true" />;
  }
}

export function SidebarSecondaryPanel({
  heading,
  groups,
  activeSubItemId,
  searchQuery,
  onSearchChange,
  onSelectSubItem,
  onCollapse,
}: SidebarSecondaryPanelProps) {
  return (
    <div
      aria-label={`${heading} navigation`}
      className="flex h-full w-[260px] shrink-0 flex-col overflow-hidden border-r border-border bg-card px-5 py-5"
    >
      <div className="flex items-center justify-between gap-2">
        <span className="text-base font-medium tracking-tight text-foreground">
          {heading}
        </span>
        <Button
          type="button"
          variant="ghost"
          size="icon"
          onClick={onCollapse}
          aria-label="Collapse navigation panel"
          className="h-7 w-7 rounded-md text-muted-foreground hover:text-foreground"
        >
          <ChevronsLeft className="h-4 w-4" aria-hidden="true" />
        </Button>
      </div>

      <div className="relative mt-3.5">
        <Search
          className="pointer-events-none absolute top-1/2 left-2.5 h-4 w-4 -translate-y-1/2 text-muted-foreground"
          aria-hidden="true"
        />
        <Input
          type="search"
          value={searchQuery}
          onChange={(event) => onSearchChange(event.target.value)}
          placeholder="Search..."
          aria-label="Search navigation"
          className="h-8 rounded-lg border-input bg-card pl-8 text-sm"
        />
      </div>

      <nav className="mt-4 flex flex-1 flex-col gap-3 overflow-y-auto">
        {groups.length > 0 ? (
          groups.map((group) => (
            <div key={group.title} className="space-y-1.5">
              <p className="py-1 text-[10px] font-normal uppercase tracking-wider text-muted-foreground">
                {group.title}
              </p>
              <div className="flex flex-col gap-1">
                {group.items.map((item) => {
                  const isActive = item.id === activeSubItemId;
                  return (
                    <Link
                      key={item.id}
                      href={item.href}
                      onClick={() => onSelectSubItem(item.id)}
                      aria-current={isActive ? "page" : undefined}
                      className={cn(
                        "relative flex h-9 items-center gap-2.5 px-2.5 text-sm transition-colors focus-visible:outline-2 focus-visible:outline-ring",
                        isActive
                          ? "rounded-r-md bg-gradient-to-r from-primary/10 to-transparent font-medium text-primary"
                          : "rounded-md font-normal text-muted-foreground hover:bg-secondary/60 hover:text-foreground",
                      )}
                    >
                      {isActive && (
                        <span
                          className="absolute inset-y-0 left-0 w-[3px] bg-primary"
                          aria-hidden="true"
                        />
                      )}
                      <SubNavIcon icon={item.icon} />
                      <span className="truncate">{item.label}</span>
                    </Link>
                  );
                })}
              </div>
            </div>
          ))
        ) : (
          <p className="py-4 text-xs text-muted-foreground">
            No matching pages.
          </p>
        )}
      </nav>
    </div>
  );
}
