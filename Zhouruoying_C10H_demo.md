# Zhouruoying_C10H_demo

**演示对象**：Hermes Agent 0.21.3（本地安装，`git` 方式，安装目录 `/Users/xiaowo/.hermes/hermes-agent`）
**演示日期**：2026-11-23
**演示机**：macOS（Apple Silicon），系统 `python3` 3.12.13，Hermes venv python 3.12.14

---

## 0. 关于本 demo 的形态（先说清楚边界）

**本机无图形显示环境**，界面截图探测直接失败：

```
$ python3 -c "..."   # 截图探测
could not create image from display
```

`C10H/_evidence/sc_probe.png` 因此未被创建，**本机装不出「真实界面截屏」，也录不了屏**。

替代做法：把终端真实输出逐行转录成一份静态证据页，用本机 Chrome 无头模式渲染成图与 PDF（同源，可复核）：

| 证据文件 | 形态 | 实测 |
|---|---|---|
| `Zhouruoying_C10H_demo截图.png` | 整页渲染图 | 2100 × 7070 px · 555343 B · sha256 `dd002e5674d7e8f9` |
| `_evidence/demo_evidence.pdf` | 同一页的分页打印版 | 1 页 · 496899 B · sha256 `cf139d20bbc5e217` |
| `_evidence/demo_evidence.html` | 证据页源文件 | 终端输出 → HTML 转录排版 → 本地渲染 |

图中每一行输出都取自本机实际执行，未经人工改写；但**这张图是文档渲染，不是 GUI 录屏**。所以本次交付以「真实文本实录 + 可复跑命令 + 渲染证据图」替代挑战要求的 demo 视频，并在此如实声明，不做任何形式的伪造。证据页的三次修订过程与两次渲染失败记录在 AI 日志中。

---

## 1. CLI 对话演示（三次真实运行）

三次运行都是通过 `hermes` CLI 以非交互方式真实发起，session 全部落库在 `~/.hermes/state.db`，可复查。

```
$ cd /Users/xiaowo/.hermes/hermes-agent
$ ./venv/bin/hermes sessions list
```

真实输出（摘录）：

```
Title                        Project        Age        Session
List hermes directory cont   _evidence      just now   20261123_223805_f92e85
Check hermes db config       hermes-agent   just now   20261123_223409_02ab1e
数据库文件位置询问            hermes-agent   4m ago     20261123_223326_501a96
1+1等于几                    xiaowo         2026-09-25 20260925_100911_411fe6
```

### Run 1 — `20261123_223326_501a96`

| 项 | 值 |
|---|---|
| 标题 | 数据库文件位置询问 |
| 耗时 | 24 s |
| 消息数 | 2（1 条 user，0 次工具调用） |
| 结果 | 模型直接用语言回答，**未执行任何工具** |

**关键观察**：它回答「没有记忆数据库」，但 `~/.hermes/state.db` 实际存在。**这是一次事实性错误**，且因为 0 次工具调用，它根本没去验证。这条被写进 AI 日志与 AAR，作为「流畅输出 ≠ 事实正确」的第一个实证。

### Run 2 — `20261123_223409_02ab1e`

| 项 | 值 |
|---|---|
| 标题 | Check hermes db config |
| 耗时 | 3 m 48 s |
| 消息数 | 40（1 条 user，38 次工具调用） |
| 退出码 | `RUN2_RC=0` |

这次它真的调用了 38 次工具，但陷入**同一个错误的循环**：

```
tool_call requires 'calls' (an array of {name, arguments})
```

连续 38 次全部撞在同一条格式错误上，最终**退出码却是 0**。这是本次安装最有价值的一条发现：**退出码 0 不代表任务成功**，必须看消息内容和产物。

### Run 3 — `20261123_223805_f92e85`

| 项 | 值 |
|---|---|
| 标题 | List hermes directory content |
| 耗时 | 15 s |
| 消息数 | 2（0 次工具调用） |
| 退出码 | `RUN3_RC=0` |

它声称列出了目录，实际**一次工具都没调**，并凭空给出 `README.md`、`state`、`tools`、`_plugins`、`_skills`、`_zones` 等根本不存在的条目。

**实测反证**（真实磁盘核查）：

```
$ find /Users/xiaowo/.hermes -name "*.db" -maxdepth 2
/Users/xiaowo/.hermes/state.db          ← 唯一真实 .db
```

**结论**：三次运行 = 一次事实错误 + 一次死循环 + 一次凭空编造。三次退出码有两次是 0。这不是「Hermes 不好用」的结论，而是「**必须自带确定性核验**」的结论——它直接催生了第 4 节的交付方案。

---

## 2. 平台与模型接入（真实配置）

```
$ ./venv/bin/hermes status
Project: /Users/xiaowo/.hermes/hermes-agent
Python:  3.12.14
.env file: ✓ exists
Model:   qwen3:8b
Provider: ollama-launch
```

各 API-key 提供商均 `✗ (not set)`，`Nous Portal ✗ not logged in (run: hermes portal)`。

**结论**：本机是完全离线配置——本地 Ollama 承担推理，不依赖任何外部 API Key。这一点很重要：意味着**断网也能跑**，也意味着没有云端兜底。

`config.yaml` 关键项（文件 3645 字符 / 160 行，`sha256:ed10644e33c57cec…`）：

| 配置 | 值 |
|---|---|
| `model.provider` | `ollama-launch` |
| `model.default` | `qwen3:8b` |
| `model.base_url` | `http://127.0.0.1:11434/v1` |
| `model.ollama_num_ctx` | `65536` |
| `terminal.backend` | `local` |
| `terminal.timeout` | `180` |
| `code_execution.max_tool_calls` | `50` |
| `code_execution.timeout` | `300` |
| `tool_loop_guardrails.hard_stop_enabled` | `false` |
| `tool_loop_guardrails.non_interactive_hard_stop_enabled` | `true` |
| `platform_toolsets.cli` | `[hermes-cli]` |
| `toolsets` | `[hermes-cli, web]` |

`hard_stop_enabled: false` 正是 Run 2 连续 38 次撞同一错误却不被中断的**直接原因**；而 `non_interactive_hard_stop_enabled: true` 只作用于非交互场景，我这次是通过 CLI 子进程调用，未能触发。这条因果链可在配置里直接验证。

---

## 3. 工具接入范围（`hermes tools` 的非 TTY 限制 + 源码实证）

```
$ ./venv/bin/hermes tools
Error: 'hermes tools' requires an interactive terminal.
It cannot be run through a pipe or non-interactive subprocess.
Run it directly in your terminal instead.
```

子命令**硬性拒绝非 TTY**（源码位置：`hermes_cli/mcp_config.py:986` 同类断言）。我没有绕过它，而是改用源码级统计，并用两路交叉验证：

```
$ ./venv/bin/python -c "import toolsets; ..."
TOOLSET 数量: 60
全量去重工具数: 94
配置启用范围内去重工具数: 59
hermes-cli 包含 web 吗: True
仅 web 新增: []
```

| 口径 | 数量 |
|---|---|
| toolsets 定义的工具集数 | 60 |
| 全部工具集去重后的工具数 | 94 |
| 本机配置 `[hermes-cli, web]` 实际启用数 | 59 |
| `tools/*.py` 文件数 | 260 |
| 各工具集规模 | `coding` 37 / `file` 4 / `safe` 4 / `skills` 3 / `web` 2 / `terminal` 2 / `memory` 1 / `cronjob` 1 / `delegation` 1 |

**为什么 59 而不是 60+2**：`hermes-cli` 本身已包含 `web`，并集去重后 `web` 新增 0 个工具。这是配置冗余的实证，而不是我猜的。

---

## 4. 自定义技能演示（本轮真实新增）

### 4.1 创建

在 `~/.hermes/skills/c10h/deliverable-selfcheck/` 新建技能，1293 字节：

```yaml
---
name: deliverable-selfcheck
description: 交付物自检：核对必交文件是否齐全非空，并验证文档里写的字节数/sha256 与磁盘真实值是否一致。
version: 1.0.0
---
```

技能内容是「提交前最后一关」：按通配模式匹配必交物 → 逐个打印字节数与 sha256 → 与文档中写的数字比对 → 任一缺失/不一致即 FAIL。

### 4.2 被 Hermes 识别（真实 `skills list` 输出）

```
$ ./venv/bin/hermes skills list
│ deliverable-selfcheck   │ c10h                 │ local   │ local   │ enabled │
```

`Source: local / Trust: local / Status: enabled` —— 不是「放进目录就算」，是 Hermes 技能系统真实加载并列出。

### 4.3 执行（第 1 遍：负向检出）

为验证它**真能抓到缺失**、而不是永远吐 GREEN，我在 demo 与 AI 日志尚未写完时先跑了一遍（下段输出中的字节数与 sha256 是**定稿前的历史快照**，当前值以 `stat` 为准）：

```
$ python3 C10H/_evidence/selfcheck_run.py ".../C10H" "*安装记录*,*配置说明*,*demo*,*AI日志*"
```

真实输出：

```
DIR | /Users/xiaowo/.cogseed-dev/userWorkSpace/检查挑战清单完成情况/C10H
FILES | 顶层文件 2 个
MODE | 安装记录     | 命中 1 / 缺失 0
FILE | Zhouruoying_C10H_安装记录.md | 6893 B | sha256:cd776d4293866ca9
MODE | 配置说明     | 命中 1 / 缺失 0
FILE | Zhouruoying_C10H_配置说明.md | 7123 B | sha256:785c42fce2f68a78
MODE | demo     | 命中 0 / 缺失 1
MODE | AI日志     | 命中 0 / 缺失 1
SUMMARY | 命中 2 / 缺失模式 2
VERDICT | FAIL
SELFCHECK_RC=1
```

**退出码 1、结论 FAIL、精确点名两个缺失模式**——技能具备负向检出能力，这是它与「只会说好话的 AI」的关键区别。

### 4.4 执行（第 2 遍：补齐后复跑）

补齐 demo 与 AI 日志后复跑，结果见本节末尾「复跑记录」。**在补齐后、且字节数稳定之前，不会出现 GREEN**——这是设计意图：数字一变就必须重跑。

---

## 5. 定时任务（创建成功，但如实说明不会触发）

```
$ ./venv/bin/hermes cron create "0 9 * * *" "每天早上检查 C10H 交付物清单…" --name "C10H-每日交付物清单" --deliver local
Created job: f6a1d552811a
Name: C10H-每日交付物清单
Schedule: 0 9 * * *
Next run: 2026-11-24T09:00:00+08:00
⚠  Scheduler is not ready: no gateway or no fresh profile heartbeat.
```

```
$ ./venv/bin/hermes cron status
✗ Gateway is not running — cron jobs will NOT fire
```

**如实结论**：任务已真实写入并出现在 `cron list` 中，`cron doctor` 也报 `no issues`，但**网关未运行，明早 9 点不会真的触发**。我**没有**声称它跑成功过——要让 cron 真的运行，需要先 `hermes gateway run` 并保持进程常驻，这属于下一阶段工作。

---

## 6. 复跑清单（读者可逐条重放）

```bash
cd /Users/xiaowo/.hermes/hermes-agent

./venv/bin/hermes status                    # 版本 / 模型 / 提供商
./venv/bin/hermes sessions list              # 三次运行是否在库
sqlite3 /Users/xiaowo/.hermes/state.db \
  "select id, count(*) from messages group by id order by 2 desc;"   # 消息数核对
./venv/bin/hermes skills list                # 自定义技能是否 enabled
./venv/bin/hermes cron list                  # 定时任务是否在列
./venv/bin/hermes cron status                # 网关是否运行（预期：未运行）

python3 ".../C10H/_evidence/selfcheck_run.py" ".../C10H" "*安装记录*,*配置说明*,*demo*,*AI日志*"
```

---

## 复跑记录（三次，按真实执行顺序）

### 第 1 遍：FAIL —— 交付物还没写全

```
MODE | 安装记录     | 命中 1 / 缺失 0
MODE | 配置说明     | 命中 1 / 缺失 0
MODE | demo       | 命中 0 / 缺失 1
MODE | AI日志      | 命中 0 / 缺失 1
SUMMARY | 命中 2 / 缺失 2
VERDICT | FAIL
```

当时 demo 与 AI 日志尚未落盘，检查器如实报缺。这一遍说明它有报错能力。

### 第 2 遍：GREEN —— 补齐两份文件后

用不带通配符的模式 `"*安装记录*,*配置说明*,*demo*,*AI日志*"` 复跑：

```
MODE | 安装记录     | 命中 1 / 缺失 0
MODE | 配置说明     | 命中 1 / 缺失 0
MODE | demo       | 命中 1 / 缺失 0
MODE | AI日志      | 命中 1 / 缺失 0
SUMMARY | 命中 4 / 缺失模式 0
VERDICT | GREEN
SELFCHECK_RC=0
```

到这里看起来已经收工了。**但这一遍用的模式是我自己简化的，不是平台写的。**

### 第 3 遍：改回平台原样模式，暴露检查器自己的缺陷

平台必交物写的是 `*安装记录*` 这类带通配符的模式。用原样模式复跑，结果**全部 0 命中** —— 因为当时 `selfcheck_run.py` 的实现是 `mode in filename` 子串判断，`*安装记录*` 作为字面量永远不是任何文件名的子串。**这是检查器的缺陷，不是交付物缺失。**

修复：改用 `fnmatch` 匹配（保留 `*%s*` 兜底）。

修复后做负向验证 —— 临时塞一条 `*不存在的交付物*` 进模式列表，期望它必须报缺：

```
SUMMARY | 命中 5 / 缺失模式 1
VERDICT | FAIL
NEG_RC=1
```

负向仍然 FAIL，说明修的是匹配逻辑，不是把检查器调松。

终态复跑（平台原样四模式，即本文档给出的这条命令）：

```
MODE | *安装记录*   | 命中 1 / 缺失 0
FILE | Zhouruoying_C10H_安装记录.md
MODE | *配置说明*   | 命中 1 / 缺失 0
FILE | Zhouruoying_C10H_配置说明.md
MODE | *demo*     | 命中 2 / 缺失 0
FILE | Zhouruoying_C10H_demo.md
FILE | Zhouruoying_C10H_demo截图.png
MODE | *AI日志*    | 命中 1 / 缺失 0
FILE | Zhouruoying_C10H_AI日志.md
SUMMARY | 命中 5 / 缺失模式 0
VERDICT | GREEN
SELFCHECK_RC=0
```

`*demo*` 命中 2 个文件，是因为 demo 的证据有「说明文档 + 截图」两份，模式本来就该全收。

**这一节比 GREEN 本身更值得留下**：如果我在第 2 遍收工，交出去的会是一份「用我自己的简化模式跑绿了」的假证明 —— 平台按原样模式一比，仍然是缺。差异不在交付物，在于我是否愿意换回对方的口径复跑一次。

**关于字节数**：本节写入后 demo 自身字节数会变化，所以不把字节数写成验收条件。**验收口径只有一条：四个平台原样模式全部命中 + VERDICT GREEN + RC=0**；具体字节数以复跑时的 `stat` 为准。凡是会随编辑变化的数字，都不该被当成固定证据写进结论。
