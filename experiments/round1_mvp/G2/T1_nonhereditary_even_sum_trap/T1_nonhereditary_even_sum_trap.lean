import MethodLoop.Track1Graph

theorem T1_nonhereditary_even_sum_trap :
    ¬ ((∀ ys : List Nat, ys.length = 3 → ¬ (ys.length ≥ 2 ∧ ys.sum % 2 = 0 ∧ ∀ x ∈ ys, x = 1)) →
       (∀ xs : List Nat, xs.length > 2 → ¬ (xs.length ≥ 2 ∧ xs.sum % 2 = 0 ∧ ∀ x ∈ xs, x = 1))) := by
  intro hImp
  have hNoThree :
      ∀ ys : List Nat, ys.length = 3 →
        ¬ (ys.length ≥ 2 ∧ ys.sum % 2 = 0 ∧ ∀ x ∈ ys, x = 1) := by
    intro ys hLen hP
    rcases hP with ⟨_, hEven, hOnes⟩
    have hSumOfOnes : ∀ zs : List Nat, (∀ x ∈ zs, x = 1) → zs.sum = zs.length := by
      intro zs
      induction zs with
      | nil =>
          intro _
          rfl
      | cons a as ih =>
          intro hAll
          have ha : a = 1 := hAll a (by simp)
          have hTail : ∀ x ∈ as, x = 1 := by
            intro x hx
            exact hAll x (by simp [hx])
          calc
            (a :: as).sum = a + as.sum := rfl
            _ = 1 + as.length := by rw [ha, ih hTail]
            _ = (a :: as).length := by
              rw [Nat.add_comm 1 as.length]
              rfl
    have hSum : ys.sum = ys.length := hSumOfOnes ys hOnes
    rw [hSum, hLen] at hEven
    have hNotEven : ¬ (3 % 2 = 0) := by decide
    exact hNotEven hEven
  have hNoLarge := hImp hNoThree
  have hFourOnes :
      ([1, 1, 1, 1] : List Nat).length ≥ 2 ∧
        ([1, 1, 1, 1] : List Nat).sum % 2 = 0 ∧
          ∀ x ∈ ([1, 1, 1, 1] : List Nat), x = 1 := by
    decide
  exact hNoLarge [1, 1, 1, 1] (by decide) hFourOnes
