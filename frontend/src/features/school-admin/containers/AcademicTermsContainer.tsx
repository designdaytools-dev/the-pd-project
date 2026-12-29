"use client";

import { useState } from "react";
import { AcademicTermsView } from "../components/AcademicTermsView";
import { SchoolSettingsQueryShell } from "../components/SchoolSettingsQueryShell";
import {
  useOrgStructureMutations,
  useSchoolAdminSettings,
} from "../hooks/use-school-admin";

export function AcademicTermsContainer() {
  const settingsQuery = useSchoolAdminSettings();
  const org = useOrgStructureMutations();
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const onError = (err: unknown) => {
    setErrorMessage(
      err instanceof Error ? err.message : "Unable to update academic term.",
    );
  };

  const isMutating =
    org.addTerm.isPending ||
    org.editTerm.isPending ||
    org.removeTerm.isPending;

  return (
    <SchoolSettingsQueryShell
      isLoading={settingsQuery.isLoading}
      isError={settingsQuery.isError}
      hasData={Boolean(settingsQuery.data)}
      onRetry={() => void settingsQuery.refetch()}
    >
      {settingsQuery.data && (
        <AcademicTermsView
          schoolName={settingsQuery.data.name}
          terms={settingsQuery.data.terms}
          isMutating={isMutating}
          errorMessage={errorMessage}
          onCreateTerm={(values, onDone) => {
            setErrorMessage(null);
            org.addTerm.mutate(values, { onSuccess: onDone, onError });
          }}
          onUpdateTerm={(termId, values, onDone) => {
            setErrorMessage(null);
            org.editTerm.mutate(
              { termId, payload: values },
              { onSuccess: onDone, onError },
            );
          }}
          onSetCurrentTerm={(termId) => {
            setErrorMessage(null);
            org.editTerm.mutate(
              { termId, payload: { is_current: true } },
              { onError },
            );
          }}
          onDeleteTerm={(termId) => {
            setErrorMessage(null);
            org.removeTerm.mutate(termId, { onError });
          }}
        />
      )}
    </SchoolSettingsQueryShell>
  );
}
