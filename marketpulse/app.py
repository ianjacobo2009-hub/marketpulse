"""Market Pulse desktop app (PySide6 / Qt)."""
from __future__ import annotations

import os
import sys
import webbrowser
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QObject, QPointF, QRectF, QSize, Qt, QThread, QTimer, QUrl, Signal
from PySide6.QtGui import (QAction, QColor, QFont, QFontDatabase, QGuiApplication, QIcon, QLinearGradient, QPainter,
                           QPainterPath, QPen, QPixmap)
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFrame,
                               QGridLayout, QHBoxLayout, QLabel, QLineEdit, QMainWindow, QMessageBox, QPushButton,
                               QScrollArea, QSizePolicy, QVBoxLayout, QWidget)

from . import __version__, cloud
from .engine import Pulse, get_pulse
from .report import markdown, price
from .summary import ai_summary, get_key, local_summary, set_key

ASSETS = (Path(getattr(sys, "_MEIPASS", "")) / "assets") if getattr(sys, "frozen", False) \
    else Path(__file__).resolve().parent.parent / "assets"

# Palette (matches the icon): warm paper, deep teal, a gold highlight, and green/red only for prices.
PAPER, CARD, LINE, INK, MUTED = "#f5f1e8", "#fffdf9", "#e6e0d3", "#14201e", "#67706d"
ACCENT, ACCENT_DARK, GOLD = "#145a50", "#0b2f2a", "#c9962f"
UP, DOWN, AMBER = "#127a55", "#b3261e", "#b7791f"
UP_ON_DARK, DOWN_ON_DARK, CREAM = "#8fe0b5", "#f4a097", "#f4ecd8"
MAX_WIDTH = 1240          # the dashboard stays in a readable column on wide or full screens
SANS, MONO, SERIF = "IBM Plex Sans", "IBM Plex Mono", "Instrument Serif"


def qss(scale: float = 1.0) -> str:
    z = lambda px: f"{round(px * scale)}px"
    return f"""
* {{ font-family: '{SANS}', 'Segoe UI', Arial, sans-serif; color: {INK}; font-size: {z(14)}; }}
QMainWindow, QWidget#root, QScrollArea, QWidget#scroll {{ background: {PAPER}; border: none; }}
QFrame#card {{ background: {CARD}; border: 1px solid {LINE}; border-radius: 12px; }}
QLabel#muted {{ color: {MUTED}; font-size: {z(12)}; }}
QLabel#eyebrow {{ color: {ACCENT}; font-family: '{MONO}'; font-size: {z(11)}; letter-spacing: 1.5px; }}
QLabel#display {{ font-family: '{SERIF}'; font-size: {z(40)}; }}
QLabel#h2 {{ font-size: {z(15)}; font-weight: 600; }}
QLabel#num {{ font-family: '{MONO}'; font-weight: 500; }}
QLabel#body {{ font-size: {z(15)}; line-height: 160%; }}
QPushButton {{ background: transparent; border: 1px solid {LINE}; border-radius: 6px; padding: 6px 12px; }}
QPushButton:hover {{ border-color: {INK}; }}
QPushButton:checked {{ background: {ACCENT}; color: {CREAM}; border-color: {ACCENT}; }}
QPushButton#primary {{ background: {ACCENT}; color: {CREAM}; border: none; font-weight: 600; padding: 12px 22px;
                       font-size: {z(15)}; border-radius: 6px; }}
QPushButton#primary:hover {{ background: {ACCENT_DARK}; }}
QFrame#mood {{ border: none; border-radius: 12px;
               background: qlineargradient(x1:0, y1:0, x2:0.4, y2:1, stop:0 {ACCENT}, stop:1 {ACCENT_DARK}); }}
QFrame#mood QLabel {{ color: {CREAM}; background: transparent; }}
QPushButton#primary:disabled {{ background: {MUTED}; }}
QPushButton#light {{ background: {PAPER}; color: {INK}; border: none; font-weight: 600; padding: 12px 22px;
                     font-size: {z(15)}; border-radius: 6px; }}
QPushButton#light:hover {{ background: white; }}
QPushButton#light:disabled {{ background: #cfcac0; }}
QLineEdit, QComboBox {{ border: 1px solid {LINE}; border-radius: 6px; padding: 7px; background: white; }}
QMenuBar {{ background: {PAPER}; }}
QScrollBar:vertical {{ background: transparent; width: 10px; }}
QScrollBar::handle:vertical {{ background: {LINE}; border-radius: 5px; min-height: 40px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
"""


T = {
    "en": {"title": "The market, in one screen.", "sub": "Twenty live markets, a fear and greed score, seven signals "
           "and the morning's news, summed up in plain words.",
           "go": "Get today's market pulse", "loading": "Reading 20 markets and a year of history…", "refresh": "Refresh",
           "present": "Present", "settings": "Settings", "account": "Sign in", "gainers": "up", "losers": "down",
           "unchanged": "flat", "avg": "Average move", "markets": "MARKETS", "signals": "SIGNALS",
           "summary": "SUMMARY", "mood": "MARKET MOOD", "news": "NEWS", "copy": "Copy report", "export": "Export…",
           "asof": "Stock prices as of the close on", "assets": "assets", "w1": "1w", "m1": "1m",
           "by_claude": "Written by Claude from today's data.", "by_local": "Built from today's numbers. Add a Claude "
           "key in Settings for a written analysis.", "bullish": "Bullish", "bearish": "Bearish", "neutral": "Neutral",
           "why": "Score parts", "credit": "Photo: NYSE trading floor, Ryan Lawler (public domain)",
           "disclaimer": "Data from Yahoo Finance. Statistical signals, not financial advice."},
    "es": {"title": "El mercado, en una pantalla.", "sub": "Veinte mercados en vivo, un puntaje de miedo y codicia, "
           "siete señales y las noticias de la mañana, resumidos en palabras simples.",
           "go": "Ver el pulso del mercado", "loading": "Leyendo 20 mercados y un año de historia…", "refresh": "Actualizar",
           "present": "Presentar", "settings": "Ajustes", "account": "Iniciar sesión", "gainers": "suben",
           "losers": "bajan", "unchanged": "sin cambio", "avg": "Movimiento promedio", "markets": "MERCADOS",
           "signals": "SEÑALES", "summary": "RESUMEN", "mood": "ÁNIMO DEL MERCADO", "news": "NOTICIAS",
           "copy": "Copiar informe", "export": "Exportar…", "asof": "Precios de acciones al cierre del",
           "assets": "activos", "w1": "1s", "m1": "1m", "by_claude": "Escrito por Claude con los datos de hoy.",
           "by_local": "Hecho con los números de hoy. Agrega una clave de Claude en Ajustes para un análisis escrito.",
           "bullish": "Alcista", "bearish": "Bajista", "neutral": "Neutral", "why": "Partes del puntaje",
           "credit": "Foto: piso de la NYSE, Ryan Lawler (dominio público)",
           "disclaimer": "Datos de Yahoo Finance. Señales estadísticas, no asesoría financiera."},
}
LABELS_ES = {"Extreme fear": "Miedo extremo", "Fear": "Miedo", "Neutral": "Neutral", "Greed": "Codicia",
             "Extreme greed": "Codicia extrema", "NET BULLISH": "BALANCE ALCISTA", "NET BEARISH": "BALANCE BAJISTA",
             "MIXED": "MIXTO", "Risk appetite": "Apetito de riesgo", "Dispersion": "Dispersión", "Volatility": "Volatilidad",
             "Unusual moves": "Movimientos inusuales", "Tech leadership": "Liderazgo tecnológico", "Crypto": "Cripto",
             "Trend": "Tendencia", "Breadth": "Amplitud", "S&P 500 move vs normal": "S&P 500 vs un día normal",
             "Trend (vs 50-day average)": "Tendencia (vs promedio de 50 días)",
             "Fear gauge (VIX, inverted)": "Miedo (VIX, invertido)"}
DAYS_ES = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MONTHS_ES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
             "noviembre", "diciembre"]
GROUP = {"index": "Index", "crypto": "Crypto", "tech": "Tech", "financials": "Financials", "energy": "Energy",
         "consumer": "Consumer", "defensive": "Defensive"}


def long_date(d: datetime, lang: str) -> str:
    # Built by hand: "%-d" isn't supported on Windows, and Spanish month names shouldn't depend on the OS locale.
    if lang == "es":
        return f"{DAYS_ES[d.weekday()].capitalize()} {d.day} de {MONTHS_ES[d.month - 1]} de {d.year}"
    return f"{d:%A}, {d:%B} {d.day}, {d.year}"


def load_fonts() -> None:
    for f in sorted((ASSETS / "fonts").glob("*.ttf")):
        QFontDatabase.addApplicationFont(str(f))


class Worker(QObject):
    done = Signal(object)
    failed = Signal(str)

    def __init__(self, fn, *a):
        super().__init__(); self.fn, self.a = fn, a

    def run(self):
        try:
            self.done.emit(self.fn(*self.a))
        except Exception as e:
            self.failed.emit(str(e))


# ------------------------------------------------------------------ images from the web
class Images(QObject):
    """Downloads images once (news photos, the account avatar) and hands them to labels when they arrive."""
    def __init__(self, parent):
        super().__init__(parent)
        self.net = QNetworkAccessManager(self)
        self.cache: dict[str, QPixmap] = {}
        self.waiting: dict[str, list] = {}

    def into(self, label: "Photo", url: str):
        if not url:
            return
        if url in self.cache:
            label.set_pixmap(self.cache[url]); return
        self.waiting.setdefault(url, []).append(label)
        if len(self.waiting[url]) == 1:
            req = QNetworkRequest(QUrl(url))
            req.setAttribute(QNetworkRequest.RedirectPolicyAttribute, QNetworkRequest.NoLessSafeRedirectPolicy)
            req.setTransferTimeout(15000)
            r = self.net.get(req)
            r.finished.connect(lambda r=r, u=url: self._done(r, u))

    def _done(self, reply: QNetworkReply, url: str):
        pm = QPixmap()
        if reply.error() == QNetworkReply.NoError:
            pm.loadFromData(reply.readAll())
        reply.deleteLater()
        if not pm.isNull():
            self.cache[url] = pm
        for lab in self.waiting.pop(url, []):
            try:
                if not pm.isNull():
                    lab.set_pixmap(pm)
            except RuntimeError:        # the label was destroyed by a re-render
                pass


class Photo(QWidget):
    """Fills its box with an image (cropped, rounded corners); shows a soft placeholder until it loads."""
    def __init__(self, w, h, radius=8, circle=False):
        super().__init__(); self.setFixedSize(w, h); self.pm: QPixmap | None = None
        self.radius, self.circle = radius, circle

    def set_pixmap(self, pm: QPixmap):
        self.pm = pm; self.update()

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing); p.setRenderHint(QPainter.SmoothPixmapTransform)
        path = QPainterPath(); r = QRectF(self.rect())
        if self.circle:
            path.addEllipse(r)
        else:
            path.addRoundedRect(r, self.radius, self.radius)
        p.setClipPath(path)
        if not self.pm:
            p.fillRect(r, QColor("#ece8df")); return
        s = self.pm.scaled(self.size(), Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
        p.drawPixmap(int((self.width() - s.width()) / 2), int((self.height() - s.height()) / 2), s)


class Hero(QWidget):
    """Home screen: full-width photo with a dark gradient and the headline on top."""
    def __init__(self, image: Path):
        super().__init__(); self.pm = QPixmap(str(image)) if image.exists() else QPixmap()
        self.setMinimumHeight(520)

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.SmoothPixmapTransform); p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()); path = QPainterPath(); path.addRoundedRect(r, 12, 12); p.setClipPath(path)
        p.fillRect(r, QColor("#1b1f24"))
        if not self.pm.isNull():
            s = self.pm.scaled(self.size(), Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
            p.drawPixmap(int((self.width() - s.width()) / 2), int((self.height() - s.height()) / 2), s)
        g = QLinearGradient(r.topLeft(), r.bottomLeft())
        g.setColorAt(0, QColor(17, 20, 24, 90)); g.setColorAt(0.55, QColor(17, 20, 24, 170)); g.setColorAt(1, QColor(17, 20, 24, 235))
        p.fillRect(r, g)


# ------------------------------------------------------------------ painted widgets
class Gauge(QWidget):
    """Thin fear-to-greed line with a marker."""
    def __init__(self, value):
        super().__init__(); self.value = value; self.setFixedHeight(22)

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(2, 9, self.width() - 4, 4)
        g = QLinearGradient(r.topLeft(), r.topRight())
        g.setColorAt(0, QColor(DOWN_ON_DARK)); g.setColorAt(0.5, QColor("#5f8a80")); g.setColorAt(1, QColor(UP_ON_DARK))
        path = QPainterPath(); path.addRoundedRect(r, 2, 2); p.fillPath(path, g)
        x = r.left() + r.width() * self.value / 100
        p.setPen(Qt.NoPen); p.setBrush(QColor(GOLD)); p.drawEllipse(QPointF(x, 11), 7, 7)
        p.setBrush(QColor(ACCENT_DARK)); p.drawEllipse(QPointF(x, 11), 2.5, 2.5)


class Spark(QWidget):
    def __init__(self, data, up):
        super().__init__(); self.data, self.up = data, up; self.setFixedHeight(40)

    def paintEvent(self, _):
        if len(self.data) < 2:
            return
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing)
        lo, hi = min(self.data), max(self.data); span = (hi - lo) or 1
        w, h = self.width() - 2, self.height() - 4
        pts = [QPointF(1 + w * i / (len(self.data) - 1), 2 + h * (1 - (v - lo) / span)) for i, v in enumerate(self.data)]
        line = QPainterPath(pts[0])
        for q in pts[1:]:
            line.lineTo(q)
        col = QColor(UP if self.up else DOWN)
        fill = QPainterPath(line); fill.lineTo(pts[-1].x(), self.height()); fill.lineTo(pts[0].x(), self.height())
        g = QLinearGradient(0, 0, 0, self.height()); c1 = QColor(col); c1.setAlpha(40); c2 = QColor(col); c2.setAlpha(0)
        g.setColorAt(0, c1); g.setColorAt(1, c2); p.fillPath(fill, g)
        p.setPen(QPen(col, 1.5)); p.drawPath(line)


def card():
    return QFrame(objectName="card")


def eyebrow(text):
    """Small mono section label with a hairline rule after it."""
    row = QHBoxLayout(); row.setSpacing(12)
    row.addWidget(QLabel(text, objectName="eyebrow"))
    rule = QFrame(); rule.setFixedHeight(1); rule.setStyleSheet(f"background: {LINE};")
    rule.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed); row.addWidget(rule, 1)
    return row


def pill(text, color):
    lab = QLabel(text.upper())
    lab.setStyleSheet(f"color: {color}; border: 1px solid {color}; border-radius: 4px; padding: 1px 6px; "
                      f"font-family: '{MONO}'; font-size: 10px; letter-spacing: 1px;")
    return lab


# ------------------------------------------------------------------ dialogs
class SettingsDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Settings"); self.setMinimumWidth(480)
        v = QVBoxLayout(self); v.setSpacing(10); v.setContentsMargins(22, 20, 22, 18)
        v.addWidget(QLabel("Claude API key (optional)", objectName="h2"))
        info = QLabel("With a key, Claude writes the daily summary. Without one, Market Pulse builds it from the "
                      "numbers. The key stays in your system keychain, never in a file.", objectName="muted")
        info.setWordWrap(True); v.addWidget(info)
        self.key = QLineEdit(); self.key.setEchoMode(QLineEdit.Password)
        self.key.setPlaceholderText("sk-ant-…  (saved)" if get_key() else "sk-ant-…")
        v.addWidget(self.key)
        row = QHBoxLayout()
        clear = QPushButton("Remove saved key"); clear.clicked.connect(self.remove); row.addWidget(clear); row.addStretch()
        v.addLayout(row)
        b = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        b.accepted.connect(self.save); b.rejected.connect(self.reject); v.addWidget(b)

    def save(self):
        if self.key.text().strip():
            set_key(self.key.text())
        self.accept()

    def remove(self):
        set_key(None); self.key.setPlaceholderText("sk-ant-…"); QMessageBox.information(self, "Settings", "Key removed.")


class AccountDialog(QDialog):
    """Sign in with Google, and choose whether to get the daily report by email."""
    def __init__(self, win: "MainWindow"):
        super().__init__(win); self.win = win
        self.setWindowTitle("Account"); self.setMinimumWidth(460)
        self.v = QVBoxLayout(self); self.v.setSpacing(12); self.v.setContentsMargins(24, 22, 24, 20)
        self.build()

    def clear(self):
        while self.v.count():
            it = self.v.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
            elif it.layout():
                QWidget().setLayout(it.layout())

    def build(self):
        self.clear(); s = self.win.session; es = self.win.lang == "es"
        title = QLabel("Market Pulse", objectName="display"); title.setStyleSheet(f"font-family: '{SERIF}'; font-size: 30px;")
        self.v.addWidget(title)
        if not cloud.configured():
            m = QLabel("Accounts aren't set up in this build yet.", objectName="muted"); self.v.addWidget(m)
        elif not s:
            m = QLabel("Crea una cuenta con Google para recibir el informe diario por correo." if es else
                       "Create an account with Google to get the daily report by email.")
            m.setWordWrap(True); self.v.addWidget(m)
            self.btn = QPushButton("Continuar con Google" if es else "Continue with Google", objectName="primary")
            self.btn.clicked.connect(self.sign_in); self.v.addWidget(self.btn)
            fine = QLabel("Solo guardamos tu nombre, correo y foto de Google, y tu preferencia de correo." if es else
                          "We keep only your Google name, email and photo, and your email preference.", objectName="muted")
            fine.setWordWrap(True); self.v.addWidget(fine)
        else:
            row = QHBoxLayout(); av = Photo(48, 48, circle=True); self.win.images.into(av, s.avatar); row.addWidget(av)
            col = QVBoxLayout(); col.addWidget(QLabel(s.name, objectName="h2")); col.addWidget(QLabel(s.email, objectName="muted"))
            row.addLayout(col, 1); self.v.addLayout(row)
            self.daily = QCheckBox("Enviarme el informe cada mañana de lunes a viernes" if es else
                                   "Email me the report every weekday morning")
            self.lang = QComboBox(); self.lang.addItem("English", "en"); self.lang.addItem("Español", "es")
            note = QLabel("Llega hacia las 7:30 a. m. (hora de Bogotá)." if es else "Arrives around 7:30 a.m. Bogotá time.",
                          objectName="muted")
            self.v.addWidget(self.daily)
            lr = QHBoxLayout(); lr.addWidget(QLabel("Idioma del correo" if es else "Email language")); lr.addWidget(self.lang)
            lr.addStretch(); self.v.addLayout(lr); self.v.addWidget(note)
            self.status = QLabel("", objectName="muted"); self.v.addWidget(self.status)
            br = QHBoxLayout()
            out = QPushButton("Cerrar sesión" if es else "Sign out"); out.clicked.connect(self.sign_out)
            self.save_btn = QPushButton("Guardar" if es else "Save", objectName="primary"); self.save_btn.clicked.connect(self.save)
            br.addWidget(out); br.addStretch(); br.addWidget(self.save_btn); self.v.addLayout(br)
            self.daily.setEnabled(False); self.save_btn.setEnabled(False)
            self.status.setText("Cargando…" if es else "Loading…")
            self.win._run(cloud.get_subscription, self.loaded, s, fail=self.failed)

    def sign_in(self):
        self.btn.setEnabled(False)
        self.btn.setText("Termina en tu navegador…" if self.win.lang == "es" else "Finish in your browser…")
        self.win._run(cloud.sign_in_with_google, self.signed_in, fail=self.failed)

    def signed_in(self, s):
        self.win.set_session(s); self.build()

    def loaded(self, sub):
        if not hasattr(self, "daily"):
            return
        self.daily.setChecked(bool(sub.get("daily_email"))); self.lang.setCurrentIndex(1 if sub.get("lang") == "es" else 0)
        self.daily.setEnabled(True); self.save_btn.setEnabled(True); self.status.setText("")

    def save(self):
        self.save_btn.setEnabled(False)
        self.win._run(cloud.set_subscription, self.saved, self.win.session, self.daily.isChecked(),
                      self.lang.currentData(), fail=self.failed)

    def saved(self, _):
        es = self.win.lang == "es"
        self.status.setText(("Listo. " if es else "Saved. ") + (
            ("Recibirás el informe cada mañana." if es else "You'll get the report every weekday morning.")
            if self.daily.isChecked() else ("No recibirás correos." if es else "You won't get emails.")))
        self.save_btn.setEnabled(True)

    def failed(self, msg):
        QMessageBox.warning(self, "Account", msg)
        if self.win.session is None:
            self.build()
        elif hasattr(self, "save_btn"):
            self.save_btn.setEnabled(True); self.daily.setEnabled(True); self.status.setText("")

    def sign_out(self):
        cloud.sign_out(self.win.session); self.win.set_session(None); self.build()


# ------------------------------------------------------------------ main window
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Market Pulse")
        self.resize(1320, 920); self.setMinimumSize(1000, 700)
        self.lang = "en"
        self.pulse: Pulse | None = None
        self.summary_text, self.summary_src = "", "local"
        self.session = None
        self.images = Images(self)
        self._threads = []

        root = QWidget(objectName="root"); self.setCentralWidget(root)
        self.outer = QVBoxLayout(root); self.outer.setContentsMargins(40, 22, 40, 16); self.outer.setSpacing(18)
        self.outer.addLayout(self._header())
        self.body = QScrollArea(); self.body.setWidgetResizable(True); self.body.setFrameShape(QFrame.NoFrame)
        self.outer.addWidget(self.body, 1)
        self._menu()
        self.show_home()
        if cloud.configured():
            self._run(cloud.restore, self.set_session, fail=lambda _m: None)

    # ---------- chrome
    def _header(self):
        h = QHBoxLayout(); h.setSpacing(10)
        logo = QLabel()
        if (ASSETS / "icon.png").exists():
            logo.setPixmap(QPixmap(str(ASSETS / "icon.png")).scaled(34, 34, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        h.addWidget(logo)
        name = QLabel("Market Pulse"); name.setStyleSheet(f"font-family: '{SERIF}'; font-size: 28px;")
        by = QLabel("BY BLUE PEAK", objectName="eyebrow")
        h.addWidget(name); h.addSpacing(6); h.addWidget(by, 0, Qt.AlignBottom); h.addStretch()
        self.btn_refresh = QPushButton(); self.btn_refresh.clicked.connect(self.load); self.btn_refresh.hide()
        self.btn_present = QPushButton(); self.btn_present.setCheckable(True); self.btn_present.toggled.connect(self.present)
        self.btn_settings = QPushButton(); self.btn_settings.clicked.connect(self.open_settings)
        self.btn_account = QPushButton(); self.btn_account.clicked.connect(self.open_account)
        self.btn_es = QPushButton("ES"); self.btn_en = QPushButton("EN")
        for b, l in ((self.btn_en, "en"), (self.btn_es, "es")):
            b.setCheckable(True); b.setFixedWidth(42); b.clicked.connect(lambda _=False, l=l: self.set_lang(l))
        self.btn_en.setChecked(True)
        for w in (self.btn_refresh, self.btn_present, self.btn_settings, self.btn_en, self.btn_es, self.btn_account):
            h.addWidget(w)
        self._retext()
        return h

    def _menu(self):
        m = self.menuBar().addMenu("File")
        a = QAction("Export report…", self); a.setShortcut("Ctrl+E"); a.triggered.connect(self.export); m.addAction(a)
        a = QAction("Refresh", self); a.setShortcut("Ctrl+R"); a.triggered.connect(self.load); m.addAction(a)
        h = self.menuBar().addMenu("Help")
        a = QAction("About Market Pulse", self); a.triggered.connect(self.about); h.addAction(a)

    def t(self, k):
        return T[self.lang][k]

    def tr(self, s):
        return LABELS_ES.get(s, s) if self.lang == "es" else s

    def _retext(self):
        self.btn_refresh.setText(self.t("refresh")); self.btn_present.setText(self.t("present"))
        self.btn_settings.setText(self.t("settings"))
        self.btn_account.setText(self.session.name.split(" ")[0] if self.session else self.t("account"))

    def set_session(self, s):
        self.session = s; self._retext()

    def set_lang(self, l):
        self.lang = l; self.btn_es.setChecked(l == "es"); self.btn_en.setChecked(l == "en"); self._retext()
        if self.pulse:
            self.summary_text, self.summary_src = local_summary(self.pulse, l), "local"
            self.render(self.pulse)
            if get_key():
                self.start_summary()
        else:
            self.show_home()

    # ---------- home
    def show_home(self):
        w = QWidget(objectName="scroll"); v = QVBoxLayout(w); v.setContentsMargins(0, 0, 0, 0)
        hero = Hero(ASSETS / "hero.jpg"); hv = QVBoxLayout(hero); hv.setContentsMargins(56, 40, 56, 28); hv.addStretch()
        eb = QLabel("MARKET PULSE · " + datetime.now().strftime("%Y-%m-%d"), objectName="eyebrow")
        eb.setStyleSheet("color: #d9d4c8;")
        t = QLabel(self.t("title")); t.setStyleSheet(f"font-family: '{SERIF}'; font-size: 64px; color: {PAPER};")
        s = QLabel(self.t("sub")); s.setWordWrap(True); s.setMaximumWidth(620)
        s.setStyleSheet("font-size: 17px; color: #e8e4da; line-height: 150%;")
        self.go = QPushButton(self.t("go"), objectName="light"); self.go.clicked.connect(self.load); self.go.setFixedWidth(320)
        credit = QLabel(self.t("credit")); credit.setStyleSheet("color: #a8a397; font-size: 11px;")
        for x in (eb, t, s):
            hv.addWidget(x)
        hv.addSpacing(22); hv.addWidget(self.go); hv.addSpacing(28); hv.addWidget(credit, 0, Qt.AlignRight)
        v.addWidget(hero, 1)
        d = QLabel(self.t("disclaimer"), objectName="muted"); d.setAlignment(Qt.AlignCenter); v.addWidget(d)
        self.body.setWidget(w)

    def load(self):
        if getattr(self, "go", None) is not None:
            try:
                self.go.setEnabled(False); self.go.setText(self.t("loading"))
            except RuntimeError:
                pass
        self.btn_refresh.setEnabled(False)
        self._run(get_pulse, self.on_pulse)

    def _run(self, fn, ok, *a, fail=None):
        th = QThread(self); w = Worker(fn, *a); w.moveToThread(th)
        th.started.connect(w.run); w.done.connect(ok); w.failed.connect(fail or self.on_fail)
        w.done.connect(th.quit); w.failed.connect(th.quit)
        self._threads = [(x, y) for x, y in self._threads if not x.isFinished()]
        self._threads.append((th, w)); th.start()

    def on_fail(self, msg):
        self.btn_refresh.setEnabled(True)
        QMessageBox.warning(self, "Market Pulse", msg)
        if not self.pulse:
            self.show_home()

    def on_pulse(self, p: Pulse):
        self.pulse = p; self.go = None
        self.btn_refresh.show(); self.btn_refresh.setEnabled(True)
        self.summary_text, self.summary_src = local_summary(p, self.lang), "local"
        self.render(p)
        if get_key():
            self.start_summary()

    def start_summary(self):
        lang = self.lang
        self._run(lambda: (lang, *ai_summary(self.pulse, lang)), self.on_summary)

    def on_summary(self, res):
        lang, text, src = res
        if lang != self.lang:          # the language changed while Claude was writing; that answer is stale
            return
        self.summary_text, self.summary_src = text, src
        try:
            self.summary_label.setText(text)
            self.summary_src_label.setText(self.t("by_claude") if src == "claude" else self.t("by_local"))
        except RuntimeError:
            pass

    # ---------- dashboard
    def render(self, p: Pulse):
        w = QWidget(objectName="scroll"); wrap = QHBoxLayout(w); wrap.setContentsMargins(8, 8, 20, 24)
        col = QWidget(objectName="scroll"); col.setMaximumWidth(MAX_WIDTH)
        wrap.addStretch(); wrap.addWidget(col, 100); wrap.addStretch()
        v = QVBoxLayout(col); v.setSpacing(22); v.setContentsMargins(0, 0, 0, 0)
        v.addWidget(QLabel(long_date(p.asof, self.lang), objectName="display"))
        v.addWidget(QLabel(f"{self.t('asof')} {p.asof:%Y-%m-%d} · {len(p.quotes)} {self.t('assets')}", objectName="muted"))
        v.addSpacing(4)

        top = QHBoxLayout(); top.setSpacing(22)
        sc = QFrame(objectName="mood"); sv = QVBoxLayout(sc); sv.setContentsMargins(30, 26, 30, 26); sv.setSpacing(10)
        mood_eb = QLabel(self.t("mood"), objectName="eyebrow"); mood_eb.setStyleSheet(f"color: {GOLD};")
        sv.addWidget(mood_eb)
        col = DOWN_ON_DARK if p.sentiment < 40 else UP_ON_DARK if p.sentiment > 60 else CREAM
        n = QLabel(f"{p.sentiment}<span style='font-size:18px;color:#a9c4bd'> /100</span>")
        n.setStyleSheet(f"font-family: '{MONO}'; font-size: 52px; color: {col};")
        sv.addWidget(n); sv.addWidget(QLabel(self.tr(p.sentiment_label), objectName="h2")); sv.addWidget(Gauge(p.sentiment))
        br = QLabel(f"<span style='color:{UP_ON_DARK}'>▲ {p.gainers} {self.t('gainers')}</span> &nbsp; "
                    f"<span style='color:{DOWN_ON_DARK}'>▼ {p.losers} {self.t('losers')}</span> &nbsp; "
                    f"<span style='color:#a9c4bd'>{p.unchanged} {self.t('unchanged')} · {self.t('avg')} {p.avg_change:+.2%}</span>")
        sv.addWidget(br)
        parts = QLabel(self.t("why") + ": " + " · ".join(f"{self.tr(k)} {val:.0f}" for k, val in p.sentiment_parts.items()))
        parts.setWordWrap(True); parts.setStyleSheet("color: #a9c4bd; font-size: 12px;"); sv.addWidget(parts); sv.addStretch()
        top.addWidget(sc, 2)

        su = card(); suv = QVBoxLayout(su); suv.setContentsMargins(30, 26, 30, 26); suv.setSpacing(12)
        suv.addWidget(QLabel(self.t("summary"), objectName="eyebrow"))
        self.summary_label = QLabel(self.summary_text, objectName="body"); self.summary_label.setWordWrap(True)
        self.summary_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.summary_src_label = QLabel(self.t("by_claude") if self.summary_src == "claude" else self.t("by_local"),
                                        objectName="muted")
        self.summary_src_label.setWordWrap(True)
        suv.addWidget(self.summary_label); suv.addStretch(); suv.addWidget(self.summary_src_label)
        bt = QHBoxLayout(); c = QPushButton(self.t("copy")); c.clicked.connect(self.copy)
        e = QPushButton(self.t("export")); e.clicked.connect(self.export); bt.addWidget(c); bt.addWidget(e); bt.addStretch()
        suv.addLayout(bt)
        top.addWidget(su, 3)
        v.addLayout(top)

        v.addSpacing(10); v.addLayout(eyebrow(self.t("markets")))
        idx = [q for q in p.quotes if q.group == "index"]
        rest = sorted([q for q in p.quotes if q.group != "index"], key=lambda q: -abs(q.change))
        ir = QHBoxLayout(); ir.setSpacing(18)
        for q in idx:
            ir.addWidget(self._tile(q, True))
        v.addLayout(ir)
        grid = QGridLayout(); grid.setHorizontalSpacing(18); grid.setVerticalSpacing(18)
        for i, q in enumerate(rest):
            grid.addWidget(self._tile(q, False), i // 3, i % 3)
        v.addLayout(grid)

        v.addSpacing(10)
        head = eyebrow(self.t("signals"))
        net_col = UP if p.net == "NET BULLISH" else DOWN if p.net == "NET BEARISH" else MUTED
        head.addWidget(pill(self.tr(p.net), net_col)); v.addLayout(head)
        sg = QGridLayout(); sg.setHorizontalSpacing(18); sg.setVerticalSpacing(18)
        for i, s in enumerate(p.signals):
            f = card(); fv = QVBoxLayout(f); fv.setContentsMargins(24, 20, 24, 20); fv.setSpacing(8)
            row = QHBoxLayout(); row.addWidget(QLabel(self.tr(s.title), objectName="h2")); row.addStretch()
            row.addWidget(pill(self.t(s.stance), {"bullish": UP, "bearish": DOWN}.get(s.stance, MUTED))); fv.addLayout(row)
            d = QLabel(s.detail); d.setWordWrap(True); d.setStyleSheet(f"color: {MUTED}; font-size: 13px;"); fv.addWidget(d)
            sg.addWidget(f, i // 2, i % 2)
        v.addLayout(sg)

        if p.news:
            v.addSpacing(10); v.addLayout(eyebrow(self.t("news")))
            v.addWidget(self._story(p.news[0], lead=True))
            ng = QGridLayout(); ng.setHorizontalSpacing(18); ng.setVerticalSpacing(18)
            for i, item in enumerate(p.news[1:7]):
                ng.addWidget(self._story(item), i // 2, i % 2)
            v.addLayout(ng)
        v.addSpacing(6); v.addWidget(QLabel(self.t("disclaimer"), objectName="muted"))
        self.body.setWidget(w)

    def _story(self, item, lead=False):
        f = card(); h = QHBoxLayout(f); h.setContentsMargins(18, 18, 22, 18); h.setSpacing(20)
        ph = Photo(300, 180) if lead else Photo(120, 90)
        self.images.into(ph, item.get("image", "")); h.addWidget(ph, 0, Qt.AlignTop)
        col = QVBoxLayout(); col.setSpacing(6)
        when = item.get("time", "")[11:16]
        col.addWidget(QLabel(f"{item['source'].upper()}{' · ' + when + ' UTC' if when else ''}", objectName="eyebrow"))
        title = QLabel(item["title"]); title.setWordWrap(True)
        title.setStyleSheet(f"font-family: '{SERIF}'; font-size: {30 if lead else 19}px;")
        title.setCursor(Qt.PointingHandCursor)
        url = item["url"]
        if url:
            title.mousePressEvent = lambda _e, u=url: webbrowser.open(u)
            title.setToolTip(url)
        col.addWidget(title)
        if item.get("summary") and lead:
            s = QLabel(item["summary"]); s.setWordWrap(True); s.setStyleSheet(f"color: {MUTED}; font-size: 14px;")
            col.addWidget(s)
        col.addStretch(); h.addLayout(col, 1)
        return f

    def _tile(self, q, big):
        f = card(); v = QVBoxLayout(f); v.setContentsMargins(22, 18, 22, 16); v.setSpacing(6)
        top = QHBoxLayout()
        top.addWidget(QLabel(q.name, objectName="h2")); top.addStretch()
        tk = QLabel(q.ticker.replace("-USD", "")); tk.setToolTip(GROUP[q.group])
        tk.setStyleSheet(f"color: {MUTED}; font-family: '{MONO}'; font-size: 11px; letter-spacing: 1px;")
        top.addWidget(tk); v.addLayout(top)
        pr = QLabel(price(q.price)); pr.setStyleSheet(f"font-family: '{MONO}'; font-size: {26 if big else 21}px;")
        v.addWidget(pr)
        up = q.change >= 0
        ch = QLabel(f"<span style='color:{UP if up else DOWN}'>{'▲' if up else '▼'} {q.change:+.2%}</span>"
                    f"<span style='color:{MUTED}'> · {self.t('w1')} {q.change_5d:+.1%} · {self.t('m1')} {q.change_1m:+.1%}</span>")
        ch.setStyleSheet(f"font-family: '{MONO}'; font-size: 12px;")
        v.addWidget(ch); v.addWidget(Spark(q.spark, q.spark[-1] >= q.spark[0]))
        if abs(q.z) >= 2:
            f.setStyleSheet(f"QFrame#card {{ border: 1.5px solid {UP if up else DOWN}; }}")
            f.setToolTip(f"Unusual move: {q.z:+.1f} standard deviations from a normal day")
        return f

    # ---------- actions
    def report(self):
        return markdown(self.pulse, self.summary_text)

    def copy(self):
        if self.pulse:
            QGuiApplication.clipboard().setText(self.report())

    def export(self):
        if not self.pulse:
            return
        path, _ = QFileDialog.getSaveFileName(self, self.t("export"), str(Path.home() / f"Market Pulse {self.pulse.asof:%Y-%m-%d}.md"),
                                              "Markdown (*.md)")
        if path:
            Path(path).write_text(self.report(), encoding="utf-8")

    def present(self, on):
        if on:
            self.showFullScreen(); QApplication.instance().setStyleSheet(qss(1.1))
        else:
            self.showNormal(); QApplication.instance().setStyleSheet(qss())
        if self.pulse:
            self.render(self.pulse)

    def open_settings(self):
        if SettingsDialog(self).exec() and self.pulse and get_key():
            self.start_summary()

    def open_account(self):
        AccountDialog(self).exec()

    def about(self):
        QMessageBox.about(self, "About Market Pulse",
                          f"<b>Market Pulse {__version__}</b><br>by Blue Peak AI &amp; Finance Solutions.<br><br>"
                          "20 markets, a fear and greed score, 7 quantitative signals and a daily summary.<br>"
                          "Data from Yahoo Finance. Not financial advice.<br><br>"
                          "Fonts: IBM Plex Sans and Mono, Instrument Serif (SIL Open Font License).<br>"
                          "Home photo: NYSE trading floor by Ryan Lawler, public domain (Wikimedia Commons).")


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Market Pulse")
    load_fonts()
    app.setFont(QFont(SANS, 13))
    app.setStyleSheet(qss())
    if (ASSETS / "icon.png").exists():
        app.setWindowIcon(QIcon(str(ASSETS / "icon.png")))
    w = MainWindow(); w.show()
    snap = os.environ.get("MARKETPULSE_SNAPSHOT")       # used to make the README screenshots
    if snap:
        QTimer.singleShot(800, lambda: w.grab().save(f"{snap}-home.png"))

        def shoot():
            if w.pulse is None:
                return QTimer.singleShot(1000, shoot)
            QTimer.singleShot(4000, lambda: (w.body.widget().grab().save(f"{snap}-full.png"),
                                             w.grab().save(f"{snap}-window.png"), app.quit()))
        QTimer.singleShot(1500, w.load); QTimer.singleShot(2500, shoot)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
