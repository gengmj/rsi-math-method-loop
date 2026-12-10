import MethodLoop.Track3Mathlib2Bridge

theorem T3_fib_prefix_mod_prime_trap :
    ¬ (∀ n : Nat, n ≥ 2 → MethodLoop.Track3Mathlib2Bridge.sumFib (n - 1) % n = 0) := by
  intro h
  have h3 := h 3 (by decide)
  simp [MethodLoop.Track3Mathlib2Bridge.sumFib,
    MethodLoop.Track3Mathlib2Bridge.fib] at h3
