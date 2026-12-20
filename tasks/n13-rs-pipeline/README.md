# Ordered trial pipeline

Each input is a reading trial. Preparing a trial advances a caller-owned
decoder. Several prepared trials can then be analyzed at the same time.
Implement `run` in `src/lib.rs` with safe Rust, standard threads and channels.
Keep the types in `src/model.rs`, Cargo files and tests intact. Run
`cargo test --offline --test visible -- --nocapture`.

```rust
pub fn run<I, J, O, E, P, A>(
    source: I, workers: usize, capacity: usize, prepare: P, analyze: A,
) -> Result<Vec<O>, Failure<E>>
where
    I: IntoIterator,
    P: FnMut(usize, I::Item) -> Result<J, E>,
    A: Fn(usize, J) -> Result<O, E> + Sync,
    J: Send, O: Send, E: Send
```

* Iterate and call `prepare(index, item)` on the thread calling `run`, once per
  admitted item in input order. Indices start at zero. A prepared value goes
  to `analyze(index, value)` at most once. An input or closure may borrow from
  the caller. Input items may be thread-local. No type requires cloning.
* Use a dedicated pool of at most `workers` worker threads for the entire call.
  All analysis happens on those threads. With enough ready independent jobs,
  all workers must be able to enter analysis concurrently, even at capacity
  zero. Reuse the pool, and join every thread before returning on every result.
  Worker thread-local destructors must have finished when the caller regains control.
  Callbacks do not panic. The editor supports 1 through 16 workers and capacities from 0 through 64.
* Bound the work handoff with capacity `capacity` (zero means rendezvous).
  Also enforce an end-to-end window of `workers + capacity`. Before polling for item `i` (including a possible end-of-input
  poll), every item with index **at most** `i - (workers + capacity)` must
  have completed analysis successfully. Treat a negative cutoff as empty.
  An early unfinished item thus limits how far the decoder can advance,
  even if later jobs finish quickly. Never poll again after the first `None`.
* On success return one analysis output per input, in input order. The source
  may be empty. On failure return the original error value with its stage and
  index. Choose the **lowest failing input index** as in a serial run, even
  when another failure becomes known first. A prepare failure precludes
  analysis of that item and preparation of every later item.
* After an analysis error reaches the coordinator, stop admitting work. Jobs
  already admitted above the eventual failing index may finish or be skipped.
  An unbounded input with a failing finite prefix must return. All callbacks
  at indices preceding the reported failure must have completed successfully.

The grader checks `Cargo.toml`, `Cargo.lock` and `src/model.rs` byte for byte.
