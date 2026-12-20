module Report (analyze) where

import Data.List (foldl', sortOn)
import qualified Data.Map.Strict as M
import Decode (decode)
import Measures (measureTrial)
import Regions (validate)
import TapeTypes

-- Recording starts may be interleaved in a combined export. Build the
-- groups in one traversal and sort clocks only within their recording.
groupRecordings :: [Sample] -> M.Map Key [Sample]
groupRecordings = foldl' collect M.empty
  where
    collect groups s = M.insertWith (++) (key s) [s] groups

chronological :: [Sample] -> [Sample]
chronological = sortOn onset

makeTrial :: [Region] -> (Key,[Sample]) -> Trial
makeTrial layout (ident,rows) =
  Trial
    { recording = ident
    , measures = measureTrial layout (chronological rows)
    }

analyze :: [Region] -> String -> Either Fault [Trial]
analyze layout raw = do
  validate layout
  rows <- decode raw
  let recordings = M.toAscList (groupRecordings rows)
  pure (map (makeTrial layout) recordings)
