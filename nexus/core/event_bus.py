from __future__ import annotations

from PyQt6.QtCore import QObject, pyqtSignal


class EventBus(QObject):
    toggle_overlay = pyqtSignal()
    toggle_input_focus = pyqtSignal()
    start_region_capture = pyqtSignal()
    submit_prompt = pyqtSignal(str)
    response_delta = pyqtSignal(str)
    response_done = pyqtSignal(str)
    response_error = pyqtSignal(str)
    image_attached = pyqtSignal(str)
    set_busy = pyqtSignal(bool)
    speak_response = pyqtSignal(str)
