import MethodLoop.Track1Graph

theorem T1_witness_obstruction {α : Type} {P Q : List α → Prop} {k : Nat}
    (hWit : MethodLoop.Track1Graph.HasBoundedWitness P Q k)
    (hNoQ : ∀ ws : List α, ws.length = k + 1 → ¬ Q ws) :
    ∀ xs : List α, xs.length > k → ¬ P xs := by
  intro xs hlen hP
  obtain ⟨ws, hws_len, hws_Q⟩ := hWit xs hlen hP
  exact hNoQ ws hws_len hws_Q
