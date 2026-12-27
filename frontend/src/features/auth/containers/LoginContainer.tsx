"use client";

import { useState, type FormEvent } from "react";
import { LoginCard } from "../components/LoginCard";
import { useCurrentSchool } from "../hooks/use-current-school";

export function LoginContainer() {
  const { school, isLoading, errorKind, refetch } = useCurrentSchool();
  const [accessCode, setAccessCode] = useState("");
  const [notice, setNotice] = useState<string | null>(null);

  function handleSsoClick() {
    // shortcut: backend SSO endpoint lands in the next PR; replace with redirect to /api/v1/auth/sso/start.
    setNotice("School SSO sign-in will be connected once backend auth is live.");
  }

  function handleAccessCodeSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!accessCode.trim()) return;
    // shortcut: backend access-code verification lands in the next PR; replace with POST /api/v1/auth/access-code.
    setNotice(
      "Access code sign-in will be connected once backend auth is live.",
    );
  }

  return (
    <LoginCard
      school={school}
      isLoading={isLoading}
      errorKind={errorKind}
      accessCode={accessCode}
      notice={notice}
      onAccessCodeChange={(value) => {
        setAccessCode(value);
        if (notice) setNotice(null);
      }}
      onSsoClick={handleSsoClick}
      onAccessCodeSubmit={handleAccessCodeSubmit}
      onRetry={refetch}
    />
  );
}
