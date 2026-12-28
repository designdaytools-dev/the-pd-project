"use client";

import { useState, type FormEvent } from "react";
import { AlertTriangle } from "lucide-react";
import { SearchableCombobox } from "@/components/SearchableCombobox";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Switch } from "@/components/ui/switch";
import type { RosterOptionsResponse } from "../api/roster-api";
import type { RosterMemberRow } from "../model/roster-helpers";

const NONE_VALUE = "__none__";

export interface StaffFormValues {
  email: string;
  fullName: string;
  roleId: string;
  divisionId: string | null;
  departmentId: string | null;
  supervisorId: string | null;
  isActive: boolean;
}

export interface StaffMemberDialogProps {
  open: boolean;
  editingMember: RosterMemberRow | null;
  options: RosterOptionsResponse | null;
  isSubmitting: boolean;
  errorMessage: string | null;
  onOpenChange: (open: boolean) => void;
  onSubmit: (values: StaffFormValues) => void;
}

function findIdByName(
  items: { id: string; name: string }[] | undefined,
  name: string,
): string {
  if (!items || !name) return "";
  return items.find((i) => i.name === name)?.id ?? "";
}

function findSupervisorId(
  items: { id: string; email: string }[] | undefined,
  email: string,
): string {
  if (!items || !email) return "";
  return items.find((i) => i.email === email)?.id ?? "";
}

export function StaffMemberDialog({
  open,
  editingMember,
  options,
  isSubmitting,
  errorMessage,
  onOpenChange,
  onSubmit,
}: StaffMemberDialogProps) {
  const isEditing = editingMember !== null;
  const defaultRoleId = editingMember
    ? findIdByName(options?.roles, editingMember.role)
    : (options?.roles.find((r) => r.name === "Teacher")?.id ??
      options?.roles[0]?.id ??
      "");

  const [email, setEmail] = useState(editingMember?.email ?? "");
  const [fullName, setFullName] = useState(editingMember?.fullName ?? "");
  const [roleId, setRoleId] = useState(defaultRoleId);
  const [divisionId, setDivisionId] = useState(
    editingMember
      ? findIdByName(options?.divisions, editingMember.division)
      : "",
  );
  const [departmentId, setDepartmentId] = useState(
    editingMember
      ? findIdByName(options?.departments, editingMember.department)
      : "",
  );
  const [supervisorId, setSupervisorId] = useState(
    editingMember
      ? findSupervisorId(options?.supervisors, editingMember.supervisorEmail)
      : "",
  );
  const [isActive, setIsActive] = useState(editingMember?.isActive ?? true);

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!roleId) return;
    onSubmit({
      email: email.trim(),
      fullName: fullName.trim(),
      roleId,
      divisionId: divisionId || null,
      departmentId: departmentId || null,
      supervisorId: supervisorId || null,
      isActive,
    });
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>
            {isEditing ? "Edit Staff Member" : "Add Staff Member"}
          </DialogTitle>
          <DialogDescription>
            {isEditing
              ? "Update role, org assignment, or active status for this school member."
              : "Add a staff member directly to your school directory."}
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit} className="space-y-4">
          {errorMessage && (
            <div
              role="alert"
              className="flex items-start gap-2 rounded-lg bg-destructive/10 p-3 text-sm text-destructive"
            >
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
              <span>{errorMessage}</span>
            </div>
          )}

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div className="space-y-1.5">
              <Label htmlFor="staff-email">Email Address</Label>
              <Input
                id="staff-email"
                type="email"
                required
                disabled={isEditing}
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="teacher@school.edu"
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="staff-name">Full Name</Label>
              <Input
                id="staff-name"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="Jane Doe"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div className="space-y-1.5">
              <Label htmlFor="staff-role">Role</Label>
              <Select value={roleId} onValueChange={setRoleId}>
                <SelectTrigger id="staff-role">
                  <SelectValue placeholder="Select a role" />
                </SelectTrigger>
                <SelectContent>
                  {(options?.roles ?? []).map((role) => (
                    <SelectItem key={role.id} value={role.id}>
                      {role.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="staff-division">Division</Label>
              <Select
                value={divisionId || NONE_VALUE}
                onValueChange={(v) => setDivisionId(v === NONE_VALUE ? "" : v)}
              >
                <SelectTrigger id="staff-division">
                  <SelectValue placeholder="None" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value={NONE_VALUE}>None</SelectItem>
                  {(options?.divisions ?? []).map((div) => (
                    <SelectItem key={div.id} value={div.id}>
                      {div.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div className="space-y-1.5">
              <Label htmlFor="staff-department">Department</Label>
              <Select
                value={departmentId || NONE_VALUE}
                onValueChange={(v) => setDepartmentId(v === NONE_VALUE ? "" : v)}
              >
                <SelectTrigger id="staff-department">
                  <SelectValue placeholder="None" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value={NONE_VALUE}>None</SelectItem>
                  {(options?.departments ?? []).map((dept) => (
                    <SelectItem key={dept.id} value={dept.id}>
                      {dept.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="staff-supervisor">Supervisor</Label>
              <SearchableCombobox
                id="staff-supervisor"
                value={supervisorId || NONE_VALUE}
                onValueChange={(v) =>
                  setSupervisorId(v === NONE_VALUE ? "" : v)
                }
                placeholder="None"
                searchPlaceholder="Search supervisor..."
                emptyText="No staff member found."
                options={[
                  { value: NONE_VALUE, label: "None" },
                  ...(options?.supervisors ?? [])
                    .filter((s) => s.id !== editingMember?.id)
                    .map((sup) => ({
                      value: sup.id,
                      label: sup.full_name || sup.email,
                      description: sup.full_name ? sup.email : undefined,
                    })),
                ]}
              />
            </div>
          </div>

          <div className="flex items-center justify-between rounded-lg border border-border px-3.5 py-2.5">
            <div>
              <Label htmlFor="staff-active" className="text-sm font-medium">
                Active account
              </Label>
              <p className="text-xs text-muted-foreground">
                Inactive members cannot sign in but retain historical data.
              </p>
            </div>
            <Switch
              id="staff-active"
              checked={isActive}
              onCheckedChange={setIsActive}
            />
          </div>

          <DialogFooter>
            <Button
              type="button"
              variant="outline"
              onClick={() => onOpenChange(false)}
              disabled={isSubmitting}
            >
              Cancel
            </Button>
            <Button type="submit" disabled={isSubmitting || !roleId}>
              {isSubmitting
                ? "Saving..."
                : isEditing
                  ? "Save Changes"
                  : "Add Staff"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
