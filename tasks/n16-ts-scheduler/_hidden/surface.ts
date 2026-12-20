import { scheduler } from "./scheduler.ts";
import type { Clock, Event, Job, Queue } from "./api.ts";

const makeQueue: (limit: number, clock: Clock, emit: (event: Event) => void) => Queue = scheduler;
declare const clock: Clock;
declare const job: Job;
const q = scheduler(2, clock, event => { const phase: Event[3] = event[3]; });
q.submit(job);
