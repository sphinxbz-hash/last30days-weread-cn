# 五个平台怎么查

| 平台 | 国内直连、免登录 | 可选 OpenCLI 适配器 | 核对什么 |
| --- | --- | --- | --- |
| 小红书 | 360 索引公开笔记，补查站内搜索 | [xiaohongshu/search](https://github.com/jackwener/OpenCLI/blob/v2.0.3/clis/xiaohongshu/search.js) | 核对笔记原发日期和内容。适配器日期可能由笔记 ID 推算，只作线索 |
| 微信公众号 | 搜狗微信文章搜索和 360 索引 | [weixin/search](https://github.com/jackwener/OpenCLI/blob/v2.0.3/clis/weixin/search.js) | 搜狗跳转到原文后保留 mp.weixin.qq.com 链接，标明编辑、作者或读者身份 |
| 抖音 | 360 索引公开作品，补查站内搜索 | [douyin/search](https://github.com/jackwener/OpenCLI/blob/v2.0.3/clis/douyin/search.js) | 作品日期和具体文案。只见文案时不要转述未听到的口播 |
| 知乎 | 360 索引回答和专栏 | [zhihu/search](https://github.com/jackwener/OpenCLI/blob/v2.0.3/clis/zhihu/search.js) | 分清问题、具体回答、专栏文章及各自发布时间 |
| B站 | 360 索引与 B 站官方公开视频详情 | [bilibili/search](https://github.com/jackwener/OpenCLI/blob/v2.0.3/clis/bilibili/search.js) | 官方详情含 UP 主、原发时间和简介；播放量和合集更新时间不代表本月讨论 |

国内公开索引只发检索词，默认 Python 请求直连，不读取浏览器、账号或代理配置。收录随地区、时段及具体词变化。索引取得原帖链接后再到原文核对。小红书签名参数会从输出链接中移除，若链接打不开，可在站内按标题和作者定位。核对不到时舍弃。

## 可选站内搜索

[OpenCLI](https://github.com/jackwener/OpenCLI/tree/v2.0.3) 在 2026-11-25 核对时有 31,263 颗星，许可证 Apache-2.0。v2.0.3 的[命令清单](https://github.com/jackwener/OpenCLI/blob/v2.0.3/cli-manifest.json)把上述五项列为只读搜索。微信公众号搜索使用搜狗公开页面；其余四项使用浏览器中的站点会话。五项均需要 OpenCLI 的浏览器连接。项目通过命令行调用独立安装的 OpenCLI。

本地有 Node.js 20.18.1+ 与 npm、且用户选择使用浏览器时，可按[上游说明](https://github.com/jackwener/OpenCLI/blob/v2.0.3/README.zh-CN.md)安装相应的浏览器扩展，再执行：

```sh
npm install -g @jackwener/opencli@2.0.3
opencli doctor
python -X utf8 scripts/cn_research.py "读完四千周" --backend opencli --site xiaohongshu
```

默认模式只需 Python。云端助手通常不能连接用户电脑里的浏览器，可继续使用公开网页路径。脚本只调用各站的 search 命令。若平台需要验证或登录，由用户在自己的浏览器里决定是否继续。

## 读懂检索输出

`candidates` 表示发现疑似作品详情；`temporary_links` 只有搜狗中转页；`no_detail_links` 只匹配到主页等其他页面；`no_results` 是本次查询返回空。遇到 `verification_required`、`http_403`、`http_412`、`network_error` 或 `unrecognized_page` 时，记录该渠道未能取证。`opencli_unavailable` 表示本机没有可调用的命令，`opencli_error` 表示本次站内命令未成功。任何一项都不能用来推断全站热度。
