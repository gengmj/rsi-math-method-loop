# Duffin–Schaeffer 17/29 GCD 图压缩引擎形式化摘要（arXiv:1907.04593v3）

本文是去标识形式化案例的公开复盘，只记录论文级方法、证明架构、可复用结论与真实发现的论文瑕疵，不含任何本地环境、路径、账户或用户名信息，数据均来自公开论文与可复现的内核检查。

## 1. 范围与总体统计

- 论文：Duffin–Schaeffer 型 GCD 图相关工作，`arXiv:1907.04593v3`。
- 全篇声明覆盖：**29/29** 条编号声明全部编入审计包并通过编译。
- 核心引擎：**17/29** 条属于 GCD 图压缩引擎的核心声明在 Lean 4.36.0 上完整闭合，**无 `sorry`**。
- 规模：核心引擎证明约 **3,839 行** Lean 源码。
- 公理足迹：经内核 `#print axioms` 检查，仅依赖标准三公理 `propext`、`Classical.choice`、`Quot.sound`，无额外公理。
- 训练沉淀：本轮实战累计采集 **150 条真实 Lean 4.36.0 编译器报错**，用于调试层修复卡的训练与排序。

## 2. 核心 GCD 图压缩引擎架构

引擎把 GCD 图上的稠密/稀疏结构压缩为可计数的有限图对象，主要沿四条主线展开：

| 主线 | 数学作用 | 关键 Lean 骨架 | 方法卡 |
|---|---|---|---|
| 欧拉积可乘性 | 有限支集外欧拉积的对数级数 `Summable`，推出 `Multipliable` 与严格正性 | `primeFactors_summable_log` → `primeFactors_multipliable` → `primeFactors_tprod_pos` | `M-NT-06` |
| 低度点剥离 | 删低度顶点，用 Bernoulli 不等式保持高次幂质量不减，并以转置对合复用 | `deletion_numeric`、`delete_low_left`、`transposeGraph` | `M-GRAPH-03` |
| 划分求和 | 示性函数求和等于总边权，鸽巢取出正密度见证块 | `partition_indicator_sum` → `partition_edgeMass` | `M-GRAPH-04` |
| 切片尾和 | 用纯有理几何权 `(31/32)^d` 替代分数次幂，避免 `Real.rpow` 深递归 | `unbalanced_cross`、`unbalanced_transpose` | `M-GRAPH-05` |

在切片与稠密子图提取阶段，进一步采用：

- **小集合边质量剥离**：对顶点总数做强归纳，剥离出满足小集合边上界的子图（Lemma 11.5/11.6）。
- **近阶五类边分解**：把主边集拆为中央核心与少量邻阶特殊图，用加权 AM-GM/幂次比较保证至少一个候选保持或提升质量（Lemma 12.2/14.1）。

对应方法卡 `M-GRAPH-06`。解析数论侧的有限倒数平方尾和与巨幂预算见 `M-NT-07`。

## 3. 通用证明流水线

1. 用有限顶点/素数集排除无限支集，把“除有限个外为 0”显式化。
2. 对数化把乘积化为求和，借助 `rpow` 尾部 `Summable` 建立收敛，再由 `Real.hasProd_exp` 回到乘积并得到严格正性。
3. 图侧先删低度点（Bernoulli 保质量），再用转置对合复用，最后强归纳终止。
4. 划分侧用示性求和等式加鸽巢取块，一步锁定正密度见证。
5. 切片尾和优先使用有理几何权与整数次幂，规避分数次幂触发的深递归与类型不匹配。
6. 有限尾和 `∑ 1/n^2` 用 `1/n^2 ≤ 1/(n-1) - 1/n` 配合 `Finset.sum_Ico` 裂项；巨幂比较降到指数层用 `pow_le_pow_right₀`，绝不展开巨数。

## 4. Lean 调试层训练沉淀

本轮 150 条真实编译器报错按签名聚类，形成可复用的调试层修复卡，其中高 `hit_count` 的典型模式包括：

- `EF-UNSOLVED-GOALS-PLACEHOLDER`（68 次）：`unsolved goals / don't know how to synthesize placeholder`，用显式 `have` 拆分子目标并标明实数/自然数类型转换。
- `EF-HISTORY-TYPE-MISMATCH`（59 次）：`type mismatch`，对齐参数类型、强制转换与实例。
- `EF-MAX-REC-DEPTH`（21 次）：`maximum recursion depth has been reached`，用有理整数次幂替代嵌套 `Real.rpow`、拆分过长 `simp`/`field_simp` 链。
- `EF-UTF8-PACKAGE-PROTOCOL`：整包编码与导入协议守卫。

这些卡片按关键词与 `hit_count` 优先召回，在 `≤ 5 KB` 的轻量上下文预算内即可覆盖最常见的调试决策点。

## 5. 发现的两处真实论文瑕疵

形式化过程中发现两处公开可复现的论文瑕疵，均按 `as_printed` 原则保留并在 `plain` 或反例中标注：

1. **Lemma 12.1 漏写 `δ > 0`**：印刷版未显式声明正密度前提，导致退化参数下命题失去意义；形式化时补回 `δ > 0` 并在 `plain` 标注原缺口。
2. **Section 14 末句 `k+1` 笔误**：末句指标写为 `k+1`，与上下文一致推导不符；按最小合法参数可直接构造 `refute_claim_k` 定位该笔误。

上述两类分别对应语义漂移防线卡 `RF-OMITTED-NONTRIVIAL-HYPOTHESIS` 中的“漏写非平凡前提”与“印刷显式常数/指数笔误”两种处理路径。

## 6. 审计边界

- 全部闭合证明均在 Lean 4.36.0 下通过内核检查，公理足迹限于 `propext`、`Classical.choice`、`Quot.sound`。
- 本摘要只描述论文级方法与结果，不包含路径、账户或凭据等本地信息；公开库严格脱敏。
- “29/29 声明编入”表示全部声明进入审计包并通过编译，“17/29 无 `sorry`”特指核心 GCD 图压缩引擎，两者统计口径不同，不混用。
