# Windows 与 iPhone 的接管范围验收

本页是待执行流程，不是已通过的测试记录。不要在公共记录中填写真实个人 IP、订阅或代理密码。

| 场景 | 预期接管 | 必须单独检查 |
| --- | --- | --- |
| A. iPhone 本机 Shadowrocket TUN，配置模式 | 进入本机隧道的应用连接和 DNS；受系统绕过、排除路由和客户端版本影响 | IPv4/IPv6、系统 DNS、UDP、前置业务例外、实际节点能力 |
| B. Windows 连接 iPhone 热点，使用 Proxy Share HTTP/SOCKS | 只有主动发送至代理入口且被入口支持的连接 | Windows 原生 UDP、原生 DNS、IPv6、应用是否遵守系统代理 |
| C. Windows Clash Verge TUN | Windows 本机交给 Clash TUN 的流量 | Clash 独立规则、DNS 劫持、路由排除、IPv6、UDP 节点支持、实际接管日志 |

手机热点提供网络不等于热点客户端流量都进入 Shadowrocket。HTTP 代理通常只承载应用选择发送的 HTTP/CONNECT 流；SOCKS 的 UDP 必须应用、客户端和服务端都支持并使用 UDP ASSOCIATE，不能从能连 SOCKS TCP 推断 UDP 已转发。[SOCKS5 RFC 1928](https://www.rfc-editor.org/rfc/rfc1928.html#section-6) 描述了这一独立机制。[Microsoft 代理设置说明](https://support.microsoft.com/windows/use-a-proxy-server-in-windows-03096c53-0554-4ffe-b6ab-8b1deee8dae1) 是系统代理配置入口说明，不是全部应用/UDP 接管保证。

手机规则无法控制没有进入手机代理的 Windows UDP 或 IPv6 请求。Windows 的 HTTPS 出口显示代理地址时，WebRTC 仍可能从本机直接发 STUN。此时应修复 Windows 的接管范围、应用设置或改用经验证的本机 TUN；反复修改手机规则不能解决旁路流量。

## 对照流程

1. 备份当前两端配置、记录设备/系统/客户端版本、节点协议、网络类型。关闭其他 VPN/代理，记录 IPv4/IPv6 可达性作为本机私有基线。保持同一测试节点，避免多次换出口混淆变量。
2. A：先断开 Windows，只测 iPhone。导入候选文件，设为配置模式，确认所有远程列表加载。记录 WebRTC-Privacy 的默认 REJECT、国内例外、DNS 和实际策略日志。按 acceptance.md 测试业务。
3. B：Windows 连手机热点，记录手机当前显示的热点地址及 Proxy Share 的实际端口，不假定固定 IP/端口。开启客户端当前版本支持的分享方式；如支持访问控制/认证，按设备界面限制为自己的设备，不公开暴露入口。Windows HTTP/SOCKS 入口只在本机配置，不写进仓库。
4. 在明确使用代理的浏览器或命令行测试 HTTPS IPv4/IPv6 出口；另测不使用显式代理的应用/命令。比较同协议、同地址族、同一时间的出口。`curl.exe --proxy http://<手机地址>:<端口> https://<你使用的出口测试站点>` 只证明该请求的代理路径。SOCKS5h 远程解析只代表支持它的该次请求，不能推断系统 DNS。
5. 同浏览器运行 WebRTC/ICE 检查，同时看手机是否出现对应 UDP 请求和目的端口。测试已知常见端口，也记录 TCP/TLS TURN 和动态端口的不同结果。若手机没有连接日志而 Windows 能收到 STUN 应答，优先检查 Windows 旁路；若有日志且命中 DIRECT，检查国内/业务例外及当前策略组；若 REJECT 后页面无结果，仍不能证明所有 ICE 路径安全。
6. 分别检查 Windows Wi-Fi 的 IPv6 可达性、DNS 配置和浏览器安全 DNS；浏览器 DoH/应用 HTTPDNS 与系统查询分开测试。可以在自己设备上使用抓包/开发者网络日志，验证 DNS/UDP 的真实接口和目的地址。隐藏截图中的公网地址、标识和凭据再分享。
7. C：断开 Proxy Share 与系统代理的重复链路，使用 Windows 本机 Clash Verge TUN，确认当前独立 Clash 配置和有效路由。重复 HTTPS、WebRTC、DNS、IPv6 测试并查看 Clash 日志。不要把这份 Shadowrocket .conf 导入 Clash；本升级不修改 Clash 仓库。
8. 在每种场景中对比 REJECT 与主节点选择模式；新开浏览器连接、清理对应测试缓存并记录时间，不能把旧连接的结果当作新规则的效果。

## 记录模板

| 项目 | A 手机 | B Windows Proxy Share | C Windows TUN |
| --- | --- | --- | --- |
| 客户端版本/构建 | 待填 | 待填 | 待填 |
| HTTPS IPv4/IPv6 出口（只记是否同预期，真实 IP 本地保存） | 待测 | 待测 | 待测 |
| STUN 目的端口、国家、命中策略、手机/电脑日志 | 待测 | 待测 | 待测 |
| 系统 DNS / 浏览器 DoH / 应用 HTTPDNS / DoT | 待测 | 待测 | 待测 |
| REJECT / 主节点模式下的语音、视频、普通 UDP | 待测 | 待测 | 待测 |
| 关闭代理后的 IPv4/IPv6 基线对照 | 待测 | 待测 | 待测 |

历史现象只是本任务背景：曾出现 HTTPS 出口在日本而 WebRTC 暴露中国公网 IPv4/IPv6，以及 IPPure 47%、Cloudflare 92%、Bot 占比 77.04% 的结果。没有对应原始请求、时间和算法定义，不能据此判断本次配置是否有效或推导统一评分，也不得把个人地址填入公开配置。节点历史信誉和流量统计不由 Rule 修复，TLS 指纹也不是 DNS/WebRTC 路由的同一个问题。

## 失败处理和回滚

- HTTPS 代理正常但 UDP/IPv6 走本地：先确认 Windows 是否实际使用分享代理，SOCKS 是否真的支持 UDP；必要时测试 C，不能以手机开了 VPN 作证明。
- 通话失败且命中 WebRTC-Privacy：在同一组切至主节点，确认主节点支持 UDP 并核对出口；若恢复正常，保存准确目的信息后审核例外。无 UDP 能力时 REJECT 是预期，不自动改 DIRECT。
- 内网/Apple/银行异常：分别看 Host 系统 DNS、skip-proxy、TUN 排除和业务策略，恢复 v1.1.0 进行对照，不一口气添加整片网段。
- 回滚：Windows 恢复原系统代理与原 Clash 配置；iPhone 关闭分享、选回备份配置并重新连接。已启用稳定更新时按 release.md 回滚或先停用该配置更新，避免旧文件再被更新。
