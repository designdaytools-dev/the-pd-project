import type { ComboboxOption } from "@/components/SearchableCombobox";

export const FALLBACK_TIMEZONES: readonly string[] = [
  "UTC",
  "America/New_York",
  "America/Chicago",
  "America/Denver",
  "America/Phoenix",
  "America/Los_Angeles",
  "America/Anchorage",
  "Pacific/Honolulu",
  "America/Toronto",
  "America/Vancouver",
  "America/Mexico_City",
  "America/Sao_Paulo",
  "Europe/London",
  "Europe/Dublin",
  "Europe/Paris",
  "Europe/Berlin",
  "Europe/Madrid",
  "Europe/Zurich",
  "Asia/Dubai",
  "Asia/Kolkata",
  "Asia/Singapore",
  "Asia/Tokyo",
  "Asia/Seoul",
  "Asia/Shanghai",
  "Australia/Sydney",
  "Pacific/Auckland",
];

function formatUtcOffset(timeZone: string, referenceDate: Date): string {
  try {
    const parts = new Intl.DateTimeFormat("en-US", {
      timeZone,
      timeZoneName: "shortOffset",
    }).formatToParts(referenceDate);
    const raw = parts.find((p) => p.type === "timeZoneName")?.value ?? "";
    if (!raw || raw === "GMT" || raw === "UTC") return "UTC+00:00";
    const match = /^GMT([+-])(\d{1,2})(?::?(\d{2}))?$/.exec(raw);
    if (!match) return raw.replace(/^GMT/, "UTC");
    const [, sign, hours, minutes = "00"] = match;
    return `UTC${sign}${hours.padStart(2, "0")}:${minutes}`;
  } catch {
    return "";
  }
}

export function listSupportedTimezones(
  supportedValuesOf?: (key: string) => string[],
): string[] {
  const resolver =
    supportedValuesOf ??
    (typeof Intl !== "undefined" && "supportedValuesOf" in Intl
      ? (Intl as typeof Intl & { supportedValuesOf: (key: string) => string[] })
          .supportedValuesOf
      : undefined);

  if (resolver) {
    try {
      const values = resolver("timeZone");
      if (Array.isArray(values) && values.length > 0) {
        return values.includes("UTC") ? values : ["UTC", ...values];
      }
    } catch {
      // Fall back to curated IANA list when runtime lacks timeZone support.
    }
  }
  return [...FALLBACK_TIMEZONES];
}

export function buildTimezoneOptions(
  timezones: readonly string[],
  referenceDate: Date,
  currentTimezone?: string,
): ComboboxOption[] {
  const normalized = currentTimezone?.trim();
  const seen = new Set<string>();
  const ordered: string[] = [];

  if (normalized && !timezones.includes(normalized)) {
    seen.add(normalized);
    ordered.push(normalized);
  }

  for (const tz of timezones) {
    if (!seen.has(tz)) {
      seen.add(tz);
      ordered.push(tz);
    }
  }

  return ordered.map((tz) => {
    const offset = formatUtcOffset(tz, referenceDate);
    return {
      value: tz,
      label: tz,
      description: offset || undefined,
    };
  });
}

let cachedBaseOptions: ComboboxOption[] | null = null;

export function getTimezoneOptions(currentTimezone?: string): ComboboxOption[] {
  if (!cachedBaseOptions) {
    cachedBaseOptions = buildTimezoneOptions(
      listSupportedTimezones(),
      new Date(),
    );
  }
  const normalized = currentTimezone?.trim();
  if (!normalized || cachedBaseOptions.some((o) => o.value === normalized)) {
    return cachedBaseOptions;
  }
  return [
    { value: normalized, label: normalized },
    ...cachedBaseOptions,
  ];
}
