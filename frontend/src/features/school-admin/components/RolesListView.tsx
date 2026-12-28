"use client";

import { useMemo } from "react";
import type { ColumnDef } from "@tanstack/react-table";
import { Pencil, Plus, Trash2 } from "lucide-react";
import { DataTable } from "@/components/data-table/DataTable";
import { PageHeader } from "@/components/PageHeader";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import type { RoleItem } from "../api/school-admin-api";

export interface RolesListViewProps {
  roles: RoleItem[];
  isDeleting: boolean;
  errorMessage: string | null;
  onAddRole: () => void;
  onEditRole: (role: RoleItem) => void;
  onDeleteRole: (roleId: string) => void;
}

export function RolesListView({
  roles,
  isDeleting,
  errorMessage,
  onAddRole,
  onEditRole,
  onDeleteRole,
}: RolesListViewProps) {
  const columns = useMemo<ColumnDef<RoleItem>[]>(
    () => [
      {
        accessorKey: "name",
        header: "Role",
        cell: ({ row }) => (
          <div>
            <div className="flex items-center gap-2">
              <span className="font-medium text-foreground">
                {row.original.name}
              </span>
              {row.original.is_system_default && (
                <Badge variant="outline" className="text-[10px] font-normal">
                  Default
                </Badge>
              )}
            </div>
            {row.original.description && (
              <p className="text-xs text-muted-foreground">
                {row.original.description}
              </p>
            )}
          </div>
        ),
      },
      {
        accessorKey: "data_scope",
        header: "Data Scope",
        cell: ({ row }) => (
          <Badge variant="secondary" className="font-normal">
            {row.original.data_scope}
          </Badge>
        ),
      },
      {
        accessorKey: "member_count",
        header: "Staff",
        cell: ({ row }) => row.original.member_count,
      },
      {
        id: "enabled_count",
        header: "Modules Enabled",
        cell: ({ row }) =>
          Object.values(row.original.module_permissions).filter(Boolean).length,
      },
      {
        id: "actions",
        header: "",
        cell: ({ row }) => (
          <div className="flex items-center justify-end gap-1">
            <Button
              type="button"
              variant="ghost"
              size="sm"
              onClick={() => onEditRole(row.original)}
              className="h-7 gap-1 px-2 text-xs text-muted-foreground hover:text-foreground"
            >
              <Pencil className="h-3.5 w-3.5" aria-hidden="true" />
              Edit
            </Button>
            {!row.original.is_system_default && (
              <Button
                type="button"
                variant="ghost"
                size="sm"
                disabled={isDeleting || row.original.member_count > 0}
                onClick={() => onDeleteRole(row.original.id)}
                className="h-7 gap-1 px-2 text-xs text-destructive hover:text-destructive"
              >
                <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                Delete
              </Button>
            )}
          </div>
        ),
      },
    ],
    [isDeleting, onDeleteRole, onEditRole],
  );

  return (
    <div className="space-y-6">
      <PageHeader
        title="Roles & Permissions"
        subtitle="Manage school roles, data scopes, and granular module access within your school's enabled features."
        actions={
          <Button
            type="button"
            size="sm"
            onClick={onAddRole}
            className="h-8 gap-1.5 rounded-md bg-primary px-3 text-sm font-medium text-primary-foreground hover:bg-primary/90"
          >
            <Plus className="h-4 w-4" aria-hidden="true" />
            New Role
          </Button>
        }
      />

      {errorMessage && (
        <div
          role="alert"
          className="rounded-xl border border-destructive/30 bg-destructive/10 p-4 text-sm text-destructive"
        >
          {errorMessage}
        </div>
      )}

      <DataTable
        title="School roles"
        columns={columns}
        data={roles}
        searchPlaceholder="Search roles..."
        emptyMessage="No roles configured yet."
      />
    </div>
  );
}
