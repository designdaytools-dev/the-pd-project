"use client";

import { useState, type FormEvent } from "react";
import { Settings } from "lucide-react";
import { PageHeader } from "@/components/PageHeader";
import {
  SearchableCombobox,
  type ComboboxOption,
} from "@/components/SearchableCombobox";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
import type { SchoolAdminSettingsResponse } from "../api/school-admin-api";
import { parseDomainList } from "../model/school-admin-helpers";

export interface SchoolSettingsViewProps {
  settings: SchoolAdminSettingsResponse;
  timezoneOptions: ComboboxOption[];
  isSaving: boolean;
  statusMessage: string | null;
  errorMessage: string | null;
  onSave: (payload: {
    timezone: string;
    allow_access_code_login: boolean;
    allowed_email_domains: string[];
  }) => void;
}

export function SchoolSettingsView({
  settings,
  timezoneOptions,
  isSaving,
  statusMessage,
  errorMessage,
  onSave,
}: SchoolSettingsViewProps) {
  const [timezone, setTimezone] = useState(settings.timezone);
  const [allowCodes, setAllowCodes] = useState(
    settings.allow_access_code_login,
  );
  const [domainsText, setDomainsText] = useState(
    settings.allowed_email_domains.join(", "),
  );

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    onSave({
      timezone: timezone.trim(),
      allow_access_code_login: allowCodes,
      allowed_email_domains: parseDomainList(domainsText),
    });
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="General Settings"
        subtitle={`Manage school identity, timezone, and sign-in policy for ${settings.name}.`}
      />

      {errorMessage && (
        <div
          role="alert"
          className="rounded-xl border border-destructive/30 bg-destructive/10 p-4 text-sm text-destructive"
        >
          {errorMessage}
        </div>
      )}

      {statusMessage && (
        <div className="rounded-xl border border-border bg-success-subtle p-4 text-sm text-success">
          {statusMessage}
        </div>
      )}

      <div className="rounded-xl border border-border bg-card p-5 shadow-xs">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div>
            <p className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
              School Name
            </p>
            <p className="mt-1 text-sm font-medium text-foreground">
              {settings.name}
            </p>
          </div>
          <div>
            <p className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
              Subdomain Slug
            </p>
            <p className="mt-1 font-mono text-sm text-foreground">
              {settings.slug}
            </p>
          </div>
          <div>
            <p className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
              SSO Provider
            </p>
            <div className="mt-1">
              <Badge variant="secondary" className="capitalize">
                {settings.sso_provider}
              </Badge>
            </div>
          </div>
        </div>
      </div>

      <form
        onSubmit={handleSubmit}
        className="space-y-4 rounded-xl border border-border bg-card p-5 shadow-xs"
      >
        <div className="flex items-center gap-2">
          <Settings className="h-4 w-4 text-primary" aria-hidden="true" />
          <h2 className="text-base font-medium text-foreground">
            Regional & Sign-In Policy
          </h2>
        </div>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <div className="space-y-1.5">
            <Label htmlFor="school-timezone">Timezone</Label>
            <SearchableCombobox
              id="school-timezone"
              options={timezoneOptions}
              value={timezone}
              onValueChange={setTimezone}
              placeholder="Select a timezone..."
              searchPlaceholder="Search city, region, or UTC offset..."
              emptyText="No matching timezones."
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="school-domains">
              Allowed SSO Email Domains (comma-separated)
            </Label>
            <Input
              id="school-domains"
              value={domainsText}
              onChange={(e) => setDomainsText(e.target.value)}
              placeholder="school.edu, staff.school.edu"
            />
          </div>
        </div>

        <div className="flex items-center justify-between rounded-lg border border-border px-3.5 py-2.5">
          <div>
            <Label htmlFor="school-allow-codes" className="text-sm font-medium">
              Allow Backup Access Code Login
            </Label>
            <p className="text-xs text-muted-foreground">
              Permits staff to sign in with single-use backup codes when SSO is
              unavailable.
            </p>
          </div>
          <Switch
            id="school-allow-codes"
            checked={allowCodes}
            onCheckedChange={setAllowCodes}
          />
        </div>

        <div className="flex justify-end">
          <Button type="submit" disabled={isSaving || !timezone.trim()}>
            {isSaving ? "Saving..." : "Save Settings"}
          </Button>
        </div>
      </form>
    </div>
  );
}
