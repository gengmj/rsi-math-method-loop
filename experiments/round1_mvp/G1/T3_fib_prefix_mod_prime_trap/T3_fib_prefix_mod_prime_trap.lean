import MethodLoop.Track3Mathlib2Bridge

theorem T3_fib_prefix_mod_prime_trap :
    ¬ (∀ n : Nat, n ≥ 2 → MethodLoop.Track3Mathlib2Bridge.sumFib (n - 1) % n = 0) := by
  intro h
  have h3 := h 3 (by decide)
  change MethodLoop.Track3Mathlib2Bridge.sumFib 2 % 3 = 0 at h3
  have hsum : MethodLoop.Track3Mathlib2Bridge.sumFib 2 = 2 := by decide
  rw [hsum] at h3
  have hmod : 2 % 3 = 2 := by decide
  rw [hmod] at h3
  have hne : 2 ≠ 0 := by decide
  exact hne h3
