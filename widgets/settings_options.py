
from imports import *

from .base import *
from .timetable import *
from .user_interface import *

from AttendanceApp import AttendanceManager

_T = TypeVar("_T")
_K = TypeVar("_K")


class _Widget_DP_Option(BaseWidget):
    def __init__(self, cls: Class, action: Callable, entry_parent: "BaseSettingEntry"):
        super().__init__(QHBoxLayout)
        def f5(settings_screen: SettingsScreen):
            lvl_cls_maker: ClassLevel_ClassMaker = settings_screen.custom_settings_widgets["Create and edit the classes in this level"]
            
            settings_screen.scroll_widget.getScrollWidget().ensureWidgetVisible(lvl_cls_maker)
            
            editable_option_widget = lvl_cls_maker.main_area.get(cls.id)
            
            lvl_cls_maker.main_area.scroll_to(lvl_cls_maker.main_area.getWidgetRow(editable_option_widget), 100)
            editable_option_widget.start_editing()
        
        self.title_label = CustomLabel(cls.name)
        self.title_label.setProperty("class", "Link DefaultText")
        self.title_label.setCursor(Qt.CursorShape.PointingHandCursor)
        self.title_label.clicked.connect(lambda: entry_parent.goto_parent_settings("class levels", cls.level.id, f5))
        
        self.checkbox = QCheckBox()
        self.checkbox.clicked.connect(action)
        
        self.addSpacing(50)
        self.addWidget(self.title_label)
        self.addStretch()
        self.addWidget(self.checkbox)

class _SVG_Link(SvgWidget):
    clicked = pySignal()
    right_clicked = pySignal()
    middle_clicked = pySignal()
    
    def __init__(self, path: str, color: str, hover_color: str):
        super().__init__(path)
        
        self.color = color
        self.hover_color = hover_color
        
        self.set_all_colors(self.color)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
    
    def mousePressEvent(self, a0):
        super().mousePressEvent(a0)
        
        if a0.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        elif a0.button() == Qt.MouseButton.RightButton:
            self.right_clicked.emit()
        elif a0.button() == Qt.MouseButton.MiddleButton:
            self.middle_clicked.emit()
    
    def enterEvent(self, event):
        super().enterEvent(event)
        
        self.set_all_colors(self.hover_color)
    
    def leaveEvent(self, a0):
        super().leaveEvent(a0)
        
        self.set_all_colors(self.color)

class _SubjectOccuranceEdit(BaseWidget):
    def __init__(self, entry: ClassLevel, subject: Subject, entry_parent: BaseSettingEntry[ClassLevel]):
        super().__init__(QHBoxLayout)
        
        self.entry = entry
        
        self.setProperty("class", "SubjectClassViewEntry")
        
        w = BaseWidget(QHBoxLayout)
        w.setProperty("class", "NoBackground")
        
        subject_label = QLabel(QFontMetrics(self.font()).elidedText(subject.name.full(), Qt.TextElideMode.ElideRight, 100))
        subject_label.setProperty("class", "SubjectClassViewEntryName")
        subject_label.setFont(self.font())
        subject_label.setToolTip(subject.name.full())
        
        subject_link = _SVG_Link("src/images/svg/square-arrow-up-right-exit.svg", THEME_MANAGER.pallete_get("fg3"), THEME_MANAGER.pallete_get("fg1"))
        subject_link.clicked.connect(lambda: entry_parent.goto_parent("subjects", subject.id))
        subject_link.middle_clicked.connect(lambda: entry_parent.goto_parent_settings("subjects", subject.id))
        
        w.addWidget(subject_label)
        w.addWidget(subject_link)
        
        sub_widget = BaseWidget()
        sub_widget.setProperty("class", "SubjectClassViewEntryEdits")
        
        self.addWidget(w, alignment=Qt.AlignmentFlag.AlignCenter)
        self.addWidget(sub_widget, alignment=Qt.AlignmentFlag.AlignRight)
        
        self.per_day_edit = NumberLineEdit(self.entry.subjects_occurence[subject.id].day_max, 1, self.entry.subjects_occurence[subject.id].week_max)
        # self.per_day_edit.edit.setFixedWidth(50)
        self.per_day_edit.setPlaceholderText("Per day")
        
        self.per_week_edit = NumberLineEdit(self.entry.subjects_occurence[subject.id].week_max, 1, self.entry.subjects_occurence[subject.id].week_max + 1)
        # self.per_week_edit.edit.setFixedWidth(54)
        self.per_week_edit.setPlaceholderText("Per week")
        
        per_day_widget = BaseWidget(QHBoxLayout)
        per_day_widget.setProperty("class", "Edit")
        per_day_widget.setStyleSheet("QWidget.Edit{background: none} QLabel{background: none}")
        
        per_day_widget.addWidget(QLabel("<b>Per day</b>"))
        per_day_widget.addWidget(self.per_day_edit)
        
        per_week_widget = BaseWidget(QHBoxLayout)
        per_week_widget.setProperty("class", "Edit")
        per_week_widget.setStyleSheet("QWidget.Edit{background: none} QLabel{background: none}")
        
        per_week_widget.addWidget(QLabel("<b>Per week</b>"))
        per_week_widget.addWidget(self.per_week_edit)
        
        sub_widget.addWidget(per_day_widget)
        sub_widget.addWidget(per_week_widget)



class SettingOptionSelectionList[_T](BaseSelectionList[_T]):
    goto_name: str = NotImplemented
    
    def insertWidget(self, index, widget, stretch=None, alignment=None):
        w = BaseWidget()
        w.setProperty("class", "NoBackground")
        
        parent_link = _SVG_Link("src/images/svg/square-arrow-up-right-exit.svg", THEME_MANAGER.pallete_get("text"), THEME_MANAGER.pallete_get("fg3"))
        parent_link.clicked.connect(lambda: self._parent.goto_parent(self.goto_name, widget.id))
        parent_link.middle_clicked.connect(lambda: self._parent.goto_parent_settings(self.goto_name, widget.id))
        
        w.addWidget(parent_link)
        
        widget.addWidget(w)
        
        return super().insertWidget(index, widget, stretch, alignment)

class SettingOptionDropdownCheckBoxes[_K, _T](KeyedListScrollWidget[ID, WidgetDropdown[KeyedListWidget[_K, _T]]]):
    def __init__(self, parent: BaseSettingEntry, id: ID, sync: SyncManager, timetable_editor: SchoolTimetableEditor):
        super().__init__()
        
        self.id = id
        self._parent = parent
        self.sync = sync
        self.timetable_editor = timetable_editor
    
    def get_dp_title(self, text: str, parent_name: str, id: ID):
        parent_link = _SVG_Link("src/images/svg/square-arrow-up-right-exit.svg", THEME_MANAGER.pallete_get("fg3"), THEME_MANAGER.pallete_get("fg1"))
        parent_link.clicked.connect(lambda: self._parent.goto_parent(parent_name, id))
        parent_link.middle_clicked.connect(lambda: self._parent.goto_parent_settings(parent_name, id))
        
        widget = BaseWidget(QHBoxLayout)
        widget.setProperty("class", "NoBackground")
        
        widget.addWidget(QLabel(text))
        widget.addWidget(parent_link)
        
        return widget



class Subject_SelectionList(SettingOptionSelectionList[Teacher]):
    goto_name = "staff"
    
    def __init__(self, parent: BaseSettingEntry[Subject], id: ID, sync: SyncManager, timetable_editor: SchoolTimetableEditor):
        self.__init = True
        
        self.entry: Subject = SCHOOL.subjects[id]
        
        self.combined_subjects = [s for s in SCHOOL.subjects.values() if isinstance(s, CombinedSubject) and id in s.classes]
        
        selected, scope = self._get_list_data(id)
        
        super().__init__(parent, id, selected.items(), scope, sync)
        
        self.timetable_editor = timetable_editor
        
        self.teacher_info_list: KeyedListWidget[ID, QLabel] = self._parent.teacher_info_list
        
        self.__init = False
    
    def _get_list_data(self, id: ID):
        selected = {t_id: teacher for t_id, teacher in SCHOOL.teachers.items() if id in teacher.subjects}
        
        scope = SCHOOL.teachers
        if next(
                (
                    False
                    for cls in
                    self.entry.classes.values()
                    if (
                        (id in cls.subjects and cls.subjects[id].teacher is None) or
                        next(
                            (
                                True
                                for s in
                                self.combined_subjects
                                if (
                                    s.id in cls.subjects and
                                    next(
                                        (
                                            True
                                            for s_s in
                                            cls.subjects[s.id].subjects
                                            if s_s.id == id and s_s.teacher is None
                                        ),
                                        False
                                    )
                                )
                            ),
                            False
                        )
                    )
                ),
                True
            ) and self.entry.classes:
            scope = selected.copy()
        
        return selected, scope
    
    def item_selected(self, id: ID, _):
        teacher = SCHOOL.teachers[id]
        
        assign_teacher(teacher, self.id, entry=self._parent)
        
        self._parent.add_teacher_info(teacher)
        
        if not self.__init:
            self.sync.queue_operation(
                self.sync.generate_action_name(self._parent.i_parent.name, "entry", "subject", "teacher", "select"),
                self.entry.id,
                {
                    "id": id
                }
            )
    
    def item_removed(self, id: ID, _):
        c_subjects = [s for s in SCHOOL.subjects.values() if isinstance(s, CombinedSubject) and self.id in s.classes]
        
        deassign_teacher(SCHOOL.teachers[id], self.id, self.timetable_editor, c_subjects, entry=self._parent)
        
        _, scope = self._get_list_data(self.id)
        selected_ids = [item_id for item_id, item_widget in self.widgets.items() if isinstance(item_widget, SL_SelectedWidget)]
        
        for item_id, item in scope.items():
            if item_id not in selected_ids and item_id not in self.widgets:
                self.insertWidget(len(self.widgets), SL_UnSelectedWidget(self, item_id, item.name.full(), self.item_selected, self.item_removed, self._parent.window()))
        
        self.teacher_info_list.popWidget(id)
        
        if not self.__init:
            self.sync.queue_operation(
                self.sync.generate_action_name(self._parent.i_parent.name, "entry", "subject", "teacher", "deselect"),
                self.entry.id,
                {
                    "id": id
                }
            )

class Subject_DropdownCheckBoxes(SettingOptionDropdownCheckBoxes[CLASS_ID, _Widget_DP_Option]):
    def __init__(self, parent: BaseSettingEntry, id: ID, sync: SyncManager, timetable_editor: SchoolTimetableEditor):
        super().__init__(parent, id, sync, timetable_editor)
        
        self.__init = True
        
        self.entry = SCHOOL.subjects[self.id]
        
        self.setFixedSize(550, 400)
        
        self.main_guy_is_clicked = False
        self.mini_guy_is_clicked = False
        
        self.c_subjects = [s for s in SCHOOL.subjects.values() if isinstance(s, CombinedSubject) and self.id in s.classes]
        
        self.setContentsMargins(0, 0, 0, 0)
        
        self.class_check_box_tracker = {"widget_dp": {}, "main_cb": {}, "sub_cbs": {}, "min_rem": {}}
        
        self.class_info_list: KeyedListWidget[CLASS_ID, QLabel] = self._parent.class_info_list
        
        for lvl_id, widget in self.make_school_widget_dropdowns():
            self.addWidget(lvl_id, widget, alignment=Qt.AlignmentFlag.AlignTop)
        
        self.addStretch()
        
        self.__init = False
    
    def make_school_widget_dropdowns(self):
        widgets: list[tuple[ID, BaseWidget]] = []
        all_clicked_checkboxes: list[QCheckBox] = []
        
        for lvl_id, cls_lvl in SCHOOL.class_levels.items():
            week_total = (cls_lvl.period_amount - 1) * len(cls_lvl.weekdays)
            min_rem = min((week_total - sum((cls_lvl.subjects_occurence[s.id].week_max for s in cls.subjects.values() if s.id in cls_lvl.subjects_occurence), start=0) for cls in cls_lvl.classes.values()), default=week_total)
            
            check_box = QCheckBox()
            check_box.clicked.connect(self.make_main_checkbox_func(lvl_id))
            
            self.class_check_box_tracker["sub_cbs"][lvl_id] = {}
            self.class_check_box_tracker["main_cb"][lvl_id] = check_box
            self.class_check_box_tracker["min_rem"][lvl_id] = min_rem
            widget, to_be_clicked = self.make_level_dp_widget(lvl_id, cls_lvl)
            
            main_widget = self.class_check_box_tracker["widget_dp"][lvl_id] = WidgetDropdown(self.get_dp_title(cls_lvl.name.full(), "class levels", cls_lvl.id), widget)
            main_widget.header.addWidget(check_box)
            main_widget.setOpen(False)
            main_widget.setDisabled(self.id not in cls_lvl.subjects_occurence and min_rem <= 0)
            
            all_clicked_checkboxes.extend(to_be_clicked)
            
            widgets.append((lvl_id, main_widget))
        
        for cb in all_clicked_checkboxes:
            cb.click()
        
        return widgets
    
    def make_level_dp_widget(self, lvl_id: ID, cls_lvl: ClassLevel):
        dp_widget: KeyedListWidget[CLASS_ID, BaseWidget] = KeyedListWidget()
        dp_widget.setProperty("class", "DPC_Body")
        dp_widget.setSpacing(2)
        
        clicked_cbs: list[QCheckBox] = []
        
        for cls_id, cls in cls_lvl.classes.items():
            dp_widget_option = _Widget_DP_Option(cls, self.make_sub_checkbox_func(lvl_id, cls_id), self._parent)
            
            self.class_check_box_tracker["sub_cbs"][lvl_id][cls_id] = dp_widget_option.checkbox
            
            if cls.id in self.entry.classes and not dp_widget_option.checkbox.isChecked():
                clicked_cbs.append(dp_widget_option.checkbox)
            
            dp_widget.addWidget(cls_id, dp_widget_option)
        
        dp_widget.setVisible(False)
        
        return dp_widget, clicked_cbs
    
    def make_main_checkbox_func(self, lvl_id: ID):
        def checkbox_func(is_on):
            if not self.mini_guy_is_clicked:
                if not self.__init:
                    self._parent.window().saved_state_changed.emit(True)
                
                self.main_guy_is_clicked = True
                
                for c_box in self.class_check_box_tracker["sub_cbs"][lvl_id].values():
                    if is_on != c_box.isChecked():
                        c_box.click()
                
                self.main_guy_is_clicked = False
        
        return checkbox_func
    
    def make_sub_checkbox_func(self, lvl_id: ID, cls_id: CLASS_ID):
        def checkbox_func(on):
            if not self.__init:
                self.sub_checkbox_func(on, lvl_id, cls_id)
                self._parent.window().saved_state_changed.emit(True)
            
            if not self.main_guy_is_clicked:
                self.mini_guy_is_clicked = True
                
                if on:
                    lvl_set = set(SCHOOL.class_levels[lvl_id].classes)
                    intersect_set = set(self.entry.classes).intersection(lvl_set)
                    
                    if len(lvl_set) == len(intersect_set) and not self.class_check_box_tracker["main_cb"][lvl_id].isChecked():
                        self.class_check_box_tracker["main_cb"][lvl_id].click()
                else:
                    if self.class_check_box_tracker["main_cb"][lvl_id].isChecked():
                        self.class_check_box_tracker["main_cb"][lvl_id].click()
                
                self.mini_guy_is_clicked = False
        
        return checkbox_func
    
    def sub_checkbox_func(self, on: bool, lvl_id: ID, cls_id: CLASS_ID):
        lvl = SCHOOL.class_levels[lvl_id]
        cls = lvl.classes[cls_id]
        
        if on:
            assign_subject_class(self.entry, cls, self.timetable_editor, self._parent)
            
            name = self.sync.generate_action_name(self._parent.i_parent.name, "entry", "subject", "class", "select")
        else:
            deassign_subject_class(self.id, cls, self.timetable_editor, self.c_subjects, self._parent)
            
            name = self.sync.generate_action_name(self._parent.i_parent.name, "entry", "subject", "class", "deselect")
        
        if not self.__init:
            self.sync.queue_operation(
                name,
                self.entry.id,
                {
                    "level-id": lvl_id,
                    "class-id": cls_id
                }
            )

class CombinedSubject_SelectionList(SettingOptionSelectionList[Subject]):
    goto_name = "subjects"
    
    def __init__(self, parent: BaseSettingEntry, id: ID, sync: SyncManager, timetable_editor: SchoolTimetableEditor):
        self.__init = True
        
        self.entry: CombinedSubject = SCHOOL.subjects[id]
        
        self.selected_items = {s.id: s for s in self.entry.subjects}
        self.full_scope = {s_id: s for s_id, s in SCHOOL.subjects.items() if self._scope_check(s)}
        
        super().__init__(parent, id, self.selected_items.items(), self.full_scope, sync)
        
        self.timetable_editor = timetable_editor
        
        self.child_subjects_info_list: KeyedListWidget[ID, QLabel] = self._parent.child_subjects_info_list
        
        self.__init = False
        
    def _scope_check(self, subject: Subject | CombinedSubject):
        return isinstance(subject, Subject)
    
    def get_link(self, name: str):
        link = QLabel(name)
        link.setProperty("class", "Link")
        link.setCursor(Qt.CursorShape.PointingHandCursor)
        
        return link

    def item_selected(self, id, _):
        subject = SCHOOL.subjects[id]
        assign_combined_subject_sub_subject(self.entry, subject, self._parent.settings_screen.get_setting_widget(CombinedSubject_DropdownCheckBoxes), self._parent)
        
        for s_id, s in SCHOOL.subjects.items():
            if not self._scope_check(s) and s_id in self.full_scope:
                self.full_scope.pop(s_id)
                self.removeWidget(self.widgets[s_id])
        
        if not self.__init:
            self.sync.queue_operation(
                self.sync.generate_action_name(self._parent.i_parent.name, "entry", "combinedSubject", "subject", "select"),
                self.entry.id,
                {
                    "id": id
                }
            )
        
    def item_removed(self, id, _):
        deassign_combined_subject_sub_subject(self.entry, id, self.timetable_editor, self._parent.settings_screen.get_setting_widget(CombinedSubject_DropdownCheckBoxes), self._parent)
        
        for s_id, s in SCHOOL.subjects.items():
            if self._scope_check(s) and s_id not in self.full_scope and s_id not in self.selected_items:
                self.full_scope[s_id] = s
                self.insertWidget(len(self.full_scope) - 1, SL_UnSelectedWidget(self, s_id, s.name.full(), self.item_selected, self.item_removed, self._parent.window()))

        if not self.__init:
            self.sync.queue_operation(
                self.sync.generate_action_name(self._parent.i_parent.name, "entry", "combinedSubject", "subject", "deselect"),
                self.entry.id,
                {
                    "id": id
                }
            )

class CombinedSubject_DropdownCheckBoxes(SettingOptionDropdownCheckBoxes[ID, WidgetDropdown[KeyedListWidget[CLASS_ID, _Widget_DP_Option]]]):
    def __init__(self, parent: BaseSettingEntry, id: ID, sync: SyncManager, timetable_editor: SchoolTimetableEditor):
        super().__init__(parent, id, sync, timetable_editor)
        
        self.__init = True
        
        self.entry: CombinedSubject = SCHOOL.subjects[self.id]
        
        self.setFixedSize(550, 400)
        
        self.main_guy_is_clicked = False
        self.mini_guy_is_clicked = False
        
        self.setContentsMargins(0, 0, 0, 0)
        
        self.subject_check_box_tracker = {}
        self.class_check_box_tracker = {}
        
        self.offering_classes_info_list: KeyedListWidget[ID, LabeledField[KeyedListWidget[CLASS_ID, QLabel]]] = self._parent.offering_classes_info_list
        
        for subject in self.entry.subjects:
            self.addSubject(subject)
        
        self.addStretch()
        
        self.__init = False
    
    def get_link(self, name: str):
        link = QLabel(name)
        link.setProperty("class", "Link")
        link.setCursor(Qt.CursorShape.PointingHandCursor)
        
        return link
    
    def addSubject(self, subject: Subject):
        self.subject_check_box_tracker[subject.id] = {}
        self.class_check_box_tracker[subject.id] = {"widget_dp": {}, "main_cb": {}, "sub_cbs": {}, "cls_cb_widget": {}, "max_random": {}}
        
        self.subject_check_box_tracker[subject.id]["widget_dp"] = WidgetDropdown(self.get_dp_title(subject.name.full(), "subjects", subject.id), self.make_subject_widget(subject))
        
        self.insertWidget(subject.id, len(self.getChildren(WidgetDropdown)), self.subject_check_box_tracker[subject.id]["widget_dp"], alignment=Qt.AlignmentFlag.AlignTop)
        
        self.offering_classes_info_list.addWidget(subject.id, LabeledField(subject.cls_name(), KeyedListWidget()))
    
    def removeSubject(self, subjectID: ID):
        self.class_check_box_tracker.pop(subjectID)
        
        self.popWidget(subjectID)
        
        self.offering_classes_info_list.removeWidget(subjectID)
    
    def make_subject_widget(self, subject: Subject):
        widgets: list[tuple[ID, KeyedListWidget[CLASS_ID, BaseWidget]]] = []
        
        all_clicked = []
        
        cls_lvls = []
        for cls in subject.classes.values():
            if cls.level.id not in cls_lvls:
                cls_lvls.append(cls.level.id)
            else:
                continue
            
            select_all_check_box = QCheckBox()
            select_all_check_box.clicked.connect(self.make_select_all_checkbox_func(subject, cls.level.id))
            
            self.class_check_box_tracker[subject.id]["sub_cbs"][cls.level.id] = {}
            self.class_check_box_tracker[subject.id]["cls_cb_widget"][cls.level.id] = {}
            self.class_check_box_tracker[subject.id]["main_cb"][cls.level.id] = select_all_check_box
            widget, to_be_clicked = self.make_level_dp_widget(subject, cls.level)
            self.class_check_box_tracker[subject.id]["widget_dp"] = main_widget = WidgetDropdown(self.get_dp_title(cls.level.name.full(), "class levels", cls.level.id), widget)
            
            all_clicked.extend(to_be_clicked)
            
            widgets.append((cls.level.id, main_widget))
            
            main_widget.header.addWidget(select_all_check_box)
        
        for cb in all_clicked:
            cb.click()
        
        container_widget = KeyedListWidget()\
        
        for lvl_id, widget in widgets:
            container_widget.addWidget(lvl_id, widget, alignment=Qt.AlignmentFlag.AlignTop)
        
        container_widget.setVisible(False)
        
        return container_widget
    
    def make_level_dp_widget(self, subject: Subject, lvl: ClassLevel):
        dp_widget = KeyedListWidget()
        dp_widget.setProperty("class", "DPC_Body")
        dp_widget.setSpacing(2)
        
        clicked_cbs: list[QCheckBox] = []
        
        for cls_id, cls in subject.classes.items():
            if (
                    cls_id not in lvl.classes or
                    (subject.id in cls.subjects and cls.subjects[subject.id].teacher is not None and cls.id not in self.entry.classes[subject.id]) or
                    next((True for s in SCHOOL.subjects.values() if isinstance(s, CombinedSubject) and s.id != self.entry.id and subject.id in s.classes and cls_id in s.classes[subject.id]), False)
                ):
                continue
            
            dp_widget_option = _Widget_DP_Option(cls, self.make_sub_checkbox_func(subject, lvl.id, cls_id), self._parent)
            
            self.class_check_box_tracker[subject.id]["sub_cbs"][lvl.id][cls_id] = dp_widget_option.checkbox
            self.class_check_box_tracker[subject.id]["cls_cb_widget"][lvl.id][cls_id] = dp_widget_option
            
            if cls_id in self.entry.classes[subject.id]:
                clicked_cbs.append(dp_widget_option.checkbox)
            
            dp_widget.addWidget(cls.id, dp_widget_option)
        
        dp_widget.setVisible(False)
        
        return dp_widget, clicked_cbs
    
    def make_select_all_checkbox_func(self, subject: Subject, lvl_id: ID):
        def checkbox_func(is_on):
            if not self.mini_guy_is_clicked:
                self.main_guy_is_clicked = True
                
                for c_box in self.class_check_box_tracker[subject.id]["sub_cbs"][lvl_id].values():
                    if is_on != c_box.isChecked():
                        c_box.click()
                
                self.main_guy_is_clicked = False
                
                if not self.__init:
                    self._parent.window().saved_state_changed.emit(True)
        
        return checkbox_func
    
    def make_sub_checkbox_func(self, subject: Subject, lvl_id: ID, cls_id: CLASS_ID):
        def checkbox_func(on):
            if not self.__init:
                self.sub_checkbox_func(on, subject, lvl_id, cls_id)
                self._parent.window().saved_state_changed.emit(True)
            
            if not self.main_guy_is_clicked:
                self.mini_guy_is_clicked = True
                
                if on:
                    for c_id, cb in self.class_check_box_tracker[subject.id]["sub_cbs"][lvl_id].items():
                        if c_id != cls_id and not cb.isChecked():
                            break
                    else:
                        self.class_check_box_tracker[subject.id]["main_cb"][lvl_id].click()
                else:
                    if self.class_check_box_tracker[subject.id]["main_cb"][lvl_id].isChecked():
                        self.class_check_box_tracker[subject.id]["main_cb"][lvl_id].click()
                
                self.mini_guy_is_clicked = False
        
        return checkbox_func
    
    def sub_checkbox_func(self, on: bool, subject: Subject, lvl_id: ID, cls_id: CLASS_ID):
        cls = SCHOOL.class_levels[lvl_id].classes[cls_id]
        
        if on:
            assign_combined_subject_sub_subject_class(self.entry, subject.id, cls, self.timetable_editor, self._parent)
            
            name = self.sync.generate_action_name(self._parent.i_parent.name, "entry", "combinedSubject", "class", "select")
        else:
            deassign_combined_subject_sub_subject_class(self.entry, subject.id, cls, self.timetable_editor, self._parent)
            
            name = self.sync.generate_action_name(self._parent.i_parent.name, "entry", "combinedSubject", "class", "deselect")

        if not self.__init:
            self.sync.queue_operation(
                name,
                self.entry.id,
                {
                    "subject-id": subject.id,
                    "level-id": lvl_id,
                    "class-id": cls_id
                }
            )

class Teacher_SelectionList(SettingOptionSelectionList[Subject]):
    goto_name = "subjects"
    
    def __init__(self, parent: BaseSettingEntry, id: ID, sync: SyncManager, timetable_editor: SchoolTimetableEditor):
        self.__init = True
        
        self.entry = SCHOOL.teachers[id]
        
        self.combined_subjects = [s for s in SCHOOL.subjects.values() if isinstance(s, CombinedSubject)]
        scope = {s.id: s for s in SCHOOL.subjects.values() if self._scope_check(id, s)}
        
        super().__init__(parent, id, self.entry.subjects.items(), scope, sync)
        
        self.timetable_editor = timetable_editor
        
        self.subjects_info_list: KeyedListWidget[ID, QLabel] = self._parent.subjects_info_list
        
        self.__init = False
    
    def _scope_check(self, teacher_id: ID, subject: Subject | CombinedSubject):
        if not isinstance(subject, Subject):
            return False
        
        if not subject.classes:
            return True
        
        for cls in subject.classes.values():
            if subject.id in cls.subjects and (cls.subjects[subject.id].teacher is None or cls.subjects[subject.id].teacher.id == teacher_id):
                break
        else:
            for c_subject in self.combined_subjects:
                if subject.id in c_subject.classes:
                    for cls in c_subject.classes[subject.id].values():
                        if next((s.teacher is None or s.teacher.id == teacher_id for s in cls.subjects[c_subject.id].subjects if s.id == subject.id), False):
                            break
                    else:
                        continue
                    
                    break
            else:
                return False
        
        return True
    
    def get_link(self, name: str):
        link = QLabel(name)
        link.setProperty("class", "Link")
        link.setCursor(Qt.CursorShape.PointingHandCursor)
        
        return link
    
    def item_selected(self, id, _):
        assign_teacher(self.entry, id, self._parent.settings_screen.get_setting_widget(Teacher_DropdownCheckBoxes), self._parent)
        
        if not self.__init:
            self.sync.queue_operation(
                self.sync.generate_action_name(self._parent.i_parent.name, "entry", "teacher", "subject", "select"),
                self.entry.id,
                {
                    "id": id
                }
            )
    
    def item_removed(self, id, _):
        c_subjects = [s for s in SCHOOL.subjects.values() if isinstance(s, CombinedSubject) and id in s.classes]
        
        deassign_teacher(self.entry, id, self.timetable_editor, c_subjects, self._parent.settings_screen.get_setting_widget(Teacher_DropdownCheckBoxes), self._parent)
        
        if not self.__init:
            self.sync.queue_operation(
                self.sync.generate_action_name(self._parent.i_parent.name, "entry", "teacher", "subject", "deselect"),
                self.entry.id,
                {
                    "id": id
                }
            )

class Teacher_DropdownCheckBoxes(SettingOptionDropdownCheckBoxes[ID, WidgetDropdown[KeyedListWidget[CLASS_ID, _Widget_DP_Option]]]):
    def __init__(self, parent: BaseSettingEntry, id: ID, sync: SyncManager, timetable_editor: SchoolTimetableEditor):
        super().__init__(parent, id, sync, timetable_editor)
        
        self.__init = True
        
        self.entry = SCHOOL.teachers[self.id]
        
        self.setFixedSize(550, 400)
        
        self.main_guy_is_clicked = False
        self.mini_guy_is_clicked = False
        
        self.setContentsMargins(0, 0, 0, 0)
        
        self.subject_check_box_tracker = {}
        self.class_check_box_tracker = {}
        
        self.final_subject_class_selection_info_list: KeyedListWidget[ID, LabeledField[KeyedListWidget[CLASS_ID, QLabel]]] = self._parent.final_subject_class_selection_info_list
        
        for subject in self.entry.subjects.values():
            self.addSubject(subject)
        
        for c_subject in self.get_combined_subjects().values():
            self.addCombinedSubject(c_subject)
        
        self.addStretch()
        
        self.__init = False
    
    def addSubject(self, subject: Subject):
        if next((True for c in subject.classes.values() if subject.id in c.subjects), False):
            self.subject_check_box_tracker[subject.id] = {}
            self.class_check_box_tracker[subject.id] = {"widget_dp": {}, "main_cb": {}, "sub_cbs": {}, "cls_cb_widget": {}, "max_random": {}}
            
            self.subject_check_box_tracker[subject.id]["widget_dp"] = main_widget = WidgetDropdown(self.get_dp_title(subject.name.full(), "subjects", subject.id), self.make_subject_widget(subject))
            
            t_label: QLabel = main_widget.title_widget.getChildren()[0]
            
            t_label.setText(QFontMetrics(t_label.font()).elidedText(t_label.text(), Qt.TextElideMode.ElideRight, 200))
            t_label.setToolTip(t_label.text())
            
            self.insertWidget(subject.id, len(self.getChildren(WidgetDropdown)), main_widget, alignment=Qt.AlignmentFlag.AlignTop)
            
            self.final_subject_class_selection_info_list.addWidget(subject.id, LabeledField(subject.cls_name(), KeyedListWidget()))
    
    def addCombinedSubject(self, combined_subject: CombinedSubject):
        self.subject_check_box_tracker[combined_subject.id] = {}
        
        ccbt = self.class_check_box_tracker[combined_subject.id] = {}
        self.subject_check_box_tracker[combined_subject.id]["content"] = scbt = {}
        self.subject_check_box_tracker[combined_subject.id]["widget_dp"] = combined_subject_widget = WidgetDropdown(self.get_dp_title(combined_subject.name.full(), "subjects", combined_subject.id), self.c_make_subject_widget(combined_subject, scbt, ccbt))
        
        t_label: QLabel = combined_subject_widget.title_widget.getChildren()[0]
        
        t_label.setText(QFontMetrics(t_label.font()).elidedText(t_label.text(), Qt.TextElideMode.ElideRight, 200))
        t_label.setToolTip(t_label.text())
    
        self.insertWidget(combined_subject.id, len(self.getChildren(WidgetDropdown)), combined_subject_widget, alignment=Qt.AlignmentFlag.AlignTop)
    
    def removeSubject(self, subjectID: ID):
        if subjectID in self.subject_check_box_tracker:
            self.popWidget(subjectID)
            
            self.class_check_box_tracker.pop(subjectID)
            self.subject_check_box_tracker.pop(subjectID)
        
        self.final_subject_class_selection_info_list.popWidget(subjectID)
    
    def addCombinedSubjectSubSubject(self, combined_subject: CombinedSubject, subject: Subject, parent: KeyedListWidget | dict[ID, dict], scbt: dict[ID, dict], ccbt: dict[ID, dict]):
        if subject.id in self.entry.subjects and combined_subject.classes[subject.id]:
            scbt[subject.id] = {}
            ccbt[subject.id] = {"main_cb": {}, "widget_dp": {}, "sub_cbs": {}, "cls_cb_widget": {}, "max_random": {}}
            
            scbt[subject.id]["widget_dp"] = WidgetDropdown(self.get_dp_title(subject.name.full(), "subjects", subject.id), self.make_subject_widget(subject, scbt, ccbt, self.c_make_level_dp_widget, combined_subject))
            
            if isinstance(parent, BaseWidget):
                widget = parent
            elif isinstance(parent, dict):
                widget = parent["widget_dp"].widget
            
            widget.insertWidget(subject.id, len(widget.getChildren(WidgetDropdown)), scbt[subject.id]["widget_dp"], alignment=Qt.AlignmentFlag.AlignTop)
            
            self.final_subject_class_selection_info_list.addWidget(subject.id, LabeledField(subject.cls_name(), KeyedListWidget()))
    
    def removeCombinedSubjectSubSubject(self, combinedSubjectID: ID, subjectID: ID):
        ccbt = self.class_check_box_tracker[combinedSubjectID]
        scbt = self.subject_check_box_tracker[combinedSubjectID]["content"]
        
        if subjectID in scbt:
            self.subject_check_box_tracker[combinedSubjectID]["widget_dp"].widget.popWidget(subjectID)
            
            ccbt.pop(subjectID)
            scbt.pop(subjectID)
        
        self.final_subject_class_selection_info_list.popWidget(subjectID)
    
    def get_combined_subjects(self):
        return {s_id: s for s_id, s in SCHOOL.subjects.items() if isinstance(s, CombinedSubject) and next((True for s_s in s.subjects if s_s.id in self.entry.subjects), False)}
    
    def make_subject_widget(self, subject: Subject, scbt=None, ccbt=None, m_lvl_dp_w=None, combined_subject: Optional[CombinedSubject]=None):
        scbt = scbt or self.subject_check_box_tracker
        ccbt = ccbt or self.class_check_box_tracker
        m_lvl_dp_w = m_lvl_dp_w or self.make_level_dp_widget
        
        class_level_ids = (combined_subject and set([c.level.id for c in combined_subject.classes[subject.id].values()])) or set([c.level.id for c in subject.classes.values()])
        
        container_widget = KeyedListWidget()
        
        all_clicked: list[QCheckBox] = []
        
        for cls_level_id in class_level_ids:
            cls_level = SCHOOL.class_levels[cls_level_id]
            
            if combined_subject is not None or subject.id in cls_level.subjects_occurence:
                def rsma_func(number: Optional[int]):
                    SCHOOL.settings.TEACHER_rsma_mapping[cls_level.id] = number
                
                max_random_text_input = NumberLineEdit(SCHOOL.settings.TEACHER_rsma_mapping[cls_level.id] if SCHOOL.settings.TEACHER_rsma_mapping[cls_level.id] is not None else 1, 1, len(cls_level.classes))
                max_random_text_input.edit.setToolTip("Maximum Classes Taught")
                max_random_text_input.setVisible(False)  # This has been disabled for now
                max_random_text_input.textChanged.connect(rsma_func)
                
                is_random_check_box = QCheckBox("Random")
                
                select_all_check_box = QCheckBox("All")
                select_all_check_box.clicked.connect(self.make_select_all_checkbox_func(subject, cls_level.id, ccbt))
                
                if SCHOOL.settings.TEACHER_rsma_mapping[cls_level.id]:
                    all_clicked.append(is_random_check_box)
                
                ccbt[subject.id]["sub_cbs"][cls_level.id] = {}
                ccbt[subject.id]["cls_cb_widget"][cls_level.id] = {}
                ccbt[subject.id]["main_cb"][cls_level.id] = select_all_check_box
                widget, to_be_clicked = m_lvl_dp_w(subject, cls_level, ccbt, combined_subject)
                
                ccbt[subject.id]["widget_dp"][cls_level.id] = main_widget = WidgetDropdown(self.get_dp_title(cls_level.name.full(), "class levels", cls_level.id), widget)
                
                t_label = main_widget.title_widget.getChildren()[0]
                
                metrics = QFontMetrics(t_label.font())
                t_label.setText(metrics.elidedText(t_label.text(), Qt.TextElideMode.ElideRight, 200))
                t_label.setToolTip(t_label.text())
                
                main_widget.header.addWidget(max_random_text_input)
                # main_widget.header.addWidget(is_random_check_box)
                main_widget.header.addWidget(select_all_check_box)
                
                is_random_check_box.clicked.connect(self.make_random_checkbox_func(subject, cls_level.id, main_widget, max_random_text_input, rsma_func, ccbt))
                
                all_clicked.extend(to_be_clicked)
                
                container_widget.addWidget(cls_level.id, main_widget, alignment=Qt.AlignmentFlag.AlignTop)
        
        for cb in all_clicked:
            cb.click()
        
        container_widget.setVisible(False)
        
        return container_widget
    
    def make_level_dp_widget(self, subject: Subject, lvl: ClassLevel, *args):
        dp_widget = KeyedListWidget()
        dp_widget.setProperty("class", "DPC_Body")
        dp_widget.setSpacing(2)
        
        clicked_cbs: list[QCheckBox] = []
        
        for cls_id, cls in lvl.classes.items():
            if subject.id not in cls.subjects:
                continue
            
            u_subject = cls.subjects[subject.id]
            
            optionState = u_subject.teacher is not None and u_subject.teacher.id == self.entry.id
            is_disabled = u_subject.teacher is not None and u_subject.teacher.id != self.entry.id
            
            dp_widget_option = _Widget_DP_Option(cls, self.make_sub_checkbox_func(subject, lvl.id, cls_id), self._parent)
            
            if is_disabled:
                dp_widget_option.title_label.setStyleSheet(f"color: {THEME_MANAGER.pallete_get("disabled")}")
            
            dp_widget_option.checkbox.setDisabled(is_disabled)
            
            self.class_check_box_tracker[subject.id]["sub_cbs"][lvl.id][cls_id] = dp_widget_option.checkbox
            self.class_check_box_tracker[subject.id]["cls_cb_widget"][lvl.id][cls_id] = dp_widget_option
            
            if not is_disabled and optionState and SCHOOL.settings.TEACHER_rsma_mapping[lvl.id] is None:
                clicked_cbs.append(dp_widget_option.checkbox)
            
            if is_disabled:
                dp_widget_option.checkbox.setVisible(False)
                
                link_label = CustomLabel(u_subject.teacher.name.full())
                link_label.setProperty("class", "Link")
                link_label.setCursor(Qt.CursorShape.PointingHandCursor)
                link_label.clicked.connect(self.make_link_func(u_subject.teacher.id, u_subject.id, cls.id))
                
                dp_widget_option.addWidget(link_label)
            
            dp_widget.addWidget(cls.id, dp_widget_option)
        
        dp_widget.setVisible(False)
        
        return dp_widget, clicked_cbs
    
    def sub_checkbox_func(self, on: bool, lvl_id: ID, cls_id: ID, subject: Subject, *args):
        cls_level = SCHOOL.class_levels[lvl_id]
        cls = cls_level.classes[cls_id]
        
        if on:
            assign_subject_class_teacher(self.entry, subject.id, cls, self.timetable_editor, self._parent)
            
            name = self.sync.generate_action_name(self._parent.i_parent.name, "entry", "teacher", "subjectClass", "select")
        else:
            deassign_subject_class_teacher(subject.id, cls, self.timetable_editor, self._parent)
            
            name = self.sync.generate_action_name(self._parent.i_parent.name, "entry", "teacher", "subjectClass", "deselect")
        
        if not self.__init:
            self.sync.queue_operation(
                name,
                self.entry.id,
                {
                    "subject-id": subject.id,
                    "level-id": lvl_id,
                    "class-id": cls_id
                }
            )
    
    def make_link_func(self, t_id: ID, s_id: ID, cls_id: CLASS_ID):
        def func():
            if self._parent.settings_screen:
                self._parent.settings_screen.go_back()
                
                QTimer.singleShot(100, lambda: self._parent.i_parent.widgets[t_id].final_subject_class_selection_info_list.get(s_id).inner_widget.get(cls_id).click())
        
        return func
    
    def make_random_checkbox_func(self, subject: Subject, class_id: ID, widget_dp: WidgetDropdown, max_random_text_input: QLineEdit, rsma_func: Callable[[Optional[int]], None], ccbt=None):
        ccbt = ccbt or self.class_check_box_tracker
        
        def checkbox_func(on):
            if on:
                for c_box in ccbt[subject.id]["sub_cbs"][class_id].values():
                    if c_box.isChecked():
                        c_box.click()
                
                if ccbt[subject.id]["widget_dp"][class_id].toogle_icon.angle != 270:
                    ccbt[subject.id]["widget_dp"][class_id].toogle_icon.clicked.emit()
                
                if max_random_text_input.number() == -1:
                    max_random_text_input.setNumber(SCHOOL.settings.DEFAULT_max_classes)
                
                if not self.__init:
                    rsma_func(None)
            
            widget_dp.beDisabled(not on, True)
            max_random_text_input.setVisible(on)
            ccbt[subject.id]["widget_dp"][class_id].toogle_icon.setDisabled(on)
            
            if not self.__init:
                self._parent.window().saved_state_changed.emit(True)
        
        return checkbox_func
    
    def make_select_all_checkbox_func(self, subject: Subject, lvl_id: ID, ccbt=None):
        ccbt = ccbt or self.class_check_box_tracker
        
        def checkbox_func(is_on):
            if not self.mini_guy_is_clicked:
                self.main_guy_is_clicked = True
                
                for c_box in ccbt[subject.id]["sub_cbs"][lvl_id].values():
                    if is_on != c_box.isChecked() and c_box.isEnabled():
                        c_box.click()
                
                self.main_guy_is_clicked = False
                
                if not self.__init:
                    self._parent.window().saved_state_changed.emit(True)
        
        return checkbox_func
    
    def make_sub_checkbox_func(self, subject: Subject, lvl_id: ID, cls_id: CLASS_ID, ccbt=None, s_cb_f=None, *args):
        ccbt = ccbt or self.class_check_box_tracker
        s_cb_f = s_cb_f or self.sub_checkbox_func
        
        def checkbox_func(on):
            if not self.__init:
                s_cb_f(on, lvl_id, cls_id, subject, *args)
                self._parent.window().saved_state_changed.emit(True)
            
            if not self.main_guy_is_clicked:
                self.mini_guy_is_clicked = True
                
                if on:
                    for c_id, cb in ccbt[subject.id]["sub_cbs"][lvl_id].items():
                        if cb.isEnabled() and c_id != cls_id and not cb.isChecked():
                            break
                    else:
                        ccbt[subject.id]["main_cb"][lvl_id].click()
                else:
                    if ccbt[subject.id]["main_cb"][lvl_id].isChecked():
                        ccbt[subject.id]["main_cb"][lvl_id].click()
                
                self.mini_guy_is_clicked = False
        
        return checkbox_func
    
    def c_make_subject_widget(self, combined_subject: CombinedSubject, scbt: dict[ID, dict], ccbt: dict[ID, dict]):
        c_widget = KeyedListWidget()
        
        for subject in combined_subject.subjects:
            self.addCombinedSubjectSubSubject(combined_subject, subject, c_widget, scbt, ccbt)
        
        return c_widget
    
    def c_make_level_dp_widget(self, subject: Subject, lvl: ClassLevel, ccbt: dict[ID, dict], combined_subject: CombinedSubject):
        dp_widget = KeyedListWidget()
        dp_widget.setProperty("class", "DPC_Body")
        dp_widget.setSpacing(2)
        
        clicked_cbs: list[QCheckBox] = []
        
        for cls_id in subject.classes:
            cls = SCHOOL.class_levels[lvl.id].classes[cls_id]
            
            if cls_id not in combined_subject.classes[subject.id]:
                continue
            
            u_subject = next(s for s in cls.subjects[combined_subject.id].subjects if s.id == subject.id)
            
            optionState = u_subject.teacher is not None and u_subject.teacher.id == self.entry.id
            is_disabled = u_subject.teacher is not None and u_subject.teacher.id != self.entry.id
            
            dp_widget_option = _Widget_DP_Option(cls, self.make_sub_checkbox_func(subject, lvl.id, cls_id, ccbt, self.c_sub_checkbox_func, combined_subject.id, ccbt), self._parent)
            
            if is_disabled:
                dp_widget_option.title_label.setStyleSheet(f"color: {THEME_MANAGER.pallete_get("disabled")}")
            
            dp_widget_option.checkbox.setDisabled(is_disabled)
            
            ccbt[subject.id]["sub_cbs"][lvl.id][cls_id] = dp_widget_option.checkbox
            ccbt[subject.id]["cls_cb_widget"][lvl.id][cls_id] = dp_widget_option
            
            if not is_disabled and optionState:
                clicked_cbs.append(dp_widget_option.checkbox)
            
            if is_disabled:
                dp_widget_option.checkbox.setVisible(False)
                
                link_label = CustomLabel(u_subject.teacher.name.full())
                link_label.setProperty("class", "Link")
                link_label.setCursor(Qt.CursorShape.PointingHandCursor)
                link_label.clicked.connect(self.make_link_func(u_subject.teacher.id, u_subject.id, cls.id))
                
                dp_widget_option.addWidget(link_label)
            
            dp_widget.addWidget(cls.id, dp_widget_option)
        
        dp_widget.setVisible(False)
        
        return dp_widget, clicked_cbs
    
    def c_sub_checkbox_func(self, on: bool, lvl_id: ID, cls_id: ID, subject: Subject, c_subject_id: ID, ccbt: dict[ID, dict]):
        cls_level = SCHOOL.class_levels[lvl_id]
        cls = cls_level.classes[cls_id]
        c_subject = cls.subjects[c_subject_id]
        u_subject = next(s for s in c_subject.subjects if s.id == subject.id)
        
        if on:
            assign_combined_subject_class_teacher(c_subject.id, u_subject.id, self.entry, cls, self.timetable_editor)
            
            name = self.sync.generate_action_name(self._parent.i_parent.name, "entry", "teacher", "combinedSubjectClass", "select")
        else:
            deassign_combined_subject_class_teacher(c_subject.id, u_subject.id, cls, self.timetable_editor, self._parent)
            
            name = self.sync.generate_action_name(self._parent.i_parent.name, "entry", "teacher", "combinedSubjectClass", "deselect")
        
        if not self.__init:
            self.sync.queue_operation(
                name,
                self.entry.id,
                {
                    "combined-subject-id": c_subject_id,
                    "subject-id": subject.id,
                    "level-id": lvl_id,
                    "class-id": cls_id
                }
            )

class Prefect_ClassSelector(BaseScrollWidget):
    def __init__(self, parent: BaseSettingEntry, id: ID, sync: SyncManager):
        super().__init__()
        
        self.__init =  True
        
        self.setFixedSize(250, 200)
        
        self.id = id
        self._parent = parent
        self.entry = SCHOOL.prefects[self.id]
        self.sync = sync
        
        self.widgets: dict[CLASS_ID, QRadioButton] = {}
        
        overflow_limit = 10
        
        col_widget_1 = BaseWidget()
        col_widget_2 = BaseWidget()
        
        classes = [cls for cls_level in SCHOOL.class_levels.values() for cls in cls_level.classes.values()]
        
        for i, cls in enumerate(classes):
            rb = QRadioButton(f"{cls.level.name.full()} {cls.name}")
            rb.setChecked(bool(self.entry.cls and self.entry.cls.id == cls.id))
            rb.clicked.connect(self._make_select_func(cls))
            
            if len(classes) < overflow_limit or (len(classes) < overflow_limit * 2 and (i + 1) // overflow_limit == 0) or (len(classes) >= overflow_limit * 2 and (i + 1) <= len(classes) / 2):
                col_widget_1.addWidget(rb, alignment=Qt.AlignmentFlag.AlignCenter)
            else:
                col_widget_2.addWidget(rb, alignment=Qt.AlignmentFlag.AlignCenter)
            
            self.widgets[cls.id] = rb
        
        col_widget_1.addStretch()
        col_widget_2.addStretch()
        
        main_widget = BaseWidget(QHBoxLayout)
        
        main_widget.addWidget(col_widget_1, stretch=5)
        main_widget.addWidget(col_widget_2, stretch=5)
        
        self.addWidget(main_widget)
        
        self.__init =  False
    
    def _make_select_func(self, cls: Class):
        def func():
            self.entry.cls = cls
            
            self._parent.set_class_label_text()
            
            if not self.__init:
                self._parent.window().saved_state_changed.emit(True)
                
                self.sync.queue_operation(
                    self.sync.generate_action_name(self._parent.i_parent.name, "entry", "prefect", "class", "select"),
                    self.entry.id,
                    {
                        "level-id": cls.level.id,
                        "class-id": cls.id
                    }
                )
        
        return func

class Prefect_DutyAssigner(KeyedListScrollWidget[str, LabeledField[KeyedListFlowWidget[int, EditableCancelableEntry]]]):
    def __init__(self, parent: BaseSettingEntry, id: ID, sync: SyncManager):
        super().__init__()
        
        self.__init = True
        
        self.setFixedSize(650, 450)
        self.setContentsMargins(10, 10, 10, 10)
        
        self.id = id
        self._parent = parent
        self.entry = SCHOOL.prefects[self.id]
        self.sync = sync
        
        self.duty_widgets: dict[str, list[EditableCancelableEntry]] = {}
        
        if self.entry.cls:
            for day in self.entry.cls.level.weekdays:
                main_widget: KeyedListFlowWidget[int, EditableCancelableEntry] = KeyedListFlowWidget(4)
                main_widget.setMinimumHeight(150)
                main_widget.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)
                
                day_widg = LabeledField(day, main_widget)
                
                add_duty_button = QPushButton("Add Duty")
                add_duty_button.clicked.connect(self._make_add_duty_func(main_widget, day))
                
                day_widg.title_area.addWidget(add_duty_button)
                
                if day in self.entry.duties:
                    for i, duty in enumerate(self.entry.duties[day]):
                        main_widget.addWidget(i, self._duty_entry(main_widget, day, duty))
                
                self.addWidget(day, day_widg)
            
            self.addStretch()
        
        self.duties_info: KeyedListWidget[str, LabeledField[KeyedListWidget[int, QLabel]]] = self._parent.duties_info
        
        self.__init = False
    
    def _make_entry_action_funcs(self, main_widget: KeyedListFlowWidget[int, EditableCancelableEntry], entry: EditableCancelableEntry, day: str):
        def update():
            index = self.duty_widgets[day].index(entry)
            
            self.entry.duties[day][index] = entry.get_text()
            self.duties_info.get(day).inner_widget.get(index).setText(self.entry.duties[day][index])
            
            if not self.__init:
                self._parent.window().saved_state_changed.emit(True)
                
                self.sync.update_operation(
                    self.sync.generate_action_name(self._parent.i_parent.name, "entry", "prefect", "duty", "update"),
                    self.entry.id,
                    {
                        "day": day,
                        "index": index,
                        "text": entry.get_text()
                    }
                )
        
        def remove():
            index = self.duty_widgets[day].index(entry)
            
            self.entry.duties[day].pop(index)
            self.duty_widgets[day].pop(index)
            
            self.duties_info.get(day).inner_widget.popWidget(index)
            
            if not self.entry.duties[day]:
                self.entry.duties.pop(day)
                self.duty_widgets.pop(day)
                
                self.duties_info.popWidget(day)
            
            main_widget.popWidget(index, entry)
            
            if not self.__init:
                self._parent.window().saved_state_changed.emit(True)
                
                self.sync.queue_operation(
                    self.sync.generate_action_name(self._parent.i_parent.name, "entry", "prefect", "duty", "delete"),
                    self.entry.id,
                    {
                        "day": day,
                        "index": index
                    }
                )
        
        return update, remove
    
    def _duty_entry(self, main_widget: KeyedListFlowWidget[int, EditableCancelableEntry], day: str, duty: Optional[str] = None):
        duty_entry = EditableCancelableEntry(duty)
        
        update_option, remove_option = self._make_entry_action_funcs(main_widget, duty_entry, day)
        
        duty_entry.finished_editing_signal.connect(update_option)
        duty_entry.deleted.connect(remove_option)
        
        if day not in self.duty_widgets:
            self.duty_widgets[day] = []
        
        self.duty_widgets[day].append(duty_entry)
        
        return duty_entry
    
    def _make_add_duty_func(self, main_widget: KeyedListFlowWidget[int, EditableCancelableEntry], day: str):
        def func():
            if day not in self.entry.duties:
                self.entry.duties[day] = []
                self.duties_info.addWidget(day, LabeledField(day, KeyedListWidget()))
            
            self.entry.duties[day].append("")
            
            self._parent.add_duty_info(day, len(self.entry.duties[day]) - 1)
            
            entry = self._duty_entry(main_widget, day)
            
            main_widget.addWidget(len(self.entry.duties[day]) - 1, entry, alignment=Qt.AlignmentFlag.AlignCenter)
            main_widget.scroll_to(main_widget.widgets[-1], 100)
            entry.start_editing()
            
            if not self.__init:
                self._parent.window().saved_state_changed.emit(True)
                
                self.sync.queue_operation(
                    self.sync.generate_action_name(self._parent.i_parent.name, "entry", "prefect", "duty", "add"),
                    self.entry.id,
                    {
                        "day": day
                    }
                )
        
        return func

class ClassLevel_OccuranceEditor(BaseWidget):
    """
    Editor for subject occurrence limits within a class level.

    Handles:
        - Daily occurrence limits.
        - Weekly occurrence limits.
        - Available timetable slots.
        - Subject information updates.
        - Timetable widget updates.
        - Synchronization operations.
    """

    def __init__(
        self,
        parent: BaseSettingEntry,
        id: ID,
        sync: SyncManager,
        timetable_editor: SchoolTimetableEditor
    ):
        super().__init__()

        self.__init = True
        self._parent = parent
        self.sync = sync
        self.timetable_editor = timetable_editor

        self.id = id
        self.entry = SCHOOL.class_levels[self.id]

        self.setFixedSize(600, 400)
        self.setSpacing(5)
        self.setContentsMargins(10, 10, 10, 10)

        self.central_widget: KeyedListScrollWidget[
            ID, _SubjectOccuranceEdit
        ] = KeyedListScrollWidget()

        self.remainder_slots_label = QLabel()

        self.central_widget.setSpacing(20)
        self.central_widget.setContentsMargins(20, 20, 20, 20)

        self.focuses_ids: dict[ID, set[ID]] = {}

        self.subject_widgets: dict[ID, _SubjectOccuranceEdit] = {}

        self.number_edits: dict[
            ID, tuple[NumberLineEdit, NumberLineEdit]
        ] = {}

        self.subjects_info_list: KeyedListWidget[
            ID, QLabel
        ] = self._parent.subjects_info_list

        self.weekday_count = len(self.entry.weekdays)

        # Number of usable periods in the entire week.
        self.slots_per_day = max(0, self.entry.period_amount - 1)

        self.week_total = self.slots_per_day * self.weekday_count

        # Create all subject editors.
        for subject_id in list(self.entry.subjects_occurence):

            subject = SCHOOL.subjects.get(subject_id)

            if subject is None:
                continue

            self.add_subject(subject)

        # Remove obsolete subject information entries.
        for subject_id in list(self.subjects_info_list._widgets):

            if subject_id not in self.entry.subjects_occurence:
                self.subjects_info_list.popWidget(subject_id)

        self.central_widget.addStretch()

        self.addWidget(self.central_widget)
        self.addWidget(
            self.remainder_slots_label,
            alignment=Qt.AlignmentFlag.AlignRight
        )

        # Initialize constraints without emitting textChanged signals.
        self._refresh_all_constraints()

        self.__init = False

    # ---------------------------------------------------------
    # General helpers
    # ---------------------------------------------------------

    @staticmethod
    def _to_int(value, default=0):
        """Safely convert a value to an integer."""

        try:
            return int(value)
        except (TypeError, ValueError, OverflowError):
            return default

    def _get_occurrence(self, subject_id):
        """Get the occurrence object for a subject."""

        return self.entry.subjects_occurence.get(subject_id)

    def _get_number(self, edit, fallback=0):
        """Safely retrieve a NumberLineEdit value."""

        try:
            return max(0, self._to_int(edit.number(), fallback))
        except (AttributeError, TypeError, ValueError):
            return max(0, fallback)

    @staticmethod
    def _set_number(edit, value):
        """
        Set an edit's value without triggering its connected callbacks.
        """

        value = max(0, int(value))

        if edit.number() == value:
            return

        previous_state = edit.blockSignals(True)

        try:
            edit.setNumber(value)
        finally:
            edit.blockSignals(previous_state)

    def _set_maximum(self, edit, maximum):
        """Update an edit's maximum allowed value."""

        maximum = max(0, int(maximum))
        edit.max_num = maximum

        # Keep the current value within the new maximum.
        current = self._get_number(edit)

        if current > maximum:
            self._set_number(edit, maximum)

    def _mark_changed(self):
        """Notify the parent window that the data has changed."""

        if self.__init:
            return

        window = self._parent.window()

        if window is not None:
            window.saved_state_changed.emit(True)

    def _queue_sync(self, subject_id, occurrence_type, value):
        """Queue a synchronization operation."""

        if self.__init:
            return

        action = self.sync.generate_action_name(
            self._parent.i_parent.name,
            "entry",
            "subject",
            occurrence_type,
            "edited"
        )

        self.sync.queue_operation(
            action,
            self.entry.id,
            {
                "subject-id": subject_id,
                "value": value
            }
        )

    def _update_subject_info(self, subject_id):
        """Refresh the subject information displayed by the parent."""

        subject = SCHOOL.subjects.get(subject_id)

        if subject is not None:
            self._parent.update_subject_info(subject)

    # ---------------------------------------------------------
    # Subject and class helpers
    # ---------------------------------------------------------

    def _get_class_subject_ids(self, cls):
        """Return the subject IDs belonging to a class."""

        try:
            return set(cls.subjects.keys())
        except AttributeError:
            return set()

    def _get_focus_subjects(self, subject_id):
        """
        Find subjects that share classes with the specified subject.
        """

        result = set()

        for cls in self.entry.classes.values():

            class_subject_ids = self._get_class_subject_ids(cls)

            if subject_id in class_subject_ids:
                result.update(class_subject_ids)

        return result

    @staticmethod
    def _has_assigned_teacher(class_subject):
        """Determine whether a class subject has an assigned teacher."""

        if class_subject is None:
            return False

        # Ordinary subject.
        if hasattr(class_subject, "teacher"):
            return class_subject.teacher is not None

        # Composite subject.
        sub_subjects = getattr(class_subject, "subjects", None)

        if sub_subjects is not None:

            return any(
                getattr(subject, "teacher", None) is not None
                for subject in sub_subjects
            )

        return False

    def _get_weekly_capacity(self, subject_id):
        """
        Calculate the maximum additional weekly occurrences allowed
        for a subject across all classes in this level.

        The current subject's existing occurrences are excluded.
        """

        remaining_slots = self.week_total

        found_class = False

        for cls in self.entry.classes.values():

            class_subject_ids = self._get_class_subject_ids(cls)

            if subject_id not in class_subject_ids:
                continue

            found_class = True

            used_slots = 0

            for other_id in class_subject_ids:

                if other_id == subject_id:
                    continue

                occurrence = self._get_occurrence(other_id)

                if occurrence is not None:
                    used_slots += max(
                        0,
                        self._to_int(occurrence.week_max)
                    )

            remaining_slots = min(
                remaining_slots,
                self.week_total - used_slots
            )

        if not found_class:
            return self.week_total

        return max(0, remaining_slots)

    # ---------------------------------------------------------
    # Subject creation
    # ---------------------------------------------------------

    def add_subject(self, subject: Subject):

        subject_id = subject.id

        occurrence = self._get_occurrence(subject_id)

        if occurrence is None:
            return

        # Avoid creating duplicate editors.
        if subject_id in self.subject_widgets:
            return

        selection_widget = _SubjectOccuranceEdit(
            self.entry,
            subject,
            self._parent
        )

        self.focuses_ids[subject_id] = self._get_focus_subjects(
            subject_id
        )

        per_day_edit = selection_widget.per_day_edit
        per_week_edit = selection_widget.per_week_edit

        self.number_edits[subject_id] = (
            per_day_edit,
            per_week_edit
        )

        self.subject_widgets[subject_id] = selection_widget

        self.central_widget.addWidget(
            subject_id,
            selection_widget,
            alignment=Qt.AlignmentFlag.AlignTop
        )

        # Connect signals after the widget has been registered.
        per_day_edit.textChanged.connect(
            self.make_per_day_text_changed_func(subject_id)
        )

        per_week_edit.textChanged.connect(
            self.make_per_week_text_changed_func(subject_id)
        )

        # Initialize the values without invoking callbacks.
        self._set_number(
            per_day_edit,
            occurrence.day_max
        )

        self._set_number(
            per_week_edit,
            occurrence.week_max
        )

        # Add subject information if it does not already exist.
        if self.subjects_info_list.get(subject_id) is None:
            self._parent.add_subject_info(subject)

    # ---------------------------------------------------------
    # Constraint management
    # ---------------------------------------------------------

    def _refresh_subject_constraints(self, subject_id):
        """Recalculate the constraints for one subject."""

        occurrence = self._get_occurrence(subject_id)

        edits = self.number_edits.get(subject_id)

        if occurrence is None or edits is None:
            return

        per_day_edit, per_week_edit = edits

        day_max = max(
            0,
            self._to_int(occurrence.day_max)
        )

        week_max = max(
            0,
            self._to_int(occurrence.week_max)
        )

        # A subject cannot occur more times per day than:
        # 1. The available daily periods.
        # 2. Its total weekly occurrence limit.
        daily_limit = min(
            self.slots_per_day,
            week_max
        )

        self._set_maximum(
            per_day_edit,
            daily_limit
        )

        # Weekly occurrences cannot exceed:
        # 1. Daily maximum multiplied by the number of weekdays.
        # 2. Available slots in the classes containing the subject.
        # 3. The existing value plus remaining available capacity.
        weekly_capacity = self._get_weekly_capacity(subject_id)

        weekly_limit = min(
            day_max * self.weekday_count,
            weekly_capacity + week_max
        )

        self._set_maximum(
            per_week_edit,
            weekly_limit
        )

    def _refresh_all_constraints(self):
        """Recalculate all subject constraints."""

        for subject_id in self.number_edits:
            self._refresh_subject_constraints(subject_id)

        self._update_remainder_label()

    def _calculate_remainder(self):
        """Calculate the minimum remaining slots across all classes."""

        if not self.entry.classes:
            return self.week_total

        remaining_slots = self.week_total

        for cls in self.entry.classes.values():

            used_slots = 0

            for subject_id in self._get_class_subject_ids(cls):

                occurrence = self._get_occurrence(subject_id)

                if occurrence is None:
                    continue

                used_slots += max(
                    0,
                    self._to_int(occurrence.week_max)
                )

            remaining_slots = min(
                remaining_slots,
                self.week_total - used_slots
            )

        return remaining_slots

    def _update_remainder_label(self):

        remainder = self._calculate_remainder()

        foreground = THEME_MANAGER.process_stylesheet("{fg1}")

        self.remainder_slots_label.setText(
            f"""
            <b style="color: {foreground}; font-size: 15px;">
                Slots:
            </b>
            <b style="font-size: 15px;">
                {remainder}
            </b>
            """
        )

    # ---------------------------------------------------------
    # Timetable updates
    # ---------------------------------------------------------

    def _update_timetable_subject(self, subject_id, amount):
        """Update the occurrence amount in affected timetable widgets."""

        for cls_id, cls in self.entry.classes.items():

            class_subject = cls.subjects.get(subject_id)

            if not self._has_assigned_teacher(class_subject):
                continue

            level_id = getattr(cls.level, "id", None)

            if level_id is None:
                continue

            level_widgets = self.timetable_editor.timetable_widgets.get(
                level_id
            )

            if level_widgets is None:
                continue

            timetable_widget = level_widgets.get(cls_id)

            if timetable_widget is None:
                continue

            timetable_widget.change_subject_amount(
                subject_id,
                amount
            )

    # ---------------------------------------------------------
    # Daily occurrence callback
    # ---------------------------------------------------------

    def make_per_day_text_changed_func(self, subject_id: ID):

        def text_changed_func(number):

            occurrence = self._get_occurrence(subject_id)

            if occurrence is None:
                return

            number = max(0, self._to_int(number))

            old_number = self._to_int(occurrence.day_max)

            # Clamp against the available daily periods and weekly limit.
            maximum = min(
                self.slots_per_day,
                self._to_int(occurrence.week_max)
            )

            number = min(number, maximum)

            if number == old_number:
                return

            # Update the model.
            occurrence.day_max = number

            # Keep the editor synchronized with the actual value.
            edit = self.number_edits[subject_id][0]

            self._set_number(edit, number)

            # Recalculate the weekly maximum.
            self._refresh_subject_constraints(subject_id)

            self._update_subject_info(subject_id)

            if not self.__init:

                self._mark_changed()

                self._queue_sync(
                    subject_id,
                    "perDay",
                    number
                )

        return text_changed_func

    # ---------------------------------------------------------
    # Weekly occurrence callback
    # ---------------------------------------------------------

    def make_per_week_text_changed_func(self, subject_id: ID):

        def text_changed_func(number):

            occurrence = self._get_occurrence(subject_id)

            if occurrence is None:
                return

            old_number = max(
                0,
                self._to_int(occurrence.week_max)
            )

            number = max(0, self._to_int(number))

            per_day_edit, per_week_edit = self.number_edits[
                subject_id
            ]

            day_max = self._get_number(
                per_day_edit,
                occurrence.day_max
            )

            # Calculate the maximum available weekly occurrences.
            capacity = self._get_weekly_capacity(subject_id)

            maximum = min(
                day_max * self.weekday_count,
                capacity + old_number
            )

            number = min(number, maximum)

            if number == old_number:
                self._refresh_all_constraints()
                return

            # Update the model before recalculating constraints.
            occurrence.week_max = number

            self._set_number(
                per_week_edit,
                number
            )

            # Update the timetable widgets.
            self._update_timetable_subject(
                subject_id,
                number
            )

            # Refresh all constraints because changing one subject
            # affects the available capacity of other subjects.
            self._refresh_all_constraints()

            self._update_subject_info(subject_id)

            if not self.__init:

                self._mark_changed()

                self._queue_sync(
                    subject_id,
                    "perWeek",
                    number
                )

        return text_changed_func

class ClassLevel_ClassMaker(BaseScrollWidget):
    def __init__(self, parent: BaseSettingEntry, id: ID, sync: SyncManager, timetable_editor: SchoolTimetableEditor):
        super().__init__()
        
        self.__init = True
        
        self.timetable_editor = timetable_editor
        
        self.id = id
        self._parent = parent
        self.entry = SCHOOL.class_levels[self.id]
        self.sync = sync
        
        self.max_cols = 4  # Maximum number of columns before wrapping
        
        self.main_area: KeyedListFlowWidget[CLASS_ID, EditableCancelableEntry] = KeyedListFlowWidget(self.max_cols)
        self.main_area.setVerticalSpacing(4)
        self.main_area.setContentsMargins(0, 0, 0, 0)
        self.main_area.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)
        
        self.add_button = QPushButton("Add Option")
        self.add_button.clicked.connect(lambda: self.add_option())
        
        self.addWidget(self.main_area)
        self.addWidget(self.add_button, alignment=Qt.AlignmentFlag.AlignRight)
        
        temp_option = EditableCancelableEntry("IFE")
        
        option_width = temp_option.getWidget().width() + 4 + temp_option.getLayout().contentsMargins().right() + temp_option.getLayout().contentsMargins().left()
        self.setFixedSize(option_width * self.max_cols, 300)
        
        del temp_option
        
        self.sub_class_list: KeyedListWidget[CLASS_ID, QLabel] = self._parent.sub_class_list
        
        # Load existing options
        for class_id, cls in self.entry.classes.items():
            self.add_option(class_id, cls.name)
        
        self.__init = False
    
    def add_option(self, id: str | None = None, text: str | None = None, is_new=None):
        option = EditableCancelableEntry(text)
        
        is_new = (id is None) if is_new is None else is_new
        
        if is_new:
            if id is None:
                id = NEW_CLASS_ID(self.entry.id)
            
            cls = Class(id, "", self.entry, {})
            
            SCHOOL.class_levels.add_class(self.id, cls)
            self.timetable_editor.add_timetable_class(cls)
        else:
            cls = self.entry.classes[id]
            cls.SCHOOL = SCHOOL
        
        def update_option():
            cls.name = option.get_text()
            class_name_update(cls.id, self.timetable_editor, self._parent)
            
            if not self.__init:
                self._parent.window().saved_state_changed.emit(True)
                
                self.sync.queue_operation(
                    self.sync.generate_action_name(self._parent.i_parent.name, "entry", "class", "name", "edited"),
                    self.entry.id,
                    {
                        "class-id": cls.id,
                        "text": option.get_text()
                    }
                )
        
        option.finished_editing_signal.connect(update_option)
        
        def remove_option():
            delete_class(id, self.timetable_editor)
            
            self.main_area.popWidget(id)
            option.deleteLater()
            
            self.sub_class_list.popWidget(id)
            
            if not self.__init:
                self._parent.window().saved_state_changed.emit(True)
                
                self.sync.queue_operation(
                    self.sync.generate_action_name(self._parent.i_parent.name, "entry", "class", "delete"),
                    self.entry.id,
                    {
                        "id": cls.id
                    }
                )
        
        option.deleted.connect(remove_option)
        
        # Add to grid and wrap to next row if needed
        self.main_area.addWidget(id, option, alignment=Qt.AlignmentFlag.AlignCenter)
        
        if is_new:
            option.start_editing()
            self.main_area.scroll_to(self.main_area.widgets[-1], 100)
            
            self._parent.add_sub_class_info(cls)
            
            if not self.__init:
                self._parent.window().saved_state_changed.emit(True)
                
                self.sync.queue_operation(
                    self.sync.generate_action_name(self._parent.i_parent.name, "entry", "class", "add"),
                    self.entry.id,
                    {
                        "id": cls.id
                    }
                )
        
        update_option()



# Assignments
def deassign_subject_class_teacher(subjectID: ID, cls: Class, timetable_editor: SchoolTimetableEditor, entry: Optional[BaseSettingEntry[Teacher]] = None):
    if entry:
        entry.final_subject_class_selection_info_list.get(subjectID).inner_widget.popWidget(cls.id)
    
    if subjectID not in cls.subjects:
        return
    
    timetable_editor.timetable_widgets[cls.level.id][cls.id].change_subject_amount(subjectID, 0)
    
    cls_subject = cls.subjects[subjectID]
    
    if cls_subject.teacher is not None:
        cls_subject.teacher = None

def deassign_subject_class(subjectID: ID, cls: Class, timetable_editor: SchoolTimetableEditor, c_subjects: Optional[list[CombinedSubject]] = None, entry: Optional[BaseSettingEntry[Subject]] = None):
    t_entry = None
    
    if entry:
        if cls.subjects[subjectID].teacher is not None:
            t_entry = entry.i_parent._window.staff_widget.widgets[cls.subjects[subjectID].teacher.id]
        
        entry.class_info_list.popWidget(cls.id)
    
    subject = SCHOOL.subjects[subjectID]
    
    deassign_subject_class_teacher(subjectID, cls, timetable_editor, t_entry)
    
    if c_subjects:
        for c_subject in c_subjects:
            c_s_entry = None
            
            if entry:
                c_s_entry = entry.i_parent.widgets[c_subject.id]
            
            deassign_combined_subject_sub_subject_class(c_subject, subjectID, cls, timetable_editor, c_s_entry)
    
    subject.classes.pop(cls.id)
    
    if subjectID in cls.subjects:
        cls.subjects.pop(subjectID)
        
        if subjectID in cls.level.subjects_occurence and next((False for c in subject.classes.values() if cls.level.id == c.level.id), True):
            cls.level.subjects_occurence.pop(subjectID)
            
            if entry:
                cl_entry: BaseSettingEntry[ClassLevel] = entry.i_parent._window.classes_widget.widgets[cls.level.id]
                cl_entry.subjects_info_list.popWidget(subjectID)
    
    combination_widget = timetable_editor.combination_widgets[cls.level.id]
    
    for set_index, combo_dict in enumerate(combination_widget.combo_box_widgets):
        for cb_index, cb in enumerate(combo_dict["subjects"].copy()):
            if subjectID not in cls.level.subjects_occurence:
                continue
            
            curr_index = cb.currentIndex()
            
            if (index := next((i for i in range(cb.count()) if cb.itemData(i) == subjectID), None)) is not None:
                if index == curr_index:
                    combination_widget.subject_cancel_button_widgets[set_index]["subjects"][cb_index].click()
                else:
                    cb.removeItem(index)

def deassign_teacher(teacher: Teacher, subjectID: ID, timetable_editor: SchoolTimetableEditor, c_subjects: Optional[list[CombinedSubject]] = None, t_cbox: Optional[Teacher_DropdownCheckBoxes] = None, entry: Optional[BaseSettingEntry] = None):
    t_entry = None
    s_entry = None
    
    if isinstance(entry.entry, Subject):
        t_entry = entry.i_parent._window.staff_widget.widgets[teacher.id]
        s_entry = entry
    elif isinstance(entry.entry, Teacher):
        t_entry = entry
        s_entry = entry.i_parent._window.subjects_widget.widgets[subjectID]
    
    if entry:
        t_entry.subjects_info_list.popWidget(subjectID)
        s_entry.teacher_info_list.popWidget(teacher.id)
    
    if t_cbox:
        t_cbox.removeSubject(subjectID)
    
    if subjectID not in teacher.subjects:
        return
    
    subject = teacher.subjects.pop(subjectID)
    
    for cls in subject.classes.values():
        if subject.id not in cls.subjects:
            continue
        
        cls_subject = cls.subjects[subject.id]
        
        if cls_subject.teacher and cls_subject.teacher.id == teacher.id:
            deassign_subject_class_teacher(subject.id, cls, timetable_editor, t_entry)
    
    if c_subjects:
        for c_subject in c_subjects:
            if t_cbox:
                if next((False for s in teacher.subjects.values() if subjectID != s.id and s.id in c_subject.classes), True):
                    t_cbox.removeSubject(c_subject.id)
                else:
                    t_cbox.removeCombinedSubjectSubSubject(c_subject.id, subjectID)

            for cls in c_subject.classes[subject.id].values():
                cls_subject = next(s for s in cls.subjects[c_subject.id].subjects if s.id == subjectID)
                
                if cls_subject.teacher and cls_subject.teacher.id == teacher.id:
                    deassign_combined_subject_class_teacher(c_subject.id, subject.id, cls, timetable_editor, t_entry)

def deassign_combined_subject_class_teacher(combinedSubjectID: ID, subjectID: ID, cls: Class, timetable_editor: SchoolTimetableEditor, entry: Optional[BaseSettingEntry[Teacher]] = None):
    if entry:
        entry.final_subject_class_selection_info_list.get(subjectID).inner_widget.popWidget(cls.id)
    
    if combinedSubjectID not in cls.subjects:
        return
    
    cls_subject = cls.subjects[combinedSubjectID]
    
    if next((False for s in cls_subject.subjects if s.id != subjectID and s.teacher is not None), True):
        timetable_editor.timetable_widgets[cls.level.id][cls.id].change_subject_amount(combinedSubjectID, 0)
    
    cls_focus_subject = next(s for s in cls_subject.subjects if s.id == subjectID)
    
    if cls_focus_subject.teacher is not None:
        cls_focus_subject.teacher = None
    
    if cls_subject.name.first is None:
        timetable_editor.update_subject_name(cls_subject)

def deassign_combined_subject_sub_subject_class(c_subject: CombinedSubject, subjectID: ID, cls: Class, timetable_editor: SchoolTimetableEditor, entry: Optional[BaseSettingEntry[CombinedSubject]] = None):
    t_entry = None
    
    if entry and c_subject.id in cls.subjects:
            s_s = next(s for s in cls.subjects[c_subject.id] if s.id == subjectID)
            
            if s_s.teacher:
                t_entry = entry.i_parent._window.staff_widget.widgets[s_s.teacher.id]
    
    deassign_combined_subject_class_teacher(c_subject.id, subjectID, cls, timetable_editor, t_entry)
    
    subject = SCHOOL.subjects[subjectID]
    
    if cls.id in c_subject.classes[subjectID]:
        c_subject.classes[subjectID].pop(cls.id)
        
        if c_subject.id in cls.subjects and next((False for clses in c_subject.classes.values() for c in clses.values() if cls.id == c.id), True):
            cls.subjects.pop(c_subject.id)
        
        if c_subject.id in cls.level.subjects_occurence and next((False for clses in c_subject.classes.values() for c in clses.values() if cls.level.id == c.level.id), True):
            cls.level.subjects_occurence.pop(c_subject.id)
            
            if entry:
                cl_entry = entry.i_parent._window.classes_widget.widgets[cls.level.id]
                cl_entry.subjects_info_list.popWidget(c_subject.id)
    
    if subjectID not in cls.subjects:
        if cls.id in subject.classes:
            cls.subjects[subjectID] = subject.passCopy()
        
        if subjectID not in cls.level.subjects_occurence and next((True for c in subject.classes.values() if c.id in cls.level.classes), False):
            per_day, per_week = SCHOOL.settings.DEFAULT_occurance_data
            
            week_total = (cls.level.period_amount - 1) * len(cls.level.weekdays)
            min_rem = min((week_total - sum((cls.level.subjects_occurence[s.id].week_max for s in cls.subjects.values() if s.id in cls.level.subjects_occurence), start=0) for cls in cls.level.classes.values()), default=week_total)
            
            cls.level.subjects_occurence[subjectID] = SubjectOccurrance(min(per_day, min_rem), min(per_week, min_rem))
            
            if entry:
                cl_entry = entry.i_parent._window.classes_widget.widgets[cls.level.id]
                cl_entry.add_subject_info(subject)
    
    combination_widget = timetable_editor.combination_widgets[cls.level.id]
    
    for set_index, combo_dict in enumerate(combination_widget.combo_box_widgets):
        for cb_index, cb in enumerate(combo_dict["subjects"].copy()):
            if subjectID not in cls.level.subjects_occurence:
                continue
            
            curr_index = cb.currentIndex()
            
            if (index := next((i for i in range(cb.count()) if cb.itemData(i) == subjectID), None)) is not None:
                if index == curr_index:
                    combination_widget.subject_cancel_button_widgets[set_index]["subjects"][cb_index].click()
                else:
                    cb.removeItem(index)

def deassign_combined_subject_sub_subject(c_subject: CombinedSubject, subjectID: ID, timetable_editor: SchoolTimetableEditor, cs_cbox: Optional[CombinedSubject_DropdownCheckBoxes] = None, entry: Optional[BaseSettingEntry[CombinedSubject]] = None):
    if entry:
        entry.child_subjects_info_list.popWidget(subjectID)
    
    if cs_cbox:
        cs_cbox.removeSubject(subjectID)
    
    for cls in c_subject.classes[subjectID].copy().values():
        deassign_combined_subject_sub_subject_class(c_subject, subjectID, cls, timetable_editor, entry)
    
    if subjectID in c_subject.classes:
        c_subject.classes.pop(subjectID)
        c_subject.subjects.pop(next(i for i, s in enumerate(c_subject.subjects) if s.id == subjectID))
    
    if entry and entry.settings_screen and not entry.settings_screen.simple_line_edit.text():
        entry._simple_name_changed(entry.settings_screen.simple_line_edit.text())

def assign_subject_class_teacher(teacher: Teacher, subjectID: ID, cls: Class, timetable_editor: SchoolTimetableEditor, entry: Optional[BaseSettingEntry[Teacher]] = None):
    cls.subjects[subjectID].teacher = teacher
    timetable_editor.timetable_widgets[cls.level.id][cls.id].change_subject_amount(subjectID, cls.level.subjects_occurence[subjectID].week_max)
    
    if entry:
        entry.add_class_subject_info(cls.subjects[subjectID], cls)

def assign_subject_class(subject: Subject, cls: Class, timetable_editor: SchoolTimetableEditor, entry: Optional[BaseSettingEntry[Subject]] = None):
    subject.classes[cls.id] = cls
    cls.subjects[subject.id] = subject.passCopy()
    
    if subject.id not in cls.level.subjects_occurence:
        per_day, per_week = SCHOOL.settings.DEFAULT_occurance_data
        
        week_total = (cls.level.period_amount - 1) * len(cls.level.weekdays)
        min_rem = min((week_total - sum((cls.level.subjects_occurence[s.id].week_max for s in cls.subjects.values() if s.id in cls.level.subjects_occurence), start=0) for cls in cls.level.classes.values()), default=week_total)
        
        cls.level.subjects_occurence[subject.id] = SubjectOccurrance(min(per_day, min_rem), min(per_week, min_rem))
        
        if entry:
            entry.i_parent._window.classes_widget.widgets[cls.level.id].add_subject_info(subject)
    
    for combo_dict in timetable_editor.combination_widgets[cls.level.id].combo_box_widgets:
        for cb in combo_dict["subjects"]:
            if next((False for i in range(cb.count()) if cb.itemData(i) == subject.id), True):
                cb.addItem(subject.name.full(), userData=subject.id)
    
    if entry:
        entry.add_class_info(cls)

def assign_teacher(teacher: Teacher, subjectID: ID, t_cbox: Optional[Teacher_DropdownCheckBoxes] = None, entry: Optional[BaseSettingEntry] = None):
    t_entry = None
    s_entry = None
    
    if isinstance(entry.entry, Subject):
        t_entry = entry.i_parent._window.staff_widget.widgets[teacher.id]
        s_entry = entry
    elif isinstance(entry.entry, Teacher):
        t_entry = entry
        s_entry = entry.i_parent._window.subjects_widget.widgets[subjectID]
    
    if entry:
        t_entry.add_subject_info(SCHOOL.subjects[subjectID])
        s_entry.add_teacher_info(teacher)
    
    subject = SCHOOL.subjects[subjectID]
    
    teacher.subjects[subjectID] = subject
    
    if t_cbox:
        combined_subjects = [s for s in SCHOOL.subjects.values() if isinstance(s, CombinedSubject) and subject.id in s.classes]
        
        if next((True for s in combined_subjects if set(s.classes[subject.id]) != set(subject.classes)), False) and subjectID not in t_cbox.subject_check_box_tracker:
            t_cbox.addSubject(subject)
        
        for c_subj in combined_subjects:
            if c_subj.id in t_cbox.subject_check_box_tracker:
                t_cbox.addCombinedSubjectSubSubject(c_subj, subject, t_cbox.subject_check_box_tracker[c_subj.id], t_cbox.subject_check_box_tracker[c_subj.id]["content"], t_cbox.class_check_box_tracker[c_subj.id])
            else:
                t_cbox.addCombinedSubject(c_subj)

def assign_combined_subject_class_teacher(combinedSubjectID: ID, subjectID: ID, teacher: Teacher, cls: Class, timetable_editor: SchoolTimetableEditor, entry: Optional[BaseSettingEntry[Teacher]] = None):
    cls_subject = cls.subjects[combinedSubjectID]
    
    c_cls_subject = next(s for s in cls_subject.subjects if s.id == subjectID)
    c_cls_subject.teacher = teacher
    
    if next((False for s in cls_subject.subjects if s.id != subjectID and s.teacher is not None), True):
        timetable_editor.timetable_widgets[cls.level.id][cls.id].change_subject_amount(combinedSubjectID, cls.level.subjects_occurence[combinedSubjectID].week_max)
    
    if cls_subject.name.first is None:
        timetable_editor.update_subject_name(cls_subject)
    
    if entry:
        entry.add_class_subject_info(SCHOOL.subjects[subjectID], cls)

def assign_combined_subject_sub_subject_class(c_subject: CombinedSubject, subjectID: ID, cls: Class, timetable_editor: SchoolTimetableEditor, entry: Optional[BaseSettingEntry[CombinedSubject]] = None):
    c_subject.classes[subjectID][cls.id] = cls
    
    if subjectID in cls.subjects:
        t_entry = None
        
        if entry:
            if cls.subjects[subjectID].teacher is not None:
                t_entry: BaseSettingEntry[Teacher] = entry.i_parent._window.staff_widget.widgets[cls.subjects[subjectID].teacher.id]
        
        deassign_subject_class_teacher(subjectID, cls, timetable_editor, t_entry)
        cls.subjects.pop(subjectID)
    
    cls.subjects[c_subject.id] = c_subject.passCopy()
    
    if next((False for c in cls.level.classes.values() if subjectID in c.subjects), True):
        cls.level.subjects_occurence.pop(subjectID)
    
    if c_subject.id not in cls.level.subjects_occurence:
        per_day, per_week = SCHOOL.settings.DEFAULT_occurance_data
        
        week_total = (cls.level.period_amount - 1) * len(cls.level.weekdays)
        min_rem = min((week_total - sum((cls.level.subjects_occurence[s.id].week_max for s in cls.subjects.values() if s.id in cls.level.subjects_occurence), start=0) for cls in cls.level.classes.values()), default=week_total)
        
        cls.level.subjects_occurence[c_subject.id] = SubjectOccurrance(min(per_day, min_rem), min(per_week, min_rem))
            
        if entry:
            cl_entry = entry.i_parent._window.classes_widget.widgets[cls.level.id]
            cl_entry.add_subject_info(c_subject)
    
    if entry:
        entry.child_subjects_info_list.popWidget(subjectID)

def assign_combined_subject_sub_subject(c_subject: CombinedSubject, subject: Subject, cs_cbox: Optional[CombinedSubject_DropdownCheckBoxes] = None, entry: Optional[BaseSettingEntry[CombinedSubject]] = None):
    c_subject.classes[subject.id] = {}
    c_subject.subjects.append(subject)
    
    if cs_cbox:
        cs_cbox.addSubject(subject)
    
    if entry:
        if entry.settings_screen and not entry.settings_screen.simple_line_edit.text():
            entry._simple_name_changed(entry.settings_screen.simple_line_edit.text())
        
        entry.add_child_subject_info(SCHOOL.subjects[subject.id])

# Deletions
def delete_subject(subjectID: ID, timetable_editor: SchoolTimetableEditor, attendance_manager: AttendanceManager, entry: Optional[BaseSettingEntry[Subject]] = None):
    subject: Subject = SCHOOL.subjects[subjectID]
    c_subjects = [s for s in SCHOOL.subjects.values() if isinstance(s, CombinedSubject) and subjectID in s.classes]
    
    for cls in subject.classes.copy().values():
        deassign_subject_class(subjectID, cls, timetable_editor, c_subjects, entry)
    
    for teacher in SCHOOL.teachers.values():
        if subjectID in teacher.subjects:
            deassign_teacher(teacher, subjectID, timetable_editor, c_subjects, entry=entry)
    
    if c_subjects:
        for c_subject in c_subjects:
            c_s_entry = None
            
            if entry is not None:
                c_s_entry = entry.i_parent.widgets[c_subject.id]
            
            deassign_combined_subject_sub_subject(c_subject, subjectID, timetable_editor, entry=c_s_entry)
    
    attendance_manager.punctuality_graph_widget.delete_subject(subjectID)
    attendance_manager.attendance_chart_widget.delete_subject(subjectID)

def delete_combined_subject(combinedSubjectID: ID, timetable_editor: SchoolTimetableEditor, attendance_manager: AttendanceManager, entry: Optional[BaseSettingEntry[CombinedSubject]] = None):
    c_subject: CombinedSubject = SCHOOL.subjects[combinedSubjectID]
    
    for subjectID, subject_classes in c_subject.classes.copy().items():
        for cls in subject_classes.copy().values():
            deassign_combined_subject_sub_subject_class(c_subject, subjectID, cls, timetable_editor, entry)
        
        deassign_combined_subject_sub_subject(c_subject, subjectID, timetable_editor, entry=entry)
        
        attendance_manager.punctuality_graph_widget.delete_subject(subjectID)
    
def delete_teacher(teacherID: ID, timetable_editor: SchoolTimetableEditor, entry: Optional[BaseSettingEntry[Teacher]] = None):
    teacher = SCHOOL.teachers[teacherID]
    
    for subjectID in teacher.subjects.copy():
        c_subjects = [s for s in SCHOOL.subjects.values() if isinstance(s, CombinedSubject) and subjectID in s.classes]
        
        deassign_teacher(teacher, subjectID, timetable_editor, c_subjects, entry=entry)

def delete_class(classID: CLASS_ID, timetable_editor: SchoolTimetableEditor, entry: Optional[BaseSettingEntry[ClassLevel]] = None):
    cls = SCHOOL.class_levels[classID.class_level_id].classes[classID]
    
    for subjectID, subject in cls.subjects.copy().items():
        if isinstance(subject, Subject):
            s_entry =  None
            
            if entry:
                s_entry = entry.i_parent._window.subjects_widget.widgets[subjectID]
            
            deassign_subject_class(subjectID, cls, timetable_editor, entry=s_entry)
    
    for subject in cls.subjects.copy().values():
        if isinstance((c_subject := subject), CombinedSubject):
            for subSubjectID in c_subject.classes:
                c_s_entry =  None
                
                if entry:
                    c_s_entry = entry.i_parent._window.subjects_widget.widgets[c_subject.id]
                
                deassign_combined_subject_sub_subject_class(c_subject, subSubjectID, cls, timetable_editor, c_s_entry)
    
    timetable_editor.delete_timetable_class(cls)
    SCHOOL.class_levels.remove_class(cls.level.id, classID)

def delete_class_level(classLevelID: ID, timetable_editor: SchoolTimetableEditor, entry: Optional[BaseSettingEntry[ClassLevel]] = None):
    class_level: ClassLevel = SCHOOL.class_levels[classLevelID]
    
    for cls in class_level.classes.values():
        delete_class(cls, timetable_editor, entry)
    
    timetable_editor.delete_timetable_level(classLevelID)
    
    SCHOOL.gen_data.combined_subjects.pop(classLevelID)
    SCHOOL.settings.TEACHER_rsma_mapping.pop(classLevelID)
    SCHOOL.settings.EXPORT_selected_classes.pop(classLevelID)
    SCHOOL.settings.TIMETABLE_time_settings.pop(classLevelID)

# Names Update
def subject_name_update(subjectID: ID, timetable_editor: SchoolTimetableEditor, entry: BaseSettingEntry[Subject]):
    subject: Subject = SCHOOL.subjects[subjectID]
    
    cls_lvl_ids = []
    
    for cls in subject.classes.values():
        if cls.level.id not in cls_lvl_ids:
            cls_lvl_ids.append(cls.level.id)
        else:
            continue
        
        if subject.id in cls.level.subjects_occurence:
            entry.i_parent._window.classes_widget.widgets[cls.level.id].update_subject_info(subject)
        
        for combo_dict in timetable_editor.combination_widgets[cls.level.id].combo_box_widgets:
            for cb in combo_dict["subjects"]:
                if subjectID in cls.level.subjects_occurence:
                    curr_index = cb.currentIndex()
                    
                    if (c_index := next((i for i in range(cb.count()) if cb.itemData(i) == subjectID), None)) is not None:
                        cb.blockSignals(True)
                        
                        cb.removeItem(c_index)
                        cb.addItem(subject.name.full(), userData=subjectID)
                        
                        if c_index == curr_index:
                            cb.setCurrentIndex(cb.count() - 1)
                        
                        cb.blockSignals(False)
    
    for teacher in SCHOOL.teachers.values():
        if subjectID in teacher.subjects:
            entry.i_parent._window.staff_widget.widgets[teacher.id].update_subject_info(subject)
            entry.i_parent._window.staff_widget.widgets[teacher.id].update_class_subject_info(subject)
    
    c_subjects = [s for s in SCHOOL.subjects.values() if isinstance(s, CombinedSubject) and subjectID in s.classes and s.name.first is None]
    
    timetable_editor.update_subject_name(subject)
    
    for c_subject in c_subjects:
        if c_subject.id in entry.i_parent.widgets:
            entry.i_parent.widgets[c_subject.id].update_child_subject_info(subject)
            entry.i_parent.widgets[c_subject.id].update_subject_offering_class_info(subject)
            
            for cls in c_subject.classes[subjectID].values():
                cls_subj = next(s for s in cls.subjects[c_subject.id].subjects if s.id == subjectID)
                
                if cls_subj.teacher:
                    entry.i_parent._window.staff_widget.widgets[cls_subj.teacher.id].update_class_subject_info(cls_subj)
            
            combined_subject_name_update(c_subject.id, timetable_editor, entry.i_parent.widgets[c_subject.id])

def combined_subject_name_update(combinedSubjectID: ID, timetable_editor: SchoolTimetableEditor, entry: BaseSettingEntry[CombinedSubject]):
    c_subject = SCHOOL.subjects[combinedSubjectID]
    
    cls_lvl_ids = []
    
    for subj_clses in c_subject.classes.values():
        for cls in subj_clses.values():
            if cls.level.id not in cls_lvl_ids:
                cls_lvl_ids.append(cls.level.id)
            else:
                continue
            
            entry.i_parent._window.classes_widget.widgets[cls.level.id].update_subject_info(c_subject)
            
            for combo_dict in timetable_editor.combination_widgets[cls.level.id].combo_box_widgets:
                for cb in combo_dict["subjects"]:
                    curr_index = cb.currentIndex()
                    index = next((i for i in range(cb.count()) if cb.itemData(i) == combinedSubjectID), None)
                    
                    if index is not None:
                        cb.blockSignals(True)
                        
                        cb.removeItem(index)
                        cb.addItem(c_subject.name.full(), userData=combinedSubjectID)
                        
                        if index == curr_index:
                            cb.setCurrentIndex(cb.count() - 1)
                        
                        cb.blockSignals(False)
    
    if entry.settings_screen:
        if not entry.settings_screen.simple_line_edit.text():
            if c_subject.name.abbrev:
                default = f"Default: {c_subject.name.abbrev}"
                entry.settings_screen.status_widget.removeLinient("EmptyNameWarning")
            else:
                default = "No Child Subjects"
                entry.simple_name_empty("")
            
            entry.settings_screen.simple_line_edit.setPlaceholderText(f"{entry.simple_placeholder}; {default}")
    
    timetable_editor.update_subject_name(c_subject)

def teacher_name_update(teacherID: ID, timetable_editor: SchoolTimetableEditor, entry: BaseSettingEntry[Teacher]):
    teacher = SCHOOL.teachers[teacherID]
    
    for subjectID, subject in teacher.subjects.items():
        entry.i_parent._window.subjects_widget.widgets[subjectID].update_teacher_info(teacher)
        
        for cls in subject.classes.values():
            if (cls_subj := cls.subjects.get(subjectID)) and cls_subj.teacher and cls_subj.teacher.id == teacherID:
                timetable_editor.update_subject_name(subject, cls)

def class_name_update(classID: CLASS_ID, timetable_editor: SchoolTimetableEditor, entry: BaseSettingEntry[ClassLevel]):
    cls = SCHOOL.class_levels[classID.class_level_id].classes[classID]
    
    timetable_editor.update_class_name(cls)
    
    entry.i_parent._window.classes_widget.widgets[cls.level.id].update_sub_class_info(cls)
    
    for prefect in SCHOOL.prefects.values():
        if prefect.cls and classID == prefect.cls.id:
            entry.i_parent._window.staff_widget.widgets[prefect.id].set_class_label_text()
    
    for subject in cls.subjects.values():
        if isinstance(subject, Subject):
            entry.i_parent._window.subjects_widget.widgets[subject.id].update_class_info(cls)
            
            if subject.teacher:
                entry.i_parent._window.staff_widget.widgets[subject.teacher.id].update_class_subject_info(subject, cls)
        elif isinstance(subject, CombinedSubject):
            entry.i_parent._window.subjects_widget.widgets[subject.id].update_subject_offering_class_info(subject, cls)
            
            for s in subject.subjects:
                if s.teacher:
                    entry.i_parent._window.staff_widget.widgets[s.teacher.id].update_class_subject_info(s, cls)
    
    for combo_dict in timetable_editor.combination_widgets[cls.level.id].combo_box_widgets:
        for cb in combo_dict["classes"]:
            curr_index = cb.currentIndex()
            index = next((i for i in range(cb.count()) if cb.itemData(i) == cls.id), None)
            
            if index is not None:
                cb.blockSignals(True)
                
                cb.removeItem(index)
                cb.addItem(f"{cls.level.name.full()} {cls.name}", userData=cls.id)
                
                if index == curr_index:
                    cb.setCurrentIndex(cb.count() - 1)
                
                cb.blockSignals(False)

def class_level_name_update(classLevelID: ID, timetable_editor: SchoolTimetableEditor, entry: BaseSettingEntry[ClassLevel]):
    class_level = SCHOOL.class_levels[classLevelID]
    
    for c_id in class_level.classes:
        class_name_update(c_id, timetable_editor, entry)
    
    timetable_editor.update_class_level_name(class_level)
    
    for combo_dict in timetable_editor.combination_widgets[classLevelID].combo_box_widgets:
        for cb in combo_dict["classes"]:
            cb.blockSignals(True)
            
            curr_c_id = cb.itemData(cb.currentIndex())
            
            for _ in range(cb.count()):
                c_id = cb.itemData(0)
                cls = class_level.classes[c_id]
                
                cb.removeItem(0)
                cb.addItem(f"{class_level.name.full()} {cls.name}", userData=c_id)
            
            cb.setCurrentIndex(next(i for i in range(cb.count()) if curr_c_id == cb.itemData(i)))
            
            cb.blockSignals(False)

