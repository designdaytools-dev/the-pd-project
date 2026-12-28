"use client";

import { useState, type FormEvent } from "react";
import { Building2, Calendar, Check, Plus, Settings, Trash2 } from "lucide-react";
import { PageHeader } from "@/components/PageHeader";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Separator } from "@/components/ui/separator";
import { Switch } from "@/components/ui/switch";
import type { SchoolAdminSettingsResponse } from "../api/school-admin-api";
import { parseDomainList } from "../model/school-admin-helpers";

export interface SchoolSetupViewProps {
  settings: SchoolAdminSettingsResponse;
  isSavingSettings: boolean;
  isMutatingOrg: boolean;
  statusMessage: string | null;
  errorMessage: string | null;
  onSaveSettings: (payload: {
    timezone: string;
    allow_access_code_login: boolean;
    allowed_email_domains: string[];
  }) => void;
  onAddDivision: (name: string) => void;
  onDeleteDivision: (id: string) => void;
  onAddDepartment: (name: string) => void;
  onDeleteDepartment: (id: string) => void;
  onAddTerm: (payload: {
    name: string;
    start_date: string | null;
    end_date: string | null;
    is_current: boolean;
  }) => void;
  onSetCurrentTerm: (id: string) => void;
  onDeleteTerm: (id: string) => void;
}

export function SchoolSetupView({
  settings,
  isSavingSettings,
  isMutatingOrg,
  statusMessage,
  errorMessage,
  onSaveSettings,
  onAddDivision,
  onDeleteDivision,
  onAddDepartment,
  onDeleteDepartment,
  onAddTerm,
  onSetCurrentTerm,
  onDeleteTerm,
}: SchoolSetupViewProps) {
  const [timezone, setTimezone] = useState(settings.timezone);
  const [allowCodes, setAllowCodes] = useState(settings.allow_access_code_login);
  const [domainsText, setDomainsText] = useState(
    settings.allowed_email_domains.join(", "),
  );
  const [newDivision, setNewDivision] = useState("");
  const [newDepartment, setNewDepartment] = useState("");
  const [termName, setTermName] = useState("");
  const [termStart, setTermStart] = useState("");
  const [termEnd, setTermEnd] = useState("");

  function handleSettingsSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    onSaveSettings({
      timezone: timezone.trim(),
      allow_access_code_login: allowCodes,
      allowed_email_domains: parseDomainList(domainsText),
    });
  }

  function handleAddDivision(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!newDivision.trim()) return;
    onAddDivision(newDivision.trim());
    setNewDivision("");
  }

  function handleAddDepartment(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!newDepartment.trim()) return;
    onAddDepartment(newDepartment.trim());
    setNewDepartment("");
  }

  function handleAddTerm(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!termName.trim()) return;
    onAddTerm({
      name: termName.trim(),
      start_date: termStart || null,
      end_date: termEnd || null,
      is_current: settings.terms.length === 0,
    });
    setTermName("");
    setTermStart("");
    setTermEnd("");
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="School Setup & Organization"
        subtitle={`Configure login settings, divisions, departments, and academic terms for ${settings.name}.`}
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

      <form
        onSubmit={handleSettingsSubmit}
        className="space-y-4 rounded-xl border border-border bg-card p-5 shadow-xs"
      >
        <div className="flex items-center gap-2">
          <Settings className="h-4 w-4 text-primary" aria-hidden="true" />
          <h2 className="text-base font-medium text-foreground">
            General & Sign-In Settings
          </h2>
        </div>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <div className="space-y-1.5">
            <Label htmlFor="school-timezone">Timezone</Label>
            <Input
              id="school-timezone"
              value={timezone}
              onChange={(e) => setTimezone(e.target.value)}
              placeholder="America/Los_Angeles"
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
          <Button type="submit" disabled={isSavingSettings}>
            {isSavingSettings ? "Saving..." : "Save Settings"}
          </Button>
        </div>
      </form>

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        <div className="space-y-4 rounded-xl border border-border bg-card p-5 shadow-xs">
          <div className="flex items-center gap-2">
            <Building2 className="h-4 w-4 text-primary" aria-hidden="true" />
            <h2 className="text-base font-medium text-foreground">Divisions</h2>
          </div>

          <form onSubmit={handleAddDivision} className="flex gap-2">
            <Input
              value={newDivision}
              onChange={(e) => setNewDivision(e.target.value)}
              placeholder="Add division (e.g. Upper School)"
              aria-label="New division name"
              className="h-8"
            />
            <Button
              type="submit"
              size="sm"
              disabled={isMutatingOrg || !newDivision.trim()}
              className="h-8 gap-1"
            >
              <Plus className="h-3.5 w-3.5" aria-hidden="true" />
              Add
            </Button>
          </form>

          <div className="space-y-2">
            {settings.divisions.length > 0 ? (
              settings.divisions.map((div) => (
                <div
                  key={div.id}
                  className="flex items-center justify-between rounded-lg border border-border px-3 py-2 text-sm"
                >
                  <span>{div.name}</span>
                  <Button
                    type="button"
                    variant="ghost"
                    size="icon"
                    aria-label={`Delete ${div.name}`}
                    disabled={isMutatingOrg}
                    onClick={() => onDeleteDivision(div.id)}
                    className="h-7 w-7 text-muted-foreground hover:text-destructive"
                  >
                    <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                  </Button>
                </div>
              ))
            ) : (
              <p className="text-sm text-muted-foreground">
                No divisions configured yet.
              </p>
            )}
          </div>
        </div>

        <div className="space-y-4 rounded-xl border border-border bg-card p-5 shadow-xs">
          <div className="flex items-center gap-2">
            <Building2 className="h-4 w-4 text-chart-4" aria-hidden="true" />
            <h2 className="text-base font-medium text-foreground">
              Departments
            </h2>
          </div>

          <form onSubmit={handleAddDepartment} className="flex gap-2">
            <Input
              value={newDepartment}
              onChange={(e) => setNewDepartment(e.target.value)}
              placeholder="Add department (e.g. Mathematics)"
              aria-label="New department name"
              className="h-8"
            />
            <Button
              type="submit"
              size="sm"
              disabled={isMutatingOrg || !newDepartment.trim()}
              className="h-8 gap-1"
            >
              <Plus className="h-3.5 w-3.5" aria-hidden="true" />
              Add
            </Button>
          </form>

          <div className="space-y-2">
            {settings.departments.length > 0 ? (
              settings.departments.map((dept) => (
                <div
                  key={dept.id}
                  className="flex items-center justify-between rounded-lg border border-border px-3 py-2 text-sm"
                >
                  <span>{dept.name}</span>
                  <Button
                    type="button"
                    variant="ghost"
                    size="icon"
                    aria-label={`Delete ${dept.name}`}
                    disabled={isMutatingOrg}
                    onClick={() => onDeleteDepartment(dept.id)}
                    className="h-7 w-7 text-muted-foreground hover:text-destructive"
                  >
                    <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                  </Button>
                </div>
              ))
            ) : (
              <p className="text-sm text-muted-foreground">
                No departments configured yet.
              </p>
            )}
          </div>
        </div>
      </div>

      <div className="space-y-4 rounded-xl border border-border bg-card p-5 shadow-xs">
        <div className="flex items-center gap-2">
          <Calendar className="h-4 w-4 text-primary" aria-hidden="true" />
          <h2 className="text-base font-medium text-foreground">
            Academic Terms
          </h2>
        </div>

        <form
          onSubmit={handleAddTerm}
          className="grid grid-cols-1 gap-3 md:grid-cols-[1fr_160px_160px_auto]"
        >
          <Input
            value={termName}
            onChange={(e) => setTermName(e.target.value)}
            placeholder="Term name (e.g. Spring 2026)"
            aria-label="New academic term name"
            className="h-8"
          />
          <Input
            type="date"
            value={termStart}
            onChange={(e) => setTermStart(e.target.value)}
            aria-label="Term start date"
            className="h-8"
          />
          <Input
            type="date"
            value={termEnd}
            onChange={(e) => setTermEnd(e.target.value)}
            aria-label="Term end date"
            className="h-8"
          />
          <Button
            type="submit"
            size="sm"
            disabled={isMutatingOrg || !termName.trim()}
            className="h-8 gap-1"
          >
            <Plus className="h-3.5 w-3.5" aria-hidden="true" />
            Add Term
          </Button>
        </form>

        <Separator />

        <div className="space-y-2">
          {settings.terms.length > 0 ? (
            settings.terms.map((term) => (
              <div
                key={term.id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-border px-3.5 py-2.5 text-sm"
              >
                <div className="flex items-center gap-2.5">
                  <span className="font-medium text-foreground">
                    {term.name}
                  </span>
                  {term.is_current && (
                    <Badge
                      variant="secondary"
                      className="bg-success-subtle text-success hover:bg-success-subtle"
                    >
                      Current Term
                    </Badge>
                  )}
                  {(term.start_date || term.end_date) && (
                    <span className="text-xs text-muted-foreground">
                      {term.start_date ?? "—"} → {term.end_date ?? "—"}
                    </span>
                  )}
                </div>

                <div className="flex items-center gap-1.5">
                  {!term.is_current && (
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      disabled={isMutatingOrg}
                      onClick={() => onSetCurrentTerm(term.id)}
                      className="h-7 gap-1 text-xs"
                    >
                      <Check className="h-3 w-3" aria-hidden="true" />
                      Set Current
                    </Button>
                  )}
                  <Button
                    type="button"
                    variant="ghost"
                    size="icon"
                    aria-label={`Delete ${term.name}`}
                    disabled={isMutatingOrg}
                    onClick={() => onDeleteTerm(term.id)}
                    className="h-7 w-7 text-muted-foreground hover:text-destructive"
                  >
                    <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                  </Button>
                </div>
              </div>
            ))
          ) : (
            <p className="text-sm text-muted-foreground">
              No academic terms configured yet.
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
