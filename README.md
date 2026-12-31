# Tacticus

Tacticus 游戏资料查询和规划工具。

| 目录 | 用途 |
|---|---|
| `resource/` | 手动导出的游戏原始文件，包括 `GameConfig.json` 和语言包。 |
| `scripts/` | 数据处理、导出和校验脚本。 |
| `output/` | 标准化数据的中间输出目录。 |
| `consumers/web/` | 静态网页及其使用的数据快照，数据位于 `data/`。 |
| `tacticus-lib/` | 旧站备份，供迁移时对照。 |

从仓库根目录运行 `python3 -m http.server --directory consumers/web 8000`，
然后打开 `http://localhost:8000/heroStat.html`。部分旧页面仍依赖外部数据、
`dict_cn.js` 或当前仓库缺少的图片资源。

后续刷新流程会从 `resource/` 读取输入，经 `scripts/` 生成到 `output/`，
再将网页需要的数据写入 `consumers/web/data/`。目前新站使用复制过来的数据快照，
旧脚本仍使用原有路径。
