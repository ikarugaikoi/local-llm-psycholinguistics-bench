module Main where

import Control.Exception (IOException, try)
import System.IO.Error (ioeGetErrorString)
import Control.Monad (forM_, unless)
import Data.List (intercalate)
import RecordingOracle (expected, generated, render)
import Decode (decode)
import LongForm (exportTSV, exportQC)
import Measures (measureTrial)
import Regions (locate, validate)
import Report (analyze)
import TapeTypes
import System.Exit (die)

header :: String
header = "participant\ttrial\tonset\tduration\tx"

ck :: (Eq a, Show a) => String -> a -> a -> IO ()
ck name got want = unless (got == want) $
  ioError (userError ("FAIL " ++ name ++ " got " ++ take 160 (show got) ++ " expected " ++ take 160 (show want)))

diagnostics :: IO ()
diagnostics = do
  let bad name xs field = ck name (decode (unlines [header,"",intercalate "\t" xs]))
                                 (Left (BadRow 3 field))
      ok = ["p","0","1","9","3"]
  bad "numeric prefix is not a trial id" ["p","12a","1","9","3"] TrialId
  bad "decimal onset" ["p","2","9.3","1","."] Onset
  bad "duration suffix" ["p","2","9","10ms","."] Duration
  bad "junk after negative coordinate" ["p","2","9","10","-4x"] Column
  forM_ [""," 0","０","-2","+3","2 "] $ \s ->
    bad "unsigned grammar" ["p",s,"0","1","-1"] TrialId
  forM_ ["","+", "-", "--3", "+2", "１", "1.2"] $ \s ->
    bad "signed grammar" ["p","0","0","9",s] Column
  bad "trailing empty field" ["p","0","1","10",""] Column
  bad "duration positive" ["p","1","1","000","."] Duration
  bad "arity before field checks" ("" : ok) Arity
  bad "participant before trial" ["","z","","",""] Participant
  bad "trial before onset" ["p","-","z","0","?"] TrialId
  bad "onset before duration" ["p","1","+1","0","?"] Onset
  bad "duration before column" ["p","1","0","0","?"] Duration
  ck "layout before header" (analyze [Region "x" 0 0] "") (Left (BadLayout 0))
  ck "whitespace row is not blank" (decode (header ++ "\n \n")) (Left (BadRow 2 Arity))
  ck "first physical line" (decode ("\n" ++ header)) (Left BadHeader)
  ck "different header" (decode "participant\ttrial\tduration\tonset\tx") (Left BadHeader)
  ck "first bad physical row" (decode (unlines [header,"p\t0\t0\t0\t.","bad"]))
    (Left (BadRow 2 Duration))
  let big = 10^(28::Int)
      raw = header ++ "\r\n\r\n p \t0002\t" ++ show big ++ "\t0007\t-0\r\n p \t2\t0\t1\t."
  ck "physical order CRLF leading zeroes and big clock" (decode raw)
    (Right [Sample (Key " p " 2) big 7 (Just 0),Sample (Key " p " 2) 0 1 Nothing])

geometry :: IO ()
geometry = do
  let rs = [Region "outer" (-2) 10,Region "small" 2 5,Region "alias" 3 6,Region "left" (-5) (-2)]
  ck "width and shared right edges" (map (locate rs . Just) [-6,-5,-3,-2,2,3,5,6,10])
    [Nothing,Just 3,Just 3,Just 0,Just 1,Just 1,Just 2,Just 0,Nothing]
  ck "dot" (locate rs Nothing) Nothing
  ck "duplicate label" (validate (rs ++ [Region "small" 1 2])) (Left (BadLayout 4))
  ck "empty label" (validate [Region "" 1 2]) (Left (BadLayout 0))
  ck "inverted range" (validate [Region "a" 1 2,Region "b" 4 2]) (Left (BadLayout 1))
  ck "empty trial layout" (analyze [] (header ++ "\np\t9\t0\t7\t4"))
    (Right [Trial (Key "p" 9) []])
  ck "header only" (analyze rs header) (Right [])

special :: IO ()
special = do
  let rs = [Region "左" 0 3,Region "中" 3 6,Region "右" 6 9]
      k = Key "p" 1
      make (t,d,x) = Sample k t d x
      visits = map make [(0,10,Just 4),(1,7,Just 1),(2,3,Just 4),(3,4,Just 7)]
      want = [Measure "左" 1 7 Nothing Nothing 1, Measure "中" 2 13 (Just 10) (Just 20) 2,
              Measure "右" 1 4 (Just 4) Nothing 1]
  ck "go-past includes intervening regressions" (measureTrial rs visits) want
  let sameClock = map make [(1,9,Just 1),(1,7,Just 4),(0,11,Nothing)]
      raw = unlines (header : map render sameClock)
  ck "equal onset retains file order" (analyze rs raw) (Right (expected rs sameClock))
  let masked = map make [(0,1,Just 1),(1,9,Nothing),(2,7,Just 99),(3,2,Just 2),(4,4,Just 7)]
  ck "misses do not end visits" (analyze rs (unlines (header : map render masked)))
    (Right [Trial k [Measure "左" 2 3 (Just 3) (Just 3) 1, Measure "中" 0 0 Nothing Nothing 0,
                     Measure "右" 1 4 (Just 4) Nothing 1]])
  let big = 10^(30::Int)
      unbounded = [Sample k 0 big (Just big), Sample k 1 big (Just big)]
      wide = [Region "wide" (-big) (big+1)]
  ck "unbounded geometry and dwell" (analyze wide (unlines (header : map render unbounded)))
    (Right [Trial k [Measure "wide" 2 (2*big) (Just (2*big)) Nothing 1]])
  let layout = [Region "a\tb" 0 3]
      sample = header ++ "\np\t0\t0\t2\t0"
  ck "long form integration" (exportTSV layout sample)
    (Right "participant\ttrial\tregion\tfixations\ttotal\tfirst\tgo_past\tentries\np\t0\ta\\tb\t1\t2\t2\t.\t1\n")
  ck "QC integration" (exportQC layout sample)
    (Right "participant\ttrial\tregions_hit\tassigned_ms\tcensored\np\t0\t1\t2\t1\n")

main :: IO ()
main = do
  results <- mapM try [diagnostics, geometry, special, generated] :: IO [Either IOException ()]
  case [ioeGetErrorString e | Left e <- results] of
    [] -> putStrLn "ALL PASS"
    failures -> die (unlines failures)
