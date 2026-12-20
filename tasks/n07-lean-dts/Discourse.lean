import Init

namespace Discourse

inductive Tm where
  | var (slot : Nat)
  | name (person : Nat)
  | cite (family person : Nat)
  | pack (family : Nat) (who proof : Tm)
  | fst (pair : Tm)
  | snd (pair : Tm)
  | lam (family slot : Nat) (body : Tm)
  | app (fn arg : Tm)
  deriving DecidableEq, Repr

inductive Ty where
  | entity
  | fact (family : Nat) (about : Tm)
  | sigma (family : Nat)
  | pi (family : Nat)
  deriving DecidableEq, Repr

abbrev Ctx := List (Nat × Ty)

def lookup (g : Ctx) (x : Nat) : Option Ty :=
  match g with
  | [] => none
  | (y, t) :: rest => if x = y then some t else lookup rest x

/-- Only direct packages expose their index. Open packages have a projection index. -/
def witness : Tm → Tm
  | .pack _ who _ => who
  | t => .fst t

inductive HasType : Ctx → Tm → Ty → Prop where
  | var : lookup g x = some a → HasType g (.var x) a
  | name : HasType g (.name n) .entity
  | cite : HasType g (.cite k n) (.fact k (.name n))
  | pack : HasType g w .entity → HasType g p (.fact k w) →
      HasType g (.pack k w p) (.sigma k)
  | fst : HasType g t (.sigma k) → HasType g (.fst t) .entity
  | snd : HasType g t (.sigma k) → HasType g (.snd t) (.fact k (witness t))
  | lam : lookup g x = none → HasType ((x, .entity) :: g) body (.fact k (.var x)) →
      HasType g (.lam k x body) (.pi k)
  | app : HasType g f (.pi k) → HasType g w .entity →
      HasType g (.app f w) (.fact k w)

def infer (g : Ctx) (t : Tm) : Option Ty :=
-- BEGIN EDIT infer
  none
-- END EDIT infer

-- BEGIN EDIT helpers
-- END EDIT helpers

theorem infer_sound (g : Ctx) (t : Tm) (a : Ty) :
    infer g t = some a → HasType g t a :=
-- BEGIN EDIT infer_sound
  by sorry
-- END EDIT infer_sound

end Discourse
