import { LogOut, ShieldCheck } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import type { AuthSession } from "../api/auth-api";

export interface DashboardShellProps {
  session: AuthSession | null;
  isLoading: boolean;
  isLoggingOut: boolean;
  onLogout: () => void;
}

export function DashboardShell({
  session,
  isLoading,
  isLoggingOut,
  onLogout,
}: DashboardShellProps) {
  if (isLoading || !session) {
    return (
      <Card className="w-full max-w-lg border-border py-8 shadow-xs">
        <CardHeader className="space-y-3">
          <Skeleton className="h-6 w-48" />
          <Skeleton className="h-4 w-64" />
        </CardHeader>
        <CardContent className="space-y-3">
          <Skeleton className="h-10 w-full" />
          <Skeleton className="h-10 w-32" />
        </CardContent>
      </Card>
    );
  }

  return (
    <Card className="w-full max-w-lg border-border shadow-sm">
      <CardHeader className="space-y-1">
        <div className="flex items-center gap-2 text-primary">
          <ShieldCheck className="h-5 w-5" aria-hidden="true" />
          <span className="text-xs font-medium uppercase tracking-wider">
            {session.school.name}
          </span>
        </div>
        <CardTitle className="text-2xl font-semibold text-foreground">
          Welcome, {session.member.full_name || session.member.email}
        </CardTitle>
        <CardDescription className="text-sm text-muted-foreground">
          Signed in as {session.member.email} · {session.member.role_name} (
          {session.member.data_scope} scope)
        </CardDescription>
      </CardHeader>
      <CardContent className="text-sm text-muted-foreground">
        Your session is active and scoped to {session.school.name}. Insights and
        professional development modules will appear here as they are enabled.
      </CardContent>
      <CardFooter className="justify-end border-t border-border pt-4">
        <Button
          type="button"
          variant="outline"
          onClick={onLogout}
          disabled={isLoggingOut}
        >
          <LogOut className="mr-2 h-4 w-4" aria-hidden="true" />
          {isLoggingOut ? "Signing out..." : "Sign out"}
        </Button>
      </CardFooter>
    </Card>
  );
}
