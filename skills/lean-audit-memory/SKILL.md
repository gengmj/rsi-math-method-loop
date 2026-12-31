---
name: lean-audit-memory
description: 为官方整篇审计包提供提交前语义自检、内联证明骨架与本地预检。
---

# Lean 审计记忆

先核对目标的定义、量词和前提，再选引理。编译通过只验证 Lean 声明，不验证它忠实于论文。

## 官方审计包提交红线（2026-12-12）

- 一次交整篇 `formalise` 审计包：每条编号结论都写成 `def claim_k : Prop := …`，或在 `skipped` 点名 `label` 并写具体原因；漏一条会退回整包。全部跳过可用 `claims: []`，不交 Lean 文件。
- 每条命题附同文件的 `prove_claim_k` 或 `refute_claim_k`，二者择一；没有附证的写至少 15 个非空白字符的 `open`，交代卡在哪、试了哪些反例，且 `open` 不超过三分之一。
- 遵守 `as_printed`：保留印刷版的漏项和错误常数，在 `plain` 另注疑似笔误；严禁以有限特例替代一般全称命题 `∀`。版本由领取时记录；提交上报 `--model` / `--effort`，未解可用 `stuck` 登记。
- 提交前运行 `python -X utf8 -m method_loop package-check --meta formal.json --lean claims.lean`。无本地 Mathlib 时先加 `--no-compile` 做静态检查；要真编译，用 `--lean-dir` 指向已有 Mathlib 的锁定环境。

## 角色分工与复用边界

官方不再收人工 `review`、单独第二版或 `equiv`：`desk-ai` 去注释盲审，不读作者 `plain`，独立 readback 并核对八项 Checklist；再盲写第二版，用 Lean 内核证明 `↔`。成立和证伪都须过等价；平台还做异构双模型 `differ` 仲裁、按原文 Python 重算，并提供 `misformal` 举报渠道。
本仓 `query --action review` 仅用于提交前本地语义自检与 `misformal` 巡检。
官方 CI 不接受 `import MethodLoop.*`、`import MethodLoop` 或 `Mathlib2.*`；官方提交只从 Mathlib 导入，借鉴声明与证明骨架时内联必要的辅助引理。

训练快照：496 份产物，125 份编译通过，119 份已提交。

## 本地 Lean 声明索引

`import MethodLoop` 只用于本仓本地开发和复现；完整签名见 `knowledge/catalog.json`。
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

## 工程语义漂移：先盲读，再对照

`benchmarks/engineering_semantic_drift_probes.json`：80 道工程探针。每次只展示原文、标签和一个命题，独立复述后再核对八项 CHECKLIST。按题族切分，隐藏答案和解释。
`audits/semantic_drift_audit_summary.json`：第 1–6、9–10 批共盲审 320 条定理，313 条严格通过并送检，Lean v4.36.0 内核与 Meta `checkNonVacuousEquiv` 通过 313/313。复用前先查 `as_printed` 中的文字差异。

## 提交前自检：先查高频语义偏移

- **对象没有定义**（9 份）：显式编码核心对象及构造关系。先形式化定义，再在结论中引用它
- **约定不一致**（8 份）：固定论文的方向、归一化和索引。在类型或定义中明确约定并检查边界
- **非法输入仍有值**（8 份）：显式排除未定义输入。补充非零、非空或成员资格前提
- **见证不满足前提**（7 份）：同一见证须满足全部约束。对单个候选见证逐项核对假设
- **数值检验代替命题**（6 份）：保留实例与原定义的联系。从参数化定义推导待比较的两侧
- **量词范围错位**（6 份）：核对量词顺序和指标边界。逐一对齐绑定变量、依赖与界限
- **核心结论遗漏**（5 份）：逐条核对主定理与依赖。对照全文补齐主结论及其分支
- **漏写非平凡前提或印刷常数笔误**（2 份）：先区分两类缺口：漏写正分母等退化前提时在 plain 标注缺口；印刷版显式常数或指数写错时用最小参数构造无除零反例。漏写前提在 plain 说明；确属印刷笔误则取 k=1 或最小合法参数构造反例，直接写 theorem refute_claim_k : ¬ claim_k（如 Hoeffding-Azuma 系数错位）
- **固定参数渐近冒充慢增长量词**（1 份）：核对量词顺序：先对固定参数证渐近，再用有限对角选择构造慢增长见证。在有限阈值集合上取最大 N 构造单调 w(N)，以匹配原量词而不弱化规格
- **无限乘积未证收敛即取 tprod**（1 份）：先证 Multipliable 或用有限支集排除无限项，再引用 tprod 等式。用 Real.log 级数 Summable 与 Real.hasProd_exp 建立 Multipliable，再取严格正性
- **把目标对象的规范化前提误加到所有竞争者可行域**（0 份）：分别对齐目标对象 f 的假设与竞争者 g 的可行约束；目标对象的规范化约定不会自动成为所有竞争者的资格条件。。先写出原始竞争者集合，再逐项对应测量约束、目标函数及量词。只有原文同样限制 g，或已有保持可行性与目标值的等价变换时，才能对竞争者施加规范化；否则移除该条件并在完整可行域中证明。
- **把局部限制静默移入主定理**（0 份）：严格区分全局约定与局部假设；不得把辅助引理的局部参数限制或缩窄的起始指标静默加入主定理前提。按全局约定恢复主定理的量词范围；在调用辅助引理时证明局部前提，并单独处理该引理未覆盖的边界情形
- **开区间内部隐藏的对数零点分母陷阱**（0 份）：逐一检查完整参数域内每个分母因子的零点，包含开区间内部；正参数、正对数自变量与非零对数是三个不同条件。。解出每个分母因子的全部内点零点。对 log((1 - τ) / τ) 先核对自变量合法，再显式处理 τ = 1/2；按原文区分排除奇点、分情况定义或补充连续延拓，不能把 Lean 的除零默认值当作原公式的值。
- **把尚未形式化的核心结论列为跳过**（0 份）：skipped 仅用于 Mathlib 确实缺失必要的基础数学定义；自建对象或渐近量词尚未形式化不构成跳过理由。先补齐自建对象和渐近量词的形式化，再逐条提交对应命题；违规跳过在覆核中按漏条扣减覆盖率，并退回整包
- **自然数减法指数截断导致负幂边界失真**（0 份）：含减法的指数须逐个检查最小合法指标，区分自然数幂与整数幂；负指数情形按原文的定义域检查底数非零。。将指数写为 ((k : ℤ) - 1)，用整数幂 zpow 表示 x ^ ((k : ℤ) - 1)；在 k = 0 处核对其为 x⁻¹，并按原文补齐 x ≠ 0 的必要前提。保留原量词域，分别处理边界与正指标。

## Mathlib v4.36.0：建模模式与符号

- 检查边界输入及空类型，区分合法实例与空真。（8 张卡）；同组卡中记录的符号：Field、Fin、Finset、Fintype、Int、Matrix、Matrix.det、Matrix.mulVec、Nat、Polynomial、Real、Real.exp、Set、Set.range、SimpleGraph、Submodule.span、ZMod
- 用 Fin 类型编码指标范围，区分维数与最大下标。（8 张卡）；同组卡中记录的符号：Field、Fin、Finset、Fintype、Group、Int、Matrix、Matrix.det、Matrix.mulVec、Nat、Polynomial、Real、Real.exp、Set、Set.range、SimpleGraph、Submodule.span、ZMod
- 为分母单列非零条件，核对除法在零点的约定。（5 张卡）；同组卡中记录的符号：Field、Fin、Finset、Fintype、Int、Nat、Polynomial、Real、Set、Set.range、ZMod
- 用显式存在见证表达不等条件，检查前提何时为空。（2 张卡）；同组卡中记录的符号：Fin、Group、Int、Matrix、Nat、Real
- 用群乘法与逆元明确共轭方向，保留因子次序。（1 张卡）；同组卡中记录的符号：Group
- 逆元在零点也有值；用非零前提限定域上参数。（1 张卡）；同组卡中记录的符号：Field

## 证明方法与失效边界

从 `methods/library.json` 的 135 张双语证明方法卡和 `methods/certified_mathlib_lemmas.json` 的 445 条独立认证 Mathlib 引理中按需检索。
例如运行 `python -m method_loop.compact_context --query "Compact WY orthogonality defect" --json`，先核对卡片前提，再按 `proven_variants` 中的定理名查找可内联的证明。

- **M-GRAPH-01 · 删边单调性 → 最小超限构造归约**：利用删除单元素不破坏合法性（Hereditary P），通过连续删除 d = xs.length - (k + 1) 个元素（xs.drop d），将任意尺寸 > k 的合法构造归约到尺寸恰好为 k + 1 的最小超限构造，从而只需排除长度 = k + 1 的情形。
  前提：Hereditary P：删除元素（如删边）不破坏构造合法性（∀ x xs, P (x :: xs) → P xs）；所有恰好达到最小超限尺寸 k + 1 的构造均不满足 P
  失效边界：一旦 P 不满足删边单调性（例如要求总边数恰好等于某常数、或删边破坏连通性/正则性/下界约束），仅排除尺寸 = k + 1 无法推出尺寸 > k 全不成立（见反例 non_hereditary_counterexample）。
- **M-CODE-01 · 二元码字逐位同步归纳与异或重量分解**：对第一个列表 u 做结构归纳并同时对第二个列表 v 分情况（利用 u.length = v.length 消去 nil/cons 不匹配分支），在首字符 (a, b) 上做 4 种 Bool 穷举（cases a <;> cases b）并配合 omega 直接闭合线性整数恒等式。
  前提：两码字长度相等（u.length = v.length）；字母表为二元域 GF(2)（Bool，满足 1 + 1 = 0 的异或抵消律）
  失效边界：推广到三元及以上有限域（q ≥ 3，如 ternaryAdd、ternaryWeight）时，偶汉明重量封闭性失效！反例：u = [1, 1], v = [1, 2] 均重 2，逐位模 3 和为 [2, 0] 重 1（奇数）。遇到非二元线性码的重量奇偶命题，务必先做小参数反例快筛。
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
- **M-REL-01 · 测试族限制与高阶关系降阶**：子族证书沿包含关系限制。独立性则反向排除关系：冻结多余变量，使任一非零高阶关系诱导非零低阶关系。
  前提：证书限制需测试族包含；关系降阶需保持关系且能检出非零系数。
  失效边界：不能仅凭阶数大小假定包含关系。
- **M-LINALG-01 · 有限和的秩上界**：将二项次可加界沿有限分解累加。
  前提：零元秩为零且两项合并满足次可加性。
  失效边界：秩函数的次可加性须在目标结构中另证。
- **M-NT-02 · 实变量除数卷积替代围道主项提取（Selberg 筛对角化与径向互素拆分）**：把围道主项提取替换为实变量 Möbius/Dirichlet 卷积：用 ∑_{r|(d,e)} φ(r) = (d,e) 将 gcd 约束对角化，再做径向拆分 d = r*m 使 r 与 m 互素（把坏素数 p | Δ 分离出来），将截断几何级数拆成参考核加 O_m(p^{-2}) 修正核，最后用调和和卷积极限收尾。
  前提：除数/卷积对象绝对收敛，或可重排为有限和；坏素数集合 p | Δ 需单独列出。；对角化恒等式 ∑_{r|(d,e)} φ(r) = (d,e) 与径向互素拆分 d = r*m 在整数上成立。；截断参数与几何级数公比满足收敛或可求和条件。
  失效边界：非绝对收敛的振荡相位（如带 e(nα) 的指数和）不能仅用有限实除数卷积替代。；需要临界线零点分布密度的输入无法由实数除数恒等式推出。
- **M-NT-03 · 固定参数渐近 + 有限对角选择回推慢增长量词**：先对每个固定 W 证明定量渐近，再用有限对角选择（在有限多个阈值或参数上取所需的最大 N）构造单调递增的 w(N)，在不弱化冻结规格的前提下见证慢增长量词。
  前提：固定 W 的渐近在每一条有限参数轨道上有一致的误差控制。；选择集有限，或可约化为有限个约束，从而能逐点取最大。；需要慢增长的辅助量可单调化而不破坏既有估计。
  失效边界：若论文要求显式有效增长率（如 w(N) = c log log N），仅证明存在性慢增长无法给出所需显式界。；若固定参数估计的误差常数依赖 W 且不可控，有限对角选择无法闭合。
- **M-NT-04 · CRT 局部密度平移与截断区间解数误差 ≤ 1**：用 CRT 把既约剩余类平移回标准仿射形式 Wx + b；当 [d,e] | Wx + b 且 gcd(W,[d,e]) = 1 时，任意半开整数区间上的解数与 length ÷ [d,e] 相差不超过 1（不互素时为 0），并显式处理实数端点的取整。
  前提：gcd(W,[d,e]) = 1 的互素分支与 gcd(W,[d,e]) > 1 的非互素分支必须分开处理。；区间取半开形式，端点 floor/ceil 的取整约定固定且一致。；CRT 平移保持模 W 的既约性。
  失效边界：漏掉 gcd(W,[d,e]) > 1 分支会把无解情形误计为有解，产生假等式。；忽略端点 ±1 取整误差会写出无效不等式或错误上界。
- **M-NT-05 · 印刷版边界参数退化快筛（空积=1 vs 空和=0 与重复计数排查）**：形式化前先取最小边界参数做快筛：如 m = 1 使 Δ = 1 时空积 = 1 与空和 = 0 的差别；公差为正与 k = 1 的去重；N ≥ 2 时上/下相对密度的方向。一旦与命题冲突即构造 refute_claim_k，而不是偷偷加强前提。
  前提：先核对论文全局约定与脚注（如是否默认 m ≥ 2 或素数模约定），再判断边界是否属于真反例。；区分空积单位 1 与空和零元 0 的定义。；计数类命题需先排除重复计数的退化参数。
  失效边界：未核对全局假设而把论文默认的 m ≥ 2 或素数模约定当作反例，会误报。；混用空积/空和约定会伪造等式或错误否定命题。
- **M-NT-06 · 有限支集外欧拉积可乘性与 tprod 插入拆积**：利用有限正整数顶点集推出除有限个素数外指数全为 0；取 Real.log 后用 0 < log((1-x)⁻¹^k) ≤ 2kx 与 Real.summable_nat_rpow_inv 证对数级数 Summable，再由 Real.hasProd_exp 得 Multipliable 与严格正性，并用 Equiv.Set.insert 拆分单素数插入乘积。
  前提：顶点集为有限正整数集且质量严格为正；尾项衰减指数 s > 1（如 31/30）；单素数因子恒严格为正
  失效边界：顶点集为空时指数不受约束，尾项可能发散导致 tprod 退化为默认值 1；衰减指数 s ≤ 1 时欧拉积发散
- **M-GRAPH-03 · 加权二部图低度点删点、Bernoulli 幂次质量不减与转置对称剥离**：先对左侧写删单点引理（edgeMass_erase_left），用 Bernoulli 不等式 one_add_mul_le_pow 证 (1 + x/k)^k ≥ 1 + x 保质量不减；构造对合转置图 transposeGraph 一次性复用证明右侧情形；再对 |V|+|W| 做强归纳 Nat.strong_induction_on 一次闭环终止。
  前提：顶点集有限且非负权；初始边密度 δ > 0；删点阈值系数与质量幂次满足 (1 - c) * k ≥ 1（如 c=9/10, k=10）
  失效边界：边权允许为负时删低度点可能使剩余边权非正；删点阈值过高超过 1 - 1/k 时质量可能下降
- **M-GRAPH-04 · 有限划分示性求和与鸽巢取块诱导子图密度界**：用互不相交覆盖给出逐点示性函数求和等于 1（partition_indicator_sum），推出总边权等于全部诱导块边权之和，再由 Finset.exists_le_of_sum_le 一次取出正边权见证块 (i, j) 并由子集质量单调性得密度与质量界。
  前提：I ≥ 1 且 J ≥ 1（或由正边权自动推出划分非空）；划分块两两不相交且并集覆盖原顶点集；边权非负且总边权严格为正
  失效边界：若允许划分块重叠则和式变为上界而非等式，须改用并集计数界；若总边权为 0 则无法保证存在正密度见证块
- **M-GRAPH-05 · 有理几何权替代分数次幂与不平衡切片尾和归约**：在有限支集上用纯有理几何权 (31/32)^d 替代分数次幂，结合对称对合转置一次拿下双向引理，全程使用整数次幂与 norm_num 完成交叉估计。
  前提：求和支集有限（如顶点最大值的自然数上界）；主参数足够大以吸收有理几何权常数因子
  失效边界：若目标不等式常数紧贴临界值，放宽有理底数可能不足以闭合最终界
- **M-GRAPH-06 · 小集合边质量剥离、近阶五类边分解与多候选 AM-GM 比较**：先对顶点总数做强归纳剥离出满足小集合边上界的子图（Lemma 11.5/11.6），再将主边集拆为中央核心与少量邻阶特殊图，用加权 AM-GM/幂次比较证明至少一个候选保持或提升质量（Lemma 12.2/14.1）。
  前提：非负边权且初始密度为正；剥离阈值 η ∈ (0, 1) 使每次违反均严格缩小顶点集且严格提升单调势能
  失效边界：若势能函数在删块后不严格递增，强归纳可能无法终止或失去下界
- **M-NT-07 · 有限倒数平方尾和裂项相消与巨幂预算指数对比**：用 1/n^2 ≤ 1/(n-1) - 1/n 配合 Finset.sum_Ico 裂项一步得到 1/(M-1) 上界；巨幂比较一律降到指数层用单调性 pow_le_pow_right₀ 证明，绝不展开巨数。
  前提：自然数下界 M ≥ 2；底数 ≥ 1 以便应用指数单调性
  失效边界：对一次倒数和 ∑ 1/p 不可直接套用倒数平方裂项，须改用显式素数估计或检查印刷版常数是否有反例
- **M-CONV-01 · 单纯形凸函数和与对数凸乘积的端点极值化**：先由 ∑ x_j = 1 ∧ x_j ≥ 0 推出每个坐标 x_j ∈ [0, 1]，逐点对区间端点 0 与 1 应用 ConvexOn.2 得到 f(x_j) ≤ (1 - x_j) f(0) + x_j f(1)，再求和化简；对数凸乘积则先取 Real.log 归约到凸和再用 Real.log_le_log_iff 回推。
  前提：k ≥ 1 且坐标非负、总和为 1；f 在闭区间 [0, 1] 上凸（或 F > 0 且 log ∘ F 在 [0, 1] 上凸）
  失效边界：若允许 F(t) ≤ 0 则 Real.log 退化为默认值 0 导致对数归约失效；若 k = 0 则空和为 0 而 (k-1)f(0)+f(1) 出现自然数/实数边界错位
- **M-PROB-01 · 高斯测度指数仿射矩母函数与尾概率 Chernoff 归约**：直接调用 Mathlib 的 ProbabilityTheory.mgf_id_gaussianReal 与 integrable_exp_mul_gaussianReal 完成指数仿射积分闭式计算，再用 measure_ge_le_exp_mul_mgf 在最优参数 t = a/v 处一步导出高斯尾概率上界 exp(-a^2/(2v))。
  前提：方差参数 v : NNReal 严格为正（0 < v）；尾阈值 a ≥ 0 以保证 Chernoff 乘子 t = a/v ≥ 0
  失效边界：当 v = 0 时 gaussianReal 退化为 Dirac 测度，a/v 出现除零默认值；未提供 integrable_exp_mul_gaussianReal 时无法应用 Chernoff 界
- **M-PROB-02 · 有限支撑 KL 散度非负性与自适应随机核对数矩可加复合**：KL 非负性用 Real.log_le_sub_one_of_pos 对比值 Q(r)/P(r) 逐点放缩并求和消元；自适应多步协议以递归概率核绑定（bind）表示，对深度做归纳并用条件期望与逐层一致对数矩上界将总对数矩拆为各层之和。
  前提：输出空间有限且两分布具共同严格正支撑（避免 0/0 与 log 0）；每步条件核均满足同一对数矩上界且输出可测
  失效边界：若允许 Q(r) = 0 而 P(r) > 0，则实数除法与 Real.log 0 = 0 会产生默认值漂移；缺少共同正支撑前提时不可直接用 Real.log_div
- **M-COMB-01 · 有限等价类商映射双射与 Stirling 第二类数多项式递推**：通过等价类商映射（pullback / comap）建立粗细划分间的块基数双射，并用 Mathlib 的 Nat.stirlingSecond 递推 S(m+1, j+1) = (j+1)S(m, j+1) + S(m, j) 配合 Finset.sum_range_succ 做多项式移位合并。
  前提：底集为非空有限类型（Fintype）；边界项 j = 0 与 j > m 的 Stirling 零值需单独对齐
  失效边界：自然数下标 j - 1 在 j = 0 时截断为 0，必须先剥离 j = 0 边界项再套递推
- **M-SPEC-01 · Frobenius 范数 Neumann 级数余项与零迹 Hermitian 谱隙、Gram 秩维数界**：在 Matrix.Norms.Frobenius 范数下，用次可乘性得 ‖Mⁿ‖_F ≤ αⁿ < 1；将 (1 - Mⁿ)⁻¹ - 1 展为从一次项开始的 Neumann 级数，得余项范数 ≤ αⁿ/(1 - αⁿ)。对非空 d 维零迹 Hermitian 矩阵 H，用谱分解得 ∑ λᵢ² = ‖H‖_F²、∑ λᵢ = 0，再对其余 d - 1 项用 Cauchy–Schwarz，得 |λᵢ| ≤ ‖H‖_F√((d - 1)/d)。对 A : Matrix ι κ ℂ 的 Gram 恒等式 AAᴴ = mI - H，以 ‖H‖_F ≤ αm < m 保证 I - H/m 可逆；若另有零迹 Hermitian 结构，也可用上述谱界检查 m - λᵢ > 0。最后由 card ι = rank(AAᴴ) ≤ rank A ≤ card κ 得 |ι| ≤ |κ|。
  前提：Neumann 分支：有限复方阵，n : ℕ 且 n > 0，0 ≤ α < 1，‖M‖_F ≤ α；所有范数均使用同一 Frobenius 作用域。；谱分支：指标类型有限且非空，H.IsHermitian，H.trace = 0；d = card ι 在根式中按实数计算。；Gram 分支：有限行列指标，AAᴴ = mI - H，m > 0，0 ≤ α < 1，‖H‖_F ≤ αm。
  失效边界：n = 0 或 α ≥ 1 时不能得到几何级数收敛及正分母 1 - αⁿ。；混用 Frobenius 范数与默认矩阵范数，会改变输入假设及余项界的含义。；去掉 Hermitian 或零迹假设后，不能沿用带 √((d - 1)/d) 的实特征值界；d = 0 必须另行处理。；m = 0 或归一化扰动未严格小于 1 时，Gram 可逆性与满行秩结论均无此保证。
- **M-PROB-03 · 有限集 Bernoulli 采样基数的乘性 Chernoff 与 MGF 指数上尾界**：设 N 为底集基数，K 为样本基数，μ = τN。对 r > 1，用 Fintype.sum_pow_mul_eq_add_pow 计算 E[r^K] = (1 + (r - 1)τ)^N ≤ exp((r - 1)τN)。对事件 K ≥ a 逐项应用 Markov 不等式，得 P(K ≥ a) ≤ exp((r - 1)μ - a log r)。取 a = (1 + δ)μ、δ > 0、r = 1 + δ，得到 exp(-μ((1 + δ)log(1 + δ) - δ)) 的乘性 Chernoff 界；δ = 0 用概率不超过 1 处理。固定 r = exp(1)，再用 exp(1) ≤ 3，得到严格上尾 P(K > cμ) ≤ exp((2 - c)μ)，其中 c 为任意实数。
  前提：底集有限，各元素以同一概率 τ 独立入样，0 ≤ τ ≤ 1；子集权重为 τ^|Ω| (1 - τ)^(N - |Ω|)。；MGF 与 Markov 参数满足 r > 1，权重非负；基数与阈值在实数域中比较。；乘性参数优化取 δ > 0；μ = 0 时采样基数为零，可直接处理退化情形。
  失效边界：只有边缘采样概率、没有独立性时，不能把指数矩因子化为 N 次幂。；τ 超出 [0, 1] 后子集权重不再保证非负，概率解释及逐项 Markov 放缩失效。；r ≤ 1 时不能用同方向的基数阈值比较；把严格上尾 K > cμ 静默改成别的边界会改变已认证变体的语义。；仅写出 δ 参数优化不能替代 Lean 中对正性、实数幂或指数改写的证明。
- **M-SPARSE-01 · 零空间支撑下界推出线性测量稀疏唯一性**：在域上的线性空间中令 h = g - f，由 A g = A f 得 A h = 0，且 supp h ⊆ supp f ∪ supp g，故 |supp h| ≤ |supp f| + |supp g|。若每个非零核向量的支撑基数至少为 s，而 |supp f| + |supp g| < s，则 h 非零会同时违反支撑上下界，因而 h = 0、g = f。等价的受限单射路径是：取两个支撑的并集 T，证明 |T| ≤ m，再把 f、g 限制到 T 并零延拓，用 A 在该支撑子空间上的单射性推出相等；这一证明路径也适用于半环模，不需要减法。
  前提：差向量路径：有限坐标上的域线性空间，或其他具有兼容减法的模；A 为线性测量，A f = A g。；核支撑下界：任意非零 h ∈ ker A 满足 |supp h| ≥ s，且候选支撑基数和严格小于 s。若使用核最小支撑大于 m 的约定，则要求支撑基数和 ≤ m。；受限单射路径：A 对每个 |T| ≤ m 的坐标支撑子空间单射；2|supp f| ≤ m 且 2|supp g| ≤ m 足以保证 |supp f ∪ supp g| ≤ m。；比较 f 与全部原文允许的竞争者 g；对 f 的均值或归一化约定仅在原文同样要求 g 时才能约束 g。
  失效边界：核下界为 |supp h| ≥ s 时，支撑上界仅为 ≤ s 不能排除等号，必须保留严格不等式。；一般半环模没有差向量 g - f，应改用支撑并集上的受限单射及零延拓证明。；只验证单个固定支撑的单射性，不能直接覆盖所有可能的竞争者支撑并集。；给所有竞争者额外添加均值或归一化条件，会缩窄唯一性声明的可行域。
- **M-OPT-01 · L-光滑梯度下降一步下降界与 Polyak–Łojasiewicz 几何收敛 / smooth gradient descent and PL convergence**：把 y = x - g/L 代入二次光滑上界，得 f(y) ≤ f(x) - ‖g‖²/(2L)。若另有 PL 不等式 ‖g‖² ≥ 2μ(f(x)-f*)，得到误差 e(t+1) ≤ (1-μ/L)e(t)；在 0 ≤ μ/L ≤ 1 下归纳得 e(t) ≤ (1-μ/L)^t e(0) ≤ exp(-μt/L)e(0)。
  前提：L > 0，更新方向 g 满足当前点的全局二次上界；使用梯度时需另证 g 与导数一致。；PL 收敛分支需误差非负、下降界及 PL 条件，且 0 ≤ μ/L ≤ 1。
  失效边界：单有 PL 条件而没有光滑下降假设，不能推出这一步长的下降界。；μ/L > 1 时不能套用非负几何因子归纳；随机梯度误差须另计。
- **M-RL-01 · Bellman γ-压缩不动点迭代与误差传播 / Bellman contraction and value iteration**：对 dist(Tu,Tv) ≤ γ dist(u,v) 与 T v* = v* 归纳，得 dist(T^[k]v,v*) ≤ γ^k dist(v,v*)。三角不等式给出 (1-γ)dist(v,v*) ≤ dist(Tv,v)，故误差不超过残差/(1-γ)。若每步额外误差为 ε，递推产生几何卷积，累计误差至多 ε/(1-γ)。
  前提：度量空间，0 ≤ γ < 1，T 为 γ-压缩映射，且已知不动点 v*。；对具体 Bellman 更新，须在选定范数与状态空间证明收缩性；存在性需额外完备性等条件。
  失效边界：γ = 1 时残差分母为零，非扩张性不能给出同一几何界。；近似更新误差未界定时，不能直接沿用精确迭代界。
- **M-ECON-01 · 有限零和 Minimax 弱对偶与 Vickrey/VCG 真实报价 / minimax weak duality and truthful bidding**：固定策略对，将行最小支付夹在该支付与列最大支付之间，再依次取有限 sup/inf 得 maximin ≤ minimax。Vickrey 分支固定最高竞争报价 b，效用为 if bid ≥ b then value-b else 0；按 value 与 bid 是否达到 b 分类，真实报价效用不小于偏离报价。一般 VCG 延伸使用福利最大化与独立于自身报价的外部性支付，需另证分配及支付条件。
  前提：弱对偶分支：非空有限纯策略集，实值支付矩阵；不要求纯策略鞍点存在。；二价拍卖分支：准线性私值效用、固定竞争报价、胜者支付最高竞争报价，平局按既定方式处理。；一般 VCG 另需福利最大化分配及与自身报价无关的外部性支付项；此延伸需单独证明。
  失效边界：弱对偶不能替代混合策略 minimax 等式或纯策略均衡存在性。；一价支付、预算约束、风险厌恶或报价影响竞争者阈值时，二价效用分类不能原样套用。
- **M-ECON-02 · 乘性权重 Hedge 对数和指数势能与在线遗憾 / multiplicative weights and log-sum-exp potential**：令 W = ∑wᵢ、pᵢ = wᵢ/W、wᵢ⁺ = wᵢ exp(-ηℓᵢ)。在 ℓᵢ ∈ [0,1] 上用指数凸弦界，再用 log z ≤ z-1，得 log(W⁺/W) ≤ -(1-exp(-η))∑pᵢℓᵢ。跨轮望远镜相加，并由 W_T ≥ w_j,0 exp(-η∑ℓ_j) 比较任一固定动作；均匀初始权重的代价为 log N。进一步估计 η 的系数可导出遗憾率。
  前提：有限非空动作集，权重严格正且总权重 W > 0，学习率 η > 0，损失在 [0,1]。；跨轮比较使用同一动作集合及规定指数更新；log N 的形式需要均匀初始权重。
  失效边界：损失无界、负权重或 W = 0 时，凸弦与对数归一化步骤不成立。；最终遗憾界还需跨轮求和及比较动作的下界。
- **M-ALG-01 · Tarjan 摊还势能伸缩法与 Yao 随机算法下界 / amortized potential and Yao minimax**：摊还分支对 c_t + Φ(t+1)-Φ(t) ≤ B 求和，势能望远镜抵消，得 ∑_{t<T}c_t ≤ TB + Φ(0)-Φ(T)。Yao 分支对归一化算法分布 q 与输入分布 p，先将最小确定性期望夹在联合期望之下，交换有限求和，再夹在最大输入的随机化期望之下。两条分支分别使用。
  前提：摊还分支需每个 t<T 的单步不等式；势能可为任意实数，但必须保留端点项。；Yao 分支：非空有限算法集及输入集，非负代价，p 与 q 非负且总和各为一。
  失效边界：未证 Φ(T) ≥ 0 时不能删除终点势能。；输入分布若依赖所选随机种子，不能套用独立分布的联合期望弱对偶。；有限弱对偶变体不直接覆盖无限算法类、无界成本或自适应对手。
- **M-ALG-02 · 单色矩形覆盖与愚弄集通信下界 / monochromatic rectangles and fooling sets**：选取同色愚弄集 S：任意两不同点至少一个交叉点异色。为 S 中每点选择覆盖它的单色矩形；若两点映入同一矩形，则两交叉点均落在该矩形并同色，矛盾。因此选择映射单射，得 |S| ≤ |R|。确定性二进制协议若至多 c 位通信，则叶子数至多 2^c；结合矩形界得到通信位数下界。
  前提：布尔函数 f、目标颜色 c、有限同色点集 S；每对不同点至少一个交叉点取值不为 c。；有限矩形族 R 中每个矩形均为 c-单色且覆盖 S；无需假设矩形互不相交。；从矩形数到比特数的延伸还需协议叶子对应矩形及叶子数上界。
  失效边界：只有同色对角点而无交叉点条件，不能保证每矩形至多覆盖一个愚弄集点。；非矩形覆盖不能使用该单射论证。；随机化协议的有错矩形需要额外误差分析。
- **M-OPT-02 · 希尔伯特 L2 内积、光滑梯度间隙与加权方差-Jensen / Hilbert optimization decomposition**：先由两个 MemLp 2 函数得到内积可积；在二次模型中代入 -(1/L) • g 得 ‖g‖²/(2L) ≤ f x-m。对和为 1 的权重展开平方距离，得到加权方差恒等式；权重非负时去掉方差项，得到平方范数 Jensen。
  前提：实内积空间；可积性分支需两个函数都属于 MemLp 2。；梯度间隙分支需 0 < L、全局二次上界和全局函数下界 m；g 是否为真实梯度须另证。；方差恒等式需有限指标与 ∑ k, p k = 1；Jensen 分支还需 ∀ k, 0 ≤ p k。
  失效边界：内核已验证：‖a+b‖² ≤ 2(‖a‖²+‖b‖²) 的常数 2 对每个 c < 2 均不能替换为 c（p1_norm_every_subcritical_constant）。；光滑步 -(1/L) • g 不能删除 0 < L；L=0 时除法退化，L<0 时下降系数不再为正。；加权 Jensen 必须保留 ∑ k, p k = 1 和 p k ≥ 0；未归一化或负权重不能套用该结论。方差恒等式本身仅需归一化。
- **M-OPT-03 · 有序幂差、几何偏差和与闭端点仿射收缩 / ordered powers and affine contraction**：对 0 ≤ a ≤ b 归纳得 n(b-a)a^(n-1) ≤ b^n-a^n，再对几何幂求和得到 E(E-1)eta/4 ≤ B-A 与 0 < 2A+B ≤ 3E。收缩分支先分离 x=1，再在 1 ≤ β ≤ x 下用非负系数代换，得到 (1-β/x)a+b ≤ v/x。RSG 正下降系数要求 0 < γ < 2/L。
  前提：幂差：线性严格有序交换环、0 ≤ a、a ≤ b、n 为自然数。；偏差和：线性严格有序域、1 < E、0 < eta < 1/(4E)，A=∑ i<E (1-2eta)^i，B=∑ i<E (1-eta)^i。；仿射收缩：实数 1 ≤ β ≤ x、0 ≤ v、a ≤ v/(x-1)、b ≤ (β-1)v/x²。；RSG 下降系数：0 < L 且 0 < γ < 2/L。
  失效边界：内核已验证：p1_power_difference 的 0 ≤ a 不能删除（p1_power_drop_nonnegative_counterexample_1）。；内核已验证：偏差下界 E(E-1)eta/4 的系数 1/4 不能直接加强为 1/2（p1_bias_constant_2_counterexample_1）；这不排除中间系数。；内核已验证：仿射收缩允许闭端点 1 ≤ β，但不能弱化为 0 < β（p1_contraction_drop_beta_counterexample_0）。；内核已验证：0 < γ < 2/L 的 RSG 严格下降系数 2γ-Lγ² 在 γ=0 与 γ=2/L 都为 0；两个端点均失败（p1_rsg_zero_counterexample_0、p1_rsg_closed_counterexample_0、p1_rsg_drop_positive_counterexample_0）。；零阶 RSG 系数 γ-2L(n+4)γ² 在 γ=1/(2(n+4)L) 处也为 0，不能纳入严格正性区间（p1_zero_rsg_closed_counterexample_0）。
- **M-HW-01 · 定点 MAC 量化、连乘误差与性能瓶颈 / Fixed-point MAC, Roofline and Amdahl**：展开乘积差，保留误差交叉项；连乘按因子归纳，不除以原乘积。吞吐率取峰值与带宽乘算术强度的较小值；加速比对归一化耗时取倒数。
  前提：原输入幅度分别不超过 Mw、Mx，逐项量化误差不超过 dw、dx，加性误差不超过 da，各界非负；逐因子有 ∣â−a∣≤ε∣a∣，ε≥0；P、B、Q、T 均正，W≥0，T≥max(W/P,Q/B)；固定工作量，串行占比 0<s≤1，并行度 1≤p₁≤p₂
  失效边界：两输入同向舍入时漏掉 dw·dx 会低估误差；饱和后需重查逐项界；只比幅度会漏掉符号翻转；同向误差可使 nε 低估连乘误差，零因子必须仍为零；低算术强度时带宽限制吞吐，峰值不是预测值；s>0 时线性加速可能突破 1/s；s=0 时不能用该倒数
- **M-COMM-01 · 汉明译码、Singleton 界、波束成形与 OFDM 容量 / Decoding, beamforming and OFDM**：经接收字用三角不等式排除第二个候选；删去 d−1 位后证明投影单射。复阵列用柯西–施瓦茨，子载波对数在平均信噪比处取切线再求和。
  前提：唯一译码要求最小距离至少 2t+1；Singleton 界要求字母表有限，1≤d≤n，码距至少 d；复权重满足 ∑∣wᵢ∣²≤P，P≥0；子信道集有限非空，线性信噪比非负
  失效边界：码距仅为 2t 时译码球可能相交；至多一个候选不保证覆盖；若码距少一位，仍按原指数删位可能破坏单射；防止自然数减法截断；放大权重会改变功率预算；增益平方换算为信噪比还需处理噪声功率；不能把分贝代入 ln(1+γ)；γ≤−1 时对数凹性论证失效
- **M-DSP-01 · DFT 正交与 Parseval、FIR 增益和 Welch 下界 / Fourier energy, FIR and coherence**：对单位根比值求等比和，展开模平方后只留对角项。FIR 按抽头共轭相位对齐；Welch 比较 Gram 矩阵和帧算子的平方和。
  前提：DFT 长度 N>0，频率取 Fin N，变换未归一化；复 FIR 输入定义在整数时刻，幅度一致有界；Welch 要求 0<d<N、N 个单位向量，μ 控制不同下标内积的模
  失效边界：频率相差 N 时两行重合；未归一化 Parseval 不能漏乘 N；交替符号抽头的直流增益可远小于最坏增益；无界输入不满足 BIBO 前提；零抽头不可除以其模；负时刻不能直接截断到自然数；N≤d 时得不到正下界；缩短向量会破坏单位范数前提
- **M-DATA-01 · Markov 核收缩、隐私组合与频数估计 / Data processing, privacy and Count-Min Sketch**：对 ℓ₁ 差交换求和，对 KL 逐输出使用对数切线界。隐私后处理乘共同非负核，乘积组合相加预算；按桶分拆总频数后逐行取最小估计。
  前提：TV 用非负行随机核，允许实权重；KL 要求输入集非空、权重及行随机核各项严格正；隐私比较使用逐点指数界与非负权重，组合按乘积分布；频数非负，哈希行数为正
  失效边界：核放大行质量可破坏 ℓ₁ 收缩；概率 TV 还需除以二；核严格正不保证行归一化，输出质量变化可使原 KL 对数和增大；有符号核可破坏后处理界；共享随机性时两个边际私密不保证联合私密；碰撞键净频数为负时仍可逐行守恒，却会低估查询键
- **M-SUBSP-01 · 0-QR 与 Compact-WY 正交缺陷、MVDR 和 Tikhonov 收缩 / WY defects and spectral loading**：令 G=YᴴY，Q=I−YTYᴴ，E=TᴴGT−(T+Tᴴ)，则 QᴴQ−I=YEYᴴ。将 MVDR 响应写成 (Aw)ᴴ(Av) 后用柯西–施瓦茨；对加载后的谱端点比交叉相乘。
  前提：有限维复矩阵，WY 正交性由 E=0 保证；MVDR 要求 AᴴAv=a、d=‖Av‖₂²>0、wᴴa=1；谱端点 0<λmin≤λmax，加载量 0<μ₁≤μ₂
  失效边界：把 TᴴGT 换成 TGTᴴ 会混淆左右非零缺陷；Y 秩亏时不能由 YEYᴴ=0 消去 Y；平方范数界需乘 ‖Y‖_F⁴ 而非 ‖Y‖_F²；去掉单位响应约束，缩小权重就能降低方差；负加载可增大谱比甚至导致奇异；跨零后有符号谱比不是二范数条件数
- **M-MIXPREC-01 · 细粒度混合精度：能耗比、Qm.f 量程、Gram 扰动与双缓冲 / Mixed precision and pipelining**：按操作占比加权能耗，用两个正下界控制节能倍数。由 q=⌊x·2^f+1/2⌋ 同时约束码值和半步误差；展开 Gram 差的三项；将流水耗时拆成 K 个慢级周期和一次快级开销。
  前提：定点操作占比 0≤α<1，0<e_fix≤e_fp；f、M 为自然数，∣x∣≤M/2^f，中点向正无穷舍入；Y、ΔY 为同型有限维复矩阵；K≥1 块，传输与计算耗时 d、c 非负且逐块恒定
  失效边界：1/(1−α) 不是实际节能倍数，α 趋近 1 时仍受 e_fp/e_fix 限制；对称量程是充分条件；正端再加半步就会越码，负端补码可能多一码；同向扰动时漏掉 ΔYᴴΔY 会低估误差；内部乘加舍入另计；单块没有重叠收益；两级耗时全零时不能据时间界定义加速比
- **M-HWCTRL-01 · 在线子空间门控、安全回退、Epoch 控制面 FSM 与多普勒混叠 / Gating and echo isolation**：用正交投影分解能量，按同一阈值谓词分支证明误差并分账。归纳事件序列证明代号不减，以严格递增隔离旧提交；把相位相等化为整周频差。
  前提：Pᴴ=P、P²=P，输入能量为正；stat≤τ 走快路径并满足条件误差界，安全路径对全部输入有界；Arm 与 CancelTimeout 均递增自然数代号，提交要求就绪且同代；采样周期 Ts>0，唯一辨识要求两频率都在 (−1/(2Ts),1/(2Ts))
  失效边界：仅有幂等性时斜投影可使重叠率超过 1；放宽阈值可能降低成本却放入未经保证的快路径输入；批次分账不证明全域误差；超时后重新就绪若复用旧代号，迟到回声仍可写入；有限位宽须另证回绕安全；Nyquist 两端点相差一个采样频率，不能同时纳入；零号样点不能辨频
- **M-AUDIT-01 · 跨层误差预算、Chan 方差合并、Shannon 熵与 Chebyshev 谱界 / Cross-layer audit**：沿参考模型、HLS、RTL、板端累加相邻误差。以块均值中心化，保留组间平方差；对熵使用对数切线界；令 x=cos θ，把 Tₙ(x) 化为 cos(nθ)。
  前提：三段误差在同一半范数下各有有效上界，通道、时延与量纲已对齐；两块索引非空且不交，允许数据值重复；有限非空字母表上概率严格正且总和为 1，使用自然对数；阶数为自然数，实数 x∈[−1,1]
  失效边界：漏报中间层误差会破坏总预算；严格超限只能推出至少一段预算大于 ε/3，不能定位故障；索引重叠会重复计数；直接相减大数可能使浮点离差平方和为负；正权重未归一化时熵可超过 ln N，零频项应先处理支持集；实谱越界可使多项式随阶数指数增长；标量界不能直接控制非正规矩阵的算子范数
- **M-SUBSP-02 · 紧凑 WY 扰动与低秩更新 / Compact WY perturbations**：将相位矩阵移到核心两侧，消去 DDᴴ。固定 Y 展开 −YΔTYᴴ；验证 Woodbury 右逆时先合并小矩阵，块消去时先证 UᴴR=0。
  前提：D 为单位模对角阵，核心同步变换；A、C 和小矩阵各有指定右逆；消去基满足 UᴴU=I
  失效边界：只旋转列而冻结耦合核心可能改变输出；Y 也变化时，单独估计 ΔT 会漏项
- **M-COMM-02 · 阵列测向与正则化估计 / Array direction finding**：把噪声特征方程化成 ‖BAᴴu‖²=0。用正规方程消掉代价交叉项，再分别用复数和实数等比和计算线阵响应与遗忘窗长。
  前提：B 的核平凡；正则参数非负且候选解满足正规方程；线阵零点要求 M>0 且 M∤k；遗忘因子在 (0,1) 内
  失效边界：同相响应为 M，不能直接约去零因子；正则参数为零时最优解未必唯一
- **M-HW-02 · 乘加位宽与流水算术 / FPGA arithmetic**：用项数乘单项幅度估计累加器。把限幅写成区间投影，逐级展开 Horner 误差；把 GEMM 的内积指标拆成块号与块内位置。
  前提：项数至多 2^g，输入按绝对值限幅；L≤U；每级总加性误差至多 δ；两侧共享分块索引
  失效边界：幅度位数不含额外符号位；当 |x|>1 时，nδ 不能替代几何和；精确分块等式不保证逐次舍入结果相同
- **M-COMM-03 · 码球计数与信道级联 / Sphere packing and channel cascades**：按不同坐标数分层计数互不相交的码球。配对正负 PAM 电平，以 1−2p 表示级联偏差，再对平方根差与和使用柯西不等式。
  前提：最小距离至少 2t+1；K>0 且电平等权；翻转率在 [0,1/2] 内；两分布各自归一化
  失效边界：码球重叠会重复计数；K 是正侧电平数；翻转率超过一半时级联单调性失效
- **M-DSP-02 · 循环频谱与递归滤波 / Circular spectra and recursive filters**：在模 N 指标上换元并分离指数核。展开零初值递推，用衰减几何和估计增益；在厄米特征基中逐项夹住二次型。
  前提：N>0 且采用负指数未归一化变换；输入有界且 |a|<1；谱界要求非空厄米方阵
  失效边界：线性卷积不能直接按循环卷积处理；非零初值会多出自由响应；零向量不能约去能量
- **M-DATA-02 · 流式归一化与在线融合 / Streaming normalization and fusion**：平移 logits 后约去公共指数。用哈希像的并集追踪置位，以加权均值配方；把平滑递推写成凸组合，并对阶跃误差迭代。
  前提：归一化索引非空；哈希固定且位只增不删；权重非负且总和为正；平滑因子在 [0,1] 内
  失效边界：删除共享位会造成假阴性；实数平移恒等式不能阻止直接指数计算溢出；外推系数可使输出越界
- **M-HW-03 · 队列积压与流水调度 / Queue backlog and scheduling**：追溯最近一次空队列，以区间到达量减服务量。按原序合并相邻项，按作业和时隙两次计数，把流水平均耗时拆成瓶颈周期与填充项。
  前提：空队列起步，所有半开区间均满足到达包络；归约有结合律及双侧单位元；窗口、级数和批量均为正
  失效边界：仅检查全局平均会漏掉突发；结合律不允许交换元素；有停顿时理想流水公式会低估耗时
- **M-AUDIT-02 · 样本离差与矩阵能量 / Variance and matrix energy**：以区间中点比较平方损失，对超限下标累加 t²。逐行估计矩阵作用，再代入坐标向量求和；用换元传递二次型实部非负性。
  前提：样本非空且方差除以 N；尾部阈值为正；能量增益常数适用于所有输入；二次型组合系数非负
  失效边界：除以 N−1 后原极差界未必成立；按值去重会改变频率；二次型实部非负不蕴含矩阵自伴
- **M-ISAC-01 · 近场测距与雷达分辨率 / Near-field radar ranging**：有理化球面距离差，保留四次余项。循环移位保能量，用柯西不等式估计自相关与加权估计误差，再交叉相乘求带宽门限。
  前提：轴向距离为正；循环长度为正；p 逐点正、∑dp=0、∑Tdp=1 且信息量为正；速度、带宽与目标分辨率为正
  失效边界：自相关峰未必唯一；加权平方误差只有在概率归一且估计无偏时才是方差；单程模型的系数不同
- **M-SUBSP-03 · 谱定位与分块消元 / Spectral localization and block elimination**：选特征向量的最大模坐标并分离对角项。让 Richardson 因子在区间两端等幅反号，按原次序展开 Schur 补的块乘积。
  前提：特征向量非零；单射性要求每行严格占优；谱区间下端为正；主块具有双侧逆
  失效边界：弱占优允许零特征值；标量谱因子不能直接当作非正规矩阵的算子范数；分块因子不可交换
- **M-DSP-03 · 脑电空间滤波与功率归一化 / EEG spatial filtering**：把 CSP 分母拆成两个实功率之和。写出 P=I−J 并验证自伴幂等；将右旋转移入白化等式，用互补频带拆分总功率。
  前提：两个方向功率非负且和为正；参考通道非空；WᴴRW=I 且 QᴴQ=I；各频带非负且总功率为正
  失效边界：零总功率不能归一化；在左侧旋转不一定保持白化；去均值投影会消除公共分量
- **M-HW-04 · 存储体交织与片上网络 / Bank interleaving and NoC control**：把等步长访问写成模 B 的仿射双射。归纳在途数与信用数之和，取最小请求端口，并用两次位反转恢复原地址。
  前提：B>0 且步长与 B 互素；发送和归还受可用计数约束；按同一拍请求仲裁；反转宽度固定
  失效边界：非互素步长可能反复命中同一存储体；独热授权不保证长期公平；省略前导零会改变反转结果
- **M-COMM-04 · 多用户预编码与和速率 / Multiuser precoding and sum rate**：展开 HW=I 的矩阵元素。固定非负分子比较分母，将外积信道分离成接收向量与发射内积，再对各载波对数使用凹性。
  前提：零迫预编码是信道的右逆；噪声功率为正，增益和功率非负；子载波非空且 ∑pᵢgᵢ≤Ptot
  失效边界：仅消除非对角干扰不保证单位增益；发射总功率不能直接代替接收加权预算
- **M-ISAC-02 · 近场聚焦与子带划分 / Near-field beam focusing**：由 2D²/λ 分别缩放孔径与频率。用反三角不等式限制程差，以余弦限制径向速度，再把全带相位跨度均分到子带。
  前提：距离缩放参数均为正；多普勒模型中传播速度为正且载频非负；带宽和最大时延非负，子带数至少为一
  失效边界：频率缩放时波长随之改变；速度符号决定轴向频移；相位取模后不能直接反推所需子带数
- **M-HW-05 · 复乘、旋转与补码移位 / CORDIC and signed arithmetic**：用第三个乘积恢复复乘交叉项。展开同步旋转后的平方和，逐步累乘增益；把扩展码解码成整数，用欧氏余数估计右移误差。
  前提：旋转方向平方为一且两坐标同步更新；原码宽 w≥1 且码值小于 2^w；移位按向下取整解释
  失效边界：平方范数增益与幅度增益不同；中间和可能溢出；负整数向零截断不等同于算术右移
- **M-SUBSP-04 · 正交消元与矩阵因子 / QR transformations and Gram factors**：用 (vvᴴ)²=‖v‖²vvᴴ 化简反射。将实数对归一化构造旋转，把 LLᴴ 与 AᴴA 的二次型写成平方范数。
  前提：反射向量非零；旋转输入不同时为零；严格正性要求 Lᴴ 的核平凡
  失效边界：缺少共轭会破坏复能量恒等式；半正定不等于正定；单步变换不保证完整分解已构造
- **M-SUBSP-05 · 迭代残差与精确线搜索 / Iterative residuals and line search**：对矩阵幂和作左右望远镜消去。减去不动点递推并估计步差；代入精确步长消掉残差内积，用三项递推计算多项式。
  前提：截断和取前 K 项；线性部分有 0≤ρ<1 的收缩因子且不动点已给出；线搜索矩阵实对称且 rᵀAr>0
  失效边界：截断等式不保证无穷级数收敛；步长近似时正交性可能丢失；ρ=1 时不能用步差反推误差
- **M-COMM-05 · 射频镜像与量化噪声 / RF image leakage and quantization**：对原信号和共轭项使用正反三角不等式。比较峰值与总能量，把相位偏差化成半角弦长，再代入量化步长的平方。
  前提：峰均比要求样本非空且总能量为正；相位用弧度；量化模型取 A>0、信号功率 A² 和噪声功率 Δ²/12
  失效边界：镜像下界可能为负；零信号的峰均比没有物理意义；饱和或不同信号功率会改变信噪比模型
- **M-COMM-06 · 线性码与奇偶校验 / Linear codes and parity checks**：用子群减法把不同码字送到非零差字。把校验和化为错误重量模二；计数真位证明多数判决，逐位消去公共异或掩码。
  前提：码字集为加法子群；发送字校验和为零；重复长度 2t+1 且错误数至多 t
  失效边界：偶数次翻转可能通过单奇偶校验；超过 t 次翻转时多数判决可能相反；零子群未必有最小非零重量
- **M-DSP-04 · 窗函数与多速率处理 / Windowing and multirate filtering**：利用余弦周期与偶性反射窗下标。按 n=qM+r 重排求和，对复内积使用柯西不等式，再把滑动窗口写成等权平均。
  前提：对称窗含 0 到 N 共 N+1 点且 N>0；多相求和覆盖 M·K 项；两信号能量均为正；平均长度为正
  失效边界：仅取一个相位会丢项；先取模再求和改变相干度；边界补零可能改变常值输入
- **M-DATA-03 · 查询敏感度与流式聚合 / Query sensitivity and streaming aggregation**：逐坐标使用三角不等式，按系数绝对值累加敏感度。归一化正总权重后逐项比较，用交集包含于并集夹住 Jaccard 比值。
  前提：两个查询使用相同邻接关系和坐标集；凸权重非负且和为一；重要性权重非负且总和为正；并集非空
  失效边界：敏感度本身不提供隐私保证；负权可使聚合值越界；空集自相似度不能直接套用非空结论
- **M-SUBSP-06 · 双侧投影与低秩能量 / Tucker projection and low-rank energy**：把误差拆成 (I−Pu)H 与 Pu H(I−Pv)。用自伴幂等性消去交叉项，以迹循环验证等距变换，再将外积的双重求和分离。
  前提：两个投影均自伴幂等；左因子满足 UᴴU=I，右因子满足 VVᴴ=I；迹循环的乘积维度相容
  失效边界：斜投影可能保留交叉项；该分解不给出全局最优低秩逼近；迹相等不意味着矩阵相等
- **M-HWCTRL-02 · 流水握手与超时控制 / Pipeline handshakes and watchdogs**：按有效且就绪的周期同步累加计数。归纳连续缺失心跳后的安全状态，在滞回区间按旧电平分支，再累加各级最坏耗时。
  前提：握手计数从零开始；超时阈值 W≥1 且安全状态优先；低阈值小于高阈值；串行阶段各自满足耗时预算
  失效边界：握手计数一致不能排除数据损坏；心跳不能解除已锁存状态；低阈值处的等号影响翻转；漏计等待时间会高估余量
- **M-AUDIT-03 · 经验尾频率与均值敏感度 / Empirical tails and mean sensitivity**：在超限下标上累加阈值。展开中心平方和；均值作差后仅保留替换项。固定 p，对 D(p‖q)−2(p−q)² 关于 q 求导并检查两侧符号。
  前提：样本非空；尾频率估计要求观测非负且阈值为正；替换前后下标集相同；p、q 在 (0,1) 内且使用自然对数
  失效边界：负观测可抵消尾部总量；方差除数为 n 而非 n−1；增删样本会改变分母；端点不能直接代入对数推导
- **M-HW-06 · 格雷码、FIFO 回绕与跨时钟域同步 / Gray code, FIFO wraparound and CDC timing**：定位最低零位，用相邻位异或抵消成对翻转；逆向用已恢复的高位解码。以模 2D 的指针差恢复占用量，把同步时间增量转成 MTBF 的指数倍率。
  前提：格雷码输入是相邻自然数；深度 D>0，累计读写满足 r≤w 且 w−r≤D；指数模型的时间常数和分母各因子为正
  失效边界：跨多个计数取样时可能翻转多位；只比较模 D 地址无法区分空与满；指数增益不保证硬件采样安全
- **M-HW-07 · 量化点积与滑窗加速 / Quantized dot products and sliding-window acceleration**：将点积误差拆成两个线性项和一个交叉项。以滑窗为矩阵行，稀疏行只对非零位置求和；展开 Winograd 的四个共享乘积，逐项比对两个输出。
  前提：反量化误差各不超过半个非负尺度；整数点积精确累加；滑窗按 i+j 取样，稀疏支集与非零项一致
  失效边界：饱和或累加溢出会改变误差模型；卷积核翻转会改变滑窗结果；重复列索引不能按集合直接去重
- **M-MIXPREC-02 · 舍入误差与混合精度迭代改进 / Roundoff and mixed-precision iterative refinement**：逐因子展开相对扰动，点积按各项绝对值累加。用左逆传递右端扰动，再把校正后的误差写成 (I−BA) 作用于旧误差。
  前提：逐项扰动有统一绝对值上限；相对敏感度要求解与右端的范数为正，且算子与左逆有范数估计；校正使用准确残差和线性映射 B
  失效边界：不能用消去后的点积替代绝对值之和；ρ≥1 时单步估计不保证严格收缩；舍入模型本身不验证具体浮点指令
- **M-HW-08 · 频压缩放、缓存与突发传输 / DVFS, cache latency and DMA bursts**：将 f=kV 代入动态功率，按条件未命中率展开两级 AMAT。另对 af+b/f 用均值不等式求最优频率，对有效带宽清分母求最短突发长度。
  前提：频压模型系数为正；访问时间非负，未命中率在 [0,1] 内；能量模型 a、b、f 为正；峰值带宽与启动时间为正，目标效率介于 0 和 1 之间
  失效边界：二级全局未命中率不能再乘一级未命中率；af+b/f 与频压平方能耗模型不可混用；固定正开销下有限突发不能达到峰值带宽
- **M-COMM-07 · OFDM 循环前缀与单抽头均衡 / OFDM cyclic prefix and single-tap equalization**：用循环换元验证傅里叶向量是循环矩阵的特征向量；单独计算 N/(N+L)。对复权重的均方误差配方，比较 MMSE 与零迫噪声项。
  前提：块长 N>0，信道矩阵按 i−j 循环取值；噪声方差为正；零迫比较要求信道系数非零
  失效边界：前缀不足时线性卷积未必化成循环卷积；傅里叶指数符号会改变特征值约定；零信道不能反演
- **M-ISAC-03 · 智能反射面的相位与路径增益 / RIS phase alignment and cascaded gain**：用共轭归一化让各反射项对齐直达径，零项另选单位相位。以余弦估计误差后的实部；固定总距离时先最大化两段距离之积再取倒数平方。
  前提：相移逐项为单位模；投影权重非负且相位误差绝对值不超过 δ∈[0,π]；两段距离均为正
  失效边界：连续最优相移未必能由量化器实现；δ>π/2 时实部下界可为负；中点使逆平方级联因子最小
- **M-COMM-08 · MIMO 空间分集与注水分配 / MIMO diversity and water filling**：展开 Alamouti 矩阵两侧的共轭乘积；用柯西不等式比较 EGC 和 MRC。按注水活跃集估计对数速率增量，用迹的循环性消去酉因子。
  前提：分支集非空且公共噪声功率为正；增益和水位为正，备选功率非负且总量不超过注水方案；信道分解满足 UᴴU=I、VVᴴ=I
  失效边界：不等噪声功率需要重新加权；未激活通道不能分配负功率；非酉变换可能改变总能量
- **M-COMM-09 · 二元码距离、前缀码与相对熵 / Plotkin, Kraft and KL divergence**：按列统计有序码字对的分歧，将前缀码补至等长后数互斥叶集。用对数切线比较两分布，再拆开乘积分布的对数比并分别求和。
  前提：Plotkin 的规模式要求 2d>n；不同索引的码字互不为前缀；KL 非负性要求两分布正且归一，乘积可加式只要求正值和两个源分布归一
  失效边界：2d≤n 时不能除以 2d−n；重复码字会重复计算叶子；零概率项需单独处理对数约定
- **M-SUBSP-07 · 投影距离与子空间重叠 / Grassmann chordal distance and subspace overlap**：用自伴幂等性化简投影差的平方迹。将等列数正交标架代入，得到距离平方为 2(r−‖UᴴV‖_F²)。按投影与补投影分解向量，并消去右侧换基因子。
  前提：一般距离式要求正交投影；重叠公式要求 U、V 同形且列正交归一；右换基满足 RRᴴ=I
  失效边界：不同秩时不能共用同一列数 r；非正交基的 UUᴴ 未必是投影；投影差的向量收缩不等同于 Frobenius 范数至多为 1
- **M-ISAC-04 · 雷达模糊函数与恒虚警检测 / Radar ambiguity and CA-CFAR detection**：用循环移位保能量和柯西不等式定位原点峰值。在检测式两侧消去公共正倍率；分别累加信号幅度和噪声功率，对二次相位求导。
  前提：周期长度为正；参考窗非空且参考值非负；相干积累按 M 倍幅度和 M 倍噪声功率建模；扫频时长为正
  失效边界：原点峰值未必唯一；只缩放待检单元会改变判决；角频率与频率相差 2π 因子
- **M-DSP-05 · Haar 小波、多相重构与紧框架 / Haar wavelets, polyphase reconstruction and tight frames**：将 Haar 和差除以 √2 后展开平方。用 RE=cI 合并分析和合成算子，用 ΦΦᴴ=AI 化简系数能量。将阶跃响应的剩余量写成几何幂。
  前提：重构推出单射需 c≠0；一阶 IIR 从零启动且 0<α<1；紧框架恒等式作用在信号空间
  失效边界：缩放重构不必是恒等重构；α=1 时响应一步到顶，不再严格递增；冗余框架的反向矩阵积未必为标量恒等阵
- **M-DSP-06 · 卡尔曼更新与自适应滤波 / Kalman updates and normalized LMS**：把 Joseph 更新的二次型拆成两个非负项。对标量增益配方得到 Riccati 映射，交叉相乘比较先验。展开 NLMS 权重误差，提取 μ(2−μ)。
  前提：协方差对称半正定；增益优化要求先验与噪声方差为正；NLMS 目标无噪声，输入非零且 0≤μ≤2
  失效边界：标量 Riccati 的严格上界要求观测系数非零；端点步长可使权重误差范数不变；单步不增不保证识别全部权重
- **M-OPT-04 · 二次模型、软阈值与凸投影 / Quadratic models, soft thresholding and convex projection**：在二次上模型中代入负梯度步，对下模型配方控制函数差。按 y 与 ±λ 的关系验证软阈值；互代两个投影点并相加变分条件。
  前提：二次模型的曲率参数为正；下降系数为正需 0<η<2/L；软阈值 λ≥0；投影点属于目标集合且满足变分条件
  失效边界：零梯度不保证严格下降；下模型中的比较点未必是最小点；只知点属于集合不足以推出投影收缩
- **M-GSP-01 · 图拉普拉斯与狄利克雷能量 / Laplacian quadratic forms and Dirichlet energy**：按行和构造 L=D−W。交换指标后将 L 与 2D−L 的二次型分别写成加权差平方和与和平方和的一半。用行列和检验直流分量，逐项计算迹。
  前提：能量比较要求权重对称且非负；零直流结论允许对称有符号权重；迹与总权重的等式采用零对角，非负性另需权重非负
  失效边界：自环计入行和却在 L 的对角项中抵消；有向权重未必使列和为零；孤立点的度不能直接用作除数
- **M-DATA-04 · 在线矩与集合差异 / Welford moments and set differences**：联合归纳前缀和与离差平方和。保留 EMA 初值权重后作几何求和；用全局极值逐项夹住子样本，再将并集拆成交集和对称差。
  前提：Welford 的均值与 M2 均从零开始；EMA 权重非负需 0≤α≤1；子样本非空；距离的并集非空
  失效边界：M2 尚未除以样本数；遗漏初值会损失权重；对称差基数的三角不等式不能直接套用不同分母
- **M-AUDIT-04 · 概率评分、F1 与分箱校准 / Proper scoring, F1 and binned calibration**：将 Brier 超额损失写成报告误差的平方，将交叉熵差写成伯努利 KL 散度。用加权三角不等式比较 ECE 与全局偏差，用精确率和召回率之差的平方比较两种均值。
  前提：对数评分的两个概率均在 (0,1) 内；F1 的精确率和召回率为正；分箱权重非负且和为 1，准确率和置信度在 [0,1] 内
  失效边界：对数不能直接代入概率端点；分箱偏差可正负抵消，全局无偏不代表逐箱校准；零分母需另定评分规则
- **M-HW-09 · 进位保存与 Booth 重编码 / Carry-save addition and Booth recoding**：先将进位左移一位，再按权重求和。Booth 差分相消后只剩负权符号位与低位。 / Double the carry and telescope the signed digits.
  前提：Booth 位宽至少为 1，最低位前补零 / Use a zero sentinel before the low bit
  失效边界：截去最高进位只保留模意义下的结果 / Dropping the final carry loses exactness
- **M-HW-10 · 脉动阵列与分块乘法 / Systolic arrays and blocked GEMM**：沿公共维度分块，保持 Strassen 乘积顺序。按波前计周期，逐拍累加 MAC 误差。 / Match inner blocks, count wavefront cycles and sum local errors.
  前提：两侧分块配对，理想波前无停顿 / Align partitions and assume no stalls for latency
  失效边界：矩阵乘法不可随意换序，停顿会延长延迟 / Swapping factors changes the product; stalls add cycles
- **M-HW-11 · 轮询仲裁与缓存地址 / Round-robin arbitration and cache indexing**：用循环平移证明槽位双射，用成功传输计数跟踪 FIFO；地址按混合进制拆分。 / Prove slot coverage by translation and count accepted transfers.
  前提：正槽数，队列先出后入，地址字段合法 / Use positive slot counts, pop before push and valid fields
  失效边界：停顿会破坏授权时限；CRC 余式为零也可能有误 / Coverage gives no grant deadline; zero syndrome need not mean no error
- **M-HW-12 · 高层综合调度与重定时 / HLS scheduling and retiming**：对边权增量求和，内部顶点贡献相消；取资源与递推约束的较大值。 / Telescope retiming offsets and combine resource and recurrence limits.
  前提：闭合路径端点相同，迭代距离为正 / Close the cycle and require positive dependence distance
  失效边界：开放路径保留端点差，必要下界不保证调度可行 / Open paths retain an offset; a lower limit need not be attainable
- **M-COMM-10 · 大规模 MIMO 与有利传播 / Massive MIMO and favorable propagation**：以共轭内积控制 MRT 干扰，按导频行正交消去交叉项，保留投影噪声。 / Bound MRT interference by coherence and retain projected pilot noise.
  前提：干扰为正才取信干比；导频满足行 Gram 条件 / Divide only by positive interference and check the row Gram matrix
  失效边界：零干扰时除法不表示无穷大；宽带上界不等于极限证明 / Zero division is not infinity; a ceiling alone gives no limit
- **M-COMM-11 · 星座几何与误差矢量幅度 / Constellation geometry and RMS EVM**：用单位圆弦长计算 PSK 间距，分轴求 QAM 平均能量，再用同一残差核对 EVM²·SNR。 / Separate QAM axes and use the same residual for EVM and SNR.
  前提：星座非空；倒数关系要求参考和误差能量均为正 / Require nonempty constellations and positive energies for reciprocals
  失效边界：百分数与分贝不能代入线性比值 / Percentages and decibels require conversion
- **M-COMM-12 · 极化核、综合征与汉明球 / Polar kernels, syndromes and Hamming balls**：在二元域验证核的对合性，用校验矩阵的核刻画陪集；平移汉明球再对覆盖取并集上界。 / Translate binary balls and sum their sizes over a cover.
  前提：极化核左乘列向量；体积论证需要全空间覆盖 / Apply the kernel to columns and require full coverage
  失效边界：仅有最小距离不能推出覆盖；同综合征不代表同一码字 / Separation alone gives no cover; syndromes can coincide
- **M-COMM-13 · 链路预算与热噪声 / Friis link budget and thermal noise**：在线性域折算后级噪声，按距离平方缩放路径损耗，用 B/R 将信噪比换算为比特能量比。 / Refer noise to the input and convert SNR using bandwidth over bit rate.
  前提：固定天线增益，带宽与比特率为正 / Hold antenna gains fixed and use positive bandwidth and rate
  失效边界：不能直接代入 dB；半波长等号处端射方向可能混叠 / Convert dB first; half-wave spacing admits endfire ambiguity
- **M-DSP-07 · 循环自相关与线性预测 / Circular autocorrelation and Levinson recursion**：将循环自相关写成 AAᴴ，用反射系数递推误差；维纳残差正交消去交叉项。 / Factor the correlation as a Gram matrix and cancel the Wiener cross term.
  前提：循环下标，初始误差非负，反射系数模不超过 1 / Use cyclic indices, nonnegative initial error and coefficients in the unit disk
  失效边界：漏共轭会破坏能量恒等式；零反射不产生严格下降 / Conjugation matters; zero reflection leaves the error unchanged
- **M-SUBSP-08 · 矩阵张量积与逐项积 / Kronecker and Hadamard products**：按指标对展开张量积，将迹和平方模和分离；逐项积先取模再用柯西不等式。 / Split paired indices and apply Cauchy to entrywise magnitudes.
  前提：乘积维度匹配，正交投影自伴且幂等 / Match dimensions and check self-adjoint idempotence
  失效边界：矩形列正交不保证行正交；逐项和不是诱导范数 / Orthonormal columns need not imply orthonormal rows
- **M-HWCTRL-03 · 离散耗散与标量控制 / Lyapunov decay and scalar LQR**：累加 Lyapunov 耗散等式，对单步 Bellman 代价配方；用二次型比较可控 Gram 矩阵。 / Telescope dissipation and complete the square in the scalar control.
  前提：能量与耗散非负，控制代价二次项系数为正 / Require nonnegative storage and dissipation with positive control curvature
  失效边界：半正定耗散允许非零平衡点；单步更新不解稳态方程 / Weak dissipation permits nonzero equilibria
- **M-DSP-08 · 稀疏恢复与受限等距 / Compressed sensing and restricted isometry**：分离 Gram 对角项和交叉项，用支撑大小约束 ℓ₁²；实内积由和差两次测量极化恢复。 / Split the Gram diagonal and polarize the sum and difference.
  前提：支撑覆盖所有非零系数，相关性估计使用单位列 / Include every nonzero coefficient and normalize the columns
  失效边界：漏掉差向量的下界会使极化估计失效 / The difference vector also needs a lower estimate
- **M-DATA-05 · 差分隐私与机制组合 / Differential privacy mechanisms**：保留相同分区的公共因子，沿相邻链连乘指数比；用三角不等式控制拉普拉斯核。 / Factor unchanged partitions and multiply privacy ratios along the chain.
  前提：并行权重可分且至多一块改变；密度尺度相同且为正 / Change at most one factor and compare densities at a common positive scale
  失效边界：不可约去零权重；零预算时随机响应均值不能反演 / Do not cancel zero factors or invert a signal-free response
- **M-DATA-06 · 分块注意力与归一化 / Online softmax and attention normalization**：将权重和与加权值和重标定到同一偏移，合并后再除。旋转位置编码用查询侧转置消去公共角度。 / Rescale both accumulators together and rotate by the relative offset.
  前提：块不重叠，归一化分母为正；LayerNorm 使用正总体方差且不加 ε / Use disjoint tiles, positive denominators and unregularized positive variance
  失效边界：块重叠会重复计数；自然数减法会截掉负位移 / Overlap double counts; natural subtraction loses negative offsets
- **M-OPT-05 · 自适应步长与凸平均 / AdaGrad steps and convex averaging**：用相邻平方根之差控制 AdaGrad 每项，再求和相消；对平均迭代点用 Jensen 不等式。 / Telescope square-root increments and apply Jensen to averaged iterates.
  前提：根号内初值为正，累加项非负；凸平均非空 / Start with a positive seed and nonnegative increments; average at least one iterate
  失效边界：滞后一拍的分母不满足同一估计；余弦并非全程递减 / Stale denominators change the estimate; cosine is not globally decreasing
- **M-HW-13 · 网络演算与公平排队 / Network calculus and fair queueing**：用垂直差估计积压，用水平平移估计时延；按活跃权重和分配 GPS 速率。 / Compare vertical backlog and horizontal delay, then normalize active weights.
  前提：服务速率为正且不低于到达斜率，目标流在活跃集内 / Service dominates arrivals and the target flow is active
  失效边界：过载时积压可增长；超周期工作量不等于 EDF 可调度性证明 / Hyperperiod workload alone does not prove EDF feasibility
- **M-HW-14 · 定点溢出与保护位 / Fixed-point overflow and FIR guard bits**：按符号拆分补码加法，用系数绝对值和分配 FIR 保护位，以整数向下除法合并移位。 / Split signs, budget guard bits by tap magnitudes and compose floor shifts.
  前提：有符号区间左闭右开，限幅半径非负 / Use a half-open signed range and nonnegative clipping radius
  失效边界：负数向零截断不同于算术右移 / Truncation toward zero differs from arithmetic right shift
- **M-ISAC-05 · 通感融合与信息下界 / ISAC Fisher information and CRLB**：对正信息求和再取倒数；对二阶 Fisher 矩阵取 Schur 补，分离耦合代价。 / Invert total information and isolate the coupling penalty by a Schur complement.
  前提：标量信息可加且逐项为正；二阶矩阵正定 / Use positive additive information and a positive definite matrix
  失效边界：奇异矩阵没有通常的逆；下界变小不保证估计量达到下界 / A smaller lower limit does not imply an efficient estimator
- **M-SUBSP-09 · 子空间泄漏与投影距离 / Subspace leakage and sin theta**：展开投影差的 Frobenius 能量，循环移动迹中的因子，用等秩抵消迹差。 / Expand squared projector distance and cancel equal traces by cyclicity.
  前提：投影自伴且幂等，双向对称另需等秩 / Use orthogonal projectors of equal rank for symmetry
  失效边界：斜投影不保持正交分解；二倍系数作用于平方范数 / Oblique projections can lose orthogonality; double the squared norm
- **M-HW-15 · 片上网格路由与割带宽 / NoC mesh routing and bisection bandwidth**：用整数坐标差计算曼哈顿距离，在 XY 转折点取等号；用跨割流量限制吞吐。 / Split Manhattan distance at the XY turn and compare cut load with capacity.
  前提：完整无环绕网格；割面流量与带宽方向一致 / Use a full non-wrapping mesh and consistent traffic directions
  失效边界：单包最短路径不排除多包等待环；虫孔时延模型未计争用 / Minimal paths do not rule out cyclic waits; latency excludes contention
- **M-DATA-07 · 量化激活与重构误差 / Quantized activations and reconstruction error**：用 ReLU 非扩张性和 sigmoid 导数控制扰动，将重构误差分成越界距离与半步长。 / Control activation sensitivity and add clipping distance to rounding error.
  前提：半步长约束作用于裁剪后值；二值符号在零处取正一 / Round the clipped value and assign the positive sign at zero
  失效边界：忽略裁剪会低估误差；负缩放破坏 ReLU 齐次性 / Ignoring clipping understates error; negative scales break ReLU homogeneity
- **M-AUDIT-05 · 中位数与稳健统计 / Robust statistics and median loss**：以中位数两侧计数比较绝对损失；对中心化样本使用柯西不等式，正规方程消去加权交叉项。 / Count both sides of the median and apply Cauchy after centering.
  前提：保留重复观测，相关系数要求两列方差为正，最小二乘权重非负 / Keep ties, check both variances and use nonnegative weights
  失效边界：偶数样本最优点可不唯一；此处 MAD 是均值绝对离差 / Medians may tie; MAD here means mean absolute deviation
- **M-MIXPREC-03 · 稀疏 FP64 仿真的列误差证书 / Orrery sparse FP64 column certificates**（arXiv:2612.44817v1）：平移半个模积后取余，再用行残差绝对值之和控制列误差。 / Shift before reduction, then weight absolute row sums by column maxima.
  前提：模数为正且两两互素，权重满足逐平面同余 / Use positive coprime moduli and check each weight congruence
  失效边界：中心区间右端不取，最终舍入另计 / Exclude the right endpoint and budget final rounding separately
- **M-HWCTRL-04 · KV 量化门控 / WitCert attention gating**（arXiv:2607.28699v3）：按完整旋转对分带，累加查询与残差的范数乘积，再用指数权重控制总变差。 / Group RoPE pairs, sum products of band norms and control total variation via exponential weights.
  前提：固定查询和词元，归一化因子为正 / Fix the query and token and require a positive normalizer
  失效边界：零质量词元不能作分母 / Never divide by a zero token mass
- **M-MIXPREC-04 · 分块 LU 的模重构 / Ozaki-II block LU recovery**（arXiv:2612.11504v1）：先限制整数点积幅值，再展开两侧量化误差与交叉项，逐块传播历史误差。 / Cap integer dot products, expand both quantization errors and their cross term, then propagate update history.
  前提：检查总模积与居中范围，传播因子至少为一 / Check the full modulus and centered range; use growth factors at least one
  失效边界：量化预算不含输出舍入 / Quantization excludes output rounding
- **M-HW-16 · 内存驻留能耗 / Memory residency energy**（arXiv:2609.00744v2）：以容量除以块长并上取整，逐步累加未覆盖量，按较低的单位成本计价。 / Round capacity up to blocks, sum uncovered demand and charge the cheaper unit cost.
  前提：块长为正，两种单位成本非负 / Use positive block size and nonnegative unit costs
  失效边界：不同执行的峰值不能相加 / Keep peak costs tied to one execution
- **M-HW-17 · 分布式事件的轨道压缩 / ORBIT distributed event reduction**（arXiv:2612.36121v1）：把每个省略的进程映到保留代表，再用重标号不变性证明完成时间值域相同。 / Map omitted ranks to retained representatives and transport finish times by relabeling.
  前提：轨道覆盖全部进程，保留事件与原事件一致 / Cover all ranks and preserve retained events
  失效边界：代表唯一不保证置换唯一 / A unique representative need not determine a permutation
- **M-HW-18 · 轮转调度的负载极差 / Round-robin LPT load spread**（arXiv:2612.46879v1）：反向配对已有负载与新作业，分别控制完整极差和删去端点后的极差。 / Pair loads and jobs in opposite order and track both full and trimmed ranges.
  前提：保留块内排序及相邻作业的间隙下界 / Check block order and adjacent job gaps
  失效边界：从截断和推主序还需总量相等 / Majorization also requires equal totals
- **M-ISAC-06 · 感知通信的模态分配 / MIMO ISAC mode allocation**（arXiv:2612.27528v1）：把注水解写成阈值与有理式的最大值，清除正分母求冻结条件。 / Express water filling as a maximum and clear positive denominators to locate the freezing threshold.
  前提：两路增益非负，代价系数为正 / Require nonnegative gains and a positive cost
  失效边界：计算曲率时实对角元只计一次 / Count real diagonal terms once in the curvature
- **M-COMM-14 · 一比特 MIMO 的输出分布 / One-bit MIMO output laws**（arXiv:2612.27133v2）：展开对数比，交换输入与输出求和，把公共边缘项合并。 / Split log ratios, swap input and output sums and collect the marginal terms.
  前提：输入权重归一，通道概率与参考概率为正 / Normalize input weights and check positive channel and reference probabilities
  失效边界：离散混合推导不能直接替代连续输入积分 / Discrete mixtures require a separate argument for continuous inputs
- **M-COMM-15 · 符号对重量与对偶 / Symbol-pair Wei duality**（arXiv:2612.43512v1）：将读取起点扩成循环邻域，再沿保持后继的映射压缩列生成空间。 / Expand starts to cyclic neighborhoods and compress column spans along a successor-preserving map.
  前提：码长为正，对应列生成相同的直线 / Use positive length and matching column spans
  失效边界：读取起点与禁用坐标的位移方向相反 / Read starts and forbidden coordinates shift in opposite directions
- **M-COMM-16 · 二元局部可修复码的极小性 / Minimal binary locally repairable codes**（arXiv:2612.34451v1）：在嵌套支撑上拆分码重，把非零子字及其差的重量下界相加。 / Split weight on nested supports and add the minimum weights of the subword and difference.
  前提：二元线性码的非零重量在 lo 与 hi 之间，hi < 2lo / Enclose nonzero binary code weights in [lo, hi] with hi < 2lo
  失效边界：等号处无法得到严格矛盾 / Equality removes the strict contradiction
- **M-DSP-09 · 相位量化测向 / Phase-quantized MUSIC direction finding**（arXiv:2612.09644v1）：按带符号阵元差展开非对角协方差，用几何级数估计相量和。 / Expand off-diagonal covariance by signed lag and estimate phasor sums geometrically.
  前提：阵元数为正，相量模长为一 / Use a positive sensor count and unit phasors
  失效边界：相量等于一时须单列共振项 / Separate resonance at z = 1
- **M-SUBSP-10 · 随机 Tucker–TT 分解 / Randomized Tucker–TT SVD**（arXiv:2612.48340v1）：将残差写成正交补项与提升项，消去交叉项后取迹。 / Split off the orthogonal complement, cancel cross terms and trace the two energies.
  前提：列正交归一，即 QᵀQ=I / Require orthonormal columns QᵀQ=I
  失效边界：瘦矩阵一般不满足 QQᵀ=I / A thin basis need not span the ambient space
- **M-GSP-02 · Lanczos 低通滤波 / Lanczos low-pass filtering**（arXiv:2609.29086v3）：投影 Ritz 残差验证正交性，再按谱隙分拆高低频能量。 / Project the Ritz residual to test orthogonality and split energy across the spectral gap.
  前提：检查基矩阵的 Gram 矩阵为单位阵，谱隙为正 / Check an identity Gram matrix and a positive spectral gap
  失效边界：递推关系本身不保证正交归一 / A recurrence alone does not certify orthonormality
- **M-DSP-10 · 自回归窗的对称性 / Autoregressive KLT symmetries**（arXiv:2611.11624v2）：由滞后值的单射性恢复绝对距离，再用端点约束置换。 / Recover absolute distances from injective lag values and constrain permutations using the endpoints.
  前提：各滞后对应的协方差值互异 / Require distinct covariance values across lags
  失效边界：自然数单向减法会截断负差 / One-sided natural subtraction truncates negative lags
- **M-DATA-08 · 持续发布的隐私预算 / Continual f-DP composition**（arXiv:2612.46870v1）：零预算系数单列；其余情形加权两侧散度约束，用质量相等消去余项。 / Separate the zero coefficient, then weight both divergence constraints and cancel equal masses.
  前提：两侧事件总质量相同且 0≤k<1 / Match total event masses and keep 0≤k<1
  失效边界：权衡曲线的序与隐私等级的随机序需分别核对 / Check tradeoff order separately from stochastic level order
- **M-OPT-06 · 算子范数鲁棒回归 / Operator-norm robust LASSO**（arXiv:2612.33678v1）：先用三角不等式估计，再沿残差的反方向构造秩一算子取等。 / Apply the triangle inequality and attain equality with a rank-one map opposing the residual.
  前提：实内积空间，输出空间非平凡，半径为正 / Use real inner products, a nontrivial output and positive radius
  失效边界：零输入或零残差须单列 / Split off zero input and zero residual
- **M-SUBSP-11 · 对合代数的角逆 / Corner inverses in involution algebras**（arXiv:2611.14831v2）：分别代入 zx=f、xz=g，将 u=yz 的对合乘积化为已知投影。 / Keep zx=f and xz=g separate and reduce the star products of u=yz to projections.
  前提：核对支撑关系和 x、y 的 Gram 等式 / Check support relations and equal Gram products for x and y
  失效边界：角单位元在全环上未必可逆 / A corner unit may be singular in the ambient ring
- **M-SUBSP-12 · 星代数与张量分解 / Star-algebra tensor SVD**（arXiv:2610.40450v1）：由 (a* a)v=vc² 归纳处理幂次，对合时反转因子顺序。 / Iterate (a* a)v=vc² and reverse products under the involution.
  前提：检查两侧等距条件与中间因子的自伴性 / Check both isometries and a self-adjoint middle factor
  失效边界：不能交换相邻因子来消去它们 / Adjacent factors cannot be commuted for cancellation
- **M-SUBSP-13 · Krylov 收敛与谱乘积 / Krylov convergence via Laplace spectra**（arXiv:2610.14946v2）：在能量内积下逐对比较奇异值与谱因子，再相乘并单独处理末项。 / Compare singular values against spectral factors in the energy metric, multiply and isolate the last factor.
  前提：谱因子为正，乘积从下标零开始 / Require positive spectral factors and start products at zero
  失效边界：比较商之前必须先检查分母符号 / Establish denominator signs before comparing ratios
- **M-DATA-09 · 非扩张网络插值 / Nonexpansive network interpolation**（arXiv:2612.03560v1）：经邻近网点插入两段距离，在节点最大误差上加 2ρ。 / Route through a nearby node and add twice the covering radius to the largest node error.
  前提：有限 ρ 网覆盖非空输入集，两个映射均非扩张 / Cover a nonempty set with a finite rho-net and use two nonexpansive maps
  失效边界：欧氏分块能量不能换成乘积最大范数 / Euclidean block energy differs from the product max norm
- **M-HWCTRL-05 · 物理判据的代数化 / SeamForge physical criteria**（arXiv:2612.47360v1）：先隔离根式并检查余量符号，再平方；用指数切线估计黏度。 / Isolate the radical, check the slack before squaring and use an exponential tangent for viscosity.
  前提：剪切参数非负，黏度估计要求 1+βΔT>0 / Use nonnegative shear parameters and positive 1+βΔT for viscosity
  失效边界：分母非正时不能沿用倒数比较 / Reciprocal comparisons require positive denominators here
- **M-DATA-10 · 拜占庭梯度聚合 / Byzantine gradient aggregation**（arXiv:2612.46395v1）：围绕同一参考点展开裁剪均值，消去诚实项，再逐项估计剩余距离。 / Expand clipped means at a common center, cancel honest terms and estimate the remaining distances.
  前提：诚实样本非空，固定裁剪中心与半径 / Keep an honest sample and fix the clipping center and radius
  失效边界：追加样本与替换样本的分母不同 / Appending and replacing reports use different denominators
- **M-DATA-11 · 投影影响分数 / Sketched influence scores**（arXiv:2612.47336v1）：把分数平方和写成矩阵积，以 GᵀG=NF 化成查询向量的二次型。 / Write squared scores as a product and substitute GᵀG=NF to obtain a query quadratic form.
  前提：样本量为正，误差矩阵对称 / Require a positive sample count and a symmetric error matrix
  失效边界：提升算子中的广义逆与分数误差矩阵作用不同 / Distinguish the lifted inverse from the score error matrix
- **M-MIXPREC-05 · 二元超立方体量化 / Binary hypercube quantization**（arXiv:2612.46560v1）：展开平方损失，用 Gram 矩阵表示耦合项，用负的转置乘积表示局部场。 / Expand the square into Gram couplings and the local field −Wᵀt.
  前提：自旋取正负一，固定目标和合成矩阵 / Fix target and synthesis matrix and use unit binary spins
  失效边界：只在同一目标下比较自旋时消去常数 / Drop constants only across spins for the same target
- **M-DSP-11 · 二元序列的峰值旁瓣 / Binary sequence peak sidelobes**（arXiv:2612.28471v1）：只平移字符幂，保持相关窗口不回卷，再用端点约束控制二次式。 / Shift character powers without wrapping the correlation window and constrain the endpoint quadratic.
  前提：检查特征二、周期和移位范围 / Check characteristic two, the period and the lag range
  失效边界：整周期移位须单列，共振处不能约去零因子 / Separate full-period lags before canceling a resonant factor
- **M-COMM-17 · 列表估计与漏选质量 / List estimation and missed mass**（arXiv:2612.38721v1）：用分离性限制可覆盖点数，再与权重最大的 k 项比较。 / Limit coverage by separation and compare with the k heaviest hypotheses.
  前提：权重非负，候选数 M 满足 0<k<M / Require nonnegative weights and a list of size 0<k<M
  失效边界：零质量分区不定义条件密度 / Skip conditioning on zero-mass cells
- **M-COMM-18 · 隐蔽通信的模态功率 / Covert MIMO AWGN modal powers**（arXiv:2612.43298v1）：对各模态功率配方，保留平移常数，再用柯西不等式比较两路加权和。 / Complete the square per mode, retain the shift and compare weighted sums by Cauchy–Schwarz.
  前提：观测通道增益为正，块长为正 / Require positive observation gains and block length
  失效边界：涉及 n−1 的删码比例要求 n>1 / Expurgation with denominator n−1 requires n>1
- **M-COMM-19 · 二元码的分层构造 / Graded binary Construction X**（arXiv:2612.30175v1）：对每个非零列选一个取值为一的平移量，配对计数后对列求和。 / Translate each nonzero column by a point mapping to one, count the paired weights and sum over columns.
  前提：二元列保持加法，零方向需求为零 / Use additive binary columns with zero demand at the origin
  失效边界：平均条件只给必要的容量约束 / The average gives a necessary capacity condition only
- **M-COMM-20 · 网络编码与路由的共享容量 / Network coding and routing capacity**（arXiv:2612.40124v1）：固定其余输入，分别计数两向可区分的记录，再合并传输长度。 / Freeze other inputs, count distinguishable transcripts by direction and add their lengths.
  前提：定长记录，固定时序，零误差解码 / Fix transcript lengths and timing and require zero-error decoding
  失效边界：可变时序可能携带额外信息 / Variable timing can carry extra information
- **M-DSP-12 · sinc 核谱恒等式 / Sinc kernel spectral identities**（arXiv:2611.08401v1）：在首段把积分下限化为零，逐阶积分单项式并用阶乘递推。 / Set the lower limit to zero on the first interval, integrate monomials and recurse on factorials.
  前提：核的 p 次幂对应卷积下标 p−1 / Index the convolution for the pth kernel power by p−1
  失效边界：周期化之前先用普通卷积 / Use ordinary convolution before periodization
- **M-OPT-07 · 矩阵极小极大的鞍点 / Matrix CGMT saddle points**（arXiv:2612.44434v1）：依次对 v 取最大、u 取最小、t 取最大、s 取最小，用同一鞍点夹住各层值。 / Maximize over v, minimize over u, maximize over t and minimize over s using one saddle witness.
  前提：各层极值均取到，比较点跨纤维一致 / Require attained extrema and common comparison witnesses
  失效边界：交换内外极值次序需要额外依据 / Exchanging extrema needs a separate argument
- **M-HW-19 · 针轮调度的窗口容量 / Pinwheel scheduling windows**（arXiv:2612.45509v1）：按周期划分时隙，用块编号的单射性计数，再检查临界窗口。 / Partition slots by period, count via injective block indices and inspect critical windows.
  前提：周期为正，同一任务两次出场至少相隔一个周期 / Use a positive period and separate repeat appearances by at least one period
  失效边界：周期相同的任务仍须分别编号 / Equal periods do not identify agents

## Lean 4.36：从诊断找修复卡

- `unsolved goals; don't know how to synthesize placeholder`（68 次）：用显式 have 拆分子目标并标明实数/自然数类型转换，避免大证明块中串联匿名 ?_ 与 <;> ring。
- `type mismatch`（59 次）：对齐参数类型、强制转换与实例
- `maximum recursion depth has been reached`（21 次）：用有理整数次幂替代嵌套 Real.rpow，拆分过长 simp/field_simp 链，必要时局部使用官方守卫白名单内的 set_option maxRecDepth 20000 in。
- `unsolved goals`（10 次）：根据剩余目标调整策略
- `tactic failed`（9 次）：根据剩余目标调整策略
- `unknown module`（5 次）：在锁定依赖的工程中运行 lake env lean，并核对导入模块。
- `Lean 4.36.0 linter deprecation or renamed constant`（1 次）：先用 #check 确认 Lean 4.36.0 与当前 Mathlib 的现行名称，再整体替换弃用或重命名的常量与定理，避免 unknown identifier 与 linter 警告升级为错误。
- `tprod silently returns default value 1 for non-Multipliable family`（1 次）：先证 Multipliable（有限支集外欧拉积用 Real.log 级数 Summable 与 Real.hasProd_exp），再引用 tprod 乘法等式，避免把默认返回值 1 当作真实乘积。
- `official whole-package guard violation: encoding or import protocol`（1 次）：用 UTF-8 无 BOM 编写整包，一次提交 formalise。只导入 Mathlib，禁用 MethodLoop、Mathlib2、占位证明和 native_decide；逐条编号结论配 prove_claim_k、refute_claim_k 或 open。

## 按任务取回最小上下文

在仓库根目录运行；需要机器可读结果时加 `--format json`。

```sh
python -m method_loop query --action prove --query "hereditary_minimal_obstruction"
python -m method_loop query --action review --query "量词 边界"
python -m method_loop query --action formalise --query "Real.exp" --error "unknown module"
```
