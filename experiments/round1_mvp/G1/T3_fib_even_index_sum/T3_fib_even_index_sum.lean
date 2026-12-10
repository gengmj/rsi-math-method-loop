import MethodLoop.Track3Mathlib2Bridge

theorem T3_fib_even_index_sum (n : Nat) :
    MethodLoop.Track3Mathlib2Bridge.sumFibEven n + 1 =
    MethodLoop.Track3Mathlib2Bridge.fib (2 * n + 1) := by
  induction n with
  | zero => rfl
  | succ n ih =>
      simp only [MethodLoop.Track3Mathlib2Bridge.sumFibEven]
      have hEven : 2 * (n + 1) = (2 * n + 1) + 1 := by omega
      rw [hEven]
      have hFib :
          MethodLoop.Track3Mathlib2Bridge.fib (2 * n + 1 + 1 + 1) =
          MethodLoop.Track3Mathlib2Bridge.fib (2 * n + 1 + 1) +
            MethodLoop.Track3Mathlib2Bridge.fib (2 * n + 1) := rfl
      omega
