"""Regression checks for user data and desktop permissions."""
from pathlib import Path
from shutil import move
from types import SimpleNamespace

import pytest

from mirada import config


@pytest.mark.parametrize(('platform', 'relative'), [
    ('win32', 'local/Mirada'), ('darwin', 'Library/Application Support/Mirada'),
    ('linux', '.config/mirada'),
])
def test_platform_data_and_legacy_migration(tmp_path, monkeypatch, platform, relative):
    monkeypatch.setattr(config, 'sys', SimpleNamespace(platform=platform))
    monkeypatch.setattr(Path, 'home', classmethod(lambda cls: tmp_path))
    monkeypatch.delenv('XDG_CONFIG_HOME', raising=False)
    monkeypatch.setenv('LOCALAPPDATA', str(tmp_path / 'local'))
    legacy = tmp_path / '.config/mirada'
    legacy.mkdir(parents=True)
    (legacy / 'guion.md').write_text('Ærlig manus om øyer og blåbær', encoding='utf-8')
    target = config.config_dir()
    assert target == tmp_path / relative
    assert (target / 'guion.md').read_text(encoding='utf-8') == 'Ærlig manus om øyer og blåbær'
    (target / 'guion.md').write_text('Nyere manus', encoding='utf-8')
    assert (config.config_dir() / 'guion.md').read_text(encoding='utf-8') == 'Nyere manus'


def test_failed_atomic_replace_preserves_script(tmp_path, monkeypatch):
    manuscript = tmp_path / 'manus.md'
    manuscript.write_text('Opprinnelig manus', encoding='utf-8')

    def fail_replace(*args):
        raise PermissionError('Filen er låst')

    monkeypatch.setattr(Path, 'replace', fail_replace)
    with pytest.raises(PermissionError):
        config.atomic_write(manuscript, 'Nytt manus')
    assert manuscript.read_text(encoding='utf-8') == 'Opprinnelig manus'
    assert list(tmp_path.iterdir()) == [manuscript]


@pytest.mark.parametrize('bundled_flag', [False, True])
def test_portable_windows_data_moves_with_app(tmp_path, monkeypatch, bundled_flag):
    app_dir = tmp_path / 'Mirada på minnepinne'
    app_dir.mkdir()
    resources = tmp_path / 'temp' / 'mirada' if bundled_flag else app_dir
    resources.mkdir(parents=True, exist_ok=True)
    marker = resources / 'portable.flag'
    marker.touch()
    if bundled_flag:
        monkeypatch.setattr(config, '__file__', str(resources / 'config.py'))
    runtime = SimpleNamespace(platform='win32', frozen=True, executable=str(app_dir / 'Mirada.exe'))
    monkeypatch.setattr(config, 'sys', runtime)
    profile = tmp_path / 'local' / 'Mirada'
    monkeypatch.setenv('LOCALAPPDATA', str(profile.parent))
    profile.mkdir(parents=True)
    (profile / 'guion.md').write_text('Manus fra installasjonen', encoding='utf-8')

    assert not config.script_file().exists()
    assert config.config_dir() == app_dir / 'data' / 'mirada'
    config.atomic_write(config.script_file(), 'Et manus om øyer og blåbær')
    conf = config.load_conf()
    conf['speed'] = 77
    config.save_conf(conf)

    moved = tmp_path / 'Flyttet Mirada'
    move(app_dir, moved)
    runtime.executable = str(moved / 'Mirada.exe')
    assert config.script_file().read_text(encoding='utf-8') == 'Et manus om øyer og blåbær'
    assert config.load_conf()['speed'] == 77

    if bundled_flag:
        marker.unlink()
    runtime.executable = str(tmp_path / 'installert' / 'Mirada.exe')
    assert config.script_file().read_text(encoding='utf-8') == 'Manus fra installasjonen'


def test_macos_denied_permission_never_opens_microphone(monkeypatch):
    from PySide6.QtCore import Qt

    from mirada import platform_support as support

    monkeypatch.setattr(support, 'sys', SimpleNamespace(platform='darwin'))
    app = SimpleNamespace(checkPermission=lambda p: Qt.PermissionStatus.Denied)
    monkeypatch.setattr(support, 'QCoreApplication', SimpleNamespace(instance=lambda: app))
    results = []
    support.request_microphone(None, results.append)
    assert results == [False]


def test_macos_requests_undetermined_permission(monkeypatch):
    from PySide6.QtCore import Qt

    from mirada import platform_support as support

    monkeypatch.setattr(support, 'sys', SimpleNamespace(platform='darwin'))
    callbacks = []
    app = SimpleNamespace(checkPermission=lambda p: Qt.PermissionStatus.Undetermined,
                          requestPermission=lambda p, context, callback: callbacks.append(callback))
    monkeypatch.setattr(support, 'QCoreApplication', SimpleNamespace(instance=lambda: app))
    results = []
    support.request_microphone(None, results.append)
    assert results == []
    callbacks[0](SimpleNamespace(status=lambda: Qt.PermissionStatus.Granted))
    assert results == [True]
