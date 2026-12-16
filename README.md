# Shadowrocket Personal Rules

轻量、模块化、可拓展的 Shadowrocket 个人分流配置。

**国内直连 · 海外分流 · 独立策略 · 按需拓展**

## 🎯 适用人群

- 同时使用国内外网络服务的 iPhone 用户。
- 经常使用 AI、海外社交、银行及交易平台的用户。
- 希望自定义分流策略、长期维护个人配置的用户。

## 🚀 快速使用

**v1.3.1** · [下载 Shadowrocket.conf](https://raw.githubusercontent.com/shuangping080-cmd/Shadowrocket_Personal_Rule/main/dist/Shadowrocket.conf)

```text
https://raw.githubusercontent.com/shuangping080-cmd/Shadowrocket_Personal_Rule/main/dist/Shadowrocket.conf
```

1. 添加自己的代理节点或订阅。
2. 复制配置链接，导入 Shadowrocket。
3. 全局路由选择「配置」，开启连接。

## 🌐 分流策略

| 服务 | 策略组 | 默认出口 |
| --- | --- | --- |
| 国内服务 / PayPal | — | DIRECT |
| ChatGPT / Claude / Gemini | AI | US-AUTO |
| Telegram / WhatsApp / Instagram | SOCIAL | HK-AUTO |
| ZA Bank / HSBC | HK-FINANCE | DIRECT |
| Wise / Binance / TradingView | GLOBAL-FINANCE | SG-MANUAL |
| Amazon / eBay / Nike / Gymshark | SHOPPING | DIRECT |
| Spotify | SPOTIFY | DIRECT |
| Apple Intelligence / Siri AI | APPLE-AI | US-AUTO |
| Apple 普通服务 | APPLE-SERVICE | DIRECT |
| Apple 推送 | APPLE-PUSH | PROXY |
| 其他海外服务 | PROXY | 首页节点 |

**节点选择（共 17 个策略组）**

- PROXY 默认跟随首页节点，可切换 HK / US / SG / JP 自动测速。
- HK / US / SG：支持自动测速和手动固定节点；JP：自动测速。
- 其他地区直接在首页选节点；地区自动组过滤订阅提示节点。
- 已知 STUN/TURN 与隐私检测域名优先代理；未知 STUN 常见 UDP 端口拒绝，保留国内及业务例外。

升级后重新选择手动节点（初始 REJECT）；金融固定节点请关闭客户端全局低延迟自动切换选项。旧自定义模块中的 GLOBAL-AUTO / GLOBAL-MANUAL / TW / KR / DE / UK / NL / OTHER 请改用 PROXY。地区名称不保证真实出口，Apple 功能须满足官方服务资格。

### 🔒 隐私保护

代理不支持 UDP 时使用 Shadowrocket 原生 REJECT；已知隐私域名不依赖端口判断。未知 STUN 常见端口仍限制，保留国内兼容例外及 AI、通讯业务策略。DNS、IPv6 与 QUIC 设置不变；不伪造 STUN 响应。非接管流量、未知国内 ICE 端点等仍可能直连；需实机验证 WebRTC、DNS 与音视频功能。

## 🧩 自定义拓展

需要 Git 和 Python 3.10+。

```bash
git clone https://github.com/shuangping080-cmd/Shadowrocket_Personal_Rule.git
cd Shadowrocket_Personal_Rule
python scripts/build.py --interactive
```

选择所需模块，生成并导入配置。

添加个人规则：将 [TXT 模板](templates/custom-module.txt) 或 [JSON 模板](templates/custom-module.json) 复制到 `custom/`，填写域名、IP、远程规则及对应策略，再运行构建命令。

生成文件：`dist/Shadowrocket-Custom.local.conf`

---

本项目不提供代理节点。请遵守相关服务的使用条件。

[更新记录](CHANGELOG.md) · [第三方规则来源](THIRD_PARTY_NOTICES.md) · [MIT License](LICENSE)
