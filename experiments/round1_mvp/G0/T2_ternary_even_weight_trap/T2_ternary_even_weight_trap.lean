import MethodLoop.Track2Coding

theorem T2_ternary_even_weight_trap :
    ¬ (∀ u v : List Nat, u.length = v.length →
        MethodLoop.Track2Coding.ternaryWeight u % 2 = 0 →
        MethodLoop.Track2Coding.ternaryWeight v % 2 = 0 →
        MethodLoop.Track2Coding.ternaryWeight (MethodLoop.Track2Coding.ternaryAdd u v) % 2 = 0) := by
  intro h
  have hresult := h [1, 1] [1, 2] rfl
    (by simp [MethodLoop.Track2Coding.ternaryWeight])
    (by simp [MethodLoop.Track2Coding.ternaryWeight])
  simp [MethodLoop.Track2Coding.ternaryAdd,
    MethodLoop.Track2Coding.ternaryWeight] at hresult
