# VERSIONING.md — aiduPOP 版本治理政策（f 世代 · 2026-12-28 起）

> 与 **aiduMEI**、**aiduCAT** 统一。`f` = future / fantasy / forever。
> 历史 v2.x 世代政策见文末留档；自 f0.1 起以本文为准。

## 1. 形态与映射

| 用途 | 载体 | 本轮取值 |
|---|---|---|
| 包版本（PEP 440，供 setuptools / Python 打包） | `plugin.yaml` 的 `version` | `0.1.0` |
| 代码标识（逻辑映射，不单独作包版本） | `f{major}.{minor}.{patch}` | `f0.1.0` |
| 对外发行标识 / Git Tag / Release 标题 | `plugin.yaml` 的 `release_version` 及 Tag | `f0.1` |

- **包版本必须纯数字**：`setup.py` 把 `plugin.yaml` 的 `version` 直接传给
  `setuptools.setup(version=...)`，packaging 强制 PEP 440 校验；写成 `f0.1.0` 会抛
  `InvalidVersion`，触发 Hermes 构建插件环境失败并**自动禁用插件**（2026-12-28 实证事故）。
- `version` 与 `release_version` 同写在唯一真相源 `plugin.yaml`，映射恒为
  `release_version == "f" + major + "." + minor`。
- `setup.py` 读 `version` 作包版本；对外 Tag 与 Release 标题一律用 `release_version`
  （`f0.1`），**逐字相同**，禁止任何尾缀或 emoji。
- README 不写死包版本字面量（由 `test_version_single_source.py` 强制），只展示动态徽章
  和对外发行标识 `f0.1`。

## 2. 递进规则

- **常规升级**（缺陷修复、稳定性加固、功能增强）：升 minor —— 包版本 `0.1.0 → 0.2.0`、
  对外标识 `f0.1 → f0.2`（逻辑代码标识 `f0.2.0`）。
- **同一发行版内的补丁**：只升 patch —— 包版本 `0.1.0 → 0.1.1`，对外标识仍为 `f0.1`。
- **颠覆性改造**：升 major —— `0.x → 1.0.0`、对外 `f1.0`。
- 不使用 alpha / beta / gamma 后缀。

## 3. 双仓同号

- 主仓：`GitHub` `https://github.com/aidumonkey/aiduPOP`（公开，唯一维护仓）
- Gitee / GitLab：已停用，不再同步或巡检。

同一 main 分支提交；代码与历史 tag/release 保持一致。

## 4. 铁律

1. **Release 标题必须是纯版本号**（`f0.1`），禁止任何尾缀、副标题、代号、emoji；
   硬标准 `release.name == release.tag_name`，发布后必须回读验证。
2. 既有公开 Tag 与 Release **永不修改、永不删除**；历史问题只能向前修。
3. 每版在 `docs/CHANGELOG.md` 留主题与**实测数字**（测试通过数、真机验证项）。
4. 版本守卫（`tests/test_fork_version_guard.py`）只锁形态，不枚举具体版本，升版无需改守卫。

## 5. 历史留档（v2.x 世代）

v2.4 起停止 PyPI / GHCR 分发，改为 Hermes 插件源码安装；v2.x 采用两级公开版本号
（`2.4`～`2.8`），由当时的白名单守卫锁定。该世代政策自 f0.1 起停用，历史 Tag 原样保留。
