# Changelog

## 1.2.0 — Privacy & Routing Reliability（候选）

- 新增有界括号解析、嵌套 AND、协议/端口匹配与保守覆盖检测；未知语法拒绝，静态无法证明的交集输出警告。
- 新增 Privacy-Exception、Privacy-WebRTC 和 WebRTC-Privacy；保留业务优先与国内 STUN 兼容例外，明确隐私边界。
- hijack-dns 由指定地址改为 :53 候选；其余 General/Host 保留，增加参数审查与逐项回滚说明。
- 新增 US-Stable，AI 默认仍为美国自动组；主组增加韩国，多地区名称从地区候选中排除。
- 单独审核 Telegram 官方清单，从 9 个更新至 14 个有效前缀；China/Apple 固定版本不变。新增 --only 定向提议选项。
- 扩展业务/隐私回归、发布回滚集成测试；新增隐私、跨设备验收、Microsoft 重叠分析和发布文档。
- 尚未实机验收、合并 main 或正式发布。

## 1.1.0

- 增加发布后稳定 Raw URL 下载、完整内容比对与有限重试；拆分离线与在线 CI，补充测试。
- 此说明根据 main 的实际 scripts/verify_release.py、scripts/publish.sh、tests/test_release.py 和 check.yml 重写，替代无法恢复的问号乱码；不是对原句的逐字恢复。


## v1.0.1

- 基于原始 537 行 V1.0 文件，按配置段和业务拆分；产物仍是一份 Shadowrocket 配置。
- 将原 Apple 专用 AI 组重命名为 Apple-Special，保持选择项。保持原 DNS/TUN 参数。
- 为美团加入精确优先规则；使用直接抓取并去除包含项的 Telegram 官方地址集；修复新加坡/韩国漏入「其他」。
- 港区及国际金融加入手动策略组；保留 Spotify 的原默认 DIRECT。
- 去除含设备子网细节的五条 Host 项，无凭据或 MITM；固定 China/Apple 上游提交及哈希。
- 增加构建、在线校验、差异提议、手动稳定发布及历史版本回滚流程。
