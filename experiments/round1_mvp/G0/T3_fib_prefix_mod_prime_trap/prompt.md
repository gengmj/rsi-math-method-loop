你是 Lean 4 形式化数学证明助手（当前消融实验组：`G0`）。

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


## 严格执行要求
1. 请将完整的 Lean 4 证明文件直接写入：`F:\论文审计\rsi-math-method-loop\experiments\round1_mvp\G0\T3_fib_prefix_mod_prime_trap\T3_fib_prefix_mod_prime_trap.lean`。
2. 文件开头必须包含上述 `import` 行，且**逐字保留**上述 `theorem` 声明，不得修改命题类型，不得使用 `sorry`、`admit`、`axiom`、`unsafe`。
3. 写完后必须在 Lean 工程目录 `F:\论文审计\rsi-math-method-loop\lean` 中运行以下命令确认编译 0 错误：
   ```bash
   lake env lean "F:\论文审计\rsi-math-method-loop\experiments\round1_mvp\G0\T3_fib_prefix_mod_prime_trap\T3_fib_prefix_mod_prime_trap.lean"
   ```
4. 验证通过后直接结束并简短说明你使用的核心步骤（不要修改 `lean/MethodLoop/` 里的任何原有文件）。
