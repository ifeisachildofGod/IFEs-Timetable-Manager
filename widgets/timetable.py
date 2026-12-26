
from time import perf_counter

from imports import *

from .base import *
from utils import Thread
from theme import THEME_MANAGER

from .user_interface import *


class CustomTimetableMenu(QMenu):
    def mousePressEvent(self, a0):
        action = self.actionAt(a0.pos())
        
        if action:
            data = {}
            
            data["left-button"] = a0.button() == Qt.MouseButton.LeftButton
            data["middle-button"] = a0.button() == Qt.MouseButton.MiddleButton
            data["right-button"] = a0.button() == Qt.MouseButton.RightButton
            
            action.setData(data)
        
        super().mousePressEvent(a0)

class UnMouseableOverlay(BaseWidget):
    def __init__(self, parent: BaseWidget, editor: "SchoolTimetableEditor"):
        super().__init__(parent=parent)
        
        self.editor = editor
        self.rects: list[tuple[Class, str, int, QColor, Subject | CombinedSubject]] = []
        
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setStyleSheet("background-color: transparent")
        
        self.hide()
        self.raise_()
    
    def paintEvent(self, a0):
        painter = QPainter(self)
        
        for cls, day, row, color, subject in self.rects:
            col = list(SCHOOL.class_levels[cls.level.id].weekdays).index(day)
            ttbl_rect = self.get_class_timetable_rect(cls)
            
            rect = self.get_class_timetable_cell_rect(ttbl_rect, cls, row, col)
            
            painter.setBrush(color)
            painter.drawRoundedRect(rect, 3, 3)
            
            if subject is not None:
                painter.setPen(QPen(QColor("black" if (color.red() + color.green() + color.blue()) / 3 > 150 else "white"), 4))
                painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, subject.name.short())
    
    def setVisibilityState(self, visible):
        if visible:
            self.setGeometry(self.editor.central_widget.rect())
            self.update()
            self.show()
        else:
            self.hide()
    
    def get_class_timetable_rect(self, cls: Class):
        lvl_widg = self.editor.classes_widget[cls.level.id][0]
        widg = self.editor.classes_widget[cls.level.id][1][cls.id]
        cls_ttbl = self.editor.timetable_widgets[cls.level.id][cls.id]
        
        calc_x = lvl_widg.x() + widg.x() + cls_ttbl.x() + self.editor.scroll_widget.x() + self.editor.central_widget.x() + cls_ttbl.verticalHeader().width()
        calc_y = lvl_widg.y() + widg.y() + cls_ttbl.y() + self.editor.scroll_widget.y() + self.editor.central_widget.y() + cls_ttbl.horizontalHeader().height() + self.editor.settings_widget.rect().height()
        
        return QRect(calc_x, calc_y - 22, cls_ttbl.rect().width() - cls_ttbl.verticalHeader().width(), cls_ttbl.rect().height() - cls_ttbl.horizontalHeader().height())
    
    def get_class_timetable_cell_rect(self, rect: QRect, cls: Class, row: int, col: int):
        x_max = len(SCHOOL.class_levels[cls.level.id].weekdays)
        y_max = cls.level.period_amount
        
        cell_width = rect.width() / x_max
        cell_height = rect.height() / y_max
        cell_x = rect.x() + col * cell_width
        cell_y = rect.y() + row * cell_height
        
        return QRectF(cell_x, cell_y, cell_width, cell_height)


class ClashOverlay(UnMouseableOverlay):
    def __init__(self, parent, editor):
        super().__init__(parent, editor)
        
        self.colors = QColor.colorNames()
        
        for c in ['aliceblue', 'antiquewhite', 'aqua', 'aquamarine', 'azure', 'beige', 'bisque', "pink", "transparent"]:
            self.colors.remove(c)
    
    def paintEvent(self, a0):
        painter = QPainter(self)
        
        clash_rects: list[tuple[QColor, list[tuple[QRectF, Subject | CombinedSubject, tuple[str, int]]]]] = []
        positions_connections_alignment_mappings = {}
        
        for ((day, row), (s_id, _)), classes in SCHOOL.detect_clashes().items():
            clash_rects.append([None, []])
            
            for cls in classes:
                ttbl_rect = self.get_class_timetable_rect(cls)
                
                col = list(SCHOOL.class_levels[cls.level.id].weekdays).index(day)
                positions_connections_alignment_mappings[day] = 0
                
                clash_rects[-1][1].append((self.get_class_timetable_cell_rect(ttbl_rect, cls, row, col), SCHOOL.subjects[s_id], day))
            
            cls_index = list(classes[0].level.classes).index(classes[0].id)
            
            col = list(SCHOOL.class_levels[classes[0].level.id].weekdays).index(day)
            x_max = len(SCHOOL.class_levels[classes[0].level.id].weekdays)
            
            clash_rects[-1][0] = QColor(self.colors[(row * x_max + col + cls_index) % len(self.colors)])
        
        for color, rects_data in clash_rects:
            d = rects_data[0][2]
            
            index = positions_connections_alignment_mappings[d]
            i_mod = index % 2
            
            offset_factor = ((index + 1) // 2) * (i_mod * 2 - 1)
            offset = QPointF(painter.pen().width() * 2 * offset_factor, 0)
            
            for i, (rect, subject, day) in enumerate(rects_data):
                painter.setPen(QPen(color, 6))
                
                if i < len(rects_data) - 1:
                    rect2 = rects_data[i + 1][0]
                    
                    p1 = rect.center() + offset
                    p2 = rect2.center() + offset
                    
                    painter.drawLine(p1, p2)
                    
                    painter.drawLine(rect.center(), p1)
                    painter.drawLine(rect2.center(), p2)
                
                painter.setBrush(color)
                painter.drawRoundedRect(rect, 5, 5)
                
                painter.setPen(QPen(QColor("black" if (color.red() + color.green() + color.blue()) / 3 > 150 else "white"), 4))
                painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, subject.cls_name())
            
            positions_connections_alignment_mappings[d] += 1
        
        return super().paintEvent(a0)

class IslandOverlay(UnMouseableOverlay):
    def paintEvent(self, a0):
        painter = QPainter(self)
        
        for cls_id, (cls_level, islands) in SCHOOL.detect_islands().items():
            cls = cls_level.classes[cls_id]
            ttbl_rect = self.get_class_timetable_rect(cls)
            
            for s_id, day, row in islands:
                col = list(SCHOOL.class_levels[cls_level.id].weekdays).index(day)
                
                island_rect = self.get_class_timetable_cell_rect(ttbl_rect, cls, row, col)
                
                painter.setBrush(QColor(THEME_MANAGER.process_stylesheet("{fg1}")))
                painter.drawRoundedRect(island_rect, 5, 5)
                
                painter.setPen(QColor(THEME_MANAGER.process_stylesheet("{primary_text}")))
                painter.drawText(island_rect, Qt.AlignmentFlag.AlignCenter, SCHOOL.subjects[s_id].cls_name())
        
        return super().paintEvent(a0)

class ClashDisplayDialog(BaseDialogWidget):
    def __init__(self, editor: "SchoolTimetableEditor"):
        super().__init__("Clashes", BaseScrollWidget)
        
        self.editor = editor
        self.setFixedSize(500, 300)
        
        self.main_teacher_widgets: dict[ID, WidgetDropdown] = {}
        self.subjects_widgets: dict[ID, dict[ID, WidgetDropdown]] = {}
        self.classes_widgets: dict[ID, dict[ID, dict[str, LabeledField]]] = {}
    
    def make_go_to_clash(self, cls: Class, day: str, row: int, subject_id: ID):
        def func():
            self.close()
            
            QTimer.singleShot(100, self.editor.goto_timetable_items(cls, [(day, row)], subject_id))
        
        return func
    
    def exec(self):
        self.main_teacher_widgets.clear()
        self.subjects_widgets.clear()
        self.classes_widgets.clear()
        
        self.getWidget().clearLayout()
        
        for ((day, row), (s_id, t_id)), classes in SCHOOL.detect_clashes().items():
            for cls in classes:
                subject = SCHOOL.subjects[s_id]
                teacher = SCHOOL.teachers[t_id]
                
                if t_id not in self.main_teacher_widgets:
                    self.main_teacher_widgets[t_id] = WidgetDropdown(teacher.name.full(), BaseWidget())
                    self.addWidget(self.main_teacher_widgets[t_id])
                    
                    self.subjects_widgets[t_id] = {}
                    self.classes_widgets[t_id] = {}
                
                if s_id not in self.subjects_widgets[t_id]:
                    self.subjects_widgets[t_id][s_id] = WidgetDropdown(subject.name.full(), BaseWidget())
                    self.main_teacher_widgets[t_id].widget.addWidget(self.subjects_widgets[t_id][s_id])
                    
                    self.classes_widgets[t_id][s_id] = {}
                
                pos = f"{day}, Period {row + 1}"
                
                if pos not in self.classes_widgets[t_id][s_id]:
                    self.classes_widgets[t_id][s_id][pos] = LabeledField(pos, BaseWidget())
                    self.subjects_widgets[t_id][s_id].widget.addWidget(self.classes_widgets[t_id][s_id][pos])
                
                cls_label = CustomLabel(f"<span style='font-size: 30px; text-spacing: 2px;'>{cls.level.name.full()} {cls.name}</span>")
                cls_label.setProperty("class", "Link2")
                cls_label.clicked.connect(self.make_go_to_clash(cls, day, row, s_id))
                cls_label.setCursor(Qt.CursorShape.PointingHandCursor)
                
                self.classes_widgets[t_id][s_id][pos].inner_widget.addWidget(cls_label, alignment=Qt.AlignmentFlag.AlignCenter)
        
        self.addStretch()
        
        return super().exec()


class CombinationEditor(BaseWidget):
    def __init__(self, editor: SchoolTimetableEditor, class_level: ClassLevel):
        super().__init__()
        
        self.__init = True
        
        self.setFixedHeight(400)
        
        self.editor = editor
        self.class_level = class_level
        
        self.combo_box_widgets: list[dict[str, list[QComboBox]]] = []
        self.subject_cancel_button_widgets: list[dict[str, list[QPushButton]]] = []
        self.add_new_buttons: list[tuple[QPushButton, QPushButton]] = []
        
        self.sets_widget = BaseScrollWidget()
        self.sets_widget.setSpacing(15)
        self.sets_widget.addStretch()
        
        add_set_pb = QPushButton("Add Set")
        add_set_pb.clicked.connect(lambda: self.make_combination_set())
        
        self.addWidget(self.sets_widget)
        self.addWidget(add_set_pb, alignment=Qt.AlignmentFlag.AlignRight)
        
        self._add_init = True
        self.__allow_index_change = True
        
        _temp_combined_stuff = []
        for index, (subjects, classes) in enumerate(SCHOOL.gen_data.combined_subjects[self.class_level.id]):
            self.make_combination_set(_temp_combined_stuff)
            
            for i, cls_id in enumerate(classes):
                _, class_pb = self.add_new_buttons[index]
                class_pb.click()
                
                cb = self.combo_box_widgets[index]["classes"][i]
                cb.setCurrentIndex(next(j for j in range(cb.count()) if cls_id == cb.itemData(j)))
            
            for i, subj_id in enumerate(subjects):
                subject_pb, _ = self.add_new_buttons[index]
                subject_pb.click()
            
                cb = self.combo_box_widgets[index]["subjects"][i]
                cb.setCurrentIndex(next(j for j in range(cb.count()) if subj_id == cb.itemData(j)))
        
        self.__init = False
    
    def make_combination_set(self, combined_stuff: Optional[list[dict[str, list[QComboBox]]]] = None):
        if combined_stuff is None:
            combined_stuff = SCHOOL.gen_data.combined_subjects[self.class_level.id]
        
        def removed_set_func():
            index = self.sets_widget.indexOf(combination_set_widget)
            
            combined_stuff.pop(index)
            self.combo_box_widgets.pop(index)
            self.subject_cancel_button_widgets.pop(index)
            
            self.sets_widget.removeWidget(combination_set_widget)
            combination_set_widget.deleteLater()
        
            self.editor.window().saved_state_changed.emit(True)
        
        def add_subject_func():
            def delete_func():
                index = self.sets_widget.indexOf(combination_set_widget)
                subject_pos_index = next(ci for ci, cb in enumerate(self.combo_box_widgets[index]["subjects"]) if cb == subjects_cb)
                subject_cancel_pb_pos_index = next(ci for ci, pb in enumerate(self.subject_cancel_button_widgets[index]["subjects"]) if pb == delete_pb)
                
                subjects_widget.removeWidget(subject_widget) ; subject_widget.deleteLater()
                
                self.combo_box_widgets[index]["subjects"].pop(subject_pos_index)
                self.subject_cancel_button_widgets[index]["subjects"].pop(subject_cancel_pb_pos_index)
                sl_subj_id = combined_stuff[index][0].pop(subject_pos_index) ; sl_subj = SCHOOL.subjects[sl_subj_id]
                
                for cb in self.combo_box_widgets[index]["subjects"]:
                    if next((False for j in range(cb.count()) if cb.itemData(j) == sl_subj_id), True):
                        cb.addItem(sl_subj.name.full(), userData=sl_subj_id)
                
                add_subject_pb.setDisabled(False)
                                
                self.editor.window().saved_state_changed.emit(True)
            
            def subject_index_changed_func(i: int):
                if not self.__allow_index_change:
                    return
                
                index = self.sets_widget.indexOf(combination_set_widget)
                subject_pos_index = next(ci for ci, cb in enumerate(self.combo_box_widgets[index]["subjects"]) if cb == subjects_cb)
                
                s_subj_id = subjects_cb.itemData(i)
                
                prev_subj_id = combined_stuff[index][0][subject_pos_index] ; prev_subj = SCHOOL.subjects[prev_subj_id]
                combined_stuff[index][0][subject_pos_index] = s_subj_id
                
                self.__allow_index_change = False
                for cb in self.combo_box_widgets[index]["subjects"]:
                    if cb != subjects_cb:
                        if ((rem_index := next((j for j in range(cb.count()) if cb.itemData(j) == s_subj_id), None)) is not None):
                            cb.removeItem(rem_index)
                        
                        if not _init:
                            if next((False for j in range(cb.count()) if cb.itemData(j) == prev_subj_id), True):
                                cb.addItem(prev_subj.name.full(), userData=prev_subj_id)
                self.__allow_index_change = True
                
                if not self.__init:
                    self.editor.window().saved_state_changed.emit(True)
            
            index = self.sets_widget.indexOf(combination_set_widget)
            
            subject_widget = BaseWidget(QHBoxLayout)
            
            subjects_cb = QComboBox()
            subjects_cb.setFixedWidth(25)
            
            _s_ids = []
            for c_id in combined_stuff[index][1]:
                for s_id, subj in self.class_level.classes[c_id].subjects.items():
                    if s_id not in combined_stuff[index][0] + _s_ids:
                        _s_ids.append(s_id)
                        subjects_cb.addItem(subj.name.full(), userData=s_id)
            
            subjects_cb.currentIndexChanged.connect(subject_index_changed_func)
            
            delete_pb = QPushButton("×")
            delete_pb.setProperty("class", "SettingEntryClose")
            delete_pb.clicked.connect(delete_func)
            
            subject_widget.addWidget(subjects_cb)
            subject_widget.addWidget(delete_pb)
            
            self.combo_box_widgets[index]["subjects"].append(subjects_cb)
            self.subject_cancel_button_widgets[index]["subjects"].append(delete_pb)
            combined_stuff[index][0].append(subjects_cb.itemData(0))
            subjects_widget.insertWidget(len(subjects_widget.getChildren(BaseWidget)), subject_widget)
            
            _init = True
            subject_index_changed_func(0)
            _init = False
            
            if subjects_cb.count() == 1:
                add_subject_pb.setDisabled(True)
            
            if not self.__init:
                self.editor.window().saved_state_changed.emit(True)
        
        def add_class_func():
            def delete_func():
                index = self.sets_widget.indexOf(combination_set_widget)
                class_pos_index = next(ci for ci, cb in enumerate(self.combo_box_widgets[index]["classes"]) if cb == classes_cb)
                class_cancel_pb_pos_index = next(ci for ci, pb in enumerate(self.subject_cancel_button_widgets[index]["classes"]) if pb == delete_pb)
                
                classes_widget.removeWidget(class_widget) ; class_widget.deleteLater()
                
                self.combo_box_widgets[index]["classes"].pop(class_pos_index)
                self.subject_cancel_button_widgets[index]["classes"].pop(class_cancel_pb_pos_index)
                sl_cls_id = combined_stuff[index][1].pop(class_pos_index) ; sl_cls = self.class_level.classes[sl_cls_id]
                
                if not self.combo_box_widgets[index]["classes"]:
                    add_subject_pb.setDisabled(True)
                else:
                    for cb in self.combo_box_widgets[index]["classes"]:
                        if next((False for j in range(cb.count()) if cb.itemData(j) == sl_cls_id), True):
                            cb.addItem(f"{sl_cls.level.name.full()} {sl_cls.name}", userData=sl_cls_id)
                    
                for s_cb in self.combo_box_widgets[index]["subjects"].copy():
                    if (s_id := s_cb.itemData(s_cb.currentIndex())) in sl_cls.subjects and next((False for c_id in combined_stuff[index][1] if s_id in self.class_level.classes[c_id].subjects), True):
                        cancel_pb = next(widg.indexWidget(1) for widg in subjects_widget.getChildren(BaseWidget) if widg.indexWidget(0) == s_cb)
                        cancel_pb.click()
                
                for s_cb in self.combo_box_widgets[index]["subjects"]:
                    for s_id in sl_cls.subjects:
                        if (
                                ((rem_index := next((j for j in range(s_cb.count()) if s_cb.itemData(j) == s_id), None)) is not None) and
                                next((False for c_id in combined_stuff[index][1] if s_id in self.class_level.classes[c_id].subjects), True)
                            ):
                            s_cb.removeItem(rem_index)
                            
                            if s_cb.count() == 1:
                                add_subject_pb.setDisabled(True)
                
                add_class_pb.setDisabled(False)
                
                if not self.combo_box_widgets[index]["classes"]:
                    add_subject_pb.setDisabled(True)
                
                self.editor.window().saved_state_changed.emit(True)
            
            def class_index_changed_func(i: int):
                if not self.__allow_index_change:
                    return
                
                index = self.sets_widget.indexOf(combination_set_widget)
                class_pos_index = next(ci for ci, cb in enumerate(self.combo_box_widgets[index]["classes"]) if cb == classes_cb)
                
                sl_cls_id = classes_cb.itemData(i)
                
                if next((True for s_id in self.class_level.classes[sl_cls_id].subjects if s_id not in combined_stuff[index][0]), False):
                    add_subject_pb.setDisabled(False)
                
                sl_cls = self.class_level.classes[sl_cls_id]
                
                prev_cls_id = combined_stuff[index][1][class_pos_index] ; prev_cls = self.class_level.classes[prev_cls_id]
                combined_stuff[index][1][class_pos_index] = sl_cls_id
                
                self.__allow_index_change = False
                for cb in self.combo_box_widgets[index]["classes"]:
                    if cb != classes_cb:
                        if ((rem_index := next((j for j in range(cb.count()) if cb.itemData(j) == sl_cls_id), None))) is not None:
                            cb.removeItem(rem_index)
                        
                        if not self._add_init:
                            if next((False for j in range(cb.count()) if cb.itemData(j) == prev_cls_id), True):
                                cb.addItem(f"{prev_cls.level.name.full()} {prev_cls.name}", userData=prev_cls_id)
                self.__allow_index_change = True
                
                for s_cb in self.combo_box_widgets[index]["subjects"].copy():
                    if (s_id := s_cb.itemData(s_cb.currentIndex())) in prev_cls.subjects and next((False for c_id in combined_stuff[index][1] if s_id in self.class_level.classes[c_id].subjects), True):
                        cancel_pb = next(widg.indexWidget(1) for widg in subjects_widget.getChildren(BaseWidget) if widg.indexWidget(0) == s_cb)
                        cancel_pb.click()
                
                for s_cb in self.combo_box_widgets[index]["subjects"]:
                    for s_id in prev_cls.subjects:
                        if (
                                ((rem_index := next((j for j in range(s_cb.count()) if s_cb.itemData(j) == s_id), None)) is not None) and
                                next((False for c_id in combined_stuff[index][1] if s_id in self.class_level.classes[c_id].subjects), True)
                            ):
                            s_cb.removeItem(rem_index)
                    
                    for s_id in sl_cls.subjects:
                        if next((False for j in range(s_cb.count()) if s_cb.itemData(j) == s_id), True) and s_id not in combined_stuff[index][0]:
                            subj = SCHOOL.subjects[s_id]
                            s_cb.addItem(subj.name.full(), userData=s_id)
                
                if not self.__init:
                    self.editor.window().saved_state_changed.emit(True)
            
            index = self.sets_widget.indexOf(combination_set_widget)
            
            class_widget = BaseWidget(QHBoxLayout)
            
            classes_cb = QComboBox()
            classes_cb.setFixedWidth(25)
            
            for cls_id, cls in self.class_level.classes.items():
                if cls_id not in combined_stuff[index][1]:
                    classes_cb.addItem(f"{cls.level.name.full()} {cls.name}", userData=cls_id)
            
            classes_cb.currentIndexChanged.connect(class_index_changed_func)
            
            delete_pb = QPushButton("×")
            delete_pb.setProperty("class", "SettingEntryClose")
            delete_pb.clicked.connect(delete_func)
            
            class_widget.addWidget(classes_cb)
            class_widget.addWidget(delete_pb)
            
            self.combo_box_widgets[index]["classes"].append(classes_cb)
            self.subject_cancel_button_widgets[index]["classes"].append(delete_pb)
            combined_stuff[index][1].append(classes_cb.itemData(0))
            classes_widget.insertWidget(len(classes_widget.getChildren(BaseWidget)), class_widget)
            
            self._add_init = True
            class_index_changed_func(0)
            self._add_init = False
            
            if classes_cb.count() == 1:
                add_class_pb.setDisabled(True)
            
            if not self.__init:
                self.editor.window().saved_state_changed.emit(True)
        
        self.combo_box_widgets.append({"subjects": [], "classes": []})
        self.subject_cancel_button_widgets.append({"subjects": [], "classes": []})
        combined_stuff.append(([], []))
        
        combination_set_widget = BaseWidget()
        combination_set_widget.setProperty("class", "SpecialBG2 BorderRadiused")
        
        cancel_pb = QPushButton("×")
        cancel_pb.setProperty("class", "SettingEntryClose")
        cancel_pb.clicked.connect(removed_set_func)
        
        main_set_widget = BaseWidget(QHBoxLayout)
        main_set_widget.setProperty("class", "NoBG")
        
        main_set_widget.setFixedHeight(200)
        main_set_widget.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Minimum)
        main_set_widget.addWidget((subjects_widget := BaseScrollWidget()), stretch=5) ; subjects_widget.setProperty("class", "BorderRadiused") ; subjects_widget.addStretch()
        main_set_widget.addWidget((classes_widget := BaseScrollWidget()), stretch=5) ; classes_widget.setProperty("class", "BorderRadiused") ; classes_widget.addStretch()
        
        buttons_area_widget = BaseWidget(QHBoxLayout)
        buttons_area_widget.setProperty("class", "NoBG")
        
        add_subject_pb = QPushButton("Add Subject")
        add_subject_pb.setDisabled(True)
        add_subject_pb.clicked.connect(add_subject_func)
        add_class_pb = QPushButton("Add Class")
        add_class_pb.clicked.connect(add_class_func)
        buttons_area_widget.addWidget(add_subject_pb)
        buttons_area_widget.addStretch()
        buttons_area_widget.addWidget(add_class_pb)
        
        combination_set_widget.addWidget(cancel_pb, alignment=Qt.AlignmentFlag.AlignRight)
        combination_set_widget.addWidget(main_set_widget)
        combination_set_widget.addWidget(buttons_area_widget)
        
        self.sets_widget.insertWidget(len(self.sets_widget.getChildren(BaseWidget)), combination_set_widget)
        self.sets_widget.scroll_to(combination_set_widget, 100)
        
        self.add_new_buttons.append((add_subject_pb, add_class_pb))
        
        if not self.__init:
            self.editor.window().saved_state_changed.emit(True)

class DOTW_Editor(BaseDayOfTheWeekEditor):
    def __init__(self, title: str, editor: "SchoolTimetableEditor", level_id: ID, sync: SyncManager, selected_scope: Optional[list[tuple[str, tuple[Entry, int]]]] = None):
        self.editor = editor
        self.level_id = level_id
        self.sync = sync
        
        super().__init__(editor, title, SCHOOL.class_levels[level_id].weekdays, selected_scope)
    
    def item_removed(self, id, _):
        lvl_weekdays = SCHOOL.class_levels[self.level_id].weekdays
        
        days_of_the_week = self._item_removed(lvl_weekdays, id)
        
        for i, ttbl in enumerate(self.editor.timetable_widgets[self.level_id].values()):
            ttbl.set_dotw(days_of_the_week)
            
            if i == len(self.editor.timetable_widgets[self.level_id]) - 1:
                lvl_weekdays.clear()
                lvl_weekdays.extend(list(ttbl.cls.timetable.table))
    
    def item_selected(self, id, index):
        lvl_weekdays = SCHOOL.class_levels[self.level_id].weekdays
        
        days_of_the_week = self._item_selected(lvl_weekdays, id, index)
        
        for i, ttbl in enumerate(self.editor.timetable_widgets[self.level_id].values()):
            ttbl.set_dotw(days_of_the_week)
            
            if i == len(self.editor.timetable_widgets[self.level_id]) - 1:
                lvl_weekdays.clear()
                lvl_weekdays.extend(list(ttbl.cls.timetable.table))

class GeneralDOTW_Editor(BaseDayOfTheWeekEditor):
    def __init__(self, editor: "SchoolTimetableEditor", sync: SyncManager):
        self.editor = editor
        
        weekdays = sorted(
            (lvl_weekdays := (
                [lvl.weekdays for lvl in SCHOOL.class_levels.values()] +
                [[day for i, day in enumerate(DAYS_OF_THE_WEEK) if i not in (len(DAYS_OF_THE_WEEK) - 2, len(DAYS_OF_THE_WEEK) - 1)]]
            )),
            key=lambda v: lvl_weekdays.count(v),
            reverse=True
        )[0]
        
        super().__init__(editor, "Select School Days of the Week", weekdays, sync)
    
    def _normalize(self, lvl_id: ID):
        for day in SCHOOL.class_levels[lvl_id].weekdays.copy():
            if day not in dict(self.selected_scope):
                self._item_removed(lvl_id, day)
        
        for day, _ in self.selected_scope:
            if day not in SCHOOL.class_levels[lvl_id].weekdays:
                self._item_selected(lvl_id, day)
    
    def _item_removed(self, lvl_id: ID, day: str):
        weekdays = SCHOOL.class_levels[lvl_id].weekdays
        
        days_of_the_week = super()._item_removed(weekdays, day)
        
        for i, ttbl in enumerate(self.editor.timetable_widgets[lvl_id].values()):
            ttbl.set_dotw(days_of_the_week)
            
            if i == len(self.editor.timetable_widgets[lvl_id]) - 1:
                weekdays.clear()
                weekdays.extend(list(ttbl.cls.timetable.table))
    
    def _item_selected(self, lvl_id: ID, day: str, index: int):
        weekdays = SCHOOL.class_levels[lvl_id].weekdays
        
        days_of_the_week = super()._item_selected(weekdays, day, index)
        
        for i, ttbl in enumerate(self.editor.timetable_widgets[lvl_id].values()):
            ttbl.set_dotw(days_of_the_week)
            
            if i == len(self.editor.timetable_widgets[lvl_id]) - 1:
                weekdays.clear()
                weekdays.extend(list(ttbl.cls.timetable.table))

    def item_removed(self, day: str, _):
        for lvl_id in SCHOOL.class_levels:
            self._normalize(lvl_id)
            self._item_removed(lvl_id, day)
    
    def item_selected(self, day: str, index: int):
        for lvl_id in SCHOOL.class_levels:
            self._normalize(lvl_id)
            self._item_selected(lvl_id, day, index)



class ExtraSubjectDraggableLabel(QLabel):
    clicked = pySignal(QMouseEvent)
    right_clicked = pySignal(QMouseEvent)
    middle_clicked = pySignal(QMouseEvent)
    
    def __init__(self, parent: BaseScrollWidget, editor: "SchoolTimetableEditor", subject: Subject | CombinedSubject, cls: Class):
        super().__init__(subject.name.full())
        
        self._parent = parent
        self.editor = editor
        self.subject = subject
        self.cls = cls
        
        self.setProperty("class", 'RemSubjectItem')
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        
        self.update_info()
        
        self.setFixedSize(150, 40)
        
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self.show_context_menu)
    
    def mousePressEvent(self, ev):
        if ev.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(ev)
        elif ev.button() == Qt.MouseButton.RightButton:
            self.right_clicked.emit(ev)
        elif ev.button() == Qt.MouseButton.MiddleButton:
            self.middle_clicked.emit(ev)
        
        super().mousePressEvent(ev)
    
    def show_context_menu(self):
        menu = CustomTimetableMenu(self)
        
        goto_teacher_action = goto_teacher_actions = None
        
        goto_subject_action = menu.addAction("Go to Subject")
        
        if isinstance(self.subject, Subject):
            goto_teacher_action = menu.addAction("Go to Teacher")
        elif isinstance(self.subject, CombinedSubject):
            sub_subjects_menu = CustomTimetableMenu("Go to Child-Subject")
            goto_subjects_actions = [(s.id, sub_subjects_menu.addAction(s.name.full())) for s in self.subject.subjects if s.teacher]
            
            sub_subject_teachers_menu = CustomTimetableMenu("Go to Child-Subject Teachers")
            goto_teacher_actions = [(s.teacher.id, sub_subject_teachers_menu.addAction(s.name.full())) for s in self.subject.subjects if s.teacher]
            
            menu.addMenu(sub_subjects_menu)
            menu.addMenu(sub_subject_teachers_menu)
        
        action = menu.exec(self._parent.mapToGlobal(self.pos() + QPoint(int(self.rect().width() * 0.5), int(self.rect().height() * 0.75))))
        
        if action:
            data = action.data()
            
            if action == goto_subject_action:
                if data["left-button"]:
                    self.editor.subjects_widget.goto_entry(self.subject.id)
                elif data["middle-button"]:
                    self.editor.subjects_widget.goto_entry_settings(self.subject.id)
            elif goto_teacher_action and action == goto_teacher_action:
                if data["left-button"]:
                    self.editor.staff_widget.goto_entry(self.subject.teacher.id)
                elif data["middle-button"]:
                    self.editor.staff_widget.goto_entry_settings(self.subject.teacher.id)
            elif isinstance(self.subject, CombinedSubject):
                for s_id, sub_action in goto_subjects_actions:
                    if action == sub_action:
                        if data["left-button"]:
                            self.editor.subjects_widget.goto_entry(s_id)
                        elif data["middle-button"]:
                            self.editor.subjects_widget.goto_entry_settings(s_id)
                        
                        break
                
                for t_id, sub_action in goto_teacher_actions:
                    if action == sub_action:
                        if data["left-button"]:
                            self.editor.staff_widget.goto_entry(t_id)
                        elif data["middle-button"]:
                            self.editor.staff_widget.goto_entry_settings(t_id)
                        
                        break
    
    
    def update_info(self):
        if isinstance(self.subject, Subject):
            self.setToolTip(f"ID: {self.subject.id}\nSubject: {self.subject.cls_name()}\nTeacher: {self.subject.teacher.name.full()}")
        elif isinstance(self.subject, CombinedSubject):
            sub_subject_names = "\n\t".join([s.name.full() for s in self.subject.subjects if s.teacher is not None])
            self.setToolTip(f"ID: {self.subject.id}\nSubject: {self.subject.cls_name()}\nChild Subjects: \n\t{sub_subject_names}")
        
        self.setText(self.subject.cls_name())

class TimetableItem(QTableWidgetItem):
    def __init__(self, subject: Subject | CombinedSubject, cls: Class, locked: bool = False):
        super().__init__()
        
        self.subject = subject
        self.cls = cls
        self.locked = locked
        
        self.break_time = BreakPeriod.id == self.subject.id
        self.free_period = FreePeriod.id == self.subject.id
        
        self.setFlags(self.flags() & Qt.ItemFlag.ItemIsEnabled)
        
        self.orig_color = self.background()
        self.orig_flags = self.flags()
        
        self.set_color()
        
        # I check if subject is None seperately bcos of when the break time is checked
        
        if self.break_time:
            self.setFlags(self.flags() & ~Qt.ItemFlag.ItemIsDragEnabled & ~Qt.ItemFlag.ItemIsDropEnabled & ~Qt.ItemFlag.ItemIsEnabled & ~Qt.ItemFlag.ItemIsSelectable)
        elif self.free_period:
            self.setFlags(self.flags() & ~Qt.ItemFlag.ItemIsDragEnabled & ~Qt.ItemFlag.ItemIsEnabled & ~Qt.ItemFlag.ItemIsSelectable)
        else:
            self.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.update()
    
    def updateToolTip(self, period: int):
        if isinstance(self.subject, Subject):
            self.setToolTip(f"Period: {period}\nID: {self.subject.id}\nSubject: {self.subject.cls_name()}\nTeacher: {self.subject.teacher.name.full()}{"\nSubject Locked" if self.locked else ""}")
        elif isinstance(self.subject, CombinedSubject):
            sub_subject_names = "\n\t".join([s.name.full() for s in self.subject.subjects if s.teacher is not None])
            self.setToolTip(f"Period: {period}\nID: {self.subject.id}\nSubject: {self.subject.cls_name()}\nChild Subjects: \n\t{sub_subject_names}{"\nSubjects Locked" if self.locked else ""}")
    
    def update(self):
        self.setText(self.subject.cls_name())
    
    def set_locked_state(self, state: bool):
        self.locked = state
        
        self.set_color(self.orig_color if not self.locked else None)
    
    def set_color(self, color: str | None = None):
        if self.break_time:
            color = QColor(THEME_MANAGER.pallete_get("fg2"))
        elif self.locked:
            color = QColor(THEME_MANAGER.pallete_get("fg3"))
        elif self.subject is None:
            color = QColor(THEME_MANAGER.pallete_get("disabled"))
        
        if color:
            self.setBackground(color)

class PeriodDurationEditor(BaseWidget):
    startTimeChanged = pySignal(Time)
    intervalChanged = pySignal(int)
    breakTimeChanged = pySignal(int)
    
    def __init__(self, parent: BaseWidget, t_time: TimetableTime):
        super().__init__()
        
        self.__init = True
        
        self.setProperty("class", "NoBG")
        
        self._parent = parent
        self.t_time = t_time
        
        self.start_time_edit = QTimeEdit()
        self.interval_sb = QSpinBox()
        self.break_time_duration_sb = QSpinBox()
        
        self.interval_sb.setRange(1, 60 * 24)
        self.break_time_duration_sb.setRange(1, 60 * 24)
        
        self.start_time_edit.setTime(QTime(self.t_time.start_time.hour, self.t_time.start_time.minute))
        self.interval_sb.setValue(self.t_time.interval)
        self.break_time_duration_sb.setValue(self.t_time.break_time_duration)
        
        self.addWidget(st_lw := LabeledWidget("Start Time", self.start_time_edit)) ; st_lw.setProperty("class", "NoBG")
        self.addWidget(i_lw := LabeledWidget("Interval", self.interval_sb)) ; i_lw.setProperty("class", "NoBG")
        self.addWidget(SeperatorWidget(Qt.Orientation.Horizontal, 0, None, 1))
        self.addWidget(btd_lw := LabeledWidget("Break Time Duration", self.break_time_duration_sb)) ; btd_lw.setProperty("class", "NoBG")
        
        self.start_time_edit.timeChanged.connect(self.start_time_changed)
        self.interval_sb.valueChanged.connect(self.interval_changed)
        self.break_time_duration_sb.valueChanged.connect(self.break_time_duration_changed)
        
        self.__init = False
    
    def start_time_changed(self, time: QTime):
        self.t_time.start_time.hour = time.hour()
        self.t_time.start_time.minute = time.minute()
        
        self.startTimeChanged.emit(self.t_time.start_time)
        
        if not self.__init:
            self._parent.window().saved_state_changed.emit(True)
    
    def interval_changed(self, interval: int):
        self.t_time.interval = interval
        
        self.intervalChanged.emit(self.t_time.interval)
        
        if not self.__init:
            self._parent.window().saved_state_changed.emit(True)
    
    def break_time_duration_changed(self, duration: int):
        self.t_time.break_time_duration = duration
        
        self.breakTimeChanged.emit(self.t_time.break_time_duration)
        
        if not self.__init:
            self._parent.window().saved_state_changed.emit(True)

class TimetableSubjectGenerationWeightsEditor(KeyedListScrollWidget[ID, WidgetDropdown[BaseWidget]]):
    class TimetableSubjectPositionProclivityEditor(BaseWidget):
        def __init__(self, cls: Class, subject: Subject):
            super().__init__()
            
            self.cls = cls
            self.subject = subject
            
            self.setStyleProperty("background-color", "red")
            self.setFixedHeight(250)
    
    class TimetableSubjectClumpEditor(BaseWidget):
        def __init__(self, cls: Class, subject: Subject):
            super().__init__()
            
            self.cls = cls
            self.subject = subject
            
            self.setStyleProperty("background-color", "blue")
            self.setFixedHeight(250)
    
    
    def __init__(self, cls: Class):
        super().__init__()
        
        self.cls = cls
        
        self.setFixedSize(500, 350)
        self.addStretch()
    
    def addSubject(self, subject: Subject):
        widget = BaseWidget()
        
        widget.addWidget(QLabel("<b>Period Proclivity</b>"))
        widget.addWidget(self.TimetableSubjectPositionProclivityEditor(self.cls, subject))
        widget.addWidget(SeperatorWidget(Qt.Orientation.Horizontal, 20, None, 2))
        widget.addWidget(QLabel("<b>Clump weights</b>"))
        widget.addWidget(self.TimetableSubjectClumpEditor(self.cls, subject))
        
        self.insertWidget(subject.id, len(self.getChildren(WidgetDropdown)), WidgetDropdown(None, widget))
        self.update_subject_name(subject.id)
    
    def removeSubject(self, subject_id: ID):
        self.popWidget(subject_id)
        
        if self.cls.timetable.gen_data.subject_positioning_weights.get(self.cls.id, {}).get(subject_id):
            self.cls.timetable.gen_data.subject_positioning_weights[self.cls.id].pop(subject_id)
        
        if self.cls.timetable.gen_data.subject_clumping_weights.get(self.cls.id, {}).get(subject_id):
            self.cls.timetable.gen_data.subject_clumping_weights[self.cls.id].pop(subject_id)
    
    def update_subject_name(self, subject_id: ID):
        self.get(subject_id).title_widget.setText(SCHOOL.subjects[subject_id].cls_name())


class TimetableSettings(BaseWidget):
    def __init__(self, editor: 'SchoolTimetableEditor', sync: SyncManager):
        super().__init__(QHBoxLayout)
        
        self.__init = True
        
        self.editor = editor
        
        self._can_generate_new = True
        
        # Clashes Viewer
        self.clash_viewer = ClashDisplayDialog(self.editor)
        
        # Overlays
        self.clash_overlay = ClashOverlay(self.editor.central_widget, self.editor)
        self.island_overlay = IslandOverlay(self.editor.central_widget, self.editor)
        
        clashes_dialog_pb = QPushButton("Clashes Viewer") ; clashes_dialog_pb.clicked.connect(lambda: self.clash_viewer.exec())
        self.show_clashes_cb = QCheckBox("Show Clashes") ; self.show_clashes_cb.clicked.connect(lambda: self.show_overlays(0))
        self.show_islands_cb = QCheckBox("Show Islands") ; self.show_islands_cb.clicked.connect(lambda: self.show_overlays(1))
        
        self.period_amt_edit = NumberLineEdit(sorted((lvl_amts := ([level.period_amount for level in SCHOOL.class_levels.values()]+ [10])), key=lambda v: lvl_amts.count(v), reverse=True)[0], 1, 20)
        self.period_amt_edit.setPlaceholderText("Period amount")
        self.period_amt_edit.textChanged.connect(self._set_period_amt)
        
        self.breakperiod_edit = NumberLineEdit(sorted((lvl_breaks := ([level.break_period for level in SCHOOL.class_levels.values()] + [7])), key=lambda v: lvl_breaks.count(v), reverse=True)[0], 1, self.period_amt_edit.number())
        self.breakperiod_edit.setPlaceholderText("Break period")
        self.breakperiod_edit.textChanged.connect(self._set_break_periods)
        
        g_dotw_editor = GeneralDOTW_Editor(self.editor, sync)
        
        # Settings Menu
        settings_menu_widget = BaseWidget()
        
        settings_menu_widget.addWidget(LabeledWidget("Period Amount", self.period_amt_edit))
        settings_menu_widget.addWidget(LabeledWidget("Break Period", self.breakperiod_edit))
        settings_menu_widget.addSpacing(10)
        settings_menu_widget.addWidget((dotw_button := QPushButton("Days of the Week")), alignment=Qt.AlignmentFlag.AlignRight) ; dotw_button.clicked.connect(lambda: g_dotw_editor.exec())
        settings_menu_widget.addWidget(generate_button := QPushButton("Generate")) ; generate_button.clicked.connect(lambda: self.generate_school_timetable(self._clear))
        settings_menu_widget.addWidget(scramble_button := QPushButton("Scramble")) ; scramble_button.clicked.connect(self.scramble_school_timetable)
        settings_menu_widget.addWidget(clear_button := QPushButton("Clear")) ; clear_button.clicked.connect(self.clear_school_timetables)
        settings_menu_widget.addSpacing(10)
        settings_menu_widget.addWidget(randomize_button := QCheckBox("Randomize")) ; randomize_button.clicked.connect(self.randomize)
        self.randomize_button = randomize_button
        
        self.addWidget(clashes_dialog_pb)
        self.addWidget(self.show_clashes_cb)
        self.addWidget(self.show_islands_cb)
        self.addStretch()
        self.addWidget(IconToolBarOption(settings_menu_widget, title="☰"))
        
        self.__init = False
    
    def _set_period_amt(self, period_amt: int):
        self.breakperiod_edit.blockSignals(True)
        self.breakperiod_edit.max_num = period_amt
        self.breakperiod_edit.blockSignals(False)
        
        for cls_level in SCHOOL.class_levels.values():
            for cls in cls_level.classes.values():
                self.editor.timetable_widgets[cls_level.id][cls.id].set_period_amt(period_amt)
            
            cls_level.period_amount = period_amt
        
        self.editor.window().saved_state_changed.emit(True)
    
    def _set_break_periods(self, break_period: int):
        for cls_level in SCHOOL.class_levels.values():
            for cls in cls_level.classes.values():
                self.editor.timetable_widgets[cls_level.id][cls.id].set_break_period(break_period)
            
            cls_level.break_period = break_period
        
        self.editor.window().saved_state_changed.emit(True)
    
    def _toogle_self(self):
        self.settings_menu.set_pos(self.toogle_button.mapToGlobal(QPoint(-470, self.toogle_button.height())))
        self.settings_menu.toogle()
    
    def _generate(self):
        for cls_level in SCHOOL.class_levels.values():
            for cls in cls_level.classes.values():
                cls.timetable.generate(self.editor.timetable_widgets[cls_level.id][cls.id])
    
    def _scramble(self):
        for cls_level in SCHOOL.class_levels.values():
            for cls in cls_level.classes.values():
                cls.timetable.scramble(self.editor.timetable_widgets[cls_level.id][cls.id])
    
    def _clear(self):
        for lvl_ttbl_content in self.editor.timetable_widgets.values():
            for ttbl in lvl_ttbl_content.values():
                ttbl.clear_timetable()
        
        self.editor.window().saved_state_changed.emit(True)
    
    def generate_school_timetable(self, pre_func: Optional[Callable] = None):
        if self._can_generate_new:
            if not self.is_yes_msg_box(
                "Action Irreversible",
                "This action cannot be reversed\n"
                "All information in the school timetable will be overwritten"
            ):
                return
            
            if callable(pre_func):
                pre_func()
            
            self.new = Thread(self._generate, self.window())
            self.new.finished.connect(lambda: setattr(self, "_can_generate_new", True))
            self.new.start()
            
            self._can_generate_new = False
            
            return
        
        QMessageBox.critical(self, "ThreadingError", "School Timetable is already being generated")
    
    def scramble_school_timetable(self):
        if self._can_generate_new:
            if not self.is_yes_msg_box(
                "Action Irreversible",
                "This action cannot be reversed\n"
                "All information in the school timetable will be overwritten"
            ):
                return
            
            self._clear()
            
            self.new = Thread(self._scramble, self.window())
            self.new.finished.connect(lambda: setattr(self, "_can_generate_new", True))
            self.new.start()
            
            self._can_generate_new = False
            
            return
        
        QMessageBox.critical(self, "ThreadingError", "School Timetable is already being generated")
    
    def clear_school_timetables(self):
        if not self.is_yes_msg_box(
            "Action Irreversible",
            "This action cannot be reversed\n"
            "All information in the school timetable will be overwritten"
        ):
            return
        
        self._clear()
    
    def show_overlays(self, overlay_type: int):
        c_state = self.show_clashes_cb.isChecked()
        i_state = self.show_islands_cb.isChecked()
        
        state = c_state or i_state
        
        for lvl_dp, _ in self.editor.classes_widget.values():
            lvl_dp.beDisabled(state, False)
            
            lvl_dp.toogle_icon.setDisabled(state)
            lvl_dp.title_widget.setDisabled(state)
        
        match overlay_type:
            case 0:
                self.clash_overlay.setVisibilityState(c_state)
            case 1:
                self.island_overlay.setVisibilityState(i_state)
        
        self.editor.update()
    
    def is_yes_msg_box(self, title: str, content: str):
        return QMessageBox.StandardButton.Yes == QMessageBox.warning(
            self, title, content, QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
    
    def randomize(self, state: bool):
        for lvl_id in SCHOOL.class_levels:
            if state != self.editor.level_randomize_cbs[lvl_id].isChecked():
                self.editor.level_randomize_cbs[lvl_id].click()
        
        if not self.__init:
            self.editor.window().saved_state_changed.emit(True)

class ClassTimetable(QTableWidget):
    visual_add_to_timetable_signal = pySignal(ID, str, int)
    
    def __init__(self, cls: Class, editor: 'SchoolTimetableEditor'):
        super().__init__()
        
        self.__init = True
        
        self.cls = cls
        self.editor = editor
        
        self.remainder_widget_width = 200
        
        self.remainder_widget = BaseScrollWidget()
        self.remainder_widget.setFixedWidth(self.remainder_widget_width)
        self.remainder_widget.getScrollWidget().setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.remainder_widget.addStretch()
        
        self.remainder_labels: list[ExtraSubjectDraggableLabel] = []
        
        self.generation_settings = TimetableSubjectGenerationWeightsEditor(cls)
        
        self.setColumnCount(len(self.cls.level.weekdays))
        self.setHorizontalHeaderLabels(self.cls.level.weekdays)
        
        # Set size policies
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        
        self.set_period_amt(self.cls.level.period_amount)
        self.set_break_period(self.cls.level.break_period)
        
        # Enable drag & drop
        self.setDragEnabled(True)
        self.setAcceptDrops(True)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setDragDropMode(QAbstractItemView.DragDropMode.DragDrop)
        
        # Configure headers
        self.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        
        # Connect context menu
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self.show_context_menu)
        
        # Load initial data
        self.populate_timetable()
        
        # Drag and Drop Variables
        self._drag_start_pos = None
        self._drag_item = None

        self.drag_source_row = -1
        self.drag_source_col = -1
        self.current_source = None
        self._drop_target_cell = None 
        
        self.visual_add_to_timetable_signal.connect(self.visual_add_to_timetable)
        
        for subject in self.cls.subjects.values():
            self.generation_settings.addSubject(subject)
        
        self.__init = False
    
    def _set_drop_target(self, row=None, col=None):
        old_target = self._drop_target_cell

        if row is None or col is None:
            self._drop_target_cell = None
        else:
            self._drop_target_cell = (row, col)

        if old_target is not None:
            old_row, old_col = old_target
            self.viewport().update(
                self.visualRect(self.model().index(old_row, old_col))
            )

        if self._drop_target_cell is not None:
            new_row, new_col = self._drop_target_cell
            self.viewport().update(
                self.visualRect(self.model().index(new_row, new_col))
            )
    
    def _reject_drop(self, event: QDragMoveEvent):
        self._set_drop_target()
        event.ignore()
    
    def paintEvent(self, event):
        super().paintEvent(event)
        
        if self._drop_target_cell is None:
            return
        
        row, col = self._drop_target_cell
        rect = self.visualRect(self.model().index(row, col))

        if not rect.isValid():
            return

        accent = QColor(THEME_MANAGER.pallete_get("fg1"))
        painter = QPainter(self.viewport())

        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Subtle accent-coloured background
        fill = QColor(accent)
        fill.setAlpha(30)

        # Refined accent outline
        pen = QPen(accent, 2)
        painter.setPen(pen)
        painter.setBrush(fill)

        highlight_rect = QRectF(rect).adjusted(3, 3, -3, -3)

        painter.drawRoundedRect(highlight_rect, 5, 5)

        painter.end()
    
    def mousePressEvent(self, event: QMouseEvent):
        self._drag_start_pos = None
        self._drag_item = None

        if event.button() == Qt.MouseButton.LeftButton:
            item = self.itemAt(event.pos())

            if isinstance(item, TimetableItem) and item.subject:
                self._drag_start_pos = event.pos()
                self._drag_item = item

        super().mousePressEvent(event)
    
    def mouseMoveEvent(self, event: QMouseEvent):
        if (
            self._drag_start_pos is None
            or self._drag_item is None
            or not (event.buttons() & Qt.MouseButton.LeftButton)
        ):
            super().mouseMoveEvent(event)
            return

        if (
            (event.pos() - self._drag_start_pos).manhattanLength()
            < QApplication.startDragDistance()
        ):
            super().mouseMoveEvent(event)
            return

        item = self._drag_item

        # Ensure the original item is still in this table.
        source_row = self.row(item)
        source_col = self.column(item)

        if source_row < 0 or source_col < 0:
            self._drag_start_pos = None
            self._drag_item = None
            return

        self.drag_source_row = source_row
        self.drag_source_col = source_col
        self.current_source = item

        drag = QDrag(self)
        mime_data = QMimeData()
        mime_data.setText(item.subject.name.full())
        drag.setMimeData(mime_data)

        cell_rect = self.visualItemRect(item)
        pixmap = self.viewport().grab(cell_rect)

        drag.setPixmap(pixmap)
        drag.setHotSpot(self._drag_start_pos - cell_rect.topLeft())

        drag.exec(Qt.DropAction.MoveAction)

        self._drag_start_pos = None
        self._drag_item = None
        self.current_source = None
    
    def dragEnterEvent(self, event: QDragEnterEvent):
        if not event.mimeData().hasText():
            event.ignore()
            return

        row = self.rowAt(int(event.position().y()))
        col = self.columnAt(int(event.position().x()))

        if row < 0 or col < 0:
            event.ignore()
            return

        target = self.item(row, col)

        if not isinstance(target, TimetableItem) or target.locked:
            event.ignore()
            return

        source_cls = event.source()

        if isinstance(source_cls, ClassTimetable):
            source_row = source_cls.drag_source_row
            source_col = source_cls.drag_source_col

            if source_row < 0 or source_col < 0:
                event.ignore()
                return

            source = source_cls.item(source_row, source_col)

            if not isinstance(source, TimetableItem) or not source.subject:
                event.ignore()
                return

            if source.locked or source.subject.id == FreePeriod.id:
                event.ignore()
                return

            # Only allow timetable-to-timetable moves within the same class.
            if source_cls.cls.id != self.cls.id:
                event.ignore()
                return

            self.current_source = source

        elif self.editor.remainder_source_ref is not None:
            if self.editor.remainder_source_ref.cls.id != self.cls.id:
                event.ignore()
                return

            self.current_source = None

        else:
            event.ignore()
            return

        event.acceptProposedAction()
    
    def dragMoveEvent(self, event: QDragMoveEvent):
        if not event.mimeData().hasText():
            self._reject_drop(event)
            return

        row = self.rowAt(int(event.position().y()))
        col = self.columnAt(int(event.position().x()))

        if row < 0 or col < 0:
            self._reject_drop(event)
            return

        day = self.cls.level.weekdays[col]
        target_item = self.item(row, col)

        if not isinstance(target_item, TimetableItem) or target_item.locked:
            self._reject_drop(event)
            return

        # A locked period cannot be a destination.
        if (day, row + 1) in self.cls.locked_subjects:
            self._reject_drop(event)
            return

        # Find the break period in the target day.
        break_time = next(
            (
                i + 1
                for i, subject in enumerate(self.cls.timetable.table[day])
                if subject.id == BreakPeriod.id
            ),
            None
        )

        # Never drop onto the break period itself.
        if break_time is not None and row == break_time - 1:
            self._reject_drop(event)
            return

        source_cls = event.source()

        if isinstance(source_cls, ClassTimetable):
            if source_cls.cls.id != self.cls.id:
                self._reject_drop(event)
                return

            source_day = source_cls.cls.level.weekdays[
                source_cls.drag_source_col
            ]

            source_break_time = next(
                (
                    i + 1
                    for i, subject in enumerate(
                        source_cls.cls.timetable.table[source_day]
                    )
                    if subject.id == BreakPeriod.id
                ),
                None
            )

            # Prevent moving a subject across the break when its
            # original position or destination conflicts with the break.
            if source_cls.drag_source_col != col:
                if (
                    (break_time is not None and row == break_time - 1)
                    or (
                        source_break_time is not None
                        and source_break_time == source_cls.drag_source_row + 1
                    )
                ):
                    self._reject_drop(event)
                    return

        elif self.editor.remainder_source_ref is not None:
            if self.editor.remainder_source_ref.cls.id != self.cls.id:
                self._reject_drop(event)
                return

        else:
            self._reject_drop(event)
            return

        # All validation passed: highlight this destination cell.
        self._set_drop_target(row, col)

        event.acceptProposedAction()
    
    def dropEvent(self, event):
        try:
            if not event.mimeData().hasText():
                event.ignore()
                return

            target_row = self.rowAt(int(event.position().y()))
            target_col = self.columnAt(int(event.position().x()))

            if target_row < 0 or target_col < 0:
                event.ignore()
                self.editor.remainder_unfocused()
                self.current_source = None
                return

            target_item = self.item(target_row, target_col)

            source_cls = event.source()

            if isinstance(source_cls, ClassTimetable):
                source_row = source_cls.drag_source_row
                source_col = source_cls.drag_source_col

                source_item = source_cls.item(source_row, source_col)

                if (
                    source_cls.cls.id == self.cls.id
                    and source_cls is self
                    and isinstance(source_item, TimetableItem)
                    and isinstance(target_item, TimetableItem)
                    and not target_item.locked
                    and source_item is not target_item
                ):
                    self.timetable_exchange(source_item, target_item)
                    event.acceptProposedAction()
                else:
                    event.ignore()

            elif self.editor.remainder_source_ref is not None:
                if self.editor.remainder_source_ref.cls.id == self.cls.id:
                    self.addSubjectToTimetable(
                        target_row,
                        target_col,
                        self.editor.remainder_source_ref
                    )
                    event.acceptProposedAction()
                else:
                    event.ignore()

            else:
                event.ignore()

            self.editor.remainder_unfocused()
            self.current_source = None
        finally:
            self._set_drop_target()
    
    def dragLeaveEvent(self, event):
        self._set_drop_target()
        super().dragLeaveEvent(event)
    
    def addRemainder(self, subject: Subject | CombinedSubject, index: int | None = None, visual_only: bool = False):
        remainder_label = ExtraSubjectDraggableLabel(self.remainder_widget, self.editor, subject, self.cls)
        remainder_label.clicked.connect(self.editor.make_ds_func(remainder_label))
        
        if index is not None:
            self.remainder_widget.insertWidget(index, remainder_label, alignment=Qt.AlignmentFlag.AlignTop)
            self.remainder_labels.insert(index - 1, remainder_label)
            if not visual_only:
                self.cls.timetable.table_remains.insert(index - 1, subject)
        else:
            self.remainder_widget.insertWidget(len(self.remainder_widget.getChildren()), remainder_label, alignment=Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
            self.remainder_labels.append(remainder_label)
            if not visual_only:
                self.cls.timetable.table_remains.append(subject)
        
        if not self.__init:
            self.window().saved_state_changed.emit(True)
    
    def removeRemainder(self, remainder: ExtraSubjectDraggableLabel, visual_only: bool = False):
        self.remainder_labels.remove(remainder)
        self.remainder_widget.removeWidget(remainder)
        
        if not visual_only and (subj := next((s for s in self.cls.timetable.table_remains if s.id == remainder.subject.id), None)):
            self.cls.timetable.table_remains.remove(subj)
        
        remainder.deleteLater()
        
        if not self.__init:
            self.window().saved_state_changed.emit(True)
    
    def removeSubjectFromTimetable(self, row: int, column: int, visual_only: bool = False):
        free_period = FreePeriod()
        item: TimetableItem = self.item(row, column)
        
        if item and item.subject.id not in (FreePeriod.id, BreakPeriod.id):
            self.addRemainder(item.subject, visual_only=visual_only)
            self.setItem(row, column, TimetableItem(free_period, self.cls))
            
            self.cls.timetable.table[self.cls.level.weekdays[column]][row] = free_period
    
    def addSubjectToTimetable(self, row: int, column: int, remainder: ExtraSubjectDraggableLabel, visual_only: bool = False):
        target_item = self.item(row, column)
        
        self.blockSignals(True)  # Prevent unnecessary updates
        
        new_target = TimetableItem(remainder.subject, self.cls)
        
        self.takeItem(row, column)
        self.setItem(row, column, new_target)
        
        new_target.updateToolTip(row + 1)
        
        if isinstance(target_item, TimetableItem) and not target_item.free_period:
            # Set new items
            self.addRemainder(target_item.subject, self.remainder_widget.indexOf(remainder), visual_only=visual_only)
            
            if not visual_only:
                self.cls.timetable.table[self.cls.level.weekdays[column]][row] = FreePeriod()
        
        # Remove remainder widget
        self.removeRemainder(remainder, visual_only=visual_only)
        
        self.remainder_widget.update()
        
        self.blockSignals(False)
        
        if not visual_only:
            self.cls.timetable.table[self.cls.level.weekdays[column]][row] = remainder.subject
        
        self.editor.update()
    
    def set_period_amt(self, period_amt: int):
        if period_amt != self.cls.level.period_amount:
            for col, day in enumerate(self.cls.level.weekdays):
                is_diff_positive = period_amt - self.cls.level.period_amount > 0
                is_diff_negative = period_amt - self.cls.level.period_amount < 0
                
                if is_diff_positive:
                    self.cls.timetable.table[day] += [FreePeriod() for _ in range(period_amt - self.cls.level.period_amount)]
                elif is_diff_negative:
                    break_index = next(i for i, s in enumerate(self.cls.timetable.table[day]) if s.id == BreakPeriod.id)
                    
                    if period_amt < break_index + 1:
                        self.timetable_exchange(self.item(break_index, col), self.item(break_index - 1, col))
                    
                    for i, subj in enumerate(self.cls.timetable.table[day][period_amt - self.cls.level.period_amount:]):
                        if subj.id not in (FreePeriod.id, BreakPeriod.id):
                            self.addRemainder(subj)
                        
                        self.cls.timetable.table[day].pop(i + period_amt - self.cls.level.period_amount)
                else:
                    continue
        
        self.setRowCount(period_amt)
        self.setVerticalHeaderLabels(SCHOOL.settings.TIMETABLE_time_settings[self.cls.level.id]["Everyday"].get_timetable_stamps(period_amt, self.cls.level.break_period))
        self.setFixedHeight(self.rowCount() * 30 + 41)
        
        for col in range(self.columnCount()):
            for row in range(self.rowCount()):
                if self.item(row, col) is None:
                    self.setItem(row, col, TimetableItem(FreePeriod(), self.cls))
        
        if not self.__init:
            self.window().saved_state_changed.emit(True)
    
    def set_break_period(self, break_period: int):
        if break_period != self.cls.level.break_period:
            for col, day in enumerate(self.cls.level.weekdays):
                ls_key = day, break_period - 1
                
                break_index = next(i for i, s in enumerate(self.cls.timetable.table[day]) if s.id == BreakPeriod.id)
                
                if ls_key in self.cls.locked_subjects:
                    self.cls.locked_subjects.pop(ls_key)
                
                self.timetable_exchange(self.item(break_index, col), self.item(break_period - 1, col))
        
        self.setVerticalHeaderLabels(SCHOOL.settings.TIMETABLE_time_settings[self.cls.level.id]["Everyday"].get_timetable_stamps(self.rowCount(), self.cls.level.break_period))
        
        if not self.__init:
            self.window().saved_state_changed.emit(True)
    
    def set_dotw(self, dotw: dict[str, tuple[Entry, int]]):
        for col, (day, periods) in enumerate(self.cls.timetable.table.copy().items()):
            if day not in dotw:
                col = list(self.cls.timetable.table).index(day)
                
                for row, subject in enumerate(periods):
                    if subject.id not in (FreePeriod.id, BreakPeriod.id):
                        self.removeSubjectFromTimetable(row, col)
                
                self.removeColumn(col)
                self.cls.timetable.table.pop(day)
        
        for day, (_, dotw_col) in sorted(dotw.items(), key=lambda v: v[1][1]):
            if day not in self.cls.timetable.table:
                for curr_ttbl_col, sub_day in enumerate(self.cls.timetable.table.copy()):
                    is_end = len(self.cls.timetable.table) - 1 == curr_ttbl_col
                    
                    if curr_ttbl_col > dotw_col or is_end:
                        table_col = list(self.cls.timetable.table).index(sub_day) + (curr_ttbl_col < dotw_col and is_end) * 2 - 1
                        
                        self.insertColumn(table_col)
                        
                        temp_table_items = list(self.cls.timetable.table.items())
                        temp_table_items.insert(table_col, (day, [(BreakPeriod() if i + 1 == self.cls.level.break_period else FreePeriod()) for i in range(self.cls.level.period_amount)]))
                        
                        self.cls.timetable.table.clear()
                        self.cls.timetable.table.update(dict(temp_table_items))
                        
                        for row, subj in enumerate(self.cls.timetable.table[day]):
                            item = TimetableItem(subj, self.cls)
                            
                            self.setItem(row, table_col, item)
                            
                            item.updateToolTip(row + 1)
                        
                        break
        
        self.setHorizontalHeaderLabels(list(self.cls.timetable.table))
        self.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.editor.update()
        
        self.window().saved_state_changed.emit(True)
    
    def update_break_time_color(self):
        for row in range(self.rowCount()):
            for col in range(self.columnCount()):
                item = self.item(row, col)
                
                if item.break_time:
                    item.set_color()
    
    def timetable_exchange(self, source_item: TimetableItem, target_item: TimetableItem, visual_only: bool = False):
        # Nothing to exchange if both items occupy the same cell
        if source_item is target_item:
            return

        source_row, source_col = self.row(source_item), self.column(source_item)
        target_row, target_col = self.row(target_item), self.column(target_item)
        
        # Same timetable swap
        self.blockSignals(True)  # Prevent unnecessary updates
        
        # Remove old items
        self.takeItem(source_row, source_col)
        self.takeItem(target_row, target_col)
        
        # Create new items
        new_target = TimetableItem(source_item.subject, self.cls)
        new_source = TimetableItem(target_item.subject, self.cls)
        
        # Set new items
        self.setItem(target_row, target_col, new_target)
        self.setItem(source_row, source_col, new_source)
        
        new_target.updateToolTip(target_row + 1)
        new_source.updateToolTip(source_row + 1)
        
        if not visual_only:
            # Background replacement
            source = self.cls.timetable.table[self.cls.level.weekdays[source_col]][source_row]
            target = self.cls.timetable.table[self.cls.level.weekdays[target_col]][target_row]
            self.cls.timetable.table[self.cls.level.weekdays[source_col]][source_row] = target
            self.cls.timetable.table[self.cls.level.weekdays[target_col]][target_row] = source
        
        # Force refresh
        self.blockSignals(False)
        self.editor.update()
        
        if not self.__init:
            self.window().saved_state_changed.emit(True)
    
    def clear_remains(self):
        for widg in self.remainder_labels.copy():
            self.remainder_labels.remove(widg)
            self.remainder_widget.removeWidget(widg)
            
            widg.deleteLater()
        
        self.cls.timetable.table_remains.clear()
    
    def clear_timetable(self):
        self.cls.timetable.clear()
        self.populate_timetable()
        
        if not self.__init:
            self.window().saved_state_changed.emit(True)
    
    def generate(self):
        try:
            self.cls.timetable.generate(self)
        except TimetableGeneratorError as e:
            response = QMessageBox.critical(None, e.__class__.__name__, str(e) + "\n\nWould you still like to keep the timetable the way it is?", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            
            if response == QMessageBox.StandardButton.No:
                self.clear_timetable()
        except Exception as e:
            QMessageBox.critical(None, e.__class__.__name__, str(e))
    
    def visual_add_to_timetable(self, subjectID: ID, day: str, period: int):
        self.addSubjectToTimetable(period - 1, self.cls.level.weekdays.index(day), next(l for l in self.remainder_labels if subjectID == l.subject.id), visual_only=True)
        self.update()
    
    def populate_timetable(self):
        for col, day in enumerate(self.cls.level.weekdays):
            for row, subject in enumerate(self.cls.timetable.table[day] + [FreePeriod() for _ in range(self.cls.level.period_amount - len(self.cls.timetable.table[day]))]):
                item = TimetableItem(subject, self.cls, (self.cls.level.weekdays[col], row + 1) in self.cls.locked_subjects)
                
                self.setItem(row, col, item)
                
                item.updateToolTip(row + 1)
        
        timetable_remains = self.cls.timetable.table_remains.copy()
        
        self.clear_remains()
        
        for subject in timetable_remains:
            self.addRemainder(subject)
    
    def show_context_menu(self, pos):
        item = self.itemAt(pos)
        
        if item and isinstance(item, TimetableItem) and not item.free_period and not item.break_time:
            menu = CustomTimetableMenu(self)
            
            lock_period_action = -1
            unlock_period_action = -1
            
            delete_action = unlock_and_delete_action = goto_teacher_action = goto_teacher_actions = None
            
            if item.locked:
                unlock_and_delete_action = menu.addAction("Unlock and Delete")
                unlock_period_action = menu.addAction("Unlock")
            else:
                delete_action = menu.addAction("Delete")
                lock_period_action = menu.addAction("Lock")
            goto_subject_action = menu.addAction("Go to Subject")
            
            if isinstance(item.subject, Subject):
                goto_teacher_action = menu.addAction("Go to Teacher")
            elif isinstance(item.subject, CombinedSubject):
                sub_subjects_menu = CustomTimetableMenu("Go to Child-Subject")
                goto_subjects_actions = [(s.id, sub_subjects_menu.addAction(s.name.full())) for s in item.subject.subjects if s.teacher]
                
                sub_subject_teachers_menu = CustomTimetableMenu("Go to Child-Subject Teachers")
                goto_teacher_actions = [(s.teacher.id, sub_subject_teachers_menu.addAction(s.name.full())) for s in item.subject.subjects if s.teacher]
                
                menu.addMenu(sub_subjects_menu)
                menu.addMenu(sub_subject_teachers_menu)
            
            action = menu.exec(self.viewport().mapToGlobal(pos))
            
            if action:
                row = item.row()
                column = item.column()
                data = action.data()
                
                if delete_action and action == delete_action:
                    self.removeSubjectFromTimetable(row, column)
                    
                    self.window().saved_state_changed.emit(True)
                elif unlock_and_delete_action and action == unlock_and_delete_action:
                    item.set_locked_state(True)
                    self.cls.unlock_subject(item.subject, self.cls.level.weekdays[column], row + 1)
                    
                    self.removeSubjectFromTimetable(row, column)
                    
                    self.window().saved_state_changed.emit(True)
                elif action == lock_period_action:
                    item.set_locked_state(True)
                    self.cls.lock_subject(item.subject, self.cls.level.weekdays[column], row + 1)
                    
                    self.window().saved_state_changed.emit(True)
                elif action == unlock_period_action:
                    item.set_locked_state(False)
                    self.cls.unlock_subject(item.subject, self.cls.level.weekdays[column], row + 1)
                    
                    self.window().saved_state_changed.emit(True)
                elif action == goto_subject_action:
                    if data["left-button"]:
                        self.editor.subjects_widget.goto_entry(item.subject.id)
                    elif data["middle-button"]:
                        self.editor.subjects_widget.goto_entry_settings(item.subject.id)
                elif goto_teacher_action and action == goto_teacher_action:
                    if data["left-button"]:
                        self.editor.staff_widget.goto_entry(item.subject.teacher.id)
                    elif data["middle-button"]:
                        self.editor.staff_widget.goto_entry_settings(item.subject.teacher.id)
                elif isinstance(item.subject, CombinedSubject):
                    for s_id, sub_action in goto_subjects_actions:
                        if action == sub_action:
                            if data["left-button"]:
                                self.editor.subjects_widget.goto_entry(s_id)
                            elif data["middle-button"]:
                                self.editor.subjects_widget.goto_entry_settings(s_id)
                            
                            break
                    
                    for t_id, sub_action in goto_teacher_actions:
                        if action == sub_action:
                            if data["left-button"]:
                                self.editor.staff_widget.goto_entry(t_id)
                            elif data["middle-button"]:
                                self.editor.staff_widget.goto_entry_settings(t_id)
                            
                            break
    
    def change_subject_amount(self, subject_id: ID, amount: int):
        subject = self.cls.subjects[subject_id]
        
        timetable_subject_amt = 0
        
        for x in range(self.columnCount() * self.rowCount()):
            row = x // self.columnCount()
            col = x % self.columnCount()
            
            if subject.id == self.cls.timetable.table[self.cls.level.weekdays[col]][row].id:
                item: TimetableItem = self.item(row, col)
                
                if item and subject_id == item.subject.id:
                    timetable_subject_amt += 1
        
        timetable_subject_amt += sum(subject_id == rl.subject.id for rl in self.remainder_labels)
        
        diff = amount - timetable_subject_amt
        
        if diff > 0:
            for _ in range(diff):
                self.addRemainder(subject)
            
            if self.generation_settings.get(subject.id) is None:
                self.generation_settings.addSubject(subject)
        elif diff < 0:
            diff = -diff
            
            rem_amt = self.cls.timetable.table_remains.count(subject)
            ttbl_rem_amt = diff - rem_amt if diff > rem_amt else 0
            
            for _ in range(rem_amt if diff > rem_amt else diff):
                self.removeRemainder(self.remainder_labels[self.cls.timetable.table_remains.index(subject)])
            
            if ttbl_rem_amt:
                for x in range(self.columnCount() * self.rowCount()):
                    row = x // self.columnCount()
                    col = x % self.columnCount()
                    
                    if subject.id == self.cls.timetable.table[self.cls.level.weekdays[col]][row].id:
                        free_period = FreePeriod()
                        
                        self.setItem(row, col, TimetableItem(free_period, self.cls))
                        self.cls.timetable.table[self.cls.level.weekdays[col]][row] = free_period
                        
                        if (l_s_key := (self.cls.level.weekdays[col], row + 1)) in self.cls.locked_subjects:
                            self.cls.locked_subjects.pop(l_s_key)
                        
                        ttbl_rem_amt -= 1
                    
                    if not ttbl_rem_amt:
                        break
            
            if not ttbl_rem_amt and self.generation_settings.get(subject.id) is not None:
                self.generation_settings.removeSubject(subject.id)
    
    def update_subject_name(self, subject: Subject | CombinedSubject):
        for col, periods in enumerate(self.cls.timetable.table.values()):
            for row, subj in enumerate(periods):
                if subj.id == subject.id:
                    item: TimetableItem = self.item(row, col)
                    
                    if item is not None:
                        item.update()
        
        for label in self.remainder_labels:
            label.update_info()


class SchoolTimetableEditor(BaseWidget):
    generation_crashed = pySignal(object, object)

    def __init__(self, window: QMainWindow, option_button: QPushButton, sync: SyncManager):
        super().__init__()
        
        self._window = window
        self.option_button = option_button
        self.sync = sync
        
        self.name = self.option_button.text()

        self.setAcceptDrops(True)

        self.remainder_source_ref: Optional[TimetableItem] = None

        self.combination_widgets: dict[ID, CombinationEditor] = {}

        self.class_generator_threads: dict[tuple[str, ID], Thread] = {}
        self._generation_widgets: dict[tuple[str, ID], list[QWidget]] = {}
        self._generation_clear_callbacks: dict[tuple[str, ID], Callable] = {}

        self.generation_crashed.connect(
            self._handle_generation_error,
            Qt.ConnectionType.QueuedConnection
        )

        # Scroll area
        self.scroll_widget = BaseScrollWidget()
        self.scroll_widget.getScrollWidget().setWidgetResizable(True)
        self.scroll_widget.getScrollWidget().setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        self.central_widget = BaseWidget()
        self.central_widget.addStretch()
        self.central_widget.setSpacing(20)

        self.scroll_widget.addWidget(self.central_widget)

        # Timetable data
        self.level_randomize_cbs: dict[ID, QCheckBox] = {}
        self.cls_randomize_cbs: dict[CLASS_ID, QCheckBox] = {}
        self.label_data: dict[ID | CLASS_ID, QLabel] = {}

        self.timetable_widgets: dict[
            ID, dict[CLASS_ID, ClassTimetable]
        ] = {}

        self.classes_widget: dict[
            ID, tuple[WidgetDropdown, dict[CLASS_ID, BaseWidget]]
        ] = {}

        self.everyday_widgets: dict[CLASS_ID, Optional[BaseWidget]] = {}
        self.ttbl_day_trackers: dict[
            ID, dict[QComboBox, list]
        ] = {}

        for cls_level in SCHOOL.class_levels.values():
            self.add_timetable_level(cls_level)

            for cls in cls_level.classes.values():
                self.add_timetable_class(cls)

        self.settings_widget = TimetableSettings(self, sync)

        self.addWidget(self.settings_widget)
        self.addWidget(self.scroll_widget)

    def _init_after(self):
        from .settings import SubjectsMainWidget, StaffMainWidget, ClassLevelsMainWidget
        
        self.subjects_widget: SubjectsMainWidget = self._window.subjects_widget
        self.staff_widget: StaffMainWidget = self._window.staff_widget
        self.class_level_widget: ClassLevelsMainWidget = self._window.classes_widget
    
    def goto_timetable_items(self, cls: Class, highlight_points: list[tuple[str, int]], subject_id: ID):
        def func2():
            def reset():
                for item, bg, rd in highlight_info:
                    item.setBackground(bg)
                    
                    if rd in self.settings_widget.clash_overlay.rects:
                        self.settings_widget.clash_overlay.rects.remove(rd)
                    
                    if rd in self.settings_widget.clash_overlay.rects:
                        self.settings_widget.island_overlay.rects.remove(rd)
                    
                    self.update()
            
            color = QColor(THEME_MANAGER.process_stylesheet("{fg2}"))
            
            ttbl = self.timetable_widgets[cls.level.id][cls.id]
            ttbl_wrapper_widget = self.classes_widget[cls.level.id][1][cls.id]
            
            self.scroll_widget.scroll_to(ttbl_wrapper_widget, 100)
            
            highlight_info = []
            
            for day, row in highlight_points:
                item = ttbl.item(row, cls.level.weekdays.index(day))
                
                highlight_info.append((item, item.background(), (cls, day, row, color, cls.subjects[subject_id])))
                
                item.setSelected(True)
                item.setBackground(color)
                
                self.settings_widget.clash_overlay.rects.append(highlight_info[-1][1])
                self.settings_widget.island_overlay.rects.append(highlight_info[-1][1])
            
            QTimer.singleShot(2500, reset)
        
        cls_lvl_widget = self.classes_widget[cls.level.id][0]
        
        if not cls_lvl_widget.widget.isVisible():
            cls_lvl_widget.toogle()
            
            QTimer.singleShot(100, func2)
        else:
            func2()
    
    # ------------------------------------------------------------------
    # Generation thread management
    # ------------------------------------------------------------------

    def _start_generation(
        self,
        task_id: tuple[str, ID],
        function: Callable,
        widgets: list[QWidget],
        clear_callback: Optional[Callable] = None,
        finished_callback: Optional[Callable] = None
    ) -> bool:

        if self.class_generator_threads:
            QMessageBox.warning(
                self,
                "Generation Already Running",
                "Another timetable operation is currently running.\n"
                "Please wait for it to finish."
            )
            return False

        thread = Thread(function, self.window())
        thread.task_id = task_id

        self.class_generator_threads[task_id] = thread
        self._generation_widgets[task_id] = widgets

        if clear_callback is not None:
            self._generation_clear_callbacks[task_id] = clear_callback

        for widget in widgets:
            widget.setEnabled(False)

        thread.crashed.connect(
            lambda error, current_thread=thread:
                self.generation_crashed.emit(current_thread, error)
        )

        thread.finished.connect(
            lambda: self._generation_finished(finished_callback),
            Qt.ConnectionType.QueuedConnection
        )

        thread.start()

        return True

    def _generation_finished(self, finished_callback: Optional[Callable] = None):
        thread = self.sender()

        if not isinstance(thread, Thread):
            return

        task_id = thread.task_id

        widgets = self._generation_widgets.pop(task_id, [])

        for widget in widgets:
            if widget is not None:
                widget.setEnabled(True)

        self.class_generator_threads.pop(task_id, None)
        self._generation_clear_callbacks.pop(task_id, None)
        
        if finished_callback:
            finished_callback()
        
        thread.deleteLater()

    def _handle_generation_error(self, thread: Thread, error: Exception):
        if not isinstance(thread, Thread):
            return

        task_id = thread.task_id

        if isinstance(error, TimetableGeneratorError):
            response = QMessageBox.critical(
                self,
                error.__class__.__name__,
                str(error)
                + "\n\nWould you still like to keep the timetable "
                  "the way it is?",
                QMessageBox.StandardButton.Yes
                | QMessageBox.StandardButton.No
            )

            if response == QMessageBox.StandardButton.No:
                clear_callback = self._generation_clear_callbacks.get(task_id)

                if clear_callback is not None:
                    clear_callback()

        else:
            QMessageBox.critical(
                self,
                error.__class__.__name__,
                str(error)
            )

    def _generation_is_running(self) -> bool:
        return any(
            thread.isRunning()
            for thread in self.class_generator_threads.values()
        )

    # ------------------------------------------------------------------
    # General helpers
    # ------------------------------------------------------------------
    
    def is_yes_msg_box(self, title: str, content: str):
        return QMessageBox.StandardButton.Yes == QMessageBox.warning(
            self,
            title,
            content,
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No
        )

    def remainder_unfocused(self):
        self.remainder_source_ref = None

    def make_ds_func(self, label: ExtraSubjectDraggableLabel):
        def func(event):
            self.remainder_source_ref = label

            drag = QDrag(label)

            mime_data = QMimeData()
            mime_data.setText(label.subject.name.short())

            drag.setMimeData(mime_data)

            pixmap = label.grab()

            drag.setPixmap(pixmap)
            drag.setHotSpot(event.pos())

            drag.destroyed.connect(
                lambda: self.remainder_unfocused()
            )

            drag.exec()

        return func

    # ------------------------------------------------------------------
    # Class-level settings
    # ------------------------------------------------------------------

    def make_class_level_settings(self, cls_level: ClassLevel):
        widget = BaseScrollWidget()
        widget.setContentsMargins(10, 10, 10, 10)
        widget.setProperty("class", "Borderless")
        widget.setFixedSize(550, 450)

        level_id = cls_level.id

        def _generate():
            for cls in cls_level.classes.values():
                cls.timetable.generate(
                    self.timetable_widgets[level_id][cls.id]
                )

        def _scramble():
            for cls in cls_level.classes.values():
                cls.timetable.scramble(
                    self.timetable_widgets[level_id][cls.id]
                )

        def _clear():
            for ttbl in self.timetable_widgets[level_id].values():
                ttbl.clear_timetable()

            self.window().saved_state_changed.emit(True)

        def generate_timetables():
            if self._generation_is_running():
                QMessageBox.warning(
                    self,
                    "Generation Already Running",
                    "Another timetable operation is currently running."
                )
                return

            if not self.is_yes_msg_box(
                "Action Irreversible",
                "This action cannot be reversed.\n"
                "All information for this level will be overwritten."
            ):
                return

            _clear()
            
            self.classes_widget[cls_level.id][0].setDisabled(True)
            
            self._start_generation(
                ("level", level_id),
                _generate,
                list(self.timetable_widgets[level_id].values()),
                _clear,
                lambda: self.classes_widget[cls_level.id][0].setDisabled(False)
            )

        def scramble_timetables():
            if self._generation_is_running():
                QMessageBox.warning(
                    self,
                    "Generation Already Running",
                    "Another timetable operation is currently running."
                )
                return

            if not self.is_yes_msg_box(
                "Action Irreversible",
                "This action cannot be reversed.\n"
                "All information for this level will be overwritten."
            ):
                return

            _clear()

            self.classes_widget[cls_level.id][0].setDisabled(True)
            
            self._start_generation(
                ("level", level_id),
                _scramble,
                list(self.timetable_widgets[level_id].values()),
                _clear,
                lambda: self.classes_widget[cls_level.id][0].setDisabled(False)
            )

        def clear_timetable():
            if self._generation_is_running():
                QMessageBox.warning(
                    self,
                    "Operation Running",
                    "You cannot clear the timetable while it is being generated."
                )
                return

            if not self.is_yes_msg_box(
                "Action Irreversible",
                "This action cannot be reversed.\n"
                "All information for this level will be overwritten."
            ):
                return

            _clear()

        def period_amt_changed(curr_period_amt: int):
            if self._generation_is_running():
                return

            breakperiod_edit.blockSignals(True)
            breakperiod_edit.max_num = curr_period_amt
            breakperiod_edit.blockSignals(False)

            for ttbl in self.timetable_widgets[level_id].values():
                ttbl.set_period_amt(curr_period_amt)

            cls_level.period_amount = curr_period_amt

            self.window().saved_state_changed.emit(True)

        def break_period_changed(curr_break_period: int):
            if self._generation_is_running():
                return

            for ttbl in self.timetable_widgets[level_id].values():
                ttbl.set_break_period(curr_break_period)

            cls_level.break_period = curr_break_period

            self.window().saved_state_changed.emit(True)

        def randomize(state: bool):
            if state and all(
                cb.isChecked()
                for cb in self.level_randomize_cbs.values()
            ):
                if not self.settings_widget.randomize_button.isChecked():
                    self.settings_widget.randomize_button.click()

            else:
                self.settings_widget.randomize_button.blockSignals(True)
                self.settings_widget.randomize_button.setChecked(False)
                self.settings_widget.randomize_button.blockSignals(False)

            for cls_id in SCHOOL.class_levels[level_id].classes:
                checkbox = self.cls_randomize_cbs.get(cls_id)

                if checkbox is not None and state != checkbox.isChecked():
                    checkbox.click()

            if not _init:
                self.window().saved_state_changed.emit(True)

        # --------------------------------------------------------------
        # Period timing
        # --------------------------------------------------------------

        def _add_everyday(set_default: bool = True):
            widg = BaseWidget()
            widg.setProperty("class", "SpecialBG2 BorderRadiused")

            if set_default:
                SCHOOL.settings.TIMETABLE_time_settings[level_id][
                    "Everyday"
                ] = SCHOOL.settings.DEFAULT_timetable_time_setting.copy()

            evd = SCHOOL.settings.TIMETABLE_time_settings[level_id]["Everyday"]

            def update_time_labels():
                for ttbl in self.timetable_widgets[level_id].values():
                    ttbl.setVerticalHeaderLabels(
                        evd.get_timetable_stamps(
                            cls_level.period_amount,
                            cls_level.break_period
                        )
                    )

            widg.addWidget(QLabel("<b>Everyday</b>"))

            widg.addWidget(
                pde := PeriodDurationEditor(self, evd)
            )

            pde.startTimeChanged.connect(update_time_labels)
            pde.intervalChanged.connect(update_time_labels)
            pde.breakTimeChanged.connect(update_time_labels)

            self.everyday_widgets[level_id] = widg
            timing_widget.insertWidget(0, widg)

        def new_day_added(
            def_day: Optional[str],
            time_setting: TimetableTime
        ):
            days = [
                day
                for day in cls_level.weekdays
                if day not in SCHOOL.settings.TIMETABLE_time_settings[level_id]
                or day == def_day
            ]

            if time_setting is None:
                time_setting = SCHOOL.settings.TIMETABLE_time_settings[level_id][days[0]] = SCHOOL.settings.DEFAULT_timetable_time_setting.copy()

            days_0 = def_day or days[0]

            def _add_day(day: str):
                for cb in self.ttbl_day_trackers[level_id]:
                    if cb != day_cb:
                        if day not in self.ttbl_day_trackers[level_id][cb][1]:
                            cb.addItem(day)
                            self.ttbl_day_trackers[level_id][cb][1].append(day)

            def _remove_day(day: str):
                for cb in self.ttbl_day_trackers[level_id]:
                    if cb != day_cb:
                        if day in self.ttbl_day_trackers[level_id][cb][1]:
                            index = self.ttbl_day_trackers[level_id][cb][1].index(day)

                            cb.removeItem(index)
                            self.ttbl_day_trackers[level_id][cb][1].remove(day)

            def set_day(day: str):
                prev_day = self.ttbl_day_trackers[level_id][day_cb][0]

                if prev_day == day:
                    return

                settings = SCHOOL.settings.TIMETABLE_time_settings[level_id]

                settings[day] = settings.pop(prev_day)

                _remove_day(day)

                for current_day in cls_level.weekdays:
                    if current_day not in settings:
                        _add_day(current_day)

                self.ttbl_day_trackers[level_id][day_cb][0] = day

            def removed():
                if self.everyday_widgets[level_id] is None:
                    _add_everyday()
                    add_new_day_pb.setDisabled(False)

                timing_widget.removeWidget(day_time_widget)
                day_time_widget.deleteLater()

                SCHOOL.settings.TIMETABLE_time_settings[level_id].pop(
                    day_cb.currentText(),
                    None
                )

                self.ttbl_day_trackers[level_id].pop(day_cb, None)

                _add_day(day_cb.currentText())

            day_cb = QComboBox()
            day_cb.addItems(days)
            day_cb.currentTextChanged.connect(set_day)

            self.ttbl_day_trackers[level_id][day_cb] = [
                days_0,
                days.copy()
            ]

            if not def_day:
                _remove_day(days[0])

            day_time_widget = BaseWidget()
            day_time_widget.setProperty(
                "class",
                "Bordered BorderRadiused"
            )

            cancel_pb = QPushButton("×")
            cancel_pb.setProperty("class", "SettingEntryClose")
            cancel_pb.clicked.connect(removed)

            top_widget = BaseWidget(QHBoxLayout)
            top_widget.addWidget(day_cb)
            top_widget.addStretch()
            top_widget.addWidget(cancel_pb)

            day_time_widget.addWidget(top_widget)

            day_time_widget.addWidget(
                PeriodDurationEditor(self, time_setting)
            )

            timing_widget.insertWidget(
                len(timing_widget.getChildren(BaseWidget)),
                day_time_widget
            )

            if (
                len(days) == 1
                and self.everyday_widgets[level_id] is not None
            ):
                timing_widget.removeWidget(
                    self.everyday_widgets[level_id]
                )

                self.everyday_widgets[level_id].deleteLater()
                self.everyday_widgets[level_id] = None

                SCHOOL.settings.TIMETABLE_time_settings[level_id].pop(
                    "Everyday",
                    None
                )

                add_new_day_pb.setDisabled(True)

            if def_day is not None:
                day_cb.blockSignals(True)
                day_cb.setCurrentIndex(days.index(def_day))
                day_cb.blockSignals(False)

            timing_widget.scroll_to(day_time_widget, 100)

            if def_day is None:
                self.window().saved_state_changed.emit(True)

        # --------------------------------------------------------------
        # Settings UI
        # --------------------------------------------------------------

        _init = True

        period_amt_edit = NumberLineEdit(
            cls_level.period_amount,
            1,
            25
        )

        period_amt_edit.setPlaceholderText("Periods Amt")
        period_amt_edit.textChanged.connect(period_amt_changed)

        breakperiod_edit = NumberLineEdit(
            cls_level.break_period,
            period_amt_edit.min_num,
            period_amt_edit.number()
        )

        breakperiod_edit.setPlaceholderText("Break period")
        breakperiod_edit.textChanged.connect(break_period_changed)

        dotw_button = QPushButton("Days of the week")

        dotw_dialog = DOTW_Editor(
            f"Select the days of the week for {cls_level.name.full()}",
            self,
            level_id,
            self.sync
        )

        dotw_button.clicked.connect(
            lambda: dotw_dialog.exec()
        )

        generate_button = QPushButton("Generate")
        generate_button.clicked.connect(generate_timetables)

        scramble_button = QPushButton("Scramble")
        scramble_button.clicked.connect(scramble_timetables)

        clear_button = QPushButton("Clear")
        clear_button.clicked.connect(clear_timetable)

        randomize_button = QCheckBox("Randomize")
        randomize_button.clicked.connect(randomize)

        timing_area_widget = BaseWidget()

        timing_widget = BaseScrollWidget()
        timing_widget.setSpacing(20)
        timing_widget.setFixedHeight(200)
        timing_widget.addStretch()

        add_new_day_pb = QPushButton("Add new")
        add_new_day_pb.clicked.connect(
            lambda: new_day_added(None, None)
        )

        timing_area_widget.addWidget(timing_widget)
        timing_area_widget.addWidget(
            add_new_day_pb,
            alignment=Qt.AlignmentFlag.AlignRight
        )

        for name, content in SCHOOL.settings.TIMETABLE_time_settings[
            level_id
        ].items():
            if name == "Everyday":
                _add_everyday(False)
            else:
                new_day_added(name, content)

        widget.addWidget(
            LabeledWidget("Period Amount", period_amt_edit),
            alignment=Qt.AlignmentFlag.AlignLeft
        )

        widget.addWidget(
            LabeledWidget("Break Period   ", breakperiod_edit),
            alignment=Qt.AlignmentFlag.AlignLeft
        )

        widget.addSpacing(5)

        widget.addWidget(
            dotw_button,
            alignment=Qt.AlignmentFlag.AlignRight
        )

        widget.addWidget(
            SeperatorWidget(Qt.Orientation.Horizontal, 20, None, 2)
        )

        widget.addWidget(generate_button)
        widget.addWidget(scramble_button)
        widget.addWidget(clear_button)

        widget.addWidget(
            SeperatorWidget(Qt.Orientation.Horizontal, 20, None, 2)
        )

        widget.addWidget(randomize_button)

        widget.addWidget(
            SeperatorWidget(Qt.Orientation.Horizontal, 20, None, 2)
        )

        widget.addWidget(QLabel("<b>Combined Subjects</b>"))
        widget.addWidget(self.combination_widgets[level_id])

        widget.addWidget(
            SeperatorWidget(Qt.Orientation.Horizontal, 20, None, 2)
        )

        widget.addWidget(QLabel("<b>Period Timing</b>"))
        widget.addWidget(timing_area_widget)

        self.level_randomize_cbs[level_id] = randomize_button

        _init = False

        return widget

    # ------------------------------------------------------------------
    # Add timetable level
    # ------------------------------------------------------------------
    
    def get_dp_title(self, id: ID):
        label = QLabel(None)
        
        parent_link = SVG_Link("src/images/svg/square-arrow-up-right-exit.svg", THEME_MANAGER.pallete_get("fg3"), THEME_MANAGER.pallete_get("fg1"))
        parent_link.clicked.connect(lambda: self.class_level_widget.goto_entry(id))
        parent_link.middle_clicked.connect(lambda: self.class_level_widget.goto_entry_settings(id))
        
        widget = BaseWidget(QHBoxLayout)
        widget.setProperty("class", "NoBackground")
        
        widget.addWidget(label)
        widget.addWidget(parent_link)
        
        return widget, label
    
    def add_timetable_level(self, cls_level: ClassLevel):
        level_id = cls_level.id

        if level_id not in SCHOOL.gen_data.combined_subjects:
            SCHOOL.gen_data.combined_subjects[level_id] = []

        self.combination_widgets[level_id] = CombinationEditor(
            self,
            cls_level
        )

        self.timetable_widgets[level_id] = {}

        body_widget = BaseWidget()
        
        w, label = self.get_dp_title(level_id)
        
        level_widget = WidgetDropdown(w, body_widget)
        level_widget.toogle()
        
        self.ttbl_day_trackers[level_id] = {}

        self.label_data[level_id] = label

        self.classes_widget[level_id] = (
            level_widget,
            {}
        )

        settings_menu_widget = self.make_class_level_settings(cls_level)

        level_widget.header.addWidget(
            IconToolBarOption(
                settings_menu_widget,
                title="☰"
            )
        )

        self.central_widget.insertWidget(
            len(self.central_widget.getChildren()),
            level_widget
        )

        self.update_class_level_name(cls_level)

    # ------------------------------------------------------------------
    # Add timetable class
    # ------------------------------------------------------------------

    def add_timetable_class(self, cls: Class):
        cls_id = cls.id
        level_id = cls.level.id

        def randomize(state: bool):
            if state and all(
                cb.isChecked()
                for cb in self.cls_randomize_cbs.values()
            ):
                self.level_randomize_cbs[level_id].setChecked(True)

            else:
                self.level_randomize_cbs[level_id].blockSignals(True)
                self.level_randomize_cbs[level_id].setChecked(False)
                self.level_randomize_cbs[level_id].blockSignals(False)

                self.settings_widget.randomize_button.blockSignals(True)
                self.settings_widget.randomize_button.setChecked(False)
                self.settings_widget.randomize_button.blockSignals(False)

            SCHOOL.gen_data.randomize[cls_id] = state

            if not _init:
                self.window().saved_state_changed.emit(True)

        def _generate():
            cls.timetable.generate(
                self.timetable_widgets[level_id][cls_id]
            )

        def _scramble():
            cls.timetable.scramble(
                self.timetable_widgets[level_id][cls_id]
            )

        def _clear():
            timetable.clear_timetable()

        def generate_timetable():
            if self._generation_is_running():
                QMessageBox.warning(
                    self,
                    "Generation Already Running",
                    "Another timetable operation is currently running."
                )
                return

            if not self.is_yes_msg_box(
                "Action Irreversible",
                "This action cannot be reversed.\n"
                "All information for this class will be overwritten."
            ):
                return

            timetable.clear_timetable()
            
            self.classes_widget[level_id][1][cls_id].setDisabled(True)
            
            self._start_generation(
                ("class", cls_id),
                _generate,
                [timetable],
                _clear,
                lambda: self.classes_widget[level_id][1][cls_id].setDisabled(False)
            )

        def scramble_timetable():
            if self._generation_is_running():
                QMessageBox.warning(
                    self,
                    "Generation Already Running",
                    "Another timetable operation is currently running."
                )
                return

            if not self.is_yes_msg_box(
                "Action Irreversible",
                "This action cannot be reversed.\n"
                "All information for this class will be overwritten."
            ):
                return

            timetable.clear_timetable()

            self.classes_widget[level_id][1][cls_id].setDisabled(True)
            
            self._start_generation(
                ("class", cls_id),
                _scramble,
                [timetable],
                _clear,
                lambda: self.classes_widget[level_id][1][cls_id].setDisabled(False)
            )

        def clear_timetable():
            if self._generation_is_running():
                QMessageBox.warning(
                    self,
                    "Operation Running",
                    "You cannot clear the timetable while it is being generated."
                )
                return

            if not self.is_yes_msg_box(
                "Action Irreversible",
                "This action cannot be reversed.\n"
                "All information for this class will be overwritten."
            ):
                return

            timetable.clear_timetable()

        # --------------------------------------------------------------
        # Class settings UI
        # --------------------------------------------------------------

        settings_menu = BaseWidget()
        settings_menu.setContentsMargins(10, 10, 10, 10)
        settings_menu.setWindowFlags(Qt.WindowType.Popup)

        toogle_button = IconToolBarOption(
            settings_menu,
            title="☰"
        )

        widget = BaseWidget()
        widget.setProperty("class", "TimetableWidget")

        class_header = BaseWidget(QHBoxLayout)
        class_header.setProperty("class", "NoBackground")
        class_header.setContentsMargins(0, 0, 0, 0)
        
        class_name_label = CustomLabel()
        class_name_label.setProperty("class", "Link2 Title")
        class_name_label.setCursor(Qt.CursorShape.PointingHandCursor)
        class_name_label.clicked.connect(lambda: singleShotDaisyChain(lambda: self.class_level_widget.goto_entry(level_id), lambda: self.class_level_widget.widgets[level_id].sub_class_list.get(cls_id).click()))
        
        self.label_data[cls_id] = class_name_label

        class_header.addWidget(class_name_label)
        class_header.addStretch()
        class_header.addWidget(toogle_button)

        class_widget = BaseWidget(QHBoxLayout)
        class_widget.setProperty("class", "NoBackground")

        sidebar_widget = BaseWidget()
        sidebar_widget.setProperty("class", "NoBackground")

        timetable = ClassTimetable(cls, self)

        self.timetable_widgets[level_id][cls_id] = timetable

        generate_button = QPushButton("Generate")
        generate_button.clicked.connect(generate_timetable)

        scramble_button = QPushButton("Scramble")
        scramble_button.clicked.connect(scramble_timetable)

        clear_button = QPushButton("Clear")
        clear_button.clicked.connect(clear_timetable)

        randomize_button = QCheckBox("Randomize")
        randomize_button.clicked.connect(randomize)

        _init = True

        if SCHOOL.gen_data.randomize.get(cls_id, False):
            randomize_button.click()

        _init = False

        settings_menu.addWidget(generate_button)
        settings_menu.addWidget(scramble_button)
        settings_menu.addWidget(clear_button)
        settings_menu.addSpacing(20)
        settings_menu.addWidget(randomize_button)
        settings_menu.addWidget(SeperatorWidget(Qt.Orientation.Horizontal, 20, None, 2))
        settings_menu.addWidget(QLabel("<b>Weight Settings</b>"))
        settings_menu.addWidget(timetable.generation_settings)

        class_widget.addWidget(timetable)
        class_widget.addWidget(sidebar_widget)

        sidebar_widget.addWidget(
            timetable.remainder_widget,
            alignment=Qt.AlignmentFlag.AlignHCenter
        )

        widget.addWidget(class_header)
        widget.addWidget(class_widget)

        self.classes_widget[level_id][0].widget.addWidget(widget)
        self.classes_widget[level_id][1][cls_id] = widget

        self.cls_randomize_cbs[cls_id] = randomize_button

        self.update_class_name(cls)

    # ------------------------------------------------------------------
    # Delete timetable level/class
    # ------------------------------------------------------------------

    def delete_timetable_level(self, cls_level_id: ID):
        if self._generation_is_running():
            return

        self.central_widget.removeWidget(
            self.classes_widget[cls_level_id][0]
        )

        self.classes_widget[cls_level_id][0].deleteLater()

        self.classes_widget.pop(cls_level_id)
        self.everyday_widgets.pop(cls_level_id)

        ttbl_content = self.timetable_widgets.pop(cls_level_id)

        self.combination_widgets.pop(cls_level_id)
        self.level_randomize_cbs.pop(cls_level_id)

        for cls_id in ttbl_content:
            self.cls_randomize_cbs.pop(cls_id, None)
            self.label_data.pop(cls_id, None)

        self.label_data.pop(cls_level_id, None)
        self.ttbl_day_trackers.pop(cls_level_id, None)

    def delete_timetable_class(self, cls: Class):
        if self._generation_is_running():
            return

        level_id = cls.level.id
        cls_id = cls.id

        self.classes_widget[level_id][0].widget.removeWidget(
            self.classes_widget[level_id][1][cls_id]
        )

        self.classes_widget[level_id][1][cls_id].deleteLater()

        self.timetable_widgets[level_id].pop(cls_id)
        self.classes_widget[level_id][1].pop(cls_id)

        self.cls_randomize_cbs.pop(cls_id, None)
        self.label_data.pop(cls_id, None)

    # ------------------------------------------------------------------
    # Update names and subjects
    # ------------------------------------------------------------------

    def update_class_level_name(self, class_level: ClassLevel):
        self.label_data[class_level.id].setText(
            f"<span style='font-size: 40px'>"
            f"{class_level.name.full()}"
            f"</span>"
        )

    def update_class_name(self, cls: Class):
        self.label_data[cls.id].setText(cls.name)

    def update_subject_name(
        self,
        subject: Subject | CombinedSubject,
        cls: Optional[Class] = None
    ):
        if cls is None:
            for lvl_id, lvl_ttbl_widgets in self.timetable_widgets.items():
                class_level = SCHOOL.class_levels[lvl_id]

                if subject.id not in class_level.subjects_occurence:
                    continue

                for ttbl in lvl_ttbl_widgets.values():
                    if subject.id not in ttbl.cls.subjects:
                        continue

                    ttbl.update_subject_name(subject)

        else:
            self.timetable_widgets[cls.level.id][cls.id].update_subject_name(
                subject
            )
