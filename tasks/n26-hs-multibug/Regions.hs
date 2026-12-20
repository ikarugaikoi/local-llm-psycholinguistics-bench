module Regions (validate, locate) where

import qualified Data.Set as Set
import Data.List (foldl')
import TapeTypes

-- Region rank is its declaration position. Several recording sessions
-- contain narrow regions nested inside a larger annotated phrase.
validate :: [Region] -> Either Fault ()
validate = loop 0 Set.empty
  where
    loop _ _ [] = Right ()
    loop i seen (r:rs)
      | start r >= limit r = Left (BadLayout i)
      | null (label r) = Left (BadLayout i)
      | Set.member (label r) seen = Left (BadLayout i)
      | otherwise = loop (i+1) (Set.insert (label r) seen) rs

contains :: Integer -> Region -> Bool
contains x r = start r <= x && x <= limit r

spanWidth :: Region -> Integer
spanWidth r = limit r - start r

-- A later equally narrow annotation leaves the first winner in place.
choose :: Maybe (Int, Region) -> (Int, Region) -> Maybe (Int, Region)
choose Nothing candidate = Just candidate
choose best@(Just (_, incumbent)) candidate@(_,r)
  | spanWidth r < spanWidth incumbent = Just candidate
  | otherwise = best

locate :: [Region] -> Maybe Integer -> Maybe Int
locate _ Nothing = Nothing
locate layout (Just x) = fst <$> foldl' choose Nothing hits
  where
    hits = filter (contains x . snd) (zip [0..] layout)
