"use client";

import { useState } from "react";
import { AlertCircle, RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { useRosterOptions } from "@/features/roster";
import type { GeneratedAccessCodeItem } from "../api/school-admin-api";
import { AccessCodesView } from "../components/AccessCodesView";
import {
  useAccessCodes,
  useGenerateAccessCodes,
  useRevokeAccessCode,
} from "../hooks/use-school-admin";
import { formatAccessCodesCsv } from "../model/school-admin-helpers";

export function AccessCodesContainer() {
  const codesQuery = useAccessCodes();
  const optionsQuery = useRosterOptions(true);
  const generateMutation = useGenerateAccessCodes();
  const revokeMutation = useRevokeAccessCode();

  const [selectedMemberId, setSelectedMemberId] = useState("all");
  const [ttlHours, setTtlHours] = useState("24");
  const [generatedCodes, setGeneratedCodes] = useState<
    GeneratedAccessCodeItem[]
  >([]);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  if (codesQuery.isLoading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-12 w-72" />
        <Skeleton className="h-24 rounded-xl" />
        <Skeleton className="h-80 rounded-xl" />
      </div>
    );
  }

  if (codesQuery.isError || !codesQuery.data) {
    return (
      <div className="rounded-xl border border-border bg-card p-8 text-center">
        <AlertCircle className="mx-auto h-8 w-8 text-destructive" aria-hidden="true" />
        <p className="mt-3 text-base font-medium text-foreground">
          Unable to load access codes
        </p>
        <Button
          type="button"
          variant="outline"
          className="mt-4 gap-2"
          onClick={() => void codesQuery.refetch()}
        >
          <RefreshCw className="h-4 w-4" aria-hidden="true" />
          Retry
        </Button>
      </div>
    );
  }

  function handleGenerate() {
    setErrorMessage(null);
    generateMutation.mutate(
      {
        member_ids: selectedMemberId === "all" ? null : [selectedMemberId],
        ttl_hours: Number(ttlHours) || 24,
      },
      {
        onSuccess: (res) => setGeneratedCodes(res.codes),
        onError: (err) =>
          setErrorMessage(
            err instanceof Error ? err.message : "Failed to generate codes.",
          ),
      },
    );
  }

  function handleDownloadCsv() {
    const csv = formatAccessCodesCsv(generatedCodes);
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "backup-access-codes.csv";
    link.click();
    URL.revokeObjectURL(url);
  }

  return (
    <AccessCodesView
      codes={codesQuery.data.codes}
      staffOptions={optionsQuery.data?.supervisors ?? []}
      generatedCodes={generatedCodes}
      selectedMemberId={selectedMemberId}
      ttlHours={ttlHours}
      isGenerating={generateMutation.isPending}
      isRevoking={revokeMutation.isPending}
      errorMessage={errorMessage}
      onSelectMember={setSelectedMemberId}
      onSelectTtl={setTtlHours}
      onGenerate={handleGenerate}
      onRevoke={(codeId) => revokeMutation.mutate(codeId)}
      onDownloadCsv={handleDownloadCsv}
      onClearGenerated={() => setGeneratedCodes([])}
    />
  );
}
