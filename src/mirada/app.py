"""Ventana principal (editor de guion) y punto de entrada."""
from __future__ import annotations

import os
import sys
from pathlib import Path

from PySide6.QtCore import QLocale, QTimer
from PySide6.QtGui import QAction, QIcon, QKeySequence
from PySide6.QtWidgets import QApplication, QFileDialog, QMainWindow, QMessageBox, QStatusBar, QToolBar

from . import __version__
from .audio import AUDIO_OK, VoiceMeter
from .config import APP, SAMPLE, atomic_write, load_conf, reading_minutes, save_conf, script_file
from .language import install_language
from .manuscript import FormattingToolbar, ManuscriptEditor, sections, to_markdown
from .platform_support import request_microphone
from .prompter import Prompter
from .remote import RemoteBridge
from .settings import SettingsDialog

HELP = """Hurtigtaster i teleprompteren:
  Mellomrom     pause / fortsett
  ↑ / ↓         raskere / saktere
  Page Up/Down  forrige / neste seksjon
  1–9           gå til seksjon
  Home          tilbake til starten med nedtelling
  V             slå mikrofonstyring av/på
  M             speilvisning
  + / −         skriftstørrelse
  N             bytt kamerastripe / flytende vindu
  ← / →         flytt kamerastripen (Shift: større steg)
  Esc           lukk teleprompteren
Musehjul: rull manuelt. Pekeren over teksten: pause når dette er aktivert.
Mikrofonstyring måler lydnivå lokalt; den gjenkjenner ikke ord."""


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.conf = load_conf()
        self.voice = VoiceMeter()
        self.voice.set_sensitivity(self.conf["sensitivity"])
        self.prompter: Prompter | None = None
        self.path: Path | None = None
        self.remote = RemoteBridge()
        self.remote.command.connect(self.on_remote)
        self.remote_url = ""

        self.setWindowTitle(APP)
        self.resize(900, 640)
        self.editor = ManuscriptEditor()
        try:
            text = script_file().read_text(encoding="utf-8-sig")
        except (OSError, UnicodeError):
            text = SAMPLE
        self.editor.load_markdown(text)
        self.setCentralWidget(self.editor)

        tb = QToolBar("Hovedverktøylinje")
        tb.setMovable(False)
        self.addToolBar(tb)

        def act(label, slot, shortcut=None):
            a = QAction(label, self)
            a.triggered.connect(slot)
            if shortcut:
                a.setShortcut(QKeySequence(shortcut))
            tb.addAction(a)
            return a

        act("▶ Start teleprompter", self.start_prompter, "Ctrl+Return")
        act("■ Stopp", self.stop_prompter, "Ctrl+.")
        tb.addSeparator()
        act("Åpne…", self.open_file, "Ctrl+O")
        act("Lagre", self.save_file, "Ctrl+S")
        act("Lagre som…", self.save_as)
        tb.addSeparator()
        act("Innstillinger", self.open_settings, "Ctrl+,")
        act("Hjelp", self.show_help, "F1")
        self.addToolBarBreak()
        self.formatting = FormattingToolbar(self.editor, self)
        self.addToolBar(self.formatting)

        self.status = QStatusBar()
        self.setStatusBar(self.status)
        self.editor.textChanged.connect(self.update_status)
        self.update_status()
        self.apply_remote()

        self.autosave = QTimer(self)
        self.autosave.timeout.connect(self.save_internal)
        self.autosave.start(5000)

        self.state_timer = QTimer(self)
        self.state_timer.timeout.connect(self.push_state)
        self.state_timer.start(500)

    # ---------- archivos ----------
    def save_internal(self):
        try:
            path = script_file()
            path.parent.mkdir(parents=True, exist_ok=True)
            atomic_write(path, to_markdown(self.editor.document()))
        except OSError as error:
            self.status.showMessage(f"Kunne ikke lagre automatisk: {error}", 10000)

    def open_file(self):
        fn, _ = QFileDialog.getOpenFileName(self, "Åpne manus", str(Path.home()),
                                            "Tekst (*.txt *.md);;Alle filer (*)",
                                            options=QFileDialog.Option.DontUseNativeDialog)
        if fn:
            try:
                text = Path(fn).read_text(encoding="utf-8-sig")
            except (OSError, UnicodeError) as error:
                QMessageBox.warning(self, "Kunne ikke åpne manus", str(error))
                return
            self.path = Path(fn)
            self.editor.load_markdown(text)
            self.setWindowTitle(f"{APP} — {self.path.name}")

    def save_file(self):
        if self.path is None:
            return self.save_as()
        try:
            atomic_write(self.path, to_markdown(self.editor.document()))
        except OSError as error:
            QMessageBox.warning(self, "Kunne ikke lagre manus", str(error))
            return False
        self.status.showMessage(f"Lagret i {self.path}", 3000)
        return True

    def save_as(self):
        fn, _ = QFileDialog.getSaveFileName(self, "Lagre manus", str(Path.home() / "manus.md"),
                                            "Markdown (*.md);;Tekst (*.txt)",
                                            options=QFileDialog.Option.DontUseNativeDialog)
        if fn:
            previous = self.path
            self.path = Path(fn)
            if not self.save_file():
                self.path = previous
                return
            self.setWindowTitle(f"{APP} — {self.path.name}")

    # ---------- prompter ----------
    def start_prompter(self):
        if self.conf["voice"]:
            request_microphone(self, self._start_prompter)
        else:
            self._start_prompter(False)

    def _start_prompter(self, microphone_allowed):
        self.stop_prompter()
        self.save_internal()
        self.voice.set_sensitivity(self.conf["sensitivity"])
        if self.conf["voice"] and microphone_allowed:
            if not self.voice.start(self.conf["input_device"]):
                self.status.showMessage(f"Mikrofonen er utilgjengelig. Ruller med fast hastighet: {self.voice.error}",
                                        8000)
        if self.conf["voice"] and not microphone_allowed:
            self.status.showMessage("Mikrofontilgang avslått. Ruller med fast hastighet.", 8000)
        self.prompter = Prompter(self.conf, self.editor.document(), self.voice)
        self.prompter.closed.connect(self.on_prompter_closed)
        self.prompter.show()
        self.prompter.raise_()
        self.prompter.activateWindow()
        self.prompter.setFocus()

    def stop_prompter(self):
        if self.prompter is not None:
            self.prompter.close()

    def on_prompter_closed(self):
        self.prompter = None
        self.voice.stop()
        self.save_configuration()

    # ---------- remoto ----------
    def apply_remote(self):
        if self.conf["remote"]:
            self.remote_url = self.remote.start(int(self.conf["remote_port"]), self.conf["remote_token"])
        else:
            self.remote.stop()
            self.remote_url = ""
        self.update_status()

    def on_remote(self, cmd: str, i: int):
        if self.prompter is None:
            if cmd in ("toggle", "restart"):
                self.start_prompter()
            return
        self.prompter.handle_remote(cmd, i)

    def push_state(self):
        p = self.prompter
        self.remote.state = {
            "open": p is not None,
            "paused": bool(p.paused) if p else True,
            "speed": int(self.conf["speed"]),
            "sections": [title for title, _ in (p.sections if p else self.editor_sections)],
        }

    # ---------- ajustes / ayuda ----------
    def open_settings(self):
        d = SettingsDialog(self.conf, self)
        if d.exec():
            d.apply()
            self.save_configuration()
            self.voice.set_sensitivity(self.conf["sensitivity"])
            self.apply_remote()
            if self.prompter is not None:
                self.prompter.build_doc()
                self.prompter.apply_mode()

    def show_help(self):
        txt = f"{APP} {__version__}\n\n{HELP}"
        if self.remote_url:
            txt += f"\n\nFjernkontroll: åpne på telefonen\n{self.remote_url}"
        QMessageBox.information(self, "Hjelp for Mirada", txt)

    def update_status(self):
        self.editor_sections = sections(self.editor.document())
        text = self.editor.toPlainText()
        n = len(self.editor_sections)
        words = len(text.split())
        mins = reading_minutes(text)
        msg = f"{words} ord · ~{QLocale().toString(mins, 'f', 1)} min ved 140 ord/min · {n} seksjoner"
        if self.remote_url:
            msg += f" · Fjernkontroll: {self.remote_url}"
        if not AUDIO_OK:
            msg += " · Lyd er utilgjengelig"
        self.status.showMessage(msg)

    def save_configuration(self):
        try:
            save_conf(self.conf)
        except OSError as error:
            self.status.showMessage(f"Kunne ikke lagre innstillingene: {error}", 10000)

    def closeEvent(self, e):
        self.save_internal()
        self.stop_prompter()
        self.remote.stop()
        self.save_configuration()
        super().closeEvent(e)


def app_icon() -> QIcon:
    bundled = Path(__file__).with_name("mirada.svg")
    icon = QIcon.fromTheme("mirada")
    if icon.isNull() and bundled.exists():
        icon = QIcon(str(bundled))
    return icon if not icon.isNull() else QIcon.fromTheme("accessories-text-editor")


def setup_platform() -> None:
    """En Wayland, Qt no puede posicionar ventanas ni mantenerlas encima;
    XWayland (xcb) sí, así que se usa por defecto."""
    if (sys.platform.startswith("linux") and os.environ.get("WAYLAND_DISPLAY") and "QT_QPA_PLATFORM" not in os.environ
            and os.environ.get("MIRADA_WAYLAND") != "1"):
        os.environ["QT_QPA_PLATFORM"] = "xcb"


def main():
    if "--version" in sys.argv:
        print(f"mirada {__version__}")
        return
    if "--help" in sys.argv or "-h" in sys.argv:
        print("Bruk: mirada [--start] [--version]\n  --start   åpner teleprompteren direkte")
        return
    setup_platform()
    QLocale.setDefault(QLocale("nb_NO"))
    app = QApplication(sys.argv)
    app.translator = install_language(app)
    app.setApplicationName(APP)
    app.setDesktopFileName("mirada")
    app.setApplicationVersion(__version__)
    app.setWindowIcon(app_icon())
    w = MainWindow()
    w.show()
    if "--start" in sys.argv:
        QTimer.singleShot(300, w.start_prompter)
    sys.exit(app.exec())

