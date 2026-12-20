#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Token {
    pub start: usize,
    pub end: usize,
    pub entry: Option<usize>,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Path {
    pub cost: i64,
    pub tokens: Vec<Token>,
}
