# XLEval v8.7.3 六题正式卷

打开 [阅读版试题](阅读版试题.html)。在 student 中取六份空白模板，提交时保持 Case1.xlsx 至 Case6.xlsx 的文件名。可提交同一目录，或含六份文件的 ZIP。

## 考生自检

在指定的 Windows 单线程桌面 Excel 16.0 build 19127 上运行。命令行需要 Python 3.10 或更高版本。请给每次测量选新的输出目录。

```
public_check.cmd submission --out public-result
```

在 public-result/summary.json 核对六题有效性、成本、经营分、重算分及提交字节的 SHA-256。修改后对最终文件重新运行。将最终文件和对应回执交给主办方，主办方按回执核对哈希。考生包只含公开数据。

## 主办方批阅

主办方包增加固定正式路径及证书、裁判、reference/参考答案.html 与见证工作簿。将该包与考生端分别保管。正式入口默认同机连续测三轮，每轮先汇总六题，再取六题总分中位数。

```
python -X utf8 -B grade_six.py submission --preflight public-result/summary.json --out official-result
python -X utf8 -B grade_six.py submission --out replay-result --replay official-result
```

离线重放使用各轮保存的逐期输入、动作和原生毫秒，校验提交哈希和路径并复算成绩。更换 Excel 构建或线程设置的原生计时会被拒绝。CPU 与后台负载也会影响毫秒数。排名请分列 Model、Reasoning Effort、Runtime Environment、Elapsed Time、经营分、重算分及三轮范围。

本版把 v8.7.1 微电网与供应链和 v8.7.2 四题合为 6,000 分正式卷。旧模板、状态转移、计分函数及预算使用原版字节。新抽的正式路径属于主办方。三名考生独立完成了 v8.7.2 四题考试，六题联合入口另以六份见证验证。模型的两题和四题历史成绩各自按当次路径和签封时间解释。

XLEval v1–v7.6 原始六题架构、模板差分裁判、四项官方审计及首轮评测由 Gemini Neon (Gemini Task) 设计并维护。

