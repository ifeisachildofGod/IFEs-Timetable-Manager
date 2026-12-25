
import csv
from docx import Document
from docx.shared import Inches
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Table, TableStyle, Image

from io import StringIO

from utils import *
from imports import *

from .base import *
from .user_interface import *
from core.timing_and_timetable import positionify

from PIL import Image as PIL_Image, ImageDraw, ImageFont
from pathlib import Path
import time


class TextThemeEditor(IconToolBarOption):
    def __init__(self, window: QMainWindow, text_theme: Optional[TextTheme] = None, cast_labels: Optional[list[QLabel]] = None):
        super().__init__()
        
        self._window = window
        
        self.__init = True
        
        self.font_display_label = QLabel("Text")
        
        self.cast_labels = (cast_labels or []) + [self.font_display_label]
        
        for label in self.cast_labels:
            label.setStyleSheet("background: none;")
        
        self.initialize(self._getFontSection(), title=self.font_display_label)
        
        self.font_cb.currentTextChanged.connect(self._fontFamilyChanged)
        self.s_sb.valueChanged.connect(self._fontSizeChanged)
        self.ls_sb.valueChanged.connect(self._fontLetterSpacingChanged)
        self.o_slider.valueChanged.connect(lambda v: self.o_sb.setValue(v))
        self.o_sb.valueChanged.connect(lambda v: self.o_slider.setValue(v))
        self.o_sb.valueChanged.connect(self._fontOpacityChanged)
        self.b_cb.clicked.connect(self._fontWeightChanged)
        self.i_cb.clicked.connect(self._fontStyleChanged)
        self.ul_cb.clicked.connect(lambda s: self._fontLineStyleChanged(s, False))
        self.ol_cb.clicked.connect(lambda s: self._fontLineStyleChanged(False, s))
        self.c_cb.colorSelected.connect(self._fontColorChanged)
        
        if text_theme is not None:
            self.font_cb.setCurrentText(text_theme.family)
            self.s_sb.setValue(text_theme.size)
            self.ls_sb.setValue(text_theme.letter_spacing)
            self.o_slider.setValue(text_theme.opacity)
            self.o_sb.setValue(text_theme.opacity)
            self.b_cb.setChecked(text_theme.bold)
            self.i_cb.setChecked(text_theme.italic)
            self.ul_cb.setChecked(text_theme.underline)
            self.ol_cb.setChecked(text_theme.overline)
            self.c_cb.setColor(text_theme.color)
            self.ta_cb.setCurrentText(text_theme.text_alignment.title())
        
        self._fontFamilyChanged(self.font_cb.currentText())
        self._fontSizeChanged(self.s_sb.value())
        self._fontLetterSpacingChanged(self.ls_sb.value())
        self._fontWeightChanged(self.b_cb.isChecked())
        self._fontStyleChanged(self.i_cb.isChecked())
        self._fontOpacityChanged(self.o_sb.value())
        self._fontLineStyleChanged(self.ul_cb.isChecked(), self.ol_cb.isChecked())
        self._fontColorChanged(self.c_cb.currentColor())
        self._textAlignment(self.ta_cb.currentText())
        
        self.__init = False
    
    def _unsaved(self):
        if not self.__init:
            self._window.saved_state_changed.emit(True)
    
    def text_theme(self):
        return TextTheme(
            self.font_cb.currentText(),
            
            self.s_sb.value(),
            self.b_cb.isChecked(),
            self.i_cb.isChecked(),
            
            self.c_cb.currentColor(),
            self.ls_sb.value(),
            self.o_sb.value(),
            self.ul_cb.isChecked(),
            self.ol_cb.isChecked(),
            self.ta_cb.currentText(),
            
            self.font_display_label.styleSheet()
        )
    
    def _fontFamilyChanged(self, font_family: str):
        self._unsaved()
        
        for label in self.cast_labels:
            font = label.font()
            
            # label.setText(font_family)
            
            font.setFamily(font_family)
            self.static_setStyleProperty(label, "font-family", f"'{font_family}'")
    
    def _fontSizeChanged(self, size: int):
        self._unsaved()
        
        for label in self.cast_labels:
            font = label.font()
            
            font.setPointSize(size)
            
            self.static_setStyleProperty(label, "font-size", f"{size}pt")
    
    def _fontOpacityChanged(self, opacity: int):
        self._unsaved()
        
        for label in self.cast_labels:
            self.static_setStyleProperty(label, "opacity", str(opacity))
    
    def _fontWeightChanged(self, bold: bool):
        self._unsaved()
        
        for label in self.cast_labels:
            font = label.font()
            
            font.setBold(bold)
            self.static_setStyleProperty(label, "font-weight", "bold" if bold else "normal")
    
    def _fontStyleChanged(self, italic: bool):
        self._unsaved()
        
        for label in self.cast_labels:
            font = label.font()
            
            font.setItalic(italic)
            self.static_setStyleProperty(label, "font-style", "italic" if italic else "normal")
    
    def _fontLineStyleChanged(self, underline: bool, overline: bool):
        self._unsaved()
        
        for label in self.cast_labels:
            font = label.font()
            
            font.setOverline(overline)
            font.setUnderline(underline)
            
            self.static_setStyleProperty(label, "text-decoration", "underline" if underline else ("overline" if overline else "none"))
            
            if underline:
                self.ol_cb.blockSignals(True)
                self.ol_cb.setChecked(False)
                self.ol_cb.blockSignals(False)
            elif overline:
                self.ul_cb.blockSignals(True)
                self.ul_cb.setChecked(False)
                self.ul_cb.blockSignals(False)
    
    def _fontColorChanged(self, color: str):
        self._unsaved()
        
        for label in self.cast_labels:
            self.static_setStyleProperty(label, "color", color)
    
    def _fontLetterSpacingChanged(self, spacing: float):
        self._unsaved()
        
        for label in self.cast_labels:
            font = label.font()
            
            font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, spacing)
            self.static_setStyleProperty(label, "letter-spacing", f"{spacing}px")
    
    def _textAlignment(self, alignment: str):
        self._unsaved()
        
        for label in self.cast_labels:
            self.static_setStyleProperty(label, "text-align", alignment.lower())
    
    def _getFontSection(self):
        font_section = BaseWidget()
        font_section.setProperty("class", "ExportEditorOptionsBG")
        
        # -----------------------------------------------------------------------------------------------------------
        
        f_widget = BaseWidget()
        f_widget.setSpacing(10)
        f_widget.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Maximum)
        
        self.font_cb = QFontComboBox()
        self.s_sb = QSpinBox() ; self.s_sb.setValue(self.font_display_label.font().pointSize()) ; self.s_sb.setRange(1, 500)
        self.ls_sb = QSpinBox() ; self.ls_sb.setValue(int(self.font_display_label.font().letterSpacing()))
        self.c_cb = ColorComboBox("white")
        fs_widget = BaseWidget(QHBoxLayout) ; fs_widget.setContentsMargins(0, 5, 0, 5)
        fs_widget.addWidget(b_cb := QCheckBox("Bold"))
        fs_widget.addWidget(i_cb := QCheckBox("Italic"))
        uss_widget = BaseWidget(QHBoxLayout) ; uss_widget.setContentsMargins(0, 5, 0, 5)
        uss_widget.addWidget(ul_cb := QCheckBox("Underline"))
        uss_widget.addWidget(ol_cb := QCheckBox("Overline"))
        o_widget = BaseWidget(QHBoxLayout)
        o_widget.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Maximum)
        o_widget.setContentsMargins(0, 0, 0, 0)
        o_widget.addWidget(o_slider := QSlider(Qt.Orientation.Horizontal)) ; o_slider.setMaximum(100) ; o_slider.setValue(100)
        o_widget.addWidget(o_sb := QSpinBox()) ; o_sb.setMaximum(100) ; o_sb.setValue(100)
        self.o_slider = o_slider
        self.o_sb = o_sb
        self.ul_cb = ul_cb
        self.ol_cb = ol_cb
        self.b_cb = b_cb
        self.i_cb = i_cb
        
        f_widget.addWidget(LabeledWidget("Font Name", self.font_cb))
        f_widget.addWidget(LabeledWidget("Size", self.s_sb))
        f_widget.addWidget(LabeledWidget("Letter Spacing", self.ls_sb))
        f_widget.addWidget(LabeledWidget("Color", self.c_cb))
        f_widget.addWidget(SeparatorLabel("Style"))
        f_widget.addWidget(fs_widget)
        f_widget.addWidget(uss_widget)
        f_widget.addWidget(LabeledWidget("Opacity", o_widget))
        
        # -----------------------------------------------------------------------------------------------------------
        
        a_widget = BaseWidget()
        a_widget.setSpacing(10)
        a_widget.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Maximum)
        
        self.ta_cb = QComboBox() ; self.ta_cb.addItems(["Left", "Center", "Right"])
        self.ta_cb.currentTextChanged.connect(self._textAlignment)
        
        a_widget.addWidget(LabeledWidget("Text Alignment", self.ta_cb))
        
        # -----------------------------------------------------------------------------------------------------------
        
        font_section.addWidget(SeparatorLabel("Font"))
        font_section.addWidget(f_widget)
        font_section.addWidget(SeparatorLabel("Alignment"))
        font_section.addWidget(a_widget)
        font_section.addStretch()
        
        return font_section

class ColorComboBox(IconToolBarOption):
    colorSelected = pySignal(str)
    
    def __init__(self, color: QColor | str, window: Optional[QMainWindow] = None):
        super().__init__()
        
        self._window = window
        
        self.__init = True
        
        color = QColor(color)
        
        wrapper_widget = BaseWidget(QHBoxLayout)
        wrapper_widget.setSpacing(5)
        wrapper_widget.setProperty("class", "NoBackground")
        wrapper_widget.setContentsMargins(0, 0, 0, 0)
        
        self.selected_color_display = BaseWidget()
        self.selected_color_display.setFixedSize(20, 20)
        
        self.selected_color_hex_label = QLabel()
        self.selected_color_hex_label.setStyleSheet("font-family: consolas; font-size: 15px;")
        
        wrapper_widget.addWidget(self.selected_color_display)
        wrapper_widget.addWidget(self.selected_color_hex_label)
        
        color_picker = QColorDialog()
        color_picker.setCurrentColor(color)
        color_picker.currentColorChanged.connect(self.setColor)
        
        self._is_init = True
        self.setColor(color)
        self._is_init = False
        
        self.initialize(color_picker, title=wrapper_widget, font_size=10)
        
        self.selected_color_display.getWidget().mousePressEvent = self._clicked
        wrapper_widget.getWidget().mousePressEvent = self._clicked
        self.getWidget().mousePressEvent = lambda _: None
        
        self.setContentsMargins(5, 5, 5, 5)
        
        self.__init = False
    
    def currentColor(self):
        return self._color
    
    def _colorToHex(self, color: QColor):
        r = hex(color.red()).replace("0x", "")
        g = hex(color.green()).replace("0x", "")
        b = hex(color.blue()).replace("0x", "")
        
        return f"#{"0" + r if len(r) == 1 else r}{"0" + g if len(g) == 1 else g}{"0" + b if len(b) == 1 else b}"
    
    def _unsaved(self):
        if self._window and not self.__init:
            self._window.saved_state_changed.emit(True)
    
    def setColor(self, color: QColor | str):
        self._unsaved()
        
        str_color = self._colorToHex(QColor(color))
        
        self.selected_color_hex_label.setText(str_color)
        self.selected_color_display.setStyleSheet(f"background-color: {str_color};")
        
        if not self._is_init:
            self.colorSelected.emit(str_color)
        
        self._color = str_color

class ExportPreviewDialog(BaseDialogWidget):
    def __init__(
        self,
        title_label: QLabel,
        
        p1_time_heading_label: QLabel,
        p2_time_heading_label: QLabel,
        p3_time_heading_label: QLabel,
        p4_time_heading_label: QLabel,
        p5_time_heading_label: QLabel,
        
        m_weekday_heading_label: QLabel,
        t_weekday_heading_label: QLabel,
        
        content1_label: QLabel,
        content2_label: QLabel,
        content3_label: QLabel,
        content4_label: QLabel,
        
        ttbl_bg_color: ColorComboBox,
        ttbl_heading_bg_color: ColorComboBox,
        ttbl_content_bg_color: ColorComboBox,
        break_bg_color: ColorComboBox,
        border_color: ColorComboBox,
        
        horizontal_thickness: QSpinBox,
        vertical_thickness: QSpinBox
    ):
        super().__init__("Preview Export", BaseWidget)
        
        self.WIDTH = 200
        self.FONT_SIZE = 30
        
        self.labels = [
            title_label, p1_time_heading_label, p2_time_heading_label,
            p3_time_heading_label, p4_time_heading_label, p5_time_heading_label,
            m_weekday_heading_label, t_weekday_heading_label, content1_label,
            content2_label, content3_label, content4_label
        ]
        
        for _ in range(11):
            self.labels.append(QLabel())
        
        for l in self.labels:
            l.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Minimum)
        
        self.ttbl_bg_color = ttbl_bg_color
        self.ttbl_heading_bg_color = ttbl_heading_bg_color
        self.ttbl_content_bg_color = ttbl_content_bg_color
        self.break_bg_color = break_bg_color
        self.border_color = border_color
        
        self.horizontal_thickness = horizontal_thickness
        self.vertical_thickness = vertical_thickness
        
        self.setSpacing(0)
        self.setContentsMargins(20, 20, 20, 20)
        self.setStyleSheet(f"background-color: white;")
        
        self.setFixedSize(self.WIDTH * 6 + 40, 260)
        
        self.row1 = BaseWidget(QHBoxLayout) ; self.row1.setSpacing(0) ; self.row1.setContentsMargins(0, 0, 0, 0)
        self.row2 = BaseWidget(QHBoxLayout) ; self.row2.setSpacing(0) ; self.row2.setContentsMargins(0, 0, 0, 0)
        self.row3 = BaseWidget(QHBoxLayout) ; self.row3.setSpacing(0) ; self.row3.setContentsMargins(0, 0, 0, 0)
        
        self.row1.addWidget(self.getCell(self.labels[-1], "transparent"))
        self.row1.addWidget(self.getCell(p1_time_heading_label, "black"))
        self.row1.addWidget(self.getCell(p2_time_heading_label, "black"))
        self.row1.addWidget(self.getCell(p3_time_heading_label, "black"))
        self.row1.addWidget(self.getCell(p4_time_heading_label, "black"))
        self.row1.addWidget(self.getCell(p5_time_heading_label, "black"))
        
        self.row2.addWidget(self.getCell(m_weekday_heading_label, "black"))
        self.row2.addWidget(self.getCell(content1_label, "white"))
        self.row2.addWidget(self.getCell(self.labels[-2], "white"))
        self.row2.addWidget(self.getCell(self.labels[-3], "grey"))
        self.row2.addWidget(self.getCell(content2_label, "white"))
        self.row2.addWidget(self.getCell(self.labels[-5], "white"))
        
        self.row3.addWidget(self.getCell(t_weekday_heading_label, "black"))
        self.row3.addWidget(self.getCell(self.labels[-6], "white"))
        self.row3.addWidget(self.getCell(content3_label, "white"))
        self.row3.addWidget(self.getCell(self.labels[-8], "grey"))
        self.row3.addWidget(self.getCell(self.labels[-9], "white"))
        self.row3.addWidget(self.getCell(content4_label, "white"))
        
        self.addWidget(title_label)
        
        self.addWidget(self.row1)
        self.addWidget(self.row2)
        self.addWidget(self.row3)
    
    def getCell(self, label: QLabel, bg_color: str):
        w = BaseWidget()
        
        w.setFixedWidth(200)
        w.setFixedHeight(self.FONT_SIZE + 30)
        w.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Minimum)
        w.setStyleSheet(f"background-color: {bg_color}")
        
        w.addWidget(label)
        
        return w
    
    def exec(self):
        self.setStyleSheet(f"background-color: {self.ttbl_bg_color.currentColor()};")
        
        border_left = (f"{self.vertical_thickness.value()}px solid {self.border_color.currentColor()}", )
        border_bottom = (f"{self.horizontal_thickness.value()}px solid {self.border_color.currentColor()}", )
        
        heading = self.ttbl_heading_bg_color.currentColor(), f"{self.horizontal_thickness.value()}px solid {self.border_color.currentColor()}", f"{self.vertical_thickness.value()}px solid {self.border_color.currentColor()}", f"{self.horizontal_thickness.value()}px solid {self.border_color.currentColor()}"
        content = self.ttbl_content_bg_color.currentColor(), f"{self.horizontal_thickness.value()}px solid {self.border_color.currentColor()}", f"{self.vertical_thickness.value()}px solid {self.border_color.currentColor()}"
        break_time = self.break_bg_color.currentColor(), f"{self.vertical_thickness.value()}px solid {self.border_color.currentColor()}"
        
        heading_start = heading + (f"{self.vertical_thickness.value()}px solid {self.border_color.currentColor()}", )
        
        BaseWidget.static_setStyleProperty(self.row1.indexWidget(1), ("background-color", "border-bottom", "border-right", "border-top", "border-left",), heading_start)
        BaseWidget.static_setStyleProperty(self.row1.indexWidget(2), ("background-color", "border-bottom", "border-right", "border-top"), heading)
        BaseWidget.static_setStyleProperty(self.row1.indexWidget(3), ("background-color", "border-bottom", "border-right", "border-top"), heading)
        BaseWidget.static_setStyleProperty(self.row1.indexWidget(4), ("background-color", "border-bottom", "border-right", "border-top"), heading)
        BaseWidget.static_setStyleProperty(self.row1.indexWidget(5), ("background-color", "border-bottom", "border-right", "border-top"), heading)
        
        BaseWidget.static_setStyleProperty(self.row2.indexWidget(0), ("background-color", "border-bottom", "border-right", "border-top", "border-left"), heading_start)
        BaseWidget.static_setStyleProperty(self.row2.indexWidget(1), ("background-color", "border-bottom", "border-right"), content)
        BaseWidget.static_setStyleProperty(self.row2.indexWidget(2), ("background-color", "border-bottom", "border-right"), content)
        BaseWidget.static_setStyleProperty(self.row2.indexWidget(3), ("background-color", "border-right"), break_time)
        BaseWidget.static_setStyleProperty(self.row2.indexWidget(4), ("background-color", "border-bottom", "border-right"), content)
        BaseWidget.static_setStyleProperty(self.row2.indexWidget(5), ("background-color", "border-bottom", "border-right"), content)
        
        BaseWidget.static_setStyleProperty(self.row3.indexWidget(0), ("background-color", "border-bottom", "border-right", "border-top", "border-left"), heading + border_left)
        BaseWidget.static_setStyleProperty(self.row3.indexWidget(1), ("background-color", "border-bottom", "border-right"), content)
        BaseWidget.static_setStyleProperty(self.row3.indexWidget(2), ("background-color", "border-bottom", "border-right"), content)
        BaseWidget.static_setStyleProperty(self.row3.indexWidget(3), ("background-color", "border-right", "border-bottom"), break_time + border_bottom)
        BaseWidget.static_setStyleProperty(self.row3.indexWidget(4), ("background-color", "border-bottom", "border-right"), content)
        BaseWidget.static_setStyleProperty(self.row3.indexWidget(5), ("background-color", "border-bottom", "border-right"), content)
        
        curr_max_font_size = max(float(BaseWidget.static_getStyleProperty(l, "font-size")[:-2]) for l in self.labels if l.text())
        
        for l in self.labels:
            if l.text():
                alignment = BaseWidget.static_getStyleProperty(l, "text-align")
                font_size = int(BaseWidget.static_getStyleProperty(l, "font-size")[:-2])
                
                BaseWidget.static_setStyleProperty(l, "font-size", f"{int(font_size / curr_max_font_size * self.FONT_SIZE)}px")
                l.setAlignment((Qt.AlignmentFlag.AlignRight if alignment == "right" else (Qt.AlignmentFlag.AlignLeft if alignment == "left" else (Qt.AlignmentFlag.AlignCenter if alignment == "center" else -1))) | Qt.AlignmentFlag.AlignVCenter)
            
            BaseWidget.static_setStyleProperty(l, "border", "none")
        
        return super().exec()

class ExportsEditorDialogWidget(BaseDialogWidget):
    def __init__(self, window: QMainWindow):
        self._window = window
        
        self.FILE_EXTENSION_TO_NAME_MAPPING = {
            "PNG": "Png Image Files",
            "JPG": "Jpeg Image Files",
            "HTML": "Hypertext Markup Language Files",
            "CSV": "Comma Separated Value Files",
            "DOCX": "Microsoft Documents",
            "PDF": "Pdf Files"
        }
        
        super().__init__("Export Editor", BaseWidget)
    
    def _init(self, file_manager: FileManager):
        self.__init = True
        
        self.file_manager = file_manager
        
        self.setSpacing(0)
        self._initGeometry()
        
        self.t_labels = [
            QLabel("SS3 A")
        ]
        self.p_labels = [
            QLabel("8:10 - 8:45"),
            QLabel("8:45 - 9:20"),
            QLabel("9:20 - 9:55"),
            QLabel("9:55 - 10:30"),
            QLabel("10:30 - 11:05"),
            QLabel("Monday"),
            QLabel("Tuesday"),
        ]
        self.c_labels = [
            QLabel("Mathematics"),
            QLabel("English"),
            QLabel("Chemistry"),
            QLabel("Physics")
        ]
        
        self._export_state = None
        self._a0 = None
        
        central_widget = TabViewWidget()
        central_widget.setSpacing(5)
        central_widget.setContentsMargins(5, 5, 5, 0)
        
        self.preview_button = QPushButton("Preview")
        
        timetable_widget = BaseWidget(QHBoxLayout)
        timetable_widget.addWidget(self._initTimetableClassesSideBarWidget(), stretch=25)
        timetable_widget.addWidget(self._initTimetableSection(), stretch=75)
        
        attendance_widget = self._initAttendanceSection()
        
        class_attendance_widget = BaseWidget(QHBoxLayout)
        class_attendance_widget.addWidget(self._initClassAttendanceSideBarWidget(), stretch=25)
        class_attendance_widget.addWidget(self._initClassAttendanceSection(), stretch=75)
        
        bottom_widget = self._initBottomWidget()
        
        def changed_to_timetable():
            self._export_state = "TIMETABLE"
            self._a0 = None
            
            self.export_button.setDisabled(next((False for cls_ids in SCHOOL.settings.EXPORT_selected_classes.values() if cls_ids), True))
            self.preview_button.setVisible(True)
        
        def changed_to_attendance():
            self._export_state = "ATTENDANCE"
            self._a0 = "SCHOOL"
            
            self.export_button.setDisabled(False)
            self.preview_button.setVisible(False)
        
        def changed_to_class_attendance():
            self._export_state = "ATTENDANCE"
            self._a0 = "CLASS"
            
            self.export_button.setDisabled(not SCHOOL.settings.EXPORT_class_attendance_settings.selected_teachers)
            self.preview_button.setVisible(False)
        
        central_widget.add("Timetable", timetable_widget, lambda _: changed_to_timetable())
        central_widget.add("Attendance", attendance_widget, lambda _: changed_to_attendance())
        central_widget.add("Class Attendance", class_attendance_widget, lambda _: changed_to_class_attendance())
        
        changed_to_timetable()
        
        self.addWidget(central_widget)
        self.addWidget(bottom_widget)
        
        for lvl_id, cls_ids in SCHOOL.settings.EXPORT_selected_classes.items():
            for cls_id in cls_ids:
                self.select_cb_dict[lvl_id][1][cls_id].click()
        
        self.__init = False
    
    def _initBottomWidget(self):
        def export_func():
            if self._export_state == "TIMETABLE":
                export_type = min(1, SCHOOL.settings.EXPORT_timetable_export_theme.export_mode)
                export_file_type = self.eft_cb.currentText()
            elif self._export_state == "ATTENDANCE":
                if self._a0 == "SCHOOL":
                    export_type = 0
                    export_file_type = SCHOOL.settings.EXPORT_attendance_settings.export_file_type
                elif self._a0 == "CLASS":
                    export_type = 1
                    export_file_type = SCHOOL.settings.EXPORT_class_attendance_settings.export_file_type
            
            self.file_manager.export(
                export_type,
                f"{self.FILE_EXTENSION_TO_NAME_MAPPING[export_file_type.upper()]} (*.{export_file_type.lower()})"
            )
        
        base_widget = BaseWidget(QHBoxLayout)
        base_widget.setProperty("class", "BG3 BorderedTop")
        
        export_dialog = ExportPreviewDialog(
            *(self.t_labels + self.p_labels + self.c_labels),
            self.ttbl_bg_color,
            self.ttbl_heading_bg_color,
            self.ttbl_content_bg_color,
            self.break_bg_color,
            self.border_color,
            self.hlt_sb,
            self.vlt_sb
        )
        
        self.preview_button.clicked.connect(lambda: export_dialog.exec())
        
        self.export_button = QPushButton("Export")
        self.export_button.setDisabled(True)
        self.export_button.clicked.connect(export_func)
        
        cancel_button = QPushButton("Cancel")
        cancel_button.clicked.connect(self.close)
        
        base_widget.addWidget(self.preview_button)
        base_widget.addStretch()
        base_widget.addWidget(self.export_button)
        base_widget.addWidget(cancel_button)
        
        return base_widget
    
    def _initTimetableClassesSideBarWidget(self):
        def all_selected(self, state: bool):
            self._unsaved()
            
            for _, cls_cbs in self.select_cb_dict.values():
                for cls_cb in cls_cbs.values():
                    if state != cls_cb.isChecked():
                        cls_cb.click()
        
        side_bar_widget = BaseWidget()
        side_bar_widget.setProperty("class", "BG3 ExportEditorSideBar BorderedRight BorderedTop")
        
        self.select_cb_dict: dict[ID, tuple[QCheckBox, dict[ID, QCheckBox]]] = {}
        
        self.select_all_cb = QCheckBox()
        self.select_all_cb.clicked.connect(all_selected)
        
        self.sch_subject_selection_widget = BaseScrollWidget()
        self.sch_subject_selection_widget.setFixedHeight(300)
        self.sch_subject_selection_widget.addStretch()
        
        sch_subject_selection_widget_dp = WidgetDropdown("<b style='font-size: 20px;'>All Classes</b>", self.sch_subject_selection_widget)
        sch_subject_selection_widget_dp.header.addWidget(self.select_all_cb)
        
        for cls_level in SCHOOL.class_levels.values():
            self.sch_subject_selection_widget.insertWidget(len(self.sch_subject_selection_widget.getChildren()), self.get_level_widget(cls_level))
        
        side_bar_widget.addWidget(sch_subject_selection_widget_dp)
        side_bar_widget.addStretch()
        
        return side_bar_widget
    
    def _initTimetableSection(self):
        main_widget = BaseScrollWidget()
        main_widget.setSpacing(10)
        main_widget.setProperty("class", "ExportEditorOptionsBG")
        
        self.s_rb = QRadioButton("School")
        self.l_rb = QRadioButton("Level")
        self.c_rb = QRadioButton("Class")
        self.s_rb.clicked.connect(lambda b: self._set_export_mode(0 if b else SCHOOL.settings.EXPORT_timetable_export_theme.export_mode))
        self.l_rb.clicked.connect(lambda b: self._set_export_mode(1 if b else SCHOOL.settings.EXPORT_timetable_export_theme.export_mode))
        self.c_rb.clicked.connect(lambda b: self._set_export_mode(2 if b else SCHOOL.settings.EXPORT_timetable_export_theme.export_mode))
        self.s_rb.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Preferred)
        self.l_rb.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Preferred)
        self.c_rb.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Preferred)
        
        self.eft_cb = QComboBox() ; self.eft_cb.addItems(["PNG", "JPG", "HTML", "CSV"])
        
        e_widget = BaseWidget() ; e_widget.setContentsMargins(35, 0, 35, 0)
        et_widget = BaseWidget(QHBoxLayout) ; et_widget.setSpacing(50)
        et_widget.addWidget(self.s_rb)
        et_widget.addWidget(self.l_rb)
        et_widget.addWidget(self.c_rb)
        eft_widget = LabeledWidget("Export File Type", self.eft_cb)
        
        e_bottom_widget = BaseWidget(QHBoxLayout)
        
        e_bottom_widget.addStretch()
        e_bottom_widget.addWidget(eft_widget, alignment=Qt.AlignmentFlag.AlignTop)
        
        e_widget.addWidget(et_widget)
        e_widget.addWidget(e_bottom_widget)
        
        def csv_disable(text: str): 
            f_widget.setDisabled(text == "CSV")
            t_widget.setDisabled(text == "CSV")
            self.preview_button.setDisabled(text == "CSV")
            
            SCHOOL.settings.EXPORT_timetable_export_theme.export_file_type = text
            
            self._unsaved()
        
        self.eft_cb.currentTextChanged.connect(csv_disable)
        
        self.cls_title_text_theme = TextThemeEditor(self._window, SCHOOL.settings.EXPORT_timetable_export_theme.cls_title_text_theme, self.t_labels)
        self.ttbl_heading_text_theme = TextThemeEditor(
            self._window,
            SCHOOL.settings.EXPORT_timetable_export_theme.ttbl_heading_text_theme,
            self.p_labels
        )
        self.ttbl_content_text_theme = TextThemeEditor(
            self._window,
            SCHOOL.settings.EXPORT_timetable_export_theme.ttbl_content_text_theme,
            self.c_labels
        )
        
        f_widget = BaseWidget() ; f_widget.setContentsMargins(35, 0, 35, 0)
        f_widget.addWidget(LabeledWidget("Title Text Theme", self.cls_title_text_theme))
        f_widget.addWidget(LabeledWidget("Heading Text Theme", self.ttbl_heading_text_theme))
        f_widget.addWidget(LabeledWidget("Cell Text Theme", self.ttbl_content_text_theme))
        
        self.ttbl_bg_color = ColorComboBox(SCHOOL.settings.EXPORT_timetable_export_theme.ttbl_bg_color, self._window)
        self.ttbl_heading_bg_color = ColorComboBox(SCHOOL.settings.EXPORT_timetable_export_theme.ttbl_heading_bg_color, self._window)
        self.ttbl_content_bg_color = ColorComboBox(SCHOOL.settings.EXPORT_timetable_export_theme.ttbl_content_bg_color, self._window)
        self.break_bg_color = ColorComboBox(SCHOOL.settings.EXPORT_timetable_export_theme.break_bg_color, self._window)
        self.border_color = ColorComboBox(SCHOOL.settings.EXPORT_timetable_export_theme.border_color, self._window)
        
        t_widget = BaseWidget() ; t_widget.setContentsMargins(35, 0, 35, 0)
        t_widget.addWidget(LabeledWidget("Background Color", self.ttbl_bg_color))
        t_widget.addWidget(LabeledWidget("Heading Background Color", self.ttbl_heading_bg_color))
        t_widget.addWidget(LabeledWidget("Cell Background Color", self.ttbl_content_bg_color))
        t_widget.addWidget(LabeledWidget("Break Background Color", self.break_bg_color))
        t_widget.addWidget(LabeledWidget("Border Color", self.border_color))
        thickness_widget = BaseWidget()
        thickness_widget.addWidget(t_l2_widg := LabeledWidget("Horizontal Line Thickness", hlt_sb := QSpinBox())) ; t_l2_widg.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Preferred)
        thickness_widget.addWidget(t_l1_widg := LabeledWidget("       Vertical Line Thickness", vlt_sb := QSpinBox())) ; t_l1_widg.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Preferred)
        t_widget.addWidget(thickness_widget, alignment=Qt.AlignmentFlag.AlignCenter)
        self.hlt_sb = hlt_sb ; self.vlt_sb = vlt_sb
        self.hlt_sb.setMaximum(30) ; self.vlt_sb.setMaximum(30) 
        self.hlt_sb.setValue(SCHOOL.settings.EXPORT_timetable_export_theme.horizontal_line_thickness) ; self.vlt_sb.setValue(SCHOOL.settings.EXPORT_timetable_export_theme.vertical_line_thickness)
        self.hlt_sb.valueChanged.connect(self._unsaved) ; self.vlt_sb.valueChanged.connect(self._unsaved)
        
        self.eft_cb.setCurrentText(SCHOOL.settings.EXPORT_timetable_export_theme.export_file_type)
        
        main_widget.addWidget(SeparatorLabel("Export"))
        main_widget.addWidget(e_widget)
        main_widget.addWidget(SeparatorLabel("Fonts"))
        main_widget.addWidget(f_widget)
        main_widget.addWidget(SeparatorLabel("Table"))
        main_widget.addWidget(t_widget)
        
        self.s_rb.setChecked(SCHOOL.settings.EXPORT_timetable_export_theme.export_mode == 0)
        self.l_rb.setChecked(SCHOOL.settings.EXPORT_timetable_export_theme.export_mode == 1)
        self.c_rb.setChecked(SCHOOL.settings.EXPORT_timetable_export_theme.export_mode == 2)
        
        return main_widget
    
    def _initAttendanceSection(self):
        def sp_en_func(state: bool):
            start_gpe_widget.setDisabled(not state)
            SCHOOL.settings.EXPORT_attendance_settings.start_limit_period = start_gpe_widget.period if state else None
            
            if SCHOOL.settings.EXPORT_attendance_settings.start_limit_period:
                end_gpe_widget.min_period = start_gpe_widget.period
            else:
                end_gpe_widget.min_period = end_gpe_widget._default_min_period.copy()
            
            end_gpe_widget.update_inputs()
            
            self._unsaved()
        
        def ep_en_func(state: bool):
            end_gpe_widget.setDisabled(not state)
            
            SCHOOL.settings.EXPORT_attendance_settings.end_limit_period = end_gpe_widget.period if state else None
            
            if SCHOOL.settings.EXPORT_attendance_settings.end_limit_period:
                start_gpe_widget.max_period = end_gpe_widget.period
            else:
                start_gpe_widget.max_period = start_gpe_widget._default_max_period.copy()
            
            start_gpe_widget.update_inputs()
            
            self._unsaved()
        
        def attendance_eft_func(file_type: str):
            SCHOOL.settings.EXPORT_attendance_settings.export_file_type = file_type
            
            self._unsaved()
        
        def make_extra_info_func(index: int):
            def func(state: bool):
                SCHOOL.settings.EXPORT_attendance_settings.special_booleans[index] = state
                
                self._unsaved()
            
            return func
        
        main_widget = BaseScrollWidget()
        main_widget.setSpacing(10)
        main_widget.setProperty("class", "ExportEditorOptionsBG")
        
        # --------------------------------------------------------------------------------------------------------------------------------
        pb_widget = BaseWidget(QHBoxLayout)
        
        start_period_widget = BaseWidget()
        start_point_enabled_cb = QCheckBox("Enabled") ; start_point_enabled_cb.clicked.connect(sp_en_func)
        start_gpe_widget = GeneralPeriodEditor(self._window, SCHOOL.settings.EXPORT_attendance_settings.start_limit_period, max_period=SCHOOL.settings.EXPORT_attendance_settings.end_limit_period)
        start_gpe_widget.periodChanged.connect(lambda: self._unsaved())
        start_period_widget.addWidget(start_gpe_widget)
        start_period_widget.addWidget(start_point_enabled_cb)
        start_period_widget.setProperty("class", "BorderRadiused BG3")
        
        end_period_widget = BaseWidget()
        end_point_enabled_cb = QCheckBox("Enabled") ; end_point_enabled_cb.clicked.connect(ep_en_func)
        end_gpe_widget = GeneralPeriodEditor(self._window, SCHOOL.settings.EXPORT_attendance_settings.end_limit_period, min_period=SCHOOL.settings.EXPORT_attendance_settings.start_limit_period)
        end_gpe_widget.periodChanged.connect(lambda: self._unsaved())
        end_period_widget.addWidget(end_gpe_widget)
        end_period_widget.addWidget(end_point_enabled_cb)
        end_period_widget.setProperty("class", "BorderRadiused BG3")
        
        if SCHOOL.settings.EXPORT_attendance_settings.start_limit_period:
            start_point_enabled_cb.click()
        else:
            sp_en_func(False)
        
        if SCHOOL.settings.EXPORT_attendance_settings.end_limit_period:
            end_point_enabled_cb.click()
        else:
            ep_en_func(False)
        
        pb_widget.addWidget(wsp := LabeledWidget("Window Start Period", start_period_widget))
        pb_widget.addWidget(wep := LabeledWidget("Window End Period", end_period_widget))
        
        wsp.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Maximum)
        wep.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Maximum)
        # --------------------------------------------------------------------------------------------------------------------------------
        ep_widget = BaseWidget()
        
        self.attendance_eft_cb = QComboBox()
        self.attendance_eft_cb.addItems(["CSV", "DOCX", "PDF"])
        self.attendance_eft_cb.setCurrentText(SCHOOL.settings.EXPORT_attendance_settings.export_file_type)
        self.attendance_eft_cb.currentTextChanged.connect(attendance_eft_func)
        
        ei_widget = BaseFlowGridWidget(3)
        ei_widget.setMinimumHeight(130)
        ei_widget.setVerticalSpacing(4)
        ei_widget.addWidget(ei_id_cb := QCheckBox("Include ID"))
        ei_widget.addWidget(ei_sn_cb := QCheckBox("Use Abbreviation"))
        ei_widget.addWidget(ei_di_cb := QCheckBox("Duty Information"))
        ei_widget.addWidget(ei_ps_cb := QCheckBox("Punctuality Score"))
        ei_widget.addWidget(ei_asn_cb := QCheckBox("Attendance Serial Number"))
        ei_widget.addWidget(ei_ipi_cb := QCheckBox("Include Profile Image/Image Path"))
        
        extra_info_cbs = [ei_id_cb, ei_sn_cb, ei_di_cb, ei_ps_cb, ei_asn_cb, ei_ipi_cb]
        
        for i, cb in enumerate(extra_info_cbs):
            cb.setChecked(SCHOOL.settings.EXPORT_attendance_settings.special_booleans[i])
            cb.clicked.connect(make_extra_info_func(i))
        
        ep_widget.addWidget(LabeledWidget("Export File Type", self.attendance_eft_cb), alignment=Qt.AlignmentFlag.AlignCenter)
        ep_widget.addWidget(SeparatorLabel("Include Export Information"))
        ep_widget.addWidget(ei_widget)
        # --------------------------------------------------------------------------------------------------------------------------------
        
        main_widget.addWidget(SeparatorLabel("Period Border"))
        main_widget.addWidget(pb_widget)
        main_widget.addWidget(SeparatorLabel("Export Preferences"))
        main_widget.addWidget(ep_widget)
        
        main_widget.addStretch()
        
        return main_widget
    
    def _initClassAttendanceSideBarWidget(self):
        def all_selected(state: bool):
            self._unsaved()
            
            for t_cb in self.cls_att_select_cb_dict.values():
                if state != t_cb.isChecked():
                    t_cb.click()
        
        side_bar_widget = BaseWidget()
        side_bar_widget.setProperty("class", "BG3 ExportEditorSideBar BorderedRight BorderedTop")
        
        self.cls_att_select_cb_dict: dict[ID, tuple[QCheckBox, dict[ID, QCheckBox]]] = {}
        
        self.cls_att_select_all_cb = QCheckBox()
        self.cls_att_select_all_cb.clicked.connect(all_selected)
        
        self.teacher_selection_widget: BaseScrollWidget[BaseWidget] = BaseScrollWidget()
        self.teacher_selection_widget.setFixedHeight(300)
        self.teacher_selection_widget.addStretch()
        
        side_bar_widget.addWidget(teacher_widg_dp := WidgetDropdown("<b style='font-size: 20px;'>All Teachers</b>", self.teacher_selection_widget)) ; teacher_widg_dp.header.addWidget(self.cls_att_select_all_cb)
        side_bar_widget.addStretch()
        
        return side_bar_widget
    
    def _initClassAttendanceSection(self):
        def sp_en_func(state: bool):
            start_gpe_widget.setDisabled(not state)
            SCHOOL.settings.EXPORT_class_attendance_settings.start_limit_period = start_gpe_widget.period if state else None
            
            if SCHOOL.settings.EXPORT_class_attendance_settings.start_limit_period:
                end_gpe_widget.min_period = start_gpe_widget.period
            else:
                end_gpe_widget.min_period = end_gpe_widget._default_min_period.copy()
            
            end_gpe_widget.update_inputs()
            
            self._unsaved()
        
        def ep_en_func(state: bool):
            end_gpe_widget.setDisabled(not state)
            
            SCHOOL.settings.EXPORT_class_attendance_settings.end_limit_period = end_gpe_widget.period if state else None
            
            if SCHOOL.settings.EXPORT_class_attendance_settings.end_limit_period:
                start_gpe_widget.max_period = end_gpe_widget.period
            else:
                start_gpe_widget.max_period = start_gpe_widget._default_max_period.copy()
            
            start_gpe_widget.update_inputs()
            
            self._unsaved()
        
        def attendance_eft_func(file_type: str):
            SCHOOL.settings.EXPORT_class_attendance_settings.export_file_type = file_type
            
            self._unsaved()
        
        def make_extra_info_func(index: int):
            def func(state: bool):
                SCHOOL.settings.EXPORT_class_attendance_settings.special_booleans[index] = state
                
                self._unsaved()
            
            return func
        
        main_widget = BaseScrollWidget()
        main_widget.setSpacing(10)
        main_widget.setProperty("class", "ExportEditorOptionsBG")
        
        # --------------------------------------------------------------------------------------------------------------------------------
        pb_widget = BaseWidget(QHBoxLayout)
        
        start_period_widget = BaseWidget()
        start_point_enabled_cb = QCheckBox("Enabled") ; start_point_enabled_cb.clicked.connect(sp_en_func)
        start_gpe_widget = GeneralPeriodEditor(self._window, SCHOOL.settings.EXPORT_class_attendance_settings.start_limit_period, max_period=SCHOOL.settings.EXPORT_class_attendance_settings.end_limit_period)
        start_gpe_widget.periodChanged.connect(lambda: self._unsaved())
        start_period_widget.addWidget(start_gpe_widget)
        start_period_widget.addWidget(start_point_enabled_cb)
        start_period_widget.setProperty("class", "BorderRadiused BG3")
        
        end_period_widget = BaseWidget()
        end_point_enabled_cb = QCheckBox("Enabled") ; end_point_enabled_cb.clicked.connect(ep_en_func)
        end_gpe_widget = GeneralPeriodEditor(self._window, SCHOOL.settings.EXPORT_class_attendance_settings.end_limit_period, min_period=SCHOOL.settings.EXPORT_class_attendance_settings.start_limit_period)
        end_gpe_widget.periodChanged.connect(lambda: self._unsaved())
        end_period_widget.addWidget(end_gpe_widget)
        end_period_widget.addWidget(end_point_enabled_cb)
        end_period_widget.setProperty("class", "BorderRadiused BG3")
        
        if SCHOOL.settings.EXPORT_class_attendance_settings.start_limit_period:
            start_point_enabled_cb.click()
        else:
            sp_en_func(False)
        
        if SCHOOL.settings.EXPORT_class_attendance_settings.end_limit_period:
            end_point_enabled_cb.click()
        else:
            ep_en_func(False)
        
        pb_widget.addWidget(wsp := LabeledWidget("Window Start Period", start_period_widget))
        pb_widget.addWidget(wep := LabeledWidget("Window End Period", end_period_widget))
        
        wsp.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Maximum)
        wep.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Maximum)
        # --------------------------------------------------------------------------------------------------------------------------------
        ep_widget = BaseWidget()
        
        self.attendance_eft_cb = QComboBox()
        self.attendance_eft_cb.addItems(["CSV", "DOCX", "PDF"])
        self.attendance_eft_cb.setCurrentText(SCHOOL.settings.EXPORT_class_attendance_settings.export_file_type)
        self.attendance_eft_cb.currentTextChanged.connect(attendance_eft_func)
        
        ei_widget = BaseFlowGridWidget(3)
        ei_widget.setMinimumHeight(130)
        ei_widget.setVerticalSpacing(4)
        ei_widget.addWidget(ei_iibst_cb := QCheckBox("Include In-between Scan-Times"))
        ei_widget.addWidget(ei_ips_cb := QCheckBox("Include Punctuality Score"))
        ei_widget.addWidget(ei_uiaf_cb := QCheckBox("Use ID as Filename"))
        
        extra_info_cbs = [ei_iibst_cb, ei_ips_cb, ei_uiaf_cb,]
        
        for i, cb in enumerate(extra_info_cbs):
            cb.setChecked(SCHOOL.settings.EXPORT_class_attendance_settings.special_booleans[i])
            cb.clicked.connect(make_extra_info_func(i))
        
        ep_widget.addWidget(LabeledWidget("Export File Type", self.attendance_eft_cb), alignment=Qt.AlignmentFlag.AlignCenter)
        ep_widget.addWidget(SeparatorLabel("Include Export Information"))
        ep_widget.addWidget(ei_widget)
        # --------------------------------------------------------------------------------------------------------------------------------
        
        main_widget.addWidget(SeparatorLabel("Period Border"))
        main_widget.addWidget(pb_widget)
        main_widget.addWidget(SeparatorLabel("Export Preferences"))
        main_widget.addWidget(ep_widget)
        
        main_widget.addStretch()
        
        return main_widget
    
    def _unsaved(self):
        if not self.__init:
            self._window.saved_state_changed.emit(True)
    
    def _make_lvl_cb_func(self, level_id: ID):
        def lvl_cb_func(state: bool):
            self._unsaved()
            
            for cls_cb in self.select_cb_dict[level_id][1].values():
                if state != cls_cb.isChecked():
                    cls_cb.click()
            
            if state:
                for lvl_cb, _ in self.select_cb_dict.values():
                    if lvl_cb != self.select_cb_dict[level_id] and not lvl_cb.isChecked():
                        break
                else:
                    if not self.select_all_cb.isChecked():
                        self.select_all_cb.click()
            else:
                if self.select_all_cb.isChecked():
                    self.select_all_cb.blockSignals(True)
                    self.select_all_cb.click()
                    self.select_all_cb.blockSignals(False)
        
        return lvl_cb_func
    
    def _make_cls_cb_func(self, level_id: ID, cls_id: CLASS_ID):
        def cls_cb_func(state: bool):
            self._unsaved()
            
            lvl_cb, cls_cbs = self.select_cb_dict[level_id]
            
            if state:
                for cls_cb in cls_cbs.values():
                    if cls_cb != cls_cbs[cls_id] and not cls_cb.isChecked():
                        break
                else:
                    if not lvl_cb.isChecked():
                        lvl_cb.click()
                
                if cls_id not in SCHOOL.settings.EXPORT_selected_classes[level_id]:
                    SCHOOL.settings.EXPORT_selected_classes[level_id].insert(list(self.select_cb_dict[level_id][1]).index(cls_id), cls_id)
            else:
                if lvl_cb.isChecked():
                    lvl_cb.blockSignals(True)
                    lvl_cb.click()
                    lvl_cb.blockSignals(False)
                
                if self.select_all_cb.isChecked():
                    self.select_all_cb.blockSignals(True)
                    self.select_all_cb.click()
                    self.select_all_cb.blockSignals(False)
                
                if cls_id in SCHOOL.settings.EXPORT_selected_classes[level_id]:
                    SCHOOL.settings.EXPORT_selected_classes[level_id].remove(cls_id)
            
            self.export_button.setDisabled(next((False for cls_ids in SCHOOL.settings.EXPORT_selected_classes.values() if cls_ids), True))
        
        return cls_cb_func
    
    def _make_teacher_cb_func(self, teacher_id: ID):
        def func(state: bool):
            self._unsaved()
            
            selected_teachers = SCHOOL.settings.EXPORT_class_attendance_settings.selected_teachers
            
            if state:
                if teacher_id not in selected_teachers:
                    selected_teachers.insert(list(self.cls_att_select_cb_dict).index(teacher_id), teacher_id)
            elif teacher_id in selected_teachers:
                    selected_teachers.remove(teacher_id)
            
            self.export_button.setDisabled(not selected_teachers)
        
        return func
    
    def _initGeometry(self):
        self.setMinimumSize(1200, 550)
        
        screen_geom = self.screen().geometry()
        
        self.setGeometry(int(screen_geom.width() / 2 - self.geometry().width() / 2), int(screen_geom.height() / 2 - self.geometry().height() / 2), self.geometry().width(), self.geometry().height())
    
    def _set_export_mode(self, mode: int):
        self._unsaved()
        
        SCHOOL.settings.EXPORT_timetable_export_theme.export_mode = mode
    
    def _set_timetable_export_theme(self):
        SCHOOL.settings.EXPORT_timetable_export_theme.cls_title_text_theme = self.cls_title_text_theme.text_theme()
        SCHOOL.settings.EXPORT_timetable_export_theme.ttbl_content_text_theme = self.ttbl_content_text_theme.text_theme()
        SCHOOL.settings.EXPORT_timetable_export_theme.ttbl_heading_text_theme = self.ttbl_heading_text_theme.text_theme()
        
        SCHOOL.settings.EXPORT_timetable_export_theme.ttbl_bg_color = self.ttbl_bg_color.currentColor()
        SCHOOL.settings.EXPORT_timetable_export_theme.ttbl_content_bg_color = self.ttbl_content_bg_color.currentColor()
        SCHOOL.settings.EXPORT_timetable_export_theme.ttbl_heading_bg_color = self.ttbl_heading_bg_color.currentColor()
        SCHOOL.settings.EXPORT_timetable_export_theme.break_bg_color = self.break_bg_color.currentColor()
        SCHOOL.settings.EXPORT_timetable_export_theme.border_color = self.border_color.currentColor()
        
        SCHOOL.settings.EXPORT_timetable_export_theme.horizontal_line_thickness = self.hlt_sb.value()
        SCHOOL.settings.EXPORT_timetable_export_theme.vertical_line_thickness = self.vlt_sb.value()
        
        if self.s_rb.isChecked():
            SCHOOL.settings.EXPORT_timetable_export_theme.export_mode = 0
        elif self.l_rb.isChecked():
            SCHOOL.settings.EXPORT_timetable_export_theme.export_mode = 1
        elif self.c_rb.isChecked():
            SCHOOL.settings.EXPORT_timetable_export_theme.export_mode = 2
    
    def _get_teacher_widget(self, teacher: Teacher, index: Optional[int] = None):
        t_cb = QCheckBox()
        t_cb.clicked.connect(self._make_teacher_cb_func(teacher.id))
        
        if index is None:
            self.cls_att_select_cb_dict[teacher.id] = t_cb
        else:
            tmp = list(self.cls_att_select_cb_dict.items())
            tmp.insert(index, (teacher.id, t_cb))
            
            self.cls_att_select_cb_dict.clear()
            self.cls_att_select_cb_dict.update(dict(tmp))
        
        t_widget = BaseWidget(QHBoxLayout)
        
        t_widget.addWidget(QLabel())
        t_widget.addStretch()
        t_widget.addWidget(t_cb)
        
        return t_widget
    
    def get_level_widget(self, cls_level: ClassLevel, index: Optional[int] = None):
        lvl_cb = QCheckBox()
        lvl_cb.clicked.connect(self._make_lvl_cb_func(cls_level.id))
        
        if index is None:
            self.select_cb_dict[cls_level.id] = lvl_cb, {}
        else:
            scd_lvl_list = list(self.select_cb_dict.items())
            scd_lvl_list.insert(index, (cls_level.id, (lvl_cb, {})))
            
            self.select_cb_dict.clear()
            self.select_cb_dict.update(dict(scd_lvl_list))
        
        cls_widget = BaseWidget()
        
        cls_lvl_widget = WidgetDropdown(f"<b style='font-size: 20px;'>{cls_level.name.full()}</b>", cls_widget)
        cls_lvl_widget.header.addWidget(lvl_cb)
        
        for cls in cls_level.classes.values():
            cls_widget.addWidget(self.get_cls_widget(cls))
        
        return cls_lvl_widget
    
    def get_cls_widget(self, cls: Class, index: Optional[int] = None):
        cls_cb = QCheckBox()
        cls_cb.clicked.connect(self._make_cls_cb_func(cls.level.id, cls.id))
        
        if index is None:
            self.select_cb_dict[cls.level.id][1][cls.id] = cls_cb
        else:
            scd_cls_list = list(self.select_cb_dict[cls.level.id][1].items())
            scd_cls_list.insert(index, (cls.id, cls_cb))
            
            self.select_cb_dict[cls.level.id][1].clear()
            self.select_cb_dict[cls.level.id][1].update(dict(scd_cls_list))
        
        c_widget = BaseWidget(QHBoxLayout)
        
        c_widget.addWidget(QLabel(f"<span style='font-size: 15px;'>{cls.name}</span>"))
        c_widget.addStretch()
        c_widget.addWidget(cls_cb)
        
        return c_widget
    
    def export_callback(self, path: str, file_type=None, a0=None):
        match self._export_state:
            case "TIMETABLE":
                self._set_timetable_export_theme()
                
                file_type = file_type or SCHOOL.settings.EXPORT_timetable_export_theme.export_file_type
                subject_count = str(max(cls_level.period_amount for cls_level in SCHOOL.class_levels.values()))
                
                html_style_replacements = dict(
                    cls_title_font_style=SCHOOL.settings.EXPORT_timetable_export_theme.cls_title_text_theme.stylesheet.replace(";", ";\n\t\t"),
                    ttbl_content_font_style=SCHOOL.settings.EXPORT_timetable_export_theme.ttbl_content_text_theme.stylesheet.replace(";", ";\n\t\t"),
                    weekday_text_font_style=SCHOOL.settings.EXPORT_timetable_export_theme.ttbl_heading_text_theme.stylesheet.replace(";", ";\n\t\t"),
                    
                    ttbl_bg_color=SCHOOL.settings.EXPORT_timetable_export_theme.ttbl_bg_color,
                    ttbl_content_bg_color=SCHOOL.settings.EXPORT_timetable_export_theme.ttbl_content_bg_color,
                    ttbl_heading_bg_color=SCHOOL.settings.EXPORT_timetable_export_theme.ttbl_heading_bg_color,
                    break_bg_color=SCHOOL.settings.EXPORT_timetable_export_theme.break_bg_color,
                    border_color=SCHOOL.settings.EXPORT_timetable_export_theme.border_color,
                    
                    border_horizontal_width=str(SCHOOL.settings.EXPORT_timetable_export_theme.horizontal_line_thickness),
                    border_vertical_width=str(SCHOOL.settings.EXPORT_timetable_export_theme.vertical_line_thickness)
                )
                
                if file_type == "JPG":
                    for surface, p in self.export_callback(path, "PNG", True):
                        img = surface.image.convert("RGB")
                        
                        img.save(p.strip().removesuffix(".png") + ".jpg", quality=100)
                else:
                    _l: list[tuple[_Surface, str]] = []
                    internal = a0 is not None and a0 == True
                    
                    if SCHOOL.settings.EXPORT_timetable_export_theme.export_mode == 0:
                        if file_type == "HTML":
                            body = ""
                            
                            for cls_level_id, cls_ids in SCHOOL.settings.EXPORT_selected_classes.items():
                                for cls_id in cls_ids:
                                    cls = SCHOOL.class_levels[cls_level_id].classes[cls_id]
                                    body += get_timetable_export_html_text(cls).format(**html_style_replacements)
                                
                            html = HTML_TEXT.format(title="School", body=body, subject_count=subject_count, **html_style_replacements)
                            
                            with open(path, "w") as file:
                                file.write(html)
                        elif file_type == "PNG":
                            surfs: list[_Surface] = []
                            
                            width = 0
                            height = 0
                            
                            for cls_level_id, cls_ids in SCHOOL.settings.EXPORT_selected_classes.items():
                                for cls_id in cls_ids:
                                    cls = SCHOOL.class_levels[cls_level_id].classes[cls_id]
                                    
                                    cls_surf = get_timetable_export_surface(cls)
                                    
                                    width = max(width, cls_surf.width)
                                    height += cls_surf.height
                                    
                                    surfs.append(cls_surf)
                            
                            screen = _Surface((width, height))
                            screen.fill("white")
                            
                            y = 0
                            for surf in surfs:
                                screen.blit(surf.image, (0, y))
                                
                                y += surf.height
                            
                            if internal:
                                _l.append((screen, path))
                            else:
                                screen.save(path)
                        elif file_type == "CSV":
                            output = StringIO()
                            writer = csv.writer(output)
                            
                            _first_added = False
                            
                            for cls_level_id, cls_ids in SCHOOL.settings.EXPORT_selected_classes.items():
                                cls_level = SCHOOL.class_levels[cls_level_id]
                                
                                for cls_id in cls_ids:
                                    cls = SCHOOL.class_levels[cls_level_id].classes[cls_id]
                                    
                                    if cls.id not in SCHOOL.settings.EXPORT_selected_classes:
                                        if _first_added:
                                            writer.writerow([])
                                        
                                        writer.writerow([f"{cls_level.name.full()} {cls.name}"])
                                        write_timetable_export_csv(writer, cls)
                                        
                                        _first_added = True
                            
                            with open(path, "w", newline="", encoding="utf-8") as file:
                                file.write(output.getvalue().strip())
                    elif SCHOOL.settings.EXPORT_timetable_export_theme.export_mode == 1:
                        if file_type == "HTML":
                            for cls_level_id, cls_ids in SCHOOL.settings.EXPORT_selected_classes.items():
                                cls_level = SCHOOL.class_levels[cls_level_id]
                                
                                body = ""
                                
                                for cls_id in cls_ids:
                                    cls = cls_level.classes[cls_id]
                                    body += get_timetable_export_html_text(cls).format(**html_style_replacements)
                                
                                html = HTML_TEXT.format(title=cls_level.name.full(), body=body, subject_count=subject_count, **html_style_replacements)
                                
                                with open(path + f"/{cls_level.name.full()}.html", "w") as file:
                                    file.write(html)
                        elif file_type == "PNG":
                            for cls_level_id, cls_ids in SCHOOL.settings.EXPORT_selected_classes.items():
                                cls_level = SCHOOL.class_levels[cls_level_id]
                                
                                surfs: list[_Surface] = []
                                
                                width = 0
                                height = 0
                                
                                for cls_id in cls_ids:
                                    cls = cls_level.classes[cls_id]
                                    
                                    cls_surf = get_timetable_export_surface(cls)
                                    
                                    width = max(width, cls_surf.width)
                                    height += cls_surf.height
                                    
                                    surfs.append(cls_surf)
                                
                                screen = _Surface((width, height))
                                screen.fill("white")
                                
                                y = 0
                                for surf in surfs:
                                    screen.blit(surf.image, (0, y))
                                    
                                    y += surf.height
                                
                                p = path + f"/{cls_level.name.full()}.png"
                                
                                if internal:
                                    _l.append((screen, p))
                                else:
                                    screen.save(p)
                        elif file_type == "CSV":
                            for cls_level_id, cls_ids in SCHOOL.settings.EXPORT_selected_classes.items():
                                cls_level = SCHOOL.class_levels[cls_level_id]
                                
                                output = StringIO()
                                writer = csv.writer(output)
                                
                                _first_added = False
                                
                                for cls_id in cls_ids:
                                    cls = cls_level.classes[cls_id]
                                    
                                    if _first_added:
                                        writer.writerow([])
                                    
                                    writer.writerow([f"{cls_level.name.full()} {cls.name}"])
                                    write_timetable_export_csv(writer, cls)
                                    
                                    _first_added = True
                                
                                with open(f"{path}/{cls_level.name.full()}.csv", "w", newline="", encoding="utf-8") as file:
                                    file.write(output.getvalue().strip())
                    elif SCHOOL.settings.EXPORT_timetable_export_theme.export_mode == 2:
                        if file_type == "HTML":
                            for cls_level_id, cls_ids in SCHOOL.settings.EXPORT_selected_classes.items():
                                cls_level = SCHOOL.class_levels[cls_level_id]
                                
                                for cls_id in cls_ids:
                                    cls = SCHOOL.class_levels[cls_level_id].classes[cls_id]
                                    
                                    body = get_timetable_export_html_text(cls).format(**html_style_replacements)
                                    html = HTML_TEXT.format(title=f"{cls_level.name.full()} {cls.name}", body=body, subject_count=subject_count, **html_style_replacements)
                                    
                                    with open(path + f"/{cls_level.name.full()} {cls.name}.html", "w") as file:
                                        file.write(html)
                        elif file_type == "PNG":
                            for cls_level_id, cls_ids in SCHOOL.settings.EXPORT_selected_classes.items():
                                cls_level = SCHOOL.class_levels[cls_level_id]
                                
                                for cls_id in cls_ids:
                                    cls = SCHOOL.class_levels[cls_level_id].classes[cls_id]
                                    
                                    p = path + f"/{cls_level.name.full()} {cls.name}.png"
                                    screen = get_timetable_export_surface(cls)
                                    
                                    if internal:
                                        _l.append((screen, p))
                                    else:
                                        screen.save(p)
                        elif file_type == "CSV":
                            for cls_level_id, cls_ids in SCHOOL.settings.EXPORT_selected_classes.items():
                                cls_level = SCHOOL.class_levels[cls_level_id]
                                
                                for cls_id in cls_ids:
                                    cls = SCHOOL.class_levels[cls_level_id].classes[cls_id]
                                    
                                    output = StringIO()
                                    writer = csv.writer(output)
                                    
                                    write_timetable_export_csv(writer, cls)
                                    
                                    with open(f"{path}/{cls_level.name.full()} {cls.name}.csv", "w", newline="", encoding="utf-8") as file:
                                        file.write(output.getvalue().strip())
                    
                    if internal:
                        return _l
            case "ATTENDANCE":
                if self._a0 == "SCHOOL":
                    file_type = SCHOOL.settings.EXPORT_attendance_settings.export_file_type
                    attendance_export_data = [(path, get_export_attendance_data(SCHOOL.attendance.attendance_data))]
                elif self._a0 == "CLASS":
                    file_type = SCHOOL.settings.EXPORT_class_attendance_settings.export_file_type
                    
                    attendance_export_data = ((f"{Path(path).as_posix()}/{t.name.full() if not SCHOOL.settings.EXPORT_class_attendance_settings.special_booleans[-1] else t_id}.{file_type.strip().lower()}", get_export_class_attendance_data(t.class_attendance)) for t_id in SCHOOL.settings.EXPORT_class_attendance_settings.selected_teachers if (t := SCHOOL.teachers[t_id]))
                else:
                    raise ValueError(f"Invalid export attendance: {self._a0}")
                
                def wrap(text: str, wrap_style: PropertySet):
                    return Paragraph(str(text), wrap_style)
                
                for file_path, (export_attendance_header, all_export_attendance_data) in attendance_export_data:
                    match file_type:
                        case "CSV":
                            output = StringIO()
                            writer = csv.writer(output)
                            
                            writer.writerow(export_attendance_header)
                            
                            for export_attendance_data in all_export_attendance_data:
                                exp_data = []
                                
                                for cell_value in export_attendance_data:
                                    if not isinstance(cell_value, tuple):
                                        exp_data.append(cell_value)
                                    else:
                                        _, cell_table = cell_value
                                        
                                        exp_data.append(" | ".join([f"({", ".join(v)})" for v in zip(*cell_table)]))
                                
                                writer.writerow(exp_data)
                            
                            with open(file_path, "w", newline="", encoding="utf-8") as file:
                                file.write(output.getvalue().strip())
                        case "DOCX":
                            doc = Document()
                            doc.add_heading("Attendance Data", level=1)
                            
                            table = doc.add_table(rows=1, cols=len(export_attendance_header))
                            table.style = "Table Grid"
                            
                            for i, header in enumerate(export_attendance_header):
                                table.rows[0].cells[i].text = str(header)
                            
                            for row_data in all_export_attendance_data:
                                cells = table.add_row().cells
                                
                                for i, value in enumerate(row_data):
                                    if not isinstance(value, tuple):
                                        if not isinstance(value, Path):
                                            cells[i].text = str(value)
                                        else:
                                            cells[i].paragraphs[0].add_run().add_picture(str(value), width=Inches(1.2), height=Inches(1.2))
                                    else:
                                        headers, inner_values = value
                                        
                                        inner_table = cells[i].add_table(rows=1, cols=len(headers))
                                        
                                        for j, header in enumerate(headers):
                                            inner_table.rows[0].cells[j].text = header
                                        
                                        for sub_value in zip(*inner_values):
                                            inner_cels = inner_table.add_row().cells
                                            
                                            for j, sub_value_row_data in enumerate(sub_value):
                                                inner_cels[j].text = sub_value_row_data
                            
                            doc.save(file_path)
                        case "PDF":
                            wrap_style = getSampleStyleSheet()["Normal"]
                            wrap_style.fontSize = 9
                            wrap_style.leading = 11
                            
                            processed_export_attendance_data = [export_attendance_header]
                            
                            for export_attendance_data in all_export_attendance_data:
                                processed_export_attendance_data.append([])
                                
                                for sub_export_attendance_data in export_attendance_data:
                                    if not isinstance(sub_export_attendance_data, tuple):
                                        processed_export_attendance_data[-1].append(
                                            wrap(sub_export_attendance_data, wrap_style)
                                            if not isinstance(sub_export_attendance_data, Path) else
                                            Image(str(sub_export_attendance_data), width=80, height=80)
                                        )
                                    else:
                                        sub_header, sub_sub_export_attendance_data = sub_export_attendance_data
                                        
                                        inner_sub_values = [[wrap(v, wrap_style) for v in value] for value in zip(*sub_sub_export_attendance_data)]
                                        
                                        inner_table = Table([[wrap(v, wrap_style) for v in sub_header]] + inner_sub_values)
                                        inner_table.setStyle(TableStyle([
                                            ("BACKGROUND", (0, 0), (-1, 0), colors.darkgrey),
                                            ("TEXTCOLOR", (0, 0), (-1, -1), 0.5, colors.white),
                                            ("FONTSIZE", (0, 0), (-1, -1), 8),
                                            ("GRID", (0, 0), (-1, -1), 1, colors.black)
                                        ]))
                                        
                                        processed_export_attendance_data[-1].append(inner_table)
                            
                            temp_table = Table(processed_export_attendance_data)
                            table_width, table_height = temp_table.wrap(0, 0)
                            
                            margin = 40
                            page_width, page_height = table_width + margin * 2, table_height + margin * 2
                            
                            pdf = SimpleDocTemplate(
                                file_path,
                                pagesize=(page_width, page_height),
                                leftMargin=margin,
                                rightMargin=margin,
                                topMargin=margin,
                                bottomMargin=margin,
                            )
                            table = Table(processed_export_attendance_data)
                            
                            table.setStyle(TableStyle([
                                ("BACKGROUND", (0, 0), (-1, 0), colors.black),
                                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                                ("GRID", (0, 0), (-1, -1), 1, colors.black),
                                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                                ("FONTSIZE", (0, 0), (-1, -1), 9)
                            ]))
                            
                            pdf.build([table])
        
        QMessageBox.information(self, "Export", "Export Successful")
    
    def exec(self):
        for lvl_index, (lvl_id, (_, cls_cbs)) in enumerate(self.select_cb_dict.copy().items()):
            if lvl_id in SCHOOL.class_levels:
                cls_level = SCHOOL.class_levels[lvl_id]
                lvl_widget: WidgetDropdown = self.sch_subject_selection_widget.indexWidget(lvl_index)
                
                lvl_widget.title_widget.setText(f"<b style='font-size: 20px;'>{cls_level.name.full()}</b>")
                
                cls_ids_copy = cls_cbs.copy()
                for cls_index, cls_id in enumerate(reversed(cls_ids_copy)):
                    index = len(cls_ids_copy) - cls_index - 1
                    
                    if cls_id not in cls_level.classes:
                        lvl_widget.widget.popWidget(index)
                        
                        cls_cbs.pop(cls_id)
                    else:
                        lvl_widget.widget.indexWidget(index).indexWidget(0).setText(f"<span style='font-size: 15px;'>{cls_level.classes[cls_id].name}</span>")
            else:
                self.select_cb_dict.pop(lvl_id)
                self.sch_subject_selection_widget.popWidget(lvl_index)
        
        for cls_level_index, (lvl_id, cls_level) in enumerate(SCHOOL.class_levels.items()):
            if lvl_id in self.select_cb_dict:
                for cls_index, (cls_id, cls) in enumerate(cls_level.classes.items()):
                    if cls_id not in self.select_cb_dict[lvl_id][1]:
                        lvl_widget: WidgetDropdown = self.sch_subject_selection_widget.indexWidget(lvl_index)
                        lvl_widget.widget.insertWidget(cls_index, self.get_cls_widget(cls, cls_index))
            else:
                self.sch_subject_selection_widget.insertWidget(cls_level_index, self.get_level_widget(cls_level, cls_level_index))
        
        for t_index, t_id in enumerate(self.cls_att_select_cb_dict.copy()):
            if t_id not in SCHOOL.teachers:
                self.cls_att_select_cb_dict.pop(t_id)
                self.teacher_selection_widget.popWidget(t_index)
            else:
                self.teacher_selection_widget.indexWidget(t_index).getChildren(QLabel)[0].setText(f"<span style='font-size: 15px;'>{"<br>".join(wrapify_text(SCHOOL.teachers[t_id].name.full(), 15))}</span>")
        
        for t_index, (t_id, teacher) in enumerate(SCHOOL.teachers.items()):
            if t_id not in self.cls_att_select_cb_dict:
                w = self._get_teacher_widget(teacher)
                w.getChildren(QLabel)[0].setText(f"<span style='font-size: 15px;'>{"<br>".join(wrapify_text(teacher.name.full(), 15))}</span>")
                
                self.teacher_selection_widget.insertWidget(t_index, w)
        
        return super().exec()
    
    def closeEvent(self, a0):
        self._set_timetable_export_theme()
        
        return super().closeEvent(a0)

# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------

HTML_EXPORT_STYLE = """
    body {{
        background: {ttbl_bg_color};
    }}
    
    .timetable {{
        display: grid;
        grid-template-columns: 100px repeat({subject_count}, 1fr);
        margin-bottom: 100px;
    }}
    
    .cls_title {{
        {cls_title_font_style}
    }}
    
    .ttbl_content {{
        background-color: {ttbl_content_bg_color};
        border-bottom: {border_horizontal_width}px solid {border_color};
        border-right: {border_vertical_width}px solid {border_color};
    }}
    .ttbl_content h3 {{
        {ttbl_content_font_style}
    }}
    
    .timing {{
        background-color: {ttbl_heading_bg_color};
        border-bottom: {border_horizontal_width}px solid {border_color};
        border-right: {border_vertical_width}px solid {border_color};
    }}
    .timing h3 {{
        {weekday_text_font_style}
    }}
    
    .weekday {{
        background-color: {ttbl_heading_bg_color};
        border-bottom: {border_horizontal_width}px solid {border_color};
        border-right: {border_vertical_width}px solid {border_color};
        border-left: {border_vertical_width}px solid {border_color};
    }}
    .weekday h3 {{
        {weekday_text_font_style}
    }}
    
    .break {{
        background-color: {break_bg_color};
        border-right: {border_vertical_width}px solid {border_color};
    }}
"""

HTML_TEXT = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>{{title}}</title>
        <style>
            {HTML_EXPORT_STYLE}
        </style>
    </head>
        <body>
            {{body}}
        </body>
    </html>
"""


FONTS: dict[int, ImageFont.FreeTypeFont] = {}
TTBL_X_MARGIN, TTBL_Y_MARGIN, TTBL_EXPORT_CELL_X_MARGIN, TTBL_EXPORT_CELL_Y_MARGIN = 100, 200, 20, 5


class _Rect:
    __slots__ = ("x", "y", "width", "height")

    def __init__(self, x, y, width, height):
        self.x = int(round(x))
        self.y = int(round(y))
        self.width = int(round(width))
        self.height = int(round(height))

    @property
    def left(self): return self.x
    @property
    def right(self): return self.x + self.width
    @property
    def top(self): return self.y
    @property
    def bottom(self): return self.y + self.height
    @property
    def centerx(self): return self.x + self.width / 2
    @property
    def centery(self): return self.y + self.height / 2
    @property
    def size(self): return self.width, self.height
    @property
    def topleft(self): return self.left, self.top
    @property
    def topright(self): return self.right, self.top
    @property
    def bottomleft(self): return self.left, self.bottom
    @property
    def bottomright(self): return self.right, self.bottom


class _TextSurface:
    __slots__ = ("image", "width", "height")

    def __init__(self, image):
        self.image = image
        self.width, self.height = image.size

    def get_width(self):
        return self.width

    def get_height(self):
        return self.height

    def get_rect(self, **kwargs):
        if "midleft" in kwargs:
            x, y = kwargs["midleft"]
            return _Rect(x, y - self.height / 2, self.width, self.height)
        if "center" in kwargs:
            x, y = kwargs["center"]
            return _Rect(x - self.width / 2, y - self.height / 2, self.width, self.height)
        if "midright" in kwargs:
            x, y = kwargs["midright"]
            return _Rect(x - self.width, y - self.height / 2, self.width, self.height)
        if "topleft" in kwargs:
            x, y = kwargs["topleft"]
            return _Rect(x, y, self.width, self.height)
        
        return _Rect(0, 0, self.width, self.height)


class _Surface:
    def __init__(self, size):
        self.image = PIL_Image.new("RGBA", (int(round(size[0])), int(round(size[1]))), (0, 0, 0, 0))
        self.draw = ImageDraw.Draw(self.image)

    def fill(self, color):
        self.draw.rectangle(
            (0, 0, self.image.width - 1, self.image.height - 1),
            fill=_rgba(color),
        )

    def blit(self, surface, rect_or_pos):
        image = surface.image if isinstance(surface, _TextSurface) else surface
        if isinstance(rect_or_pos, _Rect):
            pos = (rect_or_pos.x, rect_or_pos.y)
        else:
            pos = (int(round(rect_or_pos[0])), int(round(rect_or_pos[1])))
        self.image.alpha_composite(image, dest=pos)

    def save(self, *args, **kwargs):
        return self.image.save(*args, **kwargs)

    def __getattr__(self, name):
        return getattr(self.image, name)


def _rgba(color):
    if hasattr(color, "r") and hasattr(color, "g") and hasattr(color, "b"):
        return (
            color.r,
            color.g,
            color.b,
            getattr(color, "a", 255),
        )
    if isinstance(color, (tuple, list)):
        return tuple(color) if len(color) == 4 else (*color, 255)
    return color


def _font_path(family):
    family = str(family)
    candidates = [
        family,
        f"{family}.ttf",
        Path("C:/Windows/Fonts") / f"{family}.ttf",
        Path("C:/Windows/Fonts") / f"{family.replace(' ', '')}.ttf",
    ]

    for candidate in candidates:
        try:
            candidate = Path(candidate)
            if candidate.is_file():
                return str(candidate)
        except (OSError, TypeError):
            pass

    fallback = Path("C:/Windows/Fonts/arial.ttf")
    if fallback.is_file():
        return str(fallback)

    raise FileNotFoundError(
        f"Could not find font '{family}'. Use a font file path or an installed Windows font name."
    )


def _load_font(text_theme):
    key = id(text_theme)

    if key not in FONTS:
        FONTS[key] = ImageFont.truetype(
            _font_path(text_theme.family),
            int(text_theme.size),
        )

    return FONTS[key]

def _render_text(font, text, color):
    text = text or " "

    # Get the font's normal ascent/descent.
    ascent, descent = font.getmetrics()

    # Determine the actual bounding box of the glyphs.
    bbox = font.getbbox(text)

    left, top, right, bottom = bbox

    # Keep enough vertical space for the complete font metrics.
    width = max(1, right - left)
    height = max(1, ascent + descent)

    image = PIL_Image.new(
        "RGBA",
        (width, height),
        (0, 0, 0, 0),
    )

    draw = ImageDraw.Draw(image)

    # Position the text using the font's baseline rather than
    # aligning the bottom of individual glyph images.
    draw.text(
        (-left, ascent),
        text,
        font=font,
        fill=_rgba(color),
        anchor="ls",
    )
    
    return _TextSurface(image)


def _get_text(text_theme: TextTheme, text: str):
    font = _load_font(text_theme)

    if not text:
        return _render_text(font, text, text_theme.color)

    # Font metrics give us one consistent baseline for every character.
    ascent, descent = font.getmetrics()

    # Calculate the width of each character using the font's actual
    # advance width rather than the bounding-box width.
    char_widths = []

    for char in text:
        # getlength() is the proper glyph advance width.
        char_widths.append(font.getlength(char))
    
    # Total width including custom letter spacing.
    width = int(sum(char_widths) + text_theme.letter_spacing * (len(text) - 1))
    
    # Use the font metrics so descenders such as:
    # y, p, j, g, q
    # always have enough room.
    height = max(1, int(round(ascent + descent)))

    image = PIL_Image.new(
        "RGBA",
        (width, height),
        (0, 0, 0, 0),
    )

    draw = ImageDraw.Draw(image)

    # The baseline is exactly 'ascent' pixels from the top.
    baseline_y = ascent

    x = 0.0

    for index, char in enumerate(text):
        draw.text(
            (
                int(round(x)),
                baseline_y,
            ),
            char,
            font=font,
            fill=_rgba(text_theme.color),
            anchor="ls",
        )

        x += char_widths[index]

        if index < len(text) - 1:
            x += text_theme.letter_spacing

    return _TextSurface(image)

def _draw_rect(surface, color, rect):
    surface.draw.rectangle(
        (rect.left, rect.top, rect.right - 1, rect.bottom - 1),
        fill=_rgba(color),
    )


def _draw_line(surface, color, start, end, width=1):
    surface.draw.line(
        (
            int(round(start[0])), int(round(start[1])),
            int(round(end[0])), int(round(end[1])),
        ),
        fill=_rgba(color),
        width=max(1, int(round(width))),
    )

# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------

def get_timetable_export_surface(cls: Class):
    timetable = cls.timetable.table
    export_theme = SCHOOL.settings.EXPORT_timetable_export_theme
    
    _time_width = _get_text(export_theme.ttbl_heading_text_theme, "24:58 - 24:59").get_width()
    _cell_content_width = max(_get_text(export_theme.ttbl_content_text_theme, s.cls_name()).get_width() for s in SCHOOL.subjects.values())
    
    width = max(_cell_content_width, _time_width) + TTBL_EXPORT_CELL_X_MARGIN * 2
    height = max(FONTS[id(export_theme.ttbl_content_text_theme)].size, FONTS[id(export_theme.ttbl_heading_text_theme)].size) + TTBL_EXPORT_CELL_Y_MARGIN * 2
    title_width = max(_get_text(export_theme.ttbl_heading_text_theme, d).get_width() for d in cls.level.weekdays) + TTBL_EXPORT_CELL_X_MARGIN * 2
    
    ttbl_width = title_width + width * max(len(p) for p in timetable.values())
    ttbl_height = height * (len(timetable) + len(SCHOOL.settings.TIMETABLE_time_settings[cls.level.id]))
    
    x1 = TTBL_X_MARGIN / 2
    y1 = TTBL_Y_MARGIN / 2
    
    cls_title_surf = _get_text(export_theme.cls_title_text_theme, f"{cls.level.name.full()} {cls.name}")
    
    k_params = {}
    match export_theme.cls_title_text_theme.text_alignment:
        case "Left":
            k_params["midleft"] = x1, y1
        case "Center":
            k_params["center"] = ttbl_width / 2, y1
        case "Right":
            k_params["midright"] = x1 + ttbl_width, y1
    
    cls_title_rect = cls_title_surf.get_rect(**k_params)
    
    y2 = cls_title_rect.bottom
    
    screen = _Surface((ttbl_width + TTBL_X_MARGIN, ttbl_height + TTBL_Y_MARGIN + cls_title_rect.height))
    screen.fill(export_theme.ttbl_bg_color)
    
    screen.blit(cls_title_surf, cls_title_rect)
    
    _y = y2
    
    for col, (day, periods) in enumerate(timetable.items()):
        ttbl_weekday_text = _get_text(export_theme.ttbl_heading_text_theme, day)
        ttbl_weekday_rect = _Rect(x1, _y, title_width, height) ; _y += ttbl_weekday_rect.height
        
        if col == 0 and "Everyday" in SCHOOL.settings.TIMETABLE_time_settings[cls.level.id]:
            ttbl_time_x = ttbl_weekday_rect.right
            timetable_stamps = SCHOOL.settings.TIMETABLE_time_settings[cls.level.id]["Everyday"].get_timetable_stamps(cls.level.period_amount, cls.level.break_period)
            
            for row in range(len(periods)):
                if row == -1:
                    ttbl_time_rect = _Rect(ttbl_time_x - ttbl_weekday_rect.width, ttbl_weekday_rect.y, width, height)
                    
                    _draw_rect(screen, export_theme.ttbl_heading_bg_color, ttbl_time_rect)
                    _draw_line(screen, export_theme.border_color, ttbl_time_rect.topleft, ttbl_time_rect.bottomleft, export_theme.vertical_line_thickness)
                else:
                    ttbl_time_surf = _get_text(export_theme.ttbl_heading_text_theme, timetable_stamps[row])
                    ttbl_time_rect = _Rect(ttbl_time_x, ttbl_weekday_rect.y, width, height) ; ttbl_time_x += ttbl_time_rect.width
                    
                    ttbl_t_t_y = ttbl_time_rect.centery - ttbl_time_surf.get_height() / 2
                    match export_theme.ttbl_heading_text_theme.text_alignment:
                        case "Left":
                            ttbl_t_t_x = ttbl_time_rect.left
                        case "Center":
                            ttbl_t_t_x = ttbl_time_rect.centerx - ttbl_time_surf.get_width() / 2
                        case "Right":
                            ttbl_t_t_x = ttbl_time_rect.right - ttbl_time_surf.get_width() - export_theme.vertical_line_thickness
                    
                    ttbl_time_text_rect = _Rect(ttbl_t_t_x + (export_theme.vertical_line_thickness if (row != 0 and periods[row - 1].id == BreakPeriod.id) or row == 0 else 0), ttbl_t_t_y, ttbl_time_rect.width, ttbl_time_rect.height)
                    
                    _draw_rect(screen, export_theme.ttbl_heading_bg_color, ttbl_time_rect)
                    screen.blit(ttbl_time_surf, ttbl_time_text_rect)
                    
                    _draw_line(screen, export_theme.border_color, ttbl_time_rect.topleft, ttbl_time_rect.bottomleft, export_theme.vertical_line_thickness)
                    if row == len(periods) - 1:
                        _draw_line(screen, export_theme.border_color, ttbl_time_rect.topright, ttbl_time_rect.bottomright, export_theme.vertical_line_thickness)
                
                _draw_line(screen, export_theme.border_color, ttbl_time_rect.topleft, ttbl_time_rect.topright, export_theme.horizontal_line_thickness)
            
            ttbl_weekday_rect.y = _y
            _y += ttbl_weekday_rect.height
        
        if day in SCHOOL.settings.TIMETABLE_time_settings[cls.level.id]:
            ttbl_time_x = ttbl_weekday_rect.right
            timetable_stamps = SCHOOL.settings.TIMETABLE_time_settings[cls.level.id][day].get_timetable_stamps(cls.level.period_amount, cls.level.break_period)
            
            for row in range(-1, len(periods)):
                if row == -1:
                    ttbl_time_rect = _Rect(ttbl_time_x - ttbl_weekday_rect.width, ttbl_weekday_rect.y, width, height)
                    
                    _draw_rect(screen, export_theme.ttbl_heading_bg_color, ttbl_time_rect)
                    _draw_line(screen, export_theme.border_color, ttbl_time_rect.topleft, ttbl_time_rect.bottomleft, export_theme.vertical_line_thickness)
                else:
                    ttbl_time_surf = _get_text(export_theme.ttbl_heading_text_theme, timetable_stamps[row])
                    ttbl_time_rect = _Rect(ttbl_time_x, ttbl_weekday_rect.y, width, height) ; ttbl_time_x += ttbl_time_rect.width
                    
                    ttbl_t_t_y = ttbl_time_rect.centery - ttbl_time_surf.get_height() / 2
                    match export_theme.ttbl_heading_text_theme.text_alignment:
                        case "Left":
                            ttbl_t_t_x = ttbl_time_rect.left
                        case "Center":
                            ttbl_t_t_x = ttbl_time_rect.centerx - ttbl_time_surf.get_width() / 2
                        case "Right":
                            ttbl_t_t_x = ttbl_time_rect.right - ttbl_time_surf.get_width() - export_theme.vertical_line_thickness
                    
                    ttbl_time_text_rect = _Rect(ttbl_t_t_x + (export_theme.vertical_line_thickness if (row != 0 and periods[row - 1].id == BreakPeriod.id) or row == 0 else 0), ttbl_t_t_y, ttbl_time_rect.width, ttbl_time_rect.height)
                    
                    _draw_rect(screen, export_theme.ttbl_heading_bg_color, ttbl_time_rect)
                    screen.blit(ttbl_time_surf, ttbl_time_text_rect)
                    
                    _draw_line(screen, export_theme.border_color, ttbl_time_rect.topleft, ttbl_time_rect.bottomleft, export_theme.vertical_line_thickness)
                    
                    if row == len(periods) - 1:
                        _draw_line(screen, export_theme.border_color, ttbl_time_rect.topright, ttbl_time_rect.bottomright, export_theme.vertical_line_thickness)
                
                _draw_line(screen, export_theme.border_color, ttbl_time_rect.topleft, ttbl_time_rect.topright, export_theme.horizontal_line_thickness)
            
            ttbl_weekday_rect.y = _y
            _y += ttbl_weekday_rect.height
        
        match export_theme.ttbl_heading_text_theme.text_alignment:
            case "Left":
                ttbl_t_x = ttbl_weekday_rect.left
            case "Center":
                ttbl_t_x = ttbl_weekday_rect.centerx - ttbl_weekday_text.get_width() / 2
            case "Right":
                ttbl_t_x = ttbl_weekday_rect.right - ttbl_weekday_text.get_width() - export_theme.vertical_line_thickness
        
        ttbl_t_y = ttbl_weekday_rect.centery - ttbl_weekday_text.get_height() / 2
        
        ttbl_title_text_rect = _Rect(ttbl_t_x, ttbl_t_y, ttbl_weekday_rect.width, ttbl_weekday_rect.height)
        
        _draw_rect(screen, export_theme.ttbl_heading_bg_color, ttbl_weekday_rect)
        screen.blit(ttbl_weekday_text, ttbl_title_text_rect)
        
        _draw_line(screen, export_theme.border_color, ttbl_weekday_rect.topleft, ttbl_weekday_rect.topright, export_theme.horizontal_line_thickness)
        _draw_line(screen, export_theme.border_color, ttbl_weekday_rect.topleft, ttbl_weekday_rect.bottomleft, export_theme.vertical_line_thickness)
        
        if col == len(timetable) - 1:
            _draw_line(screen, export_theme.border_color, ttbl_weekday_rect.bottomleft, ttbl_weekday_rect.bottomright, export_theme.horizontal_line_thickness)
        
        _x = ttbl_weekday_rect.right
        for row, subject in enumerate(periods):
            ttbl_subject_rect = _Rect(_x, ttbl_weekday_rect.y, width, height) ; _x += ttbl_subject_rect.width
            
            if subject.id == BreakPeriod.id:
                _draw_rect(screen, export_theme.break_bg_color, ttbl_subject_rect)
                
                _draw_line(screen, export_theme.border_color if col == 0 else export_theme.break_bg_color, ttbl_subject_rect.topleft, ttbl_subject_rect.topright, export_theme.horizontal_line_thickness)
                
                _draw_line(screen, export_theme.border_color, ttbl_subject_rect.topright, ttbl_subject_rect.bottomright, export_theme.vertical_line_thickness)
                _draw_line(screen, export_theme.border_color, ttbl_subject_rect.topleft, ttbl_subject_rect.bottomleft, export_theme.vertical_line_thickness)
                
                if col == len(timetable) - 1:
                    _draw_line(screen, export_theme.border_color, ttbl_subject_rect.bottomleft, ttbl_subject_rect.bottomright, export_theme.horizontal_line_thickness)
                
                if col != 0 and day in SCHOOL.settings.TIMETABLE_time_settings[cls.level.id]:
                    _draw_line(screen, export_theme.border_color, ttbl_subject_rect.topleft, ttbl_subject_rect.topright, export_theme.horizontal_line_thickness)
            else:
                ttbl_subject_text_surf = _get_text(export_theme.ttbl_content_text_theme, subject.cls_name() if subject.id != FreePeriod.id else "")
                
                match export_theme.ttbl_content_text_theme.text_alignment:
                    case "Left":
                        ttbl_s_x = ttbl_subject_rect.left
                    case "Center":
                        ttbl_s_x = ttbl_subject_rect.centerx - ttbl_subject_text_surf.get_width() / 2
                    case "Right":
                        ttbl_s_x = ttbl_subject_rect.right - ttbl_subject_text_surf.get_width() - export_theme.vertical_line_thickness
                
                ttbl_s_y = ttbl_subject_rect.centery - ttbl_subject_text_surf.get_height() / 2
                
                ttbl_subject_text_rect = _Rect(ttbl_s_x + (export_theme.vertical_line_thickness if (row != 0 and periods[row - 1].id == BreakPeriod.id) or row == 0 else 0), ttbl_s_y, ttbl_subject_rect.width, ttbl_subject_rect.height)
                
                _draw_rect(screen, export_theme.ttbl_content_bg_color, ttbl_subject_rect)
                screen.blit(ttbl_subject_text_surf, ttbl_subject_text_rect)
                
                _draw_line(screen, export_theme.border_color, ttbl_subject_rect.topleft, ttbl_subject_rect.topright, export_theme.horizontal_line_thickness)
                _draw_line(screen, export_theme.border_color, ttbl_subject_rect.topleft, ttbl_subject_rect.bottomleft, export_theme.vertical_line_thickness)
                if row == len(periods) - 1:
                    _draw_line(screen, export_theme.border_color, ttbl_subject_rect.topright, ttbl_subject_rect.bottomright, export_theme.vertical_line_thickness)
                if col == len(timetable) - 1:
                    _draw_line(screen, export_theme.border_color, ttbl_subject_rect.bottomleft, ttbl_subject_rect.bottomright, export_theme.horizontal_line_thickness)
    
    return screen

def get_timetable_export_html_text(cls: Class):
    timetable = cls.timetable.table
    timings = SCHOOL.settings.TIMETABLE_time_settings[cls.level.id]
    
    ttbl_text = '<div class="ttbl_content" style="background-color: {ttbl_bg_color};"><h3></h3></div>'
    
    if "Everyday" in timings:
        ttbl_text += "".join([
            f'<div class="timing" style="border-top: {{border_horizontal_width}}px solid {{border_color}};"><h3>{t_stamp}</h3></div>'
            for t_stamp in
            timings["Everyday"].get_timetable_stamps(cls.level.period_amount, cls.level.break_period)
        ])
    
    ttbl_text += "\n\t\t\t"
    
    weekdays = list(timetable)
    
    for day, periods in timetable.items():
        if day in timings:
            ttbl_text += f'<div class="weekday"><h3></h3></div>'
            ttbl_text += "".join([
                f'<div class="timing"{' style="border-top: {border_horizontal_width}px solid {border_color};"' if subject.id == BreakPeriod.id else ''}><h3>{t_stamp}</h3></div>'
                for t_stamp in
                timings[day].get_timetable_stamps(cls.level.period_amount, cls.level.break_period)
            ])
            
            ttbl_text += "\n\t\t\t"
        
        ttbl_text += f'<div class="weekday"><h3>{day}</h3></div>'
        
        for subject in periods:
            ttbl_text += (
                f'<div class="break"{' style="border-bottom: {border_horizontal_width}px solid {border_color};"' if weekdays.index(day) == len(weekdays) - 1 else ''}><h3></h3></div>'
                if subject and subject.id == BreakPeriod.id else
                (f'<div class="ttbl_content"><h3>{"" if subject.id == FreePeriod.id else subject.cls_name()}</h3></div>')
            )
        
        ttbl_text += "\n\t\t\t"
    
    return f"""
        <h2 class="cls_title">{cls.level.name.full()} {cls.name}</h2>
        <div class="timetable">
            {ttbl_text}
        </div>
    """

def write_timetable_export_csv(writer, cls: Class):
    timetable = cls.timetable.table
    timings = SCHOOL.settings.TIMETABLE_time_settings[cls.level.id]
    
    if "Everyday" in timings:
        writer.writerow([""] + timings["Everyday"].get_timetable_stamps(cls.level.period_amount, cls.level.break_period))
    
    for day, periods in timetable.items():
        if day in timings:
            writer.writerow([""] + timings[day].get_timetable_stamps(cls.level.period_amount, cls.level.break_period))
        
        writer.writerow([day] + [(subject.name.full() if subject.id != FreePeriod.id else "") for subject in periods])

# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------

def get_export_attendance_data(attendance_entries: list[AttendanceEntry]):
    att_settings = SCHOOL.settings.EXPORT_attendance_settings
    
    start_window = att_settings.start_limit_period
    end_window = att_settings.end_limit_period
    
    include_ID, use_abbreviation, duty_information, punctuality_score, attendance_sn, include_img_path, class_attendance_information = att_settings.special_booleans
    
    headers = ["Name" if not use_abbreviation else "Name (Abbreviation)", "Date", "Status"]
    
    if include_img_path:
        headers.insert(1, "Image")
    
    if attendance_sn:
        headers.insert(0, "Attendance S/N")
    
    if include_ID:
        headers.insert(0, "ID")
    
    if punctuality_score:
        headers.insert(-1, "Punctuality Score")
    
    if duty_information:
        headers.insert(-1, "Duties")
    
    if class_attendance_information:
        headers.append("Class Attendance")
    
    export_entries = []
    
    for entry in attendance_entries:
        if start_window and end_window:
            valid = start_window.in_seconds() <= entry.period.in_seconds() <= end_window.in_seconds()
        elif start_window:
            valid = entry.period.in_seconds() >= start_window.in_seconds()
        elif end_window:
            valid = entry.period.in_seconds() <= end_window.in_seconds()
        else:
            valid = True
        
        if not valid:
            continue
        
        data = [entry.staff.name.full() if not entry.staff.name.abbrev or not use_abbreviation else entry.staff.name.abbrev, str(entry.period), "Check In" if entry.is_check_in else "Check Out"]
        
        if include_img_path:
            data.insert(1, Path(entry.staff.img_path))
        
        if attendance_sn:
            data.insert(0, entry.staff.attendance.index(entry) + 1)
        
        if include_ID:
            data.insert(0, entry.staff.id)
        
        if punctuality_score:
            if isinstance(entry.staff, Prefect):
                att_t_settings = SCHOOL.attendance.prefect_attendance_time_settings
            elif isinstance(entry.staff, Teacher):
                att_t_settings = SCHOOL.attendance.teacher_attendance_time_settings
            
            if entry.is_check_in:
                c_time = att_t_settings.check_in_time
                cbim = att_t_settings.check_in_border_interval_minutes
            else:
                c_time = att_t_settings.check_out_time
                cbim = att_t_settings.check_out_border_interval_minutes
            
            data.insert(-1, round(((c_time.in_minutes() - entry.period.time.in_minutes()) / cbim) + 1, 4))
        
        if duty_information:
            if isinstance(entry.staff, Prefect):
                duties = [entry.period.day], [entry.staff.duties.get(entry.period.day, [])]
            elif isinstance(entry.staff, Teacher):
                duties = ["Class", "Subject", "Period"], [[], [], []]
                
                for s_id, subject in entry.staff.subjects.items():
                    for cls in subject.classes.values():
                        if entry.period.day in cls.timetable.table:
                            if s_id in cls.subjects and next((s for s in cls.timetable.table[entry.period.day] if s.id not in (FreePeriod.id, BreakPeriod.id) and s.id == s_id), None):
                                if cls.subjects[s_id].teacher is not None and cls.subjects[s_id].teacher.id == entry.staff.id:
                                    for i, s in enumerate(cls.timetable.table[entry.period.day]):
                                        if s.id not in (FreePeriod.id, BreakPeriod.id) and s.id == s_id:
                                            class_category, subj_category, period_category = duties[1]
                                            
                                            class_category.append(f"{cls.level.name.full()} {cls.name}")
                                            subj_category.append(subject.name.full())
                                            period_category.append(f"{positionify(i + 1)} period")
                            else:
                                for comb_s_id, comb_s in cls.subjects.items():
                                    if isinstance(comb_s, CombinedSubject) and next((s for s in cls.timetable.table[entry.period.day] if s.id not in (FreePeriod.id, BreakPeriod.id) and s.id == comb_s_id), None) and s_id in comb_s.classes and next((s_s for s_s in comb_s.subjects if s_s.id == s_id and s_s.teacher is not None and s_s.teacher.id == entry.staff.id), None):
                                        for i, s in enumerate(cls.timetable.table[entry.period.day]):
                                            if s.id not in (FreePeriod.id, BreakPeriod.id) and s.id == comb_s_id:
                                                class_category, subj_category, period_category = duties[1]
                                                
                                                class_category.append(f"{cls.level.name.full()} {cls.name}")
                                                subj_category.append(subject.name.full())
                                                period_category.append(f"{positionify(i + 1)} period")
            
            data.insert(-1, duties)
        
        export_entries.append(data)
    
    return headers, export_entries

def get_export_class_attendance_data(attendance_entries: list[tuple[AttendanceEntry, Class, int, int]]):
    att_settings = SCHOOL.settings.EXPORT_class_attendance_settings
    
    start_window = att_settings.start_limit_period
    end_window = att_settings.end_limit_period
    
    include_in_between_times, include_punctuality_score, _ = att_settings.special_booleans
    
    class_attendance_data = []
    class_attendance = ["Class", "Periods", "Check-In Time", "Check-Out Time"], class_attendance_data
    
    if include_in_between_times:
        class_attendance[0].append("In-Between Times")
    
    if include_punctuality_score:
        class_attendance[0].append("Check-In Punctuality Score")
        class_attendance[0].append("Check-Out Punctuality Score")
    
    for att, cls, period_index, period_amt in attendance_entries:
        class_attendance_data.append([])
        
        cin_interval_max = SCHOOL.attendance.teacher_class_attendance_time_settings.check_in_border_interval_minutes
        cout_interval_max = SCHOOL.attendance.teacher_class_attendance_time_settings.check_out_border_interval_minutes
        
        time_setting = SCHOOL.settings.TIMETABLE_time_settings[cls.level.id].get(att.period.day, SCHOOL.settings.TIMETABLE_time_settings[cls.level.id]["Everyday"])
        time_stamps = time_setting.get_time_stamps(len(cls.timetable.table[att.period.day]), next(i + 1 for i, s in enumerate(cls.timetable.table[att.period.day]) if s.id == BreakPeriod.id))
        
        if start_window and end_window:
            valid = start_window.in_seconds() <= att.period.in_seconds() <= end_window.in_seconds()
        elif start_window:
            valid = att.period.in_seconds() >= start_window.in_seconds()
        elif end_window:
            valid = att.period.in_seconds() <= end_window.in_seconds()
        else:
            valid = True
        
        if not valid:
            continue
        
        periods_text = ", ".join([f"{positionify(period_index + i + 1)} period" for i in range(period_amt)])
        if (r_index := periods_text.rfind(", ")) != -1:
            periods_text = list(periods_text)
            periods_text[r_index] = " and"
            periods_text = "".join(periods_text)
        
        class_attendance_data[-1].append(f"{cls.level.name.full()} {cls.name}")
        class_attendance_data[-1].append(periods_text)
        class_attendance_data[-1].append(str(att.period.time))
        class_attendance_data[-1].append(str(att.extras[-1]) if att.extras else "Nil")
        
        if include_in_between_times:
            in_btw_times = ", ".join([str(t) for t in att.extras[:-1]]) if att.extras and att.extras[:-1] else "Nil"
            if (r_index := in_btw_times.rfind(", ")) != -1:
                in_btw_times = list(in_btw_times)
                in_btw_times[r_index] = " and "
                in_btw_times = "".join(in_btw_times)
            
            class_attendance_data[-1].append(in_btw_times)
        
        if include_punctuality_score:
            class_attendance_data[-1].append(str((att.period.time.in_minutes() - time_stamps[period_index].in_minutes()) / cin_interval_max + 1))
            class_attendance_data[-1].append(str((att.extras[-1].in_minutes() - time_stamps[period_index + period_amt].in_minutes()) / cout_interval_max + 1) if att.extras else "Nil")
    
    return class_attendance

# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------


