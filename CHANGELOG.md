# Changelog

## Unreleased

- 新增 shopping 可选模块，默认启用，覆盖 Amazon、eBay、Nike、Gymshark 的 56 条精选域名；购物策略默认 DIRECT，复用已有地区组。国内 .cn 规则继续优先直连，不引入共享 CDN 或 IP 网段。

- PayPal 核心域名及现有 PayPal 关联规则改为 DIRECT，补充 paypal.cn 与 paypal.com.cn；Google 认证及其他金融服务策略保持不变。

## v1.2.1 — 2026-12-08

- 以维护者实机功能测试通过的 Apple V5 为交付基线。
- 精简 README，统一策略组名称和展示顺序；保留规则顺序、候选节点顺序与默认出口。
- 升级后需重新确认手动策略组选择。

## v1.2.0 — 2026-12-07

- 发布 iPhone Shadowrocket 用户配置，23 个策略组、468 条顶层规则。
- 增加德国、英国、荷兰地区组，扩展日本、韩国、台湾别名。
- 修复 GB 容量标记误识别英国；保留地区歧义排除。
- 保留原有业务分流、金融固定节点、AI 美国策略、WebRTC 端口控制和 DNS 设置。
- 维护者批准 iPhone 发布；完整跨平台和隐私验证不作保证。
- main 精简为用户分发目录，开发及测试资料留在开发分支。
