"""Platform permissions; microphone audio stays on the device."""
import sys

from PySide6.QtCore import QCoreApplication, QMicrophonePermission, Qt


def request_microphone(context, callback):
    if sys.platform != "darwin":
        callback(True)
        return
    app = QCoreApplication.instance()
    permission = QMicrophonePermission()
    status = app.checkPermission(permission)
    if status == Qt.PermissionStatus.Undetermined:
        app.requestPermission(permission, context,
                              lambda result: callback(result.status() == Qt.PermissionStatus.Granted))
    else:
        callback(status == Qt.PermissionStatus.Granted)
