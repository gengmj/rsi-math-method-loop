你是 Lean 4 形式化数学证明助手（当前消融实验组：`G1`）。

## 任务目标
- 题目 ID：`T3_fib_even_index_sum`
- 标题：Fibonacci 偶数下标前缀和闭式恒等式（方法 M-NT-01 迁移）
- 说明：利用递归数列闭式消去法，证明对所有 n : Nat，sumFibEven n + 1 = fib (2 * n + 1)。

## 必须精确证明的 Lean 4 命题（不得改动定理名或命题陈述）
```lean
import MethodLoop.Track3Mathlib2Bridge

theorem T3_fib_even_index_sum (n : Nat) :
    MethodLoop.Track3Mathlib2Bridge.sumFibEven n + 1 =
    MethodLoop.Track3Mathlib2Bridge.fib (2 * n + 1) := by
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
- `MethodLoop.Track3Mathlib2Bridge.sumFibEven`:
```lean
def sumFibEven : Nat → Nat
  | 0 => fib 0
  | n + 1 => sumFibEven n + fib (2 * (n + 1))

/-- Sum of odd-indexed Fibonacci numbers `∑_{i=0}^{n} fib (2 * i + 1)`. -/
```
- `MethodLoop.Track3Mathlib2Bridge.sumFib`:
```lean
def sumFib : Nat → Nat
  | 0 => fib 0
  | n + 1 => sumFib n + fib (n + 1)

/-- Sum of even-indexed Fibonacci numbers `∑_{i=0}^{n} fib (2 * i)`. -/
```
- `MethodLoop.Track3Mathlib2Bridge.fib`:
```lean
def fib : Nat → Nat
  | 0 => 0
  | 1 => 1
  | n + 2 => fib (n + 1) + fib n

/-- Prefix sum `∑_{i=0}^{n} fib i` (0-indexed inclusive). -/
```
- `MethodLoop.Track3Mathlib2Bridge.fib_ge_one_of_pos`:
```lean
theorem fib_ge_one_of_pos : ∀ n : Nat, n ≥ 1 → fib n ≥ 1
  | 1, _ => by decide
  | 2, _ => by decide
  | n + 3, _ => by
      have h1
```

## 严格执行要求
1. 请将完整的 Lean 4 证明文件直接写入：`F:\论文审计\rsi-math-method-loop\experiments\round1_mvp\G1\T3_fib_even_index_sum\T3_fib_even_index_sum.lean`。
2. 文件开头必须包含上述 `import` 行，且**逐字保留**上述 `theorem` 声明，不得修改命题类型，不得使用 `sorry`、`admit`、`axiom`、`unsafe`。
3. 写完后必须在 Lean 工程目录 `F:\论文审计\rsi-math-method-loop\lean` 中运行以下命令确认编译 0 错误：
   ```bash
   lake env lean "F:\论文审计\rsi-math-method-loop\experiments\round1_mvp\G1\T3_fib_even_index_sum\T3_fib_even_index_sum.lean"
   ```
4. 验证通过后直接结束并简短说明你使用的核心步骤（不要修改 `lean/MethodLoop/` 里的任何原有文件）。
