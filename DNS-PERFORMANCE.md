# DNS 性能对照测试

本分支为 v1.4.0 beta。每次只改变一个变量，使用相同 Wi-Fi/移动网络、节点和业务场景；不要直接覆盖 main。

| 阶段 | 变量 | 测试方法 |
| --- | --- | --- |
| A | 自动测速及 Apple 顺序 | 导入 beta，保留默认 DNS，与 v1.3.2 对照 |
| B | 节点引导解析 | 仅在本地配置的 [Host] 中对自己的节点域名测试 server:system；先验证客户端支持及是否真正作用于节点解析 |
| C | 国内 DNS | 对比系统 DNS 和 AliDNS / DNSPod；通过本地 [Host] 对单个国内业务域名测试 server:223.5.5.5 或 server:119.29.29.29，不全局关闭 dns-direct-system |
| D | 海外备用 DNS | 对比当前 Google DoH 与其他可用的代理 DoH；先记录主解析失败和回退时间，不把回退累计耗时当作单独服务器延迟 |
| E | 国内域名覆盖 | 对照固定版本 China_Domain 与 ChinaMaxNoIP；仅在连接日志确认错误命中后加入 China-Override |
| F | QUIC | 对照默认 always-allow 与客户端支持的其他选项，复查 HTTP/3 和音视频 |

节点域名及用户 DNS 日志不得提交公开仓库。不要固定使用私有网络 DNS。保持 DNS 防泄漏、IPv6、UDP REJECT 和 AI 专项配置不变，除非单独测试。

## 验收

- 记录 DNS P50/P95/P99、空响应、回退频率及节点域名解析次数；区分记录类型和网络。
- 记录实际网页首字节时间和下载速度，避免将 DNS 延迟等同于带宽。
- 检查国内 App、AI、Apple Intelligence、银行、WebRTC、Discord/WhatsApp 音视频。
- 目标：整体 DNS P95 < 500 ms，P99 < 1500 ms；这些是测试目标，不是承诺。
- 构建检查：`python scripts/build.py --check`。
- 回滚：重新导入 main 的配置。
