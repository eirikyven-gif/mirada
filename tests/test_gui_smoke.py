"""Arranca la interfaz sin pantalla (QT_QPA_PLATFORM=offscreen)."""
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402

QtWidgets = pytest.importorskip("PySide6.QtWidgets")


@pytest.fixture(scope="module")
def qapp():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


def test_main_window_and_prompter(qapp, tmp_path, monkeypatch):
    from mirada import config
    monkeypatch.setattr(config, "config_dir", lambda: tmp_path / "mirada")
    from mirada.app import MainWindow
    from mirada.settings import SettingsDialog

    w = MainWindow()
    w.conf["voice"] = False
    w.start_prompter()
    p = w.prompter
    assert p is not None and len(p.section_y) == 3
    p.jump_section(2)
    assert p.current_section() == 2
    p.toggle_mode()
    assert w.conf["mode"] == "floating"
    p.grab()                                   # ejecuta paintEvent
    SettingsDialog(w.conf, w).apply()
    w.stop_prompter()
    w.close()
    assert (tmp_path / "mirada" / "config.json").exists()


def test_camera_keys_and_battery_timer(qapp, tmp_path, monkeypatch):
    from mirada import config
    monkeypatch.setattr(config, "config_dir", lambda: tmp_path / "mirada")
    from PySide6.QtCore import QEvent, Qt
    from PySide6.QtGui import QGuiApplication, QKeyEvent

    from mirada.app import MainWindow
    from mirada.prompter import FPS_IDLE, FPS_MOVING

    w = MainWindow()
    w.conf.update(voice=False, mode="notch", camera_x_pct=50, countdown=0)
    w.start_prompter()
    p = w.prompter
    scr = QGuiApplication.primaryScreen().geometry()
    center = p.geometry().center().x()
    assert abs(center - scr.center().x()) <= 2

    def key(k, mod=Qt.KeyboardModifier.NoModifier):
        p.keyPressEvent(QKeyEvent(QEvent.Type.KeyPress, k, mod))

    key(Qt.Key.Key_Right, Qt.KeyboardModifier.ShiftModifier)
    assert w.conf["camera_x_pct"] == 55
    assert p.geometry().center().x() > center
    key(Qt.Key.Key_Left)
    assert w.conf["camera_x_pct"] == 54

    # en pausa y sin voz, el temporizador baja de frecuencia
    p.paused = True
    p.countdown_end = 0
    p.tick()
    assert p.timer.interval() == FPS_IDLE
    key(Qt.Key.Key_Space)            # reanudar
    p.tick()
    assert p.timer.interval() == FPS_MOVING

    # el ajuste muestra la pantalla y no rompe al aplicar
    from mirada.settings import SettingsDialog
    d = SettingsDialog(w.conf, w)
    assert d.screen_box.count() >= 2
    d.cam_preset.setCurrentIndex(d.cam_preset.findData("right"))
    d._preset_chosen(0)
    d.apply()
    assert w.conf["camera_x_pct"] == 85
    w.stop_prompter()
    w.close()


def test_calibration_flow(qapp, tmp_path, monkeypatch):
    from mirada import config
    monkeypatch.setattr(config, "config_dir", lambda: tmp_path / "mirada")
    from mirada import settings as st
    from mirada.config import load_conf

    def fake_start(self, device=""):
        self.stream = object()
        return True

    def tick_with_audio(ms, fn):
        # cada segundo simulado llegan bloques de audio con ruido de ventilador
        if d._calib_meter is not None:
            for _ in range(20):
                d._calib_meter.feed(0.36, now=0.0)
        fn()

    monkeypatch.setattr(st, "request_microphone", lambda context, callback: callback(True))
    monkeypatch.setattr(st, "AUDIO_OK", True)
    monkeypatch.setattr(st.VoiceMeter, "start", fake_start)
    monkeypatch.setattr(st.VoiceMeter, "stop", lambda self: None)
    monkeypatch.setattr(st.QTimer, "singleShot", staticmethod(tick_with_audio))
    d = st.SettingsDialog(load_conf())
    d.sens.setValue(100)
    d.start_calibration()
    assert d.calib_btn.isEnabled()
    assert d.sens.value() < 60
    assert "Ferdig" in d.calib_msg.text()

    # cerrar el diálogo a mitad de la medición no debe fallar
    monkeypatch.setattr(st.QTimer, "singleShot", staticmethod(lambda ms, fn: None))
    d.start_calibration()
    d.reject()
    d._calib_tick()


def test_norwegian_dialogs_and_numbers(qapp):
    from PySide6.QtCore import QCoreApplication, QLocale
    from PySide6.QtWidgets import QFileDialog

    from mirada.language import install_language

    translator = install_language(qapp)
    try:
        assert QCoreApplication.translate('QFileDialog', 'Open') == 'Åpne'
        assert QCoreApplication.translate('QDialogButtonBox', 'Cancel') == 'Avbryt'
        assert QLocale().toString(1.5, 'f', 1) == '1,5'
        dialog = QFileDialog()
        dialog.setOption(QFileDialog.Option.DontUseNativeDialog)
        assert dialog.labelText(QFileDialog.DialogLabel.FileName).replace('&', '') == 'Filnavn:'
    finally:
        qapp.removeTranslator(translator)


def test_formatting_reaches_saved_manuscript_and_prompter(qapp, tmp_path, monkeypatch):
    from PySide6.QtGui import QFont, QTextListFormat

    from mirada import config
    from mirada.app import MainWindow

    monkeypatch.setattr(config, "config_dir", lambda: tmp_path / "data")
    w = MainWindow()
    w.editor.load_markdown("#Innledning\nLes dette\nTre ord\n\nNeste del\n\nØvelse\n\nOpptak")
    w.editor.find("dette")
    w.formatting.bold.trigger()
    w.formatting.italic.trigger()
    w.formatting.strike.trigger()
    w.editor.find("Neste del")
    w.formatting.heading.activated.emit(2)
    w.editor.find("Øvelse")
    w.formatting.lists.activated.emit(1)
    w.editor.find("Opptak")
    w.formatting.lists.activated.emit(2)

    w.path = tmp_path / "manus.md"
    assert w.save_file()
    markdown = w.path.read_text(encoding="utf-8")
    assert "# Innledning" in markdown and "## Neste del" in markdown
    assert "***~~dette~~***" in markdown
    assert "- Øvelse" in markdown and "1. Opptak" in markdown

    w.editor.load_markdown(markdown)
    assert w.editor.toPlainText() == "Innledning\nLes dette\nTre ord\nNeste del\nØvelse\nOpptak"
    w.conf["voice"] = False
    w.start_prompter()
    p = w.prompter
    assert p is not None
    assert [title for title, _ in p.sections] == ["Innledning", "Neste del"]
    p.jump_section(1)
    assert p.current_section() == 1
    mark = p.doc.find("dette").charFormat()
    assert mark.fontWeight() == QFont.Weight.Bold
    assert mark.fontItalic() and mark.fontStrikeOut()
    assert p.doc.find("Innledning").charFormat().fontPointSize() < mark.fontPointSize()
    assert p.doc.find("Øvelse").currentList().format().style() == QTextListFormat.Style.ListDisc
    assert p.doc.find("Opptak").currentList().format().style() == QTextListFormat.Style.ListDecimal
    assert config.script_file().read_text(encoding="utf-8") == markdown
    w.close()


def test_typing_and_clearing_formatting(qapp, tmp_path, monkeypatch):
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QTextCursor
    from PySide6.QtTest import QTest

    from mirada import config
    from mirada.app import MainWindow
    from mirada.manuscript import to_markdown

    monkeypatch.setattr(config, "config_dir", lambda: tmp_path)
    w = MainWindow()
    w.editor.load_markdown("# Overskrift")
    w.editor.moveCursor(QTextCursor.MoveOperation.End)
    QTest.keyClick(w.editor, Qt.Key.Key_Return)
    w.formatting.italic.trigger()
    QTest.keyClicks(w.editor, "Kursiv")
    assert to_markdown(w.editor.document()) == "# Overskrift\n\n*Kursiv*\n"

    w.editor.selectAll()
    clear = next(action for action in w.formatting.actions() if action.text() == "Fjern formatering")
    clear.trigger()
    assert w.editor.toPlainText() == "Overskrift\nKursiv"
    assert "#" not in to_markdown(w.editor.document())
    assert "*" not in to_markdown(w.editor.document())
    w.editor.undo()
    assert to_markdown(w.editor.document()) == "# Overskrift\n\n*Kursiv*\n"
    w.close()
