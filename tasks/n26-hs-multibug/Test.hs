module Main where

import Report
import TapeTypes
import System.Exit (die)

ck :: (Eq a, Show a) => String -> a -> a -> IO ()
ck label' got want =
  if got == want then pure () else die ("FAIL " ++ label' ++ " got " ++ show got)

main :: IO ()
main = do
  let hdr = "participant\ttrial\tonset\tduration\tx\n"
      front = Region "前" 0 4
      layout = [front, Region "後" 4 8]
      trial = Trial (Key "p" 1)
      rows = "p\t1\t8\t3\t4\np\t1\t1\t9\t1\n"
  ck "header" (analyze layout "") (Left BadHeader)
  ck "missing column" (analyze layout (hdr ++ "p\t1\t0\t2\n")) (Left (BadRow 2 Arity))
  ck "interior visit" (analyze [front] (hdr ++ "p\t01\t1\t9\t2"))
    (Right [trial [Measure "前" 1 9 (Just 9) Nothing 1]])
  ck "adjacent display columns" (analyze layout (hdr ++ rows))
    (Right [trial [Measure "前" 1 9 (Just 9) (Just 9) 1,
                   Measure "後" 1 3 (Just 3) Nothing 1]])
  putStrLn "ALL PASS"
