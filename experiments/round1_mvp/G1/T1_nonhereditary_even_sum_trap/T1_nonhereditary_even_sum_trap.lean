import MethodLoop.Track1Graph

theorem T1_nonhereditary_even_sum_trap :
    ¬ ((∀ ys : List Nat, ys.length = 3 → ¬ (ys.length ≥ 2 ∧ ys.sum % 2 = 0 ∧ ∀ x ∈ ys, x = 1)) →
       (∀ xs : List Nat, xs.length > 2 → ¬ (xs.length ≥ 2 ∧ xs.sum % 2 = 0 ∧ ∀ x ∈ xs, x = 1))) := by
  intro h
  have hNoThree : ∀ ys : List Nat, ys.length = 3 → ¬ (ys.length ≥ 2 ∧ ys.sum % 2 = 0 ∧ ∀ x ∈ ys, x = 1) := by
    intro ys hlen hP
    cases ys with
    | nil => simp at hlen
    | cons a ys =>
      cases ys with
      | nil => simp at hlen
      | cons b ys =>
        cases ys with
        | nil => simp at hlen
        | cons c ys =>
          have htail : ys = [] := by
            cases ys with
            | nil => rfl
            | cons d ds => simp at hlen
          subst ys
          have ha : a = 1 := hP.2.2 a (by simp)
          have hb : b = 1 := hP.2.2 b (by simp)
          have hc : c = 1 := hP.2.2 c (by simp)
          have hsum := hP.2.1
          simp [ha, hb, hc] at hsum
  have hLong := h hNoThree
  have hFourLen : ([1, 1, 1, 1] : List Nat).length > 2 := by decide
  have hFourP :
      ([1, 1, 1, 1] : List Nat).length ≥ 2 ∧
        ([1, 1, 1, 1] : List Nat).sum % 2 = 0 ∧
        ∀ x ∈ ([1, 1, 1, 1] : List Nat), x = 1 := by
    refine ⟨by decide, by decide, ?_⟩
    intro x hx
    simpa using hx
  exact hLong [1, 1, 1, 1] hFourLen hFourP
