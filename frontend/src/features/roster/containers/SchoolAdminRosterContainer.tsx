"use client";

import { useState } from "react";
import { AlertCircle, RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import type {
  RosterImportCommitResponse,
  RosterImportPreviewResponse,
} from "../api/roster-api";
import { RosterImportWizard } from "../components/RosterImportWizard";
import { RosterTableView } from "../components/RosterTableView";
import {
  StaffMemberDialog,
  type StaffFormValues,
} from "../components/StaffMemberDialog";
import {
  useCreateRosterMember,
  useRosterImportCommit,
  useRosterImportPreview,
  useRosterMembers,
  useRosterOptions,
  useUpdateRosterMember,
} from "../hooks/use-roster";
import {
  computeRosterSummary,
  normalizeRosterRows,
  type RosterMemberRow,
} from "../model/roster-helpers";

export interface SchoolAdminRosterContainerProps {
  mode: "roster" | "import";
  greeting: string;
  firstName: string;
  schoolName: string;
  onModeChange: (mode: "roster" | "import") => void;
}

export function SchoolAdminRosterContainer({
  mode,
  greeting,
  firstName,
  schoolName,
  onModeChange,
}: SchoolAdminRosterContainerProps) {
  const rosterQuery = useRosterMembers();
  const optionsQuery = useRosterOptions(mode === "roster");
  const createMutation = useCreateRosterMember();
  const updateMutation = useUpdateRosterMember();
  const previewMutation = useRosterImportPreview();
  const commitMutation = useRosterImportCommit();

  const [dialogOpen, setDialogOpen] = useState(false);
  const [editingMember, setEditingMember] = useState<RosterMemberRow | null>(
    null,
  );
  const [dialogError, setDialogError] = useState<string | null>(null);

  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<RosterImportPreviewResponse | null>(
    null,
  );
  const [commitResult, setCommitResult] =
    useState<RosterImportCommitResponse | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  function resetWizard() {
    setSelectedFile(null);
    setPreview(null);
    setCommitResult(null);
    setErrorMessage(null);
  }

  function handlePreview() {
    if (!selectedFile) return;
    setErrorMessage(null);
    previewMutation.mutate(selectedFile, {
      onSuccess: (data) => setPreview(data),
      onError: (err) =>
        setErrorMessage(
          err instanceof Error ? err.message : "Failed to preview roster.",
        ),
    });
  }

  function handleCommit() {
    if (!selectedFile) return;
    setErrorMessage(null);
    commitMutation.mutate(selectedFile, {
      onSuccess: (data) => setCommitResult(data),
      onError: (err) =>
        setErrorMessage(
          err instanceof Error ? err.message : "Failed to import roster.",
        ),
    });
  }

  function handleSaveStaff(values: StaffFormValues) {
    setDialogError(null);
    if (editingMember) {
      updateMutation.mutate(
        {
          memberId: editingMember.id,
          payload: {
            full_name: values.fullName,
            role_id: values.roleId,
            division_id: values.divisionId,
            department_id: values.departmentId,
            supervisor_id: values.supervisorId,
            is_active: values.isActive,
          },
        },
        {
          onSuccess: () => {
            setDialogOpen(false);
            setEditingMember(null);
          },
          onError: (err) =>
            setDialogError(
              err instanceof Error ? err.message : "Failed to update staff.",
            ),
        },
      );
      return;
    }

    createMutation.mutate(
      {
        email: values.email,
        full_name: values.fullName,
        role_id: values.roleId,
        division_id: values.divisionId,
        department_id: values.departmentId,
        supervisor_id: values.supervisorId,
        is_active: values.isActive,
      },
      {
        onSuccess: () => {
          setDialogOpen(false);
        },
        onError: (err) =>
          setDialogError(
            err instanceof Error ? err.message : "Failed to create staff.",
          ),
      },
    );
  }

  if (mode === "import") {
    return (
      <RosterImportWizard
        selectedFile={selectedFile}
        preview={preview}
        commitResult={commitResult}
        errorMessage={errorMessage}
        isPreviewing={previewMutation.isPending}
        isCommitting={commitMutation.isPending}
        onFileSelect={(file) => {
          setSelectedFile(file);
          setErrorMessage(null);
        }}
        onPreview={handlePreview}
        onCommit={handleCommit}
        onReset={resetWizard}
        onBackToRoster={() => {
          resetWizard();
          onModeChange("roster");
        }}
      />
    );
  }

  if (rosterQuery.isLoading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-12 w-72" />
        <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
          <Skeleton className="h-[140px] rounded-xl" />
          <Skeleton className="h-[140px] rounded-xl" />
          <Skeleton className="h-[140px] rounded-xl" />
        </div>
        <Skeleton className="h-[420px] rounded-xl" />
      </div>
    );
  }

  if (rosterQuery.isError || !rosterQuery.data) {
    return (
      <div className="rounded-xl border border-border bg-card p-8 text-center">
        <AlertCircle
          className="mx-auto h-8 w-8 text-destructive"
          aria-hidden="true"
        />
        <p className="mt-3 text-base font-medium text-foreground">
          Unable to load staff roster
        </p>
        <p className="mt-1 text-sm text-muted-foreground">
          Please try again in a moment.
        </p>
        <Button
          type="button"
          variant="outline"
          className="mt-4 gap-2"
          onClick={() => void rosterQuery.refetch()}
        >
          <RefreshCw className="h-4 w-4" aria-hidden="true" />
          Retry
        </Button>
      </div>
    );
  }

  const rows = normalizeRosterRows(rosterQuery.data.members);
  const summary = computeRosterSummary(rosterQuery.data.total, rows);

  return (
    <>
      <RosterTableView
        greeting={greeting}
        firstName={firstName}
        schoolName={schoolName}
        rows={rows}
        visibleColumns={rosterQuery.data.columns}
        extraColumns={rosterQuery.data.extra_columns}
        summary={summary}
        onAddStaff={() => {
          setEditingMember(null);
          setDialogError(null);
          setDialogOpen(true);
        }}
        onEditStaff={(member) => {
          setEditingMember(member);
          setDialogError(null);
          setDialogOpen(true);
        }}
        onOpenImport={() => {
          resetWizard();
          onModeChange("import");
        }}
      />

      <StaffMemberDialog
        key={`${editingMember?.id ?? "new"}-${dialogOpen ? "open" : "closed"}`}
        open={dialogOpen}
        editingMember={editingMember}
        options={optionsQuery.data ?? null}
        isSubmitting={createMutation.isPending || updateMutation.isPending}
        errorMessage={dialogError}
        onOpenChange={setDialogOpen}
        onSubmit={handleSaveStaff}
      />
    </>
  );
}
