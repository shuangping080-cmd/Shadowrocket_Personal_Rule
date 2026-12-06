# Shadowrocket Personal Rules

面向 iPhone Shadowrocket 的个人流量分流配置。它不提供代理节点、机场订阅或账号；它负责判断不同业务的流量应该直连、进入哪个地区策略，或在特定隐私场景下拒绝连接。

当前文档对应分支：**upgrade/v1.2.0-privacy-routing**  
配置版本：**v1.2.0（候选版）**

> v1.2.0 目前是开发候选配置，尚未完成 iPhone / Windows 实机验收，也未合并 main、创建正式 Tag 或发布稳定订阅。静态构建和自动化测试通过，不代表真实设备上的业务、DNS、IPv6、WebRTC 或节点出口已经验证通过。

## 1. 分流设计目标

这份规则不是简单地把国内流量设为 DIRECT、国外流量设为 PROXY，而是按业务属性和实际使用场景分配出口。核心目标如下：

1. **国内服务优先直连。** 微信、支付、电商、影音、校园和常用国内服务尽量走本地网络，减少不必要的代理绕行，避免国内 App 因出口地区变化而出现登录、定位、支付或接口异常。
2. **金融服务按使用地区区分。** 香港银行及本地金融服务默认直连，并保留香港节点选项；国际支付、交易和行情服务使用新加坡策略，避免与普通海外流量混在一起。
3. **AI 服务统一使用美国出口。** OpenAI、Claude、Gemini、Copilot、Grok、Perplexity 以及其他 AI 产品使用美国策略；中国本地 AI 服务仍按国内直连规则处理。
4. **海外通讯服务固定香港策略。** WhatsApp、Telegram、Discord、Instagram、Threads、Facebook 等集中到香港策略组，便于统一管理和排查通讯、媒体连接问题。
5. **普通海外服务不额外制造策略组。** X、YouTube、Reddit、Hacker News、LinkedIn、TikTok 等跟随主节点选择，保留用户切换整体代理出口的自由。
6. **Spotify 独立控制。** 默认直连，同时允许单独切换香港节点，不跟随普通海外流量或通讯策略。
7. **隐私控制明确且有边界。** 对部分常见 WebRTC/STUN UDP 端口提供独立策略；默认拒绝未被前置业务规则和国内兼容例外接管的匹配流量。它不是全协议、全端口的防泄露方案。

设计原则是：**先保证业务归属清楚，再决定出口地区；能精确匹配就不扩大规则范围；不确定的流量交给主策略或明确的隐私策略，而不是随意加入大范围直连。**

## 2. 流量分流总览

| 业务类别 | 代表服务 | 默认策略 | 设计目的 |
| --- | --- | --- | --- |
| 局域网与本机 | 私有网段、localhost、.local | DIRECT | 保持本地设备发现、内网访问和回环服务正常 |
| 国内服务 | 微信、支付宝、淘宝、京东、美团、B站、抖音、DeepSeek、豆包等 | DIRECT | 国内服务使用本地网络，减少跨境绕行 |
| 香港金融 | ZA Bank、汇丰香港、八达通等 | DIRECT，可选香港节点 | 默认保持本地/香港网络环境，必要时可手动切换香港出口 |
| 国际金融 | Wise、PayPal、Binance、TradingView 等 | 新加坡节点策略 | 将国际支付、交易和行情流量与普通代理分离 |
| AI 服务 | ChatGPT、OpenAI API、Claude、Gemini、Copilot、Grok、Perplexity 等 | 美国节点自动测速 | 统一美国出口，减少不同 AI 服务之间的地区差异 |
| 海外通讯 | WhatsApp、Telegram、Discord、Instagram、Threads、Facebook | 香港节点自动测速 | 统一通讯类应用的地区策略，方便切换和故障排查 |
| 普通海外服务 | X、YouTube、Reddit、Hacker News、LinkedIn、TikTok 等 | 主节点选择 | 不为普通海外服务增加不必要的专用策略组 |
| Spotify | Spotify 网站、API 和 CDN 域名 | DIRECT，可选香港节点 | 独立处理客户端与网页版的地区一致性问题 |
| Apple | Apple 特殊服务、普通服务、推送 | 分组处理 | 避免把所有 Apple 域名强制交给同一个出口 |
| 常见 WebRTC/STUN UDP | UDP 3478、5349、19302–19309 | 隐私策略，默认 REJECT | 限制部分常见 STUN 流量的直连暴露风险 |

以上是策略意图和配置默认值，不代表所有 App 的每一个连接都只使用表中列出的域名或端口。应用可能使用第三方 CDN、动态 IP、纯 IP 媒体连接或其他协议；遇到异常时应以 Shadowrocket 连接日志中的实际目标和命中规则为准。

## 3. 各类业务的具体策略

### 3.1 国内服务：DIRECT 优先

国内规则由本地维护的精确域名和域名后缀，与固定版本的 China_Domain 上游规则共同组成。

覆盖范围包括：

- 即时通讯与支付：微信、WeChat Pay、QQ、支付宝、银联等。
- 电商与生活服务：淘宝、天猫、阿里、京东、美团、大众点评、拼多多、小红书、得物等。
- 视频与内容：Bilibili、抖音等。
- 网络与设备服务：运营商、部分国产手机厂商及常用国内服务。
- 国内 AI：DeepSeek、豆包等。
- 校园、办公与招聘：学习平台、钉钉、腾讯会议、BOSS 直聘等。

其中，China-Override 用于放置必须优先直连的精确业务域名。目前包含：

- api.neixin.cn
- lx0.meituan.com

这类规则的作用是处理特定接口被其他规则或网络环境错误分流的问题。新增国内例外时优先添加准确主机名，不要为了修复一个接口就把整个 CDN、云厂商或共享域名后缀设为 DIRECT。

本地 China 规则之后还会加载锁定版本的 blackmatrix7 China_Domain.list；更后面保留 GEOIP,CN 直连兜底。国内规则并不意味着所有中国 IP 或所有带 .cn 的连接都一定直连，最终仍取决于规则优先级、DNS 解析和流量是否进入 Shadowrocket。

### 3.2 香港金融：默认直连，保留香港出口

Finance-HK 单独匹配香港金融业务，目前包括：

- ZA Bank / ZA 相关域名
- HSBC 香港
- 八达通及相关服务

策略组 Finance-HK 默认选择 DIRECT，并提供 HK-Stable 作为手动香港出口选项。

这样设计是为了避免银行类业务被普通代理组自动切换到其他地区。若确实需要香港代理出口，可以在策略组中手动切换；切换前应确认节点来源可信、实际出口符合预期。不要仅凭节点名称或 IP 纯度检测分数判断银行访问环境是否安全。

### 3.3 国际金融：新加坡策略

Finance-Global 用于国际支付、交易和行情服务，目前覆盖：

- Wise / TransferWise
- PayPal
- Binance 及相关静态资源域名
- TradingView

策略组默认选择 SG-Stable，即新加坡手动节点策略，同时保留 DIRECT 选项。

将国际金融单独分组，是为了避免这类服务跟随普通海外流量在香港、日本、美国等地区之间切换。若 SG-Stable 没有可用节点，配置不会自动替用户选择其他地区；应先检查节点命名、地区过滤和实际出口，再决定是否使用 DIRECT。

### 3.4 AI 服务：统一美国出口

AI-US 是独立的美国策略组。规则不是只匹配 ChatGPT，而是覆盖多家 AI 服务和相关基础设施，例如：

- OpenAI：ChatGPT、OpenAI API、Sora 及相关静态资源。
- Anthropic：Claude、Claude API 相关域名及内容资源。
- Google：Gemini、AI Studio、Generative Language、NotebookLM、相关 Google AI API。
- Microsoft / GitHub：Copilot、GitHub Copilot 及其相关服务。
- 其他 AI 产品：Grok、Perplexity、Poe、OpenRouter、Mistral、Cohere、Hugging Face、Groq、Cerebras、Together、Replicate 等。
- AI 开发工具与生成式产品：Cursor、Windsurf、Devin、Midjourney、Runway、Luma、Suno、ElevenLabs、Manus、Dify 等。

AI-US 默认使用美国自动测速组，另外提供 US-Stable 供手动选择。自动组优先保留日常使用的便利性；稳定组用于需要固定美国节点、排查地区变化或验证特定服务的场景。

国内 AI 服务（例如 DeepSeek、豆包）由前置国内规则处理，不应因为它们属于 AI 产品就被统一送往美国。

注意：AI 网站/API 的域名分流不等于实时语音、视频或其他媒体链路也必然走相同出口。媒体服务可能使用动态 IP、第三方服务或独立 UDP 连接，需要单独查看日志和实测。

### 3.5 海外通讯：香港策略

Social-HK 负责海外通讯和 Meta 生态服务，主要包括：

- Meta：Instagram、Threads、Facebook 及相关 CDN/资源域名。
- WhatsApp：网站、客户端和相关服务域名。
- Telegram：网站、客户端、资源和下载相关域名。
- Discord：网站、客户端、附件、CDN 及相关服务域名。

Social-HK 默认使用香港自动测速组，避免通讯应用跟随主策略随机切换地区。

Telegram 除域名规则外，还维护官方公布的 IPv4/IPv6 CIDR 锁定快照。这样可以覆盖部分无法仅通过域名识别的 Telegram IP 连接。当前锁定清单由 upstream/sources.lock.json 管理，来源为 Telegram 官方 CIDR 文件。

需要注意：域名和官方 IP 段不能保证覆盖所有语音/视频媒体连接。Discord 等服务可能在会话建立后动态下发媒体 IP 和端口；不能为了让通话恢复就直接把大段云厂商 IP 或 CDN 网段设为香港策略。应先定位真实目标，再评估精确例外。

### 3.6 普通海外服务：跟随主节点

以下服务不单独创建地区策略组，而是直接使用主策略组「🚀 节点选择」：

- X / Twitter
- YouTube 及视频资源域名
- Reddit
- Hacker News
- LinkedIn
- TikTok
- GitHub、Google、Microsoft、Steam 社区等其他明确列入 Global.list 的服务

主策略组默认选择 PROXY，并允许用户在订阅代理、香港、新加坡、日本、美国、台湾、韩国和其他地区节点组之间切换。

这种方式有意减少策略组数量：普通海外服务只需要遵循用户当前的整体代理选择，不需要为每个平台单独维护一套节点策略。

### 3.7 Spotify：独立直连 / 香港切换

Spotify 使用独立策略组 Spotify-V1，不跟随 Social-HK 或主节点策略。

- 默认：DIRECT。
- 可选：香港自动测速节点。

规则覆盖 Spotify 主域名、客户端/API、静态资源、CDN 和部分相关服务域名。

独立分组的主要目的，是避免网页版与客户端因命中不同规则而使用不同地区出口。若出现地区不一致、客户端 Offline 或播放异常，应检查客户端实际命中的域名/IP、Spotify-V1 当前选择和真实出口，而不是只根据浏览器能否播放判断规则正确。

### 3.8 Apple：特殊服务、普通服务和推送分开处理

Apple 不是一个统一的代理目标，配置将它拆分为三个层次：

- **Apple-Special**：例如 Private Relay 相关域名、部分特殊 Apple 服务。默认使用美国节点策略，也允许切换主策略、PROXY、DIRECT 或 REJECT。
- **🍏 苹果服务**：Apple、iCloud、CloudKit、Apple CDN、mzstatic 等普通服务域名。默认 DIRECT，可切换主策略或 PROXY。
- **🍎 苹果推送**：push.apple.com 等推送相关域名。默认使用主节点策略，并保留 PROXY / DIRECT 选项。

此外，配置还加载固定版本的 Apple 规则补充集。Apple 的系统解析、Host 映射和 skip-proxy 也会影响实际链路，因此不能仅凭 Apple 域名命中某个策略就断言所有 Apple 系统流量都经过同一代理出口。

## 4. 隐私与 WebRTC 控制

v1.2.0 增加了 Privacy-Exception、Privacy-WebRTC 和 WebRTC-Privacy 三部分，用于控制部分常见 STUN/TURN UDP 端口。

### 4.1 当前匹配范围

| 条件 | 命中策略 | 说明 |
| --- | --- | --- |
| UDP 3478，且 GEOIP=CN | DIRECT | 国内兼容例外，可能暴露国内公网 IP |
| UDP 5349，且 GEOIP=CN | DIRECT | 国内兼容例外，可能暴露国内公网 IP |
| UDP 19302–19309，且 GEOIP=CN | DIRECT | 国内兼容例外，可能暴露国内公网 IP |
| UDP 3478 / 5349 / 19302–19309，未被前置规则接管 | WebRTC-Privacy | 由独立策略组决定处理方式 |

WebRTC-Privacy 提供三个选择：

| 选择 | 行为 | 适用取向 |
| --- | --- | --- |
| REJECT（默认） | 拒绝命中的流量 | 隐私优先，可能导致通话建立失败或触发应用回退 |
| 🚀 节点选择 | 交给主策略组处理 | 兼容优先，但必须确认主策略实际选择的出口和节点 UDP 能力 |
| DIRECT | 直接连接 | 可能暴露本机公网地址，仅在理解风险后使用 |

这个策略组只影响命中 Privacy-WebRTC.list 的连接，不能覆盖前面已经命中的业务规则或国内兼容例外。若某条连接在前面的 Social-HK、Telegram IP 或国内规则中已经匹配，就不会再进入后面的隐私规则。

### 4.2 明确不覆盖的范围

这不是完整的 WebRTC 检测器，也不是绝对防泄露开关。当前规则仅针对以下常见 UDP 端口：

- UDP 3478
- UDP 5349
- UDP 19302–19309

当前没有统一拦截 TCP 3478/5349、TLS TURN 443、UDP 443、动态媒体端口、所有 ICE candidate 或所有纯 IP 媒体连接。端口匹配也无法证明流量一定是 WebRTC；其他恰好使用这些端口的 UDP 业务同样可能受影响。

配置没有全局封禁 UDP，也没有伪造 STUN 响应。国内 STUN 兼容例外可能直接暴露国内公网 IP；GeoIP 误判也会改变规则结果。因此不要把检测网站显示的单一指标或本地静态测试通过，解释成“没有任何 IP 泄露”。

## 5. DNS、IPv6 与系统网络设置

General.conf 保留了原有 DNS/TUN 基础设置，v1.2.0 的候选行为变化集中在传统 DNS 53 端口接管范围。

- 主 DNS：Cloudflare DoH，标记为通过 proxy 策略。
- 备用 DNS：Google DoH，标记为通过 proxy 策略。
- dns-fallback-system=false：代理 DNS 失败时不增加系统 DNS 回退。
- dns-direct-system=true：DIRECT 流量保留系统/就近 DNS 解析，这是国内服务直连设计的一部分。
- hijack-dns=:53：候选通配写法，目标是接管进入隧道的传统 DNS 53 请求；客户端对 UDP/TCP、IPv6 和自定义内网 DNS 的实际行为仍待实机验证。
- ipv6=false、prefer-ipv6=false：沿用原有设置，不代表操作系统、其他网卡或 Windows 原生 IPv6 已被全面关闭。
- udp-policy-not-supported-behaviour=REJECT：节点不支持 UDP 时拒绝该策略流量，不自动降级为 DIRECT。
- block-quic=all-proxy：保留既有 QUIC 设置，不等同于全面 WebRTC 防护。

Host.conf 保留 localhost、反向解析、.local 以及部分 Apple 域名的系统解析映射。skip-proxy 和 tun-excluded-routes 也会影响哪些流量进入代理处理路径；被系统绕过或从隧道路由中排除的流量，不能指望后面的规则再次控制。

特别说明：传统 DNS 53 劫持不会自动阻止浏览器 DoH（HTTPS 443）、应用 HTTPDNS 或 DoT（通常 TCP 853）。这些连接是否被代理、如何解析，仍取决于应用实现、系统网络路径和规则命中情况。

详细边界、回滚值和验证方法见 [隐私与分流边界说明](docs/privacy.md)。

## 6. 策略组说明

配置共定义 20 个策略组。

| 策略组 | 类型 / 默认选择 | 用途 |
| --- | --- | --- |
| 🚀 节点选择 | select，默认 PROXY | 普通海外流量的总入口，可手动选择代理或地区组 |
| 🇭🇰 香港节点 | url-test | 按节点名称筛选香港节点并自动测速 |
| 🇹🇼 台湾节点 | url-test | 按节点名称筛选台湾节点并自动测速 |
| 🇯🇵 日本节点 | url-test | 按节点名称筛选日本节点并自动测速 |
| 🇺🇸 美国节点 | url-test | 按节点名称筛选美国节点并自动测速 |
| 🇸🇬 新加坡节点 | url-test | 按节点名称筛选新加坡节点并自动测速 |
| 🇰🇷 韩国节点 | url-test | 按节点名称筛选韩国节点并自动测速 |
| 🌐 其他节点 | url-test | 排除已识别地区标签后的其他节点 |
| Apple-Special | select，默认美国节点 | Apple 特殊服务 |
| 🍏 苹果服务 | select，默认 DIRECT | Apple 普通服务 |
| 🍎 苹果推送 | select，默认主节点 | Apple 推送 |
| Finance-HK | select，默认 DIRECT | 香港金融 |
| Finance-Global | select，默认 SG-Stable | 国际金融 |
| Social-HK | select，默认香港节点 | 海外通讯 |
| AI-US | select，默认美国自动组 | AI 服务，可切换 US-Stable |
| Spotify-V1 | select，默认 DIRECT | Spotify，可切换香港节点 |
| HK-Stable | select，默认 REJECT 占位 | 手动选择香港稳定节点 |
| SG-Stable | select，默认 REJECT 占位 | 手动选择新加坡稳定节点 |
| US-Stable | select，默认 REJECT 占位 | 手动选择美国稳定节点 |
| WebRTC-Privacy | select，默认 REJECT | 常见 WebRTC/STUN UDP 隐私策略 |

地区自动测速组通过节点名称正则筛选候选，测速地址为 gstatic generate_204，间隔 600 秒、容差 0、超时 5 秒。地区过滤规则会排除同时包含多个地区标识的歧义节点，避免一个名称不清楚的节点同时进入多个地区组。

稳定组使用地区正则筛选节点，默认保留 REJECT 占位，不会在没有合适候选时自动选择其他地区。节点名称只能用于筛选，不能证明节点真实地理位置或运营商出口。

## 7. 规则优先级

规则顺序是配置行为的一部分。当前构建顺序如下：

1. LAN：本机、局域网和私有地址直连。
2. China-Override：国内精确业务例外。
3. Overseas-Override：海外精确例外预留位置，目前为空。
4. China：本地维护的国内核心域名直连。
5. Apple：Apple 特殊服务、普通服务和推送的精确规则。
6. Finance-HK：香港金融。
7. Finance-Global：国际金融。
8. AI-US：美国 AI 服务。
9. Social-HK：香港通讯服务。
10. Telegram-IP：官方锁定 CIDR，交给 Social-HK。
11. Spotify：Spotify 独立策略。
12. Privacy-Exception：国内常见 STUN UDP 兼容例外。
13. Privacy-WebRTC：其他匹配的常见 STUN UDP 端口。
14. China 上游域名集：固定版本的 China_Domain。
15. Global：普通海外服务，跟随主节点。
16. Fallback：GEOIP CN 直连兜底。
17. Apple-Push / Apple-Rules / Apple-Domains：Apple 上游补充规则。
18. Final：未命中前面规则的流量交给「🚀 节点选择」。

规则按顺序匹配时，前面的规则可能决定后面规则无法再处理同一连接。例如，明确的 Social-HK 业务域名和 Telegram 锁定 IP 优先于 Privacy-WebRTC；国内 STUN 例外也优先于后续隐私规则。远程 China 域名集位于 Global 之前，因此它可能覆盖 Global 中部分相同域名；当前已明确保留 office.com 和 microsoftonline.com 的既有 DIRECT 行为，详见 [远程规则覆盖审查](docs/remote-overlaps.md)。

## 8. 仓库结构与配置文件职责

仓库采用模块化维护，最终仍构建为一份 Shadowrocket 配置。

| 路径 | 职责 | 是否建议直接修改 |
| --- | --- | --- |
| config/General.conf | DNS、TUN、IPv6、UDP 等全局网络参数 | 仅在明确理解影响后修改 |
| config/Host.conf | Host 映射和系统解析例外 | 仅按具体兼容需求修改 |
| config/ProxyGroup.conf | 策略组、候选节点、默认选择和测速参数 | 是，修改后需验证组名与默认值 |
| config/regions.json | 地区节点名称识别词表 | 是，节点命名变化时维护 |
| rules/*.list | 按业务类别维护的本地规则 | 是，优先精确匹配并添加回归用例 |
| upstream/sources.yaml | 上游规则来源、更新模式和审核策略 | 谨慎修改 |
| upstream/sources.lock.json | 上游固定版本、Commit、数量和 SHA-256 | 通过更新脚本生成，不建议手工改 |
| scripts/ | 构建、解析、更新、覆盖审计、验证和发布逻辑 | 代码变更需配套测试 |
| tests/ | 路由、隐私、规则和发布流程测试 | 新增规则时同步补充 |
| docs/ | 隐私边界、验收、发布、覆盖审查等文档 | 随行为变化同步更新 |
| dist/Shadowrocket.conf | 最终生成、供 Shadowrocket 导入的配置 | 不直接编辑，由构建脚本生成 |

主要规则文件：

- China.list / China-Override.list：国内核心直连和精确例外。
- Finance-HK.list / Finance-Global.list：香港金融和国际金融。
- AI-US.list：美国 AI 服务域名。
- Social-HK.list：香港通讯和社交服务域名。
- Spotify.list：Spotify 独立分流。
- Apple.list：Apple 特殊服务、普通服务和推送。
- Global.list：跟随主节点的普通海外服务。
- LAN.list：局域网、本机和私有地址。
- Privacy-Exception.list / Privacy-WebRTC.list：常见 STUN UDP 端口的国内兼容例外和隐私处理。
- Fallback.list / Final.list：国内 IP 兜底和最终策略。

## 9. 上游规则与维护原则

上游来源不是全部自动合并。当前 sources.yaml 将不同来源分为自动更新、人工审核和仅报告候选：

- China：来自 [blackmatrix7/ios_rule_script](https://github.com/blackmatrix7/ios_rule_script) 的 China_Domain，按固定版本锁定后使用。
- Telegram-IP：来自 [Telegram 官方 CIDR 清单](https://core.telegram.org/resources/cidr.txt)，更新时校验地址范围、IPv4/IPv6 和变更数量。
- Apple-Push、Apple-Rules：来自 [LingJingMaster/Shadowrocket-Rules](https://github.com/LingJingMaster/Shadowrocket-Rules)，人工审核后锁定。
- Apple-Domains：来自 blackmatrix7 的 Apple_Domain，人工审核后锁定。
- WhatsApp、Telegram、Discord、Instagram、Spotify 等社区规则源：当前用于 report-only 对照，不直接自动写入最终配置。
- Finance-HK、Finance-Global、AI-US：由本地人工维护和审核，不直接用大而全的上游规则覆盖现有策略。

sources.lock.json 记录实际使用的上游 Commit、URL、条数和 SHA-256。这样可以避免上游仓库发生变化后，用户在没有审查的情况下自动获得不可预期的规则变更。

更新上游后，应审查差异、规则优先级、远程覆盖和业务回归结果，再决定是否接受。不要把“上游更新成功”直接等同于“分流结果正确”。

## 10. 构建与验证

需要 Python 3.10 或更高版本。仓库使用 Python 脚本构建，不需要安装代理节点或额外运行时。

在仓库根目录执行：

~~~bash
# 根据 config/、rules/ 和 upstream/ 生成最终配置
python scripts/build.py

# 检查 dist 是否与当前源码完全一致
python scripts/build.py --check

# 执行静态校验、离线路由用例和单元测试
python scripts/validate.py

# 在线校验固定上游内容、哈希和相关路由覆盖
python scripts/validate.py --online
~~~

构建会按既定顺序合并本地规则和锁定上游规则，生成 dist/Shadowrocket.conf。请修改源码后重新构建，不要只手动修改 dist，否则下一次构建会覆盖改动。

GitHub Actions 会在相关分支 Push / Pull Request 时执行构建一致性与验证任务。上游更新流程会生成可审查的候选变更，而不是把所有社区规则直接自动灌入正式配置。

## 11. 安装与使用

1. 在 Shadowrocket 中先保留当前可用配置作为备份。
2. 下载当前候选分支生成的 [Shadowrocket.conf](https://raw.githubusercontent.com/shuangping080-cmd/Shadowrocket_Personal_Rule/upgrade/v1.2.0-privacy-routing/dist/Shadowrocket.conf)。
3. 将文件导入 Shadowrocket，并以配置模式使用。
4. 使用自己的代理订阅/节点。仓库不包含节点信息、订阅地址或账号。
5. 导入后检查策略组默认选择，重点确认 AI-US、Finance-HK、Finance-Global、Social-HK、Spotify-V1 和 WebRTC-Privacy。
6. 按 [iPhone 验收清单](docs/acceptance.md) 检查国内业务、金融、AI、通讯、Spotify、Apple、DNS、IPv6 和 UDP。
7. 如出现业务异常，先查看连接日志中的目标域名/IP、端口、协议和命中规则，再调整单条精确规则；不要一次性修改多个策略组。

候选配置没有稳定订阅更新地址。只有在完成设备验收、审查并经维护者明确批准发布后，才应使用 release 分支的稳定 URL。当前不能把候选分支下载地址当作长期稳定订阅。

## 12. 已知限制与验收状态

v1.2.0 的代码、构建器和自动化测试已经覆盖规则解析、首匹配路由模型、隐私规则语法、固定上游校验和发布流程测试。但以下项目仍需要真实设备和网络环境验证：

- 目标 iPhone 的 iOS 与 Shadowrocket 版本兼容性。
- hijack-dns=:53 对 UDP/TCP、IPv6 和自定义内网 DNS 的实际接管效果。
- DoH、HTTPDNS、DoT 和系统服务的真实解析路径。
- iPhone Wi-Fi、蜂窝网络以及 Windows 热点 / Proxy Share 场景。
- IPv6 实际可达性、TUN 接管范围和系统绕过流量。
- WebRTC ICE/STUN/TURN、动态媒体端口和节点 UDP 能力。
- 微信、美团、B站、Spotify、WhatsApp、Discord、Telegram、AI、Apple 和金融服务的真实业务体验。
- 地区节点筛选、空组行为、选择缓存和实际出口位置。

静态模型不运行真实 DNS，不查询实时 GeoIP，也不模拟 iOS 内核、应用层 DoH 或所有域名/IP 重匹配行为。构建成功不等于真实网络安全验收通过。

验收与排错入口：

- [iPhone 验收清单](docs/acceptance.md)
- [隐私与分流边界](docs/privacy.md)
- [v1.2.0 验证记录](docs/verification-v1.2.0.md)
- [v1.2.0 升级审查](docs/review-v1.2.0.md)
- [远程规则覆盖审查](docs/remote-overlaps.md)
- [Windows Proxy Share 场景](docs/windows-proxy-share.md)
- [发布与回滚说明](docs/release.md)
- [第三方规则来源声明](THIRD_PARTY_NOTICES.md)

## 13. 版本与安全说明

- 当前 VERSION 为 1.2.0，属于候选版本。
- 不包含任何代理节点、机场订阅、个人账号或密码。
- 不包含 MITM 证书或解密配置。
- 不上传个人公网 IP、节点凭据、订阅链接或未经脱敏的抓包。
- 规则不提供匿名性保证，也不能代替应用自身的隐私设置和系统安全配置。
- 任何可能改变金融出口、国内直连、DNS、IPv6 或 UDP 行为的修改，都应先审查差异，再执行设备验收。

---

本项目是个人分流规则与自动化维护工程。欢迎基于实际连接日志提出精确规则改进，但请同时说明业务场景、目标域名/IP、协议、端口、预期策略和复现结果。
