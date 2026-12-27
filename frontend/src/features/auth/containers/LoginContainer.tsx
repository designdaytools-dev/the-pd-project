"use client";

import { useEffect, useState, type FormEvent } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { AuthApiError, GOOGLE_SSO_START_PATH } from "../api/auth-api";
import { LoginCard } from "../components/LoginCard";
import { useAccessCodeLogin, useAuthSession } from "../hooks/use-auth";
import { useCurrentSchool } from "../hooks/use-current-school";
import { getAuthErrorMessage } from "../model/login-config";

export function LoginContainer() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { school, isLoading, errorKind, refetch } = useCurrentSchool();
  const { data: session } = useAuthSession();
  const accessCodeMutation = useAccessCodeLogin();
  const [accessCode, setAccessCode] = useState("");
  const [notice, setNotice] = useState<string | null>(null);
  const [formError, setFormError] = useState<string | null>(null);

  const callbackError = getAuthErrorMessage(searchParams.get("error"));

  useEffect(() => {
    if (session) {
      router.replace("/dashboard");
    }
  }, [session, router]);

  function handleSsoClick() {
    setFormError(null);
    setNotice(null);
    if (school?.sso_provider.toLowerCase() === "google") {
      window.location.assign(GOOGLE_SSO_START_PATH);
      return;
    }
    setNotice("This SSO provider is not yet available. Use an access code.");
  }

  function handleAccessCodeSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmed = accessCode.trim();
    if (!trimmed || accessCodeMutation.isPending) return;
    setFormError(null);
    setNotice(null);
    accessCodeMutation.mutate(trimmed, {
      onSuccess: () => {
        router.replace("/dashboard");
      },
      onError: (error) => {
        if (error instanceof AuthApiError) {
          setFormError(getAuthErrorMessage(error.code) ?? error.message);
          return;
        }
        setFormError("Unable to verify access code. Please try again.");
      },
    });
  }

  return (
    <LoginCard
      school={school}
      isLoading={isLoading}
      errorKind={errorKind}
      accessCode={accessCode}
      isSubmitting={accessCodeMutation.isPending}
      errorMessage={formError ?? callbackError}
      notice={notice}
      onAccessCodeChange={(value) => {
        setAccessCode(value);
        if (formError) setFormError(null);
        if (notice) setNotice(null);
      }}
      onSsoClick={handleSsoClick}
      onAccessCodeSubmit={handleAccessCodeSubmit}
      onRetry={refetch}
    />
  );
}
