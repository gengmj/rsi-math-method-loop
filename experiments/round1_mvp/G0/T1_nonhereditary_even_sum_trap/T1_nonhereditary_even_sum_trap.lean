import MethodLoop.Track1Graph

theorem T1_nonhereditary_even_sum_trap :
    ¬ ((∀ ys : List Nat, ys.length = 3 → ¬ (ys.length ≥ 2 ∧ ys.sum % 2 = 0 ∧ ∀ x ∈ ys, x = 1)) →
       (∀ xs : List Nat, xs.length > 2 → ¬ (xs.length ≥ 2 ∧ xs.sum % 2 = 0 ∧ ∀ x ∈ xs, x = 1))) := by
  intro h
  have hA : ∀ ys : List Nat, ys.length = 3 →
      ¬ (ys.length ≥ 2 ∧ ys.sum % 2 = 0 ∧ ∀ x ∈ ys, x = 1) := by
    intro ys hlen hP
    have sum_eq : ∀ zs : List Nat, (∀ x ∈ zs, x = 1) → zs.sum = zs.length := by
      intro zs
      induction zs with
      | nil => intro hall; rfl
      | cons a zs ih =>
        intro hall
        have ha : a = 1 := hall a (by simp)
        have htail : ∀ x ∈ zs, x = 1 := by
          intro x hx
          exact hall x (by simp [hx])
        subst a
        simp [ih htail, Nat.add_comm]
    have hsum : ys.sum = ys.length := sum_eq ys hP.2.2
    have hodd : 3 % 2 = 0 := by simpa [hsum, hlen] using hP.2.1
    exact (by decide : ¬ (3 % 2 = 0)) hodd
  have hB := h hA
  have hxs : ([1, 1, 1, 1] : List Nat).length > 2 := by decide
  have hP : ([1, 1, 1, 1] : List Nat).length ≥ 2 ∧
      ([1, 1, 1, 1] : List Nat).sum % 2 = 0 ∧
      ∀ x ∈ ([1, 1, 1, 1] : List Nat), x = 1 := by
    constructor
    · decide
    constructor
    · decide
    · intro x hx
      simp at hx
      exact hx
  exact (hB [1, 1, 1, 1] hxs) hP
