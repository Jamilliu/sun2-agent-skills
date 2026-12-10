# SUN2 Agent Skills

本仓库采用 **CC-Switch 方式 A（标准 Git 仓库布局）**。十个 skill 都在仓库根目录下，每个目录以 `SKILL.md` 为发现入口。通用技能不依赖项目；只有 `sun2-*` 技能包含 SUN2 的制品、流程和历史证据。常驻工作区守则单独安装，不随按需技能自动生效。

## 技能索引

| 通用工程技能 | 用途 |
| --- | --- |
| [pe-x86-binary-patching](pe-x86-binary-patching/SKILL.md) | PE32/x86 文件结构校验、节预算、ABI、重定位、独立双构建 |
| [win32-safe-loose-file-loader](win32-safe-loose-file-loader/SKILL.md) | 单文件白名单、路径身份、回退及每管理器卸载 |
| [headless-win32-native-harness](headless-win32-native-harness/SKILL.md) | Win32 x86 原生夹具、调用约定、D3D 离屏与证据边界 |
| [adversarial-release-signoff](adversarial-release-signoff/SKILL.md) | Phase 3 独立只读对抗审计、清单和发布门禁 |
| [win32-gdi-font-ui-matrix](win32-gdi-font-ui-matrix/SKILL.md) | GDI/D3DX 字体、DPI/分辨率、裁剪指标与 PNG 对照 |

| SUN2 专项技能 | 用途 |
| --- | --- |
| [sun2-wpk-table-inspector](sun2-wpk-table-inspector/SKILL.md) | WPK 只读溯源、CP936 表、冷启动/重载与效果依赖 |
| [sun2-iwz-ui-patching](sun2-iwz-ui-patching/SKILL.md) | IWZ 布局、CP936 原位文本规范化与 UI 验收 |
| [sun2-vc9-server-build](sun2-vc9-server-build/SKILL.md) | VC9 服务端构建、协议兼容、MAP 和暂存 |
| [sun2-prod-deploy-huorong-safe](sun2-prod-deploy-huorong-safe/SKILL.md) | 火绒约束、依赖顺序、备份回滚与只读读回 |
| [sun2-portal-v2-hotupdate](sun2-portal-v2-hotupdate/SKILL.md) | Portal v2 全文件热更、回退计划与双路径双轮复放 |

## CC-Switch 方式 A：从 Git 导入

以下是**后续由有权限的操作者执行**的可选操作；本地交付不创建远程仓库或推送。

1. 在 GitHub 创建私有仓库。审阅本仓库所有待发布文件并复核密钥/PII 扫描，再由操作者将 `main` 推送至该私库。
2. 打开 **CC-Switch → Skills（技能）→ Add Repository（添加仓库）**。填入私库、`main` 分支，并使用已批准的私库认证能力。如当前版本不支持该认证方式，则用下面的本地方案。不要将访问令牌写进仓库 URL。
3. 刷新发现列表，核对十个名字与上表一致；选择要安装的技能。在技能管理的应用矩阵中按需启用 **Codex / Claude / Gemini**，不需要的保持关闭。
4. 检查目标应用看到的实际 `SKILL.md`、`scripts/`、`references/` 和 `templates/`。重载应用或新建会话验证可发现性。各版本按钮文案可能不同；此交付未实测 GUI 或私库导入。

## Windows 离线 / 本地复制

1. 从可信本地检出复制**完整的技能目录**到目标应用配置的 skills 根目录。不要把仓库根目录当成一个技能，也不要只复制 `SKILL.md`。
2. Windows 的符号链接/目录联接受文件系统和权限约束。离线或权限不明时使用普通目录复制；不要为同步关闭系统防护或把活动目录重定向到共享仓库。
3. 同名技能存在时先比较版本、备份并择一；不要盲目覆盖正在使用的目录。
4. 单独审阅 [SUN2 常驻 AGENTS.md 模板](templates/sun2-AGENTS.md)。如工作区没有 `AGENTS.md`，可复制为工作区根路径的 `AGENTS.md`；已有时人工合并，不覆盖。

## Tech Lead 调用示例

- “使用 `pe-x86-binary-patching`，核对两份独立构建以及 PE32 结构；只读，不发布。”
- “使用 `sun2-wpk-table-inspector`，先钉住归档摘要，区分冷启动与重载来源；不要改档。”
- “使用 `adversarial-release-signoff` 做独立 Phase 3，先独立枚举和复算哈希，给出 PASS/BLOCK 与未验证范围。”
- “使用 `sun2-portal-v2-hotupdate` 准备本地阶段与四轮复放计划；不连生产、不启动 GUI。”

按需打开该技能入口与相关参考即可。调用技能不扩大当前操作权限。

## 本地验证

要求 Python 3.10+ 与 Git；所有 CLI 仅使用标准库。GDI 测量需要 Windows；其他平台仅验证它以明确错误退出。验证器检查 README/技能相对链接、技能入口、已追踪文件及工作树内容（含未忽略的新文件）；临时编译结果和合成夹具在仓库外，结束自动清理。

```powershell
python .\scripts\validate_skills_repo.py
```

- [自动验证器](scripts/validate_skills_repo.py)：结构、Python 编译/帮助、正负向功能与秘密/领域泄漏检查。
- CLI 各自支持 `--help`。本地工具 PASS 不表示远端上传、打包客户端运行或真实 GPU/UI 已验证。
