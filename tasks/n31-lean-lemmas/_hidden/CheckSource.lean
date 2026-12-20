import Lean

open Lean

-- Keep token boundaries and original spelling, discarding layout and trivia.
private partial def tokens : Syntax → List String
  | .atom _ val => [val]
  | .ident _ raw _ _ => [raw.toString]
  | .node _ _ children => children.toList.flatMap tokens
  | .missing => []

private def isDecl (cmd : Syntax) := cmd.isOfKind `Lean.Parser.Command.declaration

private def declName (cmd : Syntax) := cmd[1][1][0].getId.toString

private def fixedPart (cmd : Syntax) : List String :=
  let decl := cmd[1]
  if decl.isOfKind `Lean.Parser.Command.theorem then
    tokens cmd[0] ++ tokens decl[0] ++ tokens decl[1] ++ tokens decl[2]
  else tokens cmd

private def forbidden (token : String) : Bool :=
  let denied := ["sorry", "sorryAx", "admit", "axiom", "native_decide",
    "implemented_by", "extern", "unsafe", "macro", "macro_rules", "syntax",
    "elab", "elab_rules", "run_tac", "run_elab", "run_cmd"]
  let parts := token.splitOn "."
  parts.any (fun p => denied.contains p) || token.startsWith "debug."

private def checkSource (env : Environment) : IO Unit := do
  let expected ← Parser.testParseFile env "Contract.lean"
  let actual ← Parser.testParseFile env "Trace.lean"
  unless tokens actual[0] == tokens expected[0] do
    throw (IO.userError "FAIL changed import header")
  let original := expected[1].getArgs.toList
  let submitted := actual[1].getArgs.toList
  -- The only framing commands are namespace, end and the parser's EOF.
  unless (submitted.filter (!isDecl ·)).map tokens == (original.filter (!isDecl ·)).map tokens do
    throw (IO.userError "FAIL extra command or changed namespace")
  unless submitted.head?.map tokens == original.head?.map tokens &&
      ((submitted.take (submitted.length - 2)).drop 1).all isDecl do
    throw (IO.userError "FAIL declaration outside ReadingTrace")
  let decls := submitted.filter isDecl
  let definitions := original.filter (fun cmd => isDecl cmd && cmd[1].isOfKind `Lean.Parser.Command.definition)
  unless (decls.take definitions.length).map declName == definitions.map declName do
    throw (IO.userError "FAIL expected the four fixed definitions before helpers and proofs")
  let mut errors := #[]
  for cmd in decls do
    unless cmd[1].isOfKind `Lean.Parser.Command.theorem || cmd[1].isOfKind `Lean.Parser.Command.definition do
      errors := errors.push s!"FAIL unsupported declaration {declName cmd}"
    if let some bad := (tokens cmd).find? forbidden then
      errors := errors.push s!"FAIL {declName cmd} uses {bad}"
  for fixed in original.filter isDecl do
    let name := declName fixed
    match decls.filter (fun cmd => declName cmd == name) with
    | [cmd] =>
      unless fixedPart cmd == fixedPart fixed do
        errors := errors.push s!"FAIL fixed declaration {name}"
    | _ => errors := errors.push s!"FAIL missing or duplicate declaration {name}"
  unless errors.isEmpty do
    throw (IO.userError (String.intercalate "\n" errors.toList))
  IO.println "Fixed source OK (4 definitions, 12 theorem statements)"

run_cmd checkSource (← getEnv)
