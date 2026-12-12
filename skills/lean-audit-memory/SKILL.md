---
name: lean-audit-memory
description: 在论文形式化、语义二审、证明或证伪时检索已编译的 MethodLoop 声明与审计经验。
---

# Lean 审计记忆

先核对目标的定义、量词和前提，再选引理。编译通过只验证 Lean 声明，不验证它忠实于论文。
训练快照：496 份产物，125 份编译通过，119 份已提交。

## 可导入的 Lean 声明

使用 `import MethodLoop`；完整签名见 `knowledge/catalog.json`。
- `MethodLoop.AuditedTheorems.bounded_witness_obstruction` · theorem
- `MethodLoop.AuditedTheorems.xor_weight_overlap_identity` · theorem
- `MethodLoop.AuditedTheorems.ternary_even_weight_not_closed` · theorem
- `MethodLoop.AuditedTheorems.fib_even_index_sum` · theorem
- `MethodLoop.AuditedTheorems.uniform_matching_bound` · theorem
- `MethodLoop.AuditedTheorems.degree_sum_twice_edges` · theorem
- `MethodLoop.AuditedTheorems.degree_sum_even` · theorem
- `MethodLoop.AuditedTheorems.discard_edge_correction` · theorem
- `MethodLoop.AuditedTheorems.independence_by_contraction` · theorem
- `MethodLoop.AuditedTheorems.finite_sum_rank_bound` · theorem
- `MethodLoop.AuditedTheorems.restrict_test_family` · theorem
- `MethodLoop.AuditedTheorems.weight_ratio_positive` · theorem
- `MethodLoop.AuditedTheorems.weight_ratio_scale` · theorem
- `MethodLoop.AuditedTheorems.correlation` · def
- `MethodLoop.AuditedTheorems.correlation_negate` · theorem
- `MethodLoop.AuditedTheorems.correlation_reverse` · theorem
- `MethodLoop.AuditedTheorems.correlationEnergy` · def
- `MethodLoop.AuditedTheorems.energy_negate` · theorem
- `MethodLoop.AuditedTheorems.energy_reverse` · theorem
- `MethodLoop.HarvestedLemmas.foldr_hom_prod` · theorem
- `MethodLoop.HarvestedLemmas.bounded_sum_insert` · theorem
- `MethodLoop.HarvestedLemmas.bounded_parity_sum_step` · theorem
- `MethodLoop.HarvestedLemmas.scaling_auxiliary_forced` · theorem
- `MethodLoop.HarvestedLemmas.nonclosed_fold_has_witness` · theorem
- `MethodLoop.HarvestedLemmas.ternary_sq_sum_eq_support_length` · theorem
- `MethodLoop.HarvestedLemmas.injective_tail_count_le` · theorem
- `MethodLoop.HarvestedLemmas.finite_cover_length_le` · theorem
- `MethodLoop.HarvestedLemmas.relative_gap_nat_bound` · theorem
- `MethodLoop.HarvestedLemmas.eventually_above_sublevel_bounded` · theorem
- `MethodLoop.Track1Graph.Hereditary` · def
- `MethodLoop.Track1Graph.hereditary_drop_suffix` · theorem
- `MethodLoop.Track1Graph.hereditary_minimal_obstruction` · theorem
- `MethodLoop.Track1Graph.non_hereditary_counterexample` · theorem
- `MethodLoop.Track1Graph.HasBoundedWitness` · def
- `MethodLoop.Track2Coding.hammingWeight` · def
- `MethodLoop.Track2Coding.xorVec` · def
- `MethodLoop.Track2Coding.commonOnes` · def
- `MethodLoop.Track2Coding.hammingWeight_nil` · theorem
- `MethodLoop.Track2Coding.hammingWeight_xor_le` · theorem
- `MethodLoop.Track2Coding.even_weight_xor_closed` · theorem
- `MethodLoop.Track2Coding.ternaryWeight` · def
- `MethodLoop.Track2Coding.ternaryAdd` · def
- `MethodLoop.Track3Mathlib2Bridge.fib` · def
- `MethodLoop.Track3Mathlib2Bridge.sumFib` · def
- `MethodLoop.Track3Mathlib2Bridge.sumFibEven` · def
- `MethodLoop.Track3Mathlib2Bridge.sumFibOdd` · def
- `MethodLoop.Track3Mathlib2Bridge.fib_sum_identity` · theorem
- `MethodLoop.Track3Mathlib2Bridge.fib_ge_one_of_pos` · theorem
- `MethodLoop.Track3Mathlib2Bridge.sumFib_mod_eq` · theorem
- `MethodLoop.Track3Mathlib2Bridge.fib_sum_mod5_counterexample` · theorem

## 自然语言 ↔ Lean 配对语料

`corpus/nl_lean_pairs.json`：60 条；drifted 21、equivalent 37、inconclusive 2。
种子是内核证明 + 作者编写的文字对齐，不是独立人类金标；合成漂移探针只作门禁评测，待定样例隔离。
按 family_id 整组切分；当前均为已见种子或调试样例，不可宣称未见泛化成绩。
运行 `python -m method_loop corpus-check` 真实编译探针并检查来源锚点；
`python -m method_loop corpus-stats` 只输出统计。详见 `docs/REPO_GUIDE.md`。

## 二审：先查高频语义偏移

- **对象没有定义**（9 份）：显式编码核心对象及构造关系。先形式化定义，再在结论中引用它
- **约定不一致**（8 份）：固定论文的方向、归一化和索引。在类型或定义中明确约定并检查边界
- **非法输入仍有值**（8 份）：显式排除未定义输入。补充非零、非空或成员资格前提
- **见证不满足前提**（7 份）：同一见证须满足全部约束。对单个候选见证逐项核对假设
- **数值检验代替命题**（6 份）：保留实例与原定义的联系。从参数化定义推导待比较的两侧
- **量词范围错位**（6 份）：核对量词顺序和指标边界。逐一对齐绑定变量、依赖与界限
- **核心结论遗漏**（5 份）：逐条核对主定理与依赖。对照全文补齐主结论及其分支

## Mathlib v4.36.0：建模模式与符号

- 检查边界输入及空类型，区分合法实例与空真。（6 张卡）；同组卡中记录的符号：Nat、Rat、Real、Real.exp
- 用 Fin 类型编码指标范围，区分维数与最大下标。（4 张卡）；同组卡中记录的符号：Field、Fin、Finset、Fintype、Int、List、Matrix、Matrix.det、Matrix.mulVec、Nat、Nat.Prime、Polynomial、Rat、Real、Set、Set.range、SimpleGraph、Submodule.span、ZMod
- 为分母单列非零条件，核对除法在零点的约定。（3 张卡）；同组卡中记录的符号：Fin、Finset、Fintype、Int、List、Matrix、Matrix.mulVec、Nat、Nat.Prime、Rat、Real、Set、SimpleGraph、ZMod
- 逆元在零点也有值；用非零前提限定域上参数。（2 张卡）；同组卡中记录的符号：Field、Fin、Finset、Int、Matrix、Matrix.det、Nat、Polynomial、Rat、Real、Set、Set.range、SimpleGraph、Submodule.span
- 用显式存在见证表达不等条件，检查前提何时为空。（1 张卡）；同组卡中记录的符号：Group
- 用群乘法与逆元明确共轭方向，保留因子次序。（1 张卡）；同组卡中记录的符号：Group

## 证明方法与失效边界

- **M-GRAPH-01 · 删边单调性 → 最小超限构造归约**：利用删除单元素不破坏合法性（Hereditary P），通过连续删除 d = xs.length - (k + 1) 个元素（xs.drop d），将任意尺寸 > k 的合法构造归约到尺寸恰好为 k + 1 的最小超限构造，从而只需排除长度 = k + 1 的情形。
  前提：Hereditary P：删除元素（如删边）不破坏构造合法性（∀ x xs, P (x :: xs) → P xs）；所有恰好达到最小超限尺寸 k + 1 的构造均不满足 P
  失效边界：一旦 P 不满足删边单调性（例如要求总边数恰好等于某常数、或删边破坏连通性/正则性/下界约束），仅排除尺寸 = k + 1 无法推出尺寸 > k 全不成立（见反例 non_hereditary_counterexample）。
- **M-CODE-01 · 二元码字逐位同步归纳与异或重量分解**：对第一个列表 u 做结构归纳并同时对第二个列表 v 分情况（利用 u.length = v.length 消去 nil/cons 不匹配分支），在首字符 (a, b) 上做 4 种 Bool 穷举（cases a <;> cases b）并配合 omega 直接闭合线性整数恒等式。
  前提：两码字长度相等（u.length = v.length）；字母表为二元域 GF(2)（Bool，满足 1 + 1 = 0 的异或抵消律）
  失效边界：推广到三元及以上有限域（q ≥ 3，如 ternaryAdd / ternaryWeight）时，偶汉明重量封闭性失效！反例：u = [1, 1], v = [1, 2] 均重 2，逐位模 3 和为 [2, 0] 重 1（奇数）。遇到非二元线性码的重量奇偶命题，务必先做小参数反例快筛。
- **M-NT-01 · 递推求和闭式消去 + 有限模边界快筛（RSI-Math p3_thm1 同族）**：对上标 n 做简单数学归纳，利用递归定义把新一项并入 fib 的相邻两项递推关系（fib (k+2) = fib (k+1) + fib k），消去求和号得到闭式后再取模；对于带模条件的全称命题，先用 Python 在 p ∈ {2, 3, 5, 7, 11, 13} 暴力验算，有反例直接用 Lean 的 decide 构造反例证伪。
  前提：严格核对求和下标是 0-based（fib 0 = 0）还是 1-based（差 1 是最常见误报源）；涉及减法（fib (n+2) - 1）在 Nat 上需先证 fib (n+2) ≥ 1 以防 Nat 截断减法陷阱
  失效边界：Fibonacci 模 p 性质在退化素数 p = 2, 3, 5 上常出现例外（如 fib_sum_mod5_counterexample：sumFib 4 % 5 = 2 ≠ 1，以及 RSI-Math arXiv:2504.09938 的 p > 5 前提）；忽略小素数边界会直接导致假全称命题。
- **M-GRAPH-02 · 关联项计数**：按边展开端点，再按顶点重分组；匹配用无重复性，度数和则保留重数。
  前提：匹配边等长且顶点无重复；度数桶保持端点多重集。
  失效边界：重叠边不能用于无交匹配下界。
- **M-CODE-02 · 整数重量比**：交叉相乘后比较整数，约去同一个正缩放因子。
  前提：重量为自然数，缩放因子为正。
  失效边界：零倍缩放不保留严格不等式。
- **M-SEQ-01 · 非周期自相关对称性**：将每个滞后的乘积和写为重叠窗口的点积；取负时抵消符号，反转时交换窗口并反序。
  前提：滞后不超过序列长度。
  失效边界：不等权位置加权时不能直接反序。
- **M-ALG-01 · 测试族限制与高阶关系降阶**：子族证书沿包含关系限制。独立性则反向排除关系：冻结多余变量，使任一非零高阶关系诱导非零低阶关系。
  前提：证书限制需测试族包含；关系降阶需保持关系且能检出非零系数。
  失效边界：不能仅凭阶数大小假定包含关系。
- **M-ALG-02 · 有限和的秩上界**：将二项次可加界沿有限分解累加。
  前提：零元秩为零且两项合并满足次可加性。
  失效边界：秩函数的次可加性须在目标结构中另证。

## Lean 4.36：从诊断找修复卡

- `unsolved goals`（10 次）：根据剩余目标调整策略
- `tactic failed`（9 次）：根据剩余目标调整策略
- `type mismatch`（8 次）：对齐参数类型、强制转换与实例
- `unknown module`（5 次）：在锁定依赖的工程中运行 lake env lean，并核对导入模块。

## 按任务取回最小上下文

在仓库根目录运行；需要机器可读结果时加 `--format json`。

```sh
python -m method_loop query --action prove --query "hereditary_minimal_obstruction"
python -m method_loop query --action review --query "量词 边界"
python -m method_loop query --action formalise --query "Real.exp" --error "unknown module"
```
