import { mountArchive } from "./archive.ts";
import { BrowserStation } from "./browser.ts";
import { BrowserTape, Journal } from "./journal.ts";
import { downloadRows } from "./export.ts";
import { formatMonitor } from "./monitor.ts";
import { loadSequence } from "./sequence.ts";
import { Session } from "./session.ts";

const el = (id: string) => {
  const node = document.getElementById(id);
  if (!node) throw new Error("Missing element " + id);
  return node;
};

const begin = el("begin") as HTMLButtonElement;
const booth = new BrowserStation(el("stage"));
const monitor = el("monitor");
const stop = el("stop") as HTMLButtonElement;
const save = el("save") as HTMLButtonElement;
let run: Session | undefined;
let journal: Journal | undefined;
let id = "";

begin.onclick = async () => {
  begin.disabled = true;
  try {
    const fetched = await fetch("pilot/list-A.tsv");
    if (!fetched.ok) throw new Error("Could not open pilot list");
    const deck = loadSequence(await fetched.text());
    id = crypto.randomUUID();
    const sink = new Journal(new BrowserTape(localStorage, id));
    sink.subscribe(() => { monitor.textContent = formatMonitor(sink.records()); });
    journal = sink;
    run = new Session(booth, sink, id, deck);
    run.start();
    save.disabled = false;
    stop.disabled = false;
  } catch (error) {
    el("stage").textContent = String(error);
    begin.disabled = false;
  }
};

stop.onclick = () => run?.stop();
save.onclick = () => {
  if (journal) downloadRows(journal.records(), id);
};

mountArchive(el("past"), localStorage);
