"use client";

import { useState, type FormEvent } from "react";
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
import { Switch } from "@/components/ui/switch";
import type { SchoolAdminSettingsResponse } from "../api/school-admin-api";

export type AcademicTermRow = SchoolAdminSettingsResponse["terms"][number];

export interface TermFormValues {
  name: string;
  start_date: string | null;
  end_date: string | null;
  is_current: boolean;
}

export interface TermEditorDialogProps {
  open: boolean;
  term: AcademicTermRow | null;
  defaultIsCurrent: boolean;
  isSaving: boolean;
  onOpenChange: (open: boolean) => void;
  onSave: (values: TermFormValues) => void;
}

export function TermEditorDialog({
  open,
  term,
  defaultIsCurrent,
  isSaving,
  onOpenChange,
  onSave,
}: TermEditorDialogProps) {
  const [name, setName] = useState(term?.name ?? "");
  const [startDate, setStartDate] = useState(term?.start_date ?? "");
  const [endDate, setEndDate] = useState(term?.end_date ?? "");
  const [isCurrent, setIsCurrent] = useState(
    term ? term.is_current : defaultIsCurrent,
  );

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!name.trim()) return;
    onSave({
      name: name.trim(),
      start_date: startDate || null,
      end_date: endDate || null,
      is_current: isCurrent,
    });
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>
            {term ? "Edit Academic Term" : "Add Academic Term"}
          </DialogTitle>
          <DialogDescription>
            Define the term label and date range used for multi-year survey
            imports and analytics.
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-1.5">
            <Label htmlFor="term-name">Term Name</Label>
            <Input
              id="term-name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g. Fall 2026"
              required
            />
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div className="space-y-1.5">
              <Label htmlFor="term-start-date">Start Date</Label>
              <Input
                id="term-start-date"
                type="date"
                value={startDate}
                onChange={(e) => setStartDate(e.target.value)}
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="term-end-date">End Date</Label>
              <Input
                id="term-end-date"
                type="date"
                value={endDate}
                onChange={(e) => setEndDate(e.target.value)}
              />
            </div>
          </div>

          <div className="flex items-center justify-between rounded-lg border border-border px-3.5 py-2.5">
            <div>
              <Label htmlFor="term-is-current" className="text-sm font-medium">
                Current Term
              </Label>
              <p className="text-xs text-muted-foreground">
                Sets this term as the default active period across dashboards.
              </p>
            </div>
            <Switch
              id="term-is-current"
              checked={isCurrent}
              onCheckedChange={setIsCurrent}
            />
          </div>

          <DialogFooter>
            <Button
              type="button"
              variant="outline"
              disabled={isSaving}
              onClick={() => onOpenChange(false)}
            >
              Cancel
            </Button>
            <Button type="submit" disabled={isSaving || !name.trim()}>
              {isSaving ? "Saving..." : term ? "Save Changes" : "Create Term"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
