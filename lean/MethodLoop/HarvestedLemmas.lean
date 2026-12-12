/-!
# Reusable proof steps from mathematical formalization

Fold transport and closure, bounded additive decompositions, and finite
counting bounds. These statements need only the Lean core library.
-/

namespace MethodLoop.HarvestedLemmas

universe u v

/-- Transport a right fold without assuming any algebraic laws beyond preservation. -/
theorem foldr_hom_prod {α : Type u} {β : Type v} (op : α → α → α) (e : α)
    (mul : β → β → β) (one : β) (f : α → β)
    (he : f e = one) (hmul : ∀ x y, f (op x y) = mul (f x) (f y))
    (xs : List α) :
    f (xs.foldr op e) = (xs.map f).foldr mul one := by
  induction xs with
  | nil => exact he
  | cons x xs ih =>
    simp only [List.foldr_cons, List.map_cons, hmul, ih]

/-- Prepend a legal summand, spending one slot of the length budget. -/
theorem bounded_sum_insert (P : Nat → Prop) (p n k : Nat)
    (hp : P p) (hpn : p ≤ n)
    (h : ∃ xs : List Nat, xs.length ≤ k ∧ (∀ x ∈ xs, P x) ∧ xs.sum = n - p) :
    ∃ xs : List Nat, xs.length ≤ k + 1 ∧ (∀ x ∈ xs, P x) ∧ xs.sum = n := by
  obtain ⟨xs, hlen, hmem, hsum⟩ := h
  refine ⟨p :: xs, Nat.succ_le_succ hlen, ?_, ?_⟩
  · intro x hx
    rcases List.mem_cons.mp hx with rfl | hx
    · exact hp
    · exact hmem x hx
  · rw [List.sum_cons, hsum]
    omega

/-- Subtracting an odd legal summand selects the opposite parity's interval base. -/
theorem bounded_parity_sum_step (P : Nat → Prop) (p n k lo hi : Nat)
    (hp : P p) (hodd : p % 2 = 1) (hpn : p ≤ n)
    (hlo : lo ≤ n - p) (hhi : n - p ≤ hi)
    (evenBase : ∀ m, lo ≤ m → m ≤ hi → m % 2 = 0 →
      ∃ xs : List Nat, xs.length ≤ k ∧ (∀ x ∈ xs, P x) ∧ xs.sum = m)
    (oddBase : ∀ m, lo ≤ m → m ≤ hi → m % 2 = 1 →
      ∃ xs : List Nat, xs.length ≤ k ∧ (∀ x ∈ xs, P x) ∧ xs.sum = m) :
    ∃ xs : List Nat, xs.length ≤ k + 1 ∧ (∀ x ∈ xs, P x) ∧ xs.sum = n := by
  apply bounded_sum_insert P p n k hp hpn
  by_cases hn : n % 2 = 0
  · exact oddBase (n - p) hlo hhi (by omega)
  · exact evenBase (n - p) hlo hhi (by omega)

/-- Normalization at the unit determines the auxiliary scaling function on the domain. -/
theorem scaling_auxiliary_forced {α : Type u} (D : α → Prop) (one : α)
    (mul T F : α → α → α) (hOne : D one)
    (hMul : ∀ u, D u → mul u one = u) (hT : ∀ u, D u → T u one = u)
    (hScale : ∀ u v a, D u → D v → D a →
      T (mul a u) (mul a v) = F a (T u v)) :
    ∀ a u, D a → D u → F a u = T (mul a u) a := by
  intro a u ha hu
  have h := hScale u one a hu hOne ha
  rw [hMul a ha, hT u hu] at h
  exact h.symm

/-- If a fold escapes a closed predicate, at least one input escapes it. -/
theorem nonclosed_fold_has_witness {α : Type u} (Closed : α → Prop) (zero : α)
    (add : α → α → α) (hzero : Closed zero)
    (hadd : ∀ x y, Closed x → Closed y → Closed (add x y))
    (xs : List α) (h : ¬ Closed (xs.foldr add zero)) :
    ∃ x ∈ xs, ¬ Closed x := by
  classical
  induction xs with
  | nil => exact False.elim (h hzero)
  | cons x xs ih =>
    by_cases hx : Closed x
    · have htail : ¬ Closed (xs.foldr add zero) := fun ht => h (hadd _ _ hx ht)
      obtain ⟨y, hy, hny⟩ := ih htail
      exact ⟨y, List.mem_cons_of_mem _ hy, hny⟩
    · exact ⟨x, List.mem_cons_self, hx⟩

/-- Every nonzero ternary coordinate contributes exactly one to the square sum. -/
theorem ternary_sq_sum_eq_support_length (v : List Int)
    (h : ∀ x ∈ v, x = -1 ∨ x = 0 ∨ x = 1) :
    (v.map (fun x => x * x)).sum = ((v.filter (fun x => x != 0)).length : Int) := by
  induction v with
  | nil => rfl
  | cons x xs ih =>
    have htail := ih (fun y hy => h y (List.mem_cons_of_mem x hy))
    rcases h x List.mem_cons_self with rfl | rfl | rfl <;>
      simp [htail, Int.add_comm]

/-- An injective assignment to dominating values bounds the size of every upper tail. -/
theorem injective_tail_count_le {α : Type u} (s : List α) (t : List Nat)
    (a f : α → Nat) (hs : s.Nodup)
    (hinj : ∀ i ∈ s, ∀ j ∈ s, f i = f j → i = j)
    (hmem : ∀ i ∈ s, f i ∈ t) (hdom : ∀ i ∈ s, a i ≤ f i) (x : Nat) :
    (s.filter (fun i => decide (x ≤ a i))).length ≤
      (t.filter (fun r => decide (x ≤ r))).length := by
  have hmap : (s.map f).Nodup := by
    apply List.pairwise_map.mpr
    exact hs.imp_of_mem (fun hi hj hne heq => hne (hinj _ hi _ hj heq))
  let keep := fun i => decide (x ≤ a i)
  have hnodup : ((s.filter keep).map f).Nodup :=
    ((List.filter_sublist (p := keep) (l := s)).map f).nodup hmap
  rw [← List.length_map (as := s.filter keep) f]
  refine hnodup.length_le_of_subset ?_
  intro r hr
  obtain ⟨i, hi, rfl⟩ := List.mem_map.mp hr
  have ⟨his, hix⟩ := List.mem_filter.mp hi
  have hle : x ≤ a i := of_decide_eq_true hix
  exact List.mem_filter.mpr ⟨hmem i his, decide_eq_true (Nat.le_trans hle (hdom i his))⟩

/-- A cover may overlap and may repeat elements within each bucket. -/
theorem finite_cover_length_le {α : Type u} (s : List α) (buckets : List (List α))
    (hs : s.Nodup) (hcover : ∀ x ∈ s, ∃ b ∈ buckets, x ∈ b) :
    s.length ≤ (buckets.map List.length).sum := by
  have hsub : s ⊆ buckets.flatten := by
    intro x hx
    exact List.mem_flatten.mpr (hcover x hx)
  rw [← List.length_flatten]
  exact hs.length_le_of_subset hsub

/-- Cancel a strictly positive scale after chaining the two integer bounds. -/
theorem relative_gap_nat_bound (C n p k : Nat)
    (hc : 0 < C) (hgap : C * (n - p) ≤ n) (hcap : n ≤ C * k) :
    n - p ≤ k := by
  have hscaled : C * (n - p) ≤ C * k := Nat.le_trans hgap hcap
  exact Nat.le_of_mul_le_mul_left hscaled hc

/-- Once all tail values exceed the threshold, the sublevel set fits in a finite range. -/
theorem eventually_above_sublevel_bounded (f : Nat → Nat) (N b : Nat)
    (htail : ∀ n, N ≤ n → b < f n) (n : Nat) (hn : f n ≤ b) :
    n ∈ List.range N := by
  apply List.mem_range.mpr
  exact Nat.lt_of_not_ge (fun h => Nat.not_lt_of_ge hn (htail n h))

end MethodLoop.HarvestedLemmas
