//! Secondary start-time index. IDs in a bucket refer to the rows owned by Book.

use crate::{Eye, Fixation, Id, Span, Tick, Trial};
use std::collections::{BTreeMap, BTreeSet};

type Track = (Trial, Eye);
type Start = (Tick, Id);
type Bucket = BTreeSet<Start>;

#[derive(Default, Clone)]
pub(crate) struct Index {
    tracks: BTreeMap<Track, Bucket>,
}

impl Index {
    pub(crate) fn insert(&mut self, row: &Fixation) {
        let track = (row.trial, row.eye);
        let key = (row.span.start, row.id);
        self.tracks.entry(track).or_default().insert(key);
    }

    pub(crate) fn erase(&mut self, trial: Trial, eye: Eye, start: Tick, id: Id) {
        let track = (trial, eye);
        if let Some(bucket) = self.tracks.get_mut(&track) {
            bucket.remove(&(start, id));
            if bucket.is_empty() {
                self.tracks.remove(&track);
            }
        }
    }

    fn for_selected(&self, trial: Trial, eye: Option<Eye>, mut visit: impl FnMut(&Bucket)) {
        for side in [Eye::Left, Eye::Right] {
            if eye.is_some_and(|requested| requested != side) {
                continue;
            }
            if let Some(bucket) = self.tracks.get(&(trial, side)) {
                visit(bucket);
            }
        }
    }

    /// The row owner checks the end time of each candidate.
    pub(crate) fn window(&self, trial: Trial, eye: Option<Eye>, window: Span) -> Vec<Id> {
        let mut ids = Vec::new();
        self.for_selected(trial, eye, |bucket| {
            ids.extend(bucket.range(..=(window.end, Id::MAX)).map(|&(_, id)| id));
        });
        ids
    }

    pub(crate) fn instant(&self, trial: Trial, eye: Option<Eye>, time: Tick) -> Vec<Id> {
        let mut ids = Vec::new();
        self.for_selected(trial, eye, |bucket| {
            ids.extend(bucket.range(..=(time, Id::MAX)).map(|&(_, id)| id));
        });
        ids
    }
}
