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

| 服务 | 默认出口 |
| --- | --- |
| 🏠 国内服务 | DIRECT |
| 🤖 ChatGPT / Claude / Gemini | 🇺🇸 美国 |
| 💬 Telegram / WhatsApp / Discord | 🇭🇰 香港 |
| 🏦 ZA Bank / HSBC | DIRECT |
| 💰 PayPal CN | DIRECT |
| 💳 Wise / Binance / TradingView | 🇸🇬 SG-MANUAL |
| 🛍️ Amazon / eBay / Nike / Gymshark | DIRECT · 可手动选择地区 |
| 🎵 Spotify | DIRECT |
| 🧠 Apple Intelligence / Siri AI | 🇺🇸 美国 |
| 🍏 Apple 普通服务 | DIRECT |
| 🍎 Apple 推送 | PROXY |
| 🎬 YouTube / Netflix / X 等 | PROXY |
| 🛡️ WebRTC 隐私 | REJECT（指定 STUN UDP 端口） |

19 个策略组：PROXY → 全球自动/手动 → 业务 → HK / US / SG / JP。其他地区在 GLOBAL-MANUAL 中选择。购物及 Apple 专项保留，WebRTC 指定端口固定 REJECT，不再单列策略组。升级后请重新确认手动策略，尤其是金融稳定节点（手动组初始 REJECT）；地区名称不代表真实出口。为保持固定节点，请关闭客户端全局的低延迟自动切换选项。旧自定义模块如引用 TW / KR / DE / UK / NL / OTHER，请改用 GLOBAL-AUTO 或 GLOBAL-MANUAL。Apple 功能须满足官方服务资格。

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
