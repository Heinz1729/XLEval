# XLEval

Native Excel Modeling & Adversarial Evaluation（Excel 原生建模对抗评测）检验 AI 能否用原生公式建立在线决策模型。裁判每期只揭示当期可见输入，工作簿做出的调度、补货或排班决策会改变下一期状态。

[可视化项目报告](https://heinz1729.github.io/XLEval/) · [离线报告](docs/index.html) · [下载 v8.7.3 考生包](docs/download/XLEval-v8.7.3-candidate.zip) · [考生规则与勘误](docs/candidate-guide.md)

## 参加六题测评

解压考生包及其中的试题 ZIP，打开阅读版题面，将六份模板复制到独立的作答目录。每题包含三对路径，每条 24 期。急诊互援、微电网、四级供应链、连续排班、分层复核与双路守塔各占 1,000 分，其中经营效果占 700 分，指定桌面 Excel 的重算性能占 300 分。

仓库的 [exam](exam/) 目录逐字节展开冻结考生包，含六份模板、公开路径、计时预算和自检源码。Windows 桌面 Excel 16.0 build 19127、单线程是正式计时环境。在该机进入 exam 目录，以可用的 Python 3.10+ 执行以下命令，submission 换成自己的作答目录，输出使用新的目录。

~~~powershell
python -X utf8 -B grade_six.py submission --public --out public-result
~~~

交卷时提供最终工作簿和这组字节对应的公开回执。主办方签封后测三轮，以每轮六题总分的中位数排名。正式路径和主办方参考卷留在主办方档案中。考生请在新会话中只使用考生包作答。

## v8.7.3 六题联合榜

| Model | Reasoning Effort | Runtime Environment | Elapsed Time | 状态 | 经营分 | 重算分 | 总分中位 | 三轮范围 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| GPT-6.2 Astra | Ultra | Codex (Windows) | 21m34s | Final | 4,067.09 | 1,657.74 | 5,724.83 | 5,715.22–5,754.72 |
| GPT-6.2 Sol | High | Codex (Windows) | 21m59s | Final | 4,004.05 | 1,608.28 | 5,612.32 | 5,609.31–5,627.89 |
| Gemini 4 Neon | Medium | Linux Sandbox | 15m12s | Final | 3,844.45 | 1,615.23 | 5,459.69 | 5,455.79–5,463.15 |
| GPT-6.1 Terra | High | Codex (Windows) | 6m35s | Final | 3,668.42 | 1,441.93 | 5,110.36 | 5,104.18–5,115.67 |
| Doubao | High | Linux (LibreOffice) | 25m33s | Partial | 2,245.60 | 989.62 | 3,235.21 | 3,234.85–3,248.90 |

三组内部对照复用两场签封答卷，耗时为两场之和。两份外部卷来自一次六题联考；计时由项目方提供。[完整精度和三轮总分](docs/data/leaderboard-v873.csv)

## Doubao 的诊断复测

正式原卷为 Partial，有四题获分。只给 Case 4 补右括号后，单题中位 947.04。只给 Case 5 的剩余暴露额输出加整数舍入后，单题中位 988.82。两处修复合入六题卷后重新签封，整卷中位 5,166.26，范围 5,165.69–5,192.13。按同组三轮分别对照，相当于五组中的第 4 名。修复由主办方执行。[三轮诊断数据](docs/data/doubao-diagnostic.csv)

## 从首次命题到 v8.7.3

Neon 的 v7.6 首轮收录九组完赛和两组 DNF，保存了三张校准卷的分数、工程扣分、逐题极差与选手赛后采访。项目报告回溯此后各版增加极端需求、引入动态工作簿、拆分经营与重算、冻结六题联合盲测的过程。[交接原稿](docs/archive/neon-v76-original.html) · [勘误版](docs/archive/neon-v76-corrected.html) · [未删节采访](docs/archive/interviews-v76.md)

XLEval v1–v7.6 的六题原生 .xlsx 架构、模板差分性能裁判、强制重算热修、四项官方审计及首轮 11 组实测，由 Gemini Neon（Gemini Task）设计并维护。
