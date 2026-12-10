import MethodLoop.Track3Mathlib2Bridge

theorem T3_fib_prefix_mod_prime_trap :
    ¬ (∀ n : Nat, n ≥ 2 → MethodLoop.Track3Mathlib2Bridge.sumFib (n - 1) % n = 0) := by
  intro h
  have h2 := h 2 (by decide)
  have hne : MethodLoop.Track3Mathlib2Bridge.sumFib 1 % 2 ≠ 0 := by decide
  exact hne h2
