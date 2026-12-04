# v1.2.0 候选的审查、发布与回滚

截至 2026-12-04，真实仓库只有 main，没有稳定分支、标签或 Releases。本次仅允许开发分支候选，尚未正式发布。ZIP 中的 dist 文件带有候选提示且无 update-url；直接导入用于测试，不等于开始稳定订阅。

1. 审查开发分支 diff，阅读 privacy.md 和 verification-v1.2.0.md，按 acceptance.md 记录目标版本的导入、策略默认值、DNS/IPv6/UDP、跨设备及业务结果。真实地址和节点数据只存本地。
2. 修复失败项并重新执行 build.py、build.py --check、validate.py、validate.py --online；审核 Telegram 锁及 Microsoft 保留覆盖。确认结果后在源码移除候选提示、更新验收状态并重新生成产物。
3. 用户明确批准后才合并/推送 main；再创建与 VERSION 一致的 `v1.2.0` 标签并推送。不覆盖已存在标签/资产。
4. 在 main 的 Actions → Publish or roll back stable configuration 填入标签和 `PUBLISH-STABLE`。可配置 stable 环境审批。它校验新版本在线输入，生成带真实仓库 update-url 的资产、SHA256SUMS 与 release 分支，并验证公开 Raw 下载内容。
5. 只有发布成功后才将以下地址作为稳定 URL；目前该分支不存在，不应宣称可用：

```text
https://raw.githubusercontent.com/shuangping080-cmd/Shadowrocket_Personal_Rule/release/Shadowrocket.conf
```

main 变更不会自动更新稳定配置。发布后 Raw 验证失败可能只是缓存/网络问题，但稳定分支已可能更新，需排查并重跑或回滚；脚本不会自动撤销已推送内容。

## 回滚

- 单机候选测试：选回手机中保存的旧配置、恢复原策略选择和网络设置，断开重连并复查业务。恢复 hijack-dns 原值也必须改源码再构建，原值在 privacy.md。
- 已有稳定版本：经用户批准后对已验证的旧 Tag 运行同一工作流，比较旧不可变资产并将 release 分支内容切回。已有旧 Release 的校验/构建不依赖第三方当时在线，不删除历史。
- 当前没有旧的 GitHub Tag/Release，不能直接宣称可一键回滚到 v1.1.0 标签。需先使用本地备份文件，或另行审查建立历史版本；不要临时覆盖历史标签。
- 临时导入旧稳定资产时，停用该配置的更新或移除 update-url 再导入，防止下次更新又回到当前稳定版。

本地集成测试使用临时裸 Git 仓库与模拟 gh：真实构建和 Git 分支切换验证首次发布、升级、回滚及不可变资产损坏拒绝；为了避免测试递归，其中 validate.py 的调用只记录并模拟，不能替代真实在线校验。真正 validate.py 与在线源校验独立执行并记录。
