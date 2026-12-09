"""
Update-Banner Komponente für PySide6 gemäß tim-update Skill.
Zeigt eine nicht-blockierende Benachrichtigung an, wenn eine neuere Version verfügbar ist,
und ermöglicht ein 1-Klick Terminal In-Place Update (macOS) bzw. Browser-Weiterleitung (Windows).
"""

import sys
from PySide6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QLabel, QPushButton, QMessageBox, QSizePolicy
)
from PySide6.QtCore import QUrl, QSize, Qt
from PySide6.QtGui import QDesktopServices
from ui.i18n import tr
from ui.icon_helper import get_rune_icon
from core.update_service import (
    execute_terminal_update,
    open_external_url,
    sanitize_download_url,
    DEFAULT_DOWNLOAD_URL,
    DEFAULT_MAC_INSTALL_CMD,
)


class UpdateBanner(QWidget):
    """
    Dezentes, dismissbares Banner am oberen Rand des Hauptfensters.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.update_info = None
        self.download_url = DEFAULT_DOWNLOAD_URL
        self.mac_install_cmd = DEFAULT_MAC_INSTALL_CMD
        self.linux_install_cmd = None
        self.is_updating = False
        self.hide()  # Standardmäßig unsichtbar

        # Widget-Styling: Dezenter Akzent mit Vorlagenfarben
        self.setObjectName("updateBanner")
        self.setStyleSheet("""
            #updateBanner {
                background-color: #2C2C2E;
                border: 1px solid #48484A;
                border-radius: 6px;
            }
            QLabel {
                background: transparent;
                border: none;
            }
        """)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 8, 10, 8)
        layout.setSpacing(10)

        # Icon / Emoji
        icon_label = QLabel("✨")
        icon_label.setStyleSheet("font-size: 16px;")
        icon_label.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        layout.addWidget(icon_label, alignment=Qt.AlignmentFlag.AlignVCenter)

        # Textbereich (Titel + Release-Notes Vorschau + Update-Status)
        text_layout = QVBoxLayout()
        text_layout.setSpacing(2)

        self.title_label = QLabel()
        self.title_label.setStyleSheet("color: #F2F2F7; font-weight: bold; font-size: 12px;")
        self.title_label.setWordWrap(True)
        text_layout.addWidget(self.title_label)

        self.notes_label = QLabel()
        self.notes_label.setStyleSheet("color: #AEAEB2; font-size: 11px;")
        self.notes_label.setWordWrap(True)
        text_layout.addWidget(self.notes_label)

        # Ladehinweis während des In-Place Updates auf macOS (unter den Release Notes, mit Zeilenumbruch)
        self.updating_label = QLabel()
        self.updating_label.setStyleSheet("color: #00FF8B; font-size: 11px; font-weight: bold; padding-top: 2px;")
        self.updating_label.setWordWrap(True)
        self.updating_label.hide()
        text_layout.addWidget(self.updating_label)

        layout.addLayout(text_layout, stretch=1)

        # "⚡ Jetzt aktualisieren" Button (Rune Icon: zap)
        self.download_btn = QPushButton()
        self.download_btn.setIcon(get_rune_icon("zap", normal_color="#1C1C1E", active_color="#1C1C1E", size=14))
        self.download_btn.setIconSize(QSize(14, 14))
        self.download_btn.setFixedHeight(28)
        self.download_btn.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.download_btn.setStyleSheet("""
            QPushButton {
                background-color: #00FF8B;
                color: #1C1C1E;
                font-size: 11px;
                font-weight: bold;
                border-radius: 4px;
                padding: 4px 12px;
                border: none;
            }
            QPushButton:hover {
                background-color: #33FFAA;
            }
        """)
        self.download_btn.clicked.connect(self._on_update_clicked)
        layout.addWidget(self.download_btn, alignment=Qt.AlignmentFlag.AlignVCenter)

        # Dismiss / Schließen Button (Rune Icon: close)
        self.dismiss_btn = QPushButton()
        self.dismiss_btn.setIcon(get_rune_icon("close", normal_color="#AEAEB2", active_color="#F2F2F7", size=14))
        self.dismiss_btn.setIconSize(QSize(14, 14))
        self.dismiss_btn.setFixedSize(24, 24)
        self.dismiss_btn.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.dismiss_btn.setStyleSheet("""
            QPushButton {
                background: transparent;
                border: none;
                border-radius: 12px;
            }
            QPushButton:hover {
                background-color: #48484A;
            }
        """)
        self.dismiss_btn.clicked.connect(self.hide)
        layout.addWidget(self.dismiss_btn, alignment=Qt.AlignmentFlag.AlignVCenter)

    def set_update_info(self, info: dict):
        """
        Aktualisiert den Banner-Inhalt und blendet das Banner ein, falls has_update True ist.
        """
        self.update_info = info
        self.is_updating = False
        self.updating_label.hide()
        self.download_btn.show()

        if not info or not info.get("has_update"):
            self.hide()
            return

        self.download_url = info.get("download_url") or info.get("downloadUrl") or self.download_url
        self.mac_install_cmd = info.get("mac_install_cmd") or info.get("macInstallCmd") or self.mac_install_cmd
        self.linux_install_cmd = info.get("linux_install_cmd") or info.get("linuxInstallCmd") or self.linux_install_cmd
        self.update_texts()
        self.show()

    def update_texts(self):
        """
        Aktualisiert die Sprachtexte und Pflicht-Tooltips des Banners.
        """
        if not self.update_info:
            return

        latest = self.update_info.get("latest_version") or self.update_info.get("latestVersion") or ""
        current = self.update_info.get("current_version") or self.update_info.get("currentVersion") or ""
        self.title_label.setText(tr("update_available_title", latest, current))

        notes = self.update_info.get("release_notes") or self.update_info.get("releaseNotes") or ""
        first_line = notes.strip().split("\n")[0] if notes else ""
        if first_line:
            self.notes_label.setText(first_line)
            self.notes_label.setToolTip(notes.strip())  # Pflicht-Tooltip für vollständige Release Notes
            self.notes_label.show()
        else:
            self.notes_label.setToolTip("")
            self.notes_label.hide()

        self.updating_label.setText(tr("update_running"))
        self.download_btn.setText(tr("update_btn"))

        if sys.platform == "darwin" or sys.platform.startswith("linux"):
            self.download_btn.setToolTip(tr("update_btn_tooltip_mac"))
        else:
            self.download_btn.setToolTip(tr("update_btn_tooltip_win"))

        self.dismiss_btn.setToolTip(tr("update_dismiss"))

    def _handle_blocked_update(self):
        self.is_updating = False
        self.updating_label.hide()
        self.download_btn.show()
        QMessageBox.warning(
            self,
            tr("update_blocked_title"),
            tr("update_blocked_msg", DEFAULT_DOWNLOAD_URL),
        )
        if sys.platform.startswith("linux"):
            open_external_url(DEFAULT_DOWNLOAD_URL)
        else:
            QDesktopServices.openUrl(QUrl(DEFAULT_DOWNLOAD_URL))

    def _on_update_clicked(self):
        """
        Plattform-differenzierte Aktion gemäß tim-update:
        - macOS & Linux: Startet das Terminal-Update entkoppelt (mit Sicherheitsprüfung).
        - Windows: Öffnet die offizielle Download-URL auf ggfplanet.de im Standardbrowser.
        """
        safe_url = sanitize_download_url(self.download_url)
        if sys.platform == "darwin":
            self.is_updating = True
            self.download_btn.hide()
            self.updating_label.setText(tr("update_running"))
            self.updating_label.show()
            if not execute_terminal_update(self.mac_install_cmd, safe_url):
                self._handle_blocked_update()
        elif sys.platform.startswith("linux"):
            self.is_updating = True
            self.download_btn.hide()
            self.updating_label.setText(tr("update_running"))
            self.updating_label.show()
            if not execute_terminal_update(self.linux_install_cmd, safe_url):
                self._handle_blocked_update()
        else:
            QDesktopServices.openUrl(QUrl(safe_url))
