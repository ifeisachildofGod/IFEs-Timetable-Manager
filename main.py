import platform
import subprocess

import threading
from communication import BaseCommSystem, CommDevices, CommSetupDialog
from utils import *
from imports import *
from widgets import *
from widgets.settings import SubjectsMainWidget, StaffMainWidget, ClassLevelsMainWidget

from AttendanceApp import AttendanceManager

from pathlib import Path



TITLE = "IFEs Timetable and Attendance Software Systems"
VERSION = "0.1.0"

SAVE_FILE = Path(__file__).with_name("example_state.json")
API_URL = "https://ifes-timetable-manager-sync-server.onrender.com/"
API_KEY = "demo-key-change-me"

def load_state() -> SyncState:
    if not SAVE_FILE.exists():
        return SyncState()
    return SyncState.from_dict(json.loads(SAVE_FILE.read_text(encoding="utf-8")))

class CmdListener(QObject):
    command_recieved = pySignal(str)
    listener_killed = pySignal()
    
    def start(self):
        def loop():
            print()
            print(f"{TITLE} v{VERSION} [{platform.platform()}]")
            print('Type "help" for further information')
            
            while True:
                try:
                    cmd = input(">> ")
                    self.command_recieved.emit(cmd)
                except (EOFError, OSError):
                    self.listener_killed.emit()
                    break
            
            print("TASS 1.0.0 says Goodbye")
        
        threading.Thread(target=loop, daemon=True).start()

class Window(QMainWindow):
    saved_state_changed = pySignal(bool)
    crashed_signal = pySignal(Exception)
    
    def __init__(self, arguments: list[str], cmd_listener: Optional[CmdListener] = None):
        super().__init__()
        
        self.__init = True
        
        if cmd_listener:
            cmd_listener.command_recieved.connect(self.handle_cmd)
            cmd_listener.listener_killed.connect(self.close)
        
        self.crashed_signal.connect(lambda e: QMessageBox.critical(None, e.__class__.__name__, str(e)))
        
        def ssc_func(state: bool):
            if state:
                if SCHOOL.settings.auto_save:
                    self.file.save()
                else:
                    self.unsaved_callback()
            else:
                self.saved_callback()
        
        self.saved_state_changed.connect(ssc_func)
        
        self.flag_mapping = {
            "-ft": self._set_file_type,
            "-ftype": self._set_file_type,
            
            "--arg--": self._file_init
        }
        
        self._open_file_type = None
        self._default_file_path = None
        self.arguments = arguments
        
        self.volatile_paths = []
        
        i = 0
        for arg in self.arguments:
            arg = arg.strip()
            
            if "=" in arg:
                n, v = arg.split("=")
                
                self.flag_mapping[n](v)
            elif arg.startswith("--") and not arg.endswith("--"):
                self.flag_mapping[arg[2:]]()
            else:
                self.flag_mapping["--arg--"](i, arg)
                
                i += 1
        
        # Setting resize geometry
        self.setGeometry(100, 100, 1000, 700)
        
        # Create menu bar
        menu_bar = self.create_menu_bar()
        
        # Get saved data
        self._init_save_data()

        def is_valid_image(path: str) -> bool:
            file_info = QFileInfo(path)

            if not file_info.exists() or not file_info.isFile():
                return False

            image = QImage(path)

            return not image.isNull()
        
        _staff_image_error_texts = [(staff, f"the {"teacher" if isinstance(staff, Teacher) else "prefect"} {staff.name.full()}") for staff in list(SCHOOL.prefects.values()) + list(SCHOOL.teachers.values()) if staff.img_path is not None and not is_valid_image(staff.img_path)]
        _staff_img_error_text = ":\n   " + "\n   ".join([v for _, v in _staff_image_error_texts]) + "\n" if len(_staff_image_error_texts) > 1 else (f" {_staff_image_error_texts[0][1]}" if len(_staff_image_error_texts) == 1 else "")
        if _staff_image_error_texts:
            QMessageBox.warning(
                self,
                "FileInitializationError",
                f"The profile {"image" if len(_staff_image_error_texts) == 1 else "images"} of{_staff_img_error_text} {"is" if len(_staff_image_error_texts) == 1 else "are"} missing or corrupted\n"
                f"\n"
                f"{"This" if len(_staff_image_error_texts) == 1 else "These"} profile image {"path" if len(_staff_image_error_texts) == 1 else "paths"} will be nullified"
            )
            
            for staff, _ in _staff_image_error_texts:
                staff.img_path = None
            
            self.saved_state_changed.emit(True)
        
        # Misc
        self.display_index = -1
        self.prev_display_index = 0
        
        self.go_focus_index = 0
        
        # Connection
        self.comm_system = BaseCommSystem(self, CommDevices([], [], []), self.connection_error_func)
        self.connection_screen = CommSetupDialog(self, self.comm_system)
        
        # Make settings widgets
        subjects_btn = QPushButton("Subjects")
        staff_btn = QPushButton("Staff")
        class_levels_btn = QPushButton("Class Levels")
        attendance_btn = QPushButton("Attendance")
        timetable_btn = QPushButton("Timetable")
        
        self.page_tracker = [subjects_btn]
        
        self.attendance_manager = AttendanceManager(self, attendance_btn, self.sync)
        self.timetable_widget = SchoolTimetableEditor(self, timetable_btn, self.sync)
        
        self.subjects_widget = SubjectsMainWidget(self, self.timetable_widget, self.attendance_manager, self.page_tracker, subjects_btn, self.sync)
        self.staff_widget = StaffMainWidget(self, self.timetable_widget, self.attendance_manager, self.page_tracker, staff_btn, self.sync)
        self.classes_widget = ClassLevelsMainWidget(self, self.timetable_widget, self.page_tracker, class_levels_btn, self.sync)
        
        self.timetable_widget._init_after()
        
        self.attendance_manager.search_state_changed.connect(lambda v: self.title_bar.search_bar.setDisabled(not v))
        self.attendance_manager.search_state_changed.connect(lambda v: self.title_bar.search_bar.setPrompt(f"Search {v}") if v else self.title_bar.search_bar.setPrompt(None))
        
        # Title bar widget
        self.title_bar = MainTitleBar(menu_bar, self._get_search_scope, self._goto_search, self.go_back, self.go_forward)
        
        # Create viewing container
        viewing_container = BaseWidget(QHBoxLayout)
        viewing_container.setContentsMargins(0, 10, 5, 5)
        
        # Create sidebar
        main_sidebar_widget = BaseWidget(QHBoxLayout)
        main_sidebar_widget.setProperty("class", "Sidebar")
        
        sub_sidebar_widget = BaseWidget()
        sub_sidebar_widget.setFixedWidth(200)
        sub_sidebar_widget.setProperty("class", "SubSidebar")
        
        sub_sidebar_widget.setSpacing(0)
        sub_sidebar_widget.setContentsMargins(0, 0, 0, 0)
        
        # Create stacked widget for content
        self.status_bar = StatusBar()
        self.stack = QStackedWidget()
        
        def reset(name: str):
            self.title_bar.search_bar.setDisabled(False)
            self.title_bar.search_bar.setPrompt(f"Search {name}")
        
        def on_att_widget_func(name):
            reset(name)
            
            if self.attendance_manager.current_tab and (func := self.attendance_manager.tab_src_changed_func_mapping[self.attendance_manager.current_tab]):
                try:
                    func(self.attendance_manager.tab_name_index_mapping[self.attendance_manager.current_tab], True)
                except TypeError:
                    func(self.attendance_manager.tab_name_index_mapping[self.attendance_manager.current_tab])
        
        def on_ttbl_widget_func(_):
            self.title_bar.search_bar.setDisabled(True)
            self.title_bar.search_bar.setPrompt(None)
        
        # Add widgets to stack
        self.is_option_sidebar_focused = True
        self.option_buttons: list[tuple[QPushButton, tuple[BaseSettingWidget | SchoolTimetableEditor | AttendanceManager, Callable]]] = [
            (subjects_btn, (self.subjects_widget, reset)),
            (staff_btn, (self.staff_widget, reset)),
            (class_levels_btn, (self.classes_widget, reset)),
            None,
            (attendance_btn, (self.attendance_manager, on_att_widget_func)),
            (timetable_btn, (self.timetable_widget, on_ttbl_widget_func))
        ]
        
        # Connect buttons
        for index, op_info in enumerate(self.option_buttons):
            if op_info is not None:
                button, widget_info = op_info
                
                if isinstance(widget_info, tuple):
                    widget, custom_func = widget_info
                else:
                    widget = widget_info
                    custom_func = None
                
                func = self.make_option_button_func(button.text(), index, custom_func)
                
                button.setCheckable(True)
                button.clicked.connect(func)
                button.setCursor(Qt.CursorShape.PointingHandCursor)
                
                if index == 0:
                    QTimer.singleShot(100, func)
                
                self.stack.addWidget(widget)
                sub_sidebar_widget.addWidget(button)
            else:
                sub_sidebar_widget.addStretch()
        
        self.option_name_mapping = {v[0].text().lower(): v[1][0] for v in self.option_buttons if v}
        
        # Add sub sidebar widgets to main sidebar layout
        main_sidebar_widget.addWidget(sub_sidebar_widget)
        # main_sidebar_widget.addWidget(self.toggle_sidebar_button)
        
        # Add widgets to main layout
        stack_background_container = BaseWidget()
        
        stack_background_container.addWidget(self.stack)
        stack_background_container.addWidget(self.status_bar)
        
        viewing_container.addWidget(main_sidebar_widget)
        viewing_container.addWidget(stack_background_container)
        
        self.go_back_action.setDisabled(True)
        self.title_bar.go_back_button.setDisabled(True)
        self.title_bar.go_back_svg.set_all_colors(THEME_MANAGER.process_stylesheet("{disabled__text}"))
        
        self.go_forward_action.setDisabled(True)
        self.title_bar.go_forward_button.setDisabled(True)
        self.title_bar.go_forward_svg.set_all_colors(THEME_MANAGER.process_stylesheet("{disabled__text}"))
        
        self.auto_save_action.setChecked(SCHOOL.settings.auto_save)
        
        # Create viewing widget
        central_widget = BaseWidget()
        central_widget.setContentsMargins(0, 0, 5, 5)
        
        central_widget.addWidget(self.title_bar)
        central_widget.addWidget(viewing_container)
        
        self.setCentralWidget(central_widget)
        
        self.CMD_ACTIONS = self._get_cmd_actions()
        
        self.page_tracker[0].click()  # Start with the first page selected
        
        status_list = [Status.MESSAGE, Status.WARN, Status.ERROR]
        
        def sync_status_changed_func(msg: str, status_index: int):
            self.status_bar.removeLinient("SyncStatusChanged")
            self.status_bar.addMessage(status_list[status_index], "SyncStatusChanged", msg)
        
        self.sync.sync_status_changed.connect(sync_status_changed_func)
        
        shortcut1 = QShortcut(QKeySequence("a"), self)
        shortcut1.setContext(Qt.ShortcutContext.ApplicationShortcut)
        shortcut1.activated.connect(lambda: self.staff_widget.class_attendance_signal.emit(["6999BDB2", "11132021232", "1213039292", "Mon Dec 14 08:19:00 2026"]))
        
        shortcut2 = QShortcut(QKeySequence("b"), self)
        shortcut2.setContext(Qt.ShortcutContext.ApplicationShortcut)
        shortcut2.activated.connect(lambda: self.staff_widget.class_attendance_signal.emit(["6999BDB2", "11132021232", "1213039292", "Mon Dec 14 08:40:00 2026"]))
        
        shortcut3 = QShortcut(QKeySequence("d"), self)
        shortcut3.setContext(Qt.ShortcutContext.ApplicationShortcut)
        shortcut3.activated.connect(lambda: self.staff_widget.class_attendance_signal.emit(["6999BDB2", "11132021232", "1213039292", "Mon Dec 14 09:25:00 2026"]))
        
        self.__init = False
    
    def _sync_reload(self, changes: list[dict]):
        for change in changes:
            action = change["action"]
            record_id = change["record_id"]
            data = change.get("data")
            
            action_cls, action_sub_cls, *remainder = action.split("-")
            
            main_widget = self.option_name_mapping[action_cls.lower()]
            
            if isinstance(main_widget, BaseSettingWidget):
                if action_sub_cls == "main":
                    main_widget.sync_reload("-".join(remainder), record_id, data)
                elif action_sub_cls == "entry":
                    main_widget.widgets[ID(record_id)].sync_reload("-".join(remainder), record_id, data)
            elif isinstance(main_widget, AttendanceManager):
                main_widget.sync_reload("-".join(remainder), data)
    
    def _file_init(self, index: int, arg: str):
        if index == 0:
            self.export_editor = ExportsEditorDialogWidget(self)
            self.file = FileManager(self, self.export_editor, None, f"{FT_MAPPING[TABLE_EXTENSION_TYPE]};;{FT_MAPPING[TEMPLATE_EXTENSION_TYPE]}")
        elif index == 1:
            self.file.path = arg
    
    def _set_file_type(self, arg: str):
        self._open_file_type = arg
    
    def _get_cmd_actions(self):
        def restart():
            self.close()
            
            print()
            
            if getattr(sys, "frozen", False):
                subprocess.run(f'"{sys.executable}" {" ".join(self.arguments)}', shell=True)
            else:
                subprocess.run(f'"{sys.executable}" {" ".join(self.arguments)}', shell=True)
        
        cmd_actions = {
            "new": self.file.new,
            "open": self.file.open,
            "save": self.file.save,
            "save_as": self.file.save_as,
            "quit": self.close,
            "restart": restart,
            
            "help": lambda: print("Not Implemented")
        }
        
        cmd_actions.update(cmd_actions)
        
        return cmd_actions
    
    def _goto_search(self, sw: BaseSettingEntry):
        current_display_index = self.stack.currentIndex()
        
        if current_display_index == 3:
            if self.attendance_manager.search_state:
                widget = self.attendance_manager.get(self.attendance_manager.current_tab)
                widget.search_goto(sw)
        else:
            current_display_widget = self.stack.currentWidget()
            
            if isinstance(current_display_widget, BaseSettingWidget):
                current_display_widget.scroll_widget.scroll_to(sw, 100)
    
    def _get_search_scope(self):
        current_display_index = self.stack.currentIndex()
        
        if current_display_index == 3:
            if self.attendance_manager.search_state:
                widget = self.attendance_manager.stack.currentWidget()
                return widget.search_get_scope()
        else:
            staff = SCHOOL.teachers.copy() ; staff.update(SCHOOL.prefects)
            
            display_data = SCHOOL.subjects, staff, SCHOOL.class_levels
            
            current_display_widget = self.stack.currentWidget()
            
            if isinstance(current_display_widget, BaseSettingWidget):
                return (
                    sorted(
                        [
                            (sw, "".join(display_data[current_display_index][sw_id].name.full()), (display_data[current_display_index][sw_id].name.short() if display_data[current_display_index][sw_id].name.full() != display_data[current_display_index][sw_id].name.short() else None, sw_id, None), [])
                            for sw_id, sw in
                            current_display_widget.widgets.items()
                        ],
                        key=lambda params: params[1]
                        )
                    )
    
    def _init_save_data(self):
        self.saved = True
        
        if self.file.path is not None:
            load_value = self.load()
            
            if load_value is not None:
                LOADED_SCHOOL.__dict__.update(load_value.__dict__)
                
                SCHOOL.set(LOADED_SCHOOL)
                self.saved_callback()
        else:
            self.setWindowTitle(TITLE)
        
        THEME_MANAGER.apply_theme(SCHOOL.settings.THEME)
        
        self.export_editor._init(self.file)
        self.file.set_callbacks(self.save_callback, self.open_callback, self.export_editor.export_callback)
        
        self.sync = SyncManager(
            state=SCHOOL.sync_state,
            base_url=API_URL,
            api_key=API_KEY,
            refresh_callback=self._sync_reload,
            parent=self,
        )
    
    def _parse_string_arg(self, arg: str):
        # index = arg.find(":")
        # a_type, a_value = arg[:index], arg[index + 1:]
        
        # def str_func(v: str):
        #     assert v.startswith('"') and v.endswith('"')
        #     return v.removeprefix('"').removesuffix('"')
        
        # def list_func(v: str):
        #     assert v.startswith('[') and v.endswith(']')
        #     return v.removeprefix('[').removesuffix(']').split()
        
        # {
        #     "str": str_func,
        #     "list": list_func,
        # }
        
        return arg
    
    def connection_error_func(self, e: Exception, conn_error: bool = True):
        if conn_error:
            response = QMessageBox.warning(None, type(e).__name__, str(e) + "\n\nOpen Connection Dialog?", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        else:
            response = QMessageBox.warning(None, type(e).__name__, str(e))
        traceback.print_exception(e)
        if not self.connection_screen.isActiveWindow() and response == QMessageBox.StandardButton.Yes:
            self.connection_screen.exec()
    
    def add_page_trace(self, button: BaseWidget | QPushButton):
        if self.is_option_sidebar_focused and (not self.page_tracker or self.page_tracker[-1] != button):
            self.go_focus_index += 1
            
            self.page_tracker[self.go_focus_index:] = []
            
            self.go_back_action.setDisabled(False)
            self.title_bar.go_back_button.setDisabled(False)
            self.title_bar.go_back_svg.set_all_colors(THEME_MANAGER.process_stylesheet("{text}"))
            
            self.go_forward_action.setDisabled(True)
            self.title_bar.go_forward_button.setDisabled(True)
            self.title_bar.go_forward_svg.set_all_colors(THEME_MANAGER.process_stylesheet("{disabled__text}"))
            
            self.page_tracker.append(button)
    
    def handle_cmd(self, cmd: str):
        if cmd.strip():
            key, *values = cmd.split()
            
            args = [self._parse_string_arg(arg) for arg in values]
            
            if (
                (func := self.CMD_ACTIONS.get(key, None)) is not None or
                (func := next((v for k, v in self.CMD_ACTIONS.items() if isinstance(k, tuple) and key in k), None)) is not None
            ):
                func(*args)
    
    def silent_save(self, school: School):
        if self.file.path is not None:
            self.__init = True
            self.save_callback(self.file.path, school=school)
            self.__init = False
    
    def load(self):
        try:
            assert self.file.path
            
            if self._open_file_type == ALL_EXTENSION_TYPE:
                self._open_file_type = None
            
            if self._open_file_type is None:
                try:
                    with open(self.file.path, "r") as file:
                        data = SCHOOL.from_template(file.read())
                
                    self._open_file_type = TEMPLATE_EXTENSION_TYPE
                except UnicodeDecodeError:
                    with open(self.file.path, "rb") as file:
                        data: School = pickle.load(file)
                    
                    self._open_file_type = TABLE_EXTENSION_TYPE
            else:
                if self._open_file_type == TABLE_EXTENSION_TYPE:
                    with open(self.file.path, "rb") as file:
                        data: School = pickle.load(file)
                elif self._open_file_type == TEMPLATE_EXTENSION_TYPE:
                    with open(self.file.path, "r") as file:
                        data = SCHOOL.from_template(file.read())
                else:
                    raise TypeError(f"Unsupported file type: '{self._open_file_type}'")
            
            return data
        except Exception as e:
            QMessageBox.critical(None, e.__class__.__name__, str(e))
            traceback.print_exc()
            
            self.saved = True
            QTimer.singleShot(500, lambda: self.close())
    
    def unsaved_callback(self):
        self.saved = False
        
        if self.file.path is not None:
            self.setWindowTitle(f"{TITLE} - {os.path.abspath(self.file.path)} *Unsaved")
        else:
            self.setWindowTitle(TITLE)
    
    def saved_callback(self):
        self.saved = True
        self.setWindowTitle(f"{TITLE} - {os.path.abspath(self.file.path)}")
        
        for path in self.volatile_paths:
            os.remove(path)
    
    def open_callback(self, path: Optional[str] = None, file_type: Optional[str] = None):
        arguments = []
        
        if path is not None or file_type is not None:
            arguments = [f'-ft={REV_FT_MAPPING[file_type]}', path]
        elif path is not None:
            arguments = [path]
        
        if getattr(sys, "frozen", False):
            subprocess.Popen([sys.executable] + arguments)
        else:
            subprocess.Popen([sys.executable, __file__] + arguments)
    
    def save_callback(self, path: str, file_type: Optional[str] = None, school: Optional[School] = None):
        self.file.path = path
        
        if school is None:
            school = SCHOOL
        
        self._open_file_type = REV_FT_MAPPING[file_type] if file_type is not None else self._open_file_type
        
        if self._open_file_type == TABLE_EXTENSION_TYPE:
            with open(self.file.path, "wb") as file:
                pickle.dump(school, file)
        elif self._open_file_type == TEMPLATE_EXTENSION_TYPE:
            with open(self.file.path, "w", encoding="utf-8") as file:
                file.write(school.template())
        else:
            raise TypeError(f"Unsupported file type: '{self._open_file_type}'")
        
        if not self.__init:
            self.saved_state_changed.emit(False)
    
    def undo(self):
        undo_func = self.focusWidget().__dict__.get("undo")
        if undo_func is not None:
            undo_func()
    
    def redo(self):
        redo_func = self.focusWidget().__dict__.get("redo")
        if redo_func is not None:
            redo_func()
    
    def go_back(self):
        if self.go_focus_index > 0:
            self.go_focus_index -= 1
            
            self.go_forward_action.setDisabled(False)
            self.title_bar.go_forward_button.setDisabled(False)
            self.title_bar.go_forward_svg.set_all_colors(THEME_MANAGER.process_stylesheet("{text}"))
            
            self.is_option_sidebar_focused = False
            self.page_tracker[self.go_focus_index].click()
            self.is_option_sidebar_focused = True
        
        if self.go_focus_index == 0:
            self.go_back_action.setDisabled(True)
            self.title_bar.go_back_button.setDisabled(True)
            self.title_bar.go_back_svg.set_all_colors(THEME_MANAGER.process_stylesheet("{disabled__text}"))
    
    def go_forward(self):
        if self.go_focus_index < len(self.page_tracker) - 1:
            self.go_focus_index += 1
            
            self.go_back_action.setDisabled(False)
            self.title_bar.go_back_button.setDisabled(False)
            self.title_bar.go_back_svg.set_all_colors(THEME_MANAGER.process_stylesheet("{text}"))
            
            self.is_option_sidebar_focused = False
            self.page_tracker[self.go_focus_index].click()
            self.is_option_sidebar_focused = True
        
        if self.go_focus_index == len(self.page_tracker) - 1:
            self.go_forward_action.setDisabled(True)
            self.title_bar.go_forward_button.setDisabled(True)
            self.title_bar.go_forward_svg.set_all_colors(THEME_MANAGER.process_stylesheet("{disabled__text}"))
    
    def create_menu_bar(self):
        menubar = QMenuBar()
        
        coming_soon = lambda: QMessageBox.information(self, "Coming Soon", "This feature has not been implemented yet")
        
        # File Menu
        file_menu = menubar.addMenu("File")
        edit_menu = menubar.addMenu("Edit")
        connection_menu = menubar.addMenu("Connection")
        go_menu = menubar.addMenu("Go")
        palette_menu = menubar.addMenu("Palette")
        help_menu = menubar.addMenu("Help")
        
        # Add all actions
        def auto_save_clicked(state):
            SCHOOL.settings.auto_save = state
            
            self.file.save()
        
        self.auto_save_action = QAction("Auto Save", self)
        self.auto_save_action.setCheckable(True)
        self.auto_save_action.triggered.connect(auto_save_clicked)
        
        file_menu.addAction("New", "Ctrl+N", self.file.new)
        file_menu.addSeparator()
        file_menu.addAction("Open", "Ctrl+O", self.file.open)
        file_menu.addSeparator()
        file_menu.addAction("Save", "Ctrl+S", self.file.save)
        file_menu.addAction("Save As", "Ctrl+Shift+S", self.file.save_as)
        file_menu.addAction(self.auto_save_action)
        file_menu.addSeparator()
        file_menu.addAction("Export", lambda: self.export_editor.exec())
        file_menu.addSeparator()
        file_menu.addAction("Close", self.close)
        
        # Add Edit Actions
        edit_menu.addAction("Redo", "Ctrl+Y", self.redo)
        edit_menu.addAction("Undo", "Ctrl+Z", self.undo)
        edit_menu.addSeparator()
        edit_menu.addAction("Cut", "Ctrl+X", coming_soon)
        edit_menu.addAction("Copy", "Ctrl+C", coming_soon)
        edit_menu.addAction("Paste", "Ctrl+V", coming_soon)
        edit_menu.addSeparator()
        edit_menu.addAction("Find", "Ctrl+F", coming_soon)
        
        def sync_state_changed(state: bool):
            if SCHOOL.settings.sync_enabled != state:
                SCHOOL.settings.sync_enabled = state
                
                if state:
                    self.sync.start()
                else:
                    self.sync.stop()
        
        sync_action = QAction("Enable General Sync", self)
        sync_action.setCheckable(True)
        
        if SCHOOL.settings.sync_enabled:
            sync_action.setChecked(True)
            self.sync.start()
        
        sync_action.triggered.connect(sync_state_changed)
        
        connection_menu.addAction("Attendance Device", "Ctrl+Shift+A", lambda: self.connection_screen.exec())
        connection_menu.addAction(sync_action)
        
        self.go_back_action = go_menu.addAction("Back", self.go_back)
        self.go_forward_action = go_menu.addAction("Forward", self.go_forward)
        
        palette_action_group = QActionGroup(self)
        palette_action_group.setExclusive(True)
        
        palette_dict: dict[str, QMenu] = {}
        for name in THEME_MANAGER.themes:
            main_color, accent_color = name.split("-")
            
            if main_color not in palette_dict:
                palette_dict[main_color] = palette_menu.addMenu(main_color.title())
            
            accent_action = QAction(accent_color.title(), self)
            accent_action.setCheckable(True)
            if name == SCHOOL.settings.THEME:
                accent_action.setChecked(True)
            
            accent_action.triggered.connect(self.make_palette_action_func(main_color, accent_color))
            
            palette_action_group.addAction(accent_action)
            palette_dict[main_color].addAction(accent_action)
        
        help_menu.addAction("Welcome", coming_soon)
        help_menu.addSeparator()
        help_menu.addAction("Documentation", coming_soon)
        help_menu.addAction("View License", coming_soon)
        help_menu.addSeparator()
        help_menu.addAction("Check Updates", coming_soon)
        help_menu.addSeparator()
        help_menu.addAction("About", coming_soon)
        help_menu.addAction("What Next", coming_soon)
        
        return menubar
    
    def keyPressEvent(self, a0):
        if a0.key() == 16777220: # type: ignore
            focus_widget = self.focusWidget()
            
            if isinstance(focus_widget, QPushButton):
                focus_widget.click()
        
        return super().keyPressEvent(a0)
    
    def closeEvent(self, a0):
        if not self.saved:
            reply = QMessageBox.question(self, "Save", "Save before quitting?", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No | QMessageBox.StandardButton.Cancel)
            
            if reply == QMessageBox.StandardButton.Yes:
                self.file.save()
            elif reply == QMessageBox.StandardButton.Cancel:
                a0.ignore()
                return
            elif self.file.path is None:
                root_path = self.staff_widget.root_profile_image_path()
                
                for path in root_path.glob("*"):
                    os.remove(path)
                
                if os.path.exists(root_path):
                    os.rmdir(root_path)
    
    def make_option_button_func(self, name: str, index: int, custom_func: Optional[Callable[[str], None]]):
        def func():
            for i, op_info in enumerate(self.option_buttons):
                if op_info is not None:
                    btn, (central_widget, _) = op_info
                    
                    btn.setChecked(i == index)

                    if i == index and isinstance(central_widget, BaseSettingWidget):
                        for widget in central_widget.widgets.values():
                            if widget.settings_screen:
                                widget.settings_screen.go_back()

                                break
            
            if self.display_index != index:
                if self.display_index != -1:
                    self.add_page_trace(self.option_buttons[index][0])
                
                custom_func(name)
                widget_info = self.option_buttons[index][1]
                
                if isinstance(widget_info, tuple):
                    widget, _ = widget_info
                else:
                    widget = widget_info
                
                self.stack.setCurrentWidget(widget)
                widget.setFocus()
                
                self.display_index = index
        
        return func
    
    def make_palette_action_func(self, main_color: str, accent_color: str):
        def palette_action_func():
            SCHOOL.settings.THEME = f"{main_color}-{accent_color}"
            
            THEME_MANAGER.apply_theme(SCHOOL.settings.THEME)
            self.attendance_manager.THEME_MANAGER.apply_theme(SCHOOL.settings.THEME)
            self.attendance_manager.connection_screen.THEME_MANAGER.apply_theme(SCHOOL.settings.THEME)
            
            for lvl_id, level_widgets in self.timetable_widget.timetable_widgets.items():
                for cls_id, cls_ttbl in level_widgets.items():
                    for col, periods in enumerate(SCHOOL.class_levels[lvl_id].classes[cls_id].timetable.table.values()):
                        row = next(r for r, s in enumerate(periods) if s.id == BreakPeriod.id)
                        
                        break_item = cls_ttbl.item(row, col)
                        break_item.set_color()
        
        return palette_action_func


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setWindowIcon(QIcon(resource_path("src/images/logo/logo.png")))
    
    THEME_MANAGER.set_application(app)
    
    listener = CmdListener()
    window = Window(app.arguments(), listener)
    window.showMaximized()
    
    listener.start()
    
    sys.exit(app.exec())
    
