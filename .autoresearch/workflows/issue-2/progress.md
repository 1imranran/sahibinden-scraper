# Issue #2 经验日志

## Codebase Patterns

> 此区域汇总最重要的可复用经验和模式。Agent 可在实现过程中更新此区域。


## Iteration 1 - 2026-04-22

- **Agent**: claude
- **类型**: 初始实现 - 在 CLI 解析阶段为数值参数添加最小值校验
- **评分**: N/A/100

- **经验与发现**:

## Learnings

- **模式**: 这个项目的 CLI 入口集中在 `main.py`，参数约束放在 `build_parser()` 里最合适，能在 scraping 启动前失败。
- **踩坑**: 当前 shell 默认 `python`/`python3` 指向损坏的 MSYS 解释器，验证时需要显式使用可用的 Windows Python 3.11 路径。
- **经验**: 对 `argparse` 的数值参数，优先用自定义 `type` 做边界校验，比在业务调用前用 `max()` 之类静默修正更符合“fail fast + 可操作报错”的 CLI 设计。


## Iteration 2 - 2026-04-22

- **Agent**: claude
- **类型**: 审核+修复 - T-002
- **评分**: 91/100

- **审核要点**:

## 审核报告

### Issue
- 编号: #2
- 标题: Add CLI validation for numeric arguments
- 迭代次数: 1

---

### 总体评价

**评分: 91/100**

该子任务实现达成了验收目标：`--concurrency` 和 `--max-pages` 已在 `argparse` 解析阶段完成最小值校验，非法输入会在 scraping 启动前直接失败，且 README 说明已同步更新。测试覆盖了核心错误路径和合法路径，整体质量达标。

---

### 严重问题 (必须修复)

无。

---

### 一般问题 (建议修复)

#### 问题 1: 非整数输入路径尚未被测试覆盖

**位置**: `tests/test_cli_validation.py:6`

**问题描述**:  
当前测试覆盖了 `0` 和负数两类下界错误，也覆盖了合法整数路径，但没有验证诸如 `abc` 这类非整数输入时的 CL

- **经验与发现**:

## Learnings

- **模式**: 这个项目已明确采用“在 `main.py` 的 `build_parser()` 中用 `argparse` 做数值参数 fail-fast 校验”的模式，这和仓库 `CLAUDE.md` 约定一致。
- **踩坑**: 当前审核环境里的默认 `python/python3` 仍然是损坏的 MSYS 解释器；即便找到 Windows Python 3.11，可执行测试还依赖额外安装 `pytest`。
- **经验**: 对 CLI 数值参数，除了下界非法值测试，还应补齐“非整数输入”测试，这样类型错误与范围错误两类回归都能被锁住。


## Iteration 3 - 2026-04-23

- **Agent**: claude
- **类型**: 审核+修复 - T-002
- **评分**: 78/100

- **审核要点**:

## 审核报告

### Issue
- 编号: #2
- 标题: Add CLI validation for numeric arguments
- 迭代次数: 2

---

### 总体评价

**评分: 78/100**

当前子任务只部分达成验收目标：`--concurrency` 和 `--max-pages` 的下界非法值与合法值已覆盖，但 `--max-pages` 未传时的默认行为没有测试，而且“非法输入在解析阶段失败、不会进入 scraping 逻辑”这一点也没有被直接锁定，因此本子任务当前不达标。

---

### 严重问题 (必须修复)

#### 问题 1: 缺少 `--max-pages` 未传场景测试，未满足明确验收条件

**位置**: `tests/test_cli_validation.py:32`

**问题描述**:  
验收条件明确要求覆盖 `--max-pages` 的“合法值、非法值和未提供场景”。目前测试文件只验证了## 审核报告

### Issue
- 编号: #2
- 标题: Add CLI validation for numeric arguments
- 迭代次数: 2

---

### 总体评价

**评分: 78/100**

当前子任务只部分达成验收目标：`--concurrency` 和 `--max-pages` 的下界非法值与合法值已覆盖，但 `--max-pages` 未传时的默认行为没有测试，而且“非法输入在解析阶段失败、不会进入 scraping 逻辑”这一点也没有被直接锁定，因此本子任务当前不达标。

---

### 严重问题 (必须修复)

#### 问题 1: 缺少 `--max-pages` 未传场景测试，未满足明确验收条件

**位置**: `tests/test_cli_validation.py:32`

**问题描述**:  
验收条件明确要求覆盖 `--max-pages` 的“合法值、非法值和未提供场景”。目前测试文件只验证了�

- **经验与发现**:

## Learnings

- **模式**: 这个项目的 CLI 校验边界集中在 `main.py:16` 的 `build_parser()`，测试应直接围绕 `parser.parse_args(...)` 做，而不是绕到 scraping 业务层。
- **踩坑**: 当前环境里的 `py` 命令不可用，说明执行测试时不能假设 Windows launcher 一定存在；如果后续要跑测试，需要先确认实际可用解释器路径。
- **经验**: 对 argparse 子任务的验收，不能只看“报错了没有”，还要逐条对照需求检查默认值分支和“失败即不进入后续逻辑”的可验证性，否则很容易出现“看起来差不多、其实没验全”的情况。


## Iteration 4 - 2026-04-23

- **Agent**: claude
- **类型**: 审核+修复 - T-003
- **评分**: 96/100

- **审核要点**:

## 审核报告

### Issue
- 编号: #2
- 标题: Add CLI validation for numeric arguments
- 迭代次数: 3

---

### 总体评价

**评分: 96/100**

当前子任务已达成验收条件：`tests/test_cli_validation.py` 对 `--concurrency` 和 `--max-pages` 的合法值、非法值、非整数输入以及 `--max-pages` 未提供时的默认行为都做了直接覆盖，并且通过 monkeypatch 显式验证了解析失败不会进入 scraping 逻辑，整体实现质量达标。

---

### 严重问题 (必须修复)

无。

---

### 一般问题 (建议修复)

#### 问题 1: “失败不进入 scraping” 目前只对 `--concurrency` 做了显式入口保护测试

**位置**: `tests/test_cli_validation.py:82`

**问题描述**:  
当前 `test_invalid_concurrency_fails_before_scraping_

- **经验与发现**:

## Learnings

- **模式**: 这个项目对 CLI 数值参数的正确模式已经很明确：在 `main.py:16` 的 `build_parser()` 中完成 fail-fast 校验，在 `tests/test_cli_validation.py` 中直接围绕 `parser.parse_args(...)` 验证成功与失败路径。
- **踩坑**: `Read` 工具读普通文本文件时不需要传 PDF `pages` 参数；错误传值会直接报参数错误。
- **经验**: 审核 argparse 相关子任务时，不能只看“有无报错测试”，还要逐条核对合法值、非法值、默认值以及“失败不会进入业务逻辑”这四类验收点。


## Iteration 5 - 2026-04-23

- **Agent**: claude
- **类型**: 审核+修复
- **评分**: 92/100

- **审核要点**:

## 审核报告

### Issue
- 编号: #2
- 标题: Add CLI validation for numeric arguments
- 迭代次数: 3

---

### 总体评价

**评分: 92/100**

当前子任务已达成验收条件。`README.md` 已同步反映 `--concurrency` 与 `--max-pages` 的新校验行为，明确写出了这两个参数必须为大于等于 1 的整数，现有示例命令也与 `main.py` 中的实际 CLI 行为保持一致。

---

### 严重问题 (必须修复)

无。

---

### 一般问题 (建议修复)

无。

---

### 建议改进 (可选)

- 可考虑在 `README.md:62` 附近再补一小句，说明 `--concurrency` 默认值为 `10`，这样文档对默认行为会更完整。
- 若后续继续扩展 CLI 参数，建议把“参数约束”单独整理成一个小节，避免约束信息只散## 审核报告

### Issue
- 编号: #2
- 标题: Add CLI validation for numeric arguments
- 迭代次数: 3

---

### 总体评价

**评分: 92/100**

当前子任务已达成验收条件。`README.md` 已同步反映 `--concurrency` 与 `--max-pages` 的新校验行为，明确写出了这两个参数必须为大于等于 1 的整数，现有示例命令也与 `main.py` 中的实际 CLI 行为保持一致。

---

### 严重问题 (必须修复)

无。

---

### 一般问题 (建议修复)

无。

---

### 建议改进 (可选)

- 可考虑在 `README.md:62` 附近再补一小句，说明 `--concurrency` 默认值为 `10`，这样文档对默认行为会更完整。
- 若后续继续扩展 CLI 参数，建议把“参数约束”单独整理成一个小节，避免约束信息只散�

- **经验与发现**:

## Learnings

- **模式**: 这个项目里 CLI 数值参数的真实约束以 `main.py:9-13` 和 `main.py:23-33` 为准，README 需要同步反映 parser 层的 fail-fast 行为。
- **踩坑**: `Read` 读取普通文本文件时不应传空的 `pages` 参数；该参数只适合 PDF，误传会直接报错。
- **经验**: 审核文档类子任务时，不能只看“有没有提到参数”，还要逐条对照实现检查三件事：约束是否写清、示例是否仍合法、是否消除了旧行为误解。

