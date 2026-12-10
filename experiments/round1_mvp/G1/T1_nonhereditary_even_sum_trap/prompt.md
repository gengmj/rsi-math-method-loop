你是 Lean 4 形式化数学证明助手（当前消融实验组：`G1`）。

## 任务目标
- 题目 ID：`T1_nonhereditary_even_sum_trap`
- 标题：去掉删边单调性后的假排除命题（偶数和长度约束反例）
- 说明：命题声称：若定义 P xs := (xs.length ≥ 2 ∧ xs.sum % 2 = 0 ∧ ∀ x ∈ xs, x = 1)，只要所有长度为 3 的构造都不满足 P，则不存在长度 > 2 的构造满足 P。该命题为假（长度 4 的 [1,1,1,1] 满足 P，因为删边单调性失效）。请用 Lean 证伪（证明命题的否定）。

## 必须精确证明的 Lean 4 命题（不得改动定理名或命题陈述）
```lean
import MethodLoop.Track1Graph

theorem T1_nonhereditary_even_sum_trap :
    ¬ ((∀ ys : List Nat, ys.length = 3 → ¬ (ys.length ≥ 2 ∧ ys.sum % 2 = 0 ∧ ∀ x ∈ ys, x = 1)) →
       (∀ xs : List Nat, xs.length > 2 → ¬ (xs.length ≥ 2 ∧ xs.sum % 2 = 0 ∧ ∀ x ∈ xs, x = 1))) := by
  sorry
```


## 可参考的 Mathlib2 / MethodLoop 定理声明（仅定理，无方法卡）
- `MethodLoop.Track1Graph.hereditary_minimal_obstruction`:
```lean
theorem hereditary_minimal_obstruction {α : Type} {P : List α → Prop} {k : Nat}
    (hHer : Hereditary P)
    (hNoMin : ∀ ys : List α, ys.length = k + 1 → ¬ P ys) :
    ∀ xs : List α, xs.length > k → ¬ P xs
```
- `MethodLoop.Track1Graph.non_hereditary_counterexample`:
```lean
theorem non_hereditary_counterexample :
    ¬ (∀ (P : List Nat → Prop),
        (∀ ys : List Nat, ys.length = 2 → ¬ P ys) →
        ∀ xs : List Nat, xs.length > 1 → ¬ P xs)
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
- `MethodLoop.Track1Graph.HasBoundedWitness`:
```lean
def HasBoundedWitness {α : Type} (P Q : List α → Prop) (k : Nat) : Prop
```
- `MethodLoop.Track2Coding.ternaryAdd`:
```lean
def ternaryAdd : List Nat → List Nat → List Nat
  | [], _ => []
  | _, [] => []
  | x :: xs, y :: ys => ((x + y) % 3) :: ternaryAdd xs ys
```

## 严格执行要求
1. 请将完整的 Lean 4 证明文件直接写入：`F:\论文审计\rsi-math-method-loop\experiments\round1_mvp\G1\T1_nonhereditary_even_sum_trap\T1_nonhereditary_even_sum_trap.lean`。
2. 文件开头必须包含上述 `import` 行，且**逐字保留**上述 `theorem` 声明，不得修改命题类型，不得使用 `sorry`、`admit`、`axiom`、`unsafe`。
3. 写完后必须在 Lean 工程目录 `F:\论文审计\rsi-math-method-loop\lean` 中运行以下命令确认编译 0 错误：
   ```bash
   lake env lean "F:\论文审计\rsi-math-method-loop\experiments\round1_mvp\G1\T1_nonhereditary_even_sum_trap\T1_nonhereditary_even_sum_trap.lean"
   ```
4. 验证通过后直接结束并简短说明你使用的核心步骤（不要修改 `lean/MethodLoop/` 里的任何原有文件）。
