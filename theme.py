

from imports import *


PALETTES = {
    "general-palette": {
        "sl_selected": "#1ba53b",
        "sl_unselected": "#ce1919",
        
        "light_text": "#ffffff",
        "dark_text": "#000000",
        "dark_text2": "#404040",
        
        "subject_bg": "#026fb8",
        "combinedsubject_bg": "#530173",
        "teacher_bg": "#0248B0",
        "prefect_bg": "#050088",
        "classlevel_bg": "#ffffff",
        "timetable_bg": "#006FAA"
    },

    "main-palette":{
        "dark": {
            "bg1": "#1e1e1e",
            "bg2": "#2a2a2a",
            "bg3": "#222222",
            "bg4": "#2E2E2E",
            "bg5": "#313131",
            "mute-bg": "#404040",
            "border1": "#505050",
            "bg6_border2": "#808080",
            "text": "#f0f0f0",
            "secondary": "#3a3a3a",
            "scrollbar": "#505050",
            "tooltip_bg": "#303030",
            "tooltip_text": "#e0e0e0",
            "disabled": "#7f7f7f",
            
            "maximum": "#000000",
            "minimum": "#ffffff",
            
            "e-border": "#292929",
        },
        
        "light":{
            "bg1": "#e1e1e1",
            "bg2": "#d5d5d5",
            "bg3": "#b4b4b4",
            "bg4": "#d3d3d3",
            "bg5": "#cfcfcf",
            "mute-bg": "#bfbfbf",
            "border1": "#afafaf",
            "bg6_border2": "#7e7e7e",
            "text": "#0f0f0f",
            "secondary": "#c5c5c5",
            "scrollbar": "#afafaf",
            "tooltip_bg": "#fefefe",
            "tooltip_text": "#cfcfcf",
            "disabled": "#888888",
            
            "maximum": "#ffffff",
            "minimum": "#000000",
            
            "e-border": "#d6d6d6",
        },
        
        "red": {
            "bg1": "#1e0000",
            "bg2": "#2a0000",
            "bg3": "#4b0000",
            "bg4": "#2c0000",
            "bg5": "#350000",
            "mute-bg": "#150000",
            "border1": "#505050",
            "bg6_border2": "#612121",
            "text": "#f0f0f0",
            "secondary": "#7e0000",
            "scrollbar": "#505050",
            "tooltip_bg": "#303030",
            "tooltip_text": "#e0e0e0",
            "disabled": "#7f7f7f",
            
            "maximum": "#ff0000",
            "minimum": "#ffffff",
            
            "e-border": "#d60000",
        },
        
        "green": {
            "bg1": "#001e00",
            "bg2": "#002a00",
            "bg3": "#004b00",
            "bg4": "#002c00",
            "bg5": "#004200",
            "mute-bg": "#001500",
            "border1": "#505050",
            "bg6_border2": "#236121",
            "text": "#f0f0f0",
            "secondary": "#00660e",
            "scrollbar": "#505050",
            "tooltip_bg": "#303030",
            "tooltip_text": "#e0e0e0",
            "disabled": "#7f7f7f",
            
            "maximum": "#00ff00",
            "minimum": "#ffffff",
            
            "e-border": "#00d600",
        },
        
        "darkblue": {
            "bg1": "#11001e",
            "bg2": "#11002a",
            "bg3": "#11004b",
            "bg4": "#11002c",
            "bg5": "#110031",
            "mute-bg": "#0a001f",
            "border1": "#505050",
            "bg6_border2": "#252161",
            "text": "#f0f0f0",
            "secondary": "#020066",
            "scrollbar": "#505050",
            "tooltip_bg": "#303030",
            "tooltip_text": "#e0e0e0",
            "disabled": "#7f7f7f",
            
            "maximum": "#110033",
            "minimum": "#ffffff",
            
            "e-border": "#110029",
        }
    },

    "accent-palette": {
        "blue": {
            "primary_text": "#ffffff",
            "primary_hover": "#5db5fd",
            "fg1": "#1171f7",
            "fg2": "#1a9cff",
            "fg3": "#6eb4e9",
            "fg4": "#1f7cff",
            "fg5": "#00589b",
            "highlight": "#a3d6ff",
        },

        "green": {
            "primary_text": "#f0f0f0",
            "primary_hover": "#17bb11",
            "fg1": "#0e9c15",
            "fg2": "#20b812",
            "fg3": "#5CD451",
            "fg4": "#25b917",
            "fg5": "#137c16",
            "highlight": "#00cc00",
        },

        "red": {
            "primary_text": "#f0f0f0",
            "primary_hover": "#bb1111",
            "fg1": "#9c0e0e",
            "fg2": "#810b0b",
            "fg3": "#350000",
            "fg4": "#ff0914",
            "fg5": "#f71117",
            "highlight": "#cc0000",
        }
    }
}

STYLESHEET = '''
    * {{
        font-family: 'Segoe UI', sans-serif;
        font-size: 13px;
        margin: 0px;
    }}
    
    QSpinBox:disabled, QComboBox:disabled {{
        background-color: {disabled};
    }}
    
    
    QWidget.Separator {{
        border-radius: 0.5px;
        background-color: {bg6_border2};
    }}
    
    
    QWidget.Bordered {{
        border: 1px solid {bg6_border2};
    }}
    QWidget.Borderless {{
        border: none;
    }}
    QWidget.BorderedTop {{
        border-top: 1px solid {bg6_border2};
    }}
    QWidget.BorderedRight {{
        border-right: 1px solid {bg6_border2};
    }}
    QWidget.BorderRadiused {{
        border-radius: 10px;
    }}
    
    QWidget.BG1 {{
        background-color: {bg1};
    }}
    QWidget.BG2 {{
        background-color: {bg2};
    }}
    QWidget.BG3 {{
        background-color: {bg3};
    }}
    QWidget.BG4 {{
        background-color: {bg4};
    }}
    QWidget.BG5 {{
        background-color: {bg5};
    }}
    QWidget.SpecialBG1, QWidget.SpecialBG1Hover {{
        background-color: {interpolate-darkgrey-10__bg5};
    }}
    
    QWidget.SpecialBG2, QWidget.SpecialBG2Hover {{
        background-color: {interpolate-#aaaaaa-10__bg2};
    }}
    
    QWidget.SpecialBG1Hover:hover {{
        background-color: {interpolate-darkgrey-5__bg5};
    }}
    
    QWidget.SpecialBG2Hover:hover {{
        background-color: {interpolate-#aaaaaa-5__bg2};
    }}
    
    QWidget.NoBG {{
        background: none;
    }}
    
    QMainWindow {{
        background-color: {bg1};
    }}
    
    QWidget.BaseWidget, QScrollArea {{
        background-color: {bg2};
        color: {text}; 
        border: none;
    }}
    
    QFrame.DPMenu {{
        border: 1px solid {bg6_border2};
    }}
    
    QScrollArea {{
        background-color: {bg2};
        border: 1px solid {border1};
        padding: 4px;
    }}
    
    
    QScrollBar::handle {{
        background: {scrollbar};
        border-radius: 4px;
        min-height: 20px;
    }}
    QScrollBar:vertical, QScrollBar:horizontal {{
        border: none;
        background-color: {bg2};
        width: 14px;
        margin: 0px;
    }}
    QScrollBar::handle:vertical {{
        min-height: 30px;
    }}
    QScrollBar::handle:horizontal {{
        min-width: 30px;
    }}
    QScrollBar::handle:vertical, QScrollBar::handle:horizontal {{
        background-color: {scrollbar};
        border-radius: 7px;
    }}
    QScrollBar::handle:vertical:hover, QScrollBar::handle:horizontal:hover {{
        background-color: {hover__scrollbar};
    }}
    QScrollBar::handle:vertical:pressed, QScrollBar::handle:horizontal:pressed {{
        background-color: {pressed__scrollbar};
    }}
    QScrollBar.LightFG::handle:vertical, QScrollBar.LightFG::handle:horizontal {{
        background-color: {light_text};
    }}
    QScrollBar.LightFG::handle:vertical:hover, QScrollBar.LightFG::handle:horizontal:hover {{
        background-color: {hover__light_text};
    }}
    QScrollBar.LightFG::handle:vertical:pressed, QScrollBar.LightFG::handle:horizontal:pressed {{
        background-color: {pressed__light_text};
    }}
    QScrollBar.DarkFG::handle:vertical, QScrollBar.DarkFG::handle:horizontal {{
        background-color: {dark_text};
    }}
    QScrollBar.DarkFG::handle:vertical:hover, QScrollBar.DarkFG::handle:horizontal:hover {{
        background-color: {hover__dark_text};
    }}
    QScrollBar.DarkFG::handle:vertical:pressed, QScrollBar.DarkFG::handle:horizontal:pressed {{
        background-color: {pressed__dark_text};
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical,
    QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal,
    QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{
        border: none;
        background: none;
        width: 0px;
    }}
    
    QWidget.Sidebar {{
        background-color: none;
        border: 1px solid {text};
    }}
    QWidget.SubSidebar {{
        background-color: {bg1};
        border: none;
    }}
    QWidget.SubSidebar QPushButton {{
        text-align: left;
        padding: 12px 20px;
        border-radius: 0px;
        background-color: {bg1};
        color: {text};
        border-left: 0px solid {fg1};
    }}
    QWidget.SubSidebar QPushButton:hover {{
        background-color: {hover__bg1};
    }}
    QWidget.SubSidebar QPushButton:checked {{
        background-color: {pressed__bg1};
        border-left: 4px solid {fg2};
    }}
    
    
    QWidget.SearchEdit {{
        background-color: {bg1};
        color: {primary_text};
        border: 1px solid {border1};
        padding: 0px
    }}
    
    QWidget.SearchEdit * QLabel.SearchOptions {{
        border-radius: 0px;
        margin: 0px;
        border: none;
        background-color: {bg3};
    }}
    
    QWidget.SearchEdit * QLabel.SearchOptions:hover {{
        background-color: {hover__bg3};
    }}
    
    
    QWidget.LabeledContainer {{
        border: 2px solid {border1};
        border-radius: 8px;
    }}
    QWidget.LabeledContainer:disabled {{
        border: 1px solid {hover__disabled};
    }}
    
    QLabel.LabeledContainerTitle {{
        color: {hover__primary_text};
        font-size: 11px;
        font-weight: 500;
        padding: 0 4px;
    }}
    QLabel.LabeledContainerTitle:disabled {{
        color: {pressed__disabled};
    }}
    
    
    QLabel {{
        color: {text};
    }}
    QLabel:disabled {{
        color: {disabled__text};
        background: none;
    }}
    QLabel.NoUnderline {{
        text-decoration: None;
    }}
    QLabel.Link {{
        color: {fg3};
        font-weight: bold;
        text-decoration: underline;
    }}
    QLabel.Link:hover {{
        color: {hover__fg1};
        text-decoration: underline;
    }}
    QLabel.Link2 {{
        color: {text};
        text-decoration: underline;
        text-decoration-color: transparent;
        
    }}
    QLabel.Link2:hover {{
        color: {fg3};
        font-weight: bold;
        text-decoration-color: {fg3};
    }}
    QLabel.StatusBarSeperator {{
        color: {pressed__text};
    }}
    
    QLineEdit, QTextEdit, QPlainTextEdit, QPushButton.SearchPB {{
        color: {text};
        background-color: {bg4};
        border: 1px solid {border1};
        border-radius: 5px;
        padding: 5px;
    }}
    
    QPushButton.SearchPB:hover {{
        background-color: {hover__bg4};
    }}
    QPushButton.SearchPB:disabled {{
        color: {disabled__text};
        background-color: {disabled__bg4};
    }}
    
    QWidget.TeacherTimetableStatEntry {{
        border-radius: 15px;
        background-color: {timetable_bg};
    }}
    QWidget.TeacherTimetableStatEntry:hover {{
        background-color: {hover__timetable_bg};
    }}
    
    QSlider {{
        color: {fg1};
    }}
    
    QWidget.SearchOptions * {{
        background: none;
    }}
    
    QWidget.SearchOptions {{
        background-color: {hover__bg3};
        border: none;
        padding: 8px 16px;
        border-radius: 0px;
    }}
    QWidget.SearchOptions:hover {{
        background-color: {bg3};
    }}
    QWidget.SearchOptions:disabled {{
        background-color: {disabled__bg3};
    }}
    
    QPushButton {{
        background-color: {fg1};
        color: {primary_text};
        border: none;
        padding: 8px 16px;
        border-radius: 4px;
        font-size: 15px;
    }}
    QPushButton:hover {{
        background-color: {hover__fg1};
    }}
    QPushButton:disabled {{
        color: {disabled__text};
        background-color: {disabled__fg1};
    }}
    
    
    QPushButton.TabViewVerticalTab {{
        width: 100%;
        height: 50px;
        border-radius: 0px;
        border-right: 3px solid {bg1};
        background-color: {bg1};
        color: {text};
        margin: 0px;
    }}
    
    QPushButton.TabViewVerticalTab:hover {{
        border-right-color: {hover__bg1};
        background-color: {hover__bg1};
    }}
    
    QPushButton.TabViewVerticalTab:checked {{
        border-right-color: {fg4};
        background-color: {hover__bg2};
    }}
    
    QPushButton.TabViewVerticalTab:checked:hover {{
        background-color: {pressed__bg2};
    }}
    
    QPushButton.TabViewHorizontalTab {{
        width: 100%;
        height: 30px;
        border-top: 3px solid {bg1};
        background-color: {bg1};
        color: {text};
        border-radius: 0px;
        margin: 0px;
    }}
    
    QPushButton.TabViewHorizontalTab:hover {{
        border-top-color: {hover__bg1};
        background-color: {hover__bg1};
    }}
    
    QPushButton.TabViewHorizontalTab:checked {{
        border-top-color: {fg4};
        background-color: {hover__bg2};
    }}
    
    QPushButton.TabViewHorizontalTab:checked:hover {{
        background-color: {pressed__bg2};
    }}
    
    
    
    QComboBox {{
        background-color: {bg3};
        color: {text};
        border: 1px solid {bg6_border2};
        border-radius: 8px;
        padding: 6px;
        min-width: 120px;
    }}
    QComboBox::drop-down {{
        border: none;
        padding-right: 6px;
    }}
    QComboBox::down-arrow {{
        image: none;
        border: none;
        width: 12px;
        height: 12px;
        background-color: {fg1};
        border-radius: 100%;
    }}
    QComboBox::down-arrow:hover {{
        background-color: {hover__fg1};
    }}
    QComboBox QAbstractItemView {{
        color: {text};
        background-color: {bg1};
        border: 1px solid {border1};
        selection-background-color: {fg1};
        selection-color: {text};
    }}
    
    QRadioButton {{
        color: {text};
        spacing: 8px;
        padding: 4px;
        background: none;
    }}
    QRadioButton::indicator {{
        width: 10px;
        height: 10px;
        border-radius: 6px;
        border: 2px solid {minimum};
    }}
    QRadioButton::indicator:unchecked {{
        background-color: {bg1};
    }}
    QRadioButton::indicator:checked {{
        background-color: {fg2};
    }}
    QRadioButton::indicator:hover {{
        border-color: {fg3};
    }}
    
    
    QToolTip {{
        background-color: {tooltip_bg};
        color: {text};
        border: 1px solid {border1};
        padding: 5px;
        border-radius: 3px;
    }}
    
    
    QTabWidget::pane {{
        border: 1px solid {border1};
    }}
    
    
    QTabBar::tab {{
        background: {fg2};
        color: {text};
        padding: 6px;
        border-top-left-radius: 4px;
        border-top-right-radius: 4px;
    }}
    QTabBar::tab:selected {{
        background: {bg2};
        font-weight: bold;
    }}
    
    
    QMenuBar {{
        color: {text};
        background-color: {mute-bg};
        border-bottom: 1px solid {border1};
    }}
    QMenuBar::item {{
        background-color: transparent;
        padding: 8px 12px;
    }}
    QMenuBar::item:selected {{
        background-color: {hover__mute-bg};
    }}
    QMenu, QMenu:disabled {{
        color: {text};
        padding: 5px;
        background-color: {bg3};
        border: 1px solid {bg6_border2};
        border-radius: 5px;
    }}
    QMenu::item, QMenu::item:disabled {{
        border-radius: 4px;
        padding: 5px 20px;
        margin: 1px 3px;
        background-color: transparent;
    }}
    QMenu::item:selected {{
        color: {primary_text};
        background-color: {fg2};
    }}
    
    
    
    QTableView {{
        background-color: {bg1};
        color: {text};
        gridline-color: {bg6_border2};
        selection-background-color: {fg2};
    }}
    
    
    QCheckBox {{
        color: {text};
        spacing: 8px;
        padding: 4px;
        background: none;
    }}
    QCheckBox::indicator {{
        width: 18px;
        height: 18px;
        border-radius: 3px;
        border: 1px solid {bg4};
    }}
    QCheckBox::indicator:unchecked {{
        background-color: {bg1};
    }}
    QCheckBox::indicator:checked {{
        background-color: {fg1};
        border-color: {fg1};
    }}
    QCheckBox::indicator:hover {{
        border-color: {hover__fg1};
    }}
    
    
    QFrame.Seperators {{
        background-color: {fg1};
        border-radius: 8px;
    }}
    
    
    QLabel.Arrow {{
        color: {fg2};
        background: none;
        font-weight: bold;
    }}
    
    
    QWidget.TimetableWidget {{
        background-color: {mute-bg};
        border-radius: 8px;
    }}
    
    QWidget.WidgetDropdown {{
        background-color: {bg4};
        margin: 0px 8px 4px 8px;
        padding: 4px;
        border: 1px solid {border1};
        border-radius: 8px;
    }}
    QWidget.DPC_Header {{
        margin: 2px 4px;
        background-color: {bg4};
    }}
    QWidget.DPC_Header * QLabel {{
        font-size: 20px;
        background-color: {bg4};
    }}
    QWidget.DPC_Header * QLabel.Arrow {{
        font-size: 16px;
    }}
    QWidget.DPC_Header * QLabel.Arrow:hover {{
        color: {hover__fg2};
    }}
    QWidget.DPC_Header * QLabel.Arrow:disabled {{
        color: {disabled__fg2};
    }}
    QWidget.DPC_Header * QCheckbox {{
        background-color: {bg4};
    }}
    QWidget.DPC_Body * QLabel {{
        font-size: 15px;
    }}
    
    
    QLabel.SidebarToggleButton {{
        background-color: {bg2};
    }}
    QLabel.SidebarToggleButton:hover {{
        background-color: {hover__bg2};
    }}
    QPushButton.SettingEntryClose {{
        background-color: transparent;
        color: {text};
        font-weight: bold;
        padding: 0px;
        min-width: 0px;
        min-height: 0px;
    }}
    QPushButton.SettingEntryClose:hover {{
        color: {fg3};
    }}
    
    
    QWidget.SelectedSelectionListEntry, QWidget.UnselectedSelectionListEntry  {{
        background-color: transparent;
        border-radius: 10px;
        border: none;
    }}
    QWidget.SelectedSelectionListEntry QLabel, QWidget.UnselectedSelectionListEntry QLabel {{
        color: {text};
        font-size: 25px;
        font-weight: bold;
        background: none;
    }}
    QWidget.SelectedSelectionListEntry {{
        background-color: {sl_selected};
    }}
    QWidget.UnselectedSelectionListEntry {{
        background-color: {sl_unselected};
    }}
    QWidget.SelectedSelectionListEntry:hover {{
        background-color: {hover__sl_selected};
    }}
    QWidget.UnselectedSelectionListEntry:hover {{
        background-color: {hover__sl_unselected};
    }}
    QWidget.SelectedSelectionListEntry QPushButton, QWidget.UnselectedSelectionListEntry QPushButton {{
        font-size: 20px;
    }}
    QWidget.SelectedSelectionListEntry QPushButton:hover, QWidget.UnselectedSelectionListEntry QPushButton:hover {{
        color: #bbb;
    }}
    
    QWidget.NumberLineEdit {{
        background: none;
    }}
    
    QWidget.SubjectClassViewEntry {{
        border-radius: 8px;
        background-color: {bg5};
    }}
    QWidget.SubjectClassViewEntry * QLabel.SubjectClassViewEntryName {{
        font-size: 30px;
        font-weight: bold;
        background: none;
    }}
    QWidget.SubjectClassViewEntryEdits {{
        background: none;
    }}
    QWidget.SubjectClassViewEntryEdits QLineEdit {{
        min-width: 60px;
        background-color: {mute-bg};
        border: 1px solid {bg6_border2};
        border-radius: 10px;
        padding: 6px;
        color: {text};
    }}
    
    
    QWidget.OptionTag QPushButton.SettingEntryClose {{
        font-size: 16px;
        border-radius: 8px;
    }}
    QWidget.OptionTag {{
        background-color: {fg5};
        border-radius: 8px;
        margin: 2px;
        padding: 2px 4px;
        min-width: 120px;
    }}
    QWidget.OptionTag QLabel {{
        color: {primary_text};
        background-color: transparent;
        font-size: 13px;
        border-radius: 8px;
        padding: 4px 8px;
    }}
    QLineEdit.OptionEdit {{
        color: {text};
        border: none;
        max-width: 100px;
        font-size: 13px;
        padding: 4px 8px;
        border-radius: 8px;
    }}
    
    QMessageBox {{
        background-color: white;
    }}
    QMessageBox * {{
        color: black;
        background-color: white;
    }}
    
    QMessageBox QPushButton {{
        color: black;
        border-radius: 0px;
        border: 1px solid grey;
        background-color: whitesmoke;
        padding: 0px;
        min-width: 80px;
    }}
    QMessageBox QPushButton:hover {{
        border: 1px solid #2c59d3;
        background-color: #eefbff;
    }}
    
    QWidget.SettingEntry {{
        border-radius: 20px;
    }}
    QWidget.SubjectSettingsEntry {{
        background-color: {subject_bg};
    }}
    QLabel.SubjectSettingsMainText {{
        color: {light_text};
    }}
    QWidget.SubjectSettingsEntry:hover {{
        background-color: {hover__subject_bg};
    }}
    QWidget.SubjectSettingsEntry[pressed="true"] {{
        background-color: {pressed__subject_bg};
    }}
    QWidget.SubjectSettingsEntry * QPushButton.SettingEntryClose:hover {{
        color: {hover__light_text};
    }}
    QWidget.DarkenedSubjectBG {{
        background-color: {interpolate-grey-0.5__subject_bg};
    }}
    QWidget.CombinedSubjectSettingsEntry {{
        background-color: {combinedsubject_bg};
    }}
    QLabel.CombinedSubjectSettingsMainText {{
        color: {light_text};
    }}
    QWidget.CombinedSubjectSettingsEntry:hover {{
        background-color: {hover__combinedsubject_bg};
    }}
    QWidget.CombinedSubjectSettingsEntry[pressed="true"] {{
        background-color: {pressed__combinedsubject_bg};
    }}
    QWidget.CombinedSubjectSettingsEntry * QPushButton.SettingEntryClose:hover {{
        color: {hover__light_text};
    }}
    QWidget.DarkenedCombinedSubjectBG {{
        background-color: {interpolate-grey-0.5__combinedsubject_bg};
    }}
    QWidget.TeacherSettingsEntry {{
        background-color: {teacher_bg};
    }}
    QLabel.TeacherSettingsMainText {{
        color: {light_text};
    }}
    QWidget.TeacherSettingsEntry:hover {{
        background-color: {hover__teacher_bg};
    }}
    QWidget.TeacherSettingsEntry[pressed="true"] {{
        background-color: {pressed__teacher_bg};
    }}
    QWidget.TeacherSettingsEntry * QPushButton.SettingEntryClose:hover {{
        color: {hover__light_text};
    }}
    QWidget.DarkenedTeacherBG {{
        background-color: {interpolate-grey-0.5__teacher_bg};
    }}
    QWidget.PrefectSettingsEntry {{
        background-color: {prefect_bg};
    }}
    QLabel.PrefectSettingsMainText {{
        color: {light_text};
    }}
    QWidget.PrefectSettingsEntry:hover {{
        background-color: {hover__prefect_bg};
    }}
    QWidget.PrefectSettingsEntry[pressed="true"] {{
        background-color: {pressed__prefect_bg};
    }}
    QWidget.PrefectSettingsEntry * QPushButton.SettingEntryClose:hover {{
        color: {hover__light_text};
    }}
    QWidget.DarkenedPrefectBG {{
        background-color: {interpolate-grey-0.5__prefect_bg};
    }}
    QWidget.ClassLevelSettingsEntry {{
        background-color: {classlevel_bg};
    }}
    QLabel.ClassLevelEntryGeneralName {{
        color: {dark_text2};
    }}
    QLabel.ClassLevelSettingsMainText {{
        color: {dark_text};
    }}
    QWidget.ClassLevelSettingsEntry:hover {{
        background-color: {hover__classlevel_bg};
    }}
    QWidget.ClassLevelSettingsEntry[pressed="true"] {{
        background-color: {pressed__classlevel_bg};
    }}
    QWidget.ClassLevelSettingsEntry * QPushButton.SettingEntryClose:hover {{
        color: {hover__dark_text};
    }}
    QWidget.DarkenedClassLevelBG {{
        background-color: {interpolate-grey-0.5__classlevel_bg};
    }}
    QPushButton.SettingEntryClose {{
        font-size: 30px;
        border-radius: 15px;
    }}
    QWidget.SettingEntryNameEdit {{
        background-color: {bg4};
        color: {text};
        border: 1px solid {border1};
        padding: 8px;
        border-radius: 8px;
        font-size: 40px;
        margin: 4px 0px;
    }}
    
    
    QLabel.OptionSelectorNotSelected {{
        background-color: {bg4};
        border-radius: 8px;
        color: {text};
        padding: 8px;
        margin: 2px;
    }}
    QWidget.MainOptionSelector, QWidget.SubOptionSelector {{
        background-color: {bg3};
        border: none;
        border-radius: 10px;
    }}
    
    QWidget.OptionSelectorRow {{
        background: none;
    }}
    
    QTableWidget {{
        background-color: {bg4};
        border: none;
        border-radius: 8px;
        gridline-color: {border1};
    }}
    QHeaderView::section {{
        background-color: {fg5};
        color: {primary_text};
        padding: 8px;
        gridline-color: {bg6_border2};
    }}
    QLabel.RemSubjectItem {{
        color: {text};
        background-color: {bg3};
        padding: 8px;
        border-radius: 4px;
        margin: 2px;
    }}
    QLabel.RemSubjectItem:hover {{
        background-color: {hover__bg5};
    }}
    
    
    .NoBackground {{
        background: none;
    }}
    
    QLabel.DefaultText {{
        color: {text};
        text-decoration: none;
    }}
    
    
    QLabel.Title {{
        color: {text};
        font-size: 15px;
        font-weight: bold;
        padding: 10px;
        background: none;
        text-decoration: none;
    }}
    
    QPushButton.Timetable_DP_OptionText {{
        color: {text};
        padding: 2px;
        min-width: 20px;
        font-weight: bold;
        background-color: transparent;
    }}
    QPushButton.Timetable_DP_OptionText:hover {{
        background-color: {hover__bg3};
    }}
    
    
    QWidget.TitleBar {{
        background-color: {bg1};
    }}
    QPushButton.GoButton {{
        color: {text};
        padding: 0px;
        background-color: transparent;
        min-width: 30px;
        min-height: 30px;
        font-size: 20px;
        padding: 0px;
    }}
    QPushButton.GoButton:hover {{
        background-color: {bg3};
    }}
    
    QPushButton.CancelButton {{
        width: 40px;
        height: 40px;
        border-radius: 20px;
    }}
    
    QPushButton.CancelButton * QLabel {{
        color: {text};
        font-size: 30px;
    }}
    
    
    QWidget.ExportEditorOptionsBG, QWidget.SC_Bordeless {{
        border: none;
    }}
    
    QLabel {{
        background: none;
    }}
    
    QSpinBox, QTimeEdit {{
        color: {text};
        background-color: {bg4};
        border: 1px solid {maximum};
    }}
    
    QColorDialog, QDialog, QWidget.ExportEditorSection {{
        background-color: {bg6_border2}
    }}
'''


class ThemeManager:
    """
    *Anything in parenthesis is optional*
    
    {RegisteredFunctionName(-ExtraParameters-...)__MainParameter}
    """
    
    def __init__(self):
        self.themes: dict[str, dict[str, dict[str, str] | str]] = {}
        
        self.current_pallete = None
        self.current_theme = None
        
        self.app = None
        
        self._name = None
        
        general = PALETTES["general-palette"]
        
        for name1, theme_palette in PALETTES["main-palette"].items():
            for name2, color_palette in PALETTES["accent-palette"].items():
                palette = theme_palette.copy()
                
                palette.update(color_palette)
                palette.update(general)
                
                self._add_theme(f"{name1}-{name2}", {"palette": palette, "stylesheet": STYLESHEET})
        
        self.func_mappings: dict[str, Callable[[str, tuple[Any, ...]], str]] = {
            "hover": self.get_hover_color,
            "pressed": self.get_pressed_color,
            "disabled": self.get_disabled_color,
            "interpolate": self.mix_colors
        }
    
    @staticmethod
    def hex_to_rgb(hex_color: str, brightness: int = 1) -> tuple[int, int, int]:
        hex_color = hex_color.lstrip('#')
        
        assert len(hex_color) == 6, f"Invalid color value: {"#" + hex_color}"
        
        brightness = brightness / 255
        
        assert 1 > brightness >= 0, f"Invalid brightness value: {int(brightness * 255)}"
        
        r = int(int(hex_color[0:2], 16) * brightness)
        g = int(int(hex_color[2:4], 16) * brightness)
        b = int(int(hex_color[4:6], 16) * brightness)
        
        return (r, g, b, 255)
    
    @staticmethod
    def rgb_to_hex(rgb_color: tuple[int | float, int | float, int | float]) -> str:
        color = "#"
        for index, num in enumerate(rgb_color):
            num = int(num)
            
            if index < 3:
                pass
            elif num == 255:
                continue
            
            if len(hex(num).lstrip("0x")) == 0:
                color += "00"
            elif len(hex(num).lstrip("0x")) == 1:
                color += "0"
            color += hex(num).lstrip("0x")
        
        return color
    
    @staticmethod
    def mix_colors(c1: str, c2: str, ratio: str | int):
        color1 = QColor(c1)
        color2 = QColor(c2)
        r1, r2 = float(ratio).as_integer_ratio()
        
        assert color1.isValid() and color2.isValid(), f"Both {c1} and {c2} are invalid colors" if not (color1.isValid() or color2.isValid()) else f"{c1 if color1.isValid() else c2} is an invalid color"
        
        return ThemeManager.rgb_to_hex((
            (color1.red() * r1 + color2.red() * r2) / (r1 + r2),
            (color1.green() * r1 + color2.green() * r2) / (r1 + r2),
            (color1.blue() * r1 + color2.blue() * r2) / (r1 + r2),
        ))
    
    @staticmethod
    def get_disabled_color(color: str | None) -> str:
        return ThemeManager.mix_colors(color, "#7d7d7d", 3/10)
    
    @staticmethod
    def get_hover_color(color: str | None) -> str:
        return ThemeManager.mix_colors(color, "#3A3A3A", 2/1)
    
    @staticmethod
    def get_pressed_color(color: str | None) -> str:
        return ThemeManager.mix_colors(color, "#414141", 1)
    
    @staticmethod
    def process_stylesheet_func_pointers(command_delimeter: str, params_delimeter: str, stylesheet: str, palette: dict[str, str], func_mappings: dict[str, Callable[[str, tuple[Any, ...]], str]]):
        index = 0
        
        replacements = {}
        
        for _ in range(stylesheet.count(command_delimeter)):
            index = stylesheet.find(command_delimeter, index + 1, -1)
            
            start_index = stylesheet.rfind("{", 0, index)
            end_index = stylesheet.find("}", index, -1)
            
            text = stylesheet[start_index + 1: end_index]
            stripped_text = text.strip()
            
            function_key, palette_key = stripped_text.split(command_delimeter)
            
            if "-" in function_key:
                function_key, *extra_function_params = function_key.split(params_delimeter)
            else:
                extra_function_params = []
            
            replacements["{" + text + "}"] = str(func_mappings[function_key](palette[palette_key], *[THEME_MANAGER.process_stylesheet(p.replace("\\*", "{").replace("*\\", "}")) for p in extra_function_params]))
        
        for init_text, rep_text in replacements.items():
            stylesheet = stylesheet.replace(init_text, rep_text)
        
        return stylesheet
    
    def process_stylesheet(self, stylesheet: str):
        assert isinstance(self.current_pallete, dict)
        
        return self.process_stylesheet_func_pointers("__", "-", stylesheet, self.current_pallete, self.func_mappings).format(**self.current_pallete)
    
    def _add_theme(self, name: str, theme_dict: dict):
        """Add a theme directly from a dict"""
        self.themes[name] = theme_dict
    
    def set_application(self, app: QApplication):
        self.app = app
    
    def apply_theme(self, name: str):
        """Apply a stylesheet-only theme using values from JSON"""
        
        assert self.app is not None, "No app to apply theme to"
        assert name in self.themes, f"Theme '{name}' not loaded."
        
        theme = self.themes[name]
        self.current_theme = name
        
        self.current_pallete = theme["palette"]
        stylesheet = self.process_stylesheet(theme["stylesheet"])
        
        self.app.setStyleSheet(stylesheet)
    
    def get_current_theme(self):
        theme: dict[str, dict[str, str] | str] = self.themes.get(self.current_theme, None)
        
        return theme
    
    def get_theme_names(self):
        return list(self.themes.keys())
    
    def pallete_get(self, name: str):
        return self.current_pallete[name]


THEME_MANAGER = ThemeManager()

