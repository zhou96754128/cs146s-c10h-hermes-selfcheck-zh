# C10H 安装记录：在本机真实部署 Hermes Agent

记录时间：2026-11-23（Asia/Shanghai）
机器：macOS（Apple Silicon），24 GB 内存
目标：不是「照教程抄一遍」，而是要能回答三个问题——装的是哪一份、用哪个解释器跑、怎么判断它真的在干活而不是在编。

---

## 一、安装形态核验

安装完成后第一件事不是发问，而是确认「装的是哪一份」。核验命令与真实输出：

```
$ /Users/xiaowo/.hermes/hermes-agent/venv/bin/hermes --version
Hermes Agent v0.21.3 (2026.9.14) · upstream f458cba7
Install directory: /Users/xiaowo/.hermes/hermes-agent
Install method: git
Python: 3.12.14
OpenAI SDK: 2.24.0
Update available: 37281 commits behind — run 'hermes update'
```

四条信息一次拿全：

| 字段 | 实测值 | 含义 |
|---|---|---|
| 版本 | v0.21.3（2026.9.14） | 版本与日期双锚点，便于日后回溯 |
| 上游 commit | f458cba7 | 出问题能定位到具体代码点 |
| 安装方式 | git | 不是 pip 包，升级走 `hermes update` 而非 `pip install -U` |
| Python | 3.12.14 | **是 venv 的解释器，不是系统 python3** |

最后一条是本次安装最关键的事实，下面第二节说明原因。

## 二、第一个坑：系统解释器跑不起来

直接按直觉用 `python3 cli.py` 启动，得到的是：

```
Traceback (most recent call last):
  File "/Users/xiaowo/.hermes/hermes-agent/cli.py", line 34, in <module>
    from hermes_cli.cli_agent_setup_mixin import CLIAgentSetupMixin
ModuleNotFoundError: No module named 'rich'
```

排查结论：

- 系统 `python3` 是 **3.12.13**，Hermes 的依赖全部装在 **venv** 里；
- venv 位于 `/Users/xiaowo/.hermes/hermes-agent/venv`（存在 `pyvenv.cfg`），解释器为 **3.12.14**，`rich` 等依赖齐备；
- 仓库里同时存在 `uv.lock` 与 `.envrc`（`watch_file pyproject.toml uv.lock hermes`），说明官方推荐用 uv + direnv 管理环境，裸 python3 本就不在设计路径内。

正确启动方式（两条都实测可用）：

```bash
cd /Users/xiaowo/.hermes/hermes-agent
./venv/bin/hermes --version                      # 走 venv 里的入口脚本
./venv/bin/python cli.py --query "…" --oneshot   # 直接调 cli.py
```

`venv/bin/` 下除 `hermes` 外还有 `hermes-agent`、`hermes-acp` 两个入口，分别对应主程序与 ACP 协议侧。

## 三、第二个坑：`hermes -q` 不是查询

想跑一次性提问，本能会写：

```
$ ./venv/bin/hermes -q "请用一句话回答：…"
hermes: '请用一句话回答：…' is not a `hermes` command.
Run `hermes --help` to see all commands.
```

原因是 `hermes` 是**子命令分发器**（`chat` / `model` / `sessions` / `cron` / `skills` / `gateway` / `dashboard` …），首个位置参数被当成子命令名，而查询类参数在顶层是 `-z PROMPT`。`-q` 是 `cli.py` 的门面（fire）参数，两个入口的参数表并不互通。

这一条值得单独记：**同一个程序，两个入口，两套参数**。不知道这点的人会在 `is not a hermes command` 上耗掉很久，并且误以为是安装坏了。

## 四、目录结构（真实 `ls`）

```
/Users/xiaowo/.hermes/
├── hermes-agent/      # 源码与 venv（安装主体，约 1.0 GB）
├── config.yaml        # 主配置（160 行，3645 字符）
├── state.db           # 会话与记忆数据库（SQLite，WAL 模式）
├── state.db-shm / -wal            # WAL 伴随文件
├── state.db.auto-maintenance.lock / state.db.fts_rebuild.lock
├── memories/          # 记忆条目
├── sessions/          # 会话产物
├── skills/  cron/  hooks/  plugins/  bin/
├── logs/              # agent.log / errors.log
├── cache/  audio_cache/  image_cache/
├── backups/  sandboxes/  runtime/  terminal-sessions/  pairing/
├── SOUL.md            # 人格/身份设定
└── auth.lock
```

这份清单后面会反复用到——它是判断「Agent 是不是在编」的地面真值。

## 五、验收清单（可复跑）

| # | 命令 | 期望 | 本次实测 |
|---|---|---|---|
| 1 | `venv/bin/hermes --version` | 打印版本/commit/Python | EXIT 0，见第一节 |
| 2 | `venv/bin/hermes status` | 环境、密钥、认证三段 | EXIT 0，Model=qwen3:8b，Provider=ollama-launch，`.env` exists |
| 3 | `venv/bin/hermes sessions list` | 列出历史会话 | EXIT 0，4 条记录（含标题、工作区、时间） |
| 4 | `sqlite3 state.db ".tables"` | 表清单 | 22 张表，含 `sessions`/`messages`/`messages_fts*` |
| 5 | `sqlite3 state.db "select count(*) from sessions"` | 会话数 | 4 |
| 6 | 一次性对话 | 拿到模型回答且会话号落库 | 会话 `20261123_223326_501a96`，24 s，message_count=2 |

第 6 项之后还额外验证了持久化：该会话在 `sessions` 表里留下 `message_count=2`、`input_tokens=717`、`output_tokens=461`、`billing_base_url=http://127.0.0.1:11434/v1`、`end_reason=cli_close`。**这正是「记忆存在哪」的物证**——详见证据对照文件。

## 六、健康告警与处置

`hermes status` 与 `~/.hermes/logs/errors.log` 报告了三类告警，逐条判断是否需要处理：

1. **全部云厂商密钥未设置**（OpenRouter / OpenAI / Anthropic … 均 ✗）。本次用本机 ollama，无需云端密钥，属预期状态，不处理。
2. **Nous Portal 未登录**：`Nous Portal runtime credentials unavailable … (code: nous_auth_missing)`，提示 `hermes auth`。它只影响 Nous 作为辅助 provider 的回退链，不影响 ollama 主链路，暂不处理。
3. **tirith 自动安装**：安装到 `/Users/xiaowo/.hermes/bin/tirith`，日志显示仅做 SHA-256 校验、**cosign 缺失**（无法做签名验证）。属供应链可信度的降级，记为已知风险，未放行任何依赖它做安全裁决的流程。

## 七、启动期的一条易被忽略的告警

在源码目录启动时会打印：

```
⚠️  Context file AGENTS.md TRUNCATED: 31490 chars exceeds limit of 20000
```

仓库自带的 31 KB `AGENTS.md` 会被当作上下文文件注入并被截断到 20000 字符。它不是安装故障，但会显著影响小模型的判断质量（后文 demo 有实证：改为在干净目录启动后行为改变）。处置办法：**不要在 `hermes-agent` 源码目录里跑日常任务**，另建工作目录。

## 八、未解决项（如实记录）

- `hermes -z "…"`（顶层一次性提问参数）在 `--help` 中存在，本次**未实测**，仍用 `cli.py --query` 路径。
- 本机缺少 `ffmpeg`/`ffprobe`，不影响 Hermes 主链路（其语音走 `stt` 配置，默认本地 `base` 模型），但影响后续想做的音视频类 demo。
- 上游提示落后 37281 commits，**未执行 `hermes update`**：本次挑战要求可复现，升级会改变版本锚点，留作后续单独验证。
- **定时任务已配置但不会触发**：`hermes cron create` 成功（id `f6a1d552811a`，`0 9 * * *`，next `2026-11-24T09:00:00+08:00`），但创建时即告警 `⚠ Scheduler is not ready: no gateway or no fresh profile heartbeat.`，追问 `hermes cron status` 得到 `✗ Gateway is not running — cron jobs will NOT fire`。**状态记为「已配置，未验证执行」，不主张定时能力已验证。**
- **`hermes tools` 无法在非交互环境取得输出**：返回 `Error: 'hermes tools' requires an interactive terminal.`（另两行为提示直接在本机终端运行）。因此「工具集共多少」这一问只能从源码统计给出（`toolsets.TOOLSETS` 60 个工具集、去重后全量 94、当前配置生效 59），而非命令实测输出，如实标注口径差异。

## 九、视觉证据链：两次失败与最终可用路径

挑战要 demo 视频或截图，而本机是纯 CLI 环境（无图形显示），必须另找一条能产出视觉证据的路径。三条可选路线逐条实测：

| 尝试 | 方式 | 结果 |
|---|---|---|
| 1 | Electron 渲染 `html_to_pdf` | 失败：`Error generating PDF: Expected a string, an ArrayBuffer, or a TypedArray to be returned for the "source" from the "load" hook but got null.`，无产物 |
| 2 | Python `PIL` 绘图 + `PingFang.ttc` | 失败：`PIL` 未安装，中文系统字体同样缺失 |
| 3 | Chrome 无头 `--headless=new --screenshot` | 成功，中文正常渲染 |

最终链路：终端真实输出 → 手写 HTML 转录（终端深色样式）→ Chrome 无头渲染 PNG/PDF。为不裁切、不留大片空白，页面内注入一行脚本把真实内容高度写进 `<title>`，用 `--dump-dom` 读回（宽 1400 时为 `H=4113`），再按该高度精确截图：

```
--dump-dom  →  <title>H=4113</title>
--force-device-scale-factor=1.5 --window-size=1400,4113 --screenshot=...
→ 555343 bytes, Zhouruoying_C10H_demo截图.png, 2100 × 7070
```

打印版另用 `--print-to-pdf --no-pdf-header-footer`：1 页 / 496899 B。**关键坑**：深色底 HTML 直接打印会掉背景色、浅色字变白底白字，必须先声明 `print-color-adjust: exact`。

随后按平台口径跑自检，四个模式全部 `命中 0`——查出原因不是交付物缺失，而是自检实现用 `mode in filename` 判断，把 `*安装记录*` 当字面量。改为 `fnmatch` 通配后：正向 5 命中 / 0 缺失 → `GREEN RC=0`；负向额外加一个假模式 → `FAIL RC=1`。技能实现与 SKILL.md 描述的口径至此才真正一致。
