module TapeTypes
  ( Region(..), Sample(..), Field(..), Fault(..)
  , Key(..), Measure(..), Trial(..)
  ) where

-- Column coordinates in the display's integer coordinate system.
data Region = Region
  { label :: String
  , start :: Integer
  , limit :: Integer
  } deriving (Eq, Show)

-- Recording identity is independent of the onset clock.
data Key = Key
  { participant :: String
  , trialId :: Integer
  } deriving (Eq, Ord, Show)

data Sample = Sample
  { key :: Key
  , onset :: Integer
  , duration :: Integer
  , column :: Maybe Integer
  } deriving (Eq, Show)

-- Arity is checked before the fields of a data row.
data Field = Arity | Participant | TrialId | Onset | Duration | Column
  deriving (Eq, Show)

data Fault
  = BadLayout Int
  | BadHeader
  | BadRow Int Field
  deriving (Eq, Show)

data Measure = Measure
  { regionName :: String
  , fixations :: Int
  , totalTime :: Integer
  , firstPass :: Maybe Integer
  , goPast :: Maybe Integer
  , entries :: Int
  } deriving (Eq, Show)

data Trial = Trial
  { recording :: Key
  , measures :: [Measure]
  } deriving (Eq, Show)
