namespace MethodLoop.Track1Graph

/--
A finite structure property `P` on lists (e.g., edge-lists of an augmented graph)
is `Hereditary` if deleting the head element preserves validity.
-/
def Hereditary {α : Type} (P : List α → Prop) : Prop :=
  ∀ x xs, P (x :: xs) → P xs

/--
Helper: if `P` is hereditary, repeated deletion extracts a suffix of any smaller length `m ≤ xs.length`.
-/
theorem hereditary_drop_suffix {α : Type} {P : List α → Prop}
    (hHer : Hereditary P) :
    ∀ (d : Nat) (xs : List α), P xs → P (xs.drop d)
  | 0, _, h => h
  | _ + 1, [], h => h
  | d + 1, x :: xs, h => hereditary_drop_suffix hHer d xs (hHer x xs h)

/--
Core Theorem (`M-GRAPH-01` source):
If deleting an edge never breaks validity (`Hereditary P`), and no structure of exact
minimal over-limit size `k + 1` is valid, then NO structure of size `> k` is valid.
-/
theorem hereditary_minimal_obstruction {α : Type} {P : List α → Prop} {k : Nat}
    (hHer : Hereditary P)
    (hNoMin : ∀ ys : List α, ys.length = k + 1 → ¬ P ys) :
    ∀ xs : List α, xs.length > k → ¬ P xs := by
  intro xs hlen hP
  have hle : k + 1 ≤ xs.length := hlen
  let d := xs.length - (k + 1)
  have hDropP : P (xs.drop d) := hereditary_drop_suffix hHer d xs hP
  have hDropLen : (xs.drop d).length = k + 1 := by
    rw [List.length_drop]
    omega
  exact hNoMin (xs.drop d) hDropLen hDropP

/--
Failure-boundary counterexample (`M-GRAPH-01` failure case):
When `Hereditary` is dropped (e.g. `P xs := xs.length = 3`, where deleting an edge breaks validity),
excluding all structures of exact size `k + 1 = 2` does NOT rule out structures of size `> 1`.
-/
theorem non_hereditary_counterexample :
    ¬ (∀ (P : List Nat → Prop),
        (∀ ys : List Nat, ys.length = 2 → ¬ P ys) →
        ∀ xs : List Nat, xs.length > 1 → ¬ P xs) := by
  intro hAll
  have hSpecial := hAll (fun xs => xs.length = 3)
  have hNo2 : ∀ ys : List Nat, ys.length = 2 → ys.length ≠ 3 := by
    intro ys h2 h3
    omega
  have hNo3 := hSpecial hNo2 [0, 1, 2] (by decide)
  exact hNo3 rfl

/--
A weakened replacement condition when edge deletion breaks validity:
every valid over-limit structure (`xs.length > k`) yields a witness `ws` of exact size `k + 1`
satisfying an auxiliary invariant `Q`.
-/
def HasBoundedWitness {α : Type} (P Q : List α → Prop) (k : Nat) : Prop :=
  ∀ xs : List α, xs.length > k → P xs → ∃ ws : List α, ws.length = k + 1 ∧ Q ws

end MethodLoop.Track1Graph
