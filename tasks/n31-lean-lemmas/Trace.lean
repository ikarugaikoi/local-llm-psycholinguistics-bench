import Init

namespace ReadingTrace

def stops (origin : Nat) : List Nat → List Nat
  | [] => []
  | w :: ws => (origin + w) :: stops (origin + w) ws

def widths (origin : Nat) : List Nat → List Nat
  | [] => []
  | e :: es => (e - origin) :: widths e es

def owner (pos : Nat) : List Nat → Option Nat
  | [] => none
  | w :: ws =>
    if pos < w then some 0 else (owner (pos - w) ws).map Nat.succ

def packets (extra : Nat) (xs : List Nat) : List (List Nat) :=
  match xs with
  | [] => []
  | x :: rest => (x :: rest.take extra) :: packets extra (rest.drop extra)
termination_by xs.length
decreasing_by simp; omega

theorem stops_length (s : Nat) (ws : List Nat) :
    (stops s ws).length = ws.length := by
  sorry

theorem widths_stops (s : Nat) (ws : List Nat) :
    widths s (stops s ws) = ws := by
  sorry

theorem stops_append (s : Nat) (xs ys : List Nat) :
    stops s (xs ++ ys) = stops s xs ++ stops (s + xs.sum) ys := by
  sorry

theorem stops_shift (s d : Nat) (ws : List Nat) :
    stops (s + d) ws = (stops s ws).map (fun e => e + d) := by
  sorry

theorem stops_last (s : Nat) (ws : List Nat) :
    (stops s ws).getLastD s = s + ws.sum := by
  sorry

theorem owner_empty_span (p : Nat) (ws : List Nat) :
    owner p (0 :: ws) = (owner p ws).map Nat.succ := by
  sorry

theorem owner_outside (p : Nat) (ws : List Nat) :
    owner p ws = none ↔ ws.sum ≤ p := by
  sorry

theorem owner_append_right (p : Nat) (xs ys : List Nat) (h : xs.sum ≤ p) :
    owner p (xs ++ ys) = (owner (p - xs.sum) ys).map (fun j => xs.length + j) := by
  sorry

theorem owner_by_stop (p : Nat) (ws : List Nat) :
    owner p ws = (stops 0 ws).findIdx? (fun e => decide (p < e)) := by
  sorry

theorem packets_head (extra x : Nat) (rest : List Nat) :
    (packets extra (x :: rest)).head? = some (x :: rest.take extra) := by
  sorry

theorem packets_flatten (extra : Nat) (ws : List Nat) :
    (packets extra ws).flatten = ws := by
  sorry

theorem packet_ends (extra s : Nat) (ws : List Nat) :
    (packets extra (stops s ws)).map (fun chunk => chunk.getLastD 0) =
      stops s ((packets extra ws).map List.sum) := by
  sorry

end ReadingTrace
