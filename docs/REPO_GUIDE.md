# 仓库全景导览与配对语料规范

## 1. 位置与上下游

本仓库把审计中可公开复用的结果沉淀为四类资产：Lean 证明、方法与调试记忆、自然语言 ↔ Lean 语义配对、可复现实测账本。

- **上游 `paper-audit-desk`**：提供任务、审计标准、官方提交记录与 CI 托管的 `desk-ai`。本仓库服务于生成侧：事前防漂移、提供可内联的证明骨架以及 NL ↔ Lean 语义评测语料。整理器只投影允许公开的字段，不执行来源脚本。
- **本仓 `rsi-math-method-loop`** 有四层：内核层 `lean/` 提供可导入证明；记忆层 `methods/` 提供经验索引，`knowledge/` 与 `skills/` 提供可重建的消费接口；语料与回归层 `corpus/`、`benchmarks/` 提供配对与重放题；证据层 `audits/`、`experiments/` 保存统计与实测账本。`method_loop/` 串接各层。
- **下游 `RSI-Math`**：可挂载记忆、导入引理或消费语料来构建语义审计门禁；移植细节见 [PORTING_TO_RSI_MATH.md](PORTING_TO_RSI_MATH.md)。没有在本轮开展外部训练，也没有测得新的下游泛化收益。
- **SOP 3.1 / `LEAN-NL-01`**：本轮 `R1_T01_v1` 建立 R1 Step 1 的建库底座。语料可支持后续自然语言→Lean 对齐、Lean→自然语言逆向解释以及语义门禁评测。任务单引用的提案、独立审查交接单与 `AUDIT_STANDARD.md` 未包含在当前检出树中，本导览不声称对其逐行复核；公开边界按任务单和本仓现有合规门禁落实。公开标准链接见历史审计报告。

### 整篇审计包如何交接（2026-12-12）

1. 按领取版本盘点论文编号结论：每条写为 `def claim_k : Prop := …`；仅在 Mathlib 缺少所需定义时，才可在 `skipped` 里给出 `label` 和具体 `why`。漏一条整包退回。全部跳过时交 `claims: []` 和逐条理由，不交 Lean 文件；`formal.json` 不再要求 `version`。
2. 按 `as_printed` 建模，保留原有条件与常数，在 `plain` 另注解释；不能用有限特例替代 `∀`。每条命题附同文件的 `prove_claim_k` 或 `refute_claim_k`，两者不并存；未附证的用至少 15 个非空白字符的 `open` 交代卡点和已测边界情形，且 `3 × open 数 ≤ 命题数`。
3. 先用 `query --action review` 本地自检，再用 `package-check` 查结构与文本守卫；有本地 Mathlib 时加上内核与公理检查。官方禁止导入 `MethodLoop`、`MethodLoop.*` 或 `Mathlib2.*`：本地可导入 MethodLoop 复现，提交时从 Mathlib 导入并内联辅助引理。提交上报 `--model` / `--effort`，试证未解可用 `stuck` 登记。
4. 一次提交给官方。CI 的 `desk-ai` 只看 LaTeX 和去注释 Lean，独立 readback 并核对八项 Checklist；再盲写第二版，成立和证伪都要经过 Lean 内核 `↔` 等价。平台负责异构双模型 `differ` 仲裁与按原文 Python 重算，并接受 `misformal` 举报。参与者不再提交人工 `review`、单独第二版或 `equiv`；冻结的未解命题只由原形式化者补交 `prove` / `refute`。本仓的 review 检索也可用于 `misformal` 巡检。

## 2. 资产地图与证据口径

| 资产 | 事实来源 | 更新与消费者 |
|---|---|---|
| `lean/MethodLoop/*.lean` | 5 个模块，37 theorem、13 def；`lake build` 和公理报告 | `import MethodLoop`；[HarvestedLemmas](../lean/MethodLoop/HarvestedLemmas.lean) 包含 10 条从形式化卡点抽出的通用引理 |
| `methods/library.json` | 615 张双语证明卡，其中 512 张通过版本号关联 arXiv 论文，每张关联 4 条认证引理 | 维护必要前提、变换、失效边界；公共声明参与 `query` 双向检索，局部引理仅作复用参考 |
| `methods/certified_mathlib_lemmas.json` | 2,365 条独立认证 Mathlib v4.36.0 引理，记录认证版本与公理依赖 | `v4.1` 上下文检索默认加载；使用片段需 `import Mathlib`，不加入本仓零外部依赖的 Lean Core 工程 |
| 其它 `methods/*.json` | 16 张建模卡、15 张语义二审卡（遵循官方 7 类漂移分类 Schema）、9 张修复卡、6 张归档审计模式卡 | 按对应 Schema 更新；明确二审退回的产物不抽取建模卡 |
| `corpus/` | 60 条配对及 Draft 2020-12 Schema | 本文第 3–5 节；用于种子、漂移门禁和隔离队列 |
| `knowledge/catalog.json` | 签名索引、卡片计数、调试快照、配对摘要及 8 组语义审计计数 | `export-skill` 自动重建，不手改 |
| `skills/lean-audit-memory/SKILL.md` | 同一公开快照的确定性文本投影 | 与 catalog 同步导出，直接挂载 |
| `audits/manifest.json` 等 | 当前 166 篇审计记录、通过项索引与独立成本账本 | 原始历史账本不得为新实验改数；受限记录只作匿名统计 |
| `benchmarks/` | 6 道已见微基准 | 不与未见论文留出集合混用 |
| [`benchmarks/signed_fail_regression_tasks.json`](../benchmarks/signed_fail_regression_tasks.json) | 6 道已签字的离线冒烟题 | 快速检查失败归类和修正 |
| [`benchmarks/hard_regression_tasks.json`](../benchmarks/hard_regression_tasks.json) | 6 道已签字的多步离线回归，覆盖折叠、过滤去重、三元平方和、有限覆盖、累加器与过滤求和 | 四类初稿进入 Lean v4.36.0，禁用词与极性两类在编译前拦截；六个参考解均真编译并检查公理 |
| `experiments/round1_mvp/` | G0/G1/G2 共 18 次实测，6 条方法回写 | 依照 [ABLATION_PROTOCOL.md](ABLATION_PROTOCOL.md) 复现 |
| `method_loop/`、`tests/` | 工具与验收实现 | `package-check` 预检整篇审计包、`diag` 查单份草稿、`fail-synth` 产出草稿、`verify` 运行全部测试 |
| `docs/`、`README.md` | 导览、历史报告、协议、双层自改进 SOP（[RSI_LOOP_SOP.md](RSI_LOOP_SOP.md)）与移植说明 | 人工更新事实解释，保留自动指标区 |

**时间截面**：`AUDIT_CORPUS_REPORT.md` 是 106 篇历史快照。当前 `optimization_comparison.json` 的真实审计两组为 111+55=166 篇，对应 manifest，不能用历史 106 篇作当前均值分母。`audits/debug_layer_stats.json` 记录 496 份产物、125 份编译通过；它与 37 条公共 theorem、60 条配对是不同计数单位。

**证据边界**：有限实例通过仅支持该测试范围；历史 pass 标记不自动产生本语料的 `equivalent`。复核中的记录只作匿名统计。G2 同时引入卡片与快筛，实测差异不能单独归因为卡片的因果收益。

### v4.1 两段式上下文检索

在仓库根目录按数学问题检索方法卡、二审防线、修复卡与认证引理：

```sh
python -X utf8 -m method_loop.compact_context --query "Bellman contraction fixed point error" --json
python -X utf8 -m method_loop.compact_context --query "Frobenius matrix perturbation" --max-bytes 5000
```

第一段先做 LaTeX、数学符号和英文词干归一，再用库内 IDF 初筛；第二段用概念簇一致性重排，默认对低置信候选拒答。同分时优先选择连续匹配查询短语的条目，Lean 名称中的下划线按空格处理。默认离线、确定性，输出受 UTF-8 字节预算约束。概念簇是启发式，命中后仍须核对定理的前提、结论和迁移条件。

- 默认加载 2,365 条认证引理；`--harvested-json external_lemmas.json` 替换默认池，默认只接受 `standalone_certified: true` 条目。
- Python 接口 `build_context_bundle(query, reranker=callback)` 支持外部重排；回调接收 `(query, candidates)`，返回候选 `key` 的优先顺序。
- CLI 的 `--rerank-cmd "python rerank.py"` 以 JSON 标准输入传入查询与候选，要求输出 `{"order": ["source:id", ...]}`；不经 shell 执行，超时 30 秒，失败显式报错。启用前应确认内容可交给该进程。
- 重排器只能重排已通过置信门控的候选，不能新增条目或突破字节预算；`--legacy-v3` 保留旧检索策略，不自动加载认证引理池，也不调用重排器。

第 21–40 批的 1,280 条引理均通过盲审和 Lean 等价检查。`knowledge/catalog.json` 的 `semantic_drift.audit.cohorts` 按批次组列出盲审、严格通过、送检、内核通过和 Meta 通过数。累计 2,240 条盲审、2,223 条严格通过、2,233 条等价通过；差额见[边界取值说明](../audits/semantic_drift_audit_summary.json)。

历史卡 `M-PROB-02` 的 `audit_KL_nonneg` 与 `audit_protocol_composition` 是保留的外部引用，既不属于认证池，也不是本仓 Core 验收的声明。

### 方法卡 ID 迁移

| 历史 ID | 当前 ID | 原方法内容 |
|---|---|---|
| `M-ALG-01` | `M-REL-01` | 测试族限制与高阶关系降阶 |
| `M-ALG-02` | `M-LINALG-01` | 有限和的秩上界 |

原方法内容保留；当前 `M-ALG-01` 用于摊还与随机算法，`M-ALG-02` 用于通信复杂度。旧缓存或文档若仍按历史 ID 引用原方法，须按上表迁移，不能按新 ID 含义解释旧记录。

## 3. 配对记录规范

入口为 `corpus/nl_lean_pairs.json`（顶层数组），规范为 `corpus/schema.json`。字段均必填，只有 `reverse_explanation_notes` 可省略；未知字段被拒绝。

| 字段组 | 定义与要求 |
|---|---|
| `id` | 稳定唯一 ID：`PAIR-ML-*`、`PROBE-DRIFT-*`、`PROBE-INC-*`；不随排序重编号 |
| `family_id` | 同论文、同定理族和依赖变体共用，按家族整组切分，不能逐条随机拆开 |
| `source_layer` | `method_loop_kernel_seed` / `round1_mvp_benchmark` / `deidentified_drift_probe` / `public_calibration` / `unseen_paper`，表明来源而非正确性 |
| `seen_status` | `seen_debug_or_seed` / `unseen_holdout`；本轮全为前者 |
| `domain`、`lean_version` | 方向为 graph/code/seq/nt/alg/other；版本固定 `v4.36.0` |
| `nl_statement` | 数学对象、量词、边界与符号定义；inconclusive 必须明确哪些上下文缺省 |
| `lean_code` | 公共种子保存完整源码签名（不含证明体），探针保存完整独立片段；二者格式有意不同 |
| `lean_module` | 种子为 `{module, full_name}` 对象，精确对应 registry 索引；独立片段为 null |
| `compiled` | 表示真实编译证据，绝不表示文字对齐；种子有构建模块依据，探针逐条独立编译 |
| `semantic_status` | 严格三态 equivalent / drifted / inconclusive，含义见下表 |
| `drift_categories` | 来自 `review_fidelity_cards` 的 7 个唯一类别；drifted 至少一项，equivalent 必须空数组；待定样例可无已确定类别 |
| `label_authority` | `lean_kernel_and_authored_seed` / `deidentified_synthetic_probe` / `dual_human_adjudicated` / `machine_candidate_only` |
| `audit_rationale` | 对齐依据、漂移位置或无法判定的原因，说明用途限制 |
| `usage_role` | `sft_rl_seed_anchor` / `r1_gate_drift_probe` / `eval_only_holdout` / `quarantined_inconclusive` |
| `reverse_explanation_notes` | 可选，提醒逆向解释时恢复关键定义、前提和约定，不能用来填补未知原文 |

### 三态、权威度与训练边界

| 状态 | 本轮数量 | 可做什么 |
|---|---:|---|
| equivalent | 37 | 对齐全部五个公共模块中的核心 theorem，作为已见 SFT/RL 种子锚点；后续训练仍需独立准入流程 |
| drifted | 21 | 代码全部内核可接受，文字目标却错配；作为 R1 Gate 1 的已见语义门禁探针，不作正向训练对 |
| inconclusive | 2 | 原创的上下文缺省/约定不明片段；编译也不能放行，隔离等待人工补全与裁定 |

37 条种子的 Lean 证明经内核验证，自然语言对齐由语料作者标注。23 条合成探针使用 `deidentified_synthetic_probe`，包括 2 条待定隔离记录。采用 `dual_human_adjudicated` 须有两位独立人工裁定者，并保留可公开追溯的裁定依据。

`machine_candidate_only` 只能评测或隔离，不能标为训练种子。待定记录一律隔离。未见论文必须是 `unseen_holdout`，仅用于留出评测或隔离。当前全部 60 条已在建库和调试中出现，不能据此报告未见泛化性能。

### 七类多行漂移探针

| ID | 类别 | 编译通过仍然漂移的原因 |
|---|---|---|
| PROBE-DRIFT-015 | missing_definitions | 图与度有定义，但自由谓词和局部前提代替了路径构造 |
| PROBE-DRIFT-016 | quantifier_mismatch | 每条序列各有尾部阈值，代替整个序列族共享阈值 |
| PROBE-DRIFT-017 | junk_values | 归一化除数可为 0，零商仍通过不等式 |
| PROBE-DRIFT-018 | convention_drift | 用右开窗口求和，遗漏闭区间的右端点 |
| PROBE-DRIFT-019 | incomplete_witness | 用两份各满足一项配额的方案代替同一份共同可行方案 |
| PROBE-DRIFT-020 | isolated_arithmetic | 汉明距离有定义，结论只检查固定四位向量 |
| PROBE-DRIFT-021 | skipped_core_theorems | 证明了扩桶时容量单调，省略覆盖基数主上界 |

这些片段完全原创脱敏，不对应新增论文指控；部分目标特意不可成立，以显示编译成功并不证明翻译忠实。探针都在 `CorpusProbe` 中定义 `probe`，每条使用新 Lean 进程，同名不会相互影响，也不进入 `MethodLoop` 公共模块。

## 4. 编译与合规实现

`method_loop/corpus_builder.py` 的 `validate_corpus()` 默认执行完整核验：

1. 检查 Draft 2020-12 Schema、稳定 ID 唯一性、家族已见性一致、类别与 review 卡一致。
2. 对所有文本复用 `curate_audits.PRIVATE` 扫描隐私路径及凭证；若有本地只读审计来源，扫描复核中记录的引文、分析及脚本，与公开文本按连续 24 字符窗口查重。无私有来源时不声称核对过来源内容，公开树仍有全局门禁。
3. 精确比较所有种子的模块、声明全名、theorem 类型与完整源码签名，检查全部公共核心 theorem 无漏项、无重复。更名或增加 theorem 时必须同步配对。
4. 通过 `lake env lean --version` 验证实际 v4.36.0，运行 `lake build`，再导入 MethodLoop，对每条种子打印公理依赖。仅允许常规 propext / Classical.choice / Quot.sound；源码不得含占位证明。
5. 每条声称 compiled 的脱敏探针分别以 `lake env lean --stdin` 编译，再对 `CorpusProbe.probe` 打印并检查公理。拒绝 sorry/admit、自定义公理及不适合教学片段的元编程指令；这是受维护仓库片段的校验器，不是对任意恶意 Lean 的安全沙箱。命令返回值必须为 0；不写入公共定理文件。

`summarize_corpus()` 返回 total 及 semantic_status/source_layer/domain/drift_categories/label_authority 五维统计，类别可多选，不保证类别计数之和等于条目数。`corpus-stats --format md` 提供表格。`corpus-check` 输出 summary、kernel_checked、种子锚点数和逐探针退出码/公理检查结果；失败即非零退出。

导出器采用 `compile_lean=False` 做结构和公开边界检查，向 catalog 增加可选且向后兼容的 `paired_corpus` 字段，同时把总量和三态分布写入 Skill；导出本身不宣称重新执行过内核。`verify` 的新增测试会真实编译所有探针，既有测试继续构建模块、审查公理和全树脱敏。

## 5. 维护与交接流程

### 新增公共定理或修改配对

1. 先在 `lean/MethodLoop/` 提交具有通用接口的零占位证明组件，必要时更新 `lean/MethodLoop.lean` 导入。固定工具链，不运行 `lake update`。
2. 为每个核心 theorem 编写准确 NL，保留完整签名、模块与全名，指定稳定 ID 和保守的 family_id。同来源论文多个组件归同一家族，即使跨 domain 也不拆开。
3. 原创探针明确给出目标、错配和用途；不从受限记录抽取例子。上下文不足写 inconclusive，不猜测补全。
4. 运行 `python -X utf8 -m method_loop corpus-check`，处理实际编译与合规错误；不能仅手改 compiled 为 true。
5. 运行 `python -X utf8 -m method_loop export-skill`，检查 catalog 与 Skill 同步，再运行 `python -X utf8 -m method_loop verify`。README 中的人工规模表也要同步，自动指标区保持原样由现有工具维护。

### 方法回流与同步

`ingest --submissions-dir ../lean_submissions` 用于本地可编译产物的脱敏经验回流；公共库与单次 `Sub.S0.solution` 提交产物分开。`sync --source-dir ../audit-workspace --offline` 从只读来源重建派生快照并门禁。只维护公共字段，不把未知结果升级为确认结论。

在仓库根目录运行：

```sh
python -X utf8 -m method_loop package-check --meta formal.json --lean claims.lean --no-compile
python -X utf8 -m method_loop diag candidate.lean --expected-type "∀ n : Nat, n + 0 = n" --state-file diag-state.tmp
python -X utf8 -m method_loop fail-synth --stats audits/debug_layer_stats.json --out-dir lean/.lake/rsi-drafts
```

`package-check` 的文本守卫连注释也检查。去掉 `--no-compile`，并用 `--lean-dir` 指向已有 Mathlib 的 Lean v4.36.0 Lake 工程，可真编译并检查每条命题和附证的类型及公理。本仓默认 Lean 工程只有 Core；全部跳过时无需 `--lean`，也不运行编译。JSON 退出码：0 通过、1 结构/文本/编译检查失败、2 参数或环境不可用。静态通过时 `compile_ok` 为 `null`。只在本地编译可信稿件；逐条原文对照和官方盲审仍是独立验收步骤。

`diag` 先查禁用词和可选的 `theorem solution : 类型 :=` 声明，再用本仓锁定环境编译并审查顶层 `solution` 的公理依赖。锁定类型按字面匹配（忽略注释、空白和外层括号），不做定义等价或语义判定。用 `--polarity negative` 锁定否定目标，可传原命题或显式否定式；同一任务串行复用一个 `--state-file`，当前指纹连续出现两次或累计三次即标记 `stalled`。`--no-compile` 通过时 `compile_ok` 为 `null`。退出码：0 通过、1 候选失败、2 参数或环境错误。

`fail-synth` 只读取已知类别的非负计数，按频次降序、同频按类别名排序。输出 7 条语义漂移探针、6 条硬回归及清单；全部需要人工签字。内置模板是原创教学案例，不复制受限记录，也不自动并入已签字题集或配对语料。

### 历史账本与实验

`audits/manifest.json`、`verified_pass_claims.json`、`token_cost_summary.*` 和 `experiments/round1_mvp/results.json` 是真实历史记录，本轮不改写。后续新实验应保存独立协议、数据与证据，不覆盖旧实测。README 自动区的 G0/G1/G2、真实审计表必须与优化对照 JSON 保持一致，不能用叙述性数字替换。

运行 `python -X utf8 -m method_loop card-telemetry --format md` 可读卡片账本。当前 615 张证明卡中有 2 张有命中记录（`2/615`）：`M-GRAPH-01` 17 次命中（16 通过、1 失败），`M-GRAPH-02` 15 次命中（15 通过）。计数单位是卡片命中；两张卡的平均 Token 差字段均为 0，这份账本只说明使用和结果进度，不能用来估计节省量。

### 最小交接验收

在 `lean/` 执行 `lake build`，再在根目录依次运行 `export-skill`、`corpus-check`、`verify`（均使用 `python -X utf8 -m method_loop`）。审阅 `git diff` 和 `git status -sb`，保留真实命令输出、退出码、语料统计和工作树状态供复核。提交与推送按当前任务授权执行。

若当前作业禁止执行任何 Git 提交，改用 `python -X utf8 -m unittest tests/test_corpus.py tests/test_lean_diag_and_synth.py -v` 验收语料与回归；`verify` 中的发布重试测试会在临时仓库创建真实提交。
