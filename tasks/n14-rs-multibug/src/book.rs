//! The primary table and its secondary index are committed as a unit.

use crate::index::Index;
use crate::report;
use crate::{Edit, Eye, Fixation, Id, Problem, Rejected, Span, Summary, Tick, Trial};
use std::collections::BTreeMap;

#[derive(Clone, Default)]
pub struct Book {
    rows: BTreeMap<Id, Fixation>,
    index: Index,
}

impl Book {
    pub fn new() -> Self {
        Self::default()
    }

    pub fn len(&self) -> usize {
        self.rows.len()
    }

    pub fn is_empty(&self) -> bool {
        self.rows.is_empty()
    }

    pub fn get(&self, id: Id) -> Option<&Fixation> {
        self.rows.get(&id)
    }

    /// Leave a rejected transaction available for correction in the editor.
    /// `at` identifies the first rejected edit in the submitted list.
    pub fn apply(&mut self, edits: &[Edit]) -> Result<(), Rejected> {
        let mut staged = self.clone();
        for (at, edit) in edits.iter().enumerate() {
            let result = match edit {
                Edit::Put(row) => staged.put(row),
                Edit::Remove(id) => staged.remove(*id),
            };
            result.map_err(|problem| Rejected { at, problem })?;
        }
        *self = staged;
        Ok(())
    }

    fn put(&mut self, row: &Fixation) -> Result<(), Problem> {
        if !row.span.valid() {
            return Err(Problem::EmptyOrReversed(row.id));
        }
        if let Some(previous) = self.rows.insert(row.id, row.clone()) {
            self.index
                .erase(row.trial, row.eye, previous.span.start, row.id);
        }
        self.index.insert(row);
        Ok(())
    }

    fn remove(&mut self, id: Id) -> Result<(), Problem> {
        let row = self.rows.remove(&id).ok_or(Problem::Missing(id))?;
        self.index.erase(row.trial, row.eye, row.span.start, id);
        Ok(())
    }

    fn gather(&self, candidates: Vec<Id>, keep: impl Fn(&Fixation) -> bool) -> Vec<Fixation> {
        let mut rows: Vec<_> = candidates
            .into_iter()
            .filter_map(|id| self.rows.get(&id))
            .filter(|row| keep(row))
            .cloned()
            .collect();
        report::chronological(&mut rows);
        rows
    }

    /// Return original records; clipping is a reporting operation.
    pub fn hits(&self, trial: Trial, eye: Option<Eye>, window: Span) -> Vec<Fixation> {
        if !window.valid() {
            return Vec::new();
        }
        let candidates = self.index.window(trial, eye, window);
        self.gather(candidates, |row| row.span.end > window.start)
    }

    pub fn at(&self, trial: Trial, eye: Option<Eye>, time: Tick) -> Vec<Fixation> {
        let candidates = self.index.instant(trial, eye, time);
        self.gather(candidates, |row| row.span.end > time)
    }

    pub fn summarize(&self, trial: Trial, eye: Option<Eye>, window: Span) -> Summary {
        let hits = self.hits(trial, eye, window);
        report::summarize(&hits, window)
    }

    /// Describe binocular availability for replay across the complete window.
    pub fn timeline(&self, trial: Trial, window: Span) -> Vec<crate::Segment> {
        let hits = self.hits(trial, None, window);
        report::timeline(&hits, window)
    }
}
