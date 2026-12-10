import MethodLoop.Track3Mathlib2Bridge

theorem T3_fib_even_index_sum (n : Nat) :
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
