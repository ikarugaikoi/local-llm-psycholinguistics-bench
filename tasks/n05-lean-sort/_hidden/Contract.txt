import Init

namespace Lag

def distance (anchor tick : Nat) : Nat :=
  (tick - anchor) + (anchor - tick)

inductive Sorted (anchor : Nat) : List Nat → Prop where
  | nil : Sorted anchor []
  | single (x : Nat) : Sorted anchor [x]
  | step {x y : Nat} {ys : List Nat} :
      distance anchor x ≤ distance anchor y →
      Sorted anchor (y :: ys) → Sorted anchor (x :: y :: ys)

-- BEGIN EDIT helpers
-- END EDIT helpers

def rank (anchor : Nat) (ticks : List Nat) : List Nat :=
-- BEGIN EDIT rank
  ticks
-- END EDIT rank

theorem rank_sorted (anchor : Nat) (ticks : List Nat) :
    Sorted anchor (rank anchor ticks) :=
-- BEGIN EDIT rank_sorted
  by sorry
-- END EDIT rank_sorted

theorem rank_perm (anchor : Nat) (ticks : List Nat) :
    (rank anchor ticks).Perm ticks :=
-- BEGIN EDIT rank_perm
  by sorry
-- END EDIT rank_perm

end Lag
