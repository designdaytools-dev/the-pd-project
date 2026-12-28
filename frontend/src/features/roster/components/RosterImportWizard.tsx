import type { ChangeEvent } from "react";
import {
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  FileSpreadsheet,
  Upload,
} from "lucide-react";
import { PageHeader } from "@/components/PageHeader";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import type {
  RosterImportCommitResponse,
  RosterImportPreviewResponse,
} from "../api/roster-api";

export interface RosterImportWizardProps {
  selectedFile: File | null;
  preview: RosterImportPreviewResponse | null;
  commitResult: RosterImportCommitResponse | null;
  errorMessage: string | null;
  isPreviewing: boolean;
  isCommitting: boolean;
  onFileSelect: (file: File | null) => void;
  onPreview: () => void;
  onCommit: () => void;
  onReset: () => void;
  onBackToRoster: () => void;
}

export function RosterImportWizard({
  selectedFile,
  preview,
  commitResult,
  errorMessage,
  isPreviewing,
  isCommitting,
  onFileSelect,
  onPreview,
  onCommit,
  onReset,
  onBackToRoster,
}: RosterImportWizardProps) {
  function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0] ?? null;
    onFileSelect(file);
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Import Staff Roster"
        subtitle="Upload a CSV or Excel workbook to create or update staff members, divisions, departments, and supervisors."
        actions={
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={onBackToRoster}
            className="h-8 gap-1.5 rounded-md border-border text-sm text-muted-foreground"
          >
            <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
            Back to Staff Roster
          </Button>
        }
      />

      {errorMessage && (
        <div
          role="alert"
          className="flex items-start gap-2.5 rounded-xl border border-destructive/30 bg-destructive/10 p-4 text-sm text-destructive"
        >
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
          <p>{errorMessage}</p>
        </div>
      )}

      {commitResult && (
        <div className="space-y-4 rounded-xl border border-border bg-card p-6 shadow-xs">
          <div className="flex items-center gap-3">
            <span className="flex h-10 w-10 items-center justify-center rounded-full bg-success-subtle text-success">
              <CheckCircle2 className="h-5 w-5" aria-hidden="true" />
            </span>
            <div>
              <h2 className="text-lg font-medium text-foreground">
                Roster import complete
              </h2>
              <p className="text-sm text-muted-foreground">
                {commitResult.created} created · {commitResult.updated} updated ·{" "}
                {commitResult.skipped} skipped ·{" "}
                {commitResult.supervisors_linked} supervisors linked
              </p>
            </div>
          </div>

          <div className="flex flex-wrap gap-2">
            <Button type="button" onClick={onBackToRoster}>
              View Staff Roster
            </Button>
            <Button type="button" variant="outline" onClick={onReset}>
              Import Another File
            </Button>
          </div>
        </div>
      )}

      {!commitResult && !preview && (
        <div className="space-y-5 rounded-xl border border-border bg-card p-6 shadow-xs">
          <div className="flex items-center gap-3">
            <span className="flex h-10 w-10 items-center justify-center rounded-lg bg-primary/10 text-primary">
              <FileSpreadsheet className="h-5 w-5" aria-hidden="true" />
            </span>
            <div>
              <h2 className="text-base font-medium text-foreground">
                Step 1: Choose a CSV or XLSX file
              </h2>
              <p className="text-sm text-muted-foreground">
                Columns like Email, Full Name, Role, Division, Department, and
                Supervisor Email are auto-mapped.
              </p>
            </div>
          </div>

          <div className="max-w-md space-y-2">
            <Label htmlFor="roster-file-input">Roster spreadsheet</Label>
            <Input
              id="roster-file-input"
              type="file"
              accept=".csv,.xlsx"
              onChange={handleFileChange}
            />
          </div>

          <Button
            type="button"
            disabled={!selectedFile || isPreviewing}
            onClick={onPreview}
            className="gap-2"
          >
            <Upload className="h-4 w-4" aria-hidden="true" />
            {isPreviewing ? "Analyzing file..." : "Preview Import"}
          </Button>
        </div>
      )}

      {!commitResult && preview && (
        <div className="space-y-5 rounded-xl border border-border bg-card p-6 shadow-xs">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-base font-medium text-foreground">
                Step 2: Review preview — {preview.filename}
              </h2>
              <p className="text-sm text-muted-foreground">
                {preview.valid_rows} valid rows · {preview.skipped_rows} skipped ·{" "}
                {preview.total_rows} total
              </p>
            </div>
            <div className="flex items-center gap-2">
              <Button
                type="button"
                variant="outline"
                onClick={onReset}
                disabled={isCommitting}
              >
                Start Over
              </Button>
              <Button
                type="button"
                onClick={onCommit}
                disabled={isCommitting || preview.valid_rows === 0}
              >
                {isCommitting ? "Importing..." : "Confirm & Import"}
              </Button>
            </div>
          </div>

          {preview.warnings.length > 0 && (
            <div className="space-y-1.5 rounded-lg bg-warning-subtle p-3.5 text-sm text-warning">
              <p className="font-medium">
                {preview.warnings.length} validation warning(s)
              </p>
              <ul className="list-disc space-y-0.5 pl-5 text-xs">
                {preview.warnings.slice(0, 5).map((warning, idx) => (
                  <li key={`${warning.row_number}-${warning.field}-${idx}`}>
                    Row {warning.row_number} ({warning.field}): {warning.message}
                  </li>
                ))}
              </ul>
            </div>
          )}

          <div className="overflow-hidden rounded-lg border border-border">
            <Table>
              <TableHeader>
                <TableRow className="bg-secondary/70 hover:bg-secondary/70">
                  <TableHead>Email</TableHead>
                  <TableHead>Name</TableHead>
                  <TableHead>Role</TableHead>
                  <TableHead>Department</TableHead>
                  <TableHead>Status</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {preview.sample_rows.map((row) => (
                  <TableRow key={row.row_number}>
                    <TableCell>{row.email || "—"}</TableCell>
                    <TableCell>{row.full_name || "—"}</TableCell>
                    <TableCell>{row.role || "Teacher"}</TableCell>
                    <TableCell>{row.department || "—"}</TableCell>
                    <TableCell>
                      <Badge
                        variant="secondary"
                        className={
                          row.will_skip
                            ? "bg-warning-subtle text-warning"
                            : "bg-success-subtle text-success"
                        }
                      >
                        {row.will_skip ? "Will skip" : "Ready"}
                      </Badge>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
        </div>
      )}
    </div>
  );
}
