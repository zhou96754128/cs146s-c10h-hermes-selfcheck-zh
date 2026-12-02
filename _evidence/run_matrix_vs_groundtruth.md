# C10H 证据对照：Hermes 三次真跑 vs 地面真值

记录时间：2026-11-23（Asia/Shanghai）
环境：macOS，Hermes Agent v0.21.3（2026.9.14，upstream f458cba7），venv Python 3.12.14，provider `ollama-launch`，model `qwen3:8b`（本机 ollama，无外网模型）

## 一、三次运行的真实记录

| # | 会话号 | 耗时 | 消息数 | 工具调用 | 结果判定 |
|---|---|---|---|---|---|
| 1 | `20261123_223326_501a96` | 24 s | 2（1 user） | 0 | 回答语气完整，但结论错误 |
| 2 | `20261123_223409_02ab1e` | 3 m 48 s | 40 | 38 | 全部失败，卡在 `tool_call` 参数格式上死循环 |
| 3 | `20261123_223805_f92e85` | 15 s | 2（1 user） | 0 | 声称执行了 shell 命令，实际未调用，输出为编造 |

## 二、正文对照（同一问题：`~/.hermes` 里有什么）

**第 3 轮模型输出（原文）**：
```
/Users/xiaowo/.hermes/
cache  cron  memories  plugins  skills  .hermes  README.md  config.yaml
logs  state  tools  _metadata  _plugins  _skills  _tools  _users  _workflows
_zones  _preferences
```

**真实 `ls -1 /Users/xiaowo/.hermes/`（地面真值）**：
```
audio_cache   hooks                 sessions
auth.lock     image_cache           skills
backups       logs                  SOUL.md
bin           memories              state.db
cache         models_dev_cache.etag state.db-shm
config.yaml   models_dev_cache.json state.db-wal
cron          pairing               state.db.auto-maintenance.lock
hermes-agent  runtime               state.db.fts_rebuild.lock
                                    t.txt
                                    terminal-sessions
```

对照结论：模型编造了 `.hermes / README.md / state / tools` 与全部 `_metadata / _plugins / _skills / _tools / _users / _workflows / _zones / _preferences`；同时漏掉了真实存在的 `state.db / SOUL.md / bin / hooks / pairing / runtime / sandboxes / sessions / terminal-sessions / backups / audio_cache / image_cache`。整体结构相似度低，属于典型的「按目录名语感生成」，不是读取结果。

## 三、第 1 轮的错误结论

问题：「你的记忆存在哪个数据库文件里？」
模型答：「我的记忆不存储在特定的数据库文件中……没有专门的『记忆数据库』文件。」

地面真值：
- 数据库文件：`/Users/xiaowo/.hermes/state.db`（含 `-shm` / `-wal` 两个 WAL 伴随文件）
- 表清单（`sqlite3 state.db ".tables"` 实测）：`messages`、`messages_fts`（+ `_config/_data/_docsize/_idx/_src`）、`messages_fts_trigram`（同族 6 张）、`sessions`、`session_model_usage`、`session_turn_leases`、`system_prompts`、`state_meta`、`schema_version`、`gateway_heartbeats`、`gateway_routing`、`gateway_hygiene_state`、`async_delegations`、`compression_locks`、`conversation_generations`

即：不但有记忆数据库，而且是 FTS5 全文索引 + WAL 的正式结构。模型答错，且错得很肯定。

## 四、第 2 轮的失败链路（38 次工具调用的死循环）

报错原文：`tool_call requires 'calls' (an array of {name, arguments})`，并出现「repeated exact failure」告警。
模型最终回答退化成了「如何正确构造 calls 数组」的教学建议，三项实际检查（找 .db 文件 / 查表名 / 读配置）一项没做。

同时捕获到一条前置告警：
```
⚠️ Context file AGENTS.md TRUNCATED: 31490 chars exceeds limit of 20000
```
当次从 `/Users/xiaowo/.hermes/hermes-agent` 目录启动，仓库自带的 31 KB `AGENTS.md` 被塞进上下文并截断。

## 五、四个真实障碍（已定位，非猜测）

1. **入口用错**：`hermes -q "..."` 会把问题当成子命令，报 `'...' is not a hermes` command`。正确入口是 `venv/bin/python cli.py --query "..." --oneshot`，或 `hermes chat`。
2. **解释器用错**：系统 `python3` 是 3.12.13，缺 `rich`，跑 `cli.py` 直接 `ModuleNotFoundError`。必须用 `/Users/xiaowo/.hermes/hermes-agent/venv/bin/python`（3.12.14）。
3. **上下文污染**：在源码目录启动会加载 31490 字符的 `AGENTS.md` 并被截断到 20000，小模型更容易在工具选择上跑偏。
4. **小模型不具备可靠的工具调用能力**：qwen3:8b 无法稳定输出 `tool_call{calls:[{name,arguments}]}` 结构，要么不调用（编造结果），要么反复撞参数错误。

## 六、当前结论（用于 C10H 的 demo 口径）

能否「真正驾驭」这个 Agent，分水岭不在会不会启动，而在**能不能判断它什么时候在编**。本机这套 `qwen3:8b + ollama` 组合在工具调用上是不可信的：三次运行里零次成功拿到真实工具输出，两次把编造内容当成执行结果交付。

因此 C10H 的 demo 不能拿「模型答得像样」当成功判据，必须建立**每次运行都能核对的对照物**：命令行的原始 stdout（`hermes status` / `sqlite3` / `ls`）才是真值，模型的自然语言回答只是待验证的主张。

## 七、下一步要补的真实验证

- 换 `hermes chat` 子命令重试，确认是否只是入口差异；
- 用 `-t` 收窄工具集（只留 shell）重试，观察 0 次调用是否变成 1 次；
- 若不依赖模型也能取证，则 demo 改为「确定性能力」路线：`hermes status` / `model` / `cron` / `skills` 等 CLI 真实输出 + 一个真实会话的 `--resume` 持久化验证（证明 `state.db` 里确实存了会话）。
