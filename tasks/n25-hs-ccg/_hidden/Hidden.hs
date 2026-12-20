module Main where

import Chart (parse)
import Control.Exception (IOException, try)
import System.IO.Error (ioeGetErrorString)
import Control.Monad (unless)
import GeneratedCharts (randomCharts)
import Grammar
import System.Exit (die)

s, np, a, b, c, d, lifted :: Cat
s = Atom "S"
np = Atom "NP"
a = Atom "A"
b = Atom "B"
c = Atom "C"
d = Atom "D"
lifted = F s (B s np)

check :: String -> Lexicon -> Cat -> [String] -> [Meaning] -> IO ()
check label lx goal ws want = unless (parse lx goal ws == want) $ ioError (userError ("FAIL " ++ label))

demo :: String -> [[Cat]] -> Cat -> [Meaning] -> IO ()
demo label categories goal = check label lx goal wordsIn
  where
    wordsIn = take (length categories) (map (:[]) ['u'..'z'])
    lx = zipWith (\w cs -> (w,[Entry cat w | cat <- cs])) wordsIn categories

main :: IO ()
main = do
  let u = Lex "u"; v = Lex "v"; w = Lex "w"; z = Lex "x"
  results <- mapM try
    [ demo "normal form blocks composed function application" [[F a b],[F b c],[c]] a
        [Call u (Call v w)]
    , demo "normal form blocks left composition" [[F a b],[F b c],[F c d]] (F a d)
        [Compose u (Compose v w)]
    , check "merge all lexicon rows, canonical distinct meanings"
        [("が",[Entry np "z",Entry np "a"]),("が",[Entry np "b",Entry np "z"])]
        np ["が"] (map Lex ["a","b","z"])
    , demo "raised subject composes with a predicate missing its object"
        [[np],[F (B s np) a]] (F s a) [Compose (Raise u) v]
    , demo "raised item cannot finish" [[np]] lifted []
    , demo "ordinary lexical homograph can finish" [[np,lifted]] lifted [u]
    , demo "raised item cannot apply" [[np],[B s np]] s [Call v u]
    , demo "raised item cannot be a forward argument" [[F a lifted],[np]] a []
    , demo "raised item cannot be a backward argument" [[np],[B a lifted]] a []
    , demo "raised item cannot be right in composition" [[F a s],[np]] (F a (B s np)) []
    , demo "constructed NP cannot raise" [[F np a],[a],[F (B s np) b]] (F s b) []
    , demo "composed right operand to FA" [[F d (F a c)],[F a b],[F b c]] d
        [Call u (Compose v w)]
    , demo "backward application resets origin" [[F a b],[F b c],[B (F d a) (F a c)],[a]] d
        [Call (Call w (Compose u v)) z]
    , demo "both application bracketings survive" [[F a a],[a],[B a a]] a
        [Call u (Call w v), Call w (Call u v)]
    , check "duplicate readings from distinct categories"
        [("f",[Entry (F a b) "f", Entry (F a c) "f"]),
         ("x",[Entry b "x", Entry c "x"])] a ["f","x"] [Call (Lex "f") (Lex "x")]
    , check "unknown internal word" [("x",[Entry a "x"])] a ["x","?","x"] []
    , check "empty input" [] a [] []
    , check "chart shares empty spans" [("x",[Entry a "x"])] a (replicate 32 "x") []
    , randomCharts
    ] :: IO [Either IOException ()]
  case [ioeGetErrorString e | Left e <- results] of
    [] -> putStrLn "ALL PASS"
    failures -> die (unlines failures)
