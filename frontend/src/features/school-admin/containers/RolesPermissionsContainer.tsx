"use client";

import { useState } from "react";
import { AlertCircle, RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import type { RoleItem, RoleWritePayload } from "../api/school-admin-api";
import { RoleEditorDialog } from "../components/RoleEditorDialog";
import { RolesListView } from "../components/RolesListView";
import {
  useCreateSchoolRole,
  useDeleteSchoolRole,
  useSchoolRoles,
  useUpdateSchoolRole,
} from "../hooks/use-school-admin";

export function RolesPermissionsContainer() {
  const rolesQuery = useSchoolRoles();
  const createMutation = useCreateSchoolRole();
  const updateMutation = useUpdateSchoolRole();
  const deleteMutation = useDeleteSchoolRole();

  const [dialogOpen, setDialogOpen] = useState(false);
  const [editingRole, setEditingRole] = useState<RoleItem | null>(null);
  const [dialogError, setDialogError] = useState<string | null>(null);
  const [listError, setListError] = useState<string | null>(null);

  if (rolesQuery.isLoading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-12 w-72" />
        <Skeleton className="h-80 rounded-xl" />
      </div>
    );
  }

  if (rolesQuery.isError || !rolesQuery.data) {
    return (
      <div className="rounded-xl border border-border bg-card p-8 text-center">
        <AlertCircle className="mx-auto h-8 w-8 text-destructive" aria-hidden="true" />
        <p className="mt-3 text-base font-medium text-foreground">
          Unable to load school roles
        </p>
        <Button
          type="button"
          variant="outline"
          className="mt-4 gap-2"
          onClick={() => void rolesQuery.refetch()}
        >
          <RefreshCw className="h-4 w-4" aria-hidden="true" />
          Retry
        </Button>
      </div>
    );
  }

  function handleSaveRole(payload: RoleWritePayload) {
    setDialogError(null);
    if (editingRole) {
      updateMutation.mutate(
        { roleId: editingRole.id, payload },
        {
          onSuccess: () => {
            setDialogOpen(false);
            setEditingRole(null);
          },
          onError: (err) =>
            setDialogError(
              err instanceof Error ? err.message : "Failed to update role.",
            ),
        },
      );
      return;
    }

    createMutation.mutate(payload, {
      onSuccess: () => setDialogOpen(false),
      onError: (err) =>
        setDialogError(
          err instanceof Error ? err.message : "Failed to create role.",
        ),
    });
  }

  function handleDeleteRole(roleId: string) {
    setListError(null);
    deleteMutation.mutate(roleId, {
      onError: (err) =>
        setListError(
          err instanceof Error ? err.message : "Failed to delete role.",
        ),
    });
  }

  return (
    <>
      <RolesListView
        roles={rolesQuery.data.roles}
        isDeleting={deleteMutation.isPending}
        errorMessage={listError}
        onAddRole={() => {
          setEditingRole(null);
          setDialogError(null);
          setDialogOpen(true);
        }}
        onEditRole={(role) => {
          setEditingRole(role);
          setDialogError(null);
          setDialogOpen(true);
        }}
        onDeleteRole={handleDeleteRole}
      />

      <RoleEditorDialog
        key={`${editingRole?.id ?? "new"}-${dialogOpen ? "open" : "closed"}`}
        open={dialogOpen}
        editingRole={editingRole}
        schoolFeatureFlags={rolesQuery.data.school_feature_flags}
        isSubmitting={createMutation.isPending || updateMutation.isPending}
        errorMessage={dialogError}
        onOpenChange={setDialogOpen}
        onSubmit={handleSaveRole}
      />
    </>
  );
}
