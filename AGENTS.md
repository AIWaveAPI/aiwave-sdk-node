# AGENTS.md — AIWave Node SDK（云端代理操作手册）

本文件约束所有自动化代理（Codex 云端、CI、脚本）在本仓库的行为。违反任一红线 = 立即停止并报告，不要自行修复。

## 你在操作什么

AIWave（https://aiwave.live/）的官方 Node.js SDK：OpenAI 兼容客户端封装，发布到 npm。README 与 JSDoc 里的每个数字都会被开发者当成定价事实。

## 权威数据源（唯一事实）

- **实时价格**：`https://aiwave.live/api/pricing`（模型数以该端点返回为准，不要写死数字；倍率字段）
- `/api/v1/pricing` 是快照（2026-10-24），禁止用于"现价"表述
- 任何写进 README/JSDoc/示例的价格或模型 ID，必须能逐字回溯到实时端点；回溯不了就不写数字
- 模型 ID 必须真实在售（以服务器 abilities 路由为准，端点在场 ≠ 在售）

## 营销红线（主理人已否决，禁止出现）

- ❌ 未上线功能预告（免费层未上线）
- ❌ 一键切换话术（"just change one string" / "swap base_url and go"）
- ❌ 无证据竞品断言
- ❌ 未实测的性能/延迟数字

## 写操作规则

- 分支 → commit → PR（草稿）。不直接 push main；不自行 merge
- 版本号遵循 SemVer；破坏性 API 变更必须 major
- 发布流程（仅主理人授权后）：版本 bump → changelog → tag → npm publish。**代理不得自行发布 npm**
- 提交前：现有测试/lint 全过；涉及文档数字时对照实时端点
- 凭据（npm token、测试 API key）永不入库

## 事实冲突裁决

现场锚点与文档/记忆冲突时以现场为准，双源复核后再下结论。单一来源 grep 0 = 假阴性候选。
