//! Convert chronological records to clipped dwell and coverage statistics.

use crate::{Fixation, Span, Summary, Tick};

pub(crate) fn chronological(rows: &mut [Fixation]) {
    rows.sort_unstable_by_key(|row| (row.span.start, row.id, row.span.end));
}

/// Called only with monotonically ordered endpoints.
fn duration(start: Tick, end: Tick) -> u64 {
    end.saturating_sub(start) as u64
}

/// Spans arrive sorted by their original start. Clipping against a fixed
/// left boundary preserves that ordering.
struct Coverage {
    cursor: Tick,
    limit: Tick,
    covered: u64,
    gaps: Vec<Span>,
}

impl Coverage {
    fn new(window: Span) -> Self {
        Self {
            cursor: window.start,
            limit: window.end,
            covered: 0,
            gaps: Vec::new(),
        }
    }

    fn visit(&mut self, span: Span) {
        if span.start > self.cursor {
            self.gaps.push(Span {
                start: self.cursor,
                end: span.start,
            });
        }
        let fresh_start = self.cursor.max(span.start);
        if span.end > fresh_start {
            self.covered += duration(fresh_start, span.end);
        }
        self.cursor = self.cursor.max(span.end);
    }

    fn finish(mut self) -> (u64, Vec<Span>) {
        if self.cursor < self.limit {
            self.gaps.push(Span {
                start: self.cursor,
                end: self.limit,
            });
        }
        (self.covered, self.gaps)
    }
}

pub(crate) fn summarize(rows: &[Fixation], window: Span) -> Summary {
    if !window.valid() {
        return Summary::default();
    }
    let mut coverage = Coverage::new(window);
    let mut summary = Summary::default();
    for row in rows {
        if let Some(span) = row.span.intersection(window) {
            let slot = row.eye.slot();
            summary.hits += 1;
            summary.dwell[slot] += u128::from(duration(span.start, span.end));
            coverage.visit(span);
        }
    }
    (summary.covered, summary.gaps) = coverage.finish();
    summary
}

/// Track counts per eye: the end of one fixation need not deactivate its eye.
#[derive(Clone, Copy, Default)]
struct Change {
    starts: [usize; 2],
    ends: [usize; 2],
}

impl Change {
    fn apply(self, active: &mut [usize; 2]) {
        for (i, count) in active.iter_mut().enumerate() {
            *count -= self.ends[i];
            *count += self.starts[i];
        }
    }
}

fn eyes(active: [usize; 2]) -> crate::Eyes {
    match (active[0] > 0, active[1] > 0) {
        (false, false) => crate::Eyes::Neither,
        (true, false) => crate::Eyes::Left,
        (false, true) => crate::Eyes::Right,
        (true, true) => crate::Eyes::Both,
    }
}

fn append_segment(result: &mut Vec<crate::Segment>, start: Tick, end: Tick, eyes: crate::Eyes) {
    if start == end {
        return;
    }
    if let Some(previous) = result.last_mut() {
        if previous.eyes == eyes {
            previous.span.end = end;
            return;
        }
    }
    result.push(crate::Segment {
        span: Span { start, end },
        eyes,
    });
}

pub(crate) fn timeline(rows: &[Fixation], window: Span) -> Vec<crate::Segment> {
    use std::collections::BTreeMap;

    if !window.valid() {
        return Vec::new();
    }
    let mut changes: BTreeMap<Tick, Change> = BTreeMap::new();
    for row in rows {
        if let Some(span) = row.span.intersection(window) {
            let side = row.eye.slot();
            changes.entry(span.start).or_default().starts[side] += 1;
            changes.entry(span.end).or_default().ends[side] += 1;
        }
    }
    let mut segments = Vec::new();
    let mut last = window.start;
    let mut active = [0; 2];
    for (tick, change) in changes {
        append_segment(&mut segments, last, tick, eyes(active));
        change.apply(&mut active);
        last = tick;
    }
    append_segment(&mut segments, last, window.end, eyes(active));
    segments
}
