# 国内近 30 天书单 · last30days-weread-cn

在小红书、公众号、抖音、知乎和 B 站，最近有什么书值得读？这个技能从公开讨论中挑书，每本给出一条能回看的具体观点，再核对微信读书版本。提供 Markdown 笔记时，还能按你手头的问题单独选一份。

**[下载技能 ZIP](https://github.com/sphinxbz-hash/last30days-weread-cn/releases/latest/download/last30days-weread-cn.zip)** · [技能包 .skill](https://github.com/sphinxbz-hash/last30days-weread-cn/releases/latest/download/last30days-weread-cn.skill) · [首期示例](examples/issue-001.json) · [国际平台版](https://github.com/sphinxbz-hash/last30days-weread)

## 安装与使用

**Codex** 可以直接说「安装 GitHub 上 sphinxbz-hash/last30days-weread-cn 的最新正式版」。手动安装时，解压 ZIP，把内含 `SKILL.md` 的整个 `last30days-weread-cn` 目录放入 `~/.codex/skills/`，在下一轮对话调用。

**Kimi 或其他支持自定义技能的助手**可以使用同一份技能包。支持上传 ZIP 时上传 ZIP；支持本地技能目录时提供解压后的目录。在线搜索需要助手有联网能力，命令行辅助工具需要 Python 3.9+。研究和推荐只需这一个技能。

> 用 last30days-weread-cn 给我两份书单。先看最近 30 天国内平台在讨论什么书，再结合我指定的项目目录里的 Markdown 笔记，挑几本能帮我解决手头问题的书。每本附一条具体讨论和微信读书链接。

只想找下一本书也可以说「给我三本午休能分段读的短篇小说，只要微信读书」。两份书单默认只供阅读；想保存到自己的书架时再选择书目和目标。

## 直连可以做到什么

预览按平台统计去重后的原帖，并分别标出直接核实、经公开全文副本核实及用户提供的数量。例如 B 站返回 412、由读者补充视频资料时，书单显示“B站 1（用户提供 1）”。

默认走搜狗微信、360 搜索、微信读书公开书城及 B 站公开详情接口。Python 直接连接这些服务，无需代理、密钥或登录，也不读取浏览器 Cookie。小红书、抖音、知乎和 B 站的公开网页收录经常不完整。助手会按站补查，给出独立原帖数，并说明本次哪些站缺少合格材料。五个平台的入口不等于每期都有五站证据。

需要站内搜索时可另外接入 [OpenCLI v2.0.3](https://github.com/jackwener/OpenCLI/tree/v2.0.3)。它有这五个平台的只读搜索命令，使用本机已连接的浏览器。配置与每个平台能取得的字段见[来源说明](references/sources.md)。国内版不会在安装时自动配置浏览器或登录账号。

首期示例的窗口为 **2026-10-27 至 2026-11-25**。开放书单从新京报书评周刊谈养老院日常的文章选出沈燕的《我住进了养老院》，个性化书单从一条讨论马车乘客的抖音作品选出《羊脂球》，对应示例笔记里的午休阅读问题。公众号原链接在本次直连环境返回校验页，编辑观点和日期据[带原文链接的全文存档](https://readance.app/articles/live-art_0f2dd9d67a81430a8bde205b194ac48c/)核对。抖音采用[作品公开文案](https://www.douyin.com/video/7709843612183814002)。两本的微信读书版本均由公开书城核对。

## 自己验证

从技能目录运行。第一条联网找候选，第二条查微信读书版本。第三条完全离线，可检查两份书单长什么样。

```sh
python -X utf8 scripts/cn_research.py "11月读书笔记"
python -X utf8 scripts/booklists.py search "羊脂球"
python -X utf8 scripts/booklists.py preview examples/issue-001.json --vault examples/notes --weread-only
python -X utf8 -m unittest discover -s tests
```

笔记只在用户指定时于本地读取。默认附带的 Z-Library 搜索链接也在本地生成，点开后的可达性由读者网络决定。`--weread-only` 只保留微信读书阅读入口。[保存到书架或个人书单](references/sync.md)是单独的可选流程。

项目采用 [MIT 许可证](LICENSE)。推荐和保存逻辑沿用作者的 [last30days-weread v0.4.0](https://github.com/sphinxbz-hash/last30days-weread/tree/v0.4.0)。国内版独立发布。
