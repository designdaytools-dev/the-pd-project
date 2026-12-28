"use client";

import { useState, type FormEvent } from "react";
import { AlertTriangle } from "lucide-react";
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
import type { RoleItem, RoleWritePayload } from "../api/school-admin-api";
import {
  DATA_SCOPE_OPTIONS,
  MODULE_PERMISSION_META,
} from "../model/school-admin-helpers";

export interface RoleEditorDialogProps {
  open: boolean;
  editingRole: RoleItem | null;
  schoolFeatureFlags: Record<string, boolean>;
  isSubmitting: boolean;
  errorMessage: string | null;
  onOpenChange: (open: boolean) => void;
  onSubmit: (payload: RoleWritePayload) => void;
}

export function RoleEditorDialog({
  open,
  editingRole,
  schoolFeatureFlags,
  isSubmitting,
  errorMessage,
  onOpenChange,
  onSubmit,
}: RoleEditorDialogProps) {
  const isEditing = editingRole !== null;
  const [name, setName] = useState(editingRole?.name ?? "");
  const [description, setDescription] = useState(editingRole?.description ?? "");
  const [dataScope, setDataScope] = useState(editingRole?.data_scope ?? "OWN");
  const [maskNames, setMaskNames] = useState(
    editingRole?.mask_teacher_names ?? false,
  );
  const [perms, setPerms] = useState<Record<string, boolean>>(
    () => ({ ...(editingRole?.module_permissions ?? {}) }),
  );

  function togglePerm(key: string, checked: boolean) {
    setPerms((prev) => ({ ...prev, [key]: checked }));
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    onSubmit({
      name: name.trim(),
      description: description.trim(),
      data_scope: dataScope,
      mask_teacher_names: maskNames,
      module_permissions: perms,
    });
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[85vh] overflow-y-auto sm:max-w-xl">
        <DialogHeader>
          <DialogTitle>
            {isEditing ? `Edit Role — ${editingRole.name}` : "Create Custom Role"}
          </DialogTitle>
          <DialogDescription>
            Configure data scope and module access. Modules disabled at the
            school level cannot be enabled here.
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
              <Label htmlFor="role-name">Role Name</Label>
              <Input
                id="role-name"
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="e.g. Instructional Coach"
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="role-scope">Data Scope</Label>
              <Select value={dataScope} onValueChange={setDataScope}>
                <SelectTrigger id="role-scope">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {DATA_SCOPE_OPTIONS.map((opt) => (
                    <SelectItem key={opt.value} value={opt.value}>
                      {opt.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="role-desc">Description</Label>
            <Input
              id="role-desc"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Short summary of what this role manages"
            />
          </div>

          <div className="flex items-center justify-between rounded-lg border border-border px-3.5 py-2.5">
            <div>
              <Label htmlFor="role-mask" className="text-sm font-medium">
                Mask teacher names
              </Label>
              <p className="text-xs text-muted-foreground">
                Replaces teacher identities with anonymous codes server-side.
              </p>
            </div>
            <Switch
              id="role-mask"
              checked={maskNames}
              onCheckedChange={setMaskNames}
            />
          </div>

          <div className="space-y-2">
            <p className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
              Module Permissions
            </p>
            <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
              {MODULE_PERMISSION_META.map((item) => {
                const schoolAllowed =
                  item.key in schoolFeatureFlags
                    ? Boolean(schoolFeatureFlags[item.key])
                    : true;
                return (
                  <div
                    key={item.key}
                    className="flex items-center justify-between gap-2 rounded-lg border border-border px-3 py-2"
                  >
                    <Label
                      htmlFor={`perm-${item.key}`}
                      className={
                        schoolAllowed
                          ? "text-xs font-normal text-foreground"
                          : "text-xs font-normal text-muted-foreground line-through"
                      }
                    >
                      {item.label}
                    </Label>
                    <Switch
                      id={`perm-${item.key}`}
                      disabled={!schoolAllowed}
                      checked={schoolAllowed && Boolean(perms[item.key])}
                      onCheckedChange={(checked) =>
                        togglePerm(item.key, checked)
                      }
                    />
                  </div>
                );
              })}
            </div>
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
            <Button type="submit" disabled={isSubmitting || !name.trim()}>
              {isSubmitting
                ? "Saving..."
                : isEditing
                  ? "Save Role"
                  : "Create Role"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
