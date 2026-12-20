module LongForm (exportTSV, exportQC) where

import Data.List (intercalate)
import Report (analyze)
import TapeTypes

-- Two consumers of the trial table. Long form feeds the regression model;
-- the QC extract keeps one row even for recordings with no assigned events.
-- Both exports have a header and a terminating newline.
escape :: String -> String
escape = concatMap one
  where
    one '\\' = "\\\\"
    one '\t' = "\\t"
    one '\n' = "\\n"
    one '\r' = "\\r"
    one c = [c]

line :: [String] -> String
line = intercalate "\t" . map escape

keyFields :: Trial -> [String]
keyFields t = [participant k, show (trialId k)]
  where k = recording t

optionalTime :: Maybe Integer -> String
optionalTime = maybe "." show

longHeader :: [String]
longHeader =
  ["participant","trial","region","fixations","total","first","go_past","entries"]

longRows :: Trial -> [[String]]
longRows t = map row (measures t)
  where
    row m = keyFields t ++
      [ regionName m
      , show (fixations m)
      , show (totalTime m)
      , optionalTime (firstPass m)
      , optionalTime (goPast m)
      , show (entries m)
      ]

qcHeader :: [String]
qcHeader =
  ["participant","trial","regions_hit","assigned_ms","censored"]

qcRow :: Trial -> [String]
qcRow t = keyFields t ++ map show [hits, time, censored]
  where
    ms = measures t
    hits = toInteger (length [() | m <- ms, fixations m /= 0])
    time = sum (map totalTime ms)
    censored = toInteger (length [() | m <- ms,
                                  Just _ <- [firstPass m],
                                  Nothing <- [goPast m]])

table :: [String] -> (Trial -> [[String]]) -> [Trial] -> String
table header rows trials =
  unlines (map line (header : concatMap rows trials))

exportTSV :: [Region] -> String -> Either Fault String
exportTSV layout raw = table longHeader longRows <$> analyze layout raw

exportQC :: [Region] -> String -> Either Fault String
exportQC layout raw = table qcHeader (pure . qcRow) <$> analyze layout raw
