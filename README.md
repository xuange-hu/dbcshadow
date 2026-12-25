# dbcshadow


[![ci](https://github.com/xuange-hu/dbcshadow/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/xuange-hu/dbcshadow/actions/workflows/ci.yml) [![v1](https://img.shields.io/badge/tag-v1-blue)](https://github.com/xuange-hu/dbcshadow/releases/tag/v1)

**两个 DBC 文件里同一个 CAN ID 定义了不同信号——刷进去谁说了算？dbcshadow 静态解析 DBC，把同 ID 冲突、重复信号名、超范围长度逐条点名。** 零依赖 Python 3.10+；text/json 双出口共用同一份 Report；每条结论带可复核证据。

## 三步跑通

```bash
cd dbcshadow
python -m pip install "dbcshadow @ git+https://github.com/xuange-hu/dbcshadow@v1"
python -m dbcshadow --dbc config/engine.dbc
python -m dbcshadow --dbc config/engine.dbc --format json
python -m dbcshadow --dbc config/engine.dbc --fail-on critical
```

第一条命令输出：

```text
dbcshadow report
  scanned   : 8
  findings  : 2
  [critical] DS001 engine.dbc:5 duplicate CAN id conflict
             evidence: id=0x123 conflicts with line 3
  [high    ] DS003 engine.dbc:8 signal bit overflow
             evidence: Coolant 0+72 > 64
```

## 规则表

| ID | 严重度 | 判据 |
|---|---|---|
| DS001 | critical | same CAN id declared with different signals |
| DS002 | high | two messages share a name but differ in id |
| DS003 | high | signal start+length exceeds 64-bit frame |
| DS004 | medium | signal name repeated within one message |

## 设计要点

- Message id is the identity; two BO_ lines with one id but different names are a conflict.
- Signal bit range is validated arithmetically against the 64-bit frame limit.
- Motorola/Intel byte order does not change the overflow check on total bit span.

## 输出契约

- 零命中必须写 note，明确「未命中 ≠ 安全」。
- 解析失败写 errors，不静默跳过。
- text/json 只消费同一个 Report，格式化阶段禁止二次筛选。
- `--fail-on` 控制 findings 退出码；`none` 对 findings 恒为 0；解析或 I/O 错误固定退出 2。

## 热点交叉

轩哥汽车安全主场（CAN/DBC）。vehsec 已做 DBC BA_/SIG_GROUP_，dbcshadow 专注多文件合并时的静默覆盖问题——真实上车风险。

## 许可

MIT — xuange-hu
