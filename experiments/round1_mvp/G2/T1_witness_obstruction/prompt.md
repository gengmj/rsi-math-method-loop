你是 Lean 4 形式化数学证明助手（当前消融实验组：`G2`）。

## 任务目标
- 题目 ID：`T1_witness_obstruction`
- 标题：非单调增广结构的有界见证排除定理（方法 M-GRAPH-01 变体生长）
- 说明：当合法性 P 不满足删边单调（Hereditary），但满足弱化条件 HasBoundedWitness P Q k（每个超限合法构造都能提取出尺寸 k+1 且满足 Q 的见证）时，只要所有尺寸 k+1 的构造都不满足 Q，则不存在尺寸 > k 且满足 P 的构造。

## 必须精确证明的 Lean 4 命题（不得改动定理名或命题陈述）
```lean
import MethodLoop.Track1Graph

theorem T1_witness_obstruction {α : Type} {P Q : List α → Prop} {k : Nat}
    (hWit : MethodLoop.Track1Graph.HasBoundedWitness P Q k)
    (hNoQ : ∀ ws : List α, ws.length = k + 1 → ¬ Q ws) :
    ∀ xs : List α, xs.length > k → ¬ P xs := by
  sorry
```


## 入口一/二检索到的支撑定理（Mathlib2 / MethodLoop）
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
- `MethodLoop.Track1Graph.hereditary_minimal_obstruction`:
```lean
theorem hereditary_minimal_obstruction {α : Type} {P : List α → Prop} {k : Nat}
    (hHer : Hereditary P)
    (hNoMin : ∀ ys : List α, ys.length = k + 1 → ¬ P ys) :
    ∀ xs : List α, xs.length > k → ¬ P xs
```
- `MethodLoop.Track1Graph.HasBoundedWitness`:
```lean
def HasBoundedWitness {α : Type} (P Q : List α → Prop) (k : Nat) : Prop
```
- `MethodLoop.Track1Graph.non_hereditary_counterexample`:
```lean
theorem non_hereditary_counterexample :
    ¬ (∀ (P : List Nat → Prop),
        (∀ ys : List Nat, ys.length = 2 → ¬ P ys) →
        ∀ xs : List Nat, xs.length > 1 → ¬ P xs)
```
- `MethodLoop.Track1Graph.Hereditary`:
```lean
def Hereditary {α : Type} (P : List α → Prop) : Prop
```
- `MethodLoop.Track2Coding.hammingWeight`:
```lean
def hammingWeight : List Bool → Nat
  | [] => 0
  | b :: bs => (if b then 1 else 0) + hammingWeight bs

/-- Bitwise XOR of two binary codewords (truncating at the shorter length). -/
```

## 入口二检索到的结构化证明方法卡（含前提、失败边界与变体方向）
### [M-GRAPH-01] 删边单调性 → 最小超限构造归约
- **解决的卡点**：需要排除所有尺寸 > k 的合法有限构造（增广图、超限边集等），直接对任意长度构造做分类讨论会状态空间爆炸。
- **核心转化**：利用删除单元素不破坏合法性（Hereditary P），通过连续删除 d = xs.length - (k + 1) 个元素（xs.drop d），将任意尺寸 > k 的合法构造归约到尺寸恰好为 k + 1 的最小超限构造，从而只需排除长度 = k + 1 的情形。
- **依赖前提**：Hereditary P：删除元素（如删边）不破坏构造合法性（∀ x xs, P (x :: xs) → P xs）; 所有恰好达到最小超限尺寸 k + 1 的构造均不满足 P
- **失效条件/反例边界**：一旦 P 不满足删边单调性（例如要求总边数恰好等于某常数、或删边破坏连通性/正则性/下界约束），仅排除尺寸 = k + 1 无法推出尺寸 > k 全不成立（见反例 non_hereditary_counterexample）。
- **条件不满足时的变体方向**：当删边会破坏 P 的合法性时，不要强证 Hereditary P；改证弱化条件 HasBoundedWitness P Q k：每个尺寸 > k 且满足 P 的构造都能提取出一个尺寸恰为 k + 1 且满足辅助不变量 Q 的合法见证，再排除所有尺寸 k + 1 上满足 Q 的构造。

## 严格执行要求
1. 请将完整的 Lean 4 证明文件直接写入：`F:\论文审计\rsi-math-method-loop\experiments\round1_mvp\G2\T1_witness_obstruction\T1_witness_obstruction.lean`。
2. 文件开头必须包含上述 `import` 行，且**逐字保留**上述 `theorem` 声明，不得修改命题类型，不得使用 `sorry`、`admit`、`axiom`、`unsafe`。
3. 写完后必须在 Lean 工程目录 `F:\论文审计\rsi-math-method-loop\lean` 中运行以下命令确认编译 0 错误：
   ```bash
   lake env lean "F:\论文审计\rsi-math-method-loop\experiments\round1_mvp\G2\T1_witness_obstruction\T1_witness_obstruction.lean"
   ```
4. 验证通过后直接结束并简短说明你使用的核心步骤（不要修改 `lean/MethodLoop/` 里的任何原有文件）。
