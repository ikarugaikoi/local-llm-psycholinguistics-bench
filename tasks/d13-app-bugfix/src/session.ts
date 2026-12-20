import type { Observation, Receipt, SessionLog, Station, Trial } from "./model.ts";
import { lexical } from "./lexical.ts";
import { reading } from "./reading.ts";

export class Session {
  private booth: Station;
  private journal: SessionLog;
  private id: string;
  private plan: readonly Trial[];
  private cursor = 0;
  private active = false;
  private started = false;
  private detach: (() => void) | undefined;

  constructor(booth: Station, journal: SessionLog, id: string, plan: readonly Trial[]) {
    this.booth = booth;
    this.journal = journal;
    this.id = id;
    this.plan = plan;
  }

  start() {
    if (this.started) return;
    this.started = true;
    this.mount();
  }

  stop() {
    if (!this.active) return;
    this.unmount();
    this.booth.show({ kind: "closed", reason: "stopped" });
  }

  private unmount() {
    this.active = false;
    this.detach?.();
    this.detach = undefined;
  }

  private mount() {
    if (this.cursor === this.plan.length) {
      this.booth.show({ kind: "closed", reason: "finished" });
      return;
    }
    this.active = true;
    const position = this.cursor;
    const trial = this.plan[position];
    const here = () => this.active && position === this.cursor;
    const record = (receipt: Receipt) => {
      if (!here()) return;
      const row: Observation = {
        session: this.id,
        ordinal: position + 1,
        item: trial.item,
        block: trial.block,
        practice: trial.practice,
        kind: trial.kind,
        ...receipt,
      };
      this.journal.append(row);
    };
    const finished = (receipt: Receipt) => {
      if (!here()) return;
      record(receipt);
      this.unmount();
      this.cursor += 1;
      this.mount();
    };

    const channel = { station: this.booth, observed: record, finished };
    this.detach = trial.kind === "lexical"
      ? lexical(trial, channel)
      : reading(trial, channel);
  }
}
