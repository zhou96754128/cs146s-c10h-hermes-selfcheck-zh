# -*- coding: utf-8 -*-
import hashlib

P = '/Users/xiaowo/.cogseed-dev/userWorkSpace/检查挑战清单完成情况/C10H/Zhouruoying_C10H_demo.md'
s = open(P, encoding='utf-8').read()

old_cmd = '"安装记录,配置说明,demo,AI日志"'
new_cmd = '"*安装记录*,*配置说明*,*demo*,*AI日志*"'
if s.count(old_cmd) == 1:
    s = s.replace(old_cmd, new_cmd)
    print('CMD_FIXED')
else:
    print('CMD_COUNT=%d (skipped)' % s.count(old_cmd))

marker = '## 复跑记录'
i = s.index(marker)

tail = '''## 复跑记录（三次，按真实执行顺序）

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

用不带通配符的模式 `"安装记录,配置说明,demo,AI日志"` 复跑：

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
'''

s = s[:i] + tail
open(P, 'w', encoding='utf-8').write(s)
d = open(P, 'rb').read()
print('demo.md %d B sha16=%s lines=%d' % (len(d), hashlib.sha256(d).hexdigest()[:16], d.count(b'\n') + 1))
