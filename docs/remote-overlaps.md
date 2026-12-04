# office.com / microsoftonline.com 远程覆盖专项审查

检查日期：2026-12-04。来源为 sources.lock.json 固定 China 域名表，commit `0b6897dc17e0c513d25449c935a9694818e32f0c`，SHA256 `d35eec789ae09a6d2b6dd48ed2c52d6d811f433b1e73a92b2f9246b778fa7923`。本次不修改该源及 sources.yaml 的 allowed_remote_shadows。

| 域名探针（TCP/443） | 不加载远程表的模型 | 加载锁定表的模型 | 结论 |
| --- | --- | --- | --- |
| office.com | 主节点选择 | DIRECT | China 表先于 Global 命中，保留 |
| sr-test.office.com | 主节点选择 | DIRECT | 子域后缀覆盖，保留 |
| microsoftonline.com | 主节点选择 | DIRECT | China 表先于 Global 命中，保留 |
| sr-test.microsoftonline.com | 主节点选择 | DIRECT | 子域后缀覆盖，保留 |

这不是两条普通规则重复，而是远程域名集抢先覆盖 Global.list 的对应后缀；离线模型未载入远程表时看不到它。`scripts/audit_remote_shadows.py` 会下载并验证远程内容，输出探针结果；运行前仍需正常网络。

兼容理由：改变这两项将扩大原先走直连的微软服务代理范围，可能改变认证、地域、企业访问与 CDN 路径；没有足够设备业务证据支持改变，故按任务要求保留。报告不证明所有 Microsoft 端点都直连，不修改 live.com、microsoft.com 或其他共享认证后缀。

检测继续执行：已有 allowed_remote_shadows 只允许这两个域名及探针子域保持 DIRECT；新增其他业务覆盖会失败。新增回归用例显式验证这两个根域名的 TCP/443 在线结果，模拟远程表新增 reddit.com 直连会被拒绝。

隐私规则位于远程 China 表之前。因此这里只描述普通 TCP/443：如果这两个域名发起常见 STUN UDP，且没有前置业务例外与已知 CN 国家，其请求可能先进入 WebRTC-Privacy；不要将 HTTPS 探针结论套到所有协议与端口。

实际微软登录、应用和 CDN 行为待 iPhone 验收；本模型不解析实时 DNS、不做 TLS 登录，也不能推断企业认证成功率。
