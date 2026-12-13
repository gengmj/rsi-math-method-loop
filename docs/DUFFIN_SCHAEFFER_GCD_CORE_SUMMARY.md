# Duffin–Schaeffer GCD 图核心引理形式化摘要（arXiv:1907.04593v3）

本文件是对去标识形式化案例的公开摘要，只记录论文级方法、证明架构与可复用结论，不含任何本地环境、路径或账户信息。

## 1. 范围与统计

- 论文：Duffin–Schaeffer 型 GCD 图估计相关工作，`arXiv:1907.04593v3`。
- 本摘要聚焦五条核心引理：Lemma 6.7、Lemma 10.1、Lemma 8.5、Lemma 11.1、Lemma 11.2。
- 五条引理在 Lean 4.36.0 上 **5/5** 无 `sorry` 完整闭合，经内核检查仅依赖 `propext`、`Classical.choice`、`Quot.sound`，无额外公理。
- 对应三张可复用方法卡：`M-NT-06`（欧拉积可乘性）、`M-GRAPH-03`（低度点删点与转置剥离）、`M-GRAPH-04`（划分示性求和与鸽巢取块）。

## 2. 五条引理的证明架构

| 引理 | 数学作用 | 关键 Lean 骨架 | 方法卡 |
|---|---|---|---|
| Lemma 6.7(d) | 有限支集外欧拉积的对数级数 `Summable`，推出 `Multipliable` 与严格正性 | `primeFactors_summable_log` → `primeFactors_multipliable` → `primeFactors_tprod_pos` | `M-NT-06` |
| Lemma 11.1 | 对无限素因子索引集做单素数插入拆积，保持乘积等式 | `specialGraph_tprod`（`Equiv.Set.insert` 拆积） | `M-NT-06` |
| Lemma 10.1 | 加权二部图删低度顶点，用 Bernoulli 不等式保持高次幂质量不减 | `deletion_numeric`、`delete_low_left`（`one_add_mul_le_pow`） | `M-GRAPH-03` |
| Lemma 8.5 | 通过转置对合一次性复用左右两侧剥离证明 | `transposeGraph` + `Nat.strong_induction_on` | `M-GRAPH-03` |
| Lemma 11.2 | 有限划分的示性函数求和等于总边权，鸽巢取出正密度见证块 | `partition_indicator_sum` → `partition_edgeMass`（`Finset.exists_le_of_sum_le`） | `M-GRAPH-04` |

### 2.1 数论侧：有限支集外欧拉积

先由“顶点集为有限正整数集”推出除有限个素数外指数全为 0。取 `Real.log` 后，用 `0 < log((1-x)⁻¹^k) ≤ 2kx` 与 `Real.summable_nat_rpow_inv` 证明对数级数 `Summable`，再由 `Real.hasProd_exp` 得到 `Multipliable` 与严格正性。关键点是：**不先证 `Multipliable` 就直接引用 `tprod`，Mathlib 会静默返回默认值 `1`，造成 `junk_values` 漂移并阻断后续比值消元。**

### 2.2 图论侧：删点、转置与强归纳

删单点引理 `edgeMass_erase_left` 只对左侧书写，用 Bernoulli 不等式 `one_add_mul_le_pow` 证 `(1 + x/k)^k ≥ 1 + x`，保证高次幂质量在删低度点后不降。再构造对合转置图 `transposeGraph`，把右侧情形归约回左侧，避免左右重复代码。终止性由 `|V| + |W|` 上的强归纳 `Nat.strong_induction_on` 一次闭环。

### 2.3 划分侧：示性求和与鸽巢取块

用互不相交覆盖给出逐点示性函数求和恒等于 1（`partition_indicator_sum`），从而总边权等于全部诱导块边权之和；再由 `Finset.exists_le_of_sum_le` 一次取出正边权见证块 `(i, j)`，配合子集质量单调性得到 `1/(IJ)` 比例的密度与质量界。该模板兼容允许空块的印刷版划分定义。

## 3. 通用证明流水线

1. 用有限顶点/素数集排除无限支集，把“除有限个外为 0”显式化。
2. 对数化把乘积化为求和，借助 `rpow` 尾部 `Summable` 建立收敛。
3. 由 `Real.hasProd_exp` 回到乘积并同时得到严格正性。
4. 图侧先删低度点（Bernoulli 保质量），再用转置对合复用，最后强归纳终止。
5. 划分侧用示性求和等式加鸽巢取块，一步锁定正密度见证。

## 4. A/B 实测与轻量动态上下文的工程启示

针对“整库注入上下文”与“按需精简上下文”的 A/B 对照，本案例给出的工程启示是：

- **按需检索优于整库注入**：在 `≤ 5 KB` 预算内只保留 Top 3–4 方法卡、Top 4 语义漂移防线卡、Top 3 调试层修复卡与 3 行官方整包铁律，即可覆盖上述五条引理的决策要点，显著减少无关卡带来的 token 膨胀与误用。
- **关键词 + 领域打分**：按查询关键词与领域（graph / nt / alg / seq / other）对卡打分，优先命中欧拉积、删点、划分等骨架，而非按清单平铺。
- **硬字节上限**：输出必须以 UTF-8 字节数严格 `≤ 上限`，防止上下文随卡片增长而失控。
- **两道防线复用**：`junk_values` 防线卡拦截 `tprod` 默认值陷阱，`quantifier_mismatch` 防线卡拦截“固定参数渐近冒充慢增长量词”，与数论/图论方法卡形成互补。

对应实现为仓库内轻量按需上下文构建模块，按上述分层组装并强制字节上限，测试断言在默认 `5000` 字节预算下仍能命中关键方法卡与防线卡。

## 5. 审计边界

- 全部无条件证明均在 Lean 4.36.0 下通过内核检查，公理足迹限于 `propext`、`Classical.choice`、`Quot.sound`。
- 本摘要只描述论文级方法与结果，不包含路径、账户或凭据等本地信息。
