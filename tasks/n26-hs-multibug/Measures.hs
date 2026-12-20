module Measures (measureTrial) where

import Data.List (foldl')
import qualified Data.Map.Strict as M
import Data.Maybe (mapMaybe)
import Regions (locate)
import TapeTypes

-- A visit is a maximal uninterrupted run in one region after discarding
-- unassigned samples. Its count and summed duration are both needed.
data Visit = Visit
  { rank :: Int
  , samples :: Int
  , dwell :: Integer
  }

assigned :: [Region] -> Sample -> Maybe Visit
assigned layout s = do
  i <- locate layout (column s)
  pure (Visit i 1 (duration s))

coalesce :: [Visit] -> [Visit]
coalesce = reverse . foldl' push []
  where
    push (old:rest) v | rank old == rank v =
      Visit (rank v) (samples old + samples v) (dwell old + dwell v) : rest
    push acc v = v : acc

data Totals = Totals
  { count :: Int
  , elapsed :: Integer
  , visits :: Int
  }

emptyTotals :: Totals
emptyTotals = Totals 0 0 0

accumulate :: [Visit] -> M.Map Int Totals
accumulate = foldl' add M.empty
  where
    add m v = M.alter (Just . update . maybe emptyTotals id) (rank v) m
      where
        update t = Totals
          { count = count t + samples v
          , elapsed = elapsed t + dwell v
          , visits = visits t + 1
          }

-- A forward-pass entry is eligible only before any later region has
-- been reached. Once a region was skipped, a regression cannot open it.
eligible :: Int -> [Visit] -> Maybe (Visit, [Visit])
eligible _ [] = Nothing
eligible i (v:vs)
  | rank v > i = Nothing
  | rank v == i = Just (v,vs)
  | otherwise = eligible i vs

data Pass = Pass
  { initialDwell :: Maybe Integer
  , completedDwell :: Maybe Integer
  }

scanPass :: Int -> [Visit] -> Pass
scanPass i vs =
  case eligible i vs of
    Nothing -> Pass Nothing Nothing
    Just (arrival, later) ->
      let (beforeExit, remaining) = span ((<= i) . rank) later
          time = dwell arrival + sum [dwell v | v <- beforeExit, rank v == i]
          completed = case remaining of
            [] -> Nothing
            _ -> Just time
      in Pass (Just (dwell arrival)) completed

makeMeasure :: M.Map Int Totals -> [Visit] -> (Int,Region) -> Measure
makeMeasure totals stream (i,r) =
  Measure
    { regionName = label r
    , fixations = count t
    , totalTime = elapsed t
    , firstPass = initialDwell pass
    , goPast = completedDwell pass
    , entries = visits t
    }
  where
    t = M.findWithDefault emptyTotals i totals
    pass = scanPass i stream

measureTrial :: [Region] -> [Sample] -> [Measure]
measureTrial layout rows = map (makeMeasure totals visitsInOrder) (zip [0..] layout)
  where
    visitsInOrder = coalesce (mapMaybe (assigned layout) rows)
    totals = accumulate visitsInOrder
