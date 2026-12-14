# RSI-Math Method Loop · 定理库、Agent 记忆与语义审计语料

## 这个库到底用来干什么？

把数学审计中可公开、可复现的成果变成下一次任务能直接使用的资产，核心用途有四项：

1. **公共 Lean 定理库**：Lean **v4.36.0** 下，本地用 `import MethodLoop` 复现证明；向官方提交时借鉴声明与证明骨架，并内联所需辅助引理。
2. **Agent 方法与调试记忆外挂**：`methods/` 保存建模、证明、二审与报错修复经验；`skills/lean-audit-memory/` 可挂载或作为上下文读取，CLI 支持检索。
3. **自然语言 ↔ Lean 4 配对语料库**：`corpus/` 使用 **equivalent / drifted / inconclusive** 三态标签，为下游语义审计门禁评测、未来 SFT/RL 后训练提供分层底座。**编译通过不等于语义忠实**，作者编写的种子也不是独立人类金标。
4. **真实审计与消融实测账本**：保留真实论文审计、G0/G1/G2 六题实测和移植文档，供复现与向 RSI-Math 迁移。历史报告为 **106 篇**快照；当前公开清单为 **166 篇**，两个时间截面不可混算。

对应的四层资产是 **Lean 内核层**（`lean/`）、**记忆层**（`methods/`、`knowledge/`、`skills/`）、**语料与回归层**（`corpus/`、`benchmarks/`）和 **证据层**（`audits/`、`experiments/`）。`method_loop/` 为各层提供检索、诊断和验收入口。

## 官方审计包：一次提交，平台复核（2026-12-12）

- **逐条覆盖整篇论文**：每条编号结论写成 `def claim_k : Prop := …`，或在 `skipped` 点名并说明具体原因。漏一条整包退回。全部跳过时用 `claims: []`，不交 Lean 文件。
- **证明、证伪或登记未解**：同文件附 `prove_claim_k` 或 `refute_claim_k`，最多一个；未附证则用至少 15 个非空白字符的 `open` 说明卡点和已试反例，且未解数不超过命题总数的三分之一。版本由领取时记录，提交上报 `--model` / `--effort`，未解可用 `stuck` 登记；命题冻结后，原形式化者可补交 `prove` / `refute`。
- **忠实于印刷版**：有限特例不能替代全称命题 `∀`。按 `as_printed` 保留漏项和错误常数，疑似笔误单独写进 `plain`。官方输入只导入 Mathlib，不得导入 `MethodLoop`、`MethodLoop.*` 或 `Mathlib2.*`。

官方不再收人工 `review`、单独第二版或 `equiv`。CI 的 `desk-ai` 去注释盲审，只看 LaTeX 和纯 Lean，独立 readback 并核对八项 Checklist；随后盲写第二版，成立和证伪都须通过内核 `↔` 等价。平台另有异构双模型 `differ` 仲裁、按原文 Python 重算和 `misformal` 举报。本仓负责**生成侧事前防漂移、内联复用和 NL ↔ Lean 语义评测**；本地 `query --action review` 用于提交前自检与 `misformal` 巡检。

## 这个库里到底有什么内容？

以下是本轮建库时的真实规模；机器可读最新值见 `knowledge/catalog.json` 与 `corpus-stats`。

| 目录 | 内容与规模 | 适用人群 / 调用方式 |
|---|---|---|
| [lean/](lean/) | 5 个公共模块，37 个 theorem、13 个 def；锁定 v4.36.0 | `import MethodLoop`；[HarvestedLemmas](lean/MethodLoop/HarvestedLemmas.lean) 提供折叠、加性分解、尺度刚性和有限计数引理 |
| [methods/](methods/) | 31 张证明方法卡、30 条独立认证 Mathlib 引理、16 张建模卡、15 张语义二审卡、9 张报错修复卡，另有 6 张历史审计模式卡及各自 Schema | Agent：`query` 检索方法卡；`compact_context` 同时检索认证引理 |
| [corpus/](corpus/) | 60 对：37 equivalent、21 drifted、2 inconclusive；覆盖全部核心 theorem 和 7 类漂移 | 读取 JSON，按家族切分；用 `corpus-check` 检查 37 条种子锚点及 23 条独立探针的编译与公理依赖 |
| [knowledge/](knowledge/) | 1 份自动目录及 Schema，含公共签名、卡片规模、方向计数和 paired_corpus 摘要 | 程序接入：读取 `catalog.json`，用 `export-skill` 重建 |
| [skills/](skills/) | 1 个 `lean-audit-memory` Skill，确定性导出 | Codex / OpenCode / AGY：挂载目录或直接引入 `SKILL.md` |
| [audits/](audits/) | 166 篇公开审计记录、通过项索引、Token / 费用账本与优化对照；调试快照 496 份产物、125 份编译通过 | 复现者：以原始 JSON 为准；待核线索只能作匿名统计 |
| [benchmarks/](benchmarks/) | 6 道微基准、6 道[冒烟回归](benchmarks/signed_fail_regression_tasks.json)、6 道[多步硬回归](benchmarks/hard_regression_tasks.json) | 冒烟集快速检查诊断；硬回归重放多步证明的失败与修复。均为已见题，无需 Mathlib |
| [experiments/](experiments/) | Round 1 六题 × G0/G1/G2，共 18 次实测及 Lean 产物、6 条回写记录 | 复现者：查 `round1_mvp/results.json` 连接证明与成本 |
| [method_loop/](method_loop/) | 检索、诊断、失败草稿合成、导出、同步与语料检查工具 | 工程接入：`python -m method_loop --help` |
| [docs/](docs/) | 全景导览、历史审计口径、消融协议、RSI-Math 移植说明 | 合作者：从 [REPO_GUIDE.md](docs/REPO_GUIDE.md) 开始 |

**能直接用**：公共 Lean 声明、脱敏方法卡、Agent Skill、带用途限制的配对语料。`Sub.S0.solution` 是提交产物名，不能从 `MethodLoop` 导入。**仅作待核统计线索**：未经 Lean L2 确认的 L0/L1 记录；有限实例通过也不代替一般证明。**绝不公开**：未确认论文的点名错误指控、原文片段、反例细节、未确认脚本、本机隐私路径和凭证。

### 语料标签怎么用？

| 三态 | 当前数量 | 权威度与用途边界 |
|---|---:|---|
| `equivalent` | 37 | `lean_kernel_and_authored_seed`：内核验证 Lean 证明，文字对齐由语料作者标注；只作已见种子锚点 |
| `drifted` | 21 | `deidentified_synthetic_probe`：原创教学探针；代码全部可编译，但不能忠实表达目标，只作 R1 Gate 1 评测 |
| `inconclusive` | 2 | 缺少上下文或约定；代码可编译仍须隔离，交人工裁定，不自动入训练库 |

全部 60 条均为 `seen_debug_or_seed`，没有未见留出集或独立双人裁定金标。按 `family_id` 整组切分；关联引理和同源变体不能跨训练 / 评测集合。`lean_module` 用模块名与声明全名锚定种子，种子的 `lean_code` 保存完整签名；探针保存独立完整片段，每条在新进程编译，不写入公共命名空间。详见[语料规范](docs/REPO_GUIDE.md)。

## 常用 CLI

在仓库根目录运行；本轮验收环境为 Python 3.13、`jsonschema`、Git 和仓库锁定的 Lean / Lake。不要运行 `lake update`。

```sh
python -X utf8 -m method_loop query --action prove --query "hereditary_minimal_obstruction"
python -X utf8 -m method_loop query --action review --query "量词 边界" --format json
python -X utf8 -m method_loop corpus-stats
python -X utf8 -m method_loop corpus-stats --format md
python -X utf8 -m method_loop corpus-check
python -X utf8 -m method_loop card-telemetry --format md
python -X utf8 -m method_loop package-check --meta formal.json --lean claims.lean --no-compile
python -X utf8 -m method_loop diag candidate.lean --expected-type "∀ n : Nat, n + 0 = n" --state-file diag-state.tmp
python -X utf8 -m method_loop fail-synth --out-dir lean/.lake/rsi-drafts
python -X utf8 -m method_loop ingest --submissions-dir ../lean_submissions
python -X utf8 -m method_loop export-skill
python -X utf8 -m method_loop verify
python -X utf8 -m method_loop sync --source-dir ../audit-workspace --offline
```

`query --action` 支持 `formalise / review / prove / refute`，用 `--error` 加入编译诊断。`corpus-stats` 只统计；`corpus-check` 检查 Schema、家族边界、脱敏、源码签名，构建公共模块并实际逐条编译探针、审查公理依赖。`export-skill` 只进行结构校验与确定性导出；完整验收仍须运行 `corpus-check` 和 `verify`。`ingest` 用于持有本地审计产物时回流；它不自动授权样本入训练集。

`diag` 返回错误位置、待解目标和建议动作；`--no-compile` 只做文本预检。`fail-synth` 默认按 `audits/debug_layer_stats.json` 的聚合计数排列原创草稿，隐私扫描零命中后才写盘，仍需人工签字。

`package-check` 检查整包结构、提交文本守卫；去掉 `--no-compile` 后还检查每条命题和附带证明的类型及公理。仓库自带的是 Lean Core 工程；真编译官方包时，用 `--lean-dir` 指向已有 Mathlib 的 Lean v4.36.0 Lake 工程。全跳过时只传 `--meta`。本地通过后仍需对照原文核对编号覆盖与语义，等待官方复核。

`card-telemetry` 当前有 2/18 张证明卡有命中记录：`M-GRAPH-01` 17 次命中、16 次通过、1 次失败；`M-GRAPH-02` 15 次命中、15 次通过。两张卡共 32 次卡片命中；同一任务可使用多张卡，不能把命中数当作独立任务数。

**挂载到 Codex / OpenCode / AGY**：将整个 `skills/lean-audit-memory` 目录加入客户端技能目录，或直接引入其中的 `SKILL.md`。执行 CLI 时仍以本仓库为工作目录。

### v4.1：按数学概念检索最小上下文

```sh
python -m method_loop.compact_context --query "Bellman contraction fixed point error" --json
python -m method_loop.compact_context --query "Frobenius matrix perturbation" --no-protocol
python -m method_loop.compact_context --query "Hedge regret potential" --harvested-json external_lemmas.json
```

默认先规范化 LaTeX、数学符号和英文词形，以库内 IDF 初筛，再对候选做概念簇一致性重排；低置信查询拒答。默认过程离线、确定性，不启动外部重排进程。`--legacy-v3` 保留原检索策略，不自动加载公共引理池。

Python 可传 `build_context_bundle(query, reranker=callback)`：回调接收 `(query, candidates)`，返回按优先级排列的候选 `key` 列表，未列项保持原相对顺序。候选包含来源、ID、得分、概念簇、命中词和数学内容；只能重排已通过置信门控的候选，不能添加条目或绕过字节预算。

CLI 的 `--rerank-cmd 'python rerank.py'` 以 JSON 标准输入传递 `{"query": ..., "candidates": [...]}`，要求标准输出 `{"order": ["source:id", ...]}`。命令不经 shell 执行，超时为 30 秒；未知或重复候选、命令失败、无效输出均报错。启用外部命令前，调用方应确认查询与候选内容可以交给该进程。

公共池是 `methods/certified_mathlib_lemmas.json`，由配套 Schema 限定字段；显式传入 `--harvested-json` 时替换公共池。30 条代码片段记录 Lean v4.36.0 下的独立 Mathlib 认证与公理依赖，使用时需要 `import Mathlib`。它们不加入 `lean/`，本仓 Lean Core 工程仍为零外部依赖。

概念簇和符号映射是检索启发式：同簇不保证证明成分可迁移，数学下标也可能被误作范数记号。命中后仍需核对前提与结论。历史卡 `M-PROB-02` 中的 `audit_KL_nonneg`、`audit_protocol_composition` 仅为保留的外部引用，不在这 30 条认证池中，也不是本仓 Core 编译验收的声明。

本轮新增优化、强化学习、机制设计、在线优化、摊还与随机算法、通信复杂度六张卡。为避免 ID 重复，原「测试族限制与高阶关系降阶」由 `M-ALG-01` 迁至 `M-REL-01`，原「有限和的秩上界」由 `M-ALG-02` 迁至 `M-LINALG-01`；原内容保持，新 `M-ALG-01/02` 分别用于摊还与随机算法、通信复杂度。按旧 ID 保存的引用需按此映射更新。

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

未获 Lean 确认的 L0/L1 fail 只作待核实线索：不发布原文、反例、脚本或本机路径。含 fail 的论文在公开清单中匿名汇总。有限实例验算通过不能代替一般性证明；详见[历史 106 篇审计快照口径](docs/AUDIT_CORPUS_REPORT.md)、[消融协议](docs/ABLATION_PROTOCOL.md)与[全景维护导览](docs/REPO_GUIDE.md)。上方自动指标区直接对应当前优化对照 JSON，人工编辑须保留标记与表格。

[MIT License](LICENSE)
