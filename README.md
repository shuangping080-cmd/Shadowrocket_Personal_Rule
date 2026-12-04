# Shadowrocket-Personal-Rules · v1.1.0

这是基于原始 `Shadowrocket-Personal-V1.0.conf` 的独立 iPhone 项目，与 Clash Verge 仓库分开。**手机只导入 `dist/Shadowrocket.conf`**，不需要 Lazy Group 或额外模块。配置不含机场节点或订阅，节点仍由你现有的订阅提供。

## iPhone 直接用

1. 先备份 V1.0。将 `dist/Shadowrocket.conf` 保存到「文件」再分享到 Shadowrocket，或在配置页导入。
2. 选中新配置，将「全局路由」设为「配置」。旧自定义模块如果已启用且有重复规则，测试时先停用。
3. 检查美团、微信、国内银行、Apple、Spotify 和 Telegram。**国际金融默认进入 `SG-Stable`，先手动选择一个可信节点再用**；如果还没有选好，可用原配置或在合规且服务支持的情况下切到 DIRECT。V1.0 的 Spotify 默认 DIRECT 不变，需要香港时手动切换。
4. 本包的 `.conf` 不含 `update-url`，不会更新到他人的配置。将来稳定发布后才用你自己的 URL。

| 分流 | v1.1.0 行为 |
| --- | --- |
| 国内 | 局域网、精确补丁、国内核心和固定版本的 China 域名表；再用 GEOIP CN 兜底 |
| 第三方 AI | `AI-US`，维持原美国节点策略 |
| Apple | 原 `🤖 AI 服务` 改名为 `Apple-Special`；保留普通 Apple 与推送组。远程补充固定到已校验的版本 |
| 金融 | 港区 `DIRECT / HK-Stable`；国际 `SG-Stable / DIRECT`。固定组选具体节点，不做自动测速切换。新都是手选组，先核对其候选与实际出口 |
| 社交 | 保留 `Social-HK`；Telegram 只使用这次直接请求官方清单所得的网段，删除原来未被该响应列出的宽范围 |
| Spotify | 保留 `Spotify-V1`，DIRECT / 香港；不把整个通用 CDN 分给 Spotify |
| 其他 | 仍跟随原主策略；地区规则由同一份地区表生成 |

目前固定的 China 表沿用原有优先级，因此已覆盖的 `office.com` 与 `microsoftonline.com` 仍优先 DIRECT；该行为已记录为已知重叠，后续新重叠会触发检查。域名和 GEOIP 无法保证识别未知境外 CDN 或共享接口。遇到漏网连接，用日志确认具体域名，再加精确例外。

## 改哪里

- `config/`：`General.conf`（V1.0 DNS/TUN 原样保留）、`ProxyGroup.conf`、通用 `Host.conf`、`regions.json`。移除了 V1.0 中含设备网段的精确反向查询 Host；通用 `*.in-addr.arpa` 等仍保留。
- `rules/`：按业务拆分。美团等优先规则放 `China-Override.list`；确有海外服务的 `.cn` 例外可以放 `Overseas-Override.list`。只录已确认的域名，不把整个共享 SDK/CDN 代理或直连。
- `upstream/`：`sources.yaml` 用 JSON 语法书写（可被 YAML 1.2 解析），Python 标准库即可处理；`sources.lock.json` 记录原 URL、固定提交、哈希、条数及 Telegram CIDR。
- `dist/`：构建输出，不要直接维护。四个第三方列表通过 commit 固定 URL 引用，**初次加载仍需联网**；不会随着上游分支静默漂移。Telegram 内嵌，不需手机再订阅一个模块。
- `tests/`、`scripts/`：配置校验、优先级建模、规则源和发布辅助。模型不等同于 iOS 内核，不模拟真实 DNS、GeoIP、节点选择缓存或 TCP/UDP。

```sh
python3 scripts/build.py
python3 scripts/validate.py
python3 scripts/validate.py --online       # 校验固定上游，检查已知跨组覆盖
python3 scripts/update.py                   # 不改文件，展示可自动更新的差异
python3 scripts/update.py --write          # 只提议 China/Telegram 更新
python3 scripts/update.py --report-only    # 社交 / Spotify 只报告候选
```

Python 3.10+；Windows 如果没有 `python3` 命令，可用 `py -3`。构建不需要第三方 Python 包或网络；在线更新还需要 Git。

### 更新策略

| 来源 | 处理 |
| --- | --- |
| China / Telegram | 先下载并校验格式、变动范围、优先级与回归测试，再提交待审 PR；不自动合并或发布 |
| 社交 / Spotify | 拉取 blackmatrix7 候选，列出未采纳域名；当前静态规则不被整批覆盖 |
| AI / 金融 | 手工审查和编辑。对 AI 的共享大后缀做拒绝检查，具体服务子域可以保留 |
| Apple | 保守锁定。逐个显式更新，例如 `python3 scripts/update.py --manual Apple-Push --write`。仍要人工审核 |

## 首次推送到 GitHub

建议先建**私有空仓库**，不选添加 README。解压后进入含 `VERSION` 的目录。检查许可证及内容后，再决定是否公开。不要将含账号密码的节点、机场链接、日志、手机清单、内网域名或密钥提交。

```sh
git init -b main
git add .
git diff --cached --stat
git commit -m "Initial Shadowrocket Personal Rules v1.1.0"
git remote add origin https://github.com/shuangping080-cmd/Shadowrocket_Personal_Rule.git
git push -u origin main
```

首次是 `push`，以后已有本地副本使用 `git pull`。`main` 维护源码；`dev` 可选，用于试验；`release` 由手动发布流程生成，只保留稳定 `.conf` 和版本标记。

## 发布与回滚

1. 先在 iPhone 实测，通过后让 `VERSION` 与待发布的 Tag 一致：
   ```sh
   git tag -a v1.1.0 -m "Shadowrocket Personal Rules v1.1.0"
   git push origin v1.1.0
   ```
2. 到 **Actions → Publish or roll back stable configuration**，在 `main` 上手动运行，填写 `v1.1.0` 与确认词 `PUBLISH-STABLE`。可给 GitHub 的 `stable` environment 配置审批。流程重新校验选定 Tag，创建带 SHA256 的 Release 资产，并更新独立 `release` 分支；它不会覆盖已存在历史版本的资产。
3. 仓库公开且发布完成后，才能用形如 `https://raw.githubusercontent.com/shuangping080-cmd/Shadowrocket_Personal_Rule/release/Shadowrocket.conf` 的稳定 URL。发布时脚本会写入实际仓库 URL。私有仓库继续手动导入包里的 `dist/Shadowrocket.conf`，或先删除 Release 文件的 `update-url`。不要把 GitHub token 塞进 URL。
4. **回滚**：对已验证的旧 Tag 再运行同一个发布流程，它会把 `release` 分支切回该版本的内容，而不是删历史。已发布旧 Tag 只需离线构建、校验并比对原资产，不要求上游当时在线。如果只想临时回退一台手机，下载旧 Release 的资产，先移除其中的 `update-url`（或关闭该配置自动更新），再导入，以免下次更新又拿到当前稳定版。

自动提议更新的 Action 每周一检查，只有校验通过且有变更才尝试开草稿 PR。要允许机器人开 PR，需在 GitHub 的 Actions 权限中启用该功能；若组织策略禁止，可下载工作流产物自行开 PR。若受保护分支需要额外检查而机器人 PR 未启动检查，请从 Actions 手动验证或按仓库策略以有权限的身份重新开 PR。发行工作流从不由上游定时检查触发。参考 [GitHub Actions 权限](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-github-actions-settings-for-a-repository) 与 [GitHub Release](https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository)。

更多见 [实机验收](docs/acceptance.md) 和 [第三方来源](THIRD_PARTY_NOTICES.md)。

## ???????

????????Clash ????????????`main` ??????????? `release` ???????????????????????????? Raw ????????????????????????????????????????????????? Tag ???

???????????????????????????? THIRD_PARTY_NOTICES.md??????????????????????????????????????????????????????????????????????

?????????????????????????????????????????????????????????
