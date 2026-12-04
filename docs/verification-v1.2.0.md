# v1.2.0 — Privacy & Routing Reliability 验证证据

状态：**候选版本，未实机验证，未正式发布**。检查日期 2026-12-04；本机 Python 3.14，CI 仍为 Python 3.12。目标 iPhone Shadowrocket 的版本/构建号尚未取得，不能声明该版本兼容性或网络防泄露已通过。

## 输入与仓库状态

- GitHub main HEAD：`d1b3bdddf11a4c0c8d9ae2223584c6fce3ae1a9b`，基线 VERSION=1.1.0。
- 下载快照的 Git tree：`41aacbf9200cea827bf60530aeaff756f0b3809e`，与真实 HEAD 完全一致。
- 开发分支：`upgrade/v1.2.0-privacy-routing`；本地快照基线与远端父提交的区别见 review-v1.2.0.md。
- 开始检查时无 release 分支、无 tags、无 Releases。没有推送 main、改动稳定分支或发布 Release；没有改动 Clash。
- 已重新读取 VERSION、README、CHANGELOG、General/Host/ProxyGroup/regions、规则源、model/build/validate/update、原测试、上游定义/锁和三个 CI 工作流。

## 阶段验证

| 阶段/命令 | 实际结果 |
| --- | --- |
| 基线 `python scripts/build.py --check` | 退出 0；457 规则，44 离线路由用例 |
| 基线 `python scripts/validate.py` | 退出 0；原有 8 项测试通过 |
| 仅升级解析器后 build --check / validate | 退出 0；原 8 项测试和产物一致性保持 |
| 最终 `python scripts/build.py` | 退出 0；468 规则，72 离线路由用例，重新生成 dist |
| 最终 `python scripts/build.py --check` | 退出 0；源文件与 dist 字节一致 |
| 最终 `python scripts/validate.py` | 退出 0；22 项测试通过，无跳过 |
| 最终 `python scripts/validate.py --online` | 退出 0；同样 22 项测试通过，4 个固定远程源哈希/格式校验和 76 个路由用例通过 |
| `python scripts/audit_remote_shadows.py` 首次成功运行 | 退出 0；两个根域及探针子域仍 DIRECT，China 成员关系确认，见 remote-overlaps.log |
| 专项 audit 最终重跑与一次重试 | 均退出 1，代理隧道返回 503 Service Unavailable；保留 overlaps.log / overlaps-retry.log，不能宣称这些失败请求重新校验成功 |
| `python scripts/update.py --only Telegram-IP --write --summary ...` | 退出 0；9 → 14，新增 5、删除 0，通过范围/变更预算及当时 71 个在线用例，未连带更新其他来源 |

命令通过捕获子进程运行以保留完整 UTF-8 stdout/stderr；原始证据在交付包 evidence/ 中。单独直接启动 audit 曾因本机 socket 权限 WinError 10013 失败，随后以相同命令由证据捕获进程运行成功；最后重跑遇到代理 503 并重试失败。此前完整 validate.py --online 成功与后来专项请求失败分别记录，不掩盖失败。没有关闭格式/哈希/冲突校验，没有用模拟响应代替在线检查。

## 测试范围

原 8 项测试保留。新增隐私测试覆盖 AND/多层括号、顶层分隔、UDP/TCP、范围上下界、非法表达式和注入、协议错误、端口越界、矛盾条件、未知策略/循环、确定性与业务回归、IPv4/IPv6、地区歧义、定向更新及远程新覆盖拒绝。只有 AI-US 候选断言按明确需求扩展 US-Stable，原美国自动候选仍首位；原路由用例未改期望。

发布生命周期测试在临时本地裸 Git 和模拟 gh 中执行实际构建、首次发布、升级、回滚、稳定分支文件范围和不可变资产损坏拒绝。该测试里的 validate.py 调用记录后模拟，避免递归执行测试；它不作为在线成功证据。独立执行的真正 validate.py --online 没有模拟。

构建发出 `2361 partial/unproven logical overlaps` 警告：这是保守列出的逻辑规则与既有业务、国内例外及后续域名规则可能相交的配对数，不是 2361 个已证实错误。可以静态证明的完整冲突仍使构建失败；警告的解释和边界在 privacy.md。不能将成功退出解释成所有交集已被证明安全。

## Telegram 在线证据

来源仍为官方 `https://core.telegram.org/resources/cidr.txt`，不聚合相邻网段，保留 IPv4/IPv6、全局地址、前缀范围和重叠校验。

- 旧响应 SHA256：`be6492cb34d4779d80b96f511af01e9ddb5860caff4167db18e165c1829d8366`，9 个有效前缀。
- 新响应 SHA256：`3ecd072cedf72eceee6961b18a51e37f905d5ce4a656a5d24cf5fea63e6ec651`，14 个有效前缀。
- 新增：`91.105.192.0/23`、`91.108.20.0/22`、`185.76.151.0/24`、`2001:b28:f23c::/48`、`2a0a:f280::/32`。这是第三方官方服务网段，不是个人地址。
- 删除：无。其余 China/Apple 的 URL、commit、SHA256 和条数不变。最终在线检查官方响应与新锁一致。

## 实机与发布尚未执行

- 未在 iPhone 导入此候选，未验证客户端版本、实际地区正则、默认选择/选择缓存、空组行为和节点 UDP 能力。
- 未测 WebRTC ICE/STUN/TURN、DNS/DoH/DoT/HTTPDNS 的实际接口、IPv6 路由或 Windows 热点/Proxy Share/TUN。
- 未测微信、美团、B站、Spotify、WhatsApp、Discord、AI 和 Apple 的真实业务；测试中的主机名匹配不证明业务成功。
- 未调用 IPPure 官方 API 或做真实节点评分，不记录或发布个人 IP。
- 未创建版本标签、Release 或稳定分支，没有正式发布，也没有改动 main。未来发布须用户明确批准，流程见 release.md。

完整问题分析、文件差异和验收入口分别见 review-v1.2.0.md、交付 diff、privacy.md、acceptance.md、windows-proxy-share.md 和 remote-overlaps.md。
