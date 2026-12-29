import type { FormEvent } from "react";
import Image from "next/image";
import { AlertCircle, Building2, KeyRound, RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Separator } from "@/components/ui/separator";
import { Skeleton } from "@/components/ui/skeleton";
import type { SchoolPortal } from "../api/school-portal-api";
import {
  getSchoolInitials,
  getSsoProviderLabel,
  type PortalErrorKind,
} from "../model/login-config";

export interface LoginCardProps {
  school: SchoolPortal | null;
  isLoading: boolean;
  errorKind: PortalErrorKind | null;
  accessCode: string;
  isSubmitting?: boolean;
  errorMessage?: string | null;
  notice: string | null;
  onAccessCodeChange: (value: string) => void;
  onSsoClick: () => void;
  onAccessCodeSubmit: (event: FormEvent<HTMLFormElement>) => void;
  onRetry: () => void;
}

function GoogleMark() {
  return (
    <svg className="h-5 w-5 shrink-0" viewBox="0 0 24 24" aria-hidden="true">
      <path
        fill="var(--brand-google-blue)"
        d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92a5.06 5.06 0 0 1-2.2 3.32v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.1z"
      />
      <path
        fill="var(--brand-google-green)"
        d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"
      />
      <path
        fill="var(--brand-google-yellow)"
        d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z"
      />
      <path
        fill="var(--brand-google-red)"
        d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z"
      />
    </svg>
  );
}

function MicrosoftMark() {
  return (
    <svg className="h-4 w-4 shrink-0" viewBox="0 0 21 21" aria-hidden="true">
      <rect x="1" y="1" width="9" height="9" fill="currentColor" opacity="0.9" />
      <rect x="11" y="1" width="9" height="9" fill="currentColor" opacity="0.7" />
      <rect x="1" y="11" width="9" height="9" fill="currentColor" opacity="0.7" />
      <rect x="11" y="11" width="9" height="9" fill="currentColor" opacity="0.5" />
    </svg>
  );
}

export function LoginCard({
  school,
  isLoading,
  errorKind,
  accessCode,
  isSubmitting = false,
  errorMessage = null,
  notice,
  onAccessCodeChange,
  onSsoClick,
  onAccessCodeSubmit,
  onRetry,
}: LoginCardProps) {
  if (isLoading) {
    return (
      <Card className="w-full max-w-md border-border py-8 shadow-xs">
        <CardHeader className="flex flex-col items-center space-y-4 text-center">
          <Skeleton className="h-14 w-14 rounded-lg" />
          <div className="w-full space-y-2">
            <Skeleton className="mx-auto h-6 w-48" />
            <Skeleton className="mx-auto h-4 w-64" />
          </div>
        </CardHeader>
        <CardContent className="space-y-4">
          <Skeleton className="h-11 w-full rounded-md" />
          <Skeleton className="h-11 w-full rounded-md" />
        </CardContent>
      </Card>
    );
  }

  if (errorKind === "school_not_found") {
    return (
      <Card className="w-full max-w-md border-border py-8 shadow-xs">
        <CardHeader className="flex flex-col items-center space-y-3 text-center">
          <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-accent text-primary">
            <Building2 className="h-6 w-6" aria-hidden="true" />
          </div>
          <CardTitle className="text-xl font-semibold text-foreground">
            School portal not found
          </CardTitle>
          <CardDescription className="text-sm text-muted-foreground">
            This web address is not connected to an active school portal. Check
            your school&apos;s sign-in link or contact your administrator.
          </CardDescription>
        </CardHeader>
        <CardFooter className="justify-center pt-2">
          <Button type="button" variant="outline" onClick={onRetry}>
            <RefreshCw className="mr-2 h-4 w-4" aria-hidden="true" />
            Check again
          </Button>
        </CardFooter>
      </Card>
    );
  }

  if (errorKind === "unavailable" || !school) {
    return (
      <Card className="w-full max-w-md border-border py-8 shadow-xs">
        <CardHeader className="flex flex-col items-center space-y-3 text-center">
          <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-destructive/10 text-destructive">
            <AlertCircle className="h-6 w-6" aria-hidden="true" />
          </div>
          <CardTitle className="text-xl font-semibold text-foreground">
            Unable to load school portal
          </CardTitle>
          <CardDescription className="text-sm text-muted-foreground">
            We couldn&apos;t connect to your school&apos;s sign-in service.
            Please try again in a moment.
          </CardDescription>
        </CardHeader>
        <CardFooter className="justify-center pt-2">
          <Button type="button" onClick={onRetry}>
            <RefreshCw className="mr-2 h-4 w-4" aria-hidden="true" />
            Try again
          </Button>
        </CardFooter>
      </Card>
    );
  }

  const ssoLabel = getSsoProviderLabel(school.sso_provider);
  const provider = school.sso_provider.toLowerCase();
  const initials = getSchoolInitials(school.name);
  const hasLoginMethod = Boolean(ssoLabel) || school.allow_access_code_login;
  const isSuspended = school.billing_status === "SUSPENDED";

  return (
    <Card className="w-full max-w-md gap-0 overflow-hidden border-border py-0 shadow-sm">
      <div className="h-1.5 w-full bg-primary" aria-hidden="true" />

      <CardHeader className="flex flex-col items-center gap-3 px-8 pt-8 pb-6 text-center">
        {school.logo_url ? (
          <div className="mx-auto flex h-14 w-full items-center justify-center">
            <Image
              src={school.logo_url}
              alt={`${school.name} logo`}
              width={192}
              height={56}
              unoptimized
              className="max-h-14 w-auto object-contain"
            />
          </div>
        ) : (
          <div
            className="mx-auto flex h-12 w-12 items-center justify-center rounded-lg bg-primary text-base font-semibold text-primary-foreground"
            aria-hidden="true"
          >
            {initials}
          </div>
        )}
        <div className="space-y-1">
          <CardTitle className="text-2xl font-semibold tracking-tight text-foreground">
            {school.name}
          </CardTitle>
          <CardDescription className="text-sm text-muted-foreground">
            Sign in to your professional development portal
          </CardDescription>
        </div>
      </CardHeader>

      <CardContent className="space-y-5 px-8 pb-7">
        {isSuspended ? (
          <div
            role="alert"
            className="space-y-1.5 rounded-lg border border-border bg-secondary/50 p-4 text-center"
          >
            <p className="text-sm font-semibold text-foreground">
              Account Temporarily Suspended
            </p>
            <p className="text-xs leading-relaxed text-muted-foreground">
              Portal access for {school.name} is temporarily paused. Please
              contact your school administrator or platform billing support.
            </p>
          </div>
        ) : (
          <>
            {ssoLabel ? (
              <Button
                type="button"
                variant="outline"
                size="lg"
                className="h-11 w-full gap-3 border-input bg-card font-medium text-foreground shadow-2xs hover:bg-secondary"
                onClick={onSsoClick}
              >
                {provider === "google" ? <GoogleMark /> : <MicrosoftMark />}
                <span>{ssoLabel}</span>
              </Button>
            ) : null}

            {ssoLabel && school.allow_access_code_login ? (
              <div className="relative flex items-center gap-3">
                <Separator className="flex-1" />
                <span className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
                  or use access code
                </span>
                <Separator className="flex-1" />
              </div>
            ) : null}

            {school.allow_access_code_login ? (
              <form onSubmit={onAccessCodeSubmit} className="space-y-3">
                <div className="space-y-1.5">
                  <Label
                    htmlFor="access-code"
                    className="text-sm text-foreground"
                  >
                    School access code
                  </Label>
                  <Input
                    id="access-code"
                    name="accessCode"
                    type="text"
                    autoComplete="one-time-code"
                    placeholder="Enter your access code"
                    value={accessCode}
                    onChange={(event) => onAccessCodeChange(event.target.value)}
                    className="h-11"
                  />
                </div>
                <Button
                  type="submit"
                  size="lg"
                  className="h-11 w-full"
                  disabled={isSubmitting || accessCode.trim().length === 0}
                >
                  <KeyRound className="mr-2 h-4 w-4" aria-hidden="true" />
                  {isSubmitting ? "Signing in..." : "Sign in with access code"}
                </Button>
              </form>
            ) : null}

            {!hasLoginMethod ? (
              <p className="rounded-md bg-secondary p-3 text-center text-sm text-muted-foreground">
                Sign-in is not currently enabled for this school. Please contact
                your administrator.
              </p>
            ) : null}
          </>
        )}

        {errorMessage ? (
          <p
            role="alert"
            className="rounded-md border border-destructive/30 bg-destructive/10 px-3 py-2.5 text-center text-sm text-destructive"
          >
            {errorMessage}
          </p>
        ) : null}

        {notice ? (
          <p
            role="status"
            aria-live="polite"
            className="rounded-md border border-border bg-accent px-3 py-2.5 text-center text-sm text-foreground"
          >
            {notice}
          </p>
        ) : null}
      </CardContent>

      <CardFooter className="justify-center border-t border-border bg-secondary/60 py-4">
        <p className="text-xs text-muted-foreground">
          Powered by The PD Project
        </p>
      </CardFooter>
    </Card>
  );
}
