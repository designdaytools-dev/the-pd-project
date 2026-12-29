"use client";

import { useMemo, useState } from "react";
import type { ColumnDef } from "@tanstack/react-table";
import { Check, Pencil, Plus, Trash2 } from "lucide-react";
import { DataTable } from "@/components/data-table/DataTable";
import { PageHeader } from "@/components/PageHeader";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  TermEditorDialog,
  type AcademicTermRow,
  type TermFormValues,
} from "./TermEditorDialog";

export interface AcademicTermsViewProps {
  schoolName: string;
  terms: AcademicTermRow[];
  isMutating: boolean;
  errorMessage: string | null;
  onCreateTerm: (values: TermFormValues, onDone: () => void) => void;
  onUpdateTerm: (
    termId: string,
    values: TermFormValues,
    onDone: () => void,
  ) => void;
  onSetCurrentTerm: (termId: string) => void;
  onDeleteTerm: (termId: string) => void;
}

export function AcademicTermsView({
  schoolName,
  terms,
  isMutating,
  errorMessage,
  onCreateTerm,
  onUpdateTerm,
  onSetCurrentTerm,
  onDeleteTerm,
}: AcademicTermsViewProps) {
  const [dialogOpen, setDialogOpen] = useState(false);
  const [editingTerm, setEditingTerm] = useState<AcademicTermRow | null>(null);
  const [dialogSession, setDialogSession] = useState(0);

  function openCreateDialog() {
    setEditingTerm(null);
    setDialogSession((n) => n + 1);
    setDialogOpen(true);
  }

  function openEditDialog(term: AcademicTermRow) {
    setEditingTerm(term);
    setDialogSession((n) => n + 1);
    setDialogOpen(true);
  }

  const columns = useMemo<ColumnDef<AcademicTermRow>[]>(
    () => [
      {
        accessorKey: "name",
        header: "Term",
        cell: ({ row }) => (
          <span className="font-medium text-foreground">
            {row.original.name}
          </span>
        ),
      },
      {
        accessorKey: "start_date",
        header: "Start Date",
        cell: ({ row }) => (
          <span className="text-muted-foreground">
            {row.original.start_date ?? "—"}
          </span>
        ),
      },
      {
        accessorKey: "end_date",
        header: "End Date",
        cell: ({ row }) => (
          <span className="text-muted-foreground">
            {row.original.end_date ?? "—"}
          </span>
        ),
      },
      {
        id: "status",
        header: "Status",
        cell: ({ row }) =>
          row.original.is_current ? (
            <Badge
              variant="secondary"
              className="bg-success-subtle text-success hover:bg-success-subtle"
            >
              Current Term
            </Badge>
          ) : (
            <Button
              type="button"
              variant="outline"
              size="sm"
              disabled={isMutating}
              onClick={() => onSetCurrentTerm(row.original.id)}
              className="h-7 gap-1 text-xs"
            >
              <Check className="h-3 w-3" aria-hidden="true" />
              Set Current
            </Button>
          ),
      },
      {
        id: "actions",
        header: () => <span className="sr-only">Actions</span>,
        cell: ({ row }) => (
          <div className="flex items-center justify-end gap-1">
            <Button
              type="button"
              variant="ghost"
              size="icon"
              aria-label={`Edit ${row.original.name}`}
              disabled={isMutating}
              onClick={() => openEditDialog(row.original)}
              className="h-7 w-7 text-muted-foreground hover:text-foreground"
            >
              <Pencil className="h-3.5 w-3.5" aria-hidden="true" />
            </Button>
            <Button
              type="button"
              variant="ghost"
              size="icon"
              aria-label={`Delete ${row.original.name}`}
              disabled={isMutating}
              onClick={() => onDeleteTerm(row.original.id)}
              className="h-7 w-7 text-muted-foreground hover:text-destructive"
            >
              <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
            </Button>
          </div>
        ),
      },
    ],
    [isMutating, onDeleteTerm, onSetCurrentTerm],
  );

  return (
    <div className="space-y-6">
      <PageHeader
        title="Academic Terms"
        subtitle={`Manage multi-year academic terms and active reporting periods for ${schoolName}.`}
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
        columns={columns}
        data={terms}
        title="Multi-Year Term Directory"
        searchPlaceholder="Search terms..."
        pageSize={10}
        emptyMessage="No academic terms configured yet."
        toolbarActions={
          <Button
            type="button"
            size="sm"
            onClick={openCreateDialog}
            disabled={isMutating}
            className="h-8 gap-1.5"
          >
            <Plus className="h-3.5 w-3.5" aria-hidden="true" />
            Add Term
          </Button>
        }
      />

      <TermEditorDialog
        key={`${editingTerm?.id ?? "new"}-${dialogSession}`}
        open={dialogOpen}
        term={editingTerm}
        defaultIsCurrent={terms.length === 0}
        isSaving={isMutating}
        onOpenChange={setDialogOpen}
        onSave={(values) => {
          const close = () => setDialogOpen(false);
          if (editingTerm) {
            onUpdateTerm(editingTerm.id, values, close);
          } else {
            onCreateTerm(values, close);
          }
        }}
      />
    </div>
  );
}
