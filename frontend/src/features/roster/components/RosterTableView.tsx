"use client";

import { useMemo } from "react";
import type { ColumnDef } from "@tanstack/react-table";
import { Building2, Database, Pencil, Plus, UserCheck, Users } from "lucide-react";
import { DataTable } from "@/components/data-table/DataTable";
import { PageHeader } from "@/components/PageHeader";
import { StatCard } from "@/components/StatCard";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  getMemberInitials,
  type RosterMemberRow,
  type RosterSummaryStats,
} from "../model/roster-helpers";

export interface RosterTableViewProps {
  greeting: string;
  firstName: string;
  schoolName: string;
  rows: RosterMemberRow[];
  visibleColumns: string[];
  extraColumns: string[];
  summary: RosterSummaryStats;
  onAddStaff: () => void;
  onEditStaff: (member: RosterMemberRow) => void;
  onOpenImport: () => void;
}

export function RosterTableView({
  greeting,
  firstName,
  schoolName,
  rows,
  visibleColumns,
  extraColumns,
  summary,
  onAddStaff,
  onEditStaff,
  onOpenImport,
}: RosterTableViewProps) {
  const columns = useMemo<ColumnDef<RosterMemberRow>[]>(() => {
    const allowed = new Set(visibleColumns);
    const defs: ColumnDef<RosterMemberRow>[] = [];

    if (allowed.has("full_name") || allowed.has("email")) {
      defs.push({
        id: "staff",
        accessorFn: (row) => `${row.fullName} ${row.email}`.trim(),
        header: "Staff Member",
        cell: ({ row }) => {
          const item = row.original;
          const displayName = item.fullName || item.email || "—";
          return (
            <div className="flex items-center gap-2.5">
              <Avatar className="h-7 w-7">
                <AvatarFallback className="bg-primary/10 text-xs font-medium text-primary">
                  {getMemberInitials(item.fullName, item.email)}
                </AvatarFallback>
              </Avatar>
              <div className="min-w-0">
                <p className="truncate font-normal text-foreground">
                  {displayName}
                </p>
                {item.fullName && item.email && (
                  <p className="truncate text-xs text-muted-foreground">
                    {item.email}
                  </p>
                )}
              </div>
            </div>
          );
        },
      });
    }

    if (allowed.has("role")) {
      defs.push({
        accessorKey: "role",
        header: "Role",
        cell: ({ row }) => (
          <Badge variant="secondary" className="font-normal">
            {row.original.role || "—"}
          </Badge>
        ),
      });
    }

    if (allowed.has("department")) {
      defs.push({
        accessorKey: "department",
        header: "Department",
        cell: ({ row }) => row.original.department || "—",
      });
    }

    if (allowed.has("division")) {
      defs.push({
        accessorKey: "division",
        header: "Division",
        cell: ({ row }) => row.original.division || "—",
      });
    }

    if (allowed.has("is_active")) {
      defs.push({
        accessorKey: "isActive",
        header: "Status",
        cell: ({ row }) => (
          <Badge
            variant="secondary"
            className={
              row.original.isActive
                ? "bg-success-subtle text-success hover:bg-success-subtle"
                : "bg-muted text-muted-foreground"
            }
          >
            {row.original.isActive ? "Active" : "Inactive"}
          </Badge>
        ),
      });
    }

    for (const extraCol of extraColumns) {
      defs.push({
        id: `extra_${extraCol}`,
        accessorFn: (row) => row.extraAttributes[extraCol] ?? "",
        header: extraCol,
        cell: ({ row }) => row.original.extraAttributes[extraCol] || "—",
      });
    }

    defs.push({
      id: "actions",
      header: "",
      cell: ({ row }) => (
        <div className="flex justify-end">
          <Button
            type="button"
            variant="ghost"
            size="sm"
            onClick={() => onEditStaff(row.original)}
            className="h-7 gap-1 px-2 text-xs text-muted-foreground hover:text-foreground"
          >
            <Pencil className="h-3.5 w-3.5" aria-hidden="true" />
            Edit
          </Button>
        </div>
      ),
    });

    return defs;
  }, [visibleColumns, extraColumns, onEditStaff]);

  return (
    <div className="space-y-6">
      <PageHeader
        title={`${greeting}, ${firstName}`}
        subtitle={`Manage staff roster and school directory for ${schoolName}.`}
        actions={
          <>
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={onOpenImport}
              className="h-8 gap-1.5 rounded-md border-border text-sm text-muted-foreground"
            >
              <Database className="h-4 w-4" aria-hidden="true" />
              Import CSV
            </Button>
            <Button
              type="button"
              size="sm"
              onClick={onAddStaff}
              className="h-8 gap-1.5 rounded-md bg-primary px-3 text-sm font-medium text-primary-foreground hover:bg-primary/90"
            >
              <Plus className="h-4 w-4" aria-hidden="true" />
              Add Staff
            </Button>
          </>
        }
      />

      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        <StatCard
          label="Total Staff"
          value={summary.totalStaff}
          icon={<Users className="h-5 w-5" aria-hidden="true" />}
          iconContainerClassName="bg-chart-4/10 text-chart-4"
          footer={`Across ${summary.divisionCount} divisions`}
        />
        <StatCard
          label="Active Members"
          value={summary.activeCount}
          icon={<UserCheck className="h-5 w-5" aria-hidden="true" />}
          iconContainerClassName="bg-success-subtle text-success"
          footer="Eligible to sign in"
        />
        <StatCard
          label="Departments"
          value={summary.departmentCount}
          icon={<Building2 className="h-5 w-5" aria-hidden="true" />}
          iconContainerClassName="bg-chart-5/10 text-chart-5"
          footer={`${extraColumns.length} custom roster fields`}
        />
      </div>

      <DataTable
        title="All staff members"
        columns={columns}
        data={rows}
        searchPlaceholder="Search staff..."
        emptyMessage="No staff members found yet. Use Import Roster to upload a CSV or XLSX file."
        toolbarActions={
          <Button
            type="button"
            size="sm"
            onClick={onOpenImport}
            className="h-8 gap-1.5 rounded-md bg-primary px-3 text-sm font-medium text-primary-foreground hover:bg-primary/90"
          >
            <Database className="h-3.5 w-3.5" aria-hidden="true" />
            Import CSV / XLSX
          </Button>
        }
      />
    </div>
  );
}
