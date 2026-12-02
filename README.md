# C10H — 给 Hermes Agent 装一个「会报错」的交付自检技能

本仓库是一次真实的本机 Agent 安装、配置、能力探索与定制记录，全部证据可在本机复跑。

## 一句话结论

Hermes CLI（0.21.3，本机 ollama + qwen3:8b）能装、能跑、能调工具；但**它输出的流畅度与正确性没有相关性**——所以我把「交付物是否齐全 / 文档数字是否与磁盘一致」这件事做成了一个能被 Hermes 加载、能被 cron 触发、并且**能在缺东西时如实报 FAIL** 的本地技能 `deliverable-selfcheck`。

## 交付物

| 文件 | 内容 |
|---|---|
| `Zhouruoying_C10H_安装记录.md` | 安装过程、版本、踩坑、真实命令输出 |
| `Zhouruoying_C10H_配置说明.md` | `~/.hermes/config.yaml` 关键项与取舍理由 |
| `Zhouruoying_C10H_demo.md` | 走查：三轮真实运行 + 三次技能复跑记录 |
| `Zhouruoying_C10H_demo截图.png` | demo 的整页渲染图（2100×7070，另有 1 页 PDF） |
| `Zhouruoying_C10H_AI日志.md` | 与 AI 协作的原始过程、我做的独立验证 |
| `Zhouruoying_C10H_AAR.md` | 复盘：做成了什么、丢了什么、下一步 |
| `Zhouruoying_C10H_项目自评.md` | 按 rubric 维度的自评与已知短板 |
| `Zhouruoying_C10H_自定义技能/deliverable-selfcheck/SKILL.md` | 定制技能本体（1293 B，30 行） |
| `_evidence/` | 可复跑的原始证据：终端输出、DOM、渲染脚本、自检脚本 |

## 复跑

```bash
# 技能自检（平台原样四模式）
python3 _evidence/selfcheck_run.py . "*安装记录*,*配置说明*,*demo*,*AI日志*"
```

预期：四个模式全部命中，`VERDICT | GREEN`，`SELFCHECK_RC=0`。

负向验证（证明它真会报错）：把一条不存在的模式塞进列表，必须得到 `VERDICT | FAIL` 与 `NEG_RC=1`。

## 如实声明

- 本机无图形显示，**没有界面截屏与录屏**；`demo截图.png` 是终端真实输出渲染成的静态证据页，不是 GUI 截图。
- cron 任务已真实写入并出现在 `cron list`，但网关未运行，**明早 9 点不会真的触发**——文档里没有声称它跑成功过。
- 技能只解决「交付物齐全性 + 数字可复现」一件事，规模小是事实，不是通用框架。

## 约束

零第三方依赖（只用 Python 标准库）；所有数字均可用 `stat` / `hashlib` 复算。
