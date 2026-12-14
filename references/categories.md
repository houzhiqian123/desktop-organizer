# 分类映射与跳过规则

## 默认分类（按用途）

| 文件夹 | 后缀 |
|---|---|
| 图片 | .png .jpg .jpeg .gif .bmp .webp .avif .heic .svg .tif .tiff .ico |
| 视频音频 | .mp4 .mov .avi .mkv .wmv .flv .webm .m4a .mp3 .wav .flac .aac .ogg |
| 文档 | .pdf .doc .docx .txt .md .rtf .odt .ppt .pptx .pptm .pps .wps |
| 表格 | .xls .xlsx .xlsm .xlsb .csv .tsv .et |
| 设计源文件 | .psd .ai .sketch .fig .xd .eps .indd |
| 压缩包 | .zip .rar .7z .tar .gz .bz2 .xz |
| 其他 | 未能归入以上任意分类的文件 |

后缀匹配不区分大小写（`.JPG` 与 `.jpg` 同组）。

## 跳过规则（原样保留，不移动）

- **文件夹**：一律不进入、不整理。
- **软件/快捷方式/脚本**：`.lnk` `.url` `.exe` `.msi` `.app` `.dmg` `.deb` `.rpm` `.bat` `.cmd` `.ps1` `.sh`
- **系统/临时文件**：`.ini` `.tmp` `.temp` `.log`，以及 `desktop.ini`、`.DS_Store`、`thumbs.db`、`~$` 开头的 Office 临时文件。

## 自定义配置

通过 `--config <path>` 传入 UTF-8 JSON，未指定的字段沿用默认值：

```json
{
  "categories": {
    "图片": [".png", ".jpg", ".webp"],
    "文档": [".pdf", ".docx"]
  },
  "otherCategory": "其他",
  "skipExtensions": [".lnk", ".exe", ".tmp"]
}
```

- `categories`：文件夹名 → 后缀数组。
- `otherCategory`：无法归类的文件放入的文件夹名。
- `skipExtensions`：不移动的后缀。

注意：`categories` 一旦提供即**整体替换**默认分类；若只想微调，请把想要的分类全部写出。
