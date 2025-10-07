import sys, cv2, numpy as np
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QLabel, QPushButton, QVBoxLayout, QHBoxLayout,
    QWidget, QFileDialog, QComboBox, QMessageBox, QSplitter, QSlider
)
from PyQt5.QtGui import QPixmap, QImage
from PyQt5.QtCore import Qt

# ---------- Utility ----------
def cv_to_pixmap(cv_img):
    rgb_img = cv2.cvtColor(cv_img, cv2.COLOR_BGR2RGB)
    h, w, ch = rgb_img.shape
    bytes_per_line = ch * w
    qimg = QImage(rgb_img.data, w, h, bytes_per_line, QImage.Format_RGB888)
    return QPixmap.fromImage(qimg)

def pencil_gray(cv_img, blur_strength=21):
    gray = cv2.cvtColor(cv_img, cv2.COLOR_BGR2GRAY)
    inv = 255 - gray
    blur = cv2.GaussianBlur(inv, (blur_strength | 1, blur_strength | 1), 0)
    sketch = cv2.divide(gray, 255 - blur, scale=256)
    return cv2.cvtColor(sketch, cv2.COLOR_GRAY2BGR)

def pencil_color(cv_img, strength=0.6):
    _, color_sketch = cv2.pencilSketch(cv_img, sigma_s=int(40 + strength * 120),
                                       sigma_r=0.08, shade_factor=0.05)
    return color_sketch

def painting_style(cv_img, strength=0.5):
    return cv2.stylization(cv_img, sigma_s=int(40 + strength * 120),
                           sigma_r=0.3 + 0.2 * strength)

# ---------- GUI ----------
class PhotoArtApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Pencil Photo Art — Split Preview + Effect Slider")
        self.resize(1200, 700)
        self.cv_img = None
        self.art_img = None
        self.effect_strength = 0.5  # normalized 0–1

        # --- Labels ---
        self.label_before = QLabel("Original")
        self.label_after = QLabel("Processed")
        for lbl in (self.label_before, self.label_after):
            lbl.setAlignment(Qt.AlignCenter)
            lbl.setStyleSheet("background-color: #0f1115; color: #e6e6e6; font-size: 13pt;")

        # --- Controls ---
        self.open_btn = QPushButton("Open Photo")
        self.save_btn = QPushButton("Save As...")
        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["Pencil (Gray)", "Pencil (Color)", "Painting Style"])

        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(0, 100)
        self.slider.setValue(50)
        self.slider.setToolTip("Adjust Effect Strength")
        self.slider_label = QLabel("Effect Strength: 50%")
        self.slider_label.setAlignment(Qt.AlignCenter)
        self.slider_label.setStyleSheet("color: #e6e6e6;")

        # --- Splitter ---
        self.splitter = QSplitter(Qt.Horizontal)
        self.splitter.addWidget(self.label_before)
        self.splitter.addWidget(self.label_after)
        self.splitter.setSizes([600, 600])

        # --- Layouts ---
        btn_layout = QHBoxLayout()
        for b in [self.open_btn, self.mode_combo, self.save_btn]:
            btn_layout.addWidget(b)
        slider_layout = QVBoxLayout()
        slider_layout.addWidget(self.slider_label)
        slider_layout.addWidget(self.slider)

        layout = QVBoxLayout()
        layout.addWidget(self.splitter, 1)
        layout.addLayout(btn_layout)
        layout.addLayout(slider_layout)
        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)

        # --- Connections ---
        self.open_btn.clicked.connect(self.open_image)
        self.save_btn.clicked.connect(self.save_image)
        self.mode_combo.currentIndexChanged.connect(self.apply_effect)
        self.slider.valueChanged.connect(self.update_strength)

        # --- Dark Theme ---
        self.setStyleSheet("""
        QMainWindow { background: #0f1115; }
        QPushButton {
            background: #1e2633; color: #e6e6e6; border-radius: 8px; padding: 6px 12px;
            border: 1px solid #2a2f3a;
        }
        QPushButton:hover { background: #2b3445; }
        QPushButton:pressed { background: #222a39; }
        QComboBox {
            background: #12141b; color: #e6e6e6; border-radius: 6px;
            border: 1px solid #2a2f3a; padding: 4px 8px;
        }
        QSlider::groove:horizontal {
            background: #2a2f3a; height: 6px; border-radius: 3px;
        }
        QSlider::handle:horizontal {
            background: #4a90e2; width: 14px; border-radius: 7px; margin: -4px 0;
        }
        QSplitter::handle { background: #1e2633; }
        """)

    # ---------- Logic ----------
    def open_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Open Image", "", "Images (*.jpg *.jpeg *.png *.bmp *.ico)"
        )
        if not path:
            return
        img = cv2.imread(path)
        if img is None:
            QMessageBox.warning(self, "Error", "Failed to load image.")
            return
        self.cv_img = img
        self.art_img = img.copy()
        self.show_images()
        self.apply_effect()

    def show_images(self):
        if self.cv_img is not None:
            pix_before = cv_to_pixmap(self.cv_img)
            self.label_before.setPixmap(pix_before.scaled(
                self.label_before.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation
            ))
        if self.art_img is not None:
            pix_after = cv_to_pixmap(self.art_img)
            self.label_after.setPixmap(pix_after.scaled(
                self.label_after.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation
            ))

    def update_strength(self, value):
        self.effect_strength = value / 100
        self.slider_label.setText(f"Effect Strength: {value}%")
        self.apply_effect()

    def apply_effect(self):
        if self.cv_img is None:
            return
        mode = self.mode_combo.currentText()
        s = self.effect_strength
        if mode == "Pencil (Gray)":
            self.art_img = pencil_gray(self.cv_img, blur_strength=int(5 + s * 40))
        elif mode == "Pencil (Color)":
            self.art_img = pencil_color(self.cv_img, strength=s)
        elif mode == "Painting Style":
            self.art_img = painting_style(self.cv_img, strength=s)
        self.show_images()

    def save_image(self):
        if self.art_img is None:
            QMessageBox.warning(self, "Error", "No image to save.")
            return

        path, filt = QFileDialog.getSaveFileName(
            self, "Save Image", "", "JPEG Image (*.jpg);;PNG Image (*.png);;Icon File (*.ico)"
        )
        if not path:
            return

        if "JPEG" in filt:
            ext = ".jpg"
        elif "PNG" in filt:
            ext = ".png"
        else:
            ext = ".ico"

        if not path.lower().endswith(ext):
            path += ext

        if ext == ".ico":
            pixmap = cv_to_pixmap(self.art_img)
            pixmap.save(path, "ICO")
        else:
            cv2.imwrite(path, self.art_img)

        QMessageBox.information(self, "Saved", f"File saved successfully:\n{path}")

# ---------- Run ----------
def main():
    # ✅ Set DPI attributes before creating QApplication
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

    app = QApplication(sys.argv)
    w = PhotoArtApp()
    w.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()
