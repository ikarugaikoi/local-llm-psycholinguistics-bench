# Trial import queue

Implement `scheduler(limit, clock, emit)` in `scheduler.ts`, using the fixed interfaces in `api.ts`. The importer can keep multiple asynchronous jobs running while failed jobs wait for a scanner to recover. Run `node visible.mjs`. Keep `api.ts`, the config and tests intact.

## Dispatch

`submit(job)` admits a job synchronously. Whenever a slot is free, start the ready job with largest numeric priority, breaking ties by **original submission order** (including awakened retries). Never preempt. Drain available slots immediately on submission, attempt completion, cancellation or retry wake-up. A sleeping job holds no slot. Each call to `scheduler` creates an independent queue. Limits, timeouts and attempt numbers are positive integers. Priorities are signed integers. Retries, delays and clock times are nonnegative integers. All computed times are safe integers. IDs are unique per queue.

Emit tuples `[clock.now(), id, attempt, phase]` in execution order. Attempts are one-based. Before calling `work(attempt, signal)`, emit `start` and register the timeout for that attempt. Supply a fresh, initially live AbortSignal on every start. A returned promise's fulfillment emits `ok`, rejection emits `error`, and a synchronous throw emits `error` immediately. Finish handling that outcome (including emitting it) before dispatching the next job. Observers only record events. Work may schedule clock callbacks and observe its signal, but never calls submit or aborts the external controller reentrantly.

## Deadlines and retries

Use only the injected clock for scheduling. `after(delay, callback)` returns an idempotent cancellation function. The driver delivers timers in ascending due time, then registration order. It drains promise microtasks before advancing and after **each individual callback**, even at equal times. Do not coalesce simultaneous wake-ups. No artificial dispatch timer or batching turn.

When an attempt reaches its timeout, abort its work signal, emit `timeout` and treat the attempt as failed. At an exact tie with a work timer created in that attempt, the timeout wins. Ignore later outcomes of a timed-out or cancelled attempt, even while its retry is already running. Normal fulfillment/rejection leaves its signal live. Disarm unused timers.

If attempt `n` fails by rejection, throw or timeout and `n <= retries`, register a wake-up for `backoff * 2**(n-1)` ticks from the failure, before dispatching more work. Use a timer even for delay zero. At delivery it becomes ready and competes for a slot. After success or exhausted retries the job is terminal. There is no separate retry or terminal event.

## External cancellation

The optional job signal cancels a job synchronously in any live state. Abort running work, disarm the job's scheduler timers, emit one `cancel` and release any slot before dispatch. Use the last started attempt number, or 0 if never started. A pre-aborted job emits only `cancel` with attempt 0. External abortion after any terminal event has no effect. Timers installed by work belong to work and may still fire.
