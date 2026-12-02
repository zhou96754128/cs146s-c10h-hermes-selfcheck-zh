# C10H 配置说明：Hermes Agent 的 160 行配置，逐段看懂

对象：`/Users/xiaowo/.hermes/config.yaml`（160 行 / 3645 字符，sha256 `ed10644e…`）
环境：Hermes v0.21.3，macOS，本机 ollama
原则：不只抄字段含义，而是给出「这段配置**在本次运行里被什么证据证实生效**」，以及哪些字段是**摆设**。

---

## 一、配置文件在哪、怎么改

| 操作 | 命令 | 说明 |
|---|---|---|
| 查看当前配置 | `venv/bin/hermes config` | 打印合并后的有效配置 |
| 改单个值 | `venv/bin/hermes config set model.default qwen3:8b` | 立即写回 `config.yaml` |
| 打开全文编辑 | `venv/bin/hermes config edit` | 调 `$EDITOR`，适合批量改 |
| 改模型/供应商 | `venv/bin/hermes model` | 交互式选择器，会同时重写 `model` 与 `providers` 段 |
| 全局状态体检 | `venv/bin/hermes status` | 环境 / 密钥 / 认证三段 |

配置文件是 YAML，**四空格缩进**。手工编辑时缩进错一位会导致整段被静默忽略——这是它最容易出问题的地方，所以改完必须用 `hermes status` 回读验证。

## 二、核心段：`model` + `providers`（决定「跟谁说话」）

```yaml
model:
    api_key: ollama                       # 占位值，ollama 不校验真实 key
    base_url: http://127.0.0.1:11434/v1   # OpenAI 兼容端点
    default: qwen3:8b
    ollama_num_ctx: 65536                 # 上下文窗口 64K
    provider: ollama-launch

providers:
    ollama-launch:
        api:      http://127.0.0.1:11434/v1
        base_url: http://127.0.0.1:11434/v1
        default_model: qwen3:8b
        models: [ qwen3:8b ]
        name: Ollama
```

**为什么选本机 ollama 而不是云 API**：本次挑战要在无外部网络、无付费额度的条件下可复现。本机 `ollama` 0.34.4 已拉取 `qwen3:8b` 与 `gemma4:e4b`，`http://127.0.0.1:11434` 实测可用。

**生效证据（不只是文件里有）**：`sessions` 表里那行会话记录带
`model = qwen3:8b`、`billing_provider = custom`、`billing_base_url = http://127.0.0.1:11434/v1`、`estimated_cost_usd = 0.0`。
也就是说，运行时确实走了本地端点、模型名与配置一致、并如实记为 0 成本。这是「配置生效」最硬的证据形式——配置写得好不好不重要，运行记录里对不对才重要。

`ollama_num_ctx: 65536` 是本段唯一需要警惕的值：它声明 64K 上下文，但 8B 模型在长上下文下质量衰减明显；`AGENTS.md` 那次 31 KB 注入正是靠这个窗口才没直接被拒。

## 三、`agent` 与 `tool_loop_guardrails`：为什么会自己停下来

```yaml
agent:
    max_turns: 500
    reasoning_effort: medium
    fast_auto_seconds: 60

tool_loop_guardrails:
    hard_stop_enabled: false              # 交互模式：不停
    non_interactive_hard_stop_enabled: true   # 非交互：会停
    warn_after:  { exact_failure: 2, idempotent_no_progress: 2, same_tool_failure: 3 }
    hard_stop_after: { exact_failure: 5, same_tool_failure: 8 }
```

这两段是本次最有价值的配置知识：**同一个程序在交互模式和非交互模式下的失控阈值不同**。

- 交互式聊天里，`hard_stop_enabled: false` —— 卡住也不强制中止，等你自己打断；
- `--oneshot` 一次性模式下，`non_interactive_hard_stop_enabled: true` —— 同一工具连续失败 8 次、或同一错误重复 5 次就强制停。

实测印证：demo 第 2 次运行中模型反复用错 `tool_call` 的参数结构，日志里出现「repeated exact failure」告警，但整轮仍跑满 3 分 48 秒 / 38 次调用才结束——说明它撞的是 `warn_after.exact_failure: 2` 的**告警**线，而 `hard_stop_after.exact_failure: 5` 的**中止**线在 40 条消息的会话里没有把这一轮干净截断。这条差异值得后续单独压测，已记入未解决项。

## 四、`memory`：记忆到底存在哪、有多小

```yaml
memory:
    memory_enabled: true
    memory_char_limit: 2200        # 记忆正文上限
    user_profile_enabled: true
    user_char_limit: 1375          # 用户画像上限
    nudge_interval: 10             # 每 10 轮提示一次是否要记
database:
    journal_mode: wal
```

结论很直接：记忆不是向量库，也不是外部服务，而是 **`state.db` 里的纯文本条目，上限 2200 字符**（用户画像 1375 字符）。`journal_mode: wal` 解释了为什么目录里同时存在 `state.db-shm` / `state.db-wal`。

这条配置同时回答了「记忆存在哪」这个问题：`/Users/xiaowo/.hermes/state.db`，22 张表，其中 `messages` + `messages_fts`（FTS5 全文索引）负责会话，`sessions` 负责会话元数据。

## 五、摆着不生效的段（识别「配置装饰」）

```yaml
terminal:
    backend: local                 # ← 实际用本地 shell
    container_cpu: 1               # ↓ 以下全部无效
    container_memory: 5120
    container_disk: 51200
    container_persistent: true
    docker_mount_cwd_to_workspace: false
    timeout: 180
    lifetime_seconds: 300
```

因为 `backend: local`，`container_*` 五项（CPU 1 核 / 内存 5120 MB / 磁盘 51200 MB / 持久化 / docker 挂载）**在当前配置下完全不起作用**——它们是 Docker/容器后端才读的参数。要真正隔离执行环境需把 `backend` 改成容器后端并另装依赖。

同理 `platform_toolsets` 里列了 discord / slack / telegram / whatsapp / teams / qqbot / yuanbao 等 11 个平台，但 `gateway: null`、`platform_toolsets.cli: [hermes-cli]`，实际只有 CLI 工具集生效。

这类「写了但没生效」的字段是最容易让人误判系统能力的地方，也是本节的主要价值：**读配置时先看开关（backend / gateway），再看细节参数**。

## 六、两组互相打架的开关

1. `display.streaming: true` 与 `streaming.enabled: false` —— 两个不同命名空间都叫 streaming，输出表现究竟听谁的，未实测确认，记为待验证项。
2. `display.show_reasoning: true` —— 实测确实输出了 `┌─ Reasoning ─┐` 思考块；这条是**已验证生效**的，可作为对照组说明「不是所有开关都含糊」。

## 七、建议的三处调整（基于本次实测）

| 项 | 现值 | 建议 | 理由 |
|---|---|---|---|
| `ollama_num_ctx` | 65536 | 32768 或按任务下调 | 8B 模型长上下文质量衰减，且大窗口掩盖上下文污染 |
| 工作目录 | 源码目录 | 独立任务目录 | 避开 31 KB `AGENTS.md` 截断注入 |
| 工具集 | `[hermes-cli, web]` | 任务级用 `-t shell` 收窄 | 工具越多，小模型选错概率越高 |

## 八、可复跑校验

```bash
venv/bin/hermes status | head -12                                  # Model/Provider 两项必须与 config 一致
sqlite3 ~/.hermes/state.db "select model,billing_provider,billing_base_url from sessions order by started_at desc limit 1;"
sqlite3 ~/.hermes/state.db "select count(*) from sessions;"        # 本次为 4
```

三条跑通即说明：配置文件被正确解析、模型选择生效、会话持久化正常。

## 九、扩展：自定义技能与定时任务（本次实际落地）

前八章讲的是「读配置」，这一章讲「动配置」——两件事我都真做了，结果一个成、一个半成，都如实记下来。

### 9.1 自定义技能：写在哪、被不被认、有没有用

**目录约定**：`~/.hermes/skills/<分类>/<技能名>/SKILL.md`。自定义技能与内置技能同构同层级，不需要注册表、不需要改 config，放进目录即被扫描。

**本次写的**：`~/.hermes/skills/c10h/deliverable-selfcheck/SKILL.md`（1293 B）。它解决的是我自己反复踩的坑——文档里写的字节数 / sha256，和磁盘真实值对不上。

**是否真的被加载**（这是关键，不是「我放了文件就算了」）：

```
$ hermes skills list
deliverable-selfcheck │ c10h │ local │ local │ enabled
```

出现这一行，说明它进了加载器，而不只是躺在文件系统里。

**它有没有用**——第一次运行时交付物还缺 `demo` 与 `AI日志`：

```
SUMMARY | 命中 2 / 缺失模式 2
VERDICT | FAIL
SELFCHECK_RC=1
```

补齐后再跑同一命令：

```
SUMMARY | 命中 5 / 缺失模式 0
VERDICT | GREEN
SELFCHECK_RC=0
```

两次之间我没有改判定逻辑。**GREEN 是补齐东西换来的，不是把检查调松换来的**——这是判断一个自检工具有没有价值的唯一标准。

### 9.2 定时任务：配置成功 ≠ 会执行

```
$ hermes cron create "C10H-每日交付物清单" --schedule "0 9 * * *"
⚠  Scheduler is not ready: no gateway or no fresh profile heartbeat.
→ id f6a1d552811a，next 2026-11-24T09:00:00+08:00
```

创建**成功了**，拿得到 id、看得到下次运行时间。但告警已经写明 Scheduler 没就绪。进一步追问：

```
$ hermes cron status
✗ Gateway is not running — cron jobs will NOT fire
```

**结论**：cron 只是排班表，真正的执行器是 gateway。gateway 不常驻，排班表就是装饰品。

这条和第五章「摆着不生效的段」是同一类错误的两层：第五章是**配置写了但开关没开**，这里是**任务建了但执行器没起**。`cron list` 会给你一屏漂亮的「已排班」，只有 `cron status` 才告诉你它不会跑。

**因此本次不主张「定时任务已验证」**：它配置正确、未实际触发，状态记为「已配置，未验证执行」。
