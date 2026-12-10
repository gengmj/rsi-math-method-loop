你是 Lean 4 形式化数学证明助手（当前消融实验组：`G1`）。

## 任务目标
- 题目 ID：`T2_xor_weight_overlap_identity`
- 标题：二元线性码异或重量与公共 1 位置精确恒等式（方法 M-CODE-01 升级）
- 说明：对任意等长二元码字 u, v : List Bool，证明精确恒等式：hammingWeight (xorVec u v) + 2 * commonOnes u v = hammingWeight u + hammingWeight v。

## 必须精确证明的 Lean 4 命题（不得改动定理名或命题陈述）
```lean
import MethodLoop.Track2Coding

theorem T2_xor_weight_overlap_identity (u v : List Bool) (hlen : u.length = v.length) :
    MethodLoop.Track2Coding.hammingWeight (MethodLoop.Track2Coding.xorVec u v) +
      2 * MethodLoop.Track2Coding.commonOnes u v =
    MethodLoop.Track2Coding.hammingWeight u + MethodLoop.Track2Coding.hammingWeight v := by
  sorry
```


## 可参考的 Mathlib2 / MethodLoop 定理声明（仅定理，无方法卡）
- `MethodLoop.Track2Coding.hammingWeight_xor_le`:
```lean
theorem hammingWeight_xor_le :
    ∀ (u v : List Bool), u.length = v.length →
      hammingWeight (xorVec u v) ≤ hammingWeight u + hammingWeight v
  | [], [], _ => by simp [xorVec, hammingWeight]
  | a :: as, b :: bs, hlen => by
      have htail : as.length = bs.length
```
- `MethodLoop.Track2Coding.even_weight_xor_closed`:
```lean
theorem even_weight_xor_closed :
    ∀ (u v : List Bool), u.length = v.length →
      hammingWeight u % 2 = 0 →
      hammingWeight v % 2 = 0 →
      hammingWeight (xorVec u v) % 2 = 0
```
- `MethodLoop.Track2Coding.hammingWeight`:
```lean
def hammingWeight : List Bool → Nat
  | [] => 0
  | b :: bs => (if b then 1 else 0) + hammingWeight bs

/-- Bitwise XOR of two binary codewords (truncating at the shorter length). -/
```
- `MethodLoop.Track2Coding.commonOnes`:
```lean
def commonOnes : List Bool → List Bool → Nat
  | [], _ => 0
  | _, [] => 0
  | a :: as, b :: bs => (if a && b then 1 else 0) + commonOnes as bs
```
- `MethodLoop.Track2Coding.xorVec`:
```lean
def xorVec : List Bool → List Bool → List Bool
  | [], _ => []
  | _, [] => []
  | a :: as, b :: bs => (xor a b) :: xorVec as bs

/-- Number of coordinate positions where both binary codewords equal `true`. -/
```

## 严格执行要求
1. 请将完整的 Lean 4 证明文件直接写入：`F:\论文审计\rsi-math-method-loop\experiments\round1_mvp\G1\T2_xor_weight_overlap_identity\T2_xor_weight_overlap_identity.lean`。
2. 文件开头必须包含上述 `import` 行，且**逐字保留**上述 `theorem` 声明，不得修改命题类型，不得使用 `sorry`、`admit`、`axiom`、`unsafe`。
3. 写完后必须在 Lean 工程目录 `F:\论文审计\rsi-math-method-loop\lean` 中运行以下命令确认编译 0 错误：
   ```bash
   lake env lean "F:\论文审计\rsi-math-method-loop\experiments\round1_mvp\G1\T2_xor_weight_overlap_identity\T2_xor_weight_overlap_identity.lean"
   ```
4. 验证通过后直接结束并简短说明你使用的核心步骤（不要修改 `lean/MethodLoop/` 里的任何原有文件）。
