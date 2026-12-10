# RSI-Math Method Loop

从论文里找出值得形式化的命题，再检验已有证明经验能否让下一道题更省。这里有两种可复用的成果：**审计语料提供待证题，Lean 库提供已证声明**。只有后者可以作为证明依赖。

| 你想做什么 | 从这里开始 |
|---|---|
| 挑一个可复算的命题 | [通过项与验算脚本](audits/verified_pass_claims.json) · [语料口径与数据字典](docs/AUDIT_CORPUS_REPORT.md) |
| 给新任务选验算方法 | [六方向审计卡](methods/audit_patterns.json) · [Schema](methods/audit_patterns_schema.json) |
| 检查双库是否值得用 | [消融协议与下一轮判据](docs/ABLATION_PROTOCOL.md) · [首轮逐题报告](experiments/round1_mvp/REPORT.md) |
| 把检索接入 forge | [移植步骤与验收](docs/PORTING_TO_RSI_MATH.md) · [双向检索器](method_loop/registry.py) |

## 两条链路在哪里相接

1. **审计 → 候选。** 106 篇的 223 条结论中，122 条标为 pass，79 条为待 Lean 核实线索，22 条不可测。通过项中 120 条有本地整次验证通过记录；80 条来自全部通过的论文，附实例和脚本。按 [manifest](audits/manifest.json) 的流水号关联结果。六张审计卡浓缩的是验算步骤与适用边界，不是论文问题列表。
2. **候选 → 证明。** 核对版本与前提，写出明确的 Lean 命题。在 [Lean 库](lean/MethodLoop/) 查相近声明并反查方法，或从卡点查[证明方法卡](methods/library.json)，再取回支撑引理。图论、编码、数论三条赛道各有一张锚定卡。
3. **证明 → 复用。** 新题先与直接 Agent 比较；小参数快筛帮助选择路径，最终由 Lean 判定。将通过复核的变体回流到原卡，保留逐题开销供下一轮决策。

## 首轮：六题都解出，G2 的总 Token 少了 17%

[Round 1 原始数据](experiments/round1_mvp/results.json)是同一组 [6 道微基准](benchmarks/blind_tasks.json)在 Lean 4.36.0 下的 18 次实测。G2 同时增加方法卡与快筛，因此差值不能单独归给方法卡。

| 配置 | 内核通过 | 总 Token | 秒/题 | 费用（USD） |
|---|---:|---:|---:|---:|
| G0 · 直接 Agent | 6/6 | 676.3K | 47.2 | 0.0253 |
| G1 · 加定理库 | 6/6 | 620.4K | 37.9 | 0.0227 |
| G2 · 再加方法卡和快筛 | 6/6 | 561.2K | 34.7 | 0.0199 |

这张表只计微基准。论文审计的[双端总账](audits/token_cost_summary.json)另算：OpenCode 对 105 篇记录 196.87M Token、$4.2863，篇均 $0.0408；AGY 只提供会话级 Token。[按篇 CSV](audits/token_cost_summary.csv) 不分摊 AGY 成本。

## 本地重建与验收

在仓库根目录操作。公开副本的验收需要 Python 3.10+、`jsonschema`（支持 Draft 2020-12）、Git 和能运行锁定 Lean 工具链的 elan/lake，不需要私有审计数据、模型账户或付费调用。

```sh
python -m unittest discover -s tests -v
```

持有原始工作区时才需重建。将下面的相对路径换成自己的只读来源目录（含 runs、state.json、token_usage.json 和 paper-audit-method-kit）：

```sh
python method_loop/curate_audits.py --source-dir ../audit-workspace
```

脚本只向本仓库写六个派生文件。缺失方向优先读来源目录的 data/tasks.json 或 tasks.json，否则查询固定的官方任务快照；需完全离线时加 `--offline`，无缓存的缺项保留 unknown。更新快照后应核对分母、方向分布及文档，再运行完整性测试。历史实验无需重新调用模型；归档提示和日志中的 `<repo>` 表示当时的仓库根目录。

## 发布边界

遵循[审计台公开标准](https://github.com/lizaixi01/paper-audit-desk/blob/main/AUDIT_STANDARD.md)。L0/L1 是待 Lean 核实线索，不代表论文有错。含此类记录的公开清单省去论文号和标题，只保留统计、方向和可用的官方提交入口；方法卡不摘录未确认反例。有限实例通过也不等于普遍命题已证。发布前检查整个待发布工作树，而不仅是新增 JSON，尤其是模型产生的日志。

[MIT License](LICENSE)
