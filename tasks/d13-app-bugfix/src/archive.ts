import { readTape } from "./journal.ts";
import { formatMonitor } from "./monitor.ts";
import { downloadRows } from "./export.ts";
import type { Observation } from "./model.ts";

interface Store {
  length: number;
  key(index: number): string | null;
  getItem(name: string): string | null;
}

// Operators sometimes reload after the participant closes the last screen.
// The browser archive is an inspection interface to the original append tape.
export function sessionNames(store: Store): string[] {
  const names: string[] = [];
  for (let i = 0; i < store.length; i++) {
    const key = store.key(i);
    if (key?.startsWith("booth/") && key.length > "booth/".length) {
      names.push(key.slice("booth/".length));
    }
  }
  return names.sort();
}

export function reopen(store: Store, name: string): Observation[] {
  const raw = store.getItem("booth/" + name);
  if (raw === null) throw new Error("Session missing from this browser");
  return readTape(raw);
}

export function mountArchive(host: HTMLElement, store: Store) {
  const select = document.createElement("select");
  select.setAttribute("aria-label", "記録");
  const refresh = document.createElement("button");
  refresh.textContent = "一覧を更新";
  const preview = document.createElement("pre");
  const exportButton = document.createElement("button");
  exportButton.textContent = "選択した記録を保存";

  function inspect() {
    exportButton.disabled = true;
    preview.textContent = "";
    if (!select.value) return;
    try {
      const rows = reopen(store, select.value);
      preview.textContent = formatMonitor(rows);
      exportButton.disabled = false;
    } catch (error) {
      preview.textContent = String(error);
    }
  }

  function refill() {
    const previous = select.value;
    select.replaceChildren();
    for (const name of sessionNames(store)) {
      const option = document.createElement("option");
      option.value = name;
      option.textContent = name;
      select.append(option);
    }
    if ([...select.options].some(option => option.value === previous)) {
      select.value = previous;
    }
    inspect();
  }

  refresh.onclick = refill;
  select.onchange = inspect;
  exportButton.onclick = () => {
    try {
      downloadRows(reopen(store, select.value), select.value);
    } catch (error) {
      preview.textContent = String(error);
    }
  };

  host.append(refresh, select, preview, exportButton);
  refill();
}
