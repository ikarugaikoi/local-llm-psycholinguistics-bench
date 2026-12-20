module Decode (decode) where

import Data.Char (ord)
import Data.List (foldl')
import TapeTypes

-- The instrument exports tabs literally. Splitting must keep the final
-- empty column so an incomplete coordinate has its own diagnostic.
fields :: String -> [String]
fields line =
  case break (== '\t') line of
    (field, []) -> [field]
    (field, _:rest) -> field : fields rest

stripCR :: String -> String
stripCR line =
  case reverse line of
    '\r':rest -> reverse rest
    _ -> line

asciiDigit :: Char -> Bool
asciiDigit c = '0' <= c && c <= '9'

decimal :: String -> Maybe Integer
decimal [] = Nothing
decimal digits@(first:_)
  | asciiDigit first = Just (foldl' accumulate 0 (takeWhile asciiDigit digits))
  | otherwise = Nothing
  where
    accumulate n c = n * 10 + toInteger (ord c - ord '0')

signed :: String -> Maybe Integer
signed ('-':digits) = negate <$> decimal digits
signed digits = decimal digits

header :: [String]
header = ["participant","trial","onset","duration","x"]

atField :: Int -> Field -> Maybe a -> Either Fault a
atField row f = maybe (Left (BadRow row f)) Right

coordinate :: String -> Maybe (Maybe Integer)
coordinate "." = Just Nothing
coordinate s = Just <$> signed s

parseRow :: Int -> String -> Either Fault Sample
parseRow number line =
  case fields line of
    [who,tick,t,d,x] -> do
      if null who then Left (BadRow number Participant) else pure ()
      i <- atField number TrialId (decimal tick)
      t0 <- atField number Onset (decimal t)
      elapsed <- atField number Duration (decimal d)
      if elapsed == 0 then Left (BadRow number Duration) else pure ()
      point <- atField number Column (coordinate x)
      pure Sample
        { key = Key who i
        , onset = t0
        , duration = elapsed
        , column = point
        }
    _ -> Left (BadRow number Arity)

-- Blank physical lines after the header do not create events, but their
-- positions still contribute to the line number in an error message.
decode :: String -> Either Fault [Sample]
decode raw =
  case map stripCR (lines raw) of
    first:body | fields first == header ->
      traverse (uncurry parseRow) (filter (not . null . snd) (zip [2..] body))
    _ -> Left BadHeader
