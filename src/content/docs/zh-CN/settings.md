---
title: "设置偏好与故障排查"
description: "偏好设置中心导航、Windows 文件关联、常见播放故障排查与问题反馈。"
order: 5
group: "工具与系统设置"
---

# ⚙️ 设置偏好与故障排查

根据硬件环境与使用偏好个性化定制播放器，并快速解决常见播放异常。

---

## 🎛️ 设置中心导航

![设置中心导航](/assets/images/docs/player-settings.png)

- **通用 (General)**：多语言切换（简体中文/英文/日文/韩文）、多开实例控制、AppData 数据目录一键打开。
- **播放 (Playback)**：默认打开媒体行为（替换/追加）、自动播放策略与断点记忆。
- **快捷键 (Hotkeys)**：查看与自定义键盘按键绑定。
- **文件关联 (Associations)**：选择并注册系统级的视频与音频默认关联，右键菜单显示 `Play with Kyna Player`。
- **网络连接 (Network)**：HTTP 代理地址（`主机名:端口`），供启用了代理的网络源加载播放列表与播放 HTTP(S) 流，详见[网络源与在线播放](../network-sources/)。
- **网盘 (Cloud drives)**：配置 OpenList 引擎、下载或选择本地 openlist.exe、设置独立代理开关并管理网盘账号，详见[网盘与 OpenList](../cloud-drives/)。

![播放列表设置](/assets/images/docs/openfile-playlist-settings.png)

---

## 🛠️ 常见故障排查指南

### 1. 播放 4K/8K 视频出现卡顿丢帧
- **检查 GPU 调度**：笔记本双显卡用户，请在 Windows 设置中将 Kyna Player 指定为“高性能独立显卡”。
- **确认硬件加速**：确保已启用 Direct3D 11 硬件加速。
- **降低滤镜负荷**：若开启了 Anime4K 增强，可根据显卡性能适当降低档位。

### 2. 字幕出现乱码
- 检查字幕文件是否为 `UTF-8` 编码，建议将文本另存为 UTF-8 编码保存。

---

## 💬 问题反馈与日志导出

- **获取日志**：在设置中点击“打开 AppData 目录”，进入 `logs/` 文件夹即可获取 `kyna_player.log`。
- **提交 Issue**：前往 [GitHub Issues](https://github.com/fynx-dev/kyna-release/issues) 提交问题描述与日志。
