namespace MethodLoop.Track3Mathlib2Bridge

/-- Standard Fibonacci sequence (`fib 0 = 0`, `fib 1 = 1`), aligned with RSI-Math `p3_thm1`. -/
def fib : Nat → Nat
  | 0 => 0
  | 1 => 1
  | n + 2 => fib (n + 1) + fib n

/-- Prefix sum `∑_{i=0}^{n} fib i` (0-indexed inclusive). -/
def sumFib : Nat → Nat
  | 0 => fib 0
  | n + 1 => sumFib n + fib (n + 1)

/-- Sum of even-indexed Fibonacci numbers `∑_{i=0}^{n} fib (2 * i)`. -/
def sumFibEven : Nat → Nat
  | 0 => fib 0
  | n + 1 => sumFibEven n + fib (2 * (n + 1))

/-- Sum of odd-indexed Fibonacci numbers `∑_{i=0}^{n} fib (2 * i + 1)`. -/
def sumFibOdd : Nat → Nat
  | 0 => fib 1
  | n + 1 => sumFibOdd n + fib (2 * (n + 1) + 1)

/--
Core Theorem (`M-NT-01` source, aligned with RSI-Math `arXiv:2504.09938` `p3_thm1_corrected`):
Closed-form elimination of the prefix sum of Fibonacci numbers.
-/
theorem fib_sum_identity : ∀ n : Nat, sumFib n + 1 = fib (n + 2)
  | 0 => rfl
  | n + 1 => by
      have ih := fib_sum_identity n
      simp only [sumFib]
      have hstep : fib (n + 1 + 2) = fib (n + 2) + fib (n + 1) := rfl
      omega

/--
Modular reduction corollary (`M-NT-01`):
Evaluating `sumFib n % m` reduces directly to `(fib (n + 2) - 1) % m` once `fib (n + 2) ≥ 1`.
-/
theorem fib_ge_one_of_pos : ∀ n : Nat, n ≥ 1 → fib n ≥ 1
  | 1, _ => by decide
  | 2, _ => by decide
  | n + 3, _ => by
      have h1 := fib_ge_one_of_pos (n + 2) (by omega)
      have hstep : fib (n + 3) = fib (n + 2) + fib (n + 1) := rfl
      omega

theorem sumFib_mod_eq (n m : Nat) :
    sumFib n % m = (fib (n + 2) - 1) % m := by
  have h := fib_sum_identity n
  have hge : fib (n + 2) ≥ 1 := fib_ge_one_of_pos (n + 2) (by omega)
  have heq : sumFib n = fib (n + 2) - 1 := by omega
  rw [heq]

/--
Failure-boundary counterexample (`M-NT-01` degenerate/off-by-one trap):
At `p = 5`, `sumFib 4 % 5 = 2 ≠ 1` (unlike `p > 5` cases in `arXiv:2504.09938`).
-/
theorem fib_sum_mod5_counterexample : sumFib 4 % 5 ≠ 1 := by
  decide

end MethodLoop.Track3Mathlib2Bridge
