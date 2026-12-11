import Mccfr
open Lean Meta Elab Command

def kindOf (env : Environment) (ci : ConstantInfo) : MetaM String := do
  let n := ci.name
  if isClass env n then return "class"
  if isStructure env n then return "structure"
  match ci with
  | .inductInfo _ => return "inductive"
  | .ctorInfo _   => return "constructor"
  | .thmInfo _    => return "theorem"
  | .axiomInfo _  => return "axiom"
  | .opaqueInfo _ => return "opaque"
  | .recInfo _    => return "recursor"
  | .quotInfo _   => return "quot"
  | .defnInfo d   =>
    if (← isInstance n) then return "instance"
    if env.isProjectionFn n then return "field"
    let claim ← forallTelescope ci.type fun _ body => pure body.isProp
    if claim then return "claim"
    match d.hints with
    | .abbrev => return "abbrev"
    | _       => return "def"

def inMccfr (env : Environment) (n : Name) : Bool :=
  match env.getModuleIdxFor? n with
  | some idx => (`Mccfr).isPrefixOf env.header.moduleNames[idx.toNat]!
  | none     => false

/-- Constants an expression reaches, looking through compiler-generated auxiliaries. -/
partial def reach (env : Environment) (seen : NameSet) (ns : Array Name) (kept : NameSet) : NameSet × NameSet :=
  ns.foldl (init := (seen, {})) fun (seen, acc) n =>
    if kept.contains n then (seen, acc.insert n)
    else if seen.contains n || !inMccfr env n then (seen, acc)
    else
      let seen := seen.insert n
      match env.find? n with
      | none => (seen, acc)
      | some ci =>
        let inner := ci.type.getUsedConstants ++ ((ci.value? (allowOpaque := true)).map (·.getUsedConstants)).getD #[]
        let (seen, more) := reach env seen inner kept
        (seen, more.foldl NameSet.insert acc)

#eval show CommandElabM Unit from do
  let env ← getEnv
  let mut decls : Array (Name × ConstantInfo × Name × DeclarationRanges) := #[]
  for (n, ci) in env.constants.map₁.toList do
    unless inMccfr env n do continue
    if n.isInternalDetail then continue
    let some ranges ← liftCoreM (findDeclarationRanges? n) | continue
    let some idx := env.getModuleIdxFor? n | continue
    decls := decls.push (n, ci, env.header.moduleNames[idx.toNat]!, ranges)
  let kept := decls.foldl (fun s (n, _) => s.insert n) ({} : NameSet)
  let mut out : Array Json := #[]
  for (n, ci, mod, ranges) in decls do
    let kind ← liftTermElabM (kindOf env ci)
    let (_, tuses) := reach env {} ci.type.getUsedConstants kept
    let (_, vuses) := reach env {} (((ci.value? (allowOpaque := true)).map (·.getUsedConstants)).getD #[]) kept
    let doc ← liftCoreM (findDocString? env n)
    let names (s : NameSet) := toJson ((s.erase n).toList.map (·.toString))
    out := out.push <| Json.mkObj [
      ("name",  toJson n.toString),
      ("kind",  toJson kind),
      ("module", toJson mod.toString),
      ("line",  toJson ranges.range.pos.line),
      ("end",   toJson ranges.range.endPos.line),
      ("doc",   toJson (doc.getD "")),
      ("states", names tuses),
      ("proof", names vuses)
    ]
  IO.println (Json.arr out).compress
