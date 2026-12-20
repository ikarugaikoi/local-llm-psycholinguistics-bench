use std::borrow::Cow;

#[derive(Debug, PartialEq, Eq)]
pub struct Row<'a> {
    pub line: usize,
    pub key: &'a str,
    pub form: Cow<'a, str>,
    pub tag: Cow<'a, str>,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Kind {
    EmptyKey,
    Quote,
    Escape,
    Unclosed,
    AfterQuote,
    Carriage,
    Missing,
    Extra,
}

#[derive(Debug, PartialEq, Eq)]
pub struct Error {
    pub line: usize,
    pub column: usize,
    pub kind: Kind,
}
