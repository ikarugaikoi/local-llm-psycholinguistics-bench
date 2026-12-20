#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Stage {
    Prepare,
    Analyze,
}

#[derive(Debug, PartialEq, Eq)]
pub struct Failure<E> {
    pub index: usize,
    pub stage: Stage,
    pub error: E,
}
