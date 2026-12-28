"use client";

import { useState } from "react";
import { AlertCircle, RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { SchoolSetupView } from "../components/SchoolSetupView";
import {
  useOrgStructureMutations,
  useSchoolAdminSettings,
  useUpdateSchoolAdminSettings,
} from "../hooks/use-school-admin";

export function SchoolSetupContainer() {
  const settingsQuery = useSchoolAdminSettings();
  const saveSettingsMutation = useUpdateSchoolAdminSettings();
  const org = useOrgStructureMutations();
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  if (settingsQuery.isLoading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-12 w-72" />
        <Skeleton className="h-52 rounded-xl" />
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
          <Skeleton className="h-56 rounded-xl" />
          <Skeleton className="h-56 rounded-xl" />
        </div>
      </div>
    );
  }

  if (settingsQuery.isError || !settingsQuery.data) {
    return (
      <div className="rounded-xl border border-border bg-card p-8 text-center">
        <AlertCircle className="mx-auto h-8 w-8 text-destructive" aria-hidden="true" />
        <p className="mt-3 text-base font-medium text-foreground">
          Unable to load school settings
        </p>
        <Button
          type="button"
          variant="outline"
          className="mt-4 gap-2"
          onClick={() => void settingsQuery.refetch()}
        >
          <RefreshCw className="h-4 w-4" aria-hidden="true" />
          Retry
        </Button>
      </div>
    );
  }

  const onError = (err: unknown) => {
    setStatusMessage(null);
    setErrorMessage(
      err instanceof Error ? err.message : "Unable to save change.",
    );
  };

  const isMutatingOrg =
    org.addDivision.isPending ||
    org.removeDivision.isPending ||
    org.addDepartment.isPending ||
    org.removeDepartment.isPending ||
    org.addTerm.isPending ||
    org.editTerm.isPending ||
    org.removeTerm.isPending;

  return (
    <SchoolSetupView
      key={settingsQuery.dataUpdatedAt}
      settings={settingsQuery.data}
      isSavingSettings={saveSettingsMutation.isPending}
      isMutatingOrg={isMutatingOrg}
      statusMessage={statusMessage}
      errorMessage={errorMessage}
      onSaveSettings={(payload) => {
        setErrorMessage(null);
        setStatusMessage(null);
        saveSettingsMutation.mutate(payload, {
          onSuccess: () => setStatusMessage("School settings saved."),
          onError,
        });
      }}
      onAddDivision={(name) => {
        setErrorMessage(null);
        org.addDivision.mutate(name, { onError });
      }}
      onDeleteDivision={(id) => {
        setErrorMessage(null);
        org.removeDivision.mutate(id, { onError });
      }}
      onAddDepartment={(name) => {
        setErrorMessage(null);
        org.addDepartment.mutate(name, { onError });
      }}
      onDeleteDepartment={(id) => {
        setErrorMessage(null);
        org.removeDepartment.mutate(id, { onError });
      }}
      onAddTerm={(payload) => {
        setErrorMessage(null);
        org.addTerm.mutate(payload, { onError });
      }}
      onSetCurrentTerm={(id) => {
        setErrorMessage(null);
        org.editTerm.mutate({ termId: id, payload: { is_current: true } }, { onError });
      }}
      onDeleteTerm={(id) => {
        setErrorMessage(null);
        org.removeTerm.mutate(id, { onError });
      }}
    />
  );
}
