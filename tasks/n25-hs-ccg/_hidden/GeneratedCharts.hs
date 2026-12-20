module GeneratedCharts (randomCharts) where

import Chart (parse)
import Control.Monad (forM_, unless)
import Data.List (nub, sort)
import Grammar

s, np, a, b, c, d, lifted :: Cat
s = Atom "S"
np = Atom "NP"
a = Atom "A"
b = Atom "B"
c = Atom "C"
d = Atom "D"
lifted = F s (B s np)

-- Enumerate ordered binary trees first, then label each node with all its
-- legal readings. This oracle has no chart or span-pruning logic.
data Tree = Token String | Node Tree Tree
data Last = WordEntry | RaiseNP | FA | BA | FC deriving Eq
type Reading = (Last, Cat, Meaning)

shapes :: [String] -> [Tree]
shapes [w] = [Token w]
shapes ws = [Node l r | i <- [1..length ws-1], let (ls,rs) = splitAt i ws,
                        l <- shapes ls, r <- shapes rs]

readings :: Lexicon -> Tree -> [Reading]
readings lx (Token w) =
  [(WordEntry, cat, Lex m) | (cat,m) <- entries] ++
  [(RaiseNP, lifted, Raise (Lex m)) | (cat,m) <- entries, cat == np]
  where entries = [(cat,m) | (key,row) <- lx, key == w, Entry cat m <- row]
readings lx (Node l r) =
  [item | x <- readings lx l, y <- readings lx r, item <- step x y]
  where
    step (lr,lc,lm) (rr,rc,rm) =
      [(FA,res,Call lm rm) | F res arg <- [lc], arg == rc,
                              lr `elem` [WordEntry,FA,BA], rr /= RaiseNP] ++
      [(BA,res,Call rm lm) | B res arg <- [rc], arg == lc, lr /= RaiseNP] ++
      [(FC,F res arg,Compose lm rm) | F res mid <- [lc], F mid' arg <- [rc],
                                       mid == mid', lr /= FC, rr /= RaiseNP]

oracle :: Lexicon -> Cat -> [String] -> [Meaning]
oracle lx goal ws = sort . nub $
  [m | tree <- shapes ws, (tag,cat,m) <- readings lx tree, tag /= RaiseNP, cat == goal]

check :: String -> Lexicon -> Cat -> [String] -> [Meaning] -> IO ()
check label lx goal ws want = unless (parse lx goal ws == want) $ ioError (userError ("FAIL " ++ label))

-- Small deterministic grammar variations. Reusing labels deliberately creates
-- duplicates; the goals include complex functors as well as atoms.
randomCharts :: IO ()
randomCharts = forM_ [1..80 :: Integer] $ \seed -> do
  let nums = drop 1 (iterate (\x -> (x*48271) `mod` 2147483647) seed)
      cats = [a,b,c,np,s,F a b,F b c,F a a,B a b,B s np,F (B s np) a,
              F s (B s np),B a (F b c),F (F a b) c]
      pick xs i = xs !! fromInteger (i `mod` toInteger (length xs))
      ws = ["は","が","みる"]
      rows = [(pick ws n, [Entry (pick cats k) (pick ["x","y","z"] m)])
             | (n,k,m) <- take 14 (zip3 nums (drop 15 nums) (drop 31 nums))]
      sentence = take (1 + fromInteger (seed `mod` 5)) (map (pick ws) (drop 48 nums))
      goals = nub (cats ++ [t | tr <- shapes sentence, (_,t,_) <- readings rows tr])
  forM_ goals $ \goal -> check ("generated chart " ++ show seed) rows goal sentence
                                  (oracle rows goal sentence)

