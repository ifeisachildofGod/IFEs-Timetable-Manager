
from typing import Optional
from dataclasses import dataclass


@dataclass
class Time:
    hour: int
    minute: int
    second: float
    
    def __repr__(self):
        return self.to_str()
    
    def __mul__(self, other: int):
        return Time(self.hour * other, self.minute * other, self.second * other) + 0
    
    def __add__(self, other: "Time | int"):
        time = self.copy()
        
        if isinstance(other, Time):
            time.hour += other.hour
            time.minute += other.minute
            time.second += other.second
        elif isinstance(other, int):
            time.second += other
        else:
            raise TypeError(f"Cannot add {type(other)} to Time")
        
        time.normalize()
        
        return time
    
    def __sub__(self, other: "Time | int"):
        return self.__add__(-other)
    
    def __radd__(self, other):
        self.__add__(other)
    
    def __rmul__(self, other):
        self.__mul__(other)

    def in_seconds(self):
        return self.second + self.minute * 60 + self.hour * 60 * 60
    
    def in_minutes(self):
        return self.in_seconds() / 60
    
    def in_hours(self):
        return self.in_minutes() / 60
    
    def to_str(self):
        return f"{"0" if self.hour < 10 else ""}{self.hour}:{"0" if self.minute < 10 else ""}{self.minute}:{"0" if self.second < 10 else ""}{self.second}"
    
    @staticmethod
    def from_time_str(str_time: str):
        hour, min, sec = str_time.split()[3].split(":")
        
        return Time(int(hour), int(min), int(sec))
    
    @staticmethod
    def from_str(value: str):
        hour, min, sec = value.split(":")
        
        return Time(int(hour), int(min), int(sec))
    
    def normalize(self):
        min_add = self.hour % 1
        
        # Hour
        if not hasattr(self, "_carry"):
            self._carry = 0
        
        # Minutes
        self.minute += min_add * 60
        
        sec_add = self.minute % 1
        
        # Seconds
        self.second += sec_add * 60
        self.minute += self.second // 60
        self.hour += self.minute // 60
        
        self._carry += self.hour // 24
        
        self.hour //= 1
        self.hour %= 24
        
        self.minute //= 1
        self.minute %= 60
        
        self.second %= 60
        
        self.hour = int(self.hour)
        self.minute = int(self.minute)
        if self.second % 1 == 0:
            self.second = int(self.second)
        
        if self.hour >= 24 or self.minute >= 60:
            self.normalize()
    
    def copy(self):
        return Time(self.hour, self.minute, self.second)

@dataclass
class Period:
    time: Time
    day: str
    date: int
    month: str
    year: int
    
    def __repr__(self):
        return self.to_str()
    
    def __mul__(self, other: int):
        self.time *= other
        
        addition = self.time._carry if hasattr("_carry", self.time) else 0
        
        return Period(self.time, self.day, self.date, self.month, self.year) + addition
    
    def __add__(self, other: "Period | Time | int"):
        period = self.copy()
        
        if isinstance(other, Period):
            period.time.second += other.in_seconds()
        elif isinstance(other, Time):
            period.time.hour += other.hour
            period.time.minute += other.minute
            period.time.second += other.second
        elif isinstance(other, int):
            period.time.second += other
        else:
            raise TypeError(f"Cannot add {type(other)} to Period")
        
        period.normalize()
        
        return period
    
    def __sub__(self, other: "Period | Time | int"):
        return self.__add__(-other)
    
    def __rmul__(self, other):
        self.__mul__(other)
    
    def __radd__(self, other):
        self.__add__(other)
    
    def __rsub__(self, other):
        self.__sub__(other)
    
    def in_seconds(self):
        months = list(MONTHS_OF_THE_YEAR)
        
        index = months.index(self.month)
        prev_months = list(MONTHS_OF_THE_YEAR.values())[:index] + [0]
        
        if "February" in months[:index] and self.year % 4 == 0:
            prev_months[months.index("February")] += 1
        
        days = sum(prev_months) + self.date - 1 + self.year * 365 + (self.year - 1) // 4
        
        return self.time.in_seconds() + days * 24 * 60 * 60
    
    def in_minutes(self):
        return self.in_seconds() / 60
    
    def in_hours(self):
        return self.in_minutes() / 60
    
    def in_days(self):
        return self.in_hours() / 24
    
    def in_weeks(self):
        return self.in_days() / 7
    
    def normalize(self):
        self.time.normalize()
        
        _time_carry = self.time._carry if hasattr(self.time, "_carry") else 0
        
        self.date += _time_carry
        
        orig_date = self.date
        
        m_list = list(MONTHS_OF_THE_YEAR)
        
        m_index = m_list.index(self.month)
        day_index = (DAYS_OF_THE_WEEK.index(self.day) + _time_carry) % 7
        
        self.day = DAYS_OF_THE_WEEK[day_index]
        
        if self.date > MONTHS_OF_THE_YEAR[self.month]:
            self.date -= MONTHS_OF_THE_YEAR[self.month]
            
            self.month = m_list[(m_index + 1) % len(MONTHS_OF_THE_YEAR)]
            
            if m_index == len(MONTHS_OF_THE_YEAR) - 1:
                self.year += 1
            
            self.day = DAYS_OF_THE_WEEK[(day_index + (MONTHS_OF_THE_YEAR[self.month] + self.date - orig_date) % 7) % 7]
        elif self.date < 1:
            self.date += MONTHS_OF_THE_YEAR[self.month]
            
            self.month = m_list[m_index - 1]
            
            if m_index == 0:
                self.year -= 1
            
            self.day = DAYS_OF_THE_WEEK[(day_index - abs(orig_date - 1) % 7) % 7]
        
        if hasattr(self.time, "_carry"):
            del self.time._carry
    
    @staticmethod
    def from_time_str(str_time: str):
        day, month, date, _, year = str_time.split()
        
        day = next((dotw for dotw in DAYS_OF_THE_WEEK if day in dotw))
        month = next((moty for moty in MONTHS_OF_THE_YEAR if month in moty))
        date = int(date)
        year = int(year)
        
        return Period(Time.from_time_str(str_time), day, date, month, year)
    
    def to_time_str(self):
        return f"{self.day[:3]} {self.month[:3]} {self.date} {self.time.to_str()} {self.year}"
    
    @staticmethod
    def from_str(value: str):
        t, day, date, month, year = value.split()
        
        return Period(Time.from_str(t), day, int(date[:-2]), month, int(year))
    
    def to_str(self):
        return f"{self.time.to_str()} {self.day} {positionify(self.date)} {self.month} {self.year}"
    
    def copy(self):
        return Period(self.time.copy(), self.day, self.date, self.month, self.year)


DAYS_OF_THE_WEEK = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
MONTHS_OF_THE_YEAR = {
    "January": 31,
    "February": 28,
    "March": 31,
    "April": 30,
    "May": 31,
    "June": 30,
    "July": 31,
    "August": 31,
    "September": 30,
    "October": 31,
    "November": 30,
    "December": 31,
}

DAY = 60 * 60 * 24


def positionify(number: int | str, default: str | None = ...):
    if isinstance(number, int):
        number = str(number)
    
    suffix = ("st" if number.endswith("1") and number != "11" else ("nd" if number.endswith("2") and number != "12" else "rd" if number.endswith("3") and number != "13" else "th"))
    
    if not number.isnumeric():
        if not isinstance(default, ellipsis):
            suffix = (default if default is not None else "")
        else:
            raise Exception(f"Text: ({number}) is not numeric")
        
    return number + suffix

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
    
    special_booleans: tuple[bool, bool, bool, bool, bool, bool, bool]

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

class TimetableGeneratorError(Exception):
    pass




