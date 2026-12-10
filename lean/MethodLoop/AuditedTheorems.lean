import MethodLoop.Track1Graph
import MethodLoop.Track2Coding
import MethodLoop.Track3Mathlib2Bridge

namespace MethodLoop.AuditedTheorems

/-! ## A. Kernel-checked results promoted from round1_mvp/G2 -/

theorem bounded_witness_obstruction {α : Type} {P Q : List α → Prop} {k : Nat}
    (hWit : MethodLoop.Track1Graph.HasBoundedWitness P Q k)
    (hNoQ : ∀ ws : List α, ws.length = k + 1 → ¬ Q ws) :
    ∀ xs : List α, xs.length > k → ¬ P xs := by
  intro xs hlen hP
  obtain ⟨ws, hwsLen, hQ⟩ := hWit xs hlen hP
  exact hNoQ ws hwsLen hQ

theorem xor_weight_overlap_identity (u v : List Bool) (hlen : u.length = v.length) :
    MethodLoop.Track2Coding.hammingWeight (MethodLoop.Track2Coding.xorVec u v) +
      2 * MethodLoop.Track2Coding.commonOnes u v =
    MethodLoop.Track2Coding.hammingWeight u + MethodLoop.Track2Coding.hammingWeight v := by
  have hformula : ∀ (xs ys : List Bool), xs.length = ys.length →
      MethodLoop.Track2Coding.hammingWeight (MethodLoop.Track2Coding.xorVec xs ys) +
        2 * MethodLoop.Track2Coding.commonOnes xs ys =
      MethodLoop.Track2Coding.hammingWeight xs + MethodLoop.Track2Coding.hammingWeight ys := by
    intro xs
    induction xs with
    | nil =>
        intro ys h
        cases ys with
        | nil => simp [MethodLoop.Track2Coding.xorVec,
            MethodLoop.Track2Coding.hammingWeight, MethodLoop.Track2Coding.commonOnes]
        | cons b bs => simp at h
    | cons a as ih =>
        intro ys h
        cases ys with
        | nil => simp at h
        | cons b bs =>
            have htail : as.length = bs.length := by simpa using h
            have hrec := ih bs htail
            cases a <;> cases b <;>
              simp [MethodLoop.Track2Coding.xorVec, MethodLoop.Track2Coding.hammingWeight,
                MethodLoop.Track2Coding.commonOnes] at hrec ⊢ <;> omega
  exact hformula u v hlen

theorem ternary_even_weight_not_closed :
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

theorem fib_even_index_sum (n : Nat) :
    MethodLoop.Track3Mathlib2Bridge.sumFibEven n + 1 =
    MethodLoop.Track3Mathlib2Bridge.fib (2 * n + 1) := by
  induction n with
  | zero => rfl
  | succ n ih =>
      simp only [MethodLoop.Track3Mathlib2Bridge.sumFibEven]
      have hstep :
          MethodLoop.Track3Mathlib2Bridge.fib (2 * (n + 1) + 1) =
            MethodLoop.Track3Mathlib2Bridge.fib (2 * (n + 1)) +
              MethodLoop.Track3Mathlib2Bridge.fib (2 * n + 1) := by
        have hidx : 2 * (n + 1) + 1 = (2 * n + 1) + 2 := by omega
        have hidx' : 2 * (n + 1) = (2 * n + 1) + 1 := by omega
        rw [hidx, hidx']
        rfl
      omega

/-! ## B. Reusable components of validated audits

Source labels identify the calculation being abstracted, rather than equating the
component with the full paper theorem. -/

/-- arXiv:1107.5544, Corollary 3.2: count occupied vertices of a uniform matching. -/
theorem uniform_matching_bound {α : Type} (edges : List (List α)) (vertices : List α)
    (k : Nat) (uniform : ∀ e ∈ edges, e.length = k)
    (disjoint : edges.flatten.Nodup) (inside : edges.flatten ⊆ vertices) :
    k * edges.length ≤ vertices.length := by
  have sz : edges.flatten.length = k * edges.length := by
    clear disjoint inside
    induction edges with
    | nil => simp
    | cons e es ih =>
      have tail := ih (fun x hx => uniform x (by simp [hx]))
      simp only [List.flatten_cons, List.length_append, List.length_cons]
      rw [uniform e (by simp), tail, Nat.mul_succ, Nat.add_comm]
  exact sz ▸ disjoint.length_le_of_subset inside

/-- arXiv:1403.2155, Theorem 3.5: count both ends of each edge.
    The incidence buckets group the same endpoint occurrences by vertex. -/
theorem degree_sum_twice_edges {α : Type} (edges : List (α × α)) (buckets : List (List α))
    (incidence : buckets.flatten.Perm (edges.flatMap fun e => [e.1, e.2])) :
    (buckets.map List.length).sum = 2 * edges.length := by
  rw [← List.length_flatten, incidence.length_eq]
  clear incidence
  induction edges with
  | nil => rfl
  | cons e es ih => simp [List.flatMap_cons, ih, Nat.mul_succ]

/-- arXiv:1403.2155, Theorem 3.5: the incidence count gives the handshake parity test. -/
theorem degree_sum_even {α : Type} (edges : List (α × α)) (buckets : List (List α))
    (h : buckets.flatten.Perm (edges.flatMap fun e => [e.1, e.2])) :
    (buckets.map List.length).sum % 2 = 0 := by
  rw [degree_sum_twice_edges edges buckets h]; omega

/-- arXiv:1403.2155, Theorem 3.5 → Corollary 3.6: the edge correction
    in the determinant congruence vanishes upon reduction modulo four. -/
theorem discard_edge_correction (d base e n : Int)
    (h : (d - (base + 4 * e * n)) % 8 = 0) : (d - base) % 4 = 0 := by
  rw [Int.mul_assoc] at h
  omega

/-- arXiv:1002.2208, Lemma 5.2: independence lifts from degree s to t
    (s ≤ t < p in the field application). Freeze the last t-s inputs at x:
    every high-degree relation contracts to a low-degree relation, while a
    nonzero coefficient family survives at some x. -/
theorem independence_by_contraction {C X : Type} (zero : C)
    (low high : C → Prop) (contract : C → X → C)
    (indep : ∀ μ, low μ → μ = zero)
    (freeze : ∀ c, high c → ∀ x, low (contract c x))
    (detect : ∀ c, c ≠ zero → ∃ x, contract c x ≠ zero) :
    ∀ c, high c → c = zero := by
  intro c hc
  apply Classical.byContradiction
  intro hn
  obtain ⟨x, hx⟩ := detect c hn
  exact hx (indep _ (freeze c hc x))

/-- arXiv:1605.09223, Proposition 2: extend a two-summand rank estimate to a finite decomposition. -/
theorem finite_sum_rank_bound {α : Type} (combine : α → α → α) (zero : α)
    (rank : α → Nat) (hz : rank zero = 0)
    (subadd : ∀ a b, rank (combine a b) ≤ rank a + rank b) (xs : List α) :
    rank (xs.foldr combine zero) ≤ (xs.map rank).sum := by
  induction xs with
  | nil => simp [hz]
  | cons a xs ih => exact Nat.le_trans (subadd a _) (Nat.add_le_add_left ih _)

/-! ## Independent arithmetic and sequence tools -/

/-- Restrict a certificate along an explicitly established inclusion of test families. -/
theorem restrict_test_family {α : Type} {strong weak passes : α → Prop}
    (incl : ∀ x, weak x → strong x) (cert : ∀ x, strong x → passes x) :
    ∀ x, weak x → passes x := fun x hx => cert x (incl x hx)

theorem weight_ratio_positive (q lo hi : Nat) (h : (q-1)*hi < q*lo) : 0 < lo := by
  cases lo <;> simp_all

theorem weight_ratio_scale (q lo hi c : Nat) (hc : 0 < c) :
    ((q-1)*(hi*c) < q*(lo*c)) ↔ ((q-1)*hi < q*lo) := by
  simp only [← Nat.mul_assoc, Nat.mul_lt_mul_right hc]

/-- Aperiodic correlation of a sign sequence, using both overlapping windows. -/
def correlation (s : List Int) (k : Nat) : Int :=
  (List.zipWith (· * ·) (s.take (s.length-k)) (s.drop k)).sum

theorem correlation_negate (s : List Int) (k : Nat) :
    correlation (s.map (· * (-1))) k = correlation s k := by
  simp only [correlation, List.length_map, ← List.map_take, ← List.map_drop, List.zipWith_map]
  simp [Int.neg_mul_neg]

theorem correlation_reverse (s : List Int) (k : Nat) (hk : k ≤ s.length) :
    correlation s.reverse k = correlation s k := by
  have hlen : (s.drop k).length = (s.take (s.length-k)).length := by simp
  simp only [correlation, List.length_reverse, List.take_reverse, List.drop_reverse,
    Nat.sub_sub_self hk]
  rw [← List.reverse_zipWith hlen, List.sum_reverse]
  congr 1
  exact List.zipWith_comm_of_comm Int.mul_comm

/-- Sum of squared aperiodic correlations at the chosen lags. -/
def correlationEnergy (s : List Int) (lags : List Nat) : Int :=
  (lags.map fun k => correlation s k ^ 2).sum

theorem energy_negate (s : List Int) (lags : List Nat) :
    correlationEnergy (s.map (· * (-1))) lags = correlationEnergy s lags := by
  simp only [correlationEnergy, correlation_negate]

theorem energy_reverse (s : List Int) (lags : List Nat) (h : ∀ k ∈ lags, k ≤ s.length) :
    correlationEnergy s.reverse lags = correlationEnergy s lags := by
  unfold correlationEnergy
  congr 1
  apply List.map_congr_left
  intro k hk
  rw [correlation_reverse s k (h k hk)]

end MethodLoop.AuditedTheorems
