"""WP-8: 版本形态守卫（f 世代 · 与 aiduMEI / aiduCAT 统一）。

f 世代规格（docs/VERSIONING.md）：
- 包版本（`plugin.yaml` 的 `version`）：纯数字 PEP 440 三段 `X.Y.Z`（如 `0.1.0`）。
  **必须纯数字**：`setup.py` 把该值直接传给 `setuptools.setup(version=...)`，
  写成 `f0.1.0` 会抛 `packaging.version.InvalidVersion` 并导致 Hermes 禁用插件。
- 对外发行标识 / Tag / Release 标题（`plugin.yaml` 的 `release_version`）：
  `fX.Y`（如 `f0.1`），与包版本映射为 `f{major}.{minor}`，且 Tag 与 Release 标题逐字相同。

历史 v2.x 版本号是当时的真实事实，保留在 CHANGELOG 叙述里，不改写。
"""
import re
from pathlib import Path

import yaml

_REPO_ROOT = Path(__file__).resolve().parent.parent

# PEP 440 发行版本（不接受 pre/post/dev 后缀，统一严格三段纯数字）
_PACKAGE_VERSION_RE = re.compile(r"^\d+\.\d+\.\d+$")
_PUBLIC_VERSION_RE = re.compile(r"^f\d+\.\d+$")


def _manifest() -> dict:
    data = yaml.safe_load((_REPO_ROOT / "plugin.yaml").read_text(encoding="utf-8"))
    assert isinstance(data, dict), "plugin.yaml 顶层必须是 mapping"
    return data


def test_package_version_is_pep440_numeric():
    v = str(_manifest().get("version") or "")
    assert _PACKAGE_VERSION_RE.match(v), (
        f"包版本 {v!r} 必须是纯数字 X.Y.Z（PEP 440），禁止带 f 前缀或后缀"
    )
    # 实测交给打包库解析，确保不会在生产构建时抛 InvalidVersion
    from packaging.version import Version

    assert str(Version(v)) == v


def test_public_release_version_matches_package_mapping():
    data = _manifest()
    pkg = str(data["version"])
    pub = str(data.get("release_version") or "")
    assert _PUBLIC_VERSION_RE.match(pub), f"对外发行标识 {pub!r} 必须是 f<major>.<minor>"
    major, minor, _patch = pkg.split(".")
    expected = f"f{major}.{minor}"
    assert pub == expected, f"对外标识 {pub!r} 与包版本映射 {expected!r} 不一致"

