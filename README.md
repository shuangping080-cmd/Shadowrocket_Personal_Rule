# Shadowrocket Personal Rules

轻量、模块化、可拓展的 Shadowrocket 个人分流配置。

**国内直连 · 海外分流 · 独立策略 · 按需拓展**

## 🎯 适用人群

- 同时使用国内外网络服务的 iPhone 用户。
- 经常使用 AI、海外社交、银行及交易平台的用户。
- 希望自定义分流策略、长期维护个人配置的用户。

## 🚀 快速使用

**v1.4.0 beta（测试分支）** · [下载 Shadowrocket.conf](https://raw.githubusercontent.com/shuangping080-cmd/Shadowrocket_Personal_Rule/upgrade/v1.4.0-dns-performance/dist/Shadowrocket.conf)

```text
https://raw.githubusercontent.com/shuangping080-cmd/Shadowrocket_Personal_Rule/upgrade/v1.4.0-dns-performance/dist/Shadowrocket.conf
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
| Wise / Binance / TradingView | GLOBAL-FINANCE | SG-AUTO |
| Amazon / eBay / Nike / Gymshark | SHOPPING | DIRECT |
| Spotify | SPOTIFY | DIRECT |
| Apple Intelligence / Siri AI | APPLE-AI | US-AUTO |
| Apple 普通服务 | APPLE-SERVICE | DIRECT |
| Apple 推送 | APPLE-PUSH | PROXY |
| 其他海外服务 | PROXY | 首页节点 |

**节点选择（共 14 个策略组）**

- PROXY 默认跟随首页节点，可切换 HK / US / SG / JP 自动测速。
- HK / US / SG / JP 地区节点组统一采用 URL-Test，不再提供独立手动节点组。
- 其他地区直接在首页选节点；地区自动组过滤订阅提示节点。
- 已知 STUN/TURN 与隐私检测域名优先代理；未知 STUN 常见 UDP 端口拒绝，保留国内及业务例外。

业务组保留出口选择，首页仍可手动选择节点。国际金融默认 SG-AUTO，香港金融默认 DIRECT（可选 HK-AUTO）；自动测速可能切换公网 IP，金融业务如需稳定出口请另行选择固定节点方案。旧自定义模块中的 HK/US/SG-MANUAL 或 STABLE 别名请改为 HK/US/SG；旧 GLOBAL-AUTO / GLOBAL-MANUAL / TW / KR / DE / UK / NL / OTHER 请改用 PROXY。地区名称不保证真实出口，Apple 功能须满足官方服务资格。

### 🔒 隐私保护

代理不支持 UDP 时使用 Shadowrocket 原生 REJECT；已知隐私域名不依赖端口判断。未知 STUN 常见端口仍限制，保留国内兼容例外及 AI、通讯业务策略。DNS、IPv6 与 QUIC 设置不变；不伪造 STUN 响应。非接管流量、未知国内 ICE 端点等仍可能直连；需实机验证 WebRTC、DNS 与音视频功能。

## DNS 性能测试

四个地区自动组采用 1800 秒检测周期、100 ms 容忍值。默认 DNS、IPv6、QUIC 和隐私保护保持不变。参见 [DNS 对照测试](DNS-PERFORMANCE.md)。正式版仍在 main。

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
