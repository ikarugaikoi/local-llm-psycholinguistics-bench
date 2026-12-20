module Grammar (Cat(..), Meaning(..), Entry(..), Lexicon) where

-- F result argument denotes result/argument; B result argument denotes result\argument.
data Cat = Atom String | F Cat Cat | B Cat Cat
  deriving (Eq, Ord, Show)

data Meaning = Lex String | Call Meaning Meaning | Compose Meaning Meaning | Raise Meaning
  deriving (Eq, Ord, Show)

data Entry = Entry Cat String
  deriving (Eq, Ord, Show)

type Lexicon = [(String, [Entry])]
