# Build on the target operating system: python -m PyInstaller packaging/desktop/mirada.spec
import os
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files
from PyInstaller.utils.hooks.qt import pyside6_library_info

root = Path(SPECPATH).parent.parent
version = (root / 'src/mirada/__init__.py').read_text().split('__version__ = "')[1].split('"')[0]
icons = root / 'packaging/desktop'
windows_icon = str(icons / 'mirada.ico') if sys.platform == 'win32' else None
a = Analysis(
    [str(root / 'packaging/desktop/entry.py')],
    pathex=[str(root / 'src')],
    datas=collect_data_files('mirada') + [(str(root / 'LICENSE'), 'licenses')],
    binaries=pyside6_library_info.collect_plugins('permissions') if sys.platform == 'darwin' else [],
    hiddenimports=[],
    hookspath=[],
    # Qt's hooks collect its plugins/translations and sounddevice's PortAudio binaries.
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name='Mirada', console=False,
          icon=windows_icon,
          uac_admin=False, codesign_identity=os.environ.get('MACOS_SIGN_IDENTITY'),
          entitlements_file=str(root / 'packaging/desktop/entitlements.plist') if sys.platform == 'darwin' else None)
coll = COLLECT(exe, a.binaries, a.datas, name='Mirada')
if sys.platform == 'win32':
    portable_flag = ('mirada/portable.flag', str(root / 'packaging/desktop/portable.flag'), 'DATA')
    standalone = EXE(pyz, a.scripts, a.binaries, [*a.datas, portable_flag],
                     name=f'Mirada-{version}-Windows-x64-Portable', console=False,
                     icon=windows_icon, uac_admin=False)
if sys.platform == 'darwin':
    app = BUNDLE(coll, name='Mirada.app', bundle_identifier='no.mirada.desktop',
                 icon=str(icons / 'mirada.icns'),
                 codesign_identity=os.environ.get('MACOS_SIGN_IDENTITY'),
                 entitlements_file=str(root / 'packaging/desktop/entitlements.plist'),
                 info_plist={
                     'CFBundleShortVersionString': version,
                     'CFBundleVersion': version,
                     'CFBundleDisplayName': 'Mirada',
                     'CFBundleDevelopmentRegion': 'nb',
                     'CFBundleLocalizations': ['nb'],
                     'NSMicrophoneUsageDescription':
                         'Mirada bruker mikrofonens lydnivå til å rulle teksten mens du snakker. Lyden sendes ikke ut.',
                     'NSLocalNetworkUsageDescription':
                         'Valgfri fjernkontroll lar telefonen styre Mirada på samme lokale nettverk.',
                     'NSHighResolutionCapable': True,
                 })
