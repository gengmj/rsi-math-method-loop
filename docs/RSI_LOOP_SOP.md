# RSI-Math 双层自改进操作流程（公开规范版）

本文档沉淀「外挂知识与工具进化闭环（非参数 RSI）」的标准作业流程，结合不可写锚点、失败回流合成、连续失败熔断、四关规则发布与收益加权选父采样，供协作者与下游工程复用。

## 1. 原则与红线

1. **锁定工具链与真实编译**：所有 Lean 声明与探针须在锁定版本 `v4.36.0` 上经 `lake env lean` / `lake build` 真编译并核对 `#print axioms` 白名单（仅允许 `propext`、`Classical.choice`、`Quot.sound`）；禁止自动升级依赖。
2. **语义与编译解耦**：编译通过不等于自然语言语义忠实；语义语料严格区分 `equivalent / drifted / inconclusive` 三态，未定样例一律隔离。
3. **公开边界与脱敏**：任何进入公共资产池的文档、卡片、探针与轨迹须通过零命中脱敏与反向扫描检查，不发布未确认 L0/L1 待核线索原文、反例或私有路径。

### 2026-12-12 官方提交接口

本仓在生成侧做事前防漂移、内联引理复用和 NL ↔ Lean 语义门禁评测。完成一个论文任务时，一次交整篇 `formalise`：每条编号结论都要有 `claim_k` 或有点名及具体理由的 `skipped`，全部跳过才可不交 Lean。每条命题在同文件附 `prove_claim_k` 或 `refute_claim_k`，未附者写至少 15 个非空白字符的 `open` 交代卡点与已试反例，未解占比不得超过三分之一。照 `as_printed` 保留原文漏项和错误常数，疑似笔误另注在 `plain`；不以有限特例替代全称 `∀`。

生成完先对照原文，用 `query --action review` 检索漂移规则，再运行 `python -X utf8 -m method_loop package-check --meta formal.json --lean claims.lean`；没有本地 Mathlib 就先加 `--no-compile`，或指定已有 Mathlib 的 `--lean-dir` 真编译。官方只能导入 Mathlib，不能导入 `MethodLoop`、`MethodLoop.*` 或 `Mathlib2.*`，需内联必要的辅助引理。提交上报 `--model` / `--effort`，试证未解可用 `stuck` 登记。

官方 CI 的 `desk-ai` 承担去注释盲审（LaTeX + 纯 Lean，独立 readback、八项 Checklist）、盲写第二版、内核证明 `↔`（成立与证伪均须通过）、异构双模型 `differ` 仲裁、按原文 Python 重算与 `misformal` 处理。不再提交人工 `review`、单独第二版或 `equiv`；本地 review 检索保留给提交前自检和 `misformal` 巡检。

## 2. Step 0：不可写元留出锚点（Meta Holdout）

- 按论文或定理 `family_id` 整组切分三池：**建库池**、**离线重放池**、**只读元留出锚点池**（含简单哨兵题检测退化）。
- 锚点文件锁 SHA-256 校验和；任何自动提炼卡片、改写 Prompt 或调整检索策略的元层流程不得读取锚点答案或修改锚点文件。
- 仅当当前主策略在锚点池持续饱和后，由人工触发**锚点换代**，将新一代未见家族题冻结为新锚点。

## 3. 下层闭环：日常执行、熔断与双路回流

1. **受控执行 + 确定性诊断**：每轮编译结合行号回映射、错误分类、极性反转检测与同指纹死循环止损，避免无效重试。
2. **双门禁验收**：硬门禁为整包结构 + 守卫 + 锁定内核真编译 + 公理白名单；语义门禁为提交前独立读回与漂移规则核对，官方盲审由平台执行。
3. **连续失败熔断**：区分外围基础设施故障（限流、网关异常、超时）与真实内核/门禁故障；后者连续命中阈值自动暂停队列，阻断无效消耗。
4. **双路注册（`pass` 沉淀 + `fail` 合成）**：
   - `pass` 经独立核验后进入公共 `MethodLoop` 候补与 `equivalent` 语料候补；
   - `fail` 与明确二审退回的产物不抽取建模卡；根据聚合类别分布生成**原创脱敏**的 `drifted` 语义探针草稿与难例回归草稿，经零命中扫描与人工签字后入库。

**本仓独立入口**（无需上游提交脚本）：用 `python -m method_loop diag candidate.lean --expected-type "目标类型" --state-file diag-state.tmp` 获取硬门禁结果与同指纹止损信号；用 `python -m method_loop fail-synth --out-dir lean/.lake/rsi-drafts` 从公开聚合统计生成待签草稿。已有的 [6 道人工签字回归题](../benchmarks/signed_fail_regression_tasks.json) 属于离线重放池，不依赖 Mathlib；本仓单测逐题验证失败分类、参考解真编译和公理依赖。

## 4. 上层闭环：元规则提案、选父采样与四道门禁

每次规则变更坚持**单因子隔离**，仅允许修改三类可回滚配置：
- **配比与路由**：决定简单题直出还是挂载定理库 / 方法卡 / 诊断层；
- **选父与淘汰（收益账本）**：利用 `methods/library.json` 的可选 `telemetry` 字段记录每张卡片的 `hits / pass_with_card / fail_with_card / avg_token_delta / sentinel_hurt / status`：
  - `retrieve_dual_entry` 按相关性叠加有界收益分排序，并默认跳过 `deprecated` 低效卡片；
  - `ingest --submissions-dir <目录>` 会自动同步账本；也可用 `python -X utf8 -m method_loop card-telemetry --ingest-submissions <目录> --format md` 单独回流。回流跳过仍在生成的条目，每条提交对同一张卡只计一次；有命中的卡以快照覆盖，未命中的卡保留原账本。只查看汇总时省略 `--ingest-submissions`。
- **Prompt 与诊断路由**：调整模板与止损阈值，严禁放宽守卫或公理白名单。

### 上线四关（任一失败即元回退）
1. **关 1 · 离线重放**：运行 `python -X utf8 -m method_loop verify` 与 `python -X utf8 -m method_loop corpus-check` 确认 0 回归、0 脱敏命中。
2. **关 2 · 影子轮**：在本地隔离环境与旧主策略并行演练，不产生外部写入副作用。
3. **关 3 · 元留出集**：在只读锚点上执行多 seed 冻结评测（超时与未解全入分母），要求 `sentinel_regressions == 0` 且达到 `EXPAND` 判据；命中 `STOP_LOSS` 自动回退。
   配套评测工作区可用 `eval_diag_ablation.py --mode live --runner-config benchmarks/api_live_runner.json` 选择纯文本 HTTP 适配器 `diag_api_adapter.py`，并指定只读锚点、校验和及 seed 列表。B0/B1 固定同一模型、协议与预算，只改变诊断反馈。模型不获工具；本地评测器负责真编译与公理检查。缺少服务端用量则计账不完整，不采纳该报告；Responses 协议下 seed 仅标识评测轮次。
4. **关 4 · 人签字**：人工核对规则 diff、消融报告与脱敏结果后合入并保留可回滚版本标签。

## 5. 远期权重级闭环衔接条件

在非参数外挂闭环稳定且积累足够高质量语料（例如 ≥ 500 条经核验的平衡语义配对，或 ≥ 1,000 条内核验证修复轨迹）后，可再引入小模型参数化续训（优先切入语义初筛与高频报错快修等窄专家），并沿用新旧 `1:1` 防遗忘配比、只读锚点门禁与 `10%` 灰度回滚护栏。
