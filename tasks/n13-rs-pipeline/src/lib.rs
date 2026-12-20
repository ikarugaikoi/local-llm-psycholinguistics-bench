mod model;
pub use model::*;

pub fn run<I, J, O, E, P, A>(
    source: I,
    workers: usize,
    capacity: usize,
    prepare: P,
    analyze: A,
) -> Result<Vec<O>, Failure<E>>
where
    I: IntoIterator,
    P: FnMut(usize, I::Item) -> Result<J, E>,
    A: Fn(usize, J) -> Result<O, E> + Sync,
    J: Send,
    O: Send,
    E: Send,
{
    let _ = (source, workers, capacity, prepare, analyze);
    todo!()
}
