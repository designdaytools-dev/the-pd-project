"use client";

import { useState } from "react";
import { OrganizationView } from "../components/OrganizationView";
import { SchoolSettingsQueryShell } from "../components/SchoolSettingsQueryShell";
import {
  useOrgStructureMutations,
  useSchoolAdminSettings,
} from "../hooks/use-school-admin";

export function OrganizationContainer() {
  const settingsQuery = useSchoolAdminSettings();
  const org = useOrgStructureMutations();
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const onError = (err: unknown) => {
    setErrorMessage(
      err instanceof Error ? err.message : "Unable to update organization.",
    );
  };

  const isMutating =
    org.addDivision.isPending ||
    org.removeDivision.isPending ||
    org.addDepartment.isPending ||
    org.removeDepartment.isPending;

  return (
    <SchoolSettingsQueryShell
      isLoading={settingsQuery.isLoading}
      isError={settingsQuery.isError}
      hasData={Boolean(settingsQuery.data)}
      onRetry={() => void settingsQuery.refetch()}
    >
      {settingsQuery.data && (
        <OrganizationView
          schoolName={settingsQuery.data.name}
          divisions={settingsQuery.data.divisions}
          departments={settingsQuery.data.departments}
          isMutating={isMutating}
          errorMessage={errorMessage}
          onAddDivision={(name) => {
            setErrorMessage(null);
            org.addDivision.mutate(name, { onError });
          }}
          onDeleteDivision={(id) => {
            setErrorMessage(null);
            org.removeDivision.mutate(id, { onError });
          }}
          onAddDepartment={(name) => {
            setErrorMessage(null);
            org.addDepartment.mutate(name, { onError });
          }}
          onDeleteDepartment={(id) => {
            setErrorMessage(null);
            org.removeDepartment.mutate(id, { onError });
          }}
        />
      )}
    </SchoolSettingsQueryShell>
  );
}
