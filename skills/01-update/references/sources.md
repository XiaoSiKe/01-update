# 开源来源与取舍

核实日期：2026-11-30。以下是本次实际阅读的开源项目资料，提炼的是判断机制。Skill 的指令为独立编写，不包含这些项目的源码、配置副本或文档长段摘录，也不要求安装这些工具。

## 1. Renovate：把版本升级变成可审查的小批次

- 仓库：[renovatebot/renovate](https://github.com/renovatebot/renovate)，仓库许可证 AGPL-3.0。
- 阅读：[升级实践](https://github.com/renovatebot/renovate/blob/4c8763a68c3850edcf6d98761ae12e140c572bab/docs/usage/upgrade-best-practices.md)、[包文件与锁文件](https://github.com/renovatebot/renovate/blob/4c8763a68c3850edcf6d98761ae12e140c572bab/docs/usage/getting-started/use-cases.md)。
- 提炼：先解决阻塞和安全更新，读取变更记录，按兼容关系推进；声明与锁文件配套更新，制品可追溯，PR 中验证实际候选。
- 取舍：没有内置其机器人，也没有固定所有项目的更新频率、等待天数和自动合并规则；版本新旧不能替代兼容验证。
- 对应：入口“实施兼容升级”“验证候选版本”。

## 2. Release Please：明确版本、PR 与发布的不同状态

- 仓库：[googleapis/release-please](https://github.com/googleapis/release-please)，Apache-2.0。
- 阅读：[发布 PR 与生命周期](https://github.com/googleapis/release-please/blob/6118ca3dab83e5b27643da3fbe7bc9ad6fadf7dd/README.md)。
- 提炼：版本变化和发布记录关联到提交；提交、合并与发布分别核对，避免将前一步完成误报为整个交付完成。
- 取舍：Release Please 自身不负责生产部署；Skill 也不强制引入它的提交格式、标签或版本机器人。
- 对应：入口“PR、合并与生产交付”“验收与收尾”。

## 3. Kamal：部署互斥、就绪等待与版本保留

- 仓库：[basecamp/kamal](https://github.com/basecamp/kamal)，MIT。
- 阅读：[部署与应用回退](https://github.com/basecamp/kamal/blob/e3ec7b625399c1262865d5c63fd0be671eb6904e/lib/kamal/cli/main.rb)、[有界健康等待](https://github.com/basecamp/kamal/blob/e3ec7b625399c1262865d5c63fd0be671eb6904e/lib/kamal/cli/healthcheck/poller.rb)、[环境锁](https://github.com/basecamp/kamal/blob/e3ec7b625399c1262865d5c63fd0be671eb6904e/lib/kamal/cli/lock.rb)、[按服务限定清理](https://github.com/basecamp/kamal/blob/e3ec7b625399c1262865d5c63fd0be671eb6904e/lib/kamal/commands/prune.rb)。
- 提炼：环境互斥、固定版本、有界就绪判断、按服务归属控制清理范围、保留应用回退所需制品。
- 取舍：不把 Docker 或 Kamal 当成必需环境；应用回退不证明数据库可逆，健康检查也不能替代业务和数据核验。这些额外门槛由本 Skill 明确补充。
- 对应：[生产规则](production.md)中的清理、互斥、切换与异常处理。

## 4. restic：备份内容完整性与恢复证据分开核实

- 仓库：[restic/restic](https://github.com/restic/restic)，仓库许可证 BSD-2-Clause。
- 阅读：[仓库结构检查与数据检查](https://github.com/restic/restic/blob/12073885f74b8faf83c0da9023da495b4bce1267/doc/045_working_with_repos.rst)、[恢复到指定目标](https://github.com/restic/restic/blob/12073885f74b8faf83c0da9023da495b4bce1267/doc/050_restore.rst)。
- 提炼：备份要有确定的快照标识和目标；结构检查、实际内容检查和恢复验证覆盖不同风险，不能互相冒充。
- 取舍：文件备份工具不能自动提供数据库或跨系统事务一致性；恢复演练、切换点和新增写入保护是本 Skill 针对生产升级补充的要求。
- 对应：[生产规则](production.md)中的备份、恢复、数据边界与验收。

## 5. Strong Migrations：把破坏性迁移拆成兼容阶段

- 仓库：[ankane/strong_migrations](https://github.com/ankane/strong_migrations)，MIT。
- 阅读：[列变更、回填与迁移检查](https://github.com/ankane/strong_migrations/blob/20dc979026b41c4b8f3312b3a56553cd69cded17/README.md)。
- 提炼：识别改名、改类型和删除的兼容风险；先增加结构、兼容读写，再分批回填和切换；考虑锁、额外空间与回填负载。
- 取舍：它以 Active Record 和特定数据库为背景，且不检测所有危险回填；这里只采用分阶段思路，具体事务、索引和锁策略仍须按实际引擎核实。
- 对应：[生产规则](production.md)中的迁移与切换。

## 综合后的边界

这些项目分别解决依赖、版本、部署、备份或迁移的一部分。零一更新将上述判断与项目自身的领域约束、代码收敛、测试和数据核验串联；它是一套按证据推进的 Agent 工作流程，不是新的运维平台。实际执行仍使用目标项目已有且经过验证的工具。
