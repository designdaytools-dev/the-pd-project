"use client";

import { useMemo, useState } from "react";
import { SchoolSettingsQueryShell } from "../components/SchoolSettingsQueryShell";
import { SchoolSettingsView } from "../components/SchoolSettingsView";
import {
  useSchoolAdminSettings,
  useUpdateSchoolAdminSettings,
} from "../hooks/use-school-admin";
import { getTimezoneOptions } from "../model/timezones";

export function SchoolSettingsContainer() {
  const settingsQuery = useSchoolAdminSettings();
  const saveMutation = useUpdateSchoolAdminSettings();
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const savedTimezone = settingsQuery.data?.timezone;
  const timezoneOptions = useMemo(
    () => getTimezoneOptions(savedTimezone),
    [savedTimezone],
  );

  return (
    <SchoolSettingsQueryShell
      isLoading={settingsQuery.isLoading}
      isError={settingsQuery.isError}
      hasData={Boolean(settingsQuery.data)}
      onRetry={() => void settingsQuery.refetch()}
    >
      {settingsQuery.data && (
        <SchoolSettingsView
          key={settingsQuery.dataUpdatedAt}
          settings={settingsQuery.data}
          timezoneOptions={timezoneOptions}
          isSaving={saveMutation.isPending}
          statusMessage={statusMessage}
          errorMessage={errorMessage}
          onSave={(payload) => {
            setErrorMessage(null);
            setStatusMessage(null);
            saveMutation.mutate(payload, {
              onSuccess: () => setStatusMessage("School settings saved."),
              onError: (err) => {
                setStatusMessage(null);
                setErrorMessage(
                  err instanceof Error
                    ? err.message
                    : "Unable to save school settings.",
                );
              },
            });
          }}
        />
      )}
    </SchoolSettingsQueryShell>
  );
}
