# RSI-Math Method Loop · Lean 审计记忆

把每次论文审计、Lean 4 形式化、二审和证明／证伪沉淀为自己的知识资产：公共 Lean 定理库、四类方法与调试卡片，以及 Agent 可直接读取的 [Memory Skill](skills/lean-audit-memory/SKILL.md)。

```mermaid
flowchart LR
    A[论文审计] --> B[提取命题与边界] --> C[Lean 形式化]
    C --> D[编译与语义二审] --> E[证明或证伪]
    E --> F[可导入的公共声明]
    D --> G[脱敏方法与调试卡]
    F --> H[知识目录与 Agent Skill]
    G --> H
    H -->|为下一题检索引理与失效边界| B
```

## 自有知识资产总览

| 资产 | 何时使用 |
|---|---|
| [公共 Lean 定理与定义](lean/MethodLoop/) | 用 `import MethodLoop` 引入已编译声明。单次提交的 `Sub.S0.solution` 不能从本库导入。 |
| [方法与调试卡](methods/) | 建模查符号，二审查语义偏移，证明或证伪查前提与失效边界，编译失败查修复卡。历史审计卡单列归档。 |
| [机器可读总目录](knowledge/catalog.json) | 按模块取签名，按方向查审计覆盖，读取当前各库规模。 |
| [Agent Memory Skill](skills/lean-audit-memory/SKILL.md) | 直接读取确定性生成的引理与经验索引。 |
| [训练快照](audits/debug_layer_stats.json) | 查看编译、二审、提交及检索命中计数；快照与实时库规模分开统计。 |

## 三步复用

在仓库根目录运行。环境：Python 3.10+、`jsonschema`、Git 和仓库锁定版本的 Lean / Lake。

1. **查**：`python -m method_loop query --action prove --query "hereditary_minimal_obstruction"`。可改用 `formalise`、`review` 或 `refute`；加 `--error` 查询编译诊断，加 `--format json` 供程序读取。
2. **回流**：持有本地 Lean 产物时运行 `python -m method_loop ingest --submissions-dir ../lean_submissions`。只需从公开资产重建目录和 Skill 时运行 `python -m method_loop export-skill`。
3. **验收**：`python -m method_loop verify` 检查卡片 Schema、公开树脱敏、历史指标与 Lean 编译／公理依赖。

**挂载到 Codex / OpenCode / AGY**：将整个 `skills/lean-audit-memory` 目录加入客户端配置的技能目录，或直接把其中的 `SKILL.md` 作为任务上下文引入。执行检索命令时仍以本仓库为工作目录。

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

## 公开边界与同步

用 `python -m method_loop sync --source-dir ../audit-workspace --offline` 从只读来源重建快照并运行门禁，不推送。只有显式传入 `--push` 才会进入发布流程。

未获 Lean 确认的 L0/L1 fail 只作待核实线索：不发布原文、反例、脚本或本机路径。含 fail 的论文在公开清单中匿名汇总。有限实例验算通过不能代替一般性证明；详见[审计语料口径](docs/AUDIT_CORPUS_REPORT.md)与[消融协议](docs/ABLATION_PROTOCOL.md)。

[MIT License](LICENSE)
