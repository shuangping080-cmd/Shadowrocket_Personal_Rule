# Shadowrocket Personal Rules

个人 Shadowrocket 分流规则 · v1.2.0

针对 iPhone 日常使用设计：国内服务直连，香港金融和国际金融独立管理，海外 AI 使用美国节点，海外通讯使用香港节点，普通海外服务跟随主节点。提供 23 个策略组和 468 条顶层规则。

本项目仅提供分流配置，不提供代理节点、机场订阅、账号或密码。

## 1. 使用方式

### 配置地址

[下载 Shadowrocket.conf（正式发布版）](https://raw.githubusercontent.com/shuangping080-cmd/Shadowrocket_Personal_Rule/main/dist/Shadowrocket.conf)

```text
https://raw.githubusercontent.com/shuangping080-cmd/Shadowrocket_Personal_Rule/main/dist/Shadowrocket.conf
```

### 导入及启用

1. 在 Shadowrocket 中添加自己的订阅或节点，确认能够连接。
2. 备份原有配置。在配置页面添加远程配置（可复制上方 Raw URL），或下载 .conf 文件后通过系统分享导入 Shadowrocket。具体菜单名称随客户端版本而异。
3. 选择导入的配置并设为使用配置，将首页全局路由切换为「配置」，开启连接。
4. 在策略组中确认香港、美国、新加坡等地区组存在可用节点；主节点选择默认 PROXY。
5. 在 SG-Stable 中手动选择一个可信的新加坡节点，再使用国际金融服务。如果需要香港金融或 AI 的固定出口，分别在 HK-Stable 或 US-Stable 中选择节点，并切换对应业务组。
6. 打开连接日志，检查实际命中规则、策略及节点；节点名称不等于真实出口地区。

本文件不内置自动更新地址。更新时可通过同一 Raw URL 重新下载或在客户端支持的远程配置界面手动更新，建议先备份。异常时切回旧配置并重新连接。

## 2. 分流规则总览

| 业务 | 默认策略 | 设计目的 |
| --- | --- | --- |
| 国内与局域网 | DIRECT | 避免国内业务绕行，保持内网可用 |
| 香港金融 | Finance-HK → DIRECT | 保留原网络环境，可切换 HK-Stable |
| 国际金融 | Finance-Global → SG-Stable | 独立固定新加坡节点，可手动选 DIRECT |
| 海外 AI | AI-US → 美国自动测速 | 统一美国地区，可切换 US-Stable |
| 海外通讯 | Social-HK → 香港自动测速 | 独立香港出口策略 |
| 普通海外 | 🚀 节点选择 → PROXY | 跟随主节点，可切换地区 |
| Spotify | Spotify-V1 → DIRECT | 独立切换香港节点 |
| Apple 普通服务 | 🍏 苹果服务 → DIRECT | 保留本地服务兼容性 |
| Apple 特殊服务 | Apple-Special → 美国自动测速 | 特定服务独立控制 |
| Apple 推送 | 🍎 苹果推送 → 主节点 | 推送链路独立控制 |
| 常见 STUN UDP | WebRTC-Privacy → REJECT | 对未被前置业务接管的指定端口进行控制 |

### 国内服务

微信、QQ、支付宝、淘宝、京东、美团、Bilibili、抖音、小红书、DeepSeek、豆包等国内核心域名优先 DIRECT；使用固定版本 China_Domain 和 GEOIP CN 补充。美团 api.neixin.cn、lx0.meituan.com 保留精确优先直连。并非所有第三方 SDK 或动态连接都一定属于国内核心域名。

### 金融服务

- 香港金融：ZA Bank、HSBC 香港、八达通等，默认 DIRECT，可手选香港稳定节点。
- 国际金融：Wise、PayPal、Binance、TradingView 等，默认 SG-Stable；必须先在稳定组内选定真实节点。稳定组保留 REJECT 占位，不应假定空组自动跨地区回退。

金融策略不会随主节点切换自动改变。第三方 CDN、统计 SDK 等关联域名不保证全部覆盖；使用可信出口，按实际日志核对，不应仅凭节点名称判断安全。

### AI 与海外通讯

ChatGPT / OpenAI、Claude、Gemini、Copilot、Grok、Perplexity、OpenRouter 等 AI 服务使用 AI-US；国内 AI 仍按国内规则直连。

WhatsApp、Telegram、Discord、Instagram、Threads、Facebook 等使用 Social-HK。Telegram 还包含锁定的官方 IPv4/IPv6 CIDR。动态媒体、通话和纯 IP 连接可能需要单独核对。

### 普通海外与 Spotify

X、YouTube、Reddit、Hacker News、LinkedIn、TikTok、GitHub 等普通海外流量随主节点选择。未匹配流量也由 FINAL 交给主节点；改变主组不应改变独立 AI、金融和通讯组。

Spotify-V1 默认 DIRECT，可独立选择香港节点；网页端和 App 出现地区不一致时，检查两者命中规则和实际出口。

### Apple 服务

Apple-Special、苹果服务、苹果推送分别管理特殊服务、一般服务和推送。部分 Apple DNS/系统服务保留兼容路径，不保证所有 Apple 流量使用同一出口。

## 3. 地区节点选择

| 地区 | 索引示例 |
| --- | --- |
| 香港 | HK、Hong Kong、香港 |
| 台湾 | TW、TWN、Taipei、台湾 |
| 日本 | JP、Japan、Tokyo、东京 |
| 美国 | US、USA、United States、美国 |
| 新加坡 | SG、Singapore、新加坡 |
| 韩国 | KR、KOR、Seoul、Busan、韩国 |
| 德国 | DE、DEU、Germany、Frankfurt |
| 英国 | UK、GB、GBR、London、英国 |
| 荷兰 | NL、NLD、Netherlands、Amsterdam |
| 其他 | 未命中上述地区标识的节点 |

地区组根据名称和国旗筛选，再进行自动测速（600 秒间隔）；HK-Stable、SG-Stable、US-Stable 为手动固定节点组。多地区混合名称不进入地区组或 OTHER，但主 PROXY 仍可直接选择节点。英国索引避免把常见 100GB、2GB、100 GB 容量标签当作国家代码。节点名称筛选不是地理位置检测。[地区索引](config/regions.json) 可供参考。

## 4. DNS 与隐私

- 代理 DNS 使用 Cloudflare DoH，备用 Google DoH；DIRECT 保留系统解析，代理 DNS 不增加系统回退。
- hijack-dns = :53 旨在接管进入隧道的传统 DNS 53 请求；不等于拦截应用 DoH、DoT 或 HTTPDNS。
- ipv6=false 和 prefer-ipv6=false 为配置设置，并不保证系统或其他设备的所有 IPv6 路径均被禁用。
- block-quic=all-proxy 拦截代理路径的 QUIC；节点不支持 UDP 时配置为 REJECT，不自动改为直连。
- WebRTC-Privacy 默认 REJECT，可手动切换主节点或 DIRECT。仅匹配未被前置业务规则处理的 UDP 3478、5349、19302–19309；GEOIP CN 兼容例外直连。它不是全端口防泄露开关。

规则顺序优先保护 LAN、国内精确例外及核心业务，再处理 Apple、金融、AI、通讯、Spotify 和隐私规则，随后由国内上游域名集、普通海外、GEOIP CN、Apple 补充及 FINAL 处理剩余流量。

系统绕过、TUN 排除、动态媒体端口及 Windows Proxy Share 旁路不一定受这些规则控制。无法保证绝对匿名性或无泄露。

## 5. 版本与维护

v1.2.0 经维护者 iPhone 日常使用测试并批准发布，英国容量误匹配已修复并通过模拟回归验证；修复后的客户端原生匹配仍建议复核。Mihomo、Windows、完整 DNS/IPv6 泄露测试不属于本次正式发布的验收范围。

main 仅保留用户使用的 Shadowrocket 配置、地区索引、说明及来源信息。构建脚本、测试、Mihomo 开发产物和审查资料保留在 [开发分支](https://github.com/shuangping080-cmd/Shadowrocket_Personal_Rule/tree/feature/region-index-expansion)。

第三方来源及授权范围见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。本仓库不包含个人节点凭据、原始设备日志或 MITM 证书。
