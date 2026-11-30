#!/usr/bin/env python3
"""PhosphorBars: draggable, independently scalable X11 audio spectrum overlay."""
import sys
import os
import signal
import numpy as np
from PySide6.QtCore import Qt, QTimer, QPoint
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QApplication, QWidget
import soundcard as sc

BARS = 32
RATE = 44100
CHUNK = 2048

class Overlay(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('PhosphorBars')
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.resize(640, 160)
        self.move(150, 150)
        self.levels = np.zeros(BARS)
        self.peaks = np.zeros(BARS)
        self.peak_hold = np.zeros(BARS, dtype=int)
        self.drag_start = None
        self.sensitivity = 0.35
        self.tilt = 0.55
        self.recorder = None
        self.audio = None
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(35)

    def start_audio(self):
        speaker = sc.default_speaker()
        if speaker is None:
            raise RuntimeError('No default speaker found')
        monitors = sc.all_microphones(include_loopback=True)
        monitor = next((m for m in monitors if m.isloopback and speaker.name in m.name), None)
        if monitor is None:
            monitor = sc.get_microphone(id=speaker.id, include_loopback=True)
        self.audio = monitor.recorder(samplerate=RATE, blocksize=CHUNK)
        self.recorder = self.audio.__enter__()

    def tick(self):
        if self.recorder is None:
            return
        try:
            samples = self.recorder.record(numframes=CHUNK)
            mono = np.mean(samples, axis=1) if samples.ndim > 1 else samples
            windowed = mono * np.hanning(len(mono))
            spectrum = np.abs(np.fft.rfft(windowed))
            freqs = np.fft.rfftfreq(len(mono), 1 / RATE)
            edges = np.geomspace(45, 14000, BARS + 1)
            new = np.zeros(BARS)
            for i in range(BARS):
                selection = (freqs >= edges[i]) & (freqs < edges[i + 1])
                if selection.any():
                    new[i] = np.sqrt(np.mean(spectrum[selection] ** 2))
            # Reduce bass dominance and give quieter upper frequencies room to move.
            centers = np.sqrt(edges[:-1] * edges[1:])
            compensation = np.power(centers / 500.0, self.tilt)
            weighted = new * compensation * self.sensitivity
            new = np.clip(np.log1p(weighted) / 3.0, 0, 1)
            self.levels = np.maximum(new, self.levels * 0.82)
            rising = self.levels >= self.peaks
            self.peaks[rising] = self.levels[rising]
            self.peak_hold[rising] = 9
            self.peak_hold = np.maximum(0, self.peak_hold - 1)
            falling = self.peak_hold == 0
            self.peaks[falling] = np.maximum(self.levels[falling], self.peaks[falling] - 0.025)
            self.update()
        except Exception as exc:
            self.timer.stop()
            print(f'Audio capture error: {exc}', file=sys.stderr)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, False)
        gap = max(2, round(self.width() / 170))
        bar_width = (self.width() - (BARS - 1) * gap) / BARS
        segments = 18
        seg_gap = max(1, round(self.height() / 90))
        seg_height = max(2, (self.height() - 6 - (segments - 1) * seg_gap) / segments)
        base = self.height() - 2
        for i, value in enumerate(self.levels):
            x = round(i * (bar_width + gap))
            w = max(1, round(bar_width))
            lit = round(float(value) * segments)
            for row in range(lit):
                ratio = row / (segments - 1)
                if ratio < 0.56:
                    color = QColor(35, 255, 95, 245)
                elif ratio < 0.76:
                    color = QColor(255, 238, 35, 250)
                elif ratio < 0.90:
                    color = QColor(255, 132, 20, 250)
                else:
                    color = QColor(255, 38, 55, 255)
                y = round(base - (row + 1) * seg_height - row * seg_gap)
                p.fillRect(x, y, w, max(1, round(seg_height)), color)
            peak_row = min(segments - 1, max(0, round(float(self.peaks[i]) * segments) - 1))
            if self.peaks[i] > 0.035:
                y = round(base - (peak_row + 1) * seg_height - peak_row * seg_gap)
                p.fillRect(x, y, w, max(1, round(seg_height)), QColor(245, 250, 255, 255))
        p.end()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.drag_start = event.globalPosition().toPoint() - self.pos()
        elif event.button() == Qt.RightButton:
            self.close()

    def mouseMoveEvent(self, event):
        if self.drag_start is not None and event.buttons() & Qt.LeftButton:
            self.move(event.globalPosition().toPoint() - self.drag_start)

    def mouseReleaseEvent(self, event):
        self.drag_start = None

    def wheelEvent(self, event):
        factor = 1.1 if event.angleDelta().y() > 0 else 1 / 1.1
        modifiers = event.modifiers()
        if modifiers & Qt.ShiftModifier:
            self.resize(max(160, int(self.width() * factor)), self.height())
        elif modifiers & Qt.ControlModifier:
            self.resize(self.width(), max(50, int(self.height() * factor)))
        else:
            self.resize(max(160, int(self.width() * factor)), max(50, int(self.height() * factor)))

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.close()
        elif event.key() in (Qt.Key_Plus, Qt.Key_Equal):
            self.sensitivity = min(8.0, self.sensitivity * 1.2)
            print(f'Sensitivity: {self.sensitivity:.2f}', flush=True)
        elif event.key() == Qt.Key_Minus:
            self.sensitivity = max(0.01, self.sensitivity / 1.2)
            print(f'Sensitivity: {self.sensitivity:.2f}', flush=True)
        elif event.key() == Qt.Key_BracketRight:
            self.tilt = min(1.5, self.tilt + 0.1)
            print(f'Treble compensation: {self.tilt:.2f}', flush=True)
        elif event.key() == Qt.Key_BracketLeft:
            self.tilt = max(-0.5, self.tilt - 0.1)
            print(f'Treble compensation: {self.tilt:.2f}', flush=True)
        elif event.key() == Qt.Key_0:
            self.sensitivity, self.tilt = 0.35, 0.55
            print('Tuning reset', flush=True)
        else:
            super().keyPressEvent(event)

    def closeEvent(self, event):
        # Avoid soundcard/PulseAudio shutdown deadlock; OS reclaims resources.
        self.timer.stop()
        os._exit(0)

if __name__ == '__main__':
    # Ctrl+C also exits, without waiting for PulseAudio cleanup.
    signal.signal(signal.SIGINT, lambda signum, frame: os._exit(130))
    app = QApplication(sys.argv)
    overlay = Overlay()
    try:
        overlay.start_audio()
    except Exception as exc:
        print(f'Unable to start audio monitor: {exc}', file=sys.stderr)
        sys.exit(1)
    overlay.show()
    sys.exit(app.exec())
