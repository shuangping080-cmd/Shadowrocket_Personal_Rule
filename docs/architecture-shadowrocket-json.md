# Shadowrocket JSON 模块化架构

## 目标

将原来散落在 INI 片段和 \`.list\` 文件中的 Shadowrocket 配置迁移为按业务意图组织的 JSON 模块。构建器读取 \`config/profile.json\`，确定模块启用状态及输出顺序，生成 \`dist/Shadowrocket.conf\`。

本次迁移不改变 v1.2.0 的业务规则、Proxy Group 候选、General/Host 设置、远程来源锁或首匹配顺序。

## 数据层

- \`config/profile.json\`：profile ID、启用模块、模块加载顺序、代理组输出顺序、规则 section 顺序、远程来源策略映射。
- \`config/general.json\`：有序 General 键值数组，保留原始设置顺序。
- \`config/hosts.json\`：有序 Host 映射数组。
- \`config/regions.json\`：地区别名和正则 token。
- \`modules/<id>/module.json\`：模块身份、说明、依赖和文件清单。
- \`proxy-groups.json\`：有序策略组对象，options 使用数组以保留序列化顺序；地区筛选通过 region 引用关联 regions.json。
- \`rules.json\`：按 section 保存规则对象。AND 使用嵌套 conditions；FINAL 使用单独类型；no-resolve 放在 options。
- \`sources/manifest.json\` 与 \`sources/lock.json\`：远程来源和锁定快照。

## 模块

| 模块 | 负责内容 |
|---|---|
| base | 主节点、地区自动测速和稳定组 |
| lan | 局域网直连 |
| domestic | 国内覆盖、静态域名、远程 China_Domain、GEOIP CN |
| finance-hk | 香港金融 |
| finance-global | 国际金融 |
| ai-us | 海外 AI |
| social-hk | 海外通讯、Telegram CIDR |
| spotify | Spotify |
| apple | Apple 特殊服务、一般服务、推送及远程补充 |
| privacy-webrtc | 国内例外及 WebRTC/STUN 控制 |
| global-fallback | 海外覆盖、普通海外及 FINAL |

模块启用时必须满足所有依赖。关闭模块会同时移除其策略组和规则 section；引用被移除策略组的其他模块会导致构建失败。

## 顺序与渲染

\`profile.json\` 显式维护 \`proxy_group_order\` 和 \`rule_order\`。规则按 section 顺序拼接，远程规则在构建时从锁定数据读取 URL，Telegram CIDR 从 lock 生成 IP-CIDR/IP-CIDR6。文件系统遍历顺序不会影响输出。

## 验证

编译器检查：
- JSON schema_version、模块元数据和依赖；
- 模块、代理组 ID、规则 section ID 的唯一性；
- profile 顺序对全部定义的完整覆盖；
- Proxy Group 引用、循环和默认候选；
- 规则目标策略是否存在；
- 重复、覆盖、IP 网段冲突和 AI 宽泛后缀；
- 上游锁定 Commit、URL、SHA-256、数量和 Telegram CIDR 范围；
- 规则顺序、FINAL 唯一且位于末尾；
- 生成配置与已提交 dist 文件是否一致。

\`tests/fixtures/v1.2.0-baseline.conf\` 保存迁移前的完整输出。模块化测试逐节比较 General、Proxy、Proxy Group、Rule 和 Host，确认生成结果与基准行为一致。
