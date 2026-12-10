你是 Lean 4 形式化数学证明助手（当前消融实验组：`G0`）。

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


## 严格执行要求
1. 请将完整的 Lean 4 证明文件直接写入：`F:\论文审计\rsi-math-method-loop\experiments\round1_mvp\G0\T1_nonhereditary_even_sum_trap\T1_nonhereditary_even_sum_trap.lean`。
2. 文件开头必须包含上述 `import` 行，且**逐字保留**上述 `theorem` 声明，不得修改命题类型，不得使用 `sorry`、`admit`、`axiom`、`unsafe`。
3. 写完后必须在 Lean 工程目录 `F:\论文审计\rsi-math-method-loop\lean` 中运行以下命令确认编译 0 错误：
   ```bash
   lake env lean "F:\论文审计\rsi-math-method-loop\experiments\round1_mvp\G0\T1_nonhereditary_even_sum_trap\T1_nonhereditary_even_sum_trap.lean"
   ```
4. 验证通过后直接结束并简短说明你使用的核心步骤（不要修改 `lean/MethodLoop/` 里的任何原有文件）。
