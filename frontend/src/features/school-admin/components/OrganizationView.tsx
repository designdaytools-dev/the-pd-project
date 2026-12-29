"use client";

import { useMemo, useState, type FormEvent } from "react";
import type { ColumnDef } from "@tanstack/react-table";
import { Plus, Trash2 } from "lucide-react";
import { DataTable } from "@/components/data-table/DataTable";
import { PageHeader } from "@/components/PageHeader";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import type { SchoolAdminSettingsResponse } from "../api/school-admin-api";

type OrgUnitRow = SchoolAdminSettingsResponse["divisions"][number];

export interface OrganizationViewProps {
  schoolName: string;
  divisions: OrgUnitRow[];
  departments: OrgUnitRow[];
  isMutating: boolean;
  errorMessage: string | null;
  onAddDivision: (name: string) => void;
  onDeleteDivision: (id: string) => void;
  onAddDepartment: (name: string) => void;
  onDeleteDepartment: (id: string) => void;
}

export function OrganizationView({
  schoolName,
  divisions,
  departments,
  isMutating,
  errorMessage,
  onAddDivision,
  onDeleteDivision,
  onAddDepartment,
  onDeleteDepartment,
}: OrganizationViewProps) {
  const [newDivision, setNewDivision] = useState("");
  const [newDepartment, setNewDepartment] = useState("");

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

  const divisionColumns = useMemo<ColumnDef<OrgUnitRow>[]>(
    () => [
      {
        accessorKey: "name",
        header: "Division Name",
        cell: ({ row }) => (
          <span className="font-medium text-foreground">
            {row.original.name}
          </span>
        ),
      },
      {
        id: "actions",
        header: () => <span className="sr-only">Actions</span>,
        cell: ({ row }) => (
          <div className="flex justify-end">
            <Button
              type="button"
              variant="ghost"
              size="icon"
              aria-label={`Delete ${row.original.name}`}
              disabled={isMutating}
              onClick={() => onDeleteDivision(row.original.id)}
              className="h-7 w-7 text-muted-foreground hover:text-destructive"
            >
              <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
            </Button>
          </div>
        ),
      },
    ],
    [isMutating, onDeleteDivision],
  );

  const departmentColumns = useMemo<ColumnDef<OrgUnitRow>[]>(
    () => [
      {
        accessorKey: "name",
        header: "Department Name",
        cell: ({ row }) => (
          <span className="font-medium text-foreground">
            {row.original.name}
          </span>
        ),
      },
      {
        id: "actions",
        header: () => <span className="sr-only">Actions</span>,
        cell: ({ row }) => (
          <div className="flex justify-end">
            <Button
              type="button"
              variant="ghost"
              size="icon"
              aria-label={`Delete ${row.original.name}`}
              disabled={isMutating}
              onClick={() => onDeleteDepartment(row.original.id)}
              className="h-7 w-7 text-muted-foreground hover:text-destructive"
            >
              <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
            </Button>
          </div>
        ),
      },
    ],
    [isMutating, onDeleteDepartment],
  );

  return (
    <div className="space-y-6">
      <PageHeader
        title="Organization"
        subtitle={`Manage divisions and departments for ${schoolName}.`}
      />

      {errorMessage && (
        <div
          role="alert"
          className="rounded-xl border border-destructive/30 bg-destructive/10 p-4 text-sm text-destructive"
        >
          {errorMessage}
        </div>
      )}

      <Tabs defaultValue="divisions" className="space-y-4">
        <TabsList>
          <TabsTrigger value="divisions">
            Divisions ({divisions.length})
          </TabsTrigger>
          <TabsTrigger value="departments">
            Departments ({departments.length})
          </TabsTrigger>
        </TabsList>

        <TabsContent value="divisions">
          <DataTable
            columns={divisionColumns}
            data={divisions}
            title="School Divisions"
            searchPlaceholder="Search divisions..."
            pageSize={10}
            emptyMessage="No divisions configured yet."
            toolbarActions={
              <form onSubmit={handleAddDivision} className="flex gap-2">
                <Input
                  value={newDivision}
                  onChange={(e) => setNewDivision(e.target.value)}
                  placeholder="Add division (e.g. Upper School)"
                  aria-label="New division name"
                  className="h-8 w-56"
                />
                <Button
                  type="submit"
                  size="sm"
                  disabled={isMutating || !newDivision.trim()}
                  className="h-8 gap-1"
                >
                  <Plus className="h-3.5 w-3.5" aria-hidden="true" />
                  Add
                </Button>
              </form>
            }
          />
        </TabsContent>

        <TabsContent value="departments">
          <DataTable
            columns={departmentColumns}
            data={departments}
            title="Academic Departments"
            searchPlaceholder="Search departments..."
            pageSize={10}
            emptyMessage="No departments configured yet."
            toolbarActions={
              <form onSubmit={handleAddDepartment} className="flex gap-2">
                <Input
                  value={newDepartment}
                  onChange={(e) => setNewDepartment(e.target.value)}
                  placeholder="Add department (e.g. Mathematics)"
                  aria-label="New department name"
                  className="h-8 w-56"
                />
                <Button
                  type="submit"
                  size="sm"
                  disabled={isMutating || !newDepartment.trim()}
                  className="h-8 gap-1"
                >
                  <Plus className="h-3.5 w-3.5" aria-hidden="true" />
                  Add
                </Button>
              </form>
            }
          />
        </TabsContent>
      </Tabs>
    </div>
  );
}
