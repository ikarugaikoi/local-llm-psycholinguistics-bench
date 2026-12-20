import type { Clock, Queue, Event } from "./api.ts";

export function scheduler(_limit: number, _clock: Clock, _emit: (event: Event) => void): Queue {
  return { submit() { throw new Error("implement scheduler"); } };
}
