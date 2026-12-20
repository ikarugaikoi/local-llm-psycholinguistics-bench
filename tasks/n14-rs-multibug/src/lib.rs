//! An in-memory ledger of corrected binocular fixation annotations.
//!
//! Each book owns the current version of its records. Queries return owned
//! rows for use by a replay client. Times are device ticks relative to a
//! synchronization event.
//!
//! An editor can apply several dependent corrections at once, including a
//! move to a different eye or trial. A report uses only committed records.
//!
//! # Editing a replay
//!
//! A correction batch can refer to an ID introduced earlier in the same
//! batch. The client can keep the original book to replay the earlier state.
//!
//! ```
//! use fixation_book::{Book, Edit, Eye, Fixation, Span};
//!
//! let annotation = Fixation {
//!     id: 31,
//!     trial: 5,
//!     eye: Eye::Left,
//!     span: Span { start: -2, end: 8 },
//! };
//! let mut book = Book::new();
//! book.apply(&[Edit::Put(annotation.clone())]).unwrap();
//! let earlier = book.clone();
//! let mut corrected = annotation.clone();
//! corrected.span.start = 1;
//! book.apply(&[Edit::Remove(31), Edit::Put(corrected.clone())]).unwrap();
//! assert_eq!(earlier.get(31), Some(&annotation));
//! assert_eq!(book.get(31), Some(&corrected));
//! ```
//!
//! # Reading dwell time
//!
//! The report counts the contribution from each eye. The replay client
//! uses the union when displaying elapsed time on the trial clock.
//!
//! ```
//! use fixation_book::{Book, Edit, Eye, Fixation, Span};
//!
//! let mut book = Book::new();
//! let window = Span { start: 0, end: 12 };
//! let edits = [
//!     Edit::Put(Fixation {
//!         id: 1, trial: 9, eye: Eye::Left,
//!         span: Span { start: -2, end: 6 },
//!     }),
//!     Edit::Put(Fixation {
//!         id: 2, trial: 9, eye: Eye::Right,
//!         span: Span { start: 4, end: 9 },
//!     }),
//! ];
//! book.apply(&edits).unwrap();
//! let report = book.summarize(9, None, window);
//! assert_eq!(report.dwell, [6, 5]);
//! assert_eq!(report.covered, 9);
//! assert_eq!(report.gaps, [Span { start: 9, end: 12 }]);
//! ```

mod book;
mod index;
mod model;
mod report;

pub use book::Book;
pub use model::{
    Edit, Eye, Eyes, Fixation, Id, Problem, Rejected, Segment, Span, Summary, Tick, Trial,
};
