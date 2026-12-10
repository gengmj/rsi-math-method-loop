你是 Lean 4 形式化数学证明助手（当前消融实验组：`G2`）。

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


## 入口一/二检索到的支撑定理（Mathlib2 / MethodLoop）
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
- `MethodLoop.Track1Graph.hereditary_drop_suffix`:
```lean
theorem hereditary_drop_suffix {α : Type} {P : List α → Prop}
    (hHer : Hereditary P) :
    ∀ (d : Nat) (xs : List α), P xs → P (xs.drop d)
  | 0, _, h => h
  | _ + 1, [], h => h
  | d + 1, x :: xs, h => hereditary_drop_suffix hHer d xs (hHer x xs h)

/--
Core Theorem (`M-GRAPH-01` source):
If deleting an edge never breaks validity (`Hereditary P`), and no structure of exact
minimal over-limit size `k + 1` is valid, then NO structure of size `> k` is valid.
-/
```
- `MethodLoop.Track3Mathlib2Bridge.fib_ge_one_of_pos`:
```lean
theorem fib_ge_one_of_pos : ∀ n : Nat, n ≥ 1 → fib n ≥ 1
  | 1, _ => by decide
  | 2, _ => by decide
  | n + 3, _ => by
      have h1
```
- `MethodLoop.Track3Mathlib2Bridge.fib_sum_mod5_counterexample`:
```lean
theorem fib_sum_mod5_counterexample : sumFib 4 % 5 ≠ 1
```

## 入口二检索到的结构化证明方法卡（含前提、失败边界与变体方向）
### [M-NT-01] 递推求和闭式消去 + 有限模边界快筛（RSI-Math p3_thm1 同族）
- **解决的卡点**：需要证明递归数列前缀和（如 sumFib / sumFibEven / sumFibOdd）的闭式恒等式，或判断某模 p 余数结论是否对所有素数成立。
- **核心转化**：对上标 n 做简单数学归纳，利用递归定义把新一项并入 fib 的相邻两项递推关系（fib (k+2) = fib (k+1) + fib k），消去求和号得到闭式后再取模；对于带模条件的全称命题，先用 Python 在 p ∈ {2, 3, 5, 7, 11, 13} 暴力验算，有反例直接用 Lean 的 decide 构造反例证伪。
- **依赖前提**：严格核对求和下标是 0-based（fib 0 = 0）还是 1-based（差 1 是最常见误报源）; 涉及减法（fib (n+2) - 1）在 Nat 上需先证 fib (n+2) ≥ 1 以防 Nat 截断减法陷阱
- **失效条件/反例边界**：Fibonacci 模 p 性质在退化素数 p = 2, 3, 5 上常出现例外（如 fib_sum_mod5_counterexample：sumFib 4 % 5 = 2 ≠ 1，以及 RSI-Math arXiv:2504.09938 的 p > 5 前提）；忽略小素数边界会直接导致假全称命题。
- **条件不满足时的变体方向**：对于奇偶下标分离求和（sumFibEven / sumFibOdd），同样按 n 归纳，展开 fib (2*n + 3) = fib (2*n + 2) + fib (2*n + 1) 即可一步闭合。

## Python 小参数反例快筛结果
- 状态：`counterexample_found`
- 输出：
```text
PREFILTER COUNTEREXAMPLE: n=2, sumFib(1)=1, 1%2=1 != 0
```

## 严格执行要求
1. 请将完整的 Lean 4 证明文件直接写入：`F:\论文审计\rsi-math-method-loop\experiments\round1_mvp\G2\T3_fib_prefix_mod_prime_trap\T3_fib_prefix_mod_prime_trap.lean`。
2. 文件开头必须包含上述 `import` 行，且**逐字保留**上述 `theorem` 声明，不得修改命题类型，不得使用 `sorry`、`admit`、`axiom`、`unsafe`。
3. 写完后必须在 Lean 工程目录 `F:\论文审计\rsi-math-method-loop\lean` 中运行以下命令确认编译 0 错误：
   ```bash
   lake env lean "F:\论文审计\rsi-math-method-loop\experiments\round1_mvp\G2\T3_fib_prefix_mod_prime_trap\T3_fib_prefix_mod_prime_trap.lean"
   ```
4. 验证通过后直接结束并简短说明你使用的核心步骤（不要修改 `lean/MethodLoop/` 里的任何原有文件）。
