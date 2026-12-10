# RSI-Math Method Loop

从论文里找出值得形式化的命题，再检验已有证明经验能否让下一道题更省。这里有两种可复用的成果：**审计语料提供待证题，Lean 库提供已证声明**。只有后者可以作为证明依赖。

| 你想做什么 | 从这里开始 |
|---|---|
| 挑一个可复算的命题 | [通过项与验算脚本](audits/verified_pass_claims.json) · [语料口径与数据字典](docs/AUDIT_CORPUS_REPORT.md) |
| 引用已编译的引理 | [AuditedTheorems](lean/MethodLoop/AuditedTheorems.lean)：有界见证、码重、自相关、匹配计数、测试族限制与有限和秩界。导入 `MethodLoop`，用 `MethodLoop.AuditedTheorems.<定理名>` 引用。 |
| 给新任务选验算方法 | [六方向审计卡](methods/audit_patterns.json) · [Schema](methods/audit_patterns_schema.json) |
| 检查双库是否值得用 | [消融协议与下一轮判据](docs/ABLATION_PROTOCOL.md) · [首轮逐题报告](experiments/round1_mvp/REPORT.md) |
| 把检索接入 forge | [移植步骤与验收](docs/PORTING_TO_RSI_MATH.md) · [双向检索器](method_loop/registry.py) |

## 两条链路在哪里相接

1. **审计 → 候选。** 首版快照中，106 篇的 223 条结论中，122 条标为 pass，79 条为待 Lean 核实线索，22 条不可测。通过项中 120 条有本地整次验证通过记录；80 条来自全部通过的论文，附实例和脚本。账本中的 P 编号是已有计费但尚无审计结果的任务，不计入论文结论统计。其余记录按 [manifest](audits/manifest.json) 的流水号关联结果。六张审计卡浓缩的是验算步骤与适用边界，不是论文问题列表。
2. **候选 → 证明。** 核对版本与前提，写出明确的 Lean 命题。在 [Lean 库](lean/MethodLoop/) 查相近声明并反查方法，或从卡点查[证明方法卡](methods/library.json)，再取回支撑引理。三条赛道的锚定卡与专题方法卡均链接到具体声明。
3. **证明 → 复用。** 新题先与直接 Agent 比较；小参数快筛帮助选择路径，最终由 Lean 判定。将通过复核的变体回流到原卡，保留逐题开销供下一轮决策。


## 官方 Lean 产物如何回流

- [建模卡](methods/formalisation_patterns.json)记录已编译的 Prop 建模约定、边界条件与 Mathlib 映射；编译通过不代表论文命题为真。
- [修复卡](methods/error_fix_cards.json)按规范化诊断检索。只有失败代码发生变化且后续版本通过守卫和编译，才写入修复提示或增加命中数。
- [证明方法卡](methods/library.json)用 `official:<动作>:<冻结目标>` 区分官方证明变体。`Sub.S0.solution` 是该提交单独编译时的声明，不是可从 MethodLoop 导入的公共引理。

同步只自动发布经过门禁的卡片数据；首次安装的代码及 schema 应先评审入库。

## 首轮：六题都解出，G2 的总 Token 少了 17%

[Round 1 原始数据](experiments/round1_mvp/results.json)是同一组 [6 道微基准](benchmarks/blind_tasks.json)在 Lean 4.36.0 下的 18 次实测。G2 同时增加方法卡与快筛，因此差值不能单独归给方法卡。

<!-- AUTO_METRICS_START -->

| 配置 | 内核通过 | 平均步数 | 总 Token | 秒/题 | 费用（USD） |
|---|---:|---:|---:|---:|---:|
| G0 · 直接 Agent | 6/6 (100%) | 11.7 | 676.3K | 47.2s | $0.0253 |
| G1 · 加定理库 | 6/6 (100%) | 10.8 (-7.7%) | 620.4K (-8.3%) | 37.9s (-19.7%) | $0.0227 (-10.3%) |
| G2 · 再加方法卡和快筛 | 6/6 (100%) | **10.0 (-14.5%)** | **561.2K (-17.0%)** | **34.7s (-26.5%)** | **$0.0199 (-21.3%)** |

百分比为相对 G0 的变化，按表中显示精度计算；未舍入值的变化见 [JSON](audits/optimization_comparison.json)。

### 真实论文审计：接入方法库前后

| 配置 | 篇数 | 平均步数 | 篇均 Token | 篇均耗时（秒） | 篇均费用（USD） |
|---|---:|---:|---:|---:|---:|
| 基线组（未启用或无记录） | 111 篇 | 23.0 | 1,838,428 | 162.2s | $0.0404 |
| 方法库优化组（方法卡 + AST 防空跑） | 55 篇 | 22.6 (-1.9%) | 1,435,650 (-21.9%) | 222.8s (+37.4%) | $0.0342 (-15.4%) |

按有记录的篇目分别取均值；步数、Token、费用仅计 OpenCode。耗时优先采用实测，旧记录使用账本首末时间差。耗时均值排除非正值及超过全样本稳健上界的记录；各组剔除数、中位数和有效篇数见 JSON；两组差异不等于方法库的因果收益。

<!-- AUTO_METRICS_END -->

## 本地重建与验收

在仓库根目录操作。公开副本的验收需要 Python 3.10+、`jsonschema`（支持 Draft 2020-12）、Git 和能运行锁定 Lean 工具链的 elan/lake，不需要私有审计数据、模型账户或付费调用。

```sh
python -m unittest discover -s tests -v
```

持有原始工作区时才需重建。将下面的相对路径换成自己的只读来源目录（含 runs、state.json、token_usage.json 和 paper-audit-method-kit）：

```sh
python method_loop/sync_and_push.py --source-dir ../audit-workspace --offline
```

默认只重建公开快照、更新两张表并运行测试，不提交或推送。审核后去掉 --offline 并显式加 --push，才允许向指定仓库 main 发布。缺失方向优先读来源目录的 data/tasks.json 或 tasks.json，否则查询固定的官方任务快照；需完全离线时加 `--offline`，无缓存的缺项保留 unknown。更新快照后应核对分母、方向分布及文档，再运行完整性测试。历史实验无需重新调用模型；归档提示和日志中的 `<repo>` 表示当时的仓库根目录。

## 发布边界

遵循[审计台公开标准](https://github.com/lizaixi01/paper-audit-desk/blob/main/AUDIT_STANDARD.md)。L0/L1 是待 Lean 核实线索，不代表论文有错。含此类记录的公开清单省去论文号和标题，只保留统计、方向和可用的官方提交入口；方法卡不摘录未确认反例。有限实例通过也不等于普遍命题已证。发布前检查整个待发布工作树，而不仅是新增 JSON，尤其是模型产生的日志。

[MIT License](LICENSE)
