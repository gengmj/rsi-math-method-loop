# RSI-Math Method Loop

把数学审计成果沉淀为四层可复用资产：Lean 内核、Agent 记忆、语料与回归、实测证据。

按需检索连接证明方法、认证引理与语义防线，避免整库注入上下文。

面向 Lean 4.36.0 的生成侧审计与复现：编译通过不等于语义忠实，经验命中不等于泛化收益。

## 闭环架构

```mermaid
flowchart TD
    A["数学任务 / 论文结论"] --> B["v4.1 两段式检索"]
    M["记忆层：methods / knowledge / skills"] --> B
    B --> C["建模与证明：Lean 4.36.0"]
    K["内核层：37 theorem / 13 def"] --> C
    C --> D["整包守卫 + 内核编译 + 语义读回"]
    D --> E["证据层：audits / experiments"]
    E --> F["脱敏、独立核验与人工签字"]
    F --> M
    F --> G["语料与回归层：corpus / benchmarks"]
    G --> D
```

## 资产全景

| 入口 | 当前规模与用途 |
|---|---|
| [lean/](lean/) | 5 个公共模块，**37 theorem / 13 def**；锁定 v4.36.0，**零外部依赖**；本地 `import MethodLoop` |
| [认证 Mathlib 引理](methods/certified_mathlib_lemmas.json) | **2,365 条**独立认证 Mathlib v4.36.0 引理，记录公理依赖；需 `import Mathlib`，与 Core 工程分开 |
| [methods/](methods/) | **615** 张双语证明方法卡、**15** 张语义二审卡、**16** 张建模卡、**9** 张报错修复卡、**6** 张归档审计模式卡 |
| [corpus/](corpus/) | **60 对** NL ↔ Lean：37 equivalent / 21 drifted / 2 inconclusive |
| [knowledge/](knowledge/) | 自动目录、公共签名与语料摘要；由 `export-skill` 重建 |
| [skills/](skills/) | 可挂载的 lean-audit-memory Skill，与目录确定性同步 |
| [benchmarks/](benchmarks/) | 6 道微基准、6 道签字冒烟题、6 道多步硬回归题，均为已见题 |
| [工程语义漂移基准](benchmarks/engineering_semantic_drift_probes.json) | **32 个题族、80 道探针**，含 32 道忠实题和 48 道漂移题，覆盖全部 8 项 CHECKLIST |
| [非空洞等价审计](audits/semantic_drift_audit_summary.json) | **2,240 条**盲审定理，2,223 条严格通过；Lean 等价核验 **2,233/2,233** 通过，含 10 条显式补明边界取值的命题 |
| [experiments/](experiments/) | Round 1 六题 × G0/G1/G2 的 18 次实测与 6 条方法回写 |
| [audits/](audits/) | 当前 166 篇公开审计记录、通过项索引、成本与优化对照；受限记录仅作匿名统计 |
| [docs/](docs/README.md) | 规范、移植、SOP、消融协议与案例；106 篇报告保留历史截面 |

## 5 分钟快速上手

### 环境与两段式检索

在仓库根目录运行。验收环境为 Python 3.13、`jsonschema`、Git 和仓库锁定的 Lean / Lake v4.36.0。Core 工程无需 Mathlib。**不要运行 `lake update`**。

```sh
python -m pip install jsonschema
python -X utf8 -m method_loop.compact_context --query "Bellman contraction fixed point error" --json
python -X utf8 -m method_loop.compact_context --query "Frobenius matrix perturbation" --max-bytes 5000
```

v4.1 先归一化 LaTeX、数学符号与英文词形，以库内 IDF 初筛，再按概念簇一致性重排；低置信候选拒答。默认离线、确定性，受 UTF-8 字节预算约束，默认加载 2,365 条认证引理。

第 3–5 批新增 24 张双语方法卡、96 条认证引理，覆盖阵列测向、近场雷达、信道编码、数值线性代数、硬件控制和统计审计等方向。每张新卡通过 `proven_variants` 关联 4 条引理。例如检索 `Fresnel near-field radar approximation`，可从 `M-ISAC-01` 查到抛物近似的误差方向、适用条件与四次余项上界。

第 6 批（Wave 6）新增 16 张双语方法卡和 64 条认证引理，涵盖跨时钟域同步、张量加速、浮点误差、无线通信、图信号处理、优化与模型校准等方向。检索 `OFDM cyclic prefix overhead` 可定位 `M-COMM-07` 和 `ofdm_cp_spectral_efficiency_factor`：固定有效块长时，延长循环前缀不会提高有效载荷占比。

第 7、8 批分别新增 64 和 24 条独立认证引理，关联 16 和 6 张双语卡。检索 `polar code Arikan kernel` 可从编码卡 `M-COMM-12` 找到 `polar_arikan_2x2_involution_gf2`。另 21 张卡属于 `track3_mathlib2_bridge`，覆盖脉动阵列、定点溢出、阵列估计、分块注意力与稳健统计等。

第 9、10 批各从 16 篇 arXiv 论文中提炼 16 张双语卡和 64 条引理。每张卡用 `source_arxiv` 标明论文版本，认证范围是卡中链接的四条独立声明。例如检索 `Orrery centered CRT reconstruction`，从 `M-MIXPREC-03` 找到 `orrery_centered_crt_reconstruct`，先检查点积是否落在左闭右开的中心区间，再复用重构公式。

第 11–20 批从 160 篇 arXiv 论文新增 **160 张双语卡、640 条独立认证引理**。检索 `unbiased quantization grid support stochastic rounding`，可从 `M-MIXPREC-06` 找到 `w11p01_unbiased_grid_mse`：输出均值为 d、正步长为 u、输出避开开区间 (0,u) 且 0 < d ≤ u 时，均方误差至少为 d(u−d)。

第 21–40 批新增 **320 张双语卡、1,280 条独立认证引理**。第 9–40 批合计 512 篇有版本号的 arXiv 论文、2,048 条引理，与历史审计账本分开统计。检索 `dynamic dictionaries fill survival conditional risk` 可从 `M-HW-36` 找到 `w21p01_fill_survival`。每步损失的概率质量至多为 δ 时，存活概率下界为 max(0, 1−jδ)；若损失至多为剩余质量的 δ 倍，下界为 (1−δ)ʲ。两者都从存活概率 1 出发，且 0 ≤ δ ≤ 1。

```sh
# 显式替换认证引理池
python -X utf8 -m method_loop.compact_context --query "Hedge regret potential" --harvested-json external_lemmas.json
# 外部重排：需自行提供 rerank.py
python -X utf8 -m method_loop.compact_context --query "Bellman contraction" --rerank-cmd "python rerank.py"
# 旧策略：不自动加载认证引理池，也不调用重排器
python -X utf8 -m method_loop.compact_context --query "finite sum" --legacy-v3
```

Python 支持 `reranker` 回调：

```python
from method_loop.compact_context import build_context_bundle

def reranker(query, candidates):
    # 此例保持顺序；在此替换成自己的排序逻辑。
    return [candidate["key"] for candidate in candidates]

bundle = build_context_bundle("Bellman contraction", reranker=reranker)
```

回调接收 `(query, candidates)`，返回候选 `key` 的优先顺序，未列项保持原相对顺序。`--rerank-cmd` 通过标准输入接收 `{"query": ..., "candidates": [...]}`，标准输出须为 `{"order": ["source:id", ...]}`；不经 shell，超时 30 秒，失败、未知或重复候选显式报错。重排不能新增条目、绕过置信门控或突破预算；启用前确认查询与候选可交给该进程。

### 用工程探针检查语义漂移

工程基准的 basic 和 hard 各有 16 道忠实题、24 道漂移题。按题族切分，每次只给审核者 `paper`、`label` 和一个不带答案的 Lean 命题。先盲读复述，再逐项核对。评分时用 `flaw` 统计主标签，`also` 列出其他可接受项，`why` 用于复盘。80 个命题均经 Lean v4.36.0 编译；编译通过率不代表漂移检出率。

盲审先回译 Lean 命题（`readback`），再与文字逐项核对八项 CHECKLIST。严格 `ok` 衡量文字与命题的一致性。等价检查则由 Lean v4.36.0 内核核验两版命题的双向证明，再由 Meta `checkNonVacuousEquiv` 检查两个方向是否实际使用各自的前提。

| 批次 | 盲审 | 严格 `ok` | 等价通过 / 送检 | 文字差异 |
|---|---:|---:|---:|---:|
| 第 1–6 批：工程定理 | 192 | 185 | 185/185 | 7 |
| 第 9–10 批：论文引理（8 个分片） | 128 | 128 | 128/128 | 0 |
| 第 11–15 批（20 个分片） | 320 | 314 | 320/320 | 6 |
| 第 16–20 批（20 个分片） | 320 | 316 | 320/320 | 4 |
| 第 21–25 批（20 个分片） | 320 | 320 | 320/320 | 0 |
| 第 26–30 批（20 个分片） | 320 | 320 | 320/320 | 0 |
| 第 31–35 批（20 个分片） | 320 | 320 | 320/320 | 0 |
| 第 36–40 批（20 个分片） | 320 | 320 | 320/320 | 0 |
| 合计 | 2,240 | 2,223 | 2,233/2,233 | 17 |

**为什么等价通过数比严格通过数多 10？** 第 11–20 批的 640 条全部送检并通过，其中 630 条严格通过，另 10 条在第二版显式写出 Lean 的边界取值（例如零权重的对数项按零计），保留原量词范围。这 10 条只计入等价通过数，不回填严格通过数。

[摘要](audits/semantic_drift_audit_summary.json) 的 `as_printed` 列出全部 17 条文字差异。前六批的 7 条未送等价检查。例如固定优先级仲裁器的授权规则需要“当且仅当”，仅写“只有……才”不足以保证存在授权。

### 高频 CLI 速查

```sh
python -X utf8 -m method_loop query --action prove --query "hereditary_minimal_obstruction"
python -X utf8 -m method_loop query --action review --query "量词 边界" --format json
python -X utf8 -m method_loop corpus-stats --format md
python -X utf8 -m method_loop card-telemetry --format md
python -X utf8 -m method_loop package-check --meta formal.json --lean claims.lean --no-compile
python -X utf8 -m method_loop diag candidate.lean --expected-type "∀ n : Nat, n + 0 = n" --state-file diag-state.tmp
python -X utf8 -m method_loop fail-synth --out-dir lean/.lake/rsi-drafts
python -X utf8 -m method_loop export-skill
python -X utf8 -m method_loop corpus-check
python -X utf8 -m unittest discover -s tests
```

`query --action` 支持 formalise / review / prove / refute。候选与提交文件需自行提供。`package-check --no-compile` 仅静态预检；真编译官方包时用 `--lean-dir` 指向已有 Mathlib 的 v4.36.0 工程。`corpus-check` 真编译并检查公理；`export-skill` 只校验结构并导出。失败合成输出是待人工签字的草稿。

### Skill 挂载

将整个 [skills/lean-audit-memory](skills/lean-audit-memory/) 目录加入 Codex / OpenCode / AGY 技能目录，或直接引用 [SKILL.md](skills/lean-audit-memory/SKILL.md)。CLI 仍以本仓为工作目录；移植先接只读索引，见[移植指南](docs/PORTING_TO_RSI_MATH.md)。

## 目录结构

```text
.
├── lean/                  # 零外部依赖的 Lean Core 工程
├── methods/               # 卡片库与认证引理
├── knowledge/             # 自动目录与 Schema
├── skills/lean-audit-memory/
├── corpus/                # 60 对语料
├── benchmarks/            # 工程语义漂移探针、微基准与签字回归
├── experiments/round1_mvp/
├── audits/                # 公开审计与成本账本
├── method_loop/           # CLI 与门禁
├── tests/
└── docs/
    ├── README.md
    ├── REPO_GUIDE.md
    ├── PORTING_TO_RSI_MATH.md
    ├── RSI_LOOP_SOP.md
    ├── ABLATION_PROTOCOL.md
    ├── AUDIT_CORPUS_REPORT.md
    └── case_studies/      # 3 篇形式化案例总结
```

## 官方整包提交与防漂移

以下为仓库记录的 2026-12-12 接口，细节见[全景导览](docs/REPO_GUIDE.md)与[SOP](docs/RSI_LOOP_SOP.md)。

- 一次交整篇 formalise：逐条编号结论写 `def claim_k : Prop := …`，或在 skipped 点名并说明具体理由；全部跳过时交 `claims: []`，不交 Lean。
- 同文件附 `prove_claim_k` 或 `refute_claim_k`，最多一个；未附证者以至少 15 个非空白字符的 open 说明卡点与已测边界情形，且 `3 × open 数 ≤ 命题数`。
- 按 as_printed 保留原有条件与常数，解释另记 plain；有限特例不能替代全称量词。提交前独立读回、检索二审规则并检查整包。
- 官方只导入 Mathlib，禁止 MethodLoop、MethodLoop.*、Mathlib2.*，辅助引理须内联。提交上报 `--model` / `--effort`，未解可登记 stuck；冻结后由原形式化者补交 prove / refute。
- 平台 desk-ai 负责去注释盲审、独立 readback、八项 Checklist、盲写第二版与内核 ↔、异构 differ 仲裁及按原文重算。不再交人工 review、单独第二版或 equiv；本地 review 用于自检与 misformal 巡检。

## 实测指标

Round 1 是同组六题的 18 次实测；G2 同时增加方法卡与快筛，不能单独归因于卡片。真实审计是观察性对照，不是随机消融。见[消融协议](docs/ABLATION_PROTOCOL.md)。

<!-- AUTO_METRICS_START -->

| 配置 | 内核通过 | 平均步数 | 总 Token | 秒/题 | 费用（USD） |
|---|---:|---:|---:|---:|---:|
| G0 · 直接 Agent | 6/6 (100%) | 11.7 | 676.3K | 47.2s | $0.0253 |
| G1 · 加定理库 | 6/6 (100%) | 10.8 (-7.7%) | 620.4K (-8.3%) | 37.9s (-19.7%) | $0.0227 (-10.3%) |
| G2 · 再加方法卡和快筛 | 6/6 (100%) | **10.0 (-14.5%)** | **561.2K (-17.0%)** | **34.7s (-26.5%)** | **$0.0199 (-21.3%)** |

百分比为相对 G0 的变化，按表中显示精度计算；未舍入值的变化见 [JSON](audits/optimization_comparison.json)。

### 真实论文的审计结果：接入方法库前后

| 配置 | 篇数 | 平均步数 | 篇均 Token | 篇均耗时（秒） | 篇均费用（USD） |
|---|---:|---:|---:|---:|---:|
| 基线组（未启用或无记录） | 111 篇 | 23.0 | 1,838,428 | 162.2s | $0.0404 |
| 方法库优化组（方法卡 + AST 防空跑） | 55 篇 | 22.6 (-1.9%) | 1,435,650 (-21.9%) | 222.8s (+37.4%) | $0.0342 (-15.4%) |

按有记录的篇目分别取均值；步数、Token、费用仅计 OpenCode。耗时优先采用实测，旧记录使用账本首末时间差。耗时均值排除非正值及超过全样本稳健上界的记录；各组剔除数、中位数和有效篇数见 JSON；两组差异不等于方法库的因果收益。

当前方法库的 `card-telemetry` 覆盖 **2/615** 张证明卡，共 32 次卡片命中。命中次数按卡片累计，不代表独立任务数。

<!-- AUTO_METRICS_END -->

### 诚实边界

- v4.1 概念簇与符号映射只是启发式，同簇不保证证明可迁移，下标可能被误作范数；命中后仍须核对前提和结论。
- 有命中记录的两张卡的平均 Token 差字段均为 0，不能据此估计节省量。
- 历史 `M-PROB-02` 的 `audit_KL_nonneg`、`audit_protocol_composition` 为外部引用，不属于 2,365 条认证池，也不属于本仓 Core 验收声明。
- 旧 `M-ALG-01/02` 的内容分别迁至 `M-REL-01 / M-LINALG-01`；当前两张 M-ALG 卡用于摊还与随机算法、通信复杂度，旧引用须按内容迁移。
- 全部 60 对为已见种子或调试探针，对齐由作者标注，并非独立双人金标。按 family_id 整组切分，待定样例隔离，未经准入不进入训练；这些结果不支持未见泛化结论。
- [106 篇审计报告](docs/AUDIT_CORPUS_REPORT.md)是历史快照，不能作为当前 166 篇统计分母；有限实例验算不替代一般证明。

### 公开隐私边界

| 可公开复用 | 仅可匿名统计 | 不得公开 |
|---|---|---|
| 公共 Lean 声明、脱敏方法卡、签字原创探针与带用途限制的语料 | 复核中的条数与聚合类别 | 私有记录原文、逐项分析、运行脚本与身份线索 |
| 经过门禁的公开账本与复现实测 | 受限记录的匿名汇总 | 本机绝对路径、账户、凭据与私有运行日志 |

维护入口见[文档索引](docs/README.md)。同步只投影允许公开的字段，不执行来源脚本；发布前执行编译、语义与脱敏门禁。

[MIT License](LICENSE)
