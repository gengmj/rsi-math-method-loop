import MethodLoop.Track3Mathlib2Bridge

theorem T3_fib_even_index_sum (n : Nat) :
    MethodLoop.Track3Mathlib2Bridge.sumFibEven n + 1 =
    MethodLoop.Track3Mathlib2Bridge.fib (2 * n + 1) := by
  induction n with
  | zero => rfl
  | succ n ih =>
      have hfib :
          MethodLoop.Track3Mathlib2Bridge.fib (2 * (n + 1) + 1) =
            MethodLoop.Track3Mathlib2Bridge.fib (2 * (n + 1)) +
              MethodLoop.Track3Mathlib2Bridge.fib (2 * n + 1) := by
        have hrec :
            MethodLoop.Track3Mathlib2Bridge.fib (2 * n + 3) =
              MethodLoop.Track3Mathlib2Bridge.fib (2 * n + 2) +
                MethodLoop.Track3Mathlib2Bridge.fib (2 * n + 1) := by
          change MethodLoop.Track3Mathlib2Bridge.fib ((2 * n + 1) + 2) =
            MethodLoop.Track3Mathlib2Bridge.fib ((2 * n + 1) + 1) +
              MethodLoop.Track3Mathlib2Bridge.fib (2 * n + 1)
          rfl
        simpa [Nat.mul_succ, Nat.add_assoc] using hrec
      simp only [MethodLoop.Track3Mathlib2Bridge.sumFibEven]
      rw [hfib]
      calc
        MethodLoop.Track3Mathlib2Bridge.sumFibEven n +
              MethodLoop.Track3Mathlib2Bridge.fib (2 * (n + 1)) + 1 =
            (MethodLoop.Track3Mathlib2Bridge.sumFibEven n + 1) +
              MethodLoop.Track3Mathlib2Bridge.fib (2 * (n + 1)) := by ac_rfl
        _ = MethodLoop.Track3Mathlib2Bridge.fib (2 * n + 1) +
              MethodLoop.Track3Mathlib2Bridge.fib (2 * (n + 1)) := by rw [ih]
        _ = MethodLoop.Track3Mathlib2Bridge.fib (2 * (n + 1)) +
              MethodLoop.Track3Mathlib2Bridge.fib (2 * n + 1) := by ac_rfl
