你是 Lean 4 形式化数学证明助手（当前消融实验组：`G0`）。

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


## 严格执行要求
1. 请将完整的 Lean 4 证明文件直接写入：`F:\论文审计\rsi-math-method-loop\experiments\round1_mvp\G0\T2_xor_weight_overlap_identity\T2_xor_weight_overlap_identity.lean`。
2. 文件开头必须包含上述 `import` 行，且**逐字保留**上述 `theorem` 声明，不得修改命题类型，不得使用 `sorry`、`admit`、`axiom`、`unsafe`。
3. 写完后必须在 Lean 工程目录 `F:\论文审计\rsi-math-method-loop\lean` 中运行以下命令确认编译 0 错误：
   ```bash
   lake env lean "F:\论文审计\rsi-math-method-loop\experiments\round1_mvp\G0\T2_xor_weight_overlap_identity\T2_xor_weight_overlap_identity.lean"
   ```
4. 验证通过后直接结束并简短说明你使用的核心步骤（不要修改 `lean/MethodLoop/` 里的任何原有文件）。
