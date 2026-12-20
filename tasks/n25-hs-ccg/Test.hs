module Main where

import Chart
import Grammar
import System.Exit (die)

main :: IO ()
main = do
  let s = Atom "S"
      np = Atom "NP"
      lx = [("太郎",[Entry np "taro"]), ("来た",[Entry (B s np) "arrived"]),
            ("読む",[Entry (F s np) "read"]), ("属格",[Entry (F np (Atom "N")) "gen"])]
      test label goal ws want =
        if parse lx goal ws == want then pure () else die ("FAIL " ++ label)
  test "singleton" np ["太郎"] [Lex "taro"]
  test "subject before predicate" s ["太郎","来た"] [Call (Lex "arrived") (Lex "taro")]
  test "forward application" s ["読む","太郎"] [Call (Lex "read") (Lex "taro")]
  test "unsaturated composition" (F s (Atom "N")) ["読む","属格"] [Compose (Lex "read") (Lex "gen")]
  test "unknown word" s ["彼女","来た"] []
  putStrLn "ALL PASS"
