import type { Observation } from "./model.ts";

const fields: (keyof Observation)[] = [
  "session", "block", "ordinal", "item", "kind", "practice",
  "answer", "correct", "rt", "regionTimes",
];

function escapeCell(value: unknown): string {
  if (value === null || value === undefined) return "";
  const text = Array.isArray(value) ? value.join("|") : String(value);
  if (/[",\r\n]/.test(text)) return '"' + text.replaceAll('"', '""') + '"';
  return text;
}

export function exportRows(rows: readonly Observation[]): string {
  const lines = [fields.join(",")];
  for (const row of rows) {
    lines.push(fields.map(field => escapeCell(row[field])).join(","));
  }
  return lines.join("\r\n") + "\r\n";
}

export function downloadRows(rows: readonly Observation[], name: string) {
  const file = new Blob([exportRows(rows)], { type: "text/csv;charset=utf-8" });
  const address = URL.createObjectURL(file);
  const link = document.createElement("a");
  link.href = address;
  link.download = name + ".csv";
  link.click();
  setTimeout(() => URL.revokeObjectURL(address), 0);
}
