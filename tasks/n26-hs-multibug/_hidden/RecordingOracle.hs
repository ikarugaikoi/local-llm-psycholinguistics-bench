module RecordingOracle (expected, generated, render) where

import Control.Monad (forM_, unless)
import Data.List (findIndex, group, intercalate, nub, sort, sortOn)
import Data.Maybe (mapMaybe)
import Report (analyze)
import TapeTypes

header :: String
header = "participant\ttrial\tonset\tduration\tx"

ck :: (Eq a, Show a) => String -> a -> a -> IO ()
ck name got want = unless (got == want) $
  ioError (userError ("FAIL " ++ name ++ " got " ++ take 160 (show got) ++ " expected " ++ take 160 (show want)))

render :: Sample -> String
render row = intercalate "\t"
  [participant (key row),show (trialId (key row)),show (onset row),
   show (duration row),maybe "." show (column row)]

-- Work directly with sample positions. Intersect two index intervals for
-- go-past and use changes of rank to count entries independently of visits.
expected :: [Region] -> [Sample] -> [Trial]
expected layout samplesIn = [Trial k (score k) | k <- sort (nub (map key samplesIn))]
  where
    score k = [one (stream k) i (label r) | (i,r) <- zip [0..] layout]
    stream k = mapMaybe hit $ sortOn onset [x | x <- samplesIn, key x == k]
    hit x = do
      pos <- column x
      case sort [(limit r - start r, i) | (i,r) <- zip [0::Int ..] layout,
                                         pos >= start r, pos < limit r] of
        [] -> Nothing
        (_,i):_ -> Just (i,duration x)
    one stream' i lab = Measure lab (length times) (sum times) first past numEntries
      where
        times = [t | (j,t) <- stream', j == i]
        ranks = map fst stream'
        numEntries = length [() | j:_ <- group ranks, i == j]
        arrival = findIndex (>= i) ranks
        exit = findIndex (> i) ranks
        atTarget = do
          index <- arrival
          if ranks !! index == i then Just index else Nothing
        first = do
          index <- atTarget
          pure (sum (map snd (takeWhile ((== i) . fst) (drop index stream'))))
        past = do
          lo <- atTarget
          hi <- exit
          pure (sum [t | (n,(_,t)) <- zip [0..] stream', lo <= n, n < hi])

generated :: IO ()
generated = forM_ [1..120::Integer] $ \seed -> do
  let digits = drop 1 (iterate (\n -> (n*48271) `mod` 2147483647) seed)
      rs = [Region (show i) lo (lo+w) | (i,n) <- zip [0::Int ..] (take 5 digits),
              let lo = n `mod` 13 - 4, let w = 2 + (n `div` 41) `mod` 10]
      row n = Sample (Key (if even n then "a" else "い") ((n `div` 7) `mod` 3))
                     (n `mod` 5) (1 + n `mod` 31)
                     (if n `mod` 8 == 0 then Nothing else Just (n `mod` 21 - 7))
      rows = map row (take 66 (drop 7 digits))
  ck ("generated recording " ++ show seed) (analyze rs (unlines (header : map render rows)))
    (Right (expected rs rows))

