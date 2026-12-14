# Desktop Organizer

一个用于安全整理电脑桌面的 WorkBuddy Skill，也是把混乱桌面变整齐的小工具。

桌面文件按用途归类到文件夹，文件夹、软件、快捷方式和系统临时文件保持原样。**先备份、后移动、逐批校验、可一键撤销**——整理个人文件，安全第一。

## 为什么做这个

桌面用久了会堆满几百个文件：截图、视频、PDF、表格、安装包混在一起。手动分类很烦，而直接写脚本 `mv` 又有误删风险。这个 Skill 把一套安全流程固化下来：只读扫描 → 用户确认 → 全量备份 → 分批校验移动 → 可撤销。

<p align="center">
  <b>扫描 → 确认 → 备份 → 分类归档 → 可撤销</b>
</p>

## 功能

- **只读扫描**：先生成清单，绝不擅自改动文件
- **按用途分类**：图片 / 视频音频 / 文档 / 表格 / 设计源文件 / 压缩包 / 其他
- **智能跳过**：文件夹、软件、快捷方式、脚本、系统临时文件一律不动
- **安全备份**：移动前全量备份，校验文件数和字节数一致才继续
- **分批校验**：每批 10 个文件逐步验证，出错立即停止
- **一键撤销**：用日志把文件原样放回桌面
- **跨平台**：Windows / macOS / Linux，自动兼容 OneDrive 桌面重定向
- **可定制**：用 JSON 配置文件自定义分类规则和跳过列表

## 用法

作为 WorkBuddy Skill 安装后，直接用自然语言触发：

> 帮我整理一下桌面，把文件按格式分类放到文件夹里

也可以直接调用脚本：

```bash
# 1. 只读扫描（不改动任何文件）
python scripts/organize_desktop.py scan

# 2. 备份并归档（--yes 跳过确认；默认自动定位桌面）
python scripts/organize_desktop.py organize --yes

# 3. 需要时撤销
python scripts/organize_desktop.py undo --log <备份目录>/organize_log.json
```

常用参数：

| 参数 | 说明 |
|---|---|
| `--path <目录>` | 指定要整理的目录，默认桌面 |
| `--config <文件>` | 自定义分类映射 JSON |
| `--backup <目录>` | 指定备份位置 |
| `--batch-size N` | 每批文件数，默认 10 |
| `--dry-run` | 只预览计划，不执行 |

## 目录结构

```
desktop-organizer/
├── SKILL.md                       # Skill 入口与工作流
├── scripts/
│   └── organize_desktop.py        # 核心脚本（scan / organize / undo）
├── references/
│   └── categories.md              # 默认分类、跳过规则、自定义配置格式
├── LICENSE                        # MIT
└── README.md
```

## 安装为 WorkBuddy Skill

把这个仓库放到用户级技能目录即可：

```
~/.workbuddy/skills/desktop-organizer/
```

或者在 WorkBuddy 中直接说"安装这个 skill"并给出仓库地址。

## 安全说明

- 脚本**只移动、不删除**任何桌面文件。
- `scan` 子命令严格只读。
- 备份校验不通过时，不会移动任何文件。
- 目标位置存在同名文件时跳过，绝不覆盖。
- 备份目录和撤销日志会明确打印出来，确认无误后可自行删除备份。

## License

MIT — 见 [LICENSE](LICENSE)。
