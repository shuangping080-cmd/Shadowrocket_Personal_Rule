# Shadowrocket Personal Rules

轻量、模块化、可拓展的 Shadowrocket 个人分流配置。

**国内直连 · 海外分流 · 独立策略 · 按需拓展**

## 🎯 适用人群

- 同时使用国内外网络服务的 iPhone 用户。
- 经常使用 AI、海外社交、银行及交易平台的用户。
- 希望自定义分流策略、长期维护个人配置的用户。

## 🚀 快速使用

**v1.3.0** · [下载 Shadowrocket.conf](https://raw.githubusercontent.com/shuangping080-cmd/Shadowrocket_Personal_Rule/main/dist/Shadowrocket.conf)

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
| 其他海外服务 | PROXY | GLOBAL-AUTO |

**节点选择（共 19 个策略组）**

- GLOBAL-AUTO / GLOBAL-MANUAL：全部地区节点自动测速 / 手动选择。
- HK / US / SG：支持自动测速和手动固定节点；JP：自动测速。
- 其他地区通过全球组选择；订阅提示节点不参与个人组测速。
- WebRTC 指定 STUN UDP 端口默认 REJECT，保留国内及业务例外。

升级后重新选择手动节点（初始 REJECT）；金融固定节点请关闭客户端全局低延迟自动切换选项。旧自定义模块中的 TW / KR / DE / UK / NL / OTHER 请改用全球组。地区名称不保证真实出口，Apple 功能须满足官方服务资格。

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
