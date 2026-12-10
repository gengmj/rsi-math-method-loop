你是 Lean 4 形式化数学证明助手（当前消融实验组：`G1`）。

## 任务目标
- 题目 ID：`T2_ternary_even_weight_trap`
- 标题：三元码偶汉明重量封闭性假命题（方法 M-CODE-01 失败边界证伪）
- 说明：命题错误地将二元偶重码封闭性推广到三元码：声称任意等长三元向量 u, v 若汉明重量均为偶数，则逐位模 3 和 ternaryAdd u v 的汉明重量仍为偶数。请用 Lean 证伪。

## 必须精确证明的 Lean 4 命题（不得改动定理名或命题陈述）
```lean
import MethodLoop.Track2Coding

theorem T2_ternary_even_weight_trap :
    ¬ (∀ u v : List Nat, u.length = v.length →
        MethodLoop.Track2Coding.ternaryWeight u % 2 = 0 →
        MethodLoop.Track2Coding.ternaryWeight v % 2 = 0 →
        MethodLoop.Track2Coding.ternaryWeight (MethodLoop.Track2Coding.ternaryAdd u v) % 2 = 0) := by
  sorry
```


## 可参考的 Mathlib2 / MethodLoop 定理声明（仅定理，无方法卡）
- `MethodLoop.Track2Coding.hammingWeight`:
```lean
def hammingWeight : List Bool → Nat
  | [] => 0
  | b :: bs => (if b then 1 else 0) + hammingWeight bs

/-- Bitwise XOR of two binary codewords (truncating at the shorter length). -/
```
- `MethodLoop.Track2Coding.ternaryAdd`:
```lean
def ternaryAdd : List Nat → List Nat → List Nat
  | [], _ => []
  | _, [] => []
  | x :: xs, y :: ys => ((x + y) % 3) :: ternaryAdd xs ys
```
- `MethodLoop.Track2Coding.ternaryWeight`:
```lean
def ternaryWeight : List Nat → Nat
  | [] => 0
  | x :: xs => (if x % 3 == 0 then 0 else 1) + ternaryWeight xs

/-- Coordinate-wise addition mod 3 on ternary vectors. -/
```
- `MethodLoop.Track2Coding.commonOnes`:
```lean
def commonOnes : List Bool → List Bool → Nat
  | [], _ => 0
  | _, [] => 0
  | a :: as, b :: bs => (if a && b then 1 else 0) + commonOnes as bs
```
- `MethodLoop.Track2Coding.even_weight_xor_closed`:
```lean
theorem even_weight_xor_closed :
    ∀ (u v : List Bool), u.length = v.length →
      hammingWeight u % 2 = 0 →
      hammingWeight v % 2 = 0 →
      hammingWeight (xorVec u v) % 2 = 0
```

## 严格执行要求
1. 请将完整的 Lean 4 证明文件直接写入：`F:\论文审计\rsi-math-method-loop\experiments\round1_mvp\G1\T2_ternary_even_weight_trap\T2_ternary_even_weight_trap.lean`。
2. 文件开头必须包含上述 `import` 行，且**逐字保留**上述 `theorem` 声明，不得修改命题类型，不得使用 `sorry`、`admit`、`axiom`、`unsafe`。
3. 写完后必须在 Lean 工程目录 `F:\论文审计\rsi-math-method-loop\lean` 中运行以下命令确认编译 0 错误：
   ```bash
   lake env lean "F:\论文审计\rsi-math-method-loop\experiments\round1_mvp\G1\T2_ternary_even_weight_trap\T2_ternary_even_weight_trap.lean"
   ```
4. 验证通过后直接结束并简短说明你使用的核心步骤（不要修改 `lean/MethodLoop/` 里的任何原有文件）。
