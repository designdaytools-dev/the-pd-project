"use client";

import { useMemo, useState } from "react";
import type { ColumnDef } from "@tanstack/react-table";
import {
  Check,
  Copy,
  Download,
  KeyRound,
  ShieldOff,
  Sparkles,
} from "lucide-react";
import { DataTable } from "@/components/data-table/DataTable";
import { PageHeader } from "@/components/PageHeader";
import {
  SearchableCombobox,
  type ComboboxOption,
} from "@/components/SearchableCombobox";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import type {
  AccessCodeItem,
  GeneratedAccessCodeItem,
} from "../api/school-admin-api";

export interface StaffOption {
  id: string;
  full_name: string;
  email: string;
}

export interface AccessCodesViewProps {
  codes: AccessCodeItem[];
  staffOptions: StaffOption[];
  generatedCodes: GeneratedAccessCodeItem[];
  selectedMemberId: string;
  ttlHours: string;
  isGenerating: boolean;
  isRevoking: boolean;
  errorMessage: string | null;
  onSelectMember: (id: string) => void;
  onSelectTtl: (hours: string) => void;
  onGenerate: () => void;
  onRevoke: (codeId: string) => void;
  onDownloadCsv: () => void;
  onClearGenerated: () => void;
}

export function AccessCodesView({
  codes,
  staffOptions,
  generatedCodes,
  selectedMemberId,
  ttlHours,
  isGenerating,
  isRevoking,
  errorMessage,
  onSelectMember,
  onSelectTtl,
  onGenerate,
  onRevoke,
  onDownloadCsv,
  onClearGenerated,
}: AccessCodesViewProps) {
  const [copiedId, setCopiedId] = useState<string | null>(null);

  function handleCopy(id: string, code: string) {
    void navigator.clipboard?.writeText(code);
    setCopiedId(id);
  }

  const recipientOptions = useMemo<ComboboxOption[]>(
    () => [
      { value: "all", label: "All active staff", description: "Generate a code for every active member" },
      ...staffOptions.map((member) => ({
        value: member.id,
        label: member.full_name || member.email,
        description: member.full_name ? member.email : undefined,
      })),
    ],
    [staffOptions],
  );

  const columns = useMemo<ColumnDef<AccessCodeItem>[]>(
    () => [
      {
        id: "staff",
        accessorFn: (row) => `${row.member_name} ${row.member_email}`,
        header: "Staff Member",
        cell: ({ row }) => (
          <div>
            <p className="font-normal text-foreground">
              {row.original.member_name || row.original.member_email}
            </p>
            {row.original.member_name && (
              <p className="text-xs text-muted-foreground">
                {row.original.member_email}
              </p>
            )}
          </div>
        ),
      },
      {
        accessorKey: "code_prefix",
        header: "Prefix",
        cell: ({ row }) => (
          <code className="rounded bg-secondary px-1.5 py-0.5 text-xs text-foreground">
            {row.original.code_prefix}-****
          </code>
        ),
      },
      {
        accessorKey: "status",
        header: "Status",
        cell: ({ row }) => {
          const status = row.original.status;
          const cls =
            status === "active"
              ? "bg-success-subtle text-success hover:bg-success-subtle"
              : status === "used"
                ? "bg-primary/10 text-primary hover:bg-primary/10"
                : "bg-muted text-muted-foreground";
          return (
            <Badge variant="secondary" className={`capitalize ${cls}`}>
              {status}
            </Badge>
          );
        },
      },
      {
        accessorKey: "expires_at",
        header: "Expires",
        cell: ({ row }) =>
          new Date(row.original.expires_at).toLocaleString(undefined, {
            dateStyle: "medium",
            timeStyle: "short",
          }),
      },
      {
        id: "actions",
        header: "",
        cell: ({ row }) =>
          row.original.status === "active" ? (
            <div className="flex justify-end">
              <Button
                type="button"
                variant="ghost"
                size="sm"
                disabled={isRevoking}
                onClick={() => onRevoke(row.original.id)}
                className="h-7 gap-1 px-2 text-xs text-destructive hover:text-destructive"
              >
                <ShieldOff className="h-3.5 w-3.5" aria-hidden="true" />
                Revoke
              </Button>
            </div>
          ) : null,
      },
    ],
    [isRevoking, onRevoke],
  );

  return (
    <div className="space-y-6">
      <PageHeader
        title="Backup Access Codes"
        subtitle="Generate single-use sign-in codes for staff when school SSO is unavailable. Raw codes are shown once."
      />

      {errorMessage && (
        <div
          role="alert"
          className="rounded-xl border border-destructive/30 bg-destructive/10 p-4 text-sm text-destructive"
        >
          {errorMessage}
        </div>
      )}

      <div className="rounded-xl border border-border bg-card p-5 shadow-xs">
        <div className="flex flex-wrap items-end gap-4">
          <div className="min-w-[260px] flex-1 space-y-1.5">
            <Label htmlFor="code-member-select">Recipient</Label>
            <SearchableCombobox
              id="code-member-select"
              options={recipientOptions}
              value={selectedMemberId}
              onValueChange={onSelectMember}
              placeholder="All active staff"
              searchPlaceholder="Search staff by name or email..."
              emptyText="No staff member found."
            />
          </div>

          <div className="w-40 space-y-1.5">
            <Label htmlFor="code-ttl-select">Valid for</Label>
            <Select value={ttlHours} onValueChange={onSelectTtl}>
              <SelectTrigger id="code-ttl-select">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="24">24 hours</SelectItem>
                <SelectItem value="72">3 days</SelectItem>
                <SelectItem value="168">7 days</SelectItem>
              </SelectContent>
            </Select>
          </div>

          <Button
            type="button"
            disabled={isGenerating}
            onClick={onGenerate}
            className="gap-2 bg-primary text-primary-foreground hover:bg-primary/90"
          >
            <Sparkles className="h-4 w-4" aria-hidden="true" />
            {isGenerating ? "Generating..." : "Generate Codes"}
          </Button>
        </div>
      </div>

      {generatedCodes.length > 0 && (
        <div className="space-y-4 rounded-xl border border-border bg-accent p-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2.5">
              <KeyRound className="h-5 w-5 text-primary" aria-hidden="true" />
              <div>
                <h2 className="text-base font-medium text-foreground">
                  {generatedCodes.length} code(s) generated — copy or download
                  now
                </h2>
                <p className="text-xs text-muted-foreground">
                  For security, raw codes are hashed and cannot be viewed again
                  after you leave this screen.
                </p>
              </div>
            </div>
            <div className="flex items-center gap-2">
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={onDownloadCsv}
                className="gap-1.5 bg-card"
              >
                <Download className="h-3.5 w-3.5" aria-hidden="true" />
                Download CSV
              </Button>
              <Button
                type="button"
                variant="ghost"
                size="sm"
                onClick={onClearGenerated}
              >
                Dismiss
              </Button>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-3">
            {generatedCodes.map((item) => (
              <div
                key={item.id}
                className="flex items-center justify-between gap-2 rounded-lg border border-border bg-card px-3 py-2"
              >
                <div className="min-w-0">
                  <p className="truncate text-sm font-medium text-foreground">
                    {item.member_name || item.member_email}
                  </p>
                  <code className="text-xs font-semibold tracking-wider text-primary">
                    {item.code}
                  </code>
                </div>
                <Button
                  type="button"
                  variant="ghost"
                  size="icon"
                  aria-label={`Copy code for ${item.member_email}`}
                  onClick={() => handleCopy(item.id, item.code)}
                  className="h-7 w-7 shrink-0"
                >
                  {copiedId === item.id ? (
                    <Check className="h-3.5 w-3.5 text-success" aria-hidden="true" />
                  ) : (
                    <Copy className="h-3.5 w-3.5" aria-hidden="true" />
                  )}
                </Button>
              </div>
            ))}
          </div>
        </div>
      )}

      <DataTable
        title="Recent access codes"
        columns={columns}
        data={codes}
        searchPlaceholder="Search by staff..."
        emptyMessage="No backup access codes generated yet."
      />
    </div>
  );
}
