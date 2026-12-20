import Init

namespace Scope

inductive Guest where
  | aki | jun | nao
  deriving DecidableEq, Repr

def roster : List Guest := [.aki, .jun, .nao]
abbrev Ext := Guest → Bool

inductive Det where
  | some | every | exactlyOne
  deriving DecidableEq, Repr

def covers (small large : Ext) : Bool :=
  roster.all (fun x => !(small x) || large x)

def reading (d : Det) (restrictor vp : Ext) : Bool :=
  let group := roster.filter restrictor
  match d with
  | .some       => group.any vp
  | .every      => group.all vp
  | .exactlyOne => (group.filter vp).length == 1

/-- Widen the VP while keeping the nominal restrictor fixed. -/
def Widening : Prop :=
  ∀ (d : Det) (r p q : Ext),
    covers p q = true → reading d r p = true → reading d r q = true

/-- A single row from the finite-model notebook, with its truth judgements. -/
structure Countermodel where
  det : Det
  r : Ext
  p : Ext
  q : Ext
  included : covers p q = true
  before : reading det r p = true
  after : reading det r q = false

end Scope
