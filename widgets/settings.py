
from pathlib import Path

from matplotlib.cbook import flatten
from matplotlib.colors import get_named_colors_mapping

from attendance.base_widgets import BaseDataDisplayWidget
from communication import BaseCommSystem
from attendance.data_display_widgets import BarWidget, GraphWidget
from imports import *
import shutil

from .base import *
from .settings_options import *

from attendance import AttendanceManager


_T = TypeVar("_T")


class _Teacher_ClassAttendanceWidget(BaseWidget):
    def __init__(self, parent: TeachersSettingEntry, entry: AttendanceEntry, cls: Class, period_index: int, period_amt: int, check_state: Optional[bool] = None):
        super().__init__()
        
        self._parent = parent
        self.entry = entry
        self.cls = cls
        self.period_index = period_index
        self.period_amt = period_amt
        self.check_state = check_state
        
        self.setContentsMargins(10, 10, 10, 10)
        self.setProperty("class", "BorderRadiused Bordered SpecialBG1")
        
        self.check_state_label = QLabel()
        
        self.time_label = CustomLabel()
        self.time_label.setProperty("class", "Link")
        self.time_label.setCursor(Qt.CursorShape.PointingHandCursor)
        self.time_label.clicked.connect(self.goto)
        
        self.addWidget(QLabel(f"<span style='font-weight: 700; font-size: 28px'>{self.cls.level.name.full()} {self.cls.name}</span>"), alignment=Qt.AlignmentFlag.AlignCenter)
        self.addWidget(self.time_label, alignment=Qt.AlignmentFlag.AlignCenter)
        
        base = BaseWidget(QHBoxLayout)
        base.setContentsMargins(0, 0, 0, 0)
        base.setProperty("class", "NoBackground")
        
        base.addWidget(QLabel(f"<span style='font-size: 20px; font-weight: 500; color: {THEME_MANAGER.pallete_get("disabled")};'>{positionify(self.period_index + 1)} Period</span>"), stretch=1)
        base.addWidget(QLabel(f"<span style='font-size: 30px; font-weight: 900; color: {THEME_MANAGER.pallete_get("disabled")};'>●</span>"), stretch=1)
        base.addWidget(QLabel(f"<span style='font-size: 20px; font-weight: 700; color: {THEME_MANAGER.pallete_get("disabled")};'>{"<br>".join(wrapify_text(self.cls.timetable.table[self.entry.period.day][self.period_index].cls_name(), 20))}</span>"), stretch=1)
        base.addWidget(QLabel(f"<span style='font-size: 30px; font-weight: 900; color: {THEME_MANAGER.pallete_get("disabled")};'>●</span>"), stretch=1)
        base.addWidget(QLabel(f"<span style='font-size: 20px; font-weight: 700; color: {THEME_MANAGER.pallete_get("disabled")};'>{self.entry.period.day}, {self.entry.period.date}<br>{self.entry.period.month} {self.entry.period.year}</span>"), stretch=1)
        
        self.addWidget(base, alignment=Qt.AlignmentFlag.AlignCenter)
        self.addWidget(self.check_state_label, alignment=Qt.AlignmentFlag.AlignCenter)
        
        self.setPeriodAmount(self.period_amt)
        self.setCheckState(self.check_state)
    
    def goto(self):
        subject_id = self.cls.timetable.table[self.entry.period.day][self.period_index].id
        singleShotDaisyChain(lambda: self._parent.timetable_editor.option_button.click(), lambda: self._parent.timetable_editor.goto_timetable_items(self.cls, [(self.entry.period.day, self.period_index + i) for i in range(self.period_amt)], subject_id))
    
    def setCheckState(self, check_state: bool):
        self.check_state = check_state
        
        if self.check_state is None:
            text = "Missed"
            color = THEME_MANAGER.pallete_get("sl_unselected")
        elif self.check_state:
            text = "Incomplete"
            color = THEME_MANAGER.pallete_get("fg4")
        else:
            text = "Complete"
            color = THEME_MANAGER.pallete_get("sl_selected")
        
        self.check_state_label.setText(f"<span style='font-size: 25px; font-weight: 700; color: {color};'>{text}</span>")
    
    def setPeriodAmount(self, period_amt: int):
        self.period_amt = period_amt
        
        break_period = next(i + 1 for i, s_p in enumerate(self.cls.timetable.table[self.entry.period.day]) if s_p.id == BreakPeriod.id)
        
        time_setting = SCHOOL.settings.TIMETABLE_time_settings[self.cls.level.id].get(self.entry.period.day, SCHOOL.settings.TIMETABLE_time_settings[self.cls.level.id]["Everyday"])
        time_stamps = time_setting.get_timetable_stamps(len(self.cls.timetable.table[self.entry.period.day]), break_period)
        
        time = f"{time_stamps[self.period_index].split("-")[0].strip()} - {time_stamps[self.period_index + self.period_amt - 1].split("-")[1].strip()}"
        self.time_label.setText(f"<span style='font-weight: 900; font-size: 25px; color: {THEME_MANAGER.pallete_get("fg1")};'>{time}{f" ({self.period_amt} periods)" if self.period_amt > 1 else ""}</span>")

class _Prefect_PostEditor(BaseSettingDialog):
    def __init__(self, parent: StaffMainWidget, title: str, attendance_manager: AttendanceManager, sync: SyncManager):
        super().__init__(title)
        
        self.setFixedSize(650, 450)
        
        self.__init = True
        
        self.post_cb: Optional[QComboBox] = None
        self.attendance_manager = attendance_manager
        
        self.i_parent = parent
        self.sync = sync
        
        self.post_entries: dict[ID, EditableCancelableEntry] = {}
        
        self.main_widget: KeyedListFlowWidget[ID, EditableCancelableEntry] = KeyedListFlowWidget(4)
        self.main_widget.setVerticalSpacing(4)
        self.main_widget.setContentsMargins(0, 0, 0, 0)
        self.main_widget.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)
        
        add_new_pb = QPushButton("Add New")
        add_new_pb.clicked.connect(lambda: self.add_post(None))
        
        self.addWidget(self.main_widget)
        self.addWidget(add_new_pb, alignment=Qt.AlignmentFlag.AlignRight)
        
        for post_id in SCHOOL.posts:
            self.add_post(post_id)
        
        self.__init = False
    
    def _make_entry_action_funcs(self, entry: EditableCancelableEntry, id: ID):
        def update():
            post = SCHOOL.posts[id] = entry.get_text()
            
            if self.post_cb is not None:
                index = self.post_cb.count() - 1
                curr_index = self.post_cb.currentIndex()
                
                for i in range(self.post_cb.count()):
                    if self.post_cb.itemData(i) == id:
                        self.post_cb.removeItem(i)
                        
                        index = i
                        
                        break
                
                self.post_cb.insertItem(index, post, userData=id)
                
                if index == curr_index:
                    self.post_cb.setCurrentIndex(index)
                
            if not self.__init:
                self.i_parent.window().saved_state_changed.emit(True)
                
                self.i_parent.sync.update_operation(
                    self.sync.generate_action_name(self.i_parent.name, "post", "update"),
                    id,
                    {
                        "text": entry.get_text()
                    }
                )
            
            for prefect in SCHOOL.prefects.values():
                if id == prefect.post_id:
                    self.i_parent.widgets[prefect.id].set_post_label_text()
                    break
        
        def remove():
            SCHOOL.posts.pop(id)
            self.post_entries.pop(id)
            self.main_widget.popWidget(id)
            
            for prefect in SCHOOL.prefects.values():
                if id == prefect.post_id:
                    prefect.post_id = None
            
            if self.post_cb:
                curr_index = self.post_cb.currentIndex()
                
                for i in range(self.post_cb.count()):
                    if self.post_cb.itemData(i) == id:
                        self.post_cb.removeItem(i)
                        
                        if i == curr_index:
                            self.post_cb.setCurrentIndex(self.post_cb.count() - 1)
                        
                        break
            
            if not self.__init:
                self.i_parent.window().saved_state_changed.emit(True)
                
                self.i_parent.sync.queue_operation(
                    self.sync.generate_action_name(self.i_parent.name, "post", "delete"),
                    id
                )
        
        return update, remove
    
    def add_post(self, post_id: Optional[ID]):
        p_id = post_id or ID(str(uuid4()).replace("-", ""))
        
        if p_id not in SCHOOL.posts:
            SCHOOL.posts[p_id] = ""
        
        post_name = SCHOOL.posts[p_id]
        
        post_entry = EditableCancelableEntry(post_name)
        
        update_option, remove_option = self._make_entry_action_funcs(post_entry, p_id)
        
        post_entry.finished_editing_signal.connect(update_option)
        post_entry.deleted.connect(remove_option)
        
        self.main_widget.addWidget(p_id, post_entry, alignment=Qt.AlignmentFlag.AlignCenter)
        self.post_entries[p_id] = post_entry
        
        if post_id is None:
            post_entry.start_editing()
        
        if not self.__init:
            self.i_parent.window().saved_state_changed.emit(True)
            
            self.i_parent.sync.queue_operation(
                self.sync.generate_action_name(self.i_parent.name, "post", "add"),
                p_id
            )


class _Staff_CardScanScreen(BaseWidget):
    iud_changed = pySignal(ID)
    
    def __init__(self, entry: _T, parent: StaffSettingEntry, comm_system: BaseCommSystem):
        super().__init__()
        
        self.__init = True
        
        GLOBAL_VARS.STAFF_IUD_REGISTRATION_ACTIVE = True
        
        top_widget = BaseWidget(QHBoxLayout)
        
        self.cancel_button = BaseWidget()
        self.cancel_button.setFixedSize(40, 40)
        self.cancel_button.setContentsMargins(0, 0, 0, 0)
        self.cancel_button.enableCursorPointing()
        self.cancel_button.setProperty("class", "CancelButton NoBG SpecialBG1Hover BorderRadiused")
        self.cancel_button.clicked.connect(self.go_back)
        self.cancel_button.addWidget(QLabel("<span style='font-size: 30px; font-weight: bold;'>×</span>"), alignment=Qt.AlignmentFlag.AlignCenter)
        
        top_widget.addStretch()
        top_widget.addWidget(self.cancel_button)
        
        self.entry = entry
        self._parent = parent
        self.comm_system = comm_system
        
        self.just_scanned = False
        
        scan_img = Image("attendance/src/images/scan.png", height=330)
        scan_img.setStyleSheet("margin-bottom: 20px;")
        
        instruction_label = QLabel("Scan RFID card")
        instruction_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        info_label = QLabel(f"""
            <span style='font-size: 20px; font-weight: 500; text-align: left;'>
                <span style='font-weight: bold; color: {THEME_MANAGER.pallete_get('fg2')};'>ID:</span>{self.entry.id} <br>
                <span style='font-weight: bold; color: {THEME_MANAGER.pallete_get('fg2')};'>Name:</span>{self.entry.name.full()}
            </span>
        """)
        info_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        self.addWidget(top_widget)
        self.addWidget(scan_img, alignment=Qt.AlignmentFlag.AlignCenter)
        self.addWidget(instruction_label, alignment=Qt.AlignmentFlag.AlignCenter)
        self.addWidget(info_label, Qt.AlignmentFlag.AlignCenter)
        
        self.comm_signal: pyBoundSignal = self._parent.i_parent._window.attendance_manager.attendance_widget.comm_signal
        self.comm_signal.connect(self.scanned)
        
        for device in self.comm_system.devices.all():
            device.connection_changed.connect(self.connection_changed)
        
        self.is_iud_changed = False
        
        for opt_info in self._parent.i_parent.window().option_buttons:
            if opt_info is not None:
                btn, _ = opt_info
                btn.clicked.connect(self.clean_up)
        
        self.__init = False
    
    def _deactivate_just_scanned(self):
        self.just_scanned = False
    
    def clean_up(self):
        self.comm_signal.disconnect(self.scanned)
        
        self._parent.stack.removeWidget(self)
        self.deleteLater()
        
        self._parent.card_scan_screen_closed.emit()
        
        for opt_info in self._parent.i_parent.window().option_buttons:
            if opt_info is not None:
                btn, _ = opt_info
                btn.clicked.disconnect(self.clean_up)
    
    def go_back(self):
        GLOBAL_VARS.STAFF_IUD_REGISTRATION_ACTIVE = False
        
        if self.is_iud_changed:
            self.comm_system.send_message("REGISTERED")
            
            self.just_scanned = True
            QTimer.singleShot(500, self._deactivate_just_scanned)
        
        self._parent.stack.setCurrentIndex(1)
        self.clean_up()
    
    def connection_changed(self, connected: bool):
        if not self.comm_system.devices.all() and not connected and self._parent.stack.indexOf(self) == self._parent.stack.currentIndex():
            self.go_back()
    
    def scanned(self, iud: str):
        if self._parent.stack.currentIndex() == self._parent.stack.indexOf(self):
            for staff in list(SCHOOL.teachers.values()) + list(SCHOOL.prefects.values()):
                if staff.IUD == iud:
                    self.comm_system.send_message("UNREGISTERED")
                    self.just_scanned = True
                    
                    QTimer.singleShot(1000, lambda: self.comm_system.send_message("Card has already_ been assigned "))
                    
                    QMessageBox.warning(self, "KeyError", f"Card of IUD {iud} has already been assigned to the {"teacher" if isinstance(staff, Teacher) else "prefect"}: {staff.name.full()}")
                    
                    QTimer.singleShot(500, self._deactivate_just_scanned)
                    self.is_iud_changed = False
                    self.go_back()
                    
                    return
            
            self.set_iud(iud)
            
            self.is_iud_changed = True
            self.go_back()
            self.is_iud_changed = False
    
    def set_iud(self, iud: str):
        self.entry.IUD = ID(iud)
        self.iud_changed.emit(self.entry.IUD)
        
        if not self.__init:
            self.window().saved_state_changed.emit(True)
            
            self._parent.sync.update_operation(
                self._parent.sync.generate_action_name(self._parent.i_parent.name, "entry", "iud", "update"),
                self.entry.id,
                {
                    "iud": iud
                }
            )

class StaffSettingEntry[_T](BaseSettingEntry[_T]):
    class Staff_ProfileImageSelector(BaseWidget):
        class ProfileImage(BaseWidget):
            def __init__(self, width=None, height=None):
                super().__init__(QHBoxLayout)
                
                self.setContentsMargins(0, 0, 0, 0)
                
                self._width = width
                self._height = height
                
                self.placeholder_svg = SvgWidget(parent=self)
                self.profile_image = Image(parent=self, width=self._width, height=self._height)
                
                self.addWidget(self.placeholder_svg)
                self.addWidget(self.profile_image)
            
            def setImage(self, path: str, width: Optional[int] = None, height: Optional[int] = None):
                self._width = width or self._width
                self._height = height or self._height
                
                if path.endswith(".svg"):
                    self.placeholder_svg.setSVG(path)
                    self.placeholder_svg.set_all_colors(THEME_MANAGER.process_stylesheet("{text}"))
                    
                    if self._width:
                        self.placeholder_svg.set_scaled_width(self._width)
                    if self._height:
                        self.placeholder_svg.set_scaled_height(self._height)
                    
                    self.profile_image.setVisible(False)
                    self.placeholder_svg.setVisible(True)
                else:
                    self.profile_image.setImage(path, self._width, self._height)
                    
                    self.profile_image.setVisible(True)
                    self.placeholder_svg.setVisible(False)
        
        def __init__(self, entry: Staff, entry_parent: StaffSettingEntry[_T]):
            super().__init__()
            
            self.__init = True
            
            self.entry = entry
            self.entry_parent = entry_parent
            
            self.setSpacing(0)
            self.setContentsMargins(10, 10, 10, 10)
            self.setProperty("class", "SpecialBG2 BorderRadiused")
            self.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Maximum)
            
            self.image_path_filters = {
                "All": "*.png *.jpg *.jpeg *.jiff *.jfif *.webp *.svg",
                "PNG": "*.png",
                "JPEG": "*.jpg *.jpeg",
                "JIFF": "*.jiff *.jfif",
                "WebP": "*.webp",
                "SVG": "*.svg"
            }
            
            min_width = 200
            
            self.image = self.ProfileImage(width=min_width)
            
            self.select_image_pb = QPushButton("Change Profile Image")
            self.select_image_pb.setMinimumWidth(min_width)
            self.select_image_pb.clicked.connect(self.open_file_dialog)
            
            self.addWidget(self.image)
            self.addWidget(self.select_image_pb)
            
            self.set_image_path(self.entry.img_path)
            
            self.__init = False
        
        def are_images_same(self, path1: str, path2: str) -> bool:
            img1 = QImage(path1)
            img2 = QImage(path2)

            if img1.isNull() or img2.isNull():
                return False

            return img1 == img2
        
        def open_file_dialog(self):
            file_path, _ = QFileDialog.getOpenFileName(self, "Open Profile Image", "", ";;".join([f"{name} ({ext})" for name, ext in self.image_path_filters.items()]))
            
            if file_path:
                self.set_image_path(file_path)
                self.window().saved_state_changed.emit(True)
        
        def set_image_path(self, file_path: Optional[str]):
            default_path = f"{self.entry_parent.i_parent.ROOT_GENERAL_PROFILE_PATH}/default.svg"
            f_path = file_path or default_path
            
            root_path = self.entry_parent.i_parent.root_profile_image_path()
            
            d_path_w_ext = f"{root_path.as_posix()}/{self.entry.id}"
            
            if not os.path.exists(root_path):
                os.mkdir(root_path)
            
            new_ext = f_path.split('.')[-1]
            
            src = Path(f_path)
            dest = Path(f"{d_path_w_ext}.{new_ext}")
            
            str_dest = str(dest)
            
            _pot_exts = [filter_ext.split(".")[-1] for filter_exts in self.image_path_filters.values() for filter_ext in filter_exts.split()]
            
            for p_s_ext in _pot_exts:
                p_s_dest = f"{d_path_w_ext}.{p_s_ext}"
                
                if new_ext != p_s_ext and os.path.exists(p_s_dest):
                    os.remove(p_s_dest)
            
            if src.as_posix() != dest.as_posix() and not self.are_images_same(src.as_posix(), dest.as_posix()):
                shutil.copy(src, dest)
            
            if src.as_posix() != Path(default_path).as_posix() and self.entry.img_path != str_dest:
                self.entry.img_path = str_dest
                
                if not self.__init:
                    self.entry_parent.window().saved_state_changed.emit(True)
                    
                    self.entry_parent.sync.update_operation(
                        self.entry_parent.sync.generate_action_name(self.entry_parent.i_parent.name, "entry", "image", "update"),
                        self.entry.id,
                        {
                            "path": str_dest
                        }
                    )
            
            self.image.setImage(str_dest)
            
            self.entry_parent.profile_image.setImage(str_dest)
            self.entry_parent.info_widget.getChildren()[0].setVisible(bool(self.entry.img_path))
    
    card_scan_screen_opened = pySignal()
    card_scan_screen_closed = pySignal()
    
    def __init__(
        self,
        i_parent: StaffMainWidget,
        general_entry_name: str,
        extended_placeholders: list[str],
        custom_settings_format: list[tuple[str, tuple[type[BaseWidget], tuple, Qt.AlignmentFlag] | tuple[QWidget, Qt.AlignmentFlag]]],
        entry: Optional[_T],
        sync: SyncManager,
        stack: QStackedWidget,
        attendance_manager: AttendanceManager,
        id: Optional[ID] =  None
    ):
        
        self.card_scan_screen: Optional[_Staff_CardScanScreen] = None
        
        self.attendance_manager = attendance_manager
        
        super().__init__(i_parent, general_entry_name, extended_placeholders, custom_settings_format, entry, sync, stack, id)
        
        self.i_parent = i_parent
        self.comm_system: BaseCommSystem = self.i_parent._window.comm_system
        
        self.root_profile_pic_path = "src/images/profile"
        
        self.profile_image = Image(self.entry.img_path, height=100)
        self.profile_image.clicked.connect(lambda: singleShotDaisyChain(self.open_settings, lambda settings_screen: settings_screen.header_widget.getChildren()[0].select_image_pb.focusWidget()))
        
        w = BaseWidget()
        w.setProperty("class", f"BG4 BorderRadiused Bordered")
        w.setContentsMargins(15, 15, 15, 15)
        w.addWidget(self.profile_image)
        
        if not self.entry.img_path:
            w.setVisible(False)
        
        self.info_widget.insertWidget(0, w, alignment=Qt.AlignmentFlag.AlignCenter)
    
    def sync_reload(self, action, data):
        super().sync_reload(action, data)
        
        match action:
            case "image-update":
                path: str = data["path"]
                
                if self.settings_screen is None:
                    self.entry.img_path = path
                    
                    self.profile_image.setImage(path)
                    self.info_widget.getChildren()[0].setVisible(True)
                else:
                    image_selector = self.settings_screen.profile_image_selector
                    
                    image_selector.__init = True
                    image_selector.set_image_path(path)
                    image_selector.__init = False
            case "iud-update":
                iud: str = data["iud"]
                
                if self.card_scan_screen is None:
                    self.entry.IUD = ID(iud)
                else:
                    self.card_scan_screen.__init = True
                    self.card_scan_screen.set_iud(iud)
                    self.card_scan_screen.__init = False
    
    def open_settings(self):
        settings_screen = super().open_settings()
        
        def open_card_scan():
            if next((False for d in self.comm_system.devices.all() if d.is_connected), True):
                QMessageBox.warning(self, "CardScannerError", "No device connected")
                
                return
            
            self.card_scan_screen = _Staff_CardScanScreen(self.entry, self, self.comm_system)
            
            self.stack.addWidget(self.card_scan_screen)
            self.stack.setCurrentWidget(self.card_scan_screen)
            
            self.card_scan_screen_opened.emit()
        
        def update_iud_indicator():
            if self.entry.IUD is None:
                iud_visibility_toogle_cb.setVisible(False)
                iud_label.setText(f"<span style='font-size: 15px; font-weight: 400;'><i>N/A</i></span>")
            else:
                iud_visibility_toogle_cb.setVisible(True)
                set_iud_label_visibility(iud_visibility_toogle_cb.isChecked())
        
        def set_iud_label_visibility(is_visible: bool):
            if is_visible:
                iud_label.setText(f"<span style='font-size: 15px; font-weight: 700; color: {THEME_MANAGER.pallete_get('disabled')};'>IUD:</span> {self.entry.IUD}")
            else:
                iud_label.setText(f"<span style='font-size: 15px; font-weight: 700; color: {THEME_MANAGER.pallete_get('disabled')};'>IUD:</span> {"".join(["●" for _ in str(self.entry.IUD)])}")
        
        if self.entry.name.second or self.entry.name.third or self.entry.name.abbrev:
            settings_screen.toogle_name_format()
        
        iud_widget =  BaseWidget()
        iud_widget.setProperty("class", "SpecialBG2 BorderRadiused")
        
        iud_indicator_widget = BaseWidget(QHBoxLayout)
        iud_indicator_widget.setProperty("class", "NoBackground")
        
        iud_label = QLabel()
        iud_label.setProperty("class", "BG1 BorderRadiused")
        iud_label.setContentsMargins(10, 10, 10, 10)
        
        iud_visibility_toogle_cb = QCheckBox()
        iud_visibility_toogle_cb.clicked.connect(set_iud_label_visibility)
        set_iud_label_visibility(iud_visibility_toogle_cb.isChecked())
        
        QTimer.singleShot(100, update_iud_indicator)
        self.card_scan_screen_closed.connect(update_iud_indicator)
        self.card_scan_screen_closed.connect(lambda: self.card_scan_screen_closed.disconnect(update_iud_indicator))
        
        iud_indicator_widget.addWidget(iud_label, alignment=Qt.AlignmentFlag.AlignCenter)
        iud_indicator_widget.addWidget(iud_visibility_toogle_cb, alignment=Qt.AlignmentFlag.AlignCenter)
        
        iud_set_btn = QPushButton(f"Set {self.general_entry_name} IUD")
        iud_set_btn.clicked.connect(open_card_scan)
        
        iud_widget.addWidget(iud_indicator_widget)
        iud_widget.addWidget(iud_set_btn)
        
        settings_screen.profile_image_selector = self.Staff_ProfileImageSelector(self.entry, self)
        
        settings_screen.go_back_button.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Maximum)
        
        settings_screen.top_widget.addWidget(iud_widget)
        settings_screen.header_widget.insertWidget(0, settings_screen.profile_image_selector, alignment=Qt.AlignmentFlag.AlignCenter)
        
        return settings_screen
    
    def name_update(self):
        raise NotImplementedError()
    
    def get_staff_attendance_data(self) -> tuple[dict[str, tuple[int, int], dict[str, float]]]:
        raise NotImplementedError()
    
    def get_staff_punctuality_data(self) -> list[tuple[int, str, list[float]]]:
        raise NotImplementedError()
    
    def new_stats_widgets(self) -> BaseWidget:
        raise NotImplementedError()
    
    def new_charts_widgets(self) -> BaseWidget:
        raise NotImplementedError()
    
    def get_init_text(self):
        return self.entry.name.first, (self.entry.name.first, self.entry.name.second, self.entry.name.third, self.entry.name.abbrev)
    
    def get_repr_text(self):
        return f"{self.entry.name.full().strip()}{f" ({self.entry.name.abbrev})" if self.entry.name.abbrev is not None and self.entry.name.abbrev.strip() else ""}"
    
    def simple_name_changed(self, text, extended_line_edits):
        if extended_line_edits:
            full_name_e = extended_line_edits[0]
            full_name_e.setText(text)
            
            if extended_line_edits:
                for le in extended_line_edits[1:]:
                    le.blockSignals(True)
                    le.setText("")
                    le.blockSignals(False)
            
            self.entry.name.second = None
            self.entry.name.third = None
            self.entry.name.abbrev = None
    
    def extended_name_changed(self, index, text, simple_line_edit):
        match index:
            case 0:
                self.entry.name.first = text
            case 1:
                self.entry.name.second = text
            case 2:
                self.entry.name.third = text
            case 3:
                self.entry.name.abbrev = text
        
        self.name_update()
        
        if self.settings_screen and simple_line_edit and self.settings_screen.extended_edits_widget.isVisible():
            simple_line_edit.blockSignals(True)
            simple_line_edit.setText(f"{self.entry.name.first or ""}{" " + self.entry.name.second if self.entry.name.second is not None else ""}{" " + self.entry.name.third if self.entry.name.third is not None else ""}")
            simple_line_edit.blockSignals(False)
    
    def extended_name_empty(self, index, text):
        if self.settings_screen:
            key = f"E{index}EmptyNameWarning"

            if text:
                self.settings_screen.status_widget.removeLinient(key)
            
            match index:
                case 0:
                    if not text and self.settings_screen.extended_edits_widget.isVisible():
                        self.settings_screen.status_widget.addMessage(Status.WARN, key, f"Surname is empty")
                case 1:
                    if not text:
                        self.settings_screen.status_widget.addMessage(Status.WARN, key, f"First name is empty")
                case 2:
                    if not text:
                        self.settings_screen.status_widget.addMessage(Status.WARN, key, f"Other name is empty")
                case 3:
                    if not text:
                        self.settings_screen.status_widget.addMessage(Status.WARN, key, f"Abbreviation is empty")
    
    def delete(self):
        project_root_path = self.i_parent.root_profile_image_path()
        
        for path in list(project_root_path.glob(f"{self.entry.id}.*")):
            self.i_parent._window.volatile_paths.append(path)
        
        return super().delete()


class SubjectsSettingEntry(BaseSettingEntry[Subject]):
    def __init__(self, parent: SubjectsMainWidget, entry, timetable_editor: SchoolTimetableEditor, attendance_manager: AttendanceManager, sync: SyncManager, stack: QStackedWidget, id: Optional[ID] =  None):
        self.timetable_editor = timetable_editor
        self.attendance_manager = attendance_manager
        
        super().__init__(
            parent,
            "Subject",
            ["Full Name", "Abbreviation"],
            [
                ("Teachers who can teach this subject", (Subject_SelectionList, (self.timetable_editor,), None)),
                ("Classes offering this subject", (Subject_DropdownCheckBoxes, (self.timetable_editor,), Qt.AlignmentFlag.AlignCenter)),
            ],
            entry,
            sync,
            stack,
            id
        )
        
        self.addProperty("class", "SubjectSettingsEntry")
        
        self.teacher_info_list = KeyedListWidget() ; self.teacher_info_list.addProperty("class", "NoBackground")
        self.class_info_list = KeyedListWidget() ; self.class_info_list.addProperty("class", "NoBackground")
        
        self.info_widget.addWidget(LabeledField("Available Teachers", self.teacher_info_list))
        self.info_widget.addWidget(LabeledField("Offering Classes", self.class_info_list))
        
        for teacher in SCHOOL.teachers.values():
            if self.entry.id in teacher.subjects:
                self.add_teacher_info(teacher)
        
        for cls in self.entry.classes.values():
            self.add_class_info(cls)
    
    def sync_reload(self, action, subject_id, data):
        super().sync_reload(action, data)
        
        subject = SCHOOL.subjects[ID(subject_id)]
        
        match action:
            case "subject-teacher-select":
                teacher = SCHOOL.teachers[ID(data["id"])]
                
                if self.settings_screen is None:
                    teacher_entry: TeachersSettingEntry = self.i_parent._window.staff_widget.widgets[data["id"]]
                    
                    assign_teacher(teacher, subject_id, teacher_entry.settings_screen.custom_settings_widgets["Assign the subjects this teacher generally teaches"] if teacher_entry.settings_screen else None, self)
                    self.add_teacher_info(teacher)
                else:
                    subject_sl: Subject_SelectionList = self.settings_screen.custom_settings_widgets["Teachers who can teach this subject"]
                    sl_widget = subject_sl.widgets[subject_id]
                    
                    if isinstance(sl_widget, SL_UnSelectedWidget):
                        subject_sl.__init = True
                        sl_widget.click()
                        subject_sl.__init = False
            case "subject-teacher-deselect":
                teacher = SCHOOL.teachers[ID(data["id"])]
                
                if self.settings_screen is None:
                    teacher_entry: TeachersSettingEntry = self.i_parent._window.staff_widget.widgets[data["id"]]
                    
                    deassign_teacher(teacher, subject_id, self.timetable_editor, [s for s in SCHOOL.subjects.values() if isinstance(s, CombinedSubject) and subject_id in s.classes], teacher_entry.settings_screen.custom_settings_widgets["Assign the subjects this teacher generally teaches"] if teacher_entry.settings_screen else None, self)
                    self.teacher_info_list.popWidget(teacher.id)
                else:
                    subject_sl: Subject_SelectionList = self.settings_screen.custom_settings_widgets["Teachers who can teach this subject"]
                    sl_widget = subject_sl.widgets[subject_id]
                    
                    if isinstance(sl_widget, SL_SelectedWidget):
                        subject_sl.__init = True
                        sl_widget.click()
                        subject_sl.__init = False
            case "subject-class-select":
                class_level = SCHOOL.class_levels[ID(data["level-id"])]
                cls = class_level.classes[CLASS_ID(data["class-id"])]
                
                if self.settings_screen is None:
                    assign_subject_class(subject, cls, self.timetable_editor, self)
                    self.add_class_info(cls)
                else:
                    subject_dp: Subject_DropdownCheckBoxes = self.settings_screen.custom_settings_widgets["Classes offering this subject"]
                    dp_cb_widget = subject_dp.get(class_level.id).widget.get(cls.id)
                    
                    if dp_cb_widget.checkbox.isChecked():
                        subject_dp.__init = True
                        dp_cb_widget.checkbox.click()
                        subject_dp.__init = False
            case "subject-class-deselect":
                class_level = SCHOOL.class_levels[ID(data["level-id"])]
                cls = class_level.classes[CLASS_ID(data["class-id"])]
                
                if self.settings_screen is None:
                    deassign_subject_class(subject_id, cls, self.timetable_editor, [s for s in SCHOOL.subjects.values() if isinstance(s, CombinedSubject) and subject_id in s.classes], self)
                    self.class_info_list.popWidget(cls.id)
                else:
                    subject_dp: Subject_DropdownCheckBoxes = self.settings_screen.custom_settings_widgets["Classes offering this subject"]
                    dp_cb_widget = subject_dp.get(class_level.id).widget.get(cls.id)
                    
                    if not dp_cb_widget.checkbox.isChecked():
                        subject_dp.__init = True
                        dp_cb_widget.checkbox.click()
                        subject_dp.__init = False
    
    def update_teacher_info(self, teacher: Teacher):
        self.teacher_info_list.get(teacher.id).setText(teacher.name.full())
    
    def update_class_info(self, cls: Class):
        self.class_info_list.get(cls.id).setText(f"{cls.level.name.full()} {cls.name}")
    
    def add_teacher_info(self, teacher: Teacher):
        def last_func(subj_t_sl: Subject_SelectionList):
            widget = subj_t_sl.widgets[teacher.id]
            subj_t_sl.scroll_to(widget, 100)
            
            widget.focusWidget()
        
        self.teacher_info_list.addWidget(teacher.id, self.get_link(None, self.make_link_func(0, last_func)))
        self.update_teacher_info(teacher)
    
    def add_class_info(self, cls: Class):
        def open_dp(subj_t_dp_cb: Subject_DropdownCheckBoxes):
            lvl_widget = subj_t_dp_cb.get(cls.level.id)
            
            subj_t_dp_cb.scroll_to(lvl_widget, 100)
            lvl_widget.setOpen(True)
            
            return subj_t_dp_cb, lvl_widget, lvl_widget.widget.get(cls.id)
        
        def last_func(subj_t_dp_cb: Subject_DropdownCheckBoxes, lvl_widget: WidgetDropdown[KeyedListWidget], subj_t_sl: BaseWidget):
            subj_t_dp_cb.getScrollWidget().verticalScrollBar().setValue(lvl_widget.y() + subj_t_sl.y())
        
        self.class_info_list.addWidget(cls.id, self.get_link(None, self.make_link_func(1, open_dp, last_func)))
        self.update_class_info(cls)
    
    def open_settings(self):
        settings_screen = super().open_settings()
        
        if self.entry.name.abbrev:
            settings_screen.toogle_name_format()
        
        return settings_screen
    
    def new(self):
        return Subject(self.id, SubjectName("", ""), None, {})
    
    def delete(self):
        delete_subject(self.id, self.timetable_editor, self.attendance_manager, self)
        
        return super().delete()
    
    def get_init_text(self):
        return self.entry.name.first, (self.entry.name.first, self.entry.name.abbrev)
    
    def get_repr_text(self):
        return f"{self.entry.name.first.strip() if self.entry.name.first else (self.entry.name.abbrev.strip() if self.entry.name.abbrev else "")}{f" ({self.entry.name.abbrev})" if self.entry.name.abbrev and self.entry.name.first else ""}"
    
    def simple_name_changed(self, text, extended_line_edits):
        self.entry.name.first = text
        
        if extended_line_edits:
            full_name_e = extended_line_edits[0]
            full_name_e.setText(text)
        else:
            self.name_update()
    
    def extended_name_changed(self, index, text, simple_line_edit):
        match index:
            case 0:
                self.entry.name.first = text
                
                if simple_line_edit and text != simple_line_edit.text():
                    simple_line_edit.setText(text)
            case 1:
                self.entry.name.abbrev = text
        
        self.name_update()
    
    def extended_name_empty(self, index, text):
        key = f"E{index}EmptyNameWarning"
        
        match index:
            case 1:
                if self.settings_screen:
                    if text:
                        self.settings_screen.status_widget.removeLinient(key)
                    else:
                        self.settings_screen.status_widget.addMessage(Status.WARN, key, f"Abbreviation is empty (Switch to Short Name View)")

    def name_update(self):
        subject_name_update(self.id, self.timetable_editor, self)

class CombinedSubjectsSettingEntry(BaseSettingEntry[CombinedSubject]):
    def __init__(self, parent: SubjectsMainWidget, entry, timetable_editor: SchoolTimetableEditor, attendance_manager: AttendanceManager, sync: SyncManager, stack: QStackedWidget, id: Optional[ID] =  None):
        self.timetable_editor = timetable_editor
        self.attendance_manager = attendance_manager
        
        super().__init__(
            parent,
            "Combined Subject",
            None,
            [
                ("Child subjects under this combined subject", (CombinedSubject_SelectionList, (self.timetable_editor,), None)),
                ("Classes offering this combined subject", (CombinedSubject_DropdownCheckBoxes, (self.timetable_editor,), Qt.AlignmentFlag.AlignCenter)),
            ],
            entry,
            sync,
            stack,
            id
        )
        
        self.addProperty("class", "CombinedSubjectSettingsEntry")
        
        self.child_subjects_info_list = KeyedListWidget() ; self.child_subjects_info_list.setProperty("class", "NoBackground")
        self.offering_classes_info_list = KeyedListWidget() ; self.offering_classes_info_list.setProperty("class", "NoBackground")
        
        self.info_widget.addWidget(LabeledField("Child Subjects", self.child_subjects_info_list))
        self.info_widget.addWidget(LabeledField("Offering Classes", self.offering_classes_info_list))
        
        for subject in self.entry.subjects:
            self.add_child_subject_info(subject)
        
        for s_id, clses in self.entry.classes.items():
            subject = SCHOOL.subjects[s_id]
            
            self.offering_classes_info_list.addWidget(s_id, LabeledField(subject.cls_name(), KeyedListWidget()))
            
            for cls in clses.values():
                if cls.id in subject.classes:
                    self.add_subject_offering_class_info(subject, cls)
    
    def sync_reload(self, action, c_subject_id, data):
        super().sync_reload(action, data)
        
        c_subject = SCHOOL.subjects[ID(c_subject_id)]
        
        match action:
            case "combinedSubject-subject-select":
                subject = SCHOOL.subjects[ID(data["subject-id"])]
                
                if self.settings_screen is None:
                    assign_combined_subject_sub_subject(c_subject, subject, entry=self)
                    self.add_child_subject_info(subject)
                else:
                    subject_sl: CombinedSubject_SelectionList = self.settings_screen.custom_settings_widgets["Child subjects under this combined subject"]
                    sl_widget = subject_sl.widgets[subject.id]
                    
                    if isinstance(sl_widget, SL_UnSelectedWidget):
                        subject_sl.__init = True
                        sl_widget.click()
                        subject_sl.__init = False
            case "combinedSubject-subject-deselect":
                subject = SCHOOL.subjects[ID(data["subject-id"])]
                
                if self.settings_screen is None:
                    deassign_combined_subject_sub_subject(c_subject, subject.id, self.timetable_editor, entry=self)
                    self.child_subjects_info_list.popWidget(subject.id)
                else:
                    c_subject_sl: CombinedSubject_SelectionList = self.settings_screen.custom_settings_widgets["Child subjects under this combined subject"]
                    sl_widget = c_subject_sl.widgets[subject.id]
                    
                    if isinstance(sl_widget, SL_SelectedWidget):
                        c_subject_sl.__init = True
                        sl_widget.click()
                        c_subject_sl.__init = False
            case "combinedSubject-class-select":
                subject = SCHOOL.subjects[ID(data["subject-id"])]
                class_level = SCHOOL.class_levels[ID(data["level-id"])]
                cls = class_level.classes[CLASS_ID(data["class-id"])]
                
                if self.settings_screen is None:
                    assign_combined_subject_sub_subject_class(c_subject, subject.id, cls, self.timetable_editor, self)
                    self.add_subject_offering_class_info(subject, cls)
                else:
                    c_subject_dp: CombinedSubject_DropdownCheckBoxes = self.settings_screen.custom_settings_widgets["Classes offering this combined subject"]
                    dp_cb_widget = c_subject_dp.get(subject.id).widget.get(class_level.id).widget.get(cls.id)
                    
                    if dp_cb_widget.checkbox.isChecked():
                        c_subject_dp.__init = True
                        dp_cb_widget.checkbox.click()
                        c_subject_dp.__init = False
            case "combinedSubject-class-deselect":
                subject = SCHOOL.subjects[ID(data["subject-id"])]
                class_level = SCHOOL.class_levels[ID(data["level-id"])]
                cls = class_level.classes[CLASS_ID(data["class-id"])]
                
                if self.settings_screen is None:
                    deassign_combined_subject_sub_subject_class(c_subject, subject.id, cls, self.timetable_editor, self)
                    self.offering_classes_info_list.get(subject.id).inner_widget.popWidget(cls.id)
                else:
                    c_subject_dp: CombinedSubject_DropdownCheckBoxes = self.settings_screen.custom_settings_widgets["Classes offering this combined subject"]
                    dp_cb_widget = c_subject_dp.get(subject.id).widget.get(class_level.id).widget.get(cls.id)
                    
                    if not dp_cb_widget.checkbox.isChecked():
                        c_subject_dp.__init = True
                        dp_cb_widget.checkbox.click()
                        c_subject_dp.__init = False
    
    def update_child_subject_info(self, subject: Subject):
        self.child_subjects_info_list.get(subject.id).setText(subject.name.full())
    
    def update_subject_offering_class_info(self, subject: Subject, cls: Optional[Class] = None):
        s_labeled_field = self.offering_classes_info_list.get(subject.id)
        
        if s_labeled_field:
            s_labeled_field.label.setText(subject.cls_name())
            
            if cls:
                s_labeled_field.inner_widget.get(cls.id).setText(f"{cls.level.name.full()} {cls.name}")
    
    def add_child_subject_info(self, subject: Subject):
        def last_func(cs_sl: CombinedSubject_SelectionList):
            widget = cs_sl.widgets[subject.id]
            cs_sl.scroll_to(cs_sl.widgets[subject.id], 100)
            
            widget.focusWidget()
        
        self.child_subjects_info_list.addWidget(subject.id, self.get_link(None, self.make_link_func(0, last_func)))
        self.update_child_subject_info(subject)
    
    def add_subject_offering_class_info(self, subject: Subject, cls: Class):
        def open_subj_dp(cs_ss_dp_cb: CombinedSubject_DropdownCheckBoxes):
            subj_widget = cs_ss_dp_cb.get(subject.id)
            
            cs_ss_dp_cb.scroll_to(subj_widget, 100)
            subj_widget.setOpen(True)
            
            subj_widget.widget.get(cls.level.id).setOpen(True)
            
            return cs_ss_dp_cb, subj_widget, subj_widget.widget.get(cls.level.id)
        
        def last_func(cs_ss_dp_cb: CombinedSubject_DropdownCheckBoxes, subj_widget: WidgetDropdown, lvl_wd: WidgetDropdown):
            cs_ss_dp_cb.getScrollWidget().verticalScrollBar().setValue(subj_widget.y() + lvl_wd.y() + lvl_wd.widget.get(cls.id).y())
        
        self.offering_classes_info_list.get(subject.id).inner_widget.addWidget(cls.id, self.get_link(None, self.make_link_func(1, open_subj_dp, last_func)))
        self.update_subject_offering_class_info(subject, cls)
    
    def open_settings(self):
        settings_screen = super().open_settings()
        
        if self.entry.subjects:
            settings_screen.simple_name_changed(settings_screen.simple_line_edit.text())
        
        return settings_screen
    
    def new(self):
        return CombinedSubject(self.id, CombinedSubjectName(None, None), [], {}, SCHOOL.settings.DEFAULT_occurance_data)
    
    def delete(self):
        delete_combined_subject(self.id, self.timetable_editor, self.attendance_manager, self)
        
        return super().delete()
    
    def get_init_text(self):
        return self.entry.name.first, None

    def get_repr_text(self):
        return self.entry.name.first.strip() if self.entry.name.first else (self.entry.name.abbrev.strip() if self.entry.name.abbrev else "")
    
    def simple_name_changed(self, text, _):
        if text:
            self.entry.name.first = text
            self.entry.name.abbrev = None
        else:
            self.entry.name.first = None
            self.entry.name.abbrev = "/".join([s.name.short() for s in self.entry.subjects]) or None
        
        self.name_update()
    
    def simple_name_empty(self, text):
        if not self.entry.subjects:
            super().simple_name_empty(text)

    def name_update(self):
        combined_subject_name_update(self.id, self.timetable_editor, self)

class TeachersSettingEntry(StaffSettingEntry[Teacher]):
    def __init__(self, parent: StaffMainWidget, entry: Optional[Teacher], timetable_editor: SchoolTimetableEditor, attendance_manager: AttendanceManager, sync: SyncManager, stack: QStackedWidget, id: Optional[ID] =  None):
        self.timetable_editor = timetable_editor
        
        super().__init__(
            parent,
            "Teacher",
            ["Surname", "First Name", "Other Names", "Abbreviation"],
            [
                ("Assign the subjects this teacher generally teaches", (Teacher_SelectionList, (self.timetable_editor,), None)),
                ("Assign a particular subject and class to this teacher", (Teacher_DropdownCheckBoxes, (self.timetable_editor,), Qt.AlignmentFlag.AlignCenter)),
                ("General Information and Statistics", (self.new_stats_widgets, None)),
                ("Class Attendance", (self.new_class_attendance_widget, None)),
                ("Attendance and Punctuality", (self.new_charts_widgets, None)),
            ],
            entry,
            sync,
            stack,
            attendance_manager,
            id
        )
        
        self.addProperty("class", "TeacherSettingsEntry")
        
        self.subjects_info_list = KeyedListWidget() ; self.subjects_info_list.setProperty("class", "NoBackground")
        self.final_subject_class_selection_info_list = KeyedListWidget() ; self.final_subject_class_selection_info_list.setProperty("class", "NoBackground")
        
        self.info_widget.addWidget(LabeledField("Subjects Taught", self.subjects_info_list))
        self.info_widget.addWidget(LabeledField("Classes where Subject is Taught", self.final_subject_class_selection_info_list))
        
        for subject in self.entry.subjects.values():
            self.add_subject_info(subject)
        
        for subject in self.entry.subjects.values():
            self.final_subject_class_selection_info_list.addWidget(subject.id, LabeledField(subject.cls_name(), KeyedListWidget()))
            
            for cls in subject.classes.values():
                if next((True for s in SCHOOL.subjects.values() if isinstance(s, CombinedSubject) and s.classes.get(subject.id, {}).get(cls.id)), False) or (subject.id in cls.subjects and cls.subjects[subject.id].teacher is not None and self.entry.id == cls.subjects[subject.id].teacher.id):
                    self.add_class_subject_info(subject, cls)
    
    def sync_reload(self, action, teacher_id, data):
        super().sync_reload(action, data)
        
        teacher = SCHOOL.teachers[ID(teacher_id)]
        
        match action:
            case "teacher-subject-select":
                subject = SCHOOL.subjects[ID(data["id"])]
                
                if self.settings_screen is None:
                    assign_teacher(teacher, subject.id, entry=self)
                    self.add_subject_info(subject)
                else:
                    subject_sl: Teacher_SelectionList = self.settings_screen.custom_settings_widgets["Assign the subjects this teacher generally teaches"]
                    sl_widget = subject_sl.widgets[subject.id]
                    
                    if isinstance(sl_widget, SL_UnSelectedWidget):
                        subject_sl.__init = True
                        sl_widget.click()
                        subject_sl.__init = False
            case "teacher-subject-deselect":
                subject = SCHOOL.subjects[ID(data["subject-id"])]
                
                if self.settings_screen is None:
                    deassign_teacher(teacher, subject.id, self.timetable_editor, [s for s in SCHOOL.subjects.values() if isinstance(s, CombinedSubject) and subject.id in s.classes], entry=self)
                    self.subjects_info_list.popWidget(subject.id)
                else:
                    subject_sl: Teacher_SelectionList = self.settings_screen.custom_settings_widgets["Assign the subjects this teacher generally teaches"]
                    sl_widget = subject_sl.widgets[subject.id]
                    
                    if isinstance(sl_widget, SL_SelectedWidget):
                        subject_sl.__init = True
                        sl_widget.click()
                        subject_sl.__init = False
            case "teacher-subjectClass-select":
                    subject = SCHOOL.subjects[ID(data["subject-id"])]
                    class_level = SCHOOL.class_levels[ID(data["level-id"])]
                    cls = class_level.classes[CLASS_ID(data["class-id"])]
                    
                    if self.settings_screen is None:
                        assign_subject_class_teacher(teacher, subject.id, cls, self.timetable_editor, self)
                        self.add_class_subject_info(subject, cls)
                    else:
                        teacher_dp: Teacher_DropdownCheckBoxes = self.settings_screen.custom_settings_widgets["Classes offering this combined subject"]
                        dp_cb_widget = teacher_dp.get(subject.id).widget.get(class_level.id).widget.get(cls.id)
                        
                        if dp_cb_widget.checkbox.isChecked():
                            teacher_dp.__init = True
                            dp_cb_widget.checkbox.click()
                            teacher_dp.__init = False
            case "teacher-subjectClass-deselect":
                subject = SCHOOL.subjects[ID(data["subject-id"])]
                class_level = SCHOOL.class_levels[ID(data["level-id"])]
                cls = class_level.classes[CLASS_ID(data["class-id"])]
                
                if self.settings_screen is None:
                    deassign_subject_class_teacher(subject.id, cls, self.timetable_editor, self)
                    self.final_subject_class_selection_info_list.get(subject.id).inner_widget.popWidget(cls.id)
                else:
                    teacher_dp: Teacher_DropdownCheckBoxes = self.settings_screen.custom_settings_widgets["Classes offering this combined subject"]
                    dp_cb_widget = teacher_dp.get(subject.id).widget.get(class_level.id).widget.get(cls.id)
                    
                    if not dp_cb_widget.checkbox.isChecked():
                        teacher_dp.__init = True
                        dp_cb_widget.checkbox.click()
                        teacher_dp.__init = False
            case "teacher-combinedSubjectClass-select":
                c_subject = SCHOOL.subjects[ID(data["combined-subject-id"])]
                subject = SCHOOL.subjects[ID(data["subject-id"])]
                class_level = SCHOOL.class_levels[ID(data["level-id"])]
                cls = class_level.classes[CLASS_ID(data["class-id"])]
                
                if self.settings_screen is None:
                    assign_combined_subject_class_teacher(c_subject.id, subject.id, teacher, cls, self.timetable_editor, self)
                    self.add_class_subject_info(subject, cls)
                else:
                    teacher_dp: Teacher_DropdownCheckBoxes = self.settings_screen.custom_settings_widgets["Classes offering this combined subject"]
                    dp_cb_widget = teacher_dp.get(c_subject.id).widget.get(subject.id).widget.get(class_level.id).widget.get(cls.id)
                    
                    if dp_cb_widget.checkbox.isChecked():
                        teacher_dp.__init = True
                        dp_cb_widget.checkbox.click()
                        teacher_dp.__init = False
            case "teacher-combinedSubjectClass-deselect":
                c_subject = SCHOOL.subjects[ID(data["combined-subject-id"])]
                subject = SCHOOL.subjects[ID(data["subject-id"])]
                class_level = SCHOOL.class_levels[ID(data["level-id"])]
                cls = class_level.classes[CLASS_ID(data["class-id"])]
                
                if self.settings_screen is None:
                    deassign_combined_subject_class_teacher(c_subject.id, subject.id, cls, self.timetable_editor, self)
                    self.final_subject_class_selection_info_list.get(subject.id).inner_widget.popWidget(cls.id)
                else:
                    teacher_dp: Teacher_DropdownCheckBoxes = self.settings_screen.custom_settings_widgets["Classes offering this combined subject"]
                    dp_cb_widget = teacher_dp.get(c_subject.id).widget.get(subject.id).widget.get(class_level.id).widget.get(cls.id)
                    
                    if not dp_cb_widget.checkbox.isChecked():
                        teacher_dp.__init = True
                        dp_cb_widget.checkbox.click()
                        teacher_dp.__init = False
    
    def _make_filter_class_attendance_func(self, widget: BaseFlowGridWidget):
        def func(period: Period):
            for c_att_widget in widget.getChildren(_Teacher_ClassAttendanceWidget):
                c_att_widget.setVisible(period.year != c_att_widget.entry.period.year or period.month != c_att_widget.entry.period.month or period.date != c_att_widget.entry.period.date)
        
        return func
    
    def _make_class_goto_function(self, cls: Class, day: str, periods: list[int], subject_id: ID):
        def func():
            singleShotDaisyChain(lambda: self.timetable_editor.option_button.click(), lambda: self.timetable_editor.goto_timetable_items(cls, [(day, p) for p in periods], subject_id))
        
        return func
    
    def _filter_enable_toogled(self, widget: BaseWidget, filter_period_edit: GeneralPeriodEditor, class_attendance_widget: BaseFlowGridWidget):
        def func(on: bool):
            widget.setDisabled(not on)
            
            if on:
                filter_period_edit.periodChanged.emit(filter_period_edit.period)
            else:
                for c_att_widget in class_attendance_widget.getChildren(_Teacher_ClassAttendanceWidget):
                    c_att_widget.setVisible(True)
        
        return func
    
    def _add_class_attendance_widget(self, main_widget: BaseFlowGridWidget, entry: AttendanceEntry, cls: Class, period_index: int, period_amt: int):
        main_widget.addWidget(_Teacher_ClassAttendanceWidget(self, entry, cls, period_index, period_amt, entry.is_check_in), alignment=Qt.AlignmentFlag.AlignCenter)
    
    def _update_class_attendance_widget(self, main_widget: BaseFlowGridWidget, index: int):
        entry, cls, period_index, period_amt = self.entry.class_attendance[index]
        
        for widget in reversed(main_widget.getChildren(_Teacher_ClassAttendanceWidget)):
            if (
                cls.id == widget.cls.id and
                period_index == widget.period_index and
                entry.period.day == widget.entry.period.day and
                entry.period.date == widget.entry.period.date and
                entry.period.month == widget.entry.period.month and
                entry.period.year == widget.entry.period.year
            ):
                widget.setPeriodAmount(period_amt)
                widget.setCheckState(entry.is_check_in)
                
                break
        else:
            raise ValueError("InternalError: No matching class attendance widget")
    
    def update_subject_info(self, subject: Subject):
        self.subjects_info_list.get(subject.id).setText(subject.name.full())
    
    def update_class_subject_info(self, subject: Subject, cls: Optional[Class] = None):
        s_labeled_field = self.final_subject_class_selection_info_list.get(subject.id)
        
        if s_labeled_field:
            s_labeled_field.label.setText(subject.cls_name())
            
            if cls:
                s_labeled_field.inner_widget.get(cls.id).setText(f"{cls.level.name.full()} {cls.name}")
    
    def add_subject_info(self, subject: Subject):
        def last_func(t_sl: Teacher_SelectionList):
            widget = t_sl.widgets[subject.id]
            t_sl.scroll_to(t_sl.widgets[subject.id], 100)
            
            widget.focusWidget()
        
        self.subjects_info_list.addWidget(subject.id, self.get_link(None, self.make_link_func(0, last_func)))
        self.update_subject_info(subject)
    
    def add_class_subject_info(self, subject: Subject, cls: Class):
        def open_subj_dp(subj_t_dp_cb: Teacher_DropdownCheckBoxes):
            if (c_subj_id := next((s.id for s in SCHOOL.subjects.values() if isinstance(s, CombinedSubject) and s.classes.get(subject.id, {}).get(cls.id)), None)):
                c_subj_widget = subj_t_dp_cb.get(c_subj_id)
                subj_t_dp_cb.scroll_to(c_subj_widget, 100)
                
                c_subj_widget.setOpen(True)
                
                subj_widget = c_subj_widget.widget.get(subject.id)
            else:
                subj_widget = subj_t_dp_cb.get(subject.id)
                subj_t_dp_cb.scroll_to(subj_widget, 100)
            
            subj_widget.setOpen(True)
            
            subj_widget.widget.get(cls.level.id).setOpen(True)
            
            return subj_t_dp_cb, subj_widget, subj_widget.widget.get(cls.level.id)
        
        def last_func(subj_t_dp_cb: Teacher_DropdownCheckBoxes, subj_widget: WidgetDropdown, lvl_wd: WidgetDropdown):
            subj_t_dp_cb.getScrollWidget().verticalScrollBar().setValue(subj_widget.y() + lvl_wd.y() + lvl_wd.widget.get(cls.id).y())
        
        self.final_subject_class_selection_info_list.get(subject.id).inner_widget.addWidget(cls.id, self.get_link(None, self.make_link_func(1, open_subj_dp, last_func)))
        self.update_class_subject_info(subject, cls)
    
    def add_class_attendance(self, period: Period, cls: Class):
        break_period = next(i + 1 for i, s_p in enumerate(cls.timetable.table[period.day]) if s_p.id == BreakPeriod.id)
        
        time_setting = SCHOOL.settings.TIMETABLE_time_settings[cls.level.id].get(period.day, SCHOOL.settings.TIMETABLE_time_settings[cls.level.id]["Everyday"])
        time_stamps = time_setting.get_time_stamps(len(cls.timetable.table[period.day]), break_period)
        cin_interval_max = SCHOOL.attendance.teacher_class_attendance_time_settings.check_in_border_interval_minutes
        cout_interval_max = SCHOOL.attendance.teacher_class_attendance_time_settings.check_out_border_interval_minutes
        timeline_dates = SCHOOL.attendance.teacher_class_attendance_time_settings.timeline_dates
        
        min_abs_diff = math.inf
        min_diff = None
        
        closest_index = None
        error_data =  None
        att_info = None
        
        for i, t in enumerate(time_stamps):
            if i < len(cls.timetable.table[period.day]):
                diff = period.time.in_minutes() - t.in_minutes()
                abs_diff = math.fabs(diff)
                
                if abs_diff < min_abs_diff:
                    closest_index = i
                    min_diff = diff
                    min_abs_diff = abs_diff
        
        prev_info = next(
            (
                (i, p_index)
                for i, (att_entry, c, p_index, p_amt) in
                enumerate(sorted(self.entry.class_attendance, key=lambda e: period.in_minutes() - e[0].period.in_minutes()))
                if (
                    c.id == cls.id and
                    period.time.in_minutes() > att_entry.period.time.in_minutes() and
                    period.day == att_entry.period.day and
                    period.date == att_entry.period.date and
                    period.month == att_entry.period.month and
                    period.year == att_entry.period.year and
                    (att_entry.is_check_in or abs(closest_index - p_index) - p_amt in (0, 1))
                )
            ),
            None
        )
        
        prev_entry_info = next(
            (
                (att_entry, p_amt)
                for att_entry, c, p_index, p_amt in
                sorted(self.entry.class_attendance, key=lambda e: period.in_minutes() - e[0].period.in_minutes())
                if (
                    c.id == cls.id and
                    p_index <= closest_index <= p_index + p_amt - 1 and
                    period.day == att_entry.period.day and
                    period.date == att_entry.period.date and
                    period.month == att_entry.period.month and
                    period.year == att_entry.period.year
                )
            ),
            None
        )
        
        if next((True for t_d in timeline_dates if t_d[0].in_minutes() <= period.in_minutes() <= t_d[1].in_minutes()), False):
            curr_s = cls.timetable.table[period.day][closest_index]
            
            if prev_info is not None:
                info_index, prev_index = prev_info
                
                prev_s = cls.timetable.table[period.day][prev_index]
                
                period_amount = closest_index - prev_index
                
                if period_amount:
                    if prev_s.id == curr_s.id or (closest_index and prev_s.id == cls.timetable.table[period.day][closest_index - 1].id):
                        if min_abs_diff <= cout_interval_max:
                            if not prev_entry_info or (not prev_entry_info[0].is_check_in and prev_entry_info[1] != period_amount):
                                rep_att_entry, _, rep_period_index, _ = self.entry.class_attendance[info_index]
                                att_info = info_index, (rep_att_entry, cls, rep_period_index, period_amount)
                            else:
                                error_data = "CheckOutError", "Can only check out of class once"
                        elif min_diff < 0:
                            error_data = "CheckOutError", "Check-Out time is too early"
                        else:
                            error_data = "CheckOutError", "Check-Out time is too late"
                    elif curr_s.id == BreakPeriod.id:
                        error_data = "BreakTimeEncroachmentError", "Cannot Check-Out this late into break time"
                    else:
                        error_data = "CheckOutError", "Check-Out time is too late (Encroaches on another subjects time)"
                else:
                    error_data = "CheckOutError", "Cannot Check-Out of Class immediately after Checking-In"
            elif (isinstance(curr_s, Subject) and curr_s.id in self.entry.subjects) or (isinstance(curr_s, CombinedSubject) and ((True for s_s in curr_s.subjects if s_s.id in self.entry.subjects), False)):
                if min_abs_diff <= cin_interval_max:
                    if not prev_entry_info:
                        att_info = AttendanceEntry(period, self.entry, True), cls, closest_index, 1
                    else:
                        error_data = "CheckInError", "Can only check into class once"
                elif min_diff < 0:
                    error_data = "CheckInError", "Check-In time is too early"
                else:
                    error_data = "CheckInError", "Check-In time is too late"
            elif curr_s.id == BreakPeriod.id:
                error_data = "BreakTimeEncroachmentError", "Cannot start a class this deep into break time"
            else:
                error_data = "CheckInError", "No Class at this Time"
        else:
            error_data = "TimelineError", "There are no classes during this period"
        
        if error_data:
            err_name, err_msg = error_data
            
            self.comm_system.send_message(f"UNSCANNED")
            
            QTimer.singleShot(
                500,
                lambda: self.comm_system.send_message(f"{" " * int((16 - len(err_name)) / 2)}{err_name}")
            )
            
            QMessageBox.warning(self.i_parent, err_name, err_msg)
            
            return
        elif att_info:
            if len(att_info) == 2:
                i, info = att_info
                att_entry, *_ = info
                
                att_entry.is_check_in = False
                
                if att_entry.extras is None:
                    att_entry.extras = []
                
                att_entry.extras.append(period.time)
                
                self.entry.class_attendance[i] = info
                
                att_info = info
                
                if self.settings_screen:
                    self._update_class_attendance_widget(self.settings_screen.custom_settings_widgets["Class Attendance"].getChildren(BaseWidget)[1], i)
            else:
                self.entry.class_attendance.append(att_info)
                
                if self.settings_screen:
                    self._add_class_attendance_widget(self.settings_screen.custom_settings_widgets["Class Attendance"].getChildren(BaseWidget)[1], *att_info)
            
            LOADED_SCHOOL.teachers[self.entry.id].class_attendance = self.entry.class_attendance
            
            self.i_parent._window.silent_save(LOADED_SCHOOL)
        else:
            raise ValueError(f"InternalError: No action possible at this point")
    
    def get_staff_attendance_data(self):
        weeks_data = {}
        
        teacher_working_days = list(set(d for s in self.entry.subjects.values() for t, d, _ in s.get_periods(self.entry) if t and t.id == self.entry.id))

        for attendance in self.entry.attendance:
            if BaseDataDisplayWidget.is_entry_countable(attendance, teacher_working_days, SCHOOL.attendance.teacher_attendance_time_settings.timeline_dates):
                curr_index = DAYS_OF_THE_WEEK.index(attendance.period.day)
                
                days = teacher_working_days
                
                if attendance.period.date - curr_index < 1:
                    start_date = 1
                    days = [day for day in days if not (DAYS_OF_THE_WEEK.index(day) < abs(attendance.period.date - curr_index) + 1)]
                else:
                    start_date = attendance.period.date - curr_index
                
                if attendance.period.date - curr_index + 6 > MONTHS_OF_THE_YEAR[attendance.period.month]:
                    end_date = MONTHS_OF_THE_YEAR[attendance.period.month]
                    days = [day for day in days if not (DAYS_OF_THE_WEEK.index(day) > MONTHS_OF_THE_YEAR[attendance.period.month] - (attendance.period.date - curr_index))]
                else:
                    end_date = attendance.period.date - curr_index + 6
                
                if start_date != end_date:
                    name_key = f"{attendance.period.month} {attendance.period.year}\n{positionify(start_date)} to {positionify(end_date)}"
                else:
                    name_key = f"{attendance.period.year}\n{positionify(start_date)} {attendance.period.month}"
                
                if days:
                    if name_key not in weeks_data:
                        weeks_data[name_key] = [0, len(days)]
                    
                    weeks_data[name_key][0] += 1
        
        return weeks_data, {key: amt_attended / total * 100 for key, (amt_attended, total) in weeks_data.items()}
    
    def get_staff_punctuality_data(self):
        attendance_time_settings = SCHOOL.attendance.teacher_attendance_time_settings
        working_days = list(set(d for s in self.entry.subjects.values() for t, d, _ in s.get_periods(self.entry) if t and t.id == self.entry.id))
        
        full_y_plot_points = []
        for index, day in enumerate(working_days):
            y_plot_points = [attendance_time_settings.check_in_time.in_minutes() - attendance.period.time.in_minutes() for attendance in self.entry.attendance if BaseDataDisplayWidget.is_entry_countable(attendance, [day], attendance_time_settings.timeline_dates)]
            
            if y_plot_points:
                full_y_plot_points.append([index, day, y_plot_points])
        
        return full_y_plot_points
    
    def new_class_attendance_widget(self):
        widget = BaseWidget()
        
        class_attendance_widget = BaseFlowGridWidget(4)
        class_attendance_widget.setVerticalSpacing(4)
        class_attendance_widget.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)
        class_attendance_widget.setFixedHeight(500)
        
        go_left_label = ArrowWidget(90)
        go_left_label.setContentsMargins(10, 10, 10, 10)
        go_left_label.setProperty("class", "SpecialBG1Hover BorderRadiused")
        go_left_label.clicked.connect(lambda: filter_period_edit.set(filter_period_edit.period - DAY))
        
        go_right_label = ArrowWidget(270)
        go_right_label.setContentsMargins(10, 10, 10, 10)
        go_right_label.setProperty("class", "SpecialBG1Hover BorderRadiused")
        go_right_label.clicked.connect(lambda: filter_period_edit.set(filter_period_edit.period + DAY))
        
        filter_period_edit = GeneralPeriodEditor(self.i_parent._window)
        filter_period_edit.setProperty("class", "BorderRadiused BG2")
        filter_period_edit.periodChanged.connect(self._make_filter_class_attendance_func(class_attendance_widget))
        
        filter_widget = BaseWidget(QHBoxLayout)
        filter_widget.setProperty("class", "NoBG")
        filter_widget.setContentsMargins(0, 0, 0, 0)
        filter_widget.setSpacing(15)
        
        filter_widget.addWidget(go_left_label, alignment=Qt.AlignmentFlag.AlignCenter)
        filter_widget.addWidget(filter_period_edit, alignment=Qt.AlignmentFlag.AlignCenter)
        filter_widget.addWidget(go_right_label, alignment=Qt.AlignmentFlag.AlignCenter)
        
        filter_widget_wrapper = BaseWidget()
        filter_widget_wrapper.setProperty("class", "BorderRadiused BG3")
        
        enabled_filter_func = self._filter_enable_toogled(filter_widget, filter_period_edit, class_attendance_widget)
        enabled_checkbox = QCheckBox("Enabled")
        enabled_checkbox.clicked.connect(enabled_filter_func)
        
        filter_widget_wrapper.addWidget(filter_widget)
        filter_widget_wrapper.addWidget(enabled_checkbox, alignment=Qt.AlignmentFlag.AlignLeft)
        
        for entry, cls, period_index, period_amt in self.entry.class_attendance:
            self._add_class_attendance_widget(class_attendance_widget, entry, cls, period_index, period_amt)
        
        enabled_filter_func(False)
        
        widget.addWidget(filter_widget_wrapper, alignment=Qt.AlignmentFlag.AlignRight)
        widget.addWidget(class_attendance_widget)
        
        return widget
    
    def new_stats_widgets(self):
        stats_widget = BaseScrollWidget(QHBoxLayout)
        stats_widget.setContentsMargins(50, 20, 50, 20)
        stats_widget.setFixedHeight(350)
        stats_widget.setSpacing(150)
        
        weeks_data, plot_data = self.get_staff_attendance_data()
        
        full_y_plot_points = self.get_staff_punctuality_data()
        
        full_y_plot_points = list(flatten([p for _, _, p in full_y_plot_points]))
        
        if full_y_plot_points:
            score_list = [1 + int(p) / 60 for p in full_y_plot_points]
            
            p_score_factor = sum(score_list) / len(score_list)
            
            r = max(min((1 - (p_score_factor)) * 255, 255), 0)
            g = max(min(p_score_factor * 255, 255), 0)
            b = 10
        else:
            r = g = b = 255
        
        cins = [att.period.time.in_seconds() for att in self.entry.attendance if att.is_check_in]
        avg_cit = Time(0, 0, sum(cins) / len(cins) if cins else 0)
        avg_cit.normalize()
        avg_cit.second = int(avg_cit.second)
        
        couts = [att.period.time.in_seconds() for att in self.entry.attendance if not att.is_check_in]
        avg_cot = Time(0, 0, sum(couts) / len(couts) if couts else 0)
        avg_cot.normalize()
        avg_cot.second = int(avg_cot.second)
        
        attendance_amt_widget = QLabel(
            f"""
            <span>
                <span style='font-size: 20px; font-weight: 500; color: {THEME_MANAGER.process_stylesheet("{disabled}")};'>Total Attendance:  </span>
                <span style='font-size: 15px; font-weight: 900; color: {THEME_MANAGER.process_stylesheet("{text}")};'>
                        {str(sum(amt_attended for amt_attended, _ in weeks_data.values())) if plot_data else "No Data"}
                    </span>
            </span>
            <br>
            <span>
                <span style='font-size: 20px; font-weight: 500; color: {THEME_MANAGER.process_stylesheet("{disabled}")};'>Attendance:  </span>
                <span style='font-size: 15px; font-weight: 900; color: {THEME_MANAGER.process_stylesheet("{text}")};'>
                        {str(int(sum(list(plot_data.values())) / len(plot_data))) + "%" if plot_data else "No Data"}
                    </span>
            </span>
            <br>
            <span>
                <span style='font-size: 20px; font-weight: 500; color: {THEME_MANAGER.process_stylesheet("{disabled}")};'>Punctuality Score:  </span>
                <span style='font-size: 15px; font-weight: 900; color: rgb({r}, {g}, {b});'>
                    {round(p_score_factor, 2) if full_y_plot_points else "No Data"}
                </span>
            </span>
            <br>
            <span>
                <span style='font-size: 20px; font-weight: 500; color: {THEME_MANAGER.process_stylesheet("{disabled}")};'>Avg Check-in Time:  </span>
                <span style='font-size: 15px; font-weight: 900; color: {THEME_MANAGER.process_stylesheet("{text}")};'>
                        {avg_cit.to_str() if cins else "No Data"}
                    </span>
            </span>
            <br>
            <span>
                <span style='font-size: 20px; font-weight: 500; color: {THEME_MANAGER.process_stylesheet("{disabled}")};'>Avg Check-out Time:  </span>
                <span style='font-size: 15px; font-weight: 900; color: {THEME_MANAGER.process_stylesheet("{text}")};'>
                        {avg_cot.to_str() if couts else "No Data"}
                    </span>
            </span>
            <br>
            """)
        
        duties_widget = BaseFlowGridWidget(2)
        duties_widget.setFixedSize(700, 300)
        duties_widget.setVerticalSpacing(10)
        duties_widget.setHorizontalSpacing(10)
        duties_widget.setContentsMargins(0, 0, 0, 0)
        duties_widget.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)
        
        for subject in self.entry.subjects.values():
            cls_displayed_list = []
            
            for cls_id, cls in subject.classes.items():
                subject_periods = []
                
                for day, periods in cls.timetable.table.items():
                    for s in periods:
                        if day not in subject_periods:
                            if isinstance(s, Subject):
                                if self.entry.id == s.teacher.id:
                                    subject_periods.append(day)
                            elif isinstance(s, CombinedSubject):
                                if next((True for s_s in s.subjects if s_s.id == subject.id and s_s.teacher is not None and s_s.teacher.id == self.entry.id), False):
                                    subject_periods.append(day)
                    
                for day in subject_periods:
                    k = day, cls_id
                    
                    if k not in cls_displayed_list:
                        cls_displayed_list.append(k)
                    else:
                        continue
                    
                    timing = SCHOOL.settings.TIMETABLE_time_settings[cls.level.id].get(day, SCHOOL.settings.TIMETABLE_time_settings[cls.level.id]["Everyday"])
                    stamps = timing.get_timetable_stamps(cls.level.period_amount, cls.level.break_period)
                    
                    periods_data = []
                    
                    for i, s in enumerate(cls.timetable.table[day]):
                        if s.id == subject.id:
                            if not i or cls.timetable.table[day][i - 1].id != subject.id:
                                periods_data.append([i])
                            else:
                                periods_data[-1].append(i)
                    
                    for rows in periods_data:
                        widg = BaseWidget()
                        widg.setMinimumWidth(250)
                        widg.setContentsMargins(15, 15, 15, 15)
                        widg.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Maximum)
                        widg.setProperty("class", "TeacherTimetableStatEntry")
                        widg.enableCursorPointing()
                        
                        top_widget = BaseWidget(QHBoxLayout)
                        top_widget.setProperty("class", "NoBackground")
                        top_widget.setContentsMargins(0, 0, 0, 0)
                        
                        top_widget.addWidget(QLabel(f"<span style='font-weight: 600; font-size: 12px'>{day}</span>"), alignment=Qt.AlignmentFlag.AlignLeft)
                        top_widget.addWidget(QLabel(f"<span style='font-weight: 600; font-size: 15px'>{cls.level.name.full()} {cls.name}</span>"), alignment=Qt.AlignmentFlag.AlignCenter)
                        top_widget.addWidget(QLabel(f"<span style='font-weight: 600; font-size: 12px'>{stamps[rows[0]].split("-")[0].strip()} - {stamps[rows[-1]].split("-")[1].strip()}</span>"), alignment=Qt.AlignmentFlag.AlignRight)
                        
                        central_info = BaseWidget()
                        central_info.setProperty("class", "NoBackground")
                        central_info.setContentsMargins(0, 0, 0, 0)
                        central_info.setSpacing(0)
                        
                        central_info.addWidget(QLabel(f"<span style='font-weight: 800; font-size: 50px'>{"<br>".join(wrapify_text(subject.cls_name(), 13))}</span>"))
                        central_info.addWidget(QLabel(f"<span style='font-size: 20px'>{"<br>".join(wrapify_text(" ● ".join([f"{positionify(r + 1)} Period" for r in rows]), 30))}</span>"))
                        
                        widg.addWidget(top_widget)
                        widg.addWidget(central_info)
                        
                        goto_func = self._make_class_goto_function(cls, day, rows, subject.id)
                        
                        widg.clicked.connect(goto_func)
                        top_widget.clicked.connect(goto_func)
                        central_info.clicked.connect(goto_func)
                        
                        duties_widget.addWidget(widg)
        
        stats_widget.addWidget(LabeledField("Classes", duties_widget, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Minimum), alignment=Qt.AlignmentFlag.AlignTop, stretch=5)
        stats_widget.addWidget(attendance_amt_widget, alignment=Qt.AlignmentFlag.AlignTop, stretch=5)
        
        return stats_widget
    
    def new_charts_widgets(self):
        attendance_widget = BarWidget("Monthly Attendance Chart", "Time (Weeks)", "Attendance (%)") ; attendance_widget.bar_canvas.axes.set_ylim(0, 110)
        punctuality_widget = GraphWidget("Monthly Punctuality Graph", "Scan Interval", "Punctuality (Minutes)")

        chart_widget = BaseWidget()
        chart_widget.setContentsMargins(10, 0, 10, 0)
        
        chart_widget.addWidget(attendance_widget)
        chart_widget.addWidget(punctuality_widget)

        staff_list = list(SCHOOL.teachers)

        attendance_widget.clear()
        punctuality_widget.clear()
        
        color = list(get_named_colors_mapping().values())[staff_list.index(self.entry.id) % len(list(get_named_colors_mapping().values()))]
        
        _, plot_data = self.get_staff_attendance_data()
        
        attendance_widget.add_data(f"{self.entry.name.full()} Attendance Data", color, plot_data)
        
        for index, day, y_plot_points in self.get_staff_punctuality_data():
            punctuality_widget.plot(None, y_plot_points, label=day, marker='o', color=list(get_named_colors_mapping().values())[index + 200])

        return chart_widget
    
    def new(self):
        return Teacher(self.id, StaffName("", "", "", ""), None, None, [], {}, {})
    
    def delete(self):
        delete_teacher(self.id, self.timetable_editor, self)
        
        return super().delete()

    def name_update(self):
        teacher_name_update(self.id, self.timetable_editor, self)

class PrefectsSettingEntry(StaffSettingEntry[Prefect]):
    def __init__(self, parent: StaffMainWidget, entry: Optional[Prefect], attendance_manager: AttendanceManager, post_editor: _Prefect_PostEditor, sync: SyncManager, stack: QStackedWidget, id: Optional[ID] =  None):
        super().__init__(
            parent,
            "Prefect",
            ["Surname", "First Name", "Other Names", "Abbreviation"],
            [
                ("Select Class", (Prefect_ClassSelector, (), Qt.AlignmentFlag.AlignCenter)),
                ("Select Post", (self.get_post_cb, None)),
                ("Set Duties", (Prefect_DutyAssigner, (), Qt.AlignmentFlag.AlignCenter)),
                ("Attendane and Punctuality Statistics", (self.new_stats_widgets, Qt.AlignmentFlag.AlignCenter)),
                ("Attendance Chart and Punctuality Graph", (self.new_charts_widgets, None))
            ],
            entry,
            sync,
            stack,
            attendance_manager,
            id
        )
        
        self.__init = True
        
        self.post_editor = post_editor
        
        self.addProperty("class", "PrefectSettingsEntry")
        
        self.sub_class_list = KeyedListWidget() ; self.sub_class_list.setProperty("class", "NoBackground")
        self.subjects_info_list = KeyedListWidget() ; self.subjects_info_list.setProperty("class", "NoBackground")
        
        def f5(settings_screen: SettingsScreen):
            assert self.entry.cls
            
            lvl_cls_maker: ClassLevel_ClassMaker = settings_screen.custom_settings_widgets["Create and edit the classes in this level"]
            
            settings_screen.scroll_widget.getScrollWidget().ensureWidgetVisible(lvl_cls_maker)
            
            editable_option_widget = lvl_cls_maker.main_area.get(self.entry.cls.id)
            
            lvl_cls_maker.main_area.scroll_to(lvl_cls_maker.main_area.getWidgetRow(editable_option_widget), 100)
            editable_option_widget.start_editing()
        
        self.class_info_label = self.get_link(None, lambda: self.goto_entry_settings("class levels", self.entry.cls.level.id, f5) if self.entry.cls else None)
        
        def pf2():
            post_entry = post_editor.main_widget.get(self.entry.post_id)
            
            post_editor.main_widget.scroll_to(post_editor.main_widget.getWidgetRow(post_entry), 100)
            post_entry.start_editing()
        
        self.post_info_label = self.get_link(None, lambda: singleShotDaisyChain(lambda: post_editor.exec(), pf2) if self.entry.post_id else None)
        
        self.duties_info: KeyedListWidget[str, LabeledField[KeyedListWidget[int, QLabel]]] = KeyedListWidget()
        
        w1 = BaseWidget(QHBoxLayout)
        w1.addWidget(LabeledField("Class", self.class_info_label))
        w1.addWidget(LabeledField("Post", self.post_info_label))
        
        w2 = BaseWidget()
        w2.addWidget(LabeledField("Duties", self.duties_info))
        
        self.info_widget.addWidget(w1)
        self.info_widget.addWidget(w2)
        
        self.set_class_label_text()
        self.set_post_label_text()
        
        for day, duties in self.entry.duties.items():
            self.duties_info.addWidget(day, LabeledField(day, KeyedListWidget()))
            
            for i in range(len(duties)):
                self.add_duty_info(day, i)
    
        self.__init = False
    
    def sync_reload(self, action, _, data):
        super().sync_reload(action, data)
        
        match action:
            case "prefect-class-select":
                class_level = SCHOOL.class_levels[ID(data["level-id"])]
                
                c_id = CLASS_ID(data["class-id"])
                c_id.class_level_id = class_level.id
                
                cls = class_level.classes[c_id]
                
                if self.settings_screen is None:
                    self.entry.cls = cls
                    self.set_class_label_text()
                else:
                    prefect_cs: Prefect_ClassSelector = self.settings_screen.custom_settings_widgets["Select Class"]
                    cs_widget = prefect_cs.widgets[cls.id]
                    
                    if not cs_widget.isChecked():
                        prefect_cs.__init = True
                        cs_widget.click()
                        prefect_cs.__init = False
            case "prefect-post-select":
                if self.settings_screen is None:
                    self._post_changed_func(ID(data["id"]))
                else:
                    post_cb: QComboBox = self.settings_screen.custom_settings_widgets["Select Post"]
                    
                    self.__init = True
                    post_cb.setCurrentIndex(next(i for i in range(post_cb.count()) if ID(data["id"]) == post_cb.itemData(i)))
                    self.__init = False
            case "prefect-duty-add":
                day = data["day"]
                
                if self.settings_screen is None:
                    if day not in self.entry.duties:
                        self.entry.duties[day] = []
                    
                    self.entry.duties[day].append("")
                    self.add_duty_info(day, len(self.entry.duties[day]) - 1)
                else:
                    prefect_da: Prefect_DutyAssigner = self.settings_screen.custom_settings_widgets["Set Duties"]
                    add_button = prefect_da.get(day).title_area.getChildren(QPushButton)[0]
                    
                    prefect_da.__init = True
                    add_button.click()
                    prefect_da.__init = False
            case "prefect-duty-delete":
                day: str = data["day"]
                index: int = data["index"]
                
                if self.settings_screen is None:
                    self.entry.duties[day].pop(index)
                    
                    if not self.entry.duties[day]:
                        self.entry.duties.pop(day)
                    
                    self.duties_info.popWidget(day, index)
                else:
                    prefect_da: Prefect_DutyAssigner = self.settings_screen.custom_settings_widgets["Set Duties"]
                    
                    prefect_da.__init = True
                    prefect_da.duty_widgets[day][index].close_btn.click()
                    prefect_da.__init = False
            case "prefect-duty-update":
                day: str = data["day"]
                index: int = data["index"]
                text: str = data["text"]
                
                if self.settings_screen is None:
                    self.entry.duties[day][index] = text
                    self.duties_info.get(day).inner_widget.get(index).setText(text)
                else:
                    prefect_da: Prefect_DutyAssigner = self.settings_screen.custom_settings_widgets["Set Duties"]
                    duty_entry_widget = prefect_da.duty_widgets[day][index]
                    
                    prefect_da.__init = True
                    orig_edit_state = duty_entry_widget.is_editing
                    duty_entry_widget.is_editing = True
                    duty_entry_widget.input.setText(text)
                    duty_entry_widget.finish_editing()
                    duty_entry_widget.is_editing = orig_edit_state
                    duty_entry_widget.set_text(text)
                    prefect_da.__init = False
    
    def update_duty_info(self, day: str, index: int):
        self.duties_info.get(day).inner_widget.get(index).setText(self.entry.duties[day][index])
    
    def add_duty_info(self, day: str, index: int):
        def f2(pref_da: Prefect_DutyAssigner):
            main_widget = pref_da.get(day)
            pref_da.scroll_to(main_widget, 100)
            
            widget = main_widget.inner_widget.get(index)
            main_widget.inner_widget.scroll_to(widget)
            
            widget.start_editing()
        
        self.duties_info.get(day).inner_widget.addWidget(index, self.get_link(None, self.make_link_func(2, f2)))
        self.update_duty_info(day, index)
    
    def _post_changed_func(self, post_id: ID):
        self.entry.post_id = post_id
        self.set_post_label_text()
        
        if not self.__init:
            self.i_parent.window().saved_state_changed.emit(True)
        
            self.sync.queue_operation(
                self.sync.generate_action_name(self.i_parent.name, "entry", "prefect", "post", "select"),
                self.entry.post_id
            )
        
    def set_class_label_text(self):
        if self.entry.cls is not None:
            self.class_info_label.setText(f"{self.entry.cls.level.name.full()} {self.entry.cls.name}")
    
    def set_post_label_text(self):
        if self.entry.post_id is not None:
            self.post_info_label.setText(SCHOOL.posts[self.entry.post_id])
    
    def get_staff_attendance_data(self):
        timeline_dates = SCHOOL.attendance.prefect_attendance_time_settings.timeline_dates
        
        weeks_data = {}
        prefect_working_days = list(self.entry.duties)
        
        for attendance in self.entry.attendance:
            if BaseDataDisplayWidget.is_entry_countable(attendance, prefect_working_days, timeline_dates):
                curr_index = DAYS_OF_THE_WEEK.index(attendance.period.day)
                
                days = prefect_working_days
                
                if attendance.period.date - curr_index < 1:
                    start_date = 1
                    days = [day for day in days if not (DAYS_OF_THE_WEEK.index(day) < abs(attendance.period.date - curr_index) + 1)]
                else:
                    start_date = attendance.period.date - curr_index
                
                if attendance.period.date - curr_index + 6 > MONTHS_OF_THE_YEAR[attendance.period.month]:
                    end_date = MONTHS_OF_THE_YEAR[attendance.period.month]
                    days = [day for day in days if not (DAYS_OF_THE_WEEK.index(day) > MONTHS_OF_THE_YEAR[attendance.period.month] - (attendance.period.date - curr_index))]
                else:
                    end_date = attendance.period.date - curr_index + 6
                
                if start_date != end_date:
                    name_key = f"{attendance.period.month} {attendance.period.year}\n{positionify(start_date)} to {positionify(end_date)}"
                else:
                    name_key = f"{attendance.period.year}\n{positionify(start_date)} {attendance.period.month}"
                
                if days:
                    if name_key not in weeks_data:
                        weeks_data[name_key] = [0, len(days)]
                    
                    weeks_data[name_key][0] += 1
        
        return weeks_data, {key: amt_attended / total * 100 for key, (amt_attended, total) in weeks_data.items()}
    
    def get_staff_punctuality_data(self):
        attendance_time_settings = SCHOOL.attendance.prefect_attendance_time_settings
        working_days = list(self.entry.duties)
        
        full_y_plot_points = []
        for index, day in enumerate(working_days):
            y_plot_points = [attendance_time_settings.check_in_time.in_minutes() - attendance.period.time.in_minutes() for attendance in self.entry.attendance if BaseDataDisplayWidget.is_entry_countable(attendance, [day], attendance_time_settings.timeline_dates)]
            
            if y_plot_points:
                full_y_plot_points.append([index, day, y_plot_points])
        
        return full_y_plot_points
    
    def new_stats_widgets(self):
        weeks_data, plot_data = self.get_staff_attendance_data()
        
        full_y_plot_points = self.get_staff_punctuality_data()
        
        full_y_plot_points = list(flatten([p for _, _, p in full_y_plot_points]))
        
        if full_y_plot_points:
            score_list = [1 + int(p) / 60 for p in full_y_plot_points]
            
            p_score_factor = sum(score_list) / len(score_list)
            
            r = max(min((1 - (p_score_factor)) * 255, 255), 0)
            g = max(min(p_score_factor * 255, 255), 0)
            b = 10
        else:
            r = g = b = 255
        
        cins = [att.period.time.in_seconds() for att in self.entry.attendance if att.is_check_in]
        avg_cit = Time(0, 0, sum(cins) / len(cins) if cins else 0)
        avg_cit.normalize()
        avg_cit.second = int(avg_cit.second)
        
        couts = [att.period.time.in_seconds() for att in self.entry.attendance if not att.is_check_in]
        avg_cot = Time(0, 0, sum(couts) / len(couts) if couts else 0)
        avg_cot.normalize()
        avg_cot.second = int(avg_cot.second)
        
        attendance_amt_widget = QLabel(
            f"""
            <span>
                <span style='font-size: 20px; font-weight: 500; color: {THEME_MANAGER.process_stylesheet("{disabled}")};'>Total Attendance:  </span>
                <span style='font-size: 15px; font-weight: 900; color: {THEME_MANAGER.process_stylesheet("{text}")};'>
                        {str(sum(amt_attended for amt_attended, _ in weeks_data.values())) if plot_data else "No Data"}
                    </span>
            </span>
            <br>
            <span>
                <span style='font-size: 20px; font-weight: 500; color: {THEME_MANAGER.process_stylesheet("{disabled}")};'>Attendance:  </span>
                <span style='font-size: 15px; font-weight: 900; color: {THEME_MANAGER.process_stylesheet("{text}")};'>
                        {str(int(sum(list(plot_data.values())) / len(plot_data))) + "%" if plot_data else "No Data"}
                    </span>
            </span>
            <br>
            <span>
                <span style='font-size: 20px; font-weight: 500; color: {THEME_MANAGER.process_stylesheet("{disabled}")};'>Punctuality Score:  </span>
                <span style='font-size: 15px; font-weight: 900; color: rgb({r}, {g}, {b});'>
                    {round(p_score_factor, 2) if full_y_plot_points else "No Data"}
                </span>
            </span>
            <br>
            <span>
                <span style='font-size: 20px; font-weight: 500; color: {THEME_MANAGER.process_stylesheet("{disabled}")};'>Avg Check-in Time:  </span>
                <span style='font-size: 15px; font-weight: 900; color: {THEME_MANAGER.process_stylesheet("{text}")};'>
                        {avg_cit.to_str() if cins else "No Data"}
                    </span>
            </span>
            <br>
            <span>
                <span style='font-size: 20px; font-weight: 500; color: {THEME_MANAGER.process_stylesheet("{disabled}")};'>Avg Check-out Time:  </span>
                <span style='font-size: 15px; font-weight: 900; color: {THEME_MANAGER.process_stylesheet("{text}")};'>
                        {avg_cot.to_str() if couts else "No Data"}
                    </span>
            </span>
            <br>
            """)

        return attendance_amt_widget
    
    def new_charts_widgets(self):
        attendance_widget = BarWidget("Monthly Attendance Chart", "Time (Weeks)", "Attendance (%)") ; attendance_widget.bar_canvas.axes.set_ylim(0, 110)
        punctuality_widget = GraphWidget("Monthly Punctuality Graph", "Scan Interval", "Punctuality (Minutes)")

        chart_widget = BaseWidget()
        chart_widget.setContentsMargins(10, 0, 10, 0)
        
        chart_widget.addWidget(attendance_widget)
        chart_widget.addWidget(punctuality_widget)

        staff_list = list(SCHOOL.prefects)

        attendance_widget.clear()
        punctuality_widget.clear()
        
        color = list(get_named_colors_mapping().values())[staff_list.index(self.entry.id) % len(list(get_named_colors_mapping().values()))]
        
        _, plot_data = self.get_staff_attendance_data()
        
        attendance_widget.add_data(f"{self.entry.name.full()} Attendance Data", color, plot_data)
        
        for index, day, y_plot_points in self.get_staff_punctuality_data():
            punctuality_widget.plot(None, y_plot_points, label=day, marker='o', color=list(get_named_colors_mapping().values())[index + 200])

        return chart_widget
    
    def get_post_cb(self):
        widget = BaseWidget(QHBoxLayout)
        
        other_prefect_post_ids = [prefect.post_id for prefect in SCHOOL.prefects.values() if prefect.id != self.entry.id and prefect.post_id is not None]
        
        post_combobox = QComboBox()
        
        for p_id, post in SCHOOL.posts.items():
            if p_id not in other_prefect_post_ids:
                post_combobox.addItem(post, userData=p_id)
        
        post_combobox.addItem("None", userData=None)
        post_combobox.setCurrentIndex(next(i for i in range(post_combobox.count()) if self.entry.post_id == post_combobox.itemData(i)))
        
        self.post_editor.post_cb = post_combobox
        
        edit_posts_button = QPushButton("Edit Prefect Posts")
        edit_posts_button.clicked.connect(lambda: self.post_editor.exec())
        
        if self.entry.post_id is not None:
            post_combobox.setCurrentText(SCHOOL.posts[self.entry.post_id])
        else:
            post_combobox.setCurrentIndex(post_combobox.count() - 1)
        
        post_combobox.currentIndexChanged.connect(lambda i: self._post_changed_func(post_combobox.itemData(i)))
        
        widget.addWidget(post_combobox)
        widget.addStretch()
        widget.addWidget(edit_posts_button)
        
        return widget
    
    def new(self):
        return Prefect(self.id, StaffName("", "", "", ""), None, None, [], None, None, {})
    
    def name_update(self):
        pass

class ClassLevelsSettingEntry(BaseSettingEntry[ClassLevel]):
    def __init__(self, parent: ClassLevelsMainWidget, entry, timetable_editor: SchoolTimetableEditor, sync: SyncManager, stack: QStackedWidget, id: Optional[ID] =  None):
        self.timetable_editor = timetable_editor
        
        super().__init__(
            parent,
            "Class Level",
            None,
            [
                ("Create and edit the classes in this level", (ClassLevel_ClassMaker, (self.timetable_editor,), Qt.AlignmentFlag.AlignCenter)),
                ("Edit occurence of the subjects under this level during the week", (ClassLevel_OccuranceEditor, (self.timetable_editor,), Qt.AlignmentFlag.AlignCenter))
            ],
            entry,
            sync,
            stack,
            id
        )
        
        self.addProperty("class", "ClassLevelSettingsEntry")
        
        self.sub_class_list = KeyedListFlowWidget(3)
        self.subjects_info_list = KeyedListWidget()
        
        self.info_widget.addWidget(LabeledField("Sub Classes", self.sub_class_list))
        self.info_widget.addWidget(LabeledField("Subjects Taught in this Level", self.subjects_info_list))
        
        for cls in self.entry.classes.values():
            self.add_sub_class_info(cls)
        
        for s_id in self.entry.subjects_occurence:
            self.add_subject_info(SCHOOL.subjects[s_id])
    
    def sync_reload(self, action, class_level_id, data):
        super().sync_reload(action, data)
        
        class_level = SCHOOL.class_levels[ID(class_level_id)]
        
        match action:
            case "class-add":
                c_id = CLASS_ID(data["id"])
                c_id.class_level_id = class_level.id
                
                if self.settings_screen is None:
                    cls = Class(c_id, "", class_level, {})
                    
                    SCHOOL.class_levels.add_class(class_level.id, cls)
                    self.timetable_editor.add_timetable_class(cls)
                    
                    self.add_sub_class_info(cls)
                else:
                    c_level_cm: ClassLevel_ClassMaker = self.settings_screen.custom_settings_widgets["Create and edit the classes in this level"]
                    
                    c_level_cm.__init = True
                    c_level_cm.add_option(c_id, is_new=True)
                    c_level_cm.__init = False
            case "class-delete":
                c_id = CLASS_ID(data["id"])
                c_id.class_level_id = class_level.id
                
                if self.settings_screen is None:
                    delete_class(c_id, self.timetable_editor, self)
                    self.sub_class_list.popWidget(c_id)
                else:
                    c_level_cm: ClassLevel_ClassMaker = self.settings_screen.custom_settings_widgets["Create and edit the classes in this level"]
                    
                    c_level_cm.__init = True
                    c_level_cm.main_area.get(cls.id).close_btn.click()
                    c_level_cm.__init = False
            case "class-name-edited":
                text: str = data["text"]
                
                c_id = CLASS_ID(data["class-id"])
                c_id.class_level_id = class_level.id
                
                if self.settings_screen is None:
                    class_level.classes[c_id].name = text
                    class_name_update(c_id, self.timetable_editor)
                    
                    self.sub_class_list.get(c_id).setText(text)
                else:
                    c_level_cm: ClassLevel_ClassMaker = self.settings_screen.custom_settings_widgets["Create and edit the classes in this level"]
                    c_level_cm_widget = c_level_cm.main_area.get(c_id)
                    
                    c_level_cm.__init = True
                    orig_edit_state = c_level_cm_widget.is_editing
                    c_level_cm_widget.is_editing = True
                    c_level_cm_widget.input.setText(text)
                    c_level_cm_widget.finish_editing()
                    c_level_cm_widget.is_editing = orig_edit_state
                    c_level_cm_widget.set_text(text)
                    c_level_cm.__init = False
            case "subject-perDay-edited":
                subject = SCHOOL.subjects[ID(data["subject-id"])]
                
                if self.settings_screen is None:
                    prev = self.entry.subjects_occurence[subject.id].day_max
                    self.entry.subjects_occurence[subject.id].day_max = data["value"]
                    
                    if prev != self.entry.subjects_occurence[subject.id].day_max:
                        self.update_subject_info(subject)
                else:
                    c_level_oe: ClassLevel_OccuranceEditor = self.settings_screen.custom_settings_widgets["Edit occurence of the subjects under this level during the week"]
                    
                    per_day, _ = c_level_oe.number_edits[subject.id]
                    
                    c_level_oe.__init = True
                    per_day.setNumber(data["value"])
                    c_level_oe.__init = False
            case "subject-perWeek-edited":
                subject = SCHOOL.subjects[ID(data["subject-id"])]
                
                if self.settings_screen is None:
                    prev = self.entry.subjects_occurence[subject.id].week_max
                    self.entry.subjects_occurence[subject.id].week_max = data["value"]
                    
                    if prev != self.entry.subjects_occurence[subject.id].week_max:
                        self.update_subject_info(subject)
                else:
                    c_level_oe: ClassLevel_OccuranceEditor = self.settings_screen.custom_settings_widgets["Edit occurence of the subjects under this level during the week"]
                    
                    _, per_week = c_level_oe.number_edits[subject.id]
                    
                    c_level_oe.__init = True
                    per_week.setNumber(data["value"])
                    c_level_oe.__init = False
    
    def update_sub_class_info(self, cls: Class):
        self.sub_class_list.get(cls.id).setText(cls.name)
    
    def update_subject_info(self, subject: Subject | CombinedSubject):
        self.subjects_info_list.get(subject.id).setText(f"{subject.cls_name()} - Max In a Day: {self.entry.subjects_occurence[subject.id].day_max}, Max In a Week: {self.entry.subjects_occurence[subject.id].week_max}")
    
    def add_sub_class_info(self, cls: Class):
        def last_func(lvl_c_maker: ClassLevel_ClassMaker):
            editable_option_widget = lvl_c_maker.main_area.get(cls.id)
            
            lvl_c_maker.main_area.scroll_to(lvl_c_maker.main_area.getWidgetRow(editable_option_widget), 100)
            editable_option_widget.start_editing()
        
        self.sub_class_list.addWidget(cls.id, self.get_link(None, self.make_link_func(0, last_func)), alignment=Qt.AlignmentFlag.AlignCenter)
        self.update_sub_class_info(cls)
    
    def add_subject_info(self, subject: Subject | CombinedSubject):
        def make_new_funcs():
            def name_changed_func():
                self.update_subject_info(subject)
            
            def deleted_func():
                self.subjects_info_list.popWidget(subject.id)
            
            return name_changed_func, deleted_func
        
        name_changed_func, deleted_func = make_new_funcs()
        
        def last_func(lvl_occ_editor: ClassLevel_OccuranceEditor):
            occ_edit_widget = lvl_occ_editor.central_widget.get(subject.id)
            
            lvl_occ_editor.central_widget.scroll_to(occ_edit_widget, 100)
            occ_edit_widget.per_day_edit.edit.setFocus()
        
        self.subjects_info_list.addWidget(subject.id, self.get_link(None, self.make_link_func(1, last_func)))
        self.update_subject_info(subject)
        
        subject_entry_widget: BaseSettingEntry = self.i_parent._window.subjects_widget.widgets[subject.id]
        
        subject_entry_widget.name_changed.connect(name_changed_func)
        subject_entry_widget.deleted.connect(deleted_func)
    
    def new(self):
        return ClassLevel(self.id, ClassLevelName(), {}, {}, SCHOOL.settings.TIMETABLE_weekdays.copy(), SCHOOL.settings.DEFAULT_period_amount, SCHOOL.settings.DEFAULT_break_period)
    
    def delete(self):
        delete_class_level(self.id, self.timetable_editor, self)
        
        return super().delete()
    
    def get_init_text(self):
        return str(self.entry.name), None
    
    def get_repr_text(self):
        return self.entry.name.full()
    
    def simple_name_changed(self, text, _):
        self.entry.name.first = text
        
        self.name_update()

    def name_update(self):
        class_level_name_update(self.id, self.timetable_editor, self)


class SubjectsMainWidget(BaseSettingWidget[Subject | CombinedSubject]):
    def __init__(self, window: QMainWindow, timetable_editor: SchoolTimetableEditor, attendance_manager: AttendanceManager, page_tracker: list[QPushButton | BaseWidget], option_buttons: QPushButton, sync: SyncManager):
        self.timetable_editor = timetable_editor
        self.attendance_manager = attendance_manager
        
        super().__init__(["Subject", "Combined Subject"], window, page_tracker, option_buttons, sync)
    
    def init_saved_variables(self):
        for entry in self.get_global().values():
            b_index = None
            
            if isinstance(entry, Subject):
                b_index = 0
            elif isinstance(entry, CombinedSubject):
                b_index = 1
            
            assert b_index is not None, f"Invalid entry type: {entry.__class__.__name__}"
            
            self.add(entry, button_index=b_index)
    
    def enter_pressed(self, key: int, id: Optional[ID] = None):
        if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            if id is not None:
                entry = self.get_global()[id]
                
                if isinstance(entry, Subject):
                    b_index = 0
                elif isinstance(entry, CombinedSubject):
                    b_index = 1
            else:
                choice_prompt = QMessageBox(self)
                choice_prompt.setWindowTitle("Staff Type")
                choice_prompt.setText("          Which staff do you want to create?          ")
                choice_prompt.setIcon(QMessageBox.Icon.Question)

                choice_prompt.addButton("Cancel", QMessageBox.ButtonRole.RejectRole)
                subject_btn = choice_prompt.addButton("Subject", QMessageBox.ButtonRole.AcceptRole)
                c_subject_btn = choice_prompt.addButton("   Combined Subject   ", QMessageBox.ButtonRole.AcceptRole)

                choice_prompt.exec()
                
                if choice_prompt.clickedButton() == subject_btn:
                    b_index = 0
                elif choice_prompt.clickedButton() == c_subject_btn:
                    b_index = 1
                else:
                    return
            
            self.add(focus=True, index=list(self.widgets).index(id) + 1 if id is not None else None, button_index=b_index)
    
    def get_global(self):
        return SCHOOL.subjects
    
    def get_widget_type(self, button_index):
        widget_type = None
        
        match button_index:
            case 0:
                widget_type = SubjectsSettingEntry
            case 1:
                widget_type = CombinedSubjectsSettingEntry
        
        assert widget_type is not None, f"Invalid button index: {button_index}"
        
        return widget_type, (self.timetable_editor, self.attendance_manager)
    
    def add(self, entry = None, index = None, focus = None, button_index = None, id=None):
        final_entry = super().add(entry, index, focus, button_index, id)
        
        if entry is None or entry.id not in SCHOOL.subjects:
            SCHOOL.subjects.add(final_entry, index)
        
        if isinstance(final_entry, Subject):
            self.attendance_manager.attendance_chart_widget.add_subject(final_entry.id)
            self.attendance_manager.punctuality_graph_widget.add_subject(final_entry.id)
        
        if focus or index is not None:
            self.window().saved_state_changed.emit(True)

class StaffMainWidget(BaseSettingWidget[Teacher | Prefect]):
    class_attendance_signal = pySignal(list)
    ROOT_GENERAL_PROFILE_PATH = "src/images/profile"
    
    def __init__(self, window: QMainWindow, timetable_editor: SchoolTimetableEditor, attendance_manager: AttendanceManager, page_tracker: list[QPushButton | BaseWidget], option_buttons: QPushButton, sync: SyncManager):
        self.timetable_editor = timetable_editor
        self.attendance_manager = attendance_manager
        
        self.post_editor = _Prefect_PostEditor(self, "Edit School Prefect Posts", self.attendance_manager, sync)
        
        super().__init__(["Teacher", "Prefect"], window, page_tracker, option_buttons, sync)
        
        time_settings_widget = BaseWidget(QHBoxLayout)
        
        t_attendance_widget = BaseWidget(QHBoxLayout)
        t_attendance_widget.addWidget(LabeledField("School Attendance", self.get_timing_settings(SCHOOL.attendance.teacher_attendance_time_settings)))
        t_attendance_widget.addWidget(LabeledField("Class Attendance", self.get_timing_settings(SCHOOL.attendance.teacher_class_attendance_time_settings, cin=False, cout=False)))
        
        time_settings_widget.addWidget(LabeledField("Teacher Attendance Time Settings", t_attendance_widget, height_policy=QSizePolicy.Policy.Maximum), stretch=7)
        time_settings_widget.addWidget(LabeledField("Prefect Attendance Time Settings", self.get_timing_settings(SCHOOL.attendance.prefect_attendance_time_settings)), stretch=3)
        
        self.central_widget.insertWidget(0, time_settings_widget)
        
        self.class_attendance_signal.connect(self.route_class_attendance_func)
        
        self.comm_system: BaseCommSystem = self._window.comm_system
        self.comm_system.set_data_point("TC-ATT", self.class_attendance_signal)
    
    def sync_reload(self, action, id, data):
        super().sync_reload(action, id, data)
        
        self.post_editor.__init = True
        
        match action:
            case "post-add":
                self.post_editor.add_post(id)
            case "post-delete":
                self.post_editor.post_entries[id].close_btn.click()
            case "post-update":
                text: str = data["text"]
                
                entry_widget = self.post_editor.post_entries[id]
                
                orig_edit_state = entry_widget.is_editing
                entry_widget.is_editing = True
                entry_widget.input.setText(text)
                entry_widget.finish_editing()
                entry_widget.is_editing = orig_edit_state
                entry_widget.set_text(text)
        
        self.post_editor.__init = False
    
    @staticmethod
    def project_path_identifier():
        return other_p_path[-2].strip() if (other_p_path := next((p.img_path.split("\\") for p in list(SCHOOL.teachers.values()) + list(SCHOOL.prefects.values()) if p.img_path is not None), None)) else str(id(SCHOOL))
    
    @staticmethod
    def root_profile_image_path():
        return Path(f"{StaffMainWidget.ROOT_GENERAL_PROFILE_PATH}/{StaffMainWidget.project_path_identifier()}")
    
    def enter_pressed(self, key: int, id: Optional[ID] = None):
        if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            if id is not None:
                entry = self.get_global()[id]
                
                if isinstance(entry, Teacher):
                    b_index = 0
                elif isinstance(entry, Prefect):
                    b_index = 1
            else:
                choice_prompt = QMessageBox(self)
                choice_prompt.setWindowTitle("Staff Type")
                choice_prompt.setText("Which staff do you want to create?")
                choice_prompt.setIcon(QMessageBox.Icon.Question)

                choice_prompt.addButton("Cancel", QMessageBox.ButtonRole.RejectRole)
                teacher_btn = choice_prompt.addButton("Teacher", QMessageBox.ButtonRole.AcceptRole)
                prefect_btn = choice_prompt.addButton("Prefect", QMessageBox.ButtonRole.AcceptRole)

                choice_prompt.exec()
                
                if choice_prompt.clickedButton() == teacher_btn:
                    b_index = 0
                elif choice_prompt.clickedButton() == prefect_btn:
                    b_index = 1
                else:
                    return
            
            self.add(focus=True, index=list(self.widgets).index(id) + 1 if id is not None else None, button_index=b_index)
    
    def get_global(self):
        return SCHOOL.teachers, SCHOOL.prefects
    
    def get_widget_type(self, button_index):
        widget_type = None
        params = None
        
        match button_index:
            case 0:
                widget_type = TeachersSettingEntry
                params = self.timetable_editor, self.attendance_manager
            case 1:
                widget_type = PrefectsSettingEntry
                params = self.attendance_manager, self.post_editor
        
        assert widget_type is not None and params is not None, f"Invalid button index: {button_index}"
        
        return widget_type, params
    
    def route_class_attendance_func(self, args: tuple[str, str]):
        iud, cls_level_id, cls_id, period_str = args
        
        for t_id, teacher in SCHOOL.teachers.items():
            if iud == teacher.IUD:
                self.widgets[t_id].add_class_attendance(Period.from_time_str(period_str.strip()) if period_str.strip() else Period.from_time_str(time.ctime()), SCHOOL.class_levels[cls_level_id].classes[cls_id])
                break
        
    def add(self, entry = None, index = None, focus = None, button_index = None, id=None):
        final_entry = super().add(entry, index, focus, button_index, id)
        
        if entry is None or (entry.id not in SCHOOL.teachers and entry.id not in SCHOOL.prefects):
            if isinstance(final_entry, Teacher):
                SCHOOL.teachers.add(final_entry, index)
            elif isinstance(final_entry, Prefect):
                SCHOOL.prefects.add(final_entry, index)
            else:
                raise TypeError(f"Invalid staff entry type: {final_entry.__class__.__name__}")
        
        if focus or index is not None:
            self.window().saved_state_changed.emit(True)
    
    def get_timing_settings(self, staff_attendance_time_settings: StaffAttendanceTimeSettings, **kwargs):
        _init = True
        
        cin = kwargs.get("cin", True)
        cout = kwargs.get("cout", True)
        cin_interval = kwargs.get("cin_interval", True)
        cout_interval = kwargs.get("cout_interval", True)
        timeline = kwargs.get("timeline", True)
        
        main_widget = BaseWidget(QHBoxLayout)
        main_widget.setContentsMargins(0, 5, 0, 0)
        
        def _make_ct_changed_func(target_time: Time):
            def func(time: QTime):
                target_time.hour = time.hour()
                target_time.minute = time.minute()
                
                _update_cot_sb_limit()
                _update_cit_sb_limit()
                
                self.window().saved_state_changed.emit(True)
            
            return func
        
        def _update_cit_sb_limit():
            cibim = staff_attendance_time_settings.check_in_border_interval_minutes
            cobim = staff_attendance_time_settings.check_out_border_interval_minutes
            
            interval = cibim + cobim
            
            cit_editor.setMinimumTime(QTime(cibim // 60, cibim % 60))
            cit_editor.setMaximumTime(QTime(staff_attendance_time_settings.check_out_time.hour - interval // 60, staff_attendance_time_settings.check_out_time.minute - interval % 60))
        
        def _update_cot_sb_limit():
            cibim = staff_attendance_time_settings.check_in_border_interval_minutes
            cobim = staff_attendance_time_settings.check_out_border_interval_minutes
            
            interval = cibim + cobim
            
            cot_editor.setMinimumTime(QTime(staff_attendance_time_settings.check_in_time.hour + interval // 60, staff_attendance_time_settings.check_in_time.minute + interval % 60))
            cot_editor.setMaximumTime(QTime(24 - cobim // 60, 24 - cobim % 60))
        
        def cibm_changed_func(value: int):
            staff_attendance_time_settings.check_in_border_interval_minutes = value
            
            _update_cit_sb_limit()
            _update_cot_sb_limit()
            
            self.window().saved_state_changed.emit(True)
        
        def cobm_changed_func(value: int):
            staff_attendance_time_settings.check_out_border_interval_minutes = value
            
            _update_cit_sb_limit()
            _update_cot_sb_limit()
            
            self.window().saved_state_changed.emit(True)
        
        def add_timeline(timeline: Optional[tuple[Period, Period]] = None):
            def remove_func():
                timeline_widget.removeWidget(widget)
                widget.deleteLater()
                
                staff_attendance_time_settings.timeline_dates.remove(timeline_periods)
                
                self.window().saved_state_changed.emit(True)
            
            timeline_periods = timeline
            
            if timeline_periods is None:
                timeline_periods = Period.from_time_str(time.ctime()), Period.from_time_str(time.ctime())
                staff_attendance_time_settings.timeline_dates.append(timeline_periods)
            
            widget = BaseWidget()
            widget.setSpacing(0)
            widget.setContentsMargins(8, 5, 8, 5)
            widget.setProperty("class", "SpecialBG1 BorderRadiused")
            
            cancel_pb = QPushButton("×")
            cancel_pb.setProperty("class", "SettingEntryClose")
            cancel_pb.clicked.connect(remove_func)
            
            central_widget = BaseWidget(QHBoxLayout)
            central_widget.setProperty("class", "NoBG")
            
            central_widget.addWidget(GeneralPeriodEditor(self.window(), timeline_periods[0], max_period=timeline_periods[1]), alignment=Qt.AlignmentFlag.AlignCenter)
            central_widget.addSpacing(15)
            central_widget.addWidget(GeneralPeriodEditor(self.window(), timeline_periods[1], min_period=timeline_periods[0]), alignment=Qt.AlignmentFlag.AlignCenter)
            
            widget.addWidget(cancel_pb, alignment=Qt.AlignmentFlag.AlignRight)
            widget.addWidget(central_widget)
            
            timeline_widget.insertWidget(len(timeline_widget.getChildren()), widget)
            timeline_widget.scroll_to(widget, 100)
            
            if not _init:
                self.window().saved_state_changed.emit(False)

        time_widget = BaseWidget()
        time_widget.setSpacing(10) ; time_widget.setContentsMargins(0, 0, 0, 0)
        
        if cin:
            cit_editor = QTimeEdit(QTime(staff_attendance_time_settings.check_in_time.hour, staff_attendance_time_settings.check_in_time.minute))
            cit_editor.timeChanged.connect(_make_ct_changed_func(staff_attendance_time_settings.check_in_time))
        if cout:
            cot_editor = QTimeEdit(QTime(staff_attendance_time_settings.check_out_time.hour, staff_attendance_time_settings.check_out_time.minute))
            cot_editor.timeChanged.connect(_make_ct_changed_func(staff_attendance_time_settings.check_out_time))
        
        if cin:
            time_widget.addWidget(LabeledWidget("<span style='font-size: 12px;'>C-In Time</span>", cit_editor))
        if cout:
            time_widget.addWidget(LabeledWidget("<span style='font-size: 12px;'>C-Out Time</span>", cot_editor))
        # -------------------------------------------------------------------------------------------------------------------------------------------------
        time_border_widget = BaseWidget()
        time_border_widget.setSpacing(10) ; time_border_widget.setContentsMargins(0, 0, 0, 0)
        
        citsi_sb = QSpinBox()
        citsi_sb.setSuffix("min")
        if cin_interval:
            citsi_sb.setValue(staff_attendance_time_settings.check_in_border_interval_minutes)
            citsi_sb.setRange(0, 60 * 6)
        citsi_sb.valueChanged.connect(cibm_changed_func)
        cotsi_sb = QSpinBox()
        cotsi_sb.setSuffix("min")
        if cout_interval:
            cotsi_sb.setValue(staff_attendance_time_settings.check_out_border_interval_minutes)
            cotsi_sb.setRange(0, 60 * 6)
        cotsi_sb.valueChanged.connect(cobm_changed_func)
        
        if cin_interval:
            time_border_widget.addWidget(LabeledWidget("<span style='font-size: 12px;'>C-In Window</span>", citsi_sb))
        if cout_interval:
            time_border_widget.addWidget(LabeledWidget("<span style='font-size: 12px;'>C-Out Window</span>", cotsi_sb))
        # -------------------------------------------------------------------------------------------------------------------------------------------------
        timeline_editing_widget = BaseWidget()
        timeline_editing_widget.setProperty("class", "SpecialBG2")
        timeline_editing_widget.setContentsMargins(5, 3, 5, 3)
        timeline_editing_widget.setFixedHeight(350)
        
        timeline_widget = BaseScrollWidget()
        timeline_widget.setSpacing(15)
        timeline_widget.setContentsMargins(5, 3, 5, 3)
        timeline_widget.addStretch()
        
        add_timeline_pb = QPushButton("Add Timeline")
        add_timeline_pb.clicked.connect(lambda: add_timeline())
        
        if timeline:
            for timeline_date in staff_attendance_time_settings.timeline_dates:
                add_timeline(timeline_date)
            
        timeline_editing_widget.addWidget(timeline_widget)
        timeline_editing_widget.addWidget(add_timeline_pb, alignment=Qt.AlignmentFlag.AlignRight)
        # -------------------------------------------------------------------------------------------------------------------------------------------------
        main_widget.addStretch()
        if cin or cout:
            main_widget.addWidget(time_widget)
            main_widget.addStretch()
        if cin_interval or cout_interval:
            main_widget.addWidget(time_border_widget)
            main_widget.addStretch()
        if timeline:
            main_widget.addWidget(IconToolBarOption(title=f"Timelines", content=timeline_editing_widget, default_bg=THEME_MANAGER.process_stylesheet("{pressed__bg3}")))
        main_widget.addStretch()
        
        _init = False
        
        return main_widget

class ClassLevelsMainWidget(BaseSettingWidget[ClassLevel]):
    def __init__(self, window: QMainWindow, timetable_editor: SchoolTimetableEditor, page_tracker: list[QPushButton | BaseWidget], option_buttons: QPushButton, sync: SyncManager):
        self.timetable_editor = timetable_editor
        
        super().__init__(["Class Level"], window, page_tracker, option_buttons, sync)
    
    def get_global(self):
        return SCHOOL.class_levels
    
    def get_widget_type(self, _):
        return ClassLevelsSettingEntry, (self.timetable_editor,)
    
    def add(self, entry = None, index = None, focus = None, button_index = None, id=None):
        final_entry = super().add(entry, index, focus, id=id)
        
        if entry is None or entry.id not in SCHOOL.class_levels:
            SCHOOL.class_levels.add(final_entry, index)
            
            self.timetable_editor.add_timetable_level(final_entry)
            
            for cls in final_entry.classes.values():
                self.timetable_editor.add_timetable_class(cls)
        
        if focus or index is not None:
            self.window().saved_state_changed.emit(True)
