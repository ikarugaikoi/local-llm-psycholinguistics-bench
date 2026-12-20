export interface Clock {
  now(): number;
  after(delay: number, callback: () => void): () => void;
}

export interface Job {
  id: string;
  priority: number;
  retries: number;
  backoff: number;
  timeout: number;
  signal?: AbortSignal;
  work(attempt: number, signal: AbortSignal): Promise<void>;
}

export type Event = [time: number, id: string, attempt: number,
  phase: "start" | "ok" | "error" | "timeout" | "cancel"];
export interface Queue {
  submit(job: Job): void;
}
