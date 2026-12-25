
from typing import Optional
from dataclasses import dataclass

from .main import *

@dataclass
class Margins:
    left: int
    top: int
    right: int
    bottom: int

@dataclass
class AttendanceExportSettings:
    start_limit_period: Optional[Period]
    end_limit_period: Optional[Period]
    
    export_file_type: str
    
    special_booleans: list[bool]

@dataclass
class ClassAttendanceExportSettings(AttendanceExportSettings):
    selected_teachers: list[ID]

@dataclass
class TextTheme:
    family: str
    size: int
    bold: bool
    italic: bool
    
    color: str
    letter_spacing: int
    opacity: int
    underline: bool
    overline: bool
    text_alignment: str
    
    stylesheet: Optional[str] = None

@dataclass
class TimetableExportTheme:
    cls_title_text_theme: TextTheme
    ttbl_content_text_theme: TextTheme
    ttbl_heading_text_theme: TextTheme
    
    ttbl_bg_color: str
    ttbl_content_bg_color: str
    ttbl_heading_bg_color: str
    break_bg_color: str
    border_color: str
    
    horizontal_line_thickness: int
    vertical_line_thickness: int
    
    export_mode: int
    export_file_type: str

@dataclass
class TimetableTime:
    start_time: Time
    interval: int
    break_time_duration: int
    
    def copy(self):
        return TimetableTime(self.start_time, self.interval, self.break_time_duration)
    
    def get_time_stamps(self, period_amount: int, break_period: int):
        return [self.start_time + (i - (i >= break_period)) * self.interval * 60 + (self.break_time_duration * 60 * (i >= break_period)) for i in range(period_amount + 1)]
    
    def get_timetable_stamps(self, period_amount: int, break_period: int):
        time_stamps = self.get_time_stamps(period_amount, break_period)
        return [f"{str(ts)[:-3]} - {str(time_stamps[i + 1])[:-3]}" for i, ts in enumerate(time_stamps) if i != len(time_stamps) - 1]

@dataclass
class StaffAttendanceTimeSettings:
    check_in_time: Time
    check_out_time: Time
    
    check_in_border_interval_minutes: float | int
    check_out_border_interval_minutes: float | int
    
    timeline_dates: list[tuple[Period, Period]]



