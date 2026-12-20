//! Value types used by the fixation book and the reporting layer.

/// The data feed assigns IDs across all trials and both eyes.
pub type Id = u64;
pub type Trial = u32;

/// Device timestamps use a signed microsecond clock. A trial can start
/// before the synchronization pulse that defines zero.
pub type Tick = i64;

#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub enum Eye {
    Left,
    Right,
}

impl Eye {
    pub(crate) fn slot(self) -> usize {
        match self {
            Eye::Left => 0,
            Eye::Right => 1,
        }
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Span {
    pub start: Tick,
    pub end: Tick,
}

impl Span {
    pub(crate) fn valid(self) -> bool {
        self.start < self.end
    }

    pub(crate) fn intersection(self, window: Self) -> Option<Self> {
        let clipped = Self {
            start: self.start.max(window.start),
            end: self.end.min(window.end),
        };
        clipped.valid().then_some(clipped)
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Fixation {
    pub id: Id,
    pub trial: Trial,
    pub eye: Eye,
    pub span: Span,
}

/// Corrections arrive from the annotation editor in submission order.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Edit {
    Put(Fixation),
    Remove(Id),
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Problem {
    EmptyOrReversed(Id),
    Missing(Id),
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Rejected {
    pub at: usize,
    pub problem: Problem,
}

/// Dwell time combines observations from both eyes if both are selected.
#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct Summary {
    pub hits: usize,
    pub dwell: [u128; 2],
    pub covered: u64,
    pub gaps: Vec<Span>,
}

/// Which eyes contributed at least one fixation in a timeline segment.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Eyes {
    Neither,
    Left,
    Right,
    Both,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Segment {
    pub span: Span,
    pub eyes: Eyes,
}
