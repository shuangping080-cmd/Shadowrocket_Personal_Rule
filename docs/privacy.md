# v1.2.0 候选版：隐私与分流边界

状态：代码与模型候选，尚未通过 iPhone/Windows 实机验收。静态测试不是防泄露证明。配置只控制进入 Shadowrocket 的流量，DIRECT 和保留的系统绕过流量并不匿名。

## 语法与版本依据

已查阅开发者发布的 [App Store 页面与版本记录](https://apps.apple.com/us/app/shadowrocket/id932747118)。其中包含逻辑规则和 UDP 匹配的修订记录，能够确认这些功能存在，但它不提供完整版本化配置语法或最低兼容版本。

本次采用原规则来源维护者 [LingJingMaster 的配置](https://github.com/LingJingMaster/Shadowrocket-Rules/blob/main/Shadowrocket.conf) 中实际使用的 `AND,((PROTOCOL,UDP),(DST-PORT,3478),(GEOIP,CN)),策略` 及 `19302-19309` 范围写法；用 [GMOogway 配置说明](https://github.com/GMOogway/shadowrocket-rules/blob/master/docs/01.shadowrocket_configure.md) 交叉核对逻辑规则格式。它们是各项目作者的一手发布资料，不是 Shadowrocket 官方兼容性保证。资料检查日期：2026-12-04。发布前必须记录手机版本/构建号，在该版本验证配置导入和真实规则日志；目前尚未取得用户版本号，也没有 iOS 内核可运行，不能确认最低支持版本。

解析器支持本次必要的 AND，嵌套 AND、域名、CIDR、GEOIP、UDP/TCP 和目标端口；PROTOCOL 只允许嵌套。OR/NOT 不需要，因此明确拒绝。上限为 8 层语义嵌套、每个 AND 2–16 个操作数、规则文本 8192 字符。拒绝不平衡括号、空字段、未知类型、段注入、协议拼写错误、越界/反向端口范围、静态矛盾及未知策略组。

本地模型以已提供的域名/IP/国家/端口为输入，按首个匹配返回策略名称，不运行 DNS、不查询 GeoIP 数据库、不模拟 iOS 的域名/IP 重匹配优先级、代理组缓存和真实流量。嵌套支持是解析器能力，当前发行配置仅使用一层 AND，以减少兼容风险。

## 匹配顺序和两种选择

构建顺序为：LAN → 国内精确例外 → 海外精确例外 → 国内核心 → Apple 精确服务 → 金融 → AI → 社交 → 锁定 Telegram CIDR → Spotify → Privacy-Exception → Privacy-WebRTC → 固定 China 表 → 普通海外 → GEOIP CN → 旧 Apple 补充 → FINAL。

- 已确认的国内精确直连、DeepSeek、豆包、社交、AI、金融、Apple 精确规则及 Spotify 的优先级保留。已有 `discord.media`、WhatsApp 域名和 Telegram 锁定 IP 优先于隐私规则，避免用一条泛端口规则覆盖所有业务。
- `Privacy-Exception.list` 对 UDP 3478、5349、19302–19309 且 GEOIP=CN 的连接 DIRECT。这是兼容性选择，可能向国内 STUN 服务暴露国内公网 IP。GeoIP 误判也可能改变结果。
- `Privacy-WebRTC.list` 对尚未被前面规则命中的上述 UDP 端口交给 `WebRTC-Privacy`。在协议/端口已知而国家未知时仍进入隐私组。
- 隐私组位于远程 China 表之前：只被远程表覆盖而没有本地业务例外的域名，若国家尚未知，常见 STUN 端口会先进入隐私组。这是有意设计，不能声称保留了每一种远程表端口路径。

`WebRTC-Privacy` 在同一份配置中可切换：

| 选择 | 用途与影响 |
| --- | --- |
| REJECT（默认） | 隐私优先：拒绝未被前置业务/国内例外接管的常见 STUN UDP 端口，可能造成通话建立失败或回退 |
| 🚀 节点选择 | 兼容优先：通过主策略转发这些端口，要求实际选中节点支持 UDP；主策略也可能由用户选为直连，必须核对出口 |
| DIRECT | 明确直连这些端口，可能暴露本机公网地址；只在理解影响后使用 |

在 Shadowrocket 当前配置的策略组界面修改该组，断开旧连接再重试。此切换只作用于命中该组的流量，无法覆盖前置 DIRECT 例外；它不是全局隐私开关。希望连国内 STUN 例外也拒绝时，需在源码中移除对应例外并重新构建、复测，不应在手机上误以为只切 REJECT 已达成绝对防泄露。

没有添加未经证实的 WhatsApp/AI 通话 IP 白名单，没有把整段云地址直连。已有业务域名能否关联到纯 IP 媒体连接取决于客户端 DNS 和应用行为。[Discord 官方说明](https://docs.discord.com/developers/topics/voice-connections) 表明语音服务会动态给出 UDP IP/端口；因此仅有域名例外不能保证每次通话成功。先看日志中的目的地址和命中规则，再审核精确业务例外；不要虚构一个测试域名就声称真实端点已验证。

## 端口控制的局限

[RFC 8656](https://www.rfc-editor.org/rfc/rfc8656.html#section-4) 规定 TURN 支持 UDP、TCP、TLS/TCP、DTLS/UDP，默认端口为 3478 与 5349，也允许其他端口。Google WebRTC 源码的[连接测试](https://webrtc.googlesource.com/src/+/3d15cd8d23c7b77c73c343086e14fec3e0006378/pc/peer_connection_factory_unittest.cc) 使用 19302，也包含 TLS TURN 443 的测试场景；19303–19309 是保守候选范围，不代表所有服务都使用这些端口。

本模块不拦 TCP 3478/5349、TLS TURN 443、UDP 443、动态媒体端口，也无法阻止本地/公网 host ICE candidate 的所有暴露。端口并不证明内容一定是 WebRTC：同端口普通 UDP 也会受影响。未全局封禁 UDP，未伪造 STUN 响应。`block-quic=all-proxy` 是继承值，不能等同 WebRTC 控制。

[OpenAI WebRTC 文档](https://developers.openai.com/api/docs/guides/voice-webrtc?voice-api=realtime) 说明实时 API 的 WebRTC 建连流程；它不能证明所有 ChatGPT 应用版本的媒体端点。保留 AI-US 域名分流，实时语音另行实测。

## General 与 Host 审查

仅修改 `hijack-dns`：原值是下列 11 个目的地址，新值为 `:53`。依据为上面 LingJingMaster 已发布配置中的通配端口写法；预期捕获进入隧道的任意目的地址传统 DNS 53 请求，减少未列入地址的硬编码 DNS 漏网。目标客户端对通配形式、TCP/UDP 和 IPv6 的实际接管均待实机验证。该改动可能影响自定义内网 DNS，失败时恢复下面原值、重建配置或直接选择 v1.1.0。没有修改 TUN 排除范围。

```ini
hijack-dns = 8.8.8.8:53,8.8.4.4:53,1.1.1.1:53,1.0.0.1:53,9.9.9.9:53,208.67.222.222:53,208.67.220.220:53,223.5.5.5:53,223.6.6.6:53,119.29.29.29:53,114.114.114.114:53
```

| 字段 | v1.1.0 → v1.2.0 | 审查结论与边界 |
| --- | --- | --- |
| bypass-system | true → true | 保留系统兼容；系统服务可能走特殊路径，不能保证都经过 Rule，待实机核对 |
| skip-proxy | 原列表 → 不变 | 原始配置作者将其描述为跳过代理接口而交给 TUN；不能简单等同 DIRECT。包含 Apple、建行/农行/邮储域名，需看实际规则日志确认是否仍进入业务策略 |
| tun-excluded-routes | 原列表 → 不变 | 这是隧道路由排除，不能指望后面的规则控制被排除流量。包含私网、CGNAT、链路本地和部分特殊/文档地址；没有扩大范围。旧资料关于 TUN 仅支持 TCP 的说法与新版本 UDP 修订不一致，不能照搬为当前事实 |
| dns-server | Cloudflare DoH #proxy → 不变 | 代理 DNS 预期通过代理；需核对节点入口域名解析、失败状态和客户端版本，不能以网页出口推断 DNS 路径 |
| fallback-dns-server | Google DoH #proxy → 不变 | 保留加密备用，主/备切换与缓存待测 |
| dns-fallback-system | false → false | 不为代理 DNS 增加系统回退；离线故障应真实暴露，不能冒充成功 |
| dns-direct-system | true → true | 国内 DIRECT 保留系统/就近解析，这是预期分流，不要求 DNS 检测全部显示海外 |
| dns-direct-fallback-proxy | false → false | 国内直连解析失败不擅自改为代理，保留国内业务出口理念 |
| hijack-dns | 11 地址:53 → :53 | 唯一行为修改；传统 DNS 通配捕获候选，按上文回滚 |
| ipv6 / prefer-ipv6 | false / false → 不变 | 保守保留；不保证系统所有 IPv6 被关闭，更不控制 Windows 原生 IPv6。IPv6 CIDR 可解析不等于实际启用并接管 IPv6 |
| always-real-ip | 原列表 → 不变 | 微信/QQ、局域网等兼容保留；真实 IP 解析不能当作匿名性保证；纯 IP 媒体流可能失去域名分类信息 |
| udp-policy-not-supported-behaviour | REJECT → REJECT | 节点无 UDP 时不自动降级 DIRECT；确认实际协议支持，避免语音失败后误开直连 |
| block-quic | all-proxy → 不变 | 保留现有代理 QUIC 限制；不新增全局 UDP/443 封禁，具体作用待设备日志核对 |
| private-ip-answer | true → true | 保留局域网私有地址解析能力；内网 DNS 应答受信任边界必须自行确认 |

`Host.conf` 未改。反向地址、`.local` 及 Apple CloudKit/CDN/内容域名的 `server:system` 明确保留系统 DNS 路径；微信 localhost 固定回环。这些不等同业务连接全部 DIRECT，也说明不能声称所有解析都经海外加密 DNS。Apple 相关查询与苹果服务策略需成对验收。

浏览器 DoH（HTTPS 443）、应用 HTTPDNS（普通 HTTP/HTTPS）、DoT（通常 TCP 853）不会因为 `:53` 自动变成系统 DNS；其连接仍需被 TUN/代理接管并匹配规则，域名解析位置需抓包确认。本版没有加入 BlockHttpDNS 全量拦截或任何新远程列表。sources.yaml 不变；只定向更新既有 Telegram 官方来源的锁定快照，China/Apple 提交及哈希不变。

## 节点稳定性

`US-Stable` 只列 REJECT 占位并动态过滤 @US，供用户手选；`AI-US` 仍把原美国 url-test 放第一位，可选切换 US-Stable。不会自动回退其他地区。HK-Stable/SG-Stable 的手选机制和金融默认值保持。

@US/@HK 等复用 regions.json 的原词表，增加排除其他地区词的前置条件。`US-JP Relay`、`香港 美国` 等歧义名称不会进入任何地区或 OTHER 组，避免同节点同时进两个地区；需结合真实出口核对并调整节点名称。词表不能验证实际地理位置，误命名也可能漏选。韩国节点加入主组，默认仍是 PROXY。

稳定组没有候选时仍只有 REJECT，不代选其他地区；url-test 空组在各版本的实际 UI/连接行为待测，不能假设会安全回退。配置更新可能重置选择、重名节点也可能换出口。更新后必须重新核对手选组、默认 AI 组、金融组及所有实际出口。

## 静态覆盖检测的范围

AND 的静态覆盖通过比较各原子条件证明；能证明前规则完整覆盖后规则且策略冲突时拒绝构建。协议/端口互斥、CIDR 范围、域名后缀等可判定；不完整的交集、域名与国家/IP 关联和远程集成员关系无法完整证明，会输出 `partial/unproven logical overlaps` 警告。警告包含有意保留的业务优先和国内例外，须结合本文件的顺序解释和在线用例审查；不是静态引擎证明了隐私安全。远程规则仍经哈希/格式检查、既有覆盖探针及在线回归检查，新逻辑中的域名也纳入探针。

## 实机证据与后续

按 [验收清单](acceptance.md) 和 [Windows 场景](windows-proxy-share.md) 执行。真实个人 IP、节点凭据、订阅和抓包只保存在仓库忽略的 private/ 或本地记录，不上传公共仓库。

IPPure 工具本版未实现：尚未核实官方 API 的字段及接口限制，不用网页抓取或虚构评分代替官方 API；不影响核心构建。IP 信誉、WebRTC、DNS、IPv6、TLS 指纹是不同维度，规则不能修复出口历史信誉。
