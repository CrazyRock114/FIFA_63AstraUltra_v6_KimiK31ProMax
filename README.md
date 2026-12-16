# FIFA 63 Astra Ultra v6

单文件 3D 足球游戏。当前版本：**6.2.2**。

## 运行

直接用现代浏览器打开 `FIFA_63AstraUltra_v6.html`，或在项目目录运行：

```bash
python3 -m http.server 52138
```

- 正式游戏：`FIFA_63AstraUltra_v6.html`
- 全文案试听库：`voice-library.html`
- MP3／Opus 32 kbps 对照：`opus-test.html`

## 版本管理

`version.json` 是当前版本来源，`commentary/build.json` 保存构建哈希。

```bash
python3 tools/manage_version.py show
python3 tools/manage_version.py bump patch
python3 tools/manage_version.py bump minor
python3 tools/manage_version.py bump major
```

## 可恢复存档

| 标记 | 内容 |
| --- | --- |
| `baseline-v6` | 原始基线文件 |
| `v6.1.0` | 守门员、AI 和真实球员精修，首页版本管理 |
| `v6.2.0` | 动作、接球、精彩回放、伤病治疗、AI 托管与双人对战 |
| `v6.2.1` | 接球物理、输入缓冲和回放／死球一致性修复 |
| `v6.2.2` | 门将越身转向与重复进球回放修复 |

早期语音试听的部分中间状态没有逐一保存完整 HTML；不能把当前存档视为所有中间状态的完整记录。后续每次发布均使用 Git 提交和标签。

压缩存档位于 `baseline/`。恢复指定版本时，解压对应文件为项目根目录的 `FIFA_63AstraUltra_v6.html`，或直接使用该版本的 Git 标签。

## 音频版本

正式比赛使用云健 `+15%` 的 MP3 音频。Opus 32 kbps 测试文件和测试页单独保留。未来可通过稳定 clip ID、文本哈希和真实时长清单构建可切换的原版／瘦身版音频包。
