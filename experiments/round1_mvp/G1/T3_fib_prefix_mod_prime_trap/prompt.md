你是 Lean 4 形式化数学证明助手（当前消融实验组：`G1`）。

## 任务目标
- 题目 ID：`T3_fib_prefix_mod_prime_trap`
- 标题：Fibonacci 前 p 项和模 p 恒为 0 假命题（RSI-Math p3_thm1 风格反例）
- 说明：命题错误声称对所有 n ≥ 2，sumFib (n - 1) % n = 0。请用 Lean 证伪（例如 n = 3 时 sumFib 2 = 2，2 % 3 ≠ 0）。

## 必须精确证明的 Lean 4 命题（不得改动定理名或命题陈述）
```lean
import MethodLoop.Track3Mathlib2Bridge

theorem T3_fib_prefix_mod_prime_trap :
    ¬ (∀ n : Nat, n ≥ 2 → MethodLoop.Track3Mathlib2Bridge.sumFib (n - 1) % n = 0) := by
  sorry
```


## 可参考的 Mathlib2 / MethodLoop 定理声明（仅定理，无方法卡）
- `MethodLoop.Track3Mathlib2Bridge.sumFibOdd`:
```lean
def sumFibOdd : Nat → Nat
  | 0 => fib 1
  | n + 1 => sumFibOdd n + fib (2 * (n + 1) + 1)

/--
Core Theorem (`M-NT-01` source, aligned with RSI-Math `arXiv:2504.09938` `p3_thm1_corrected`):
Closed-form elimination of the prefix sum of Fibonacci numbers.
-/
```
- `MethodLoop.Track3Mathlib2Bridge.sumFib`:
```lean
def sumFib : Nat → Nat
  | 0 => fib 0
  | n + 1 => sumFib n + fib (n + 1)

/-- Sum of even-indexed Fibonacci numbers `∑_{i=0}^{n} fib (2 * i)`. -/
```
- `MethodLoop.Track3Mathlib2Bridge.fib_sum_identity`:
```lean
theorem fib_sum_identity : ∀ n : Nat, sumFib n + 1 = fib (n + 2)
  | 0 => rfl
  | n + 1 => by
      have ih
```
- `MethodLoop.Track3Mathlib2Bridge.sumFibEven`:
```lean
def sumFibEven : Nat → Nat
  | 0 => fib 0
  | n + 1 => sumFibEven n + fib (2 * (n + 1))

/-- Sum of odd-indexed Fibonacci numbers `∑_{i=0}^{n} fib (2 * i + 1)`. -/
```
- `MethodLoop.Track3Mathlib2Bridge.sumFib_mod_eq`:
```lean
theorem sumFib_mod_eq (n m : Nat) :
    sumFib n % m = (fib (n + 2) - 1) % m
```

## 严格执行要求
1. 请将完整的 Lean 4 证明文件直接写入：`F:\论文审计\rsi-math-method-loop\experiments\round1_mvp\G1\T3_fib_prefix_mod_prime_trap\T3_fib_prefix_mod_prime_trap.lean`。
2. 文件开头必须包含上述 `import` 行，且**逐字保留**上述 `theorem` 声明，不得修改命题类型，不得使用 `sorry`、`admit`、`axiom`、`unsafe`。
3. 写完后必须在 Lean 工程目录 `F:\论文审计\rsi-math-method-loop\lean` 中运行以下命令确认编译 0 错误：
   ```bash
   lake env lean "F:\论文审计\rsi-math-method-loop\experiments\round1_mvp\G1\T3_fib_prefix_mod_prime_trap\T3_fib_prefix_mod_prime_trap.lean"
   ```
4. 验证通过后直接结束并简短说明你使用的核心步骤（不要修改 `lean/MethodLoop/` 里的任何原有文件）。
