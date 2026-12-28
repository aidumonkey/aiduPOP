"""版本探测必须报告真正在跑的 Hermes，而不是过期的安装元数据。

背景：`hermes update` 只切换 checkout，不重建 editable 安装的 dist-info。
线上实测 dist-info 停留在 1.0.6，而实际运行 v1.1.2，日志与 doctor 因此长期误报。
本组测试锁住优先级：宿主运行时身份 > 惰性 __version__ > 安装元数据，
并保证前者返回 "unknown" 时不会遮蔽后面可用的来源。
"""

from __future__ import annotations

import importlib.util
import sys
import types
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace

_REPO_ROOT = Path(__file__).resolve().parent.parent


def _load_compat_module():
    """Load patching/hermes_adapter.py standalone (no package import side effects)."""
    name = "_hls_version_probe"
    spec = importlib.util.spec_from_file_location(
        name, _REPO_ROOT / "patching" / "hermes_adapter.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


@contextmanager
def _fake_host(*, base_version=None, attr_version=None, metadata_version=None):
    """Install the three seams _detect_version consults, in priority order."""
    saved = {}
    created = []

    def _put(name, mod):
        saved[name] = sys.modules.get(name)
        sys.modules[name] = mod
        created.append(name)

    hermes_cli = types.ModuleType("hermes_cli")
    hermes_cli.__path__ = []  # type: ignore[attr-defined]
    if attr_version is not None:
        hermes_cli.__version__ = attr_version  # type: ignore[attr-defined]
    _put("hermes_cli", hermes_cli)

    if base_version is not None:
        version_info = types.ModuleType("hermes_cli.version_info")
        version_info.get_version_info = lambda: SimpleNamespace(base_version=base_version)
        hermes_cli.version_info = version_info  # type: ignore[attr-defined]
        _put("hermes_cli.version_info", version_info)

    if metadata_version is not None:
        import importlib.metadata as real_md

        saved_md = real_md.version

        def _fake_version(dist):
            if dist == "hermes-agent":
                return metadata_version
            return saved_md(dist)

        real_md.version = _fake_version  # type: ignore[assignment]
    else:
        saved_md = None

    try:
        yield
    finally:
        if saved_md is not None:
            import importlib.metadata as real_md

            real_md.version = saved_md  # type: ignore[assignment]
        for name in created:
            prev = saved.get(name)
            if prev is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = prev


def test_runtime_identity_wins_over_stale_metadata():
    """The checkout is authoritative; editable dist-info can lag many releases."""
    mod = _load_compat_module()
    with _fake_host(base_version="1.1.2", attr_version="1.1.2", metadata_version="1.0.6"):
        assert mod.HermesCompat().hermes_version == "1.1.2"


def test_lazy_attribute_used_when_runtime_identity_unavailable():
    mod = _load_compat_module()
    with _fake_host(base_version=None, attr_version="1.1.1", metadata_version="1.0.6"):
        assert mod.HermesCompat().hermes_version == "1.1.1"


def test_metadata_is_last_resort():
    mod = _load_compat_module()
    with _fake_host(base_version=None, attr_version=None, metadata_version="1.0.6"):
        assert mod.HermesCompat().hermes_version == "1.0.6"


def test_unknown_runtime_identity_does_not_mask_other_sources():
    """A host reporting 'unknown' must not stop the later, usable sources."""
    mod = _load_compat_module()
    with _fake_host(base_version="unknown", attr_version="1.1.2", metadata_version="1.0.6"):
        assert mod.HermesCompat().hermes_version == "1.1.2"
