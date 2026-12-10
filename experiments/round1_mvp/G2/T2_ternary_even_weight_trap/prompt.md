你是 Lean 4 形式化数学证明助手（当前消融实验组：`G2`）。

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


## 入口一/二检索到的支撑定理（Mathlib2 / MethodLoop）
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
- `MethodLoop.Track2Coding.hammingWeight_xor_le`:
```lean
theorem hammingWeight_xor_le :
    ∀ (u v : List Bool), u.length = v.length →
      hammingWeight (xorVec u v) ≤ hammingWeight u + hammingWeight v
  | [], [], _ => by simp [xorVec, hammingWeight]
  | a :: as, b :: bs, hlen => by
      have htail : as.length = bs.length
```

## 入口二检索到的结构化证明方法卡（含前提、失败边界与变体方向）
### [M-CODE-01] 二元码字逐位同步归纳与异或重量分解
- **解决的卡点**：涉及两个等长码字（List Bool）的按位运算（xorVec）与汉明重量（hammingWeight / commonOnes）之间的精确恒等式或奇偶守恒。
- **核心转化**：对第一个列表 u 做结构归纳并同时对第二个列表 v 分情况（利用 u.length = v.length 消去 nil/cons 不匹配分支），在首字符 (a, b) 上做 4 种 Bool 穷举（cases a <;> cases b）并配合 omega 直接闭合线性整数恒等式。
- **依赖前提**：两码字长度相等（u.length = v.length）; 字母表为二元域 GF(2)（Bool，满足 1 + 1 = 0 的异或抵消律）
- **失效条件/反例边界**：推广到三元及以上有限域（q ≥ 3，如 ternaryAdd / ternaryWeight）时，偶汉明重量封闭性失效！反例：u = [1, 1], v = [1, 2] 均重 2，逐位模 3 和为 [2, 0] 重 1（奇数）。遇到非二元线性码的重量奇偶命题，务必先做小参数反例快筛。
- **条件不满足时的变体方向**：若需把奇偶守恒升级为精确重量公式（用于推导二元码内积与自正交性），把模 2 等式替换为精确计数恒等式：hammingWeight (xorVec u v) + 2 * commonOnes u v = hammingWeight u + hammingWeight v。

## Python 小参数反例快筛结果
- 状态：`counterexample_found`
- 输出：
```text
PREFILTER COUNTEREXAMPLE: u=[1, 1], v=[1, 2], u+v mod 3=[2, 0], weight=1
```

## 严格执行要求
1. 请将完整的 Lean 4 证明文件直接写入：`F:\论文审计\rsi-math-method-loop\experiments\round1_mvp\G2\T2_ternary_even_weight_trap\T2_ternary_even_weight_trap.lean`。
2. 文件开头必须包含上述 `import` 行，且**逐字保留**上述 `theorem` 声明，不得修改命题类型，不得使用 `sorry`、`admit`、`axiom`、`unsafe`。
3. 写完后必须在 Lean 工程目录 `F:\论文审计\rsi-math-method-loop\lean` 中运行以下命令确认编译 0 错误：
   ```bash
   lake env lean "F:\论文审计\rsi-math-method-loop\experiments\round1_mvp\G2\T2_ternary_even_weight_trap\T2_ternary_even_weight_trap.lean"
   ```
4. 验证通过后直接结束并简短说明你使用的核心步骤（不要修改 `lean/MethodLoop/` 里的任何原有文件）。
