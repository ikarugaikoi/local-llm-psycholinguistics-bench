import Init

namespace CueTape

/- A score describes the order in which a reader encountered numbered cues.
   Some items were recorded from right to left. A turn changes reading
   direction locally; a join connects two independently coded fragments. -/
inductive Score where
  | rest
  | cue (code : Nat)
  | join (left right : Score)
  | turn (body : Score)
  deriving Repr, DecidableEq

/-- The archival, list-valued meaning. A rest occupies no slot. -/
def spelling : Score → List Nat
  | .rest => []
  | .cue code => [code]
  | .join left right => spelling left ++ spelling right
  | .turn body => (spelling body).reverse

/-- The length a consumer can reserve before reading the score. -/
def width : Score → Nat
  | .rest => 0
  | .cue _ => 1
  | .join left right => width left + width right
  | .turn body => width body

/-- Change codebooks without changing the layout of the score. -/
def recode (f : Nat → Nat) : Score → Score
  | .rest => .rest
  | .cue n => .cue (f n)
  | .join l r => .join (recode f l) (recode f r)
  | .turn s => .turn (recode f s)

theorem spelling_width (s : Score) :
    (spelling s).length = width s := by
  induction s with
  | rest => rfl
  | cue => rfl
  | join l r il ir => simp [spelling, width, il, ir]
  | turn s ih => simp [spelling, width, ih]

theorem spelling_recode (f : Nat → Nat) (s : Score) :
    spelling (recode f s) = (spelling s).map f := by
  induction s with
  | rest => rfl
  | cue => rfl
  | join l r il ir => simp [spelling, recode, il, ir]
  | turn s ih => simp [spelling, recode, ih, List.map_reverse]

theorem width_recode (f : Nat → Nat) (s : Score) :
    width (recode f s) = width s := by
  rw [← spelling_width, spelling_recode, List.length_map, spelling_width]

/-- Read a fragment into an existing suffix. A true flag means that the
    *fragment* is read backward. The suffix always keeps its own order. -/
def emit (back : Bool) (s : Score) (tail : List Nat) : List Nat :=
  match s with
  | .rest => tail
  | .cue code => code :: tail
  | .join left right =>
    if back then emit true right (emit true left tail)
    else emit false left (emit false right tail)
  | .turn body => emit (!back) body tail

-- BEGIN EDIT helpers
-- END EDIT helpers

/-- The scanner can skip a silent page inserted to the left of a segment. -/
theorem skip_left (s : Score) (tail : List Nat) :
    emit false (.join .rest s) tail = spelling s ++ tail :=
-- BEGIN EDIT skip_left
  by simp [emit, spelling]
-- END EDIT skip_left

/-- A turn at the edge of a backward scan restores archival order. -/
theorem unturn (s : Score) (tail : List Nat) :
    emit true (.turn s) tail = spelling s ++ tail :=
-- BEGIN EDIT unturn
  by simp [emit, spelling]
-- END EDIT unturn

/-- Reading to the end of the tape yields the archival transcription. -/
theorem drain (s : Score) :
    emit false s [] = spelling s :=
-- BEGIN EDIT drain
  by simp [emit]
-- END EDIT drain

/-- Keep a page break in memory and append the continuation later. -/
theorem retarget (s : Score) (b : Bool) (xs ys : List Nat) :
    emit b s (xs ++ ys) = emit b s xs ++ ys :=
-- BEGIN EDIT retarget
  by simp [emit, List.append_assoc]
-- END EDIT retarget

/-- Only the newly written prefix changes direction. -/
theorem back_prefix (s : Score) (tail : List Nat) :
    emit true s tail = (emit false s []).reverse ++ tail :=
-- BEGIN EDIT back_prefix
  by simp [emit]
-- END EDIT back_prefix

/-- A page written in one codebook can be translated together with its suffix. -/
theorem translate (s : Score) (f : Nat → Nat) (b : Bool) (xs : List Nat) :
    (emit b s xs).map f = emit b (recode f s) (xs.map f) :=
-- BEGIN EDIT translate
  by cases b <;> simp [emit, spelling_recode, List.map_reverse]
-- END EDIT translate

theorem capacity (s : Score) (b : Bool) (xs : List Nat) :
    (emit b s xs).length = width s + xs.length :=
-- BEGIN EDIT capacity
  by cases b <;> simp [emit, spelling_width]
-- END EDIT capacity

/-- The first width cells form a self-contained page. -/
theorem page (s : Score) (b : Bool) (xs : List Nat) :
    (emit b s xs).take (width s) = emit b s [] :=
-- BEGIN EDIT page
  by cases b <;> simp [emit, ← spelling_width s]
-- END EDIT page

/-- A cursor at the first free cell sees exactly the caller's suffix. -/
theorem after_page (s : Score) (b : Bool) (xs : List Nat) :
    (emit b s xs).drop (width s) = xs :=
-- BEGIN EDIT after_page
  by cases b <;> simp [emit, ← spelling_width s]
-- END EDIT after_page

/-- Code counts survive a change of direction. -/
theorem inventory (s : Score) (b : Bool) (xs : List Nat) :
    (emit b s xs).Perm (spelling s ++ xs) :=
-- BEGIN EDIT inventory
  by
    cases b <;> simp [emit]
    exact (List.reverse_perm _).append_right xs
-- END EDIT inventory

/- A bound sheet stores one direction bit per score. The sheet API below
   is used by the trial writer and by the codebook migration tool. -/
structure Sheet where
  back : Bool
  score : Score
  deriving Repr, DecidableEq

def writeSheet (sheet : Sheet) (tail : List Nat) : List Nat :=
  emit sheet.back sheet.score tail

def readSheet (sheet : Sheet) : List Nat :=
  writeSheet sheet []

def turnSheet (sheet : Sheet) : Sheet :=
  { sheet with back := !sheet.back }

def mapSheet (f : Nat → Nat) (sheet : Sheet) : Sheet :=
  { sheet with score := recode f sheet.score }

theorem turn_involution (sheet : Sheet) :
    turnSheet (turnSheet sheet) = sheet := by
  cases sheet with
  | mk b s => cases b <;> rfl

theorem attach_tail (sheet : Sheet) (tail : List Nat) :
    writeSheet sheet tail = readSheet sheet ++ tail := by
  exact retarget sheet.score sheet.back [] tail

theorem sheet_size (sheet : Sheet) :
    (readSheet sheet).length = width sheet.score := by
  simpa [readSheet, writeSheet] using capacity sheet.score sheet.back []

theorem read_translation (f : Nat → Nat) (sheet : Sheet) :
    (readSheet sheet).map f = readSheet (mapSheet f sheet) := by
  exact translate sheet.score f sheet.back []

/-- Sheets in a packet are always processed from first to last. -/
def packet : List Sheet → List Nat → List Nat
  | [], tail => tail
  | sheet :: sheets, tail => writeSheet sheet (packet sheets tail)

def packetWidth (sheets : List Sheet) : Nat :=
  (sheets.map (fun sheet => width sheet.score)).sum

theorem packet_append (left right : List Sheet) (tail : List Nat) :
    packet (left ++ right) tail = packet left (packet right tail) := by
  induction left with
  | nil => rfl
  | cons s ss ih => simp [packet, ih]

theorem packet_tail (sheets : List Sheet) (tail : List Nat) :
    packet sheets tail = packet sheets [] ++ tail := by
  induction sheets with
  | nil => rfl
  | cons s ss ih =>
    simp only [packet, ih]
    exact retarget s.score s.back (packet ss []) tail

theorem packet_length (sheets : List Sheet) (tail : List Nat) :
    (packet sheets tail).length = packetWidth sheets + tail.length := by
  induction sheets with
  | nil => simp [packet, packetWidth]
  | cons s ss ih =>
    simp only [packet, writeSheet, capacity, ih]
    simp [packetWidth, Nat.add_assoc]

theorem packet_recode (sheets : List Sheet) (f : Nat → Nat) (tail : List Nat) :
    (packet sheets tail).map f = packet (sheets.map (mapSheet f)) (tail.map f) := by
  induction sheets with
  | nil => rfl
  | cons s ss ih =>
    simp only [packet, List.map_cons, writeSheet, translate, ih, mapSheet]

/-- Writing two versions of the same sheet uses exactly twice its width. -/
theorem double_exposure (s : Sheet) :
    (packet [s, turnSheet s] []).length = width s.score + width s.score := by
  simp [packet_length, packetWidth, turnSheet]

/-- An editor can reread the prefix or resume immediately after it. -/
def splitPacket (sheets : List Sheet) (tape : List Nat) : List Nat × List Nat :=
  (tape.take (packetWidth sheets), tape.drop (packetWidth sheets))

theorem packet_frame (sheets : List Sheet) (tail : List Nat) :
    splitPacket sheets (packet sheets tail) = (packet sheets [], tail) := by
  have length : (packet sheets []).length = packetWidth sheets := by
    simp [packet_length]
  rw [packet_tail sheets tail]
  simp [splitPacket, ← length]

/-- In a concatenated packet the split point only depends on the left stack. -/
theorem split_at_join (left right : List Sheet) (tail : List Nat) :
    splitPacket left (packet (left ++ right) tail) =
      (packet left [], packet right tail) := by
  rw [packet_append, packet_frame]

theorem translated_width (f : Nat → Nat) (sheets : List Sheet) :
    packetWidth (sheets.map (mapSheet f)) = packetWidth sheets := by
  induction sheets with
  | nil => rfl
  | cons s ss ih =>
    simpa [packetWidth, mapSheet, width_recode] using
      congrArg (width s.score + ·) ih

end CueTape
