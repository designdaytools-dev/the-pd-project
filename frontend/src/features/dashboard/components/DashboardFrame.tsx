import type { ReactNode } from "react";
import Image from "next/image";
import Link from "next/link";
import {
  Bell,
  ChevronsRight,
  Database,
  Eye,
  Home,
  Inbox,
  LogOut,
  Settings,
  Shield,
  Target,
} from "lucide-react";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Separator } from "@/components/ui/separator";
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import { cn } from "@/lib/utils";
import type {
  DashboardNavId,
  DashboardNavItem,
  SidebarSectionGroup,
} from "../types";
import { SidebarSecondaryPanel } from "./SidebarSecondaryPanel";

export interface DashboardFrameProps {
  schoolName: string;
  schoolLogoUrl: string | null;
  schoolInitials: string;
  userName: string;
  userEmail: string;
  userInitials: string;
  roleName: string;
  dataScopeLabel: string;
  navItems: DashboardNavItem[];
  activeNavId: DashboardNavId;
  sidebarHeading: string;
  sidebarGroups: SidebarSectionGroup[];
  activeSubItemId: string;
  sidebarSearch: string;
  isRailExpanded: boolean;
  isLoggingOut: boolean;
  onSelectNav: (id: DashboardNavId) => void;
  onSelectSubItem: (id: string) => void;
  onSidebarSearchChange: (value: string) => void;
  onToggleRail: () => void;
  onLogout: () => void;
  topBanner?: ReactNode;
  children: ReactNode;
}

function NavIcon({ id }: { id: DashboardNavId }) {
  switch (id) {
    case "home":
      return <Home className="h-[18px] w-[18px] shrink-0" aria-hidden="true" />;
    case "insights":
      return <Eye className="h-[18px] w-[18px] shrink-0" aria-hidden="true" />;
    case "goals":
      return <Target className="h-[18px] w-[18px] shrink-0" aria-hidden="true" />;
    case "import":
      return (
        <Database className="h-[18px] w-[18px] shrink-0" aria-hidden="true" />
      );
    case "admin":
      return (
        <Shield className="h-[18px] w-[18px] shrink-0" aria-hidden="true" />
      );
    case "settings":
      return (
        <Settings className="h-[18px] w-[18px] shrink-0" aria-hidden="true" />
      );
  }
}

export function DashboardFrame({
  schoolName,
  schoolLogoUrl,
  schoolInitials,
  userName,
  userEmail,
  userInitials,
  roleName,
  dataScopeLabel,
  navItems,
  activeNavId,
  sidebarHeading,
  sidebarGroups,
  activeSubItemId,
  sidebarSearch,
  isRailExpanded,
  isLoggingOut,
  onSelectNav,
  onSelectSubItem,
  onSidebarSearchChange,
  onToggleRail,
  onLogout,
  topBanner,
  children,
}: DashboardFrameProps) {
  return (
    <TooltipProvider delayDuration={150}>
      <div className="flex h-screen w-full overflow-hidden bg-background">
        <aside
          aria-label="Primary navigation"
          className="flex h-full w-[60px] shrink-0 flex-col bg-primary px-3 py-5 text-primary-foreground"
        >
          <nav className="flex flex-col gap-2">
            {!isRailExpanded && (
              <Tooltip>
                <TooltipTrigger asChild>
                  <Button
                    type="button"
                    variant="ghost"
                    size="icon"
                    onClick={onToggleRail}
                    aria-label="Expand sidebar"
                    className="h-9 w-9 justify-center rounded-md text-primary-foreground hover:bg-primary-foreground/15 hover:text-primary-foreground"
                  >
                    <ChevronsRight
                      className="h-[18px] w-[18px] shrink-0"
                      aria-hidden="true"
                    />
                  </Button>
                </TooltipTrigger>
                <TooltipContent side="right">Expand sidebar</TooltipContent>
              </Tooltip>
            )}

            {navItems.map((item) => {
              const isActive = item.id === activeNavId;
              return (
                <Tooltip key={item.id}>
                  <TooltipTrigger asChild>
                    <Button
                      type="button"
                      variant="ghost"
                      size="icon"
                      onClick={() => onSelectNav(item.id)}
                      aria-label={item.label}
                      aria-current={isActive ? "page" : undefined}
                      className={cn(
                        "h-9 w-9 justify-center rounded-md",
                        isActive
                          ? "bg-card text-primary hover:bg-card hover:text-primary"
                          : "text-primary-foreground hover:bg-primary-foreground/15 hover:text-primary-foreground",
                      )}
                    >
                      <NavIcon id={item.id} />
                    </Button>
                  </TooltipTrigger>
                  <TooltipContent side="right">{item.label}</TooltipContent>
                </Tooltip>
              );
            })}
          </nav>
        </aside>

        {isRailExpanded && (
          <SidebarSecondaryPanel
            heading={sidebarHeading}
            groups={sidebarGroups}
            activeSubItemId={activeSubItemId}
            searchQuery={sidebarSearch}
            onSearchChange={onSidebarSearchChange}
            onSelectSubItem={onSelectSubItem}
            onCollapse={onToggleRail}
          />
        )}

        <div className="flex min-w-0 flex-1 flex-col overflow-hidden bg-card">
          <header className="flex h-[54px] shrink-0 items-center justify-between border-b border-border bg-card px-5">
            <Link
              href="/dashboard"
              className="flex items-center gap-2.5 focus-visible:outline-2 focus-visible:outline-ring"
            >
              {schoolLogoUrl ? (
                <Image
                  src={schoolLogoUrl}
                  alt={`${schoolName} logo`}
                  width={112}
                  height={32}
                  unoptimized
                  className="max-h-8 w-auto object-contain"
                />
              ) : (
                <div className="flex items-center gap-2">
                  <span className="flex h-8 w-8 items-center justify-center rounded-md bg-primary text-xs font-semibold text-primary-foreground">
                    {schoolInitials}
                  </span>
                  <span className="text-sm font-semibold text-foreground">
                    {schoolName}
                  </span>
                </div>
              )}
            </Link>

            <div className="flex items-center gap-3">
              <div className="flex items-center gap-1.5">
                <Button
                  type="button"
                  variant="ghost"
                  size="icon"
                  aria-label="Notifications"
                  className="h-9 w-9 rounded-md text-muted-foreground hover:text-foreground"
                >
                  <Bell className="h-[18px] w-[18px]" aria-hidden="true" />
                </Button>
                <Separator orientation="vertical" className="h-7" />
                <Button
                  type="button"
                  variant="ghost"
                  size="icon"
                  aria-label="Inbox"
                  className="h-9 w-9 rounded-md text-muted-foreground hover:text-foreground"
                >
                  <Inbox className="h-[18px] w-[18px]" aria-hidden="true" />
                </Button>
              </div>

              <DropdownMenu>
                <DropdownMenuTrigger asChild>
                  <Button
                    type="button"
                    variant="ghost"
                    aria-label="Open account menu"
                    className="h-8 w-8 rounded-full p-0"
                  >
                    <Avatar className="h-8 w-8">
                      <AvatarFallback className="bg-primary/10 text-xs font-medium text-primary">
                        {userInitials}
                      </AvatarFallback>
                    </Avatar>
                  </Button>
                </DropdownMenuTrigger>
                <DropdownMenuContent align="end" className="w-64">
                  <DropdownMenuLabel className="space-y-1 font-normal">
                    <p className="truncate text-sm font-medium text-foreground">
                      {userName}
                    </p>
                    <p className="truncate text-xs text-muted-foreground">
                      {userEmail}
                    </p>
                    <div className="flex flex-wrap items-center gap-1.5 pt-1">
                      <Badge variant="secondary" className="text-xs font-normal">
                        {roleName}
                      </Badge>
                      <Badge variant="outline" className="text-xs font-normal">
                        {dataScopeLabel}
                      </Badge>
                    </div>
                  </DropdownMenuLabel>
                  <DropdownMenuSeparator />
                  <DropdownMenuItem
                    disabled={isLoggingOut}
                    onSelect={() => {
                      onLogout();
                    }}
                    className="cursor-pointer text-destructive focus:text-destructive"
                  >
                    <LogOut className="mr-2 h-4 w-4" aria-hidden="true" />
                    {isLoggingOut ? "Signing out..." : "Sign out"}
                  </DropdownMenuItem>
                </DropdownMenuContent>
              </DropdownMenu>
            </div>
          </header>

          {topBanner}

          <div className="flex-1 overflow-y-auto">
            <main className="mx-auto w-full max-w-[1440px] px-5 py-5">
              {children}
            </main>
          </div>
        </div>
      </div>
    </TooltipProvider>
  );
}
