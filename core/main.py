
import math
import random
import copy
import importlib
from typing import Any
from typing import Optional
from dataclasses import dataclass

# from core.timing_and_timetable import *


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


class ID(str):
    def __init__(self, *args, **kwargs):
        super().__init__()
        
        self.parents: list[ID] = []
    
    def __add__(self, value):
        id = ID(value)
        
        id.parents = self.parents.copy()
        id.parents.append(self)
        
        return id
    
    def __radd__(self, other):
        return self.__add__(other)
    
    def __sub__(self, other):
        if self == other:
            id = self.parents[-1]
        else:
            self.parents.remove(other)
            
            for p in self.parents:
                if p.parents == self.parents:
                    id = p
                    break
            else:
                id = self
        
        return id
    
    def __rsub__(self, other):
        return self.__sub__(other)
class CLASS_ID(ID):
    def __init__(self, *args):
        super().__init__()
        
        self.class_level_id = None
    
    def __add__(self, value):
        if isinstance(value, CLASS_ID):
            assert self.class_level_id == value.class_level_id
        
        id = CLASS_ID(value, class_level_id=self.class_level_id)
        
        id.parents = self.parents.copy()
        id.parents.append(self)
        
        return id


@dataclass
class Name:
    first: str
    
    def full(self):
        return self.first
    
    def short(self):
        return self.full()
@dataclass
class Entry:
    id: ID
    
    name: Name
@dataclass
class AttendanceEntry[_T]:
    period: Period
    staff: _T
    is_check_in: bool = True
    
    extras: Any = None


@dataclass
class SubjectOccurrance:
    day_max: int
    week_max: int
@dataclass
class SubjectName(Name):
    abbrev: str
    
    def short(self):
        return self.abbrev if self.abbrev else self.full()
@dataclass
class Subject(Entry):
    name: SubjectName
    
    teacher: Optional["Teacher"]
    classes: dict[CLASS_ID, "Class"]
    
    def cls_name(self):
        return self.name.full() if len(self.name.full()) <= 15 else self.name.short()
    
    def get_periods(self, teacher: Optional[Teacher] = None):
        s_periods = []
        
        for cls in self.classes.values():
            if self.id in cls.subjects:
                for day, w_periods in cls.timetable.table.items():
                    for i, s in enumerate(w_periods):
                        if self.id != s.id:
                            continue
                        
                        if teacher is None or (s.teacher is not None and s.teacher.id == teacher.id):
                            s_periods.append((s.teacher, day, i + 1))
            elif (comb_subjects := [s for s in cls.subjects.values() if isinstance(s, CombinedSubject) and self.id in s.classes]):
                for comb_subj in comb_subjects:
                    for cls in comb_subj.classes[self.id].values():
                        for day, w_periods in cls.timetable.table.items():
                            for i, s in enumerate(w_periods):
                                if comb_subj.id != s.id:
                                    continue
                                s_teacher = next((s_s.teacher for s_s in s.subjects if self.id == s_s.id), None)
                                
                                if teacher is None or (s_teacher is not None and s_teacher.id == teacher.id):
                                    s_periods.append((s_teacher, day, i + 1))
        
        return s_periods
    
    def passCopy(self):
        return Subject(self.id, self.name, None, self.classes)
    
    def template(self, _):
        return f"{self.name.first}{f" ■ {self.name.abbrev}" if self.name.abbrev else ""} - {self.id}"
    
    @staticmethod
    def from_template(template: str, _):
        if "-" in template:
            names, id = template.split("-")
        else:
            id = template.strip()
            names = ""
        
        if "â–" in names:
            first, abbrev = names.split("â–")
        else:
            first, abbrev = names, ""
        
        return Subject(ID(id.strip()), SubjectName(first.strip(), abbrev.strip()), None, {})
@dataclass
class CombinedSubjectName(SubjectName):
    first: Optional[str]
    abbrev: Optional[str]
    
    def full(self):
        return self.first or (self.abbrev or "")
    
    def short(self):
        return self.full()
@dataclass
class CombinedSubject(Entry):
    name: CombinedSubjectName
    
    subjects: list[Subject]
    classes: dict[ID, dict[CLASS_ID, Class]]
    default_occurance_data: tuple[int, int]
    
    def cls_name(self):
        long_name_list = [s.name.full() for s in self.subjects if s.teacher is not None]
        short_name_list = [s.name.short() for s in self.subjects if s.teacher is not None]
        
        long_no_name = "/".join(long_name_list) + ("/" if long_name_list == 1 else "")
        short_no_name = "/".join(short_name_list) + ("/" if short_name_list == 1 else "")
        
        return (self.name.full() if len(self.name.full()) <= 16 else self.name.short()) if self.name.first is not None or not short_name_list else (long_no_name if len(long_no_name) <= 16 else short_no_name)
    
    def remove_subject(self, subject: Subject):
        self.subjects.remove(subject)
        
        for cls_id, cls in self.classes[subject.id].items():
            if self.id in cls.subjects and next((False for s in self.subjects if cls_id in s.classes), True):
                cls.subjects.pop(self.id)
            
            if subject.id not in cls.subjects:
                cls.subjects[subject.id] = subject.passCopy()
            
            if subject.id not in cls.level.subjects_occurence:
                per_day, per_week = self.default_occurance_data
                cls.level.subjects_occurence[subject.id] = SubjectOccurrance(per_day, per_week)
            
            if self.id in cls.level.subjects_occurence and next((False for s_id, s_clses in self.classes.items() if s_id != subject.id and next((True for c in s_clses.values() if c.level.id == cls.level.id), False)), True):
                cls.level.subjects_occurence.pop(self.id)
        
        self.classes.pop(subject.id)
    
    def passCopy(self):
        return CombinedSubject(self.id, self.name, [s.passCopy() for s in self.subjects], self.classes, self.default_occurance_data)
    
    def template(self, school):
        subject_ids = list(school.subjects)
        
        return f"({f"{self.name.first} - " if self.name.first is not None else ""}{self.id}): {" ".join([str(subject_ids.index(s.id) + 1) for s in self.subjects])}"
    
    @staticmethod
    def from_template(template: str, school):
        subjects = list(school.subjects.values())
        
        if ":" in template:
            name_and_id, sub_subject_templates = template.split(":")
        else:
            name_and_id = template
            sub_subject_templates = ""
        
        name_and_id = name_and_id.strip().removeprefix("(").removesuffix(")")
        
        if "-" in name_and_id:
            name, id = name_and_id.split("-")
        else:
            id = name_and_id.strip()
            name = ""
        
        sub_subjects = [subjects[int(s_index) - 1] for s_index in sub_subject_templates.split()] if sub_subject_templates else []
        
        if name.strip():
            first, abbrev = name.strip(), None
        else:
            first, abbrev = None, "/".join([s.cls_name() for s in sub_subjects])
        
        return CombinedSubject(ID(id.strip()), CombinedSubjectName(first, abbrev), sub_subjects, {sub_subject.id: {} for sub_subject in sub_subjects}, (1, 1))
@dataclass
class FreePeriod:
    id: str = "FreePeriodID"
    
    name: SubjectName = "Free"
    teacher: "Teacher | None" = None
    
    def __init__(self, *args, **kwds):
        super().__init__(*args, **kwds)
        
        self.name = SubjectName("Free", "Free")
@dataclass
class BreakPeriod:
    id: str = "BreakPeriodID"
    
    name: str = "Break"
    teacher: "Teacher | None" = None
    
    def __init__(self, *args, **kwds):
        super().__init__(*args, **kwds)
        
        self.name = SubjectName("Break", "Break")


@dataclass
class StaffName(Name):
    second: Optional[str]
    third: Optional[str]
    abbrev: Optional[str]
    
    def full(self):
        return f"{self.first} {self.second} {self.third}" if None not in (self.second, self.third) else self.first
    
    def short(self):
        return self.abbrev if self.abbrev else self.first
@dataclass
class Staff(Entry):
    IUD: Optional[ID]
    
    name: StaffName
    img_path: Optional[str]
    
    attendance: list[AttendanceEntry]
    
    def info_template(self):
        names = " ■ ".join([self.name.first or "", self.name.second or "", self.name.third or "", self.name.abbrev or ""]) if self.name.second or self.name.third or self.name.abbrev else self.name.first or ""
        
        if self.IUD or self.img_path:
            return f"{names} - {self.id} - {self.IUD or ""} - {self.img_path or ""}"
        elif self.name.first or self.name.second or self.name.third or self.name.abbrev:
            return f"{names} - {self.id}"
        else:
            return str(self.id)
    
    @staticmethod
    def from_name_template(info_template: str):
        info_template_split = info_template.split("-")
        
        if len(info_template_split) == 4:
            names, id, iud, img_path = info_template_split
        elif len(info_template_split) == 2:
            names, id = info_template_split
            iud, img_path = "", ""
        elif len(info_template_split) == 1:
            id = info_template_split[0]
            names, iud, img_path = "", "", ""
        
        iud = iud.strip()
        
        if "â–" in names:
            first, second, third, abbrev = names.split("â–")
            
            second = second.strip()
            third = third.strip()
            abbrev = abbrev.strip()
        else:
            first, second, third, abbrev = names, None, None, None
        
        return StaffName(first.strip(), second, third, abbrev), ID(id.strip()), ID(iud) if iud else None, img_path.strip() or None
    
    @staticmethod
    def info_template_from_template(template: str):
        if ":" in template:
            name_ids_info, info_template = template.split(":")
        else:
            name_ids_info = template
            info_template = ""
        
        name, id, iud, img_path = Staff.from_name_template(name_ids_info.strip().removeprefix("(").removesuffix(")"))
        
        return name, id, iud, img_path, info_template
@dataclass
class Prefect(Staff):
    post_id: Optional[ID]
    cls: Optional["Class"]
    duties: dict[str, list[str]]
    
    def template(self, school):
        post_ids = list(school.posts)
        cls_lvl_ids = list(school.class_levels)
        
        return f"({self.info_template()}): {post_ids.index(self.post_id) + 1 if self.post_id is not None else "_"} {f"{cls_lvl_ids.index(self.cls.level.id) + 1}/{list(self.cls.level.classes).index(self.cls.id) + 1}" if self.cls is not None else "_"} ({" | ".join([f"{day} - {" ■ ".join(duties)}" for day, duties in self.duties.items()])})"
    
    @staticmethod
    def from_template(template: str, school):
        posts = list(school.posts)
        cls_levels = list(school.class_levels.values())
        
        name, id, iud, img_path, str_prefect_info = Staff.info_template_from_template(template)
        
        prefect_info = [""]
        in_brace = False
        
        for c in str_prefect_info:
            if c == "(":
                in_brace = True
            elif c == ")":
                in_brace = False
            
            if not in_brace and c == " ":
                if prefect_info[-1] != "":
                    prefect_info.append("")
                
                continue
            
            prefect_info[-1] += c
        
        post_index, cls_data, duties = prefect_info
        
        if cls_data != "_":
            cls_level_index, cls_index = cls_data.split("/")
        else:
            cls_level_index, cls_index = None, None
        
        return Prefect(
            id,
            name,
            iud,
            img_path,
            [],
            posts[int(post_index) - 1] if post_index != "_" else None,
            list(cls_levels[int(cls_level_index) - 1].classes.values())[int(cls_index) - 1] if cls_level_index else None,
            {
                v[0].strip(): v[1].strip().split("â–")
                for day_duties in
                duties.strip().removeprefix("(").removesuffix(")").strip().split("|")
                if len(v := day_duties.strip().split("-")) == 2
            } if duties.strip() else {}
        )
@dataclass
class Teacher(Staff):
    subjects: dict[ID, Subject]
    class_attendance: list[tuple[AttendanceEntry, Class, int, int]]
    
    def template(self, school):
        subject_ids: list[ID] = list(school.subjects)
        
        return f"({self.info_template()}): {" ".join([str(subject_ids.index(s_id) + 1) for s_id in self.subjects])}"
    
    @staticmethod
    def from_template(template: str, school):
        subjects = list(school.subjects.values())
        
        name, id, iud, img_path, subjects_template = Staff.info_template_from_template(template)
        
        return Teacher(id, name, iud, img_path, [], {s.id: s for subject_index in subjects_template.split() if (s := subjects[int(subject_index) - 1])} if subjects_template else {}, [])


class Class:
    def __init__(
        self,
        id: CLASS_ID,
        name: str,
        level: "ClassLevel",
        subjects: dict[ID, "Subject | CombinedSubject"]
    ):
        self.SCHOOL = importlib.import_module("core").SCHOOL
        
        self.id = id
        self.name = name
        self.level = level
        self.subjects = subjects
        
        self.locked_subjects: dict[tuple[str, int], ID] = {}
        self.timetable = Timetable(self, self.SCHOOL.class_levels, self.SCHOOL.gen_data)
    
    def lock_subject(self, subject: Subject, day: str, period: int):
        self.locked_subjects[(day, period)] = subject.id
    
    def unlock_subject(self, subject: Subject, day: str, period: int):
        assert self.locked_subjects[(day, period)] == subject.id
        
        self.locked_subjects.pop((day, period))
    
    def delete_subject(self, id: ID):
        self.subjects.pop(id)
        self.SCHOOL.subjects[id].classes.pop(self.id)
        
        for key, s_id in self.locked_subjects.copy().items():
            if s_id == id:
                self.locked_subjects.pop(key)
    
    def delete(self):
        self.level.classes.pop(self.id)
        
        for s_id, s in self.subjects.copy().items():
            classes = self.SCHOOL.subjects[s_id].classes
            if self.id in classes:
                classes.pop(self.id)
            
            self.subjects.pop(s_id)
    
    def template(self, school):
        subject_ids = list(school.subjects)
        teacher_ids = list(school.teachers)
        
        subj_str = ""
        
        for subject in self.subjects.values():
            if isinstance(subject, Subject):
                if subject.teacher:
                    _, subj_indexes = subject.teacher.template(school).split(":")
                    subj_indexes_split = subj_indexes.split()
                    
                    subject_index_template = f"{subject_ids.index(subject.id) + 1}"
                    
                    subj_str += f"{teacher_ids.index(subject.teacher.id) + 1}/{subj_indexes_split.index(subject_index_template) + 1} "
                else:
                    subj_str += f"{subject_ids.index(subject.id) + 1} "
            elif isinstance(subject, CombinedSubject):
                subj_str += f"({subject_ids.index(subject.id) + 1}"
                
                for i, sub_subj in enumerate(subject.subjects):
                    if self.id in subject.classes[sub_subj.id]:
                        subj_str += f"/{i + 1}"
                        
                        cls_sub_subj = next(s for s in self.subjects[subject.id].subjects if s.id == sub_subj.id)
                        
                        if cls_sub_subj.teacher is not None:
                            subj_str += f".{teacher_ids.index(cls_sub_subj.teacher.id) + 1}"
                
                subj_str += ") "
        
        return f"({self.name} - {self.id}): {subj_str.strip()}{f" | {t}" if (t := self.timetable.template()) else ""}"
    
    @staticmethod
    def from_template(template: str, class_level: "ClassLevel", school):
        if "|" in template:
            cls_template, ttbl_template = template.split("|")
            
            cls_template = cls_template.strip()
            ttbl_template = ttbl_template.strip()
        else:
            cls_template = template.strip()
            ttbl_template = ""
        
        subjects = list(school.subjects.values())
        teachers = list(school.teachers.values())
        
        if ":" in cls_template:
            name_and_id, subjects_template = cls_template.split(":")
        else:
            name_and_id = cls_template
            subjects_template = ""
        
        name, _id = name_and_id.strip().removeprefix("(").removesuffix(")").split("-")
        
        _id = CLASS_ID(_id.strip())
        _id.class_level_id = class_level.id
        
        cls_subjects = {}
        
        cls = Class(_id, name.strip(), class_level, cls_subjects)
        
        if subjects_template:
            for subject_template in subjects_template.split():
                if not (subject_template.startswith("(") and subject_template.endswith(")")) and "." not in subject_template and subject_template.count("/") <= 1:
                    if subject_template.count("/") == 0:
                        subject = subjects[int(subject_template) - 1]
                    elif subject_template.count("/") == 1:
                        str_teacher_index, teacher_subject_sub_index = subject_template.split("/")
                        
                        teacher = teachers[int(str_teacher_index) - 1]
                        subject = list(teacher.subjects.values())[int(teacher_subject_sub_index) - 1]
                    
                    assert isinstance(subject, Subject)
                    
                    if cls.id not in subject.classes:
                        subject.classes[cls.id] = cls
                    
                    if subject.id not in cls.subjects:
                        cls.subjects[subject.id] = subject.passCopy()
                    
                    if subject_template.count("/") == 1:
                        cls.subjects[subject.id].teacher = teacher
                else:
                    c_subject_index, *sub_subjects_info = subject_template.removeprefix("(").removesuffix(")").split("/")
                    
                    c_subject = subjects[int(c_subject_index) - 1]
                    
                    assert isinstance(c_subject, CombinedSubject)
                    
                    for sub_subject_index_info in sub_subjects_info:
                        sub_subject_index_info = sub_subject_index_info.strip()
                        
                        if "." in sub_subject_index_info:
                            sub_subject_index, sub_subject_teacher_index = sub_subject_index_info.split(".")
                            
                            sub_subject = c_subject.subjects[int(sub_subject_index) - 1]
                            teacher = teachers[int(sub_subject_teacher_index) - 1]
                            
                            assert sub_subject.id in teacher.subjects
                            
                            if cls.id not in sub_subject.classes:
                                sub_subject.classes[cls.id] = cls
                            
                            if cls.id not in c_subject.classes[sub_subject.id]:
                                c_subject.classes[sub_subject.id][cls.id] = cls
                            
                            if c_subject.id not in cls.subjects:
                                cls_c_subject = cls.subjects[c_subject.id] = c_subject.passCopy()
                            
                            cls_sub_subject = next(s for s in cls_c_subject.subjects if s.id == sub_subject.id)
                            cls_sub_subject.teacher = teacher
                        else:
                            sub_subject = c_subject.subjects[int(sub_subject_index_info) - 1]
                            
                            if cls.id not in sub_subject.classes:
                                sub_subject.classes[cls.id] = cls
                            
                            if cls.id not in c_subject.classes[sub_subject.id]:
                                c_subject.classes[sub_subject.id][cls.id] = cls
                            
                            if c_subject.id not in cls.subjects:
                                cls.subjects[c_subject.id] = c_subject.passCopy()
        
        cls.timetable = Timetable.from_template(ttbl_template, cls, school)
        
        return cls
@dataclass
class ClassLevelName(Name):
    first: str = ""
    
    def __repr__(self):
        return self.first
    
    def full(self):
        return str(self)
    
    def short(self):
        return str(self)
@dataclass
class ClassLevel(Entry):
    name: ClassLevelName
    
    classes: dict[CLASS_ID, Class]
    subjects_occurence: dict[ID, SubjectOccurrance]
    
    weekdays: list[str]
    
    period_amount: int
    break_period: int
    
    def delete_subject(self, id: ID, teacher_id: Optional[ID] = None):
        for cls in self.classes.values():
            if id in cls.subjects:
                if cls.subjects[id].teacher is None or (cls.subjects[id].teacher.id == teacher_id if teacher_id is not None else True):
                    cls.delete_subject(id)
    
    def template(self, school):
        subject_ids = list(school.subjects)
        subject_occurence_str = " ".join([f"{subject_ids.index(s_id) + 1}/{occ.day_max}/{occ.week_max}" for s_id, occ in self.subjects_occurence.items()])
        
        return f"({self.name} - {self.id}): {self.period_amount} {self.break_period} | {" ".join(self.weekdays)} | {subject_occurence_str}\n{"\n".join([cls.template(school) for cls in self.classes.values()])}"
    
    @staticmethod
    def from_template(template: str, school):
        lvl_template, *classes_template = template.split("\n")
        
        subject_ids = list(school.subjects)
        
        name_and_id_template, info_template = lvl_template.split(":")
        name, id = name_and_id_template.strip().removeprefix("(").removesuffix(")").split("-")
        
        period_amt_and_break_period, day_of_the_weeks, subject_occurence_template = info_template.split("|")
        
        weekdays = [day.strip() for day in day_of_the_weeks.split()]
        period_amount, break_period = period_amt_and_break_period.split()
        subjects_occurence = {subject_ids[int(occ_split_template[0].strip()) - 1]: SubjectOccurrance(int(occ_split_template[1].strip()), int(occ_split_template[2].strip())) for occ_template in subject_occurence_template.split() if (occ_split_template := occ_template.split("/"))}
        
        cls_level = ClassLevel(ID(id.strip()), ClassLevelName(name.strip()), {}, subjects_occurence, weekdays, int(period_amount.strip()), int(break_period.strip()))
        
        for cls_template in classes_template:
            if cls_template.strip():
                cls = Class.from_template(cls_template.strip(), cls_level, school)
                cls_level.classes[cls.id] = cls
        
        for cls in cls_level.classes.values():
            for s_id, s in cls.subjects.items():
                assert s_id in cls_level.subjects_occurence, f"{s.cls_name()} is in {cls.level.name.full()} {cls.name} and it is not declared in the {cls_level.name.full()} level"
            
            if cls_level.subjects_occurence:
                for s_id in cls_level.subjects_occurence:
                    s = school.subjects[s_id]
                    
                    if isinstance(s, Subject):
                        if cls.id in s.classes:
                            break
                    elif isinstance(s, CombinedSubject):
                        if next((True for clses in s.classes.values() if cls.id in clses), False):
                            break
                else:
                    raise AssertionError(f"{s.cls_name()} is never used in any of the {cls_level.name.full()} level classes")
        
        return cls_level


@dataclass
class GeneratingData:
    #            ClassID
    randomize: dict[ID, bool]
    #                              ClassID  SubjectID   Day    DayWeight  PeriodProclivity
    subject_positioning_weights: dict[ID, dict[ID, dict[str, tuple[float, int]]]]
    
    #                              ClassID    SubjectID    Day  Weight
    subject_clumping_weights: dict[CLASS_ID, dict[ID, dict[str, float]]]
    
    #                    LevelID             SubjectID    ClassIDs
    combined_subjects: dict[ID, list[tuple[list[ID], list[CLASS_ID]]]]


class Timetable:
    def __init__(self, cls: Class, class_levels: dict[ID, ClassLevel], gen_data: GeneratingData):
        self.cls = cls
        self.gen_data = gen_data
        self.class_levels = class_levels
        
        self.table: dict[str, list[Subject | CombinedSubject | BreakPeriod | FreePeriod]] = {d: [BreakPeriod() if i + 1 == cls.level.break_period else FreePeriod() for i in range(cls.level.period_amount)] for d in cls.level.weekdays}
        self.table_remains: list[Subject] = [s for s in cls.subjects.values() if s.id in cls.level.subjects_occurence and (s.teacher is not None if isinstance(s, Subject) else next((True for s in s.subjects if s.teacher is not None), False)) for _ in range(cls.level.subjects_occurence[s.id].week_max)]
        
        self._log_data: dict = {}
    
    def clear(self):
        for d, periods in self.table.items():
            for i, subject in enumerate(periods.copy()):
                if subject.id not in (FreePeriod.id, BreakPeriod.id, self.cls.locked_subjects.get((d, i + 1))):
                    periods[i] = FreePeriod()
                    
                    if subject in self.table_remains:
                        self.table_remains.insert(self.table_remains.index(subject), subject)
                    else:
                        n = subject.name.full()
                        index = sorted([s.name.full() for s in self.table_remains] + [n]).index(n)
                        
                        self.table_remains.insert(index, subject)
    
    def _sps(self, s_id: ID):
        period_scores: dict[str, list[int | float]] = {day: [] for day in self.cls.level.weekdays}
        
        for day, periods in self.table.items():
            for p_index, period in enumerate(periods):
                score = -math.inf
                if period.id == FreePeriod.id:
                    score = self._period_score(s_id, day, period, p_index)
                
                period_scores[day].append(score)
        
        return period_scores
    
    def _period_score(
            self,
            s_id: ID,
            day: str,
            period: Subject | CombinedSubject | FreePeriod | BreakPeriod,
            p_index: int,
            l_operate: int = False,
            r_operate: int = False,
            default_score = -50
        ):
        if s_id not in self._log_data:
            self._log_data[s_id] = []
        
        subject = self.cls.subjects[s_id]
        periods = self.table[day]
        
        if not (0 <= p_index <= len(periods) - 1):
            self._log_data[s_id].append(((day, p_index + 1), "Period out of table range"))
            return -math.inf
        
        assert subject.teacher if isinstance(subject, Subject) else next((True for s in subject.subjects if s.teacher is not None), False), f"{self.cls.level.name.full()} {self.cls.name} does not have a {subject.name.full()} teacher"
        
        if (
                period.id != FreePeriod.id or
                period.id == BreakPeriod.id or
                [p.id for p in periods].count(s_id) >= self.cls.level.subjects_occurence[subject.id].day_max or
                abs(p_index - next((p_i for p_i, p in enumerate(periods) if p.id == s_id), p_index + 1)) != 1
        ):
            if period.id == BreakPeriod.id:
                self._log_data[s_id].append(((day, p_index + 1), "Break period"))
            elif period.id != FreePeriod.id:
                self._log_data[s_id].append(((day, p_index + 1), f"Period is occupied by {period.name}"))
            elif [p.id for p in periods].count(s_id) >= self.cls.level.subjects_occurence[subject.id].day_max:
                self._log_data[s_id].append(((day, p_index + 1), f"Per day max reached: {[p.id for p in periods].count(s_id)}"))
            else:
                self._log_data[s_id].append(((day, p_index + 1), "Period island"))
            
            return -math.inf
        
        score = default_score
        
        for s_cls_lvl_id, s_cls_lvl in self.class_levels.items():
            for s_cls in s_cls_lvl.classes.values():
                s_subject = s_cls.timetable.table[day][p_index]
                
                if s_cls.id != self.cls.id and s_subject.id not in (FreePeriod.id, BreakPeriod.id):
                    s_teacher = s_subject.teacher if isinstance(s_subject, Subject) else [(s.teacher.id if s.teacher else None) for s in s_subject.subjects]
                    
                    assert s_teacher, f"{s_cls.level.name.full()} {s_cls.name} does not have a {s_subject.name.full()} teacher"
                    
                    is_combined = self.cls.level.id == s_cls_lvl_id and next(
                        (
                            True
                            for s_list, c_list in
                            self.gen_data.combined_subjects[self.cls.level.id]
                            if (s_id in s_list and s_subject.id in s_list) and (self.cls.id in c_list and s_cls.id in c_list)
                        ),
                        False
                    )
                    
                    is_clashing = None
                    
                    if isinstance(s_teacher, Teacher):
                        if isinstance(subject, Subject):
                            is_clashing = subject.teacher.id == s_teacher.id
                        elif isinstance(subject, CombinedSubject):
                            is_clashing = s_teacher.id in [s.teacher.id for s in subject.subjects if s.teacher is not None]
                    elif isinstance(s_teacher, list):
                        if isinstance(subject, Subject):
                            is_clashing = subject.teacher.id in s_teacher
                        elif isinstance(subject, CombinedSubject):
                            is_clashing = next((True for t_id in s_teacher if t_id in [s.teacher.id for s in subject.subjects if s.teacher is not None]), False)
                    
                    assert is_clashing is not None, "Internal Error: Clash check type mismatch"
                    
                    if is_clashing ^ is_combined:
                        self._log_data[s_id].append(((day, p_index + 1), f"Alignment Error: Subject is{"not " if isinstance(subject, Subject) else ""} combined and{"" if isinstance(subject, Subject) else "not "} clashing/aligned with {"another subject" if isinstance(s_teacher, Teacher) else "any subject"}"))
                        
                        return -math.inf
        else:
            clump_wieght = self.gen_data.subject_clumping_weights.get(self.cls.id, {}).get(s_id, {}).get(day, 1) or 0
            day_weight, period_proclivity = self.gen_data.subject_positioning_weights.get(self.cls.id, {}).get(s_id, {}).get(day, (None, None))
            
            if p_index or p_index != len(periods) - 1:
                orig = score
                
                if l_operate:
                    if p_index:
                        l_info = self._period_score(s_id, day, period, p_index - 1, l_operate + 1, False)
                        
                        if l_info == -math.inf:
                            return l_operate
                        
                        return l_info
                    else:
                        return l_operate
                elif r_operate:
                    if p_index != len(periods) - 1:
                        r_info = self._period_score(s_id, day, period, p_index + 1, False, r_operate + 1)
                        
                        if r_info == -math.inf:
                            return r_operate
                        
                        return r_info
                    else:
                        return r_operate
                else:
                    mul = self.cls.level.subjects_occurence[subject.id].day_max - [p.id for p in periods].count(s_id)
                    
                    l_depth = self._period_score(s_id, day, period, p_index - 1, 1, False)
                    r_depth = self._period_score(s_id, day, period, p_index + 1, False, 1)
                    
                    if l_depth == -math.inf:
                        l_depth = 0
                    if r_depth == -math.inf:
                        r_depth = 0
                    
                    if p_index:
                        is_prev_subj = periods[p_index - 1].id == s_id
                        
                        score += is_prev_subj * mul * 20
                        l_depth = l_depth or is_prev_subj * 20
                    if p_index != len(periods) - 1:
                        is_next_subj = periods[p_index + 1].id == s_id
                        
                        score += is_next_subj * mul * 20
                        r_depth = r_depth or is_next_subj * 20
                    
                    score += (((l_depth + r_depth) / self.cls.level.subjects_occurence[subject.id].day_max) * 2 - 1) * clump_wieght * 15
                
                if score == orig:
                    score -= 20
                
                score += sum((p_index - s_p_index) - (self.cls.level.subjects_occurence[s_period.id].day_max - periods.count(s_period)) for s_p_index, s_period in enumerate(periods) if not s_period.id in (FreePeriod.id, BreakPeriod.id)) # type: ignore
            
            if l_operate or r_operate:
                return l_operate + r_operate
            
            period_amt = len(self.table[day])
            
            # l_p = [p.id for p_i, p in enumerate(periods) if p.id not in (FreePeriod.id, BreakPeriod.id) and (p_i < break_period - 1 if p_index < break_period else p_i > break_period - 1)]
            
            # space_left = len(set(l_p)) - (
            #     (break_period - 1) // avg_day_freq + (((break_period - 1) % avg_day_freq) != 0)
            #     if p_index < break_period else
            #     (period_amt - break_period) // avg_day_freq + (((period_amt - break_period) % avg_day_freq) != 0)
            #     )
            
            # is_in_l_p = s_id in l_p
            
            # if is_in_l_p:
            #     score += clump_wieght * 10
            # else:
            #     score += space_left * 10
            
            score += (day_weight or 0) * 10
            score += ((1 - (abs(period_proclivity - (p_index + 1)) if period_proclivity else 0) / period_amt)) * 10
            
            score += (1 - (p_index / period_amt)) * 20
            
            consecs = []
            max_consec = 0
            match_indices = [pi for pi, p in enumerate(periods) if p.id == s_id]
            for j, i in enumerate(match_indices):
                if j:
                    if i == match_indices[j - 1] - 1:
                        consecs.append(i)
                        continue
                    
                    if len(consecs) <= max_consec:
                        consecs = []
                    else:
                        max_consec = len(consecs)
                else:
                    consecs.append(i)
            
            if consecs:
                score += (1 - (abs(consecs[0] - p_index) / period_amt)) * 2
                score += (1 - (abs(consecs[-1] - p_index) / period_amt)) * 20
        
        return score
    
    def generate(self, ui_timetable=None):
        total_available_periods = sum(len(periods) for periods in self.table.values())
        total_subj_amt = sum(self.cls.level.subjects_occurence[s_id].week_max for s_id in self.cls.subjects if s_id in self.cls.level.subjects_occurence)
        
        assert total_available_periods > total_subj_amt, "Period slots are not enough for the amount of subjects"
        
        if self.cls.id not in self.gen_data.randomize:
            self.gen_data.randomize[self.cls.id] = False
        
        if self.gen_data.randomize[self.cls.id]:
            random.shuffle(self.table_remains)
        else:
            self.table_remains.sort(
                key=lambda s: self.cls.level.subjects_occurence[s.id].week_max * self.cls.level.subjects_occurence[s.id].day_max + (self.cls.id in self.gen_data.subject_positioning_weights and s.id in self.gen_data.subject_positioning_weights[self.cls.id]) * 3,
                reverse=True
            )
        
        for subject in self.table_remains.copy():
            scores = self._sps(subject.id)
            
            selected_period = None
            
            max_score = -math.inf
            for day, score in scores.items():
                if max(score) > max_score:
                    max_score = max(score)
                    
                    selected_period = day, score.index(max_score)
            
            if selected_period is None:
                raise TimetableGeneratorError(
                    f"Error Generating the {self.cls.level.name.full()} {self.cls.name} Timetable\n"
                    "\n"
                    "Try:\n"
                    "1) Changing some parameters or connections\n"
                    "2) Unlocking some subjects in this class or other classes\n"
                    "3) Generating more classes in the school simultanously\n"
                    "4) Removing some subjects currently in the timetable\n"
                    "5) Randomizing the generation of the timetable\n"
                    f"6) Performing a 'Generating New' action timetable\n"
                    "\n"
                    "You could also do all or a combination of the above suggestions to clear this error"
                )
            
            day, index = selected_period
            
            assert self.table[day][index].id == FreePeriod.id, f"Slot on {day} in Period {index + 1} is occupied"
            
            self.table[day][index] = self.cls.subjects[subject.id]
            self.table_remains.remove(subject)
            
            if ui_timetable is not None:
                ui_timetable.visual_add_to_timetable_signal.emit(subject.id, day, index + 1)

    def scramble(self, ui_timetable=None):
        timetable_points_days = [day for day, periods in self.table.items() for s in periods if s.id != BreakPeriod.id]
        timetable_points_indexes = [i for periods in self.table.values() for i, s in enumerate(periods) if s.id != BreakPeriod.id]
        
        timetable_points = list(zip(timetable_points_days, timetable_points_indexes))
        
        random.shuffle(self.table_remains)
        random.shuffle(timetable_points)
        
        for day, i in timetable_points:
            if not self.table_remains:
                break
            
            subj = self.table_remains.pop(0)
            self.table[day][i] = self.cls.subjects[subj.id]
            
            if ui_timetable:
                ui_timetable.visual_add_to_timetable_signal.emit(subj.id, day, i + 1)
    
    def template(self):
        day_sep = " . "
        
        ttbl_template = day_sep.join([
            ",".join([
                str(list(self.cls.subjects).index(periods[i].id) + 1) if periods[i].id not in (BreakPeriod.id, FreePeriod.id) else ("~" if periods[i].id == BreakPeriod.id else "")
                for i in
                range(next(len(periods) - i for i, s in enumerate(reversed(periods)) if s.id != FreePeriod.id and len(periods) - i != self.cls.level.break_period))
            ]) if next((True for s in periods if s.id not in (BreakPeriod.id, FreePeriod.id)), False) else ""
            for periods in
            self.table.values()
            if next((True for s in periods if s.id not in (FreePeriod.id, BreakPeriod.id)), False)
        ])
        
        return ttbl_template if ttbl_template.replace(day_sep, "").strip() else ""
    
    @staticmethod
    def from_template(template: str, cls: Class, school):
        timetable = Timetable(cls, school.class_levels, school.gen_data)
        
        for day_index, ttbl_content_template in enumerate(template.split(".")):
            ttbl_content = ttbl_content_template.strip().split(",")
            day = timetable.cls.level.weekdays[day_index]
            
            if len(ttbl_content) > timetable.cls.level.break_period or "~" in ttbl_content_template:
                timetable.table[day][timetable.cls.level.break_period - 1] = FreePeriod()
            
            for p_index, s_index in enumerate(ttbl_content):
                s_index_text = s_index.strip()
                
                if s_index_text:
                    if s_index_text == "~":
                        timetable.table[day][p_index] = BreakPeriod()
                    else:
                        subject = list(timetable.cls.subjects.values())[int(s_index_text) - 1]
                        
                        timetable.table[day][p_index] = timetable.table_remains.pop(timetable.table_remains.index(subject))
            
            assert len([s for s in timetable.table[day] if s.id == BreakPeriod.id]) <= 1, f"Invalid amount of break periods on {day} in {timetable.cls.level.name.full()} {timetable.cls.name}"
            assert len(timetable.table[day]) == timetable.cls.level.period_amount, f"Invalid amount of periods on {day} in {timetable.cls.level.name.full()} {timetable.cls.name}"
        
        return timetable


class Timetable:
    def __init__(
        self,
        cls: Class,
        class_levels: dict[ID, ClassLevel],
        gen_data: GeneratingData
    ):
        self.cls = cls
        self.gen_data = gen_data
        self.class_levels = class_levels

        self.table: dict[
            str,
            list[Subject | CombinedSubject | BreakPeriod | FreePeriod]
        ] = {
            d: [
                BreakPeriod()
                if i + 1 == cls.level.break_period
                else FreePeriod()
                for i in range(cls.level.period_amount)
            ]
            for d in cls.level.weekdays
        }

        self.table_remains: list[Subject | CombinedSubject] = []

        self._log_data: dict = {}

        self._rebuild_remains()

    # ---------------------------------------------------------
    # BASIC HELPERS
    # ---------------------------------------------------------

    @staticmethod
    def _has_teacher(subject):
        if isinstance(subject, Subject):
            return subject.teacher is not None

        return any(s.teacher is not None for s in subject.subjects)

    @staticmethod
    def _teacher_ids(subject) -> set:
        if isinstance(subject, Subject):
            return (
                {subject.teacher.id}
                if subject.teacher is not None
                else set()
            )

        return {
            s.teacher.id
            for s in subject.subjects
            if s.teacher is not None
        }

    def _get_occurrence(self, s_id):
        return self.cls.level.subjects_occurence.get(s_id)

    def _get_subject_positions(self, periods, s_id):
        return [
            i
            for i, period in enumerate(periods)
            if period.id == s_id
        ]

    def _record_rejection(self, s_id, day, p_index, reason):
        self._log_data.setdefault(s_id, []).append(
            ((day, p_index + 1), reason)
        )

    def _is_combined_pair(
        self,
        s_id,
        other_subject_id,
        other_class_level_id,
        other_class_id
    ):
        if self.cls.level.id != other_class_level_id:
            return False

        combined_subjects = self.gen_data.combined_subjects.get(
            self.cls.level.id,
            []
        )

        for subject_ids, class_ids in combined_subjects:
            if (
                s_id in subject_ids
                and other_subject_id in subject_ids
                and self.cls.id in class_ids
                and other_class_id in class_ids
            ):
                return True

        return False

    # ---------------------------------------------------------
    # TABLE REMAINS
    # ---------------------------------------------------------

    def _rebuild_remains(self):
        """
        Reconstructs the list of subjects that still need scheduling.

        This accounts for already occupied and locked periods.
        """

        scheduled_counts = {}

        for periods in self.table.values():
            for period in periods:
                if period.id not in (FreePeriod.id, BreakPeriod.id):
                    scheduled_counts[period.id] = (
                        scheduled_counts.get(period.id, 0) + 1
                    )

        remains = []

        for s_id, subject in self.cls.subjects.items():
            occurrence = self._get_occurrence(s_id)

            if occurrence is None:
                continue

            if not self._has_teacher(subject):
                continue

            remaining = max(
                0,
                occurrence.week_max - scheduled_counts.get(s_id, 0)
            )

            remains.extend([subject] * remaining)

        self.table_remains = remains

    def clear(self):
        """
        Clears unlocked timetable entries while preserving locked entries.
        Reconstructs table_remains accurately, including repeated subjects.
        """

        for day, periods in self.table.items():
            for i, subject in enumerate(periods):
                if subject.id in (FreePeriod.id, BreakPeriod.id):
                    continue

                locked_subject_id = self.cls.locked_subjects.get(
                    (day, i + 1)
                )

                if subject.id != locked_subject_id:
                    periods[i] = FreePeriod()

        self._rebuild_remains()
        self._log_data.clear()

    # ---------------------------------------------------------
    # SUBJECT ADJACENCY
    # ---------------------------------------------------------

    def _has_adjacent_subject(self, periods, s_id, p_index):
        return (
            (
                p_index > 0
                and periods[p_index - 1].id == s_id
            )
            or
            (
                p_index < len(periods) - 1
                and periods[p_index + 1].id == s_id
            )
        )

    def _get_consecutive_depth(self, periods, s_id, p_index, direction):
        """
        Counts consecutive FREE slots extending from a candidate position.

        direction:
            -1 = left
             1 = right
        """

        depth = 0
        index = p_index + direction

        while 0 <= index < len(periods):
            if periods[index].id != FreePeriod.id:
                break

            depth += 1
            index += direction

        return depth

    # ---------------------------------------------------------
    # TEACHER CLASH DETECTION
    # ---------------------------------------------------------

    def _validate_teacher_alignment(
        self,
        s_id,
        subject,
        day,
        p_index
    ):
        current_teacher_ids = self._teacher_ids(subject)

        if not current_teacher_ids:
            self._record_rejection(
                s_id, day, p_index,
                "Subject has no assigned teacher"
            )
            return False

        for class_level_id, class_level in self.class_levels.items():
            for other_cls in class_level.classes.values():

                if other_cls.id == self.cls.id:
                    continue

                other_timetable = getattr(
                    other_cls,
                    "timetable",
                    None
                )

                if other_timetable is None:
                    continue

                other_table = other_timetable.table

                if day not in other_table:
                    continue

                other_periods = other_table[day]

                if p_index >= len(other_periods):
                    continue

                other_subject = other_periods[p_index]

                if other_subject.id in (
                    FreePeriod.id,
                    BreakPeriod.id
                ):
                    continue

                other_teacher_ids = self._teacher_ids(other_subject)

                if not other_teacher_ids:
                    self._record_rejection(
                        s_id, day, p_index,
                        (
                            f"Other class {other_cls.name} has "
                            f"a subject without an assigned teacher"
                        )
                    )
                    return False

                is_clashing = bool(
                    current_teacher_ids & other_teacher_ids
                )

                is_combined = self._is_combined_pair(
                    s_id,
                    other_subject.id,
                    class_level_id,
                    other_cls.id
                )

                # A teacher clash is permitted only when the
                # subjects are explicitly configured as combined.
                if is_clashing != is_combined:

                    self._record_rejection(
                        s_id,
                        day,
                        p_index,
                        (
                            f"Teacher alignment error with "
                            f"{other_cls.level.name.full()} "
                            f"{other_cls.name}: "
                            f"{'combined subjects have no shared teacher' if is_combined else 'teacher is already occupied'}"
                        )
                    )

                    return False

        return True

    # ---------------------------------------------------------
    # PERIOD VALIDATION
    # ---------------------------------------------------------

    def _validate_period(
        self,
        s_id,
        subject,
        day,
        p_index
    ):
        if day not in self.table:
            self._record_rejection(
                s_id, day, p_index,
                "Day does not exist in timetable"
            )
            return False

        periods = self.table[day]

        if not 0 <= p_index < len(periods):
            self._record_rejection(
                s_id, day, p_index,
                "Period out of table range"
            )
            return False

        period = periods[p_index]

        if period.id == BreakPeriod.id:
            self._record_rejection(
                s_id, day, p_index,
                "Break period"
            )
            return False

        if period.id != FreePeriod.id:
            self._record_rejection(
                s_id, day, p_index,
                f"Period is occupied by {period.name}"
            )
            return False

        occurrence = self._get_occurrence(s_id)

        if occurrence is None:
            self._record_rejection(
                s_id, day, p_index,
                "Subject occurrence settings not found"
            )
            return False

        subject_positions = self._get_subject_positions(
            periods, s_id
        )

        if len(subject_positions) >= occurrence.day_max:
            self._record_rejection(
                s_id, day, p_index,
                f"Per day maximum reached: {len(subject_positions)}"
            )
            return False

        # If the subject already occurs on this day, another
        # occurrence must be directly adjacent to an existing one.
        if (
            subject_positions
            and not self._has_adjacent_subject(
                periods, s_id, p_index
            )
        ):
            self._record_rejection(
                s_id, day, p_index,
                "Period island"
            )
            return False

        return True

    # ---------------------------------------------------------
    # PERIOD SCORING
    # ---------------------------------------------------------

    def _period_score(
        self,
        s_id: ID,
        day: str,
        period: Subject | CombinedSubject | FreePeriod | BreakPeriod,
        p_index: int,
        l_operate: int = False,
        r_operate: int = False,
        default_score=-50
    ):
        """
        Calculates the suitability of placing a subject in a period.

        Returns:
            float: Candidate score.
            -math.inf: Candidate is invalid.

        Higher scores indicate more desirable positions.

        l_operate and r_operate are retained for compatibility
        with any existing external calls. Recursive scoring has
        been removed.
        """

        self._log_data.setdefault(s_id, [])

        subject = self.cls.subjects.get(s_id)

        if subject is None:
            self._record_rejection(
                s_id, day, p_index,
                "Subject does not exist in this class"
            )
            return -math.inf

        if not self._validate_period(
            s_id, subject, day, p_index
        ):
            return -math.inf

        periods = self.table[day]

        occurrence = self._get_occurrence(s_id)

        day_max = occurrence.day_max

        subject_positions = self._get_subject_positions(
            periods, s_id
        )

        subject_count = len(subject_positions)

        # -----------------------------------------------------
        # TEACHER AND COMBINED-SUBJECT VALIDATION
        # -----------------------------------------------------

        if not self._validate_teacher_alignment(
            s_id,
            subject,
            day,
            p_index
        ):
            return -math.inf

        # -----------------------------------------------------
        # BASE SCORE
        # -----------------------------------------------------

        score = default_score

        clump_weight = (
            self.gen_data.subject_clumping_weights
            .get(self.cls.id, {})
            .get(s_id, {})
            .get(day, 1)
            or 0
        )

        day_weight, period_proclivity = (
            self.gen_data.subject_positioning_weights
            .get(self.cls.id, {})
            .get(s_id, {})
            .get(day, (None, None))
        )

        period_amount = len(periods)

        if period_amount == 0:
            return -math.inf

        # -----------------------------------------------------
        # CLUMPING AND ADJACENCY
        # -----------------------------------------------------

        left_existing = 0
        right_existing = 0

        i = p_index - 1

        while i >= 0 and periods[i].id == s_id:
            left_existing += 1
            i -= 1

        i = p_index + 1

        while i < period_amount and periods[i].id == s_id:
            right_existing += 1
            i += 1

        left_depth = self._get_consecutive_depth(
            periods, s_id, p_index, -1
        )

        right_depth = self._get_consecutive_depth(
            periods, s_id, p_index, 1
        )

        remaining_day_capacity = max(
            0, day_max - subject_count
        )

        score += (
            left_existing * remaining_day_capacity * 20
        )

        score += (
            right_existing * remaining_day_capacity * 20
        )

        score += (
            (
                (
                    (left_depth + right_depth) / day_max
                ) * 2 - 1
            )
            * clump_weight
            * 15
        )

        # Preserve the preference against isolated placements.
        if not left_existing and not right_existing:
            score -= 20

        # -----------------------------------------------------
        # POSITIONING WEIGHTS
        # -----------------------------------------------------

        score += (day_weight or 0) * 10

        if period_proclivity:
            score += (
                1
                - (
                    abs(
                        period_proclivity - (p_index + 1)
                    ) / period_amount
                )
            ) * 10

        # Earlier periods receive a slightly higher preference.
        score += (
            1 - (p_index / period_amount)
        ) * 20

        # -----------------------------------------------------
        # CONSECUTIVE SUBJECT PREFERENCE
        # -----------------------------------------------------

        if subject_positions:

            nearest_distance = min(
                abs(p_index - i)
                for i in subject_positions
            )

            score += (
                1 - nearest_distance / period_amount
            ) * 20

            # Reward placement next to the existing subject block.
            if left_existing or right_existing:
                score += 2

        return score

    # ---------------------------------------------------------
    # ALL PERIOD SCORES
    # ---------------------------------------------------------

    def _sps(self, s_id: ID):
        period_scores: dict[
            str,
            list[int | float]
        ] = {
            day: []
            for day in self.cls.level.weekdays
        }

        for day, periods in self.table.items():

            for p_index, period in enumerate(periods):

                if period.id == FreePeriod.id:
                    score = self._period_score(
                        s_id,
                        day,
                        period,
                        p_index
                    )
                else:
                    score = -math.inf

                period_scores[day].append(score)

        return period_scores

    # ---------------------------------------------------------
    # GENERATION
    # ---------------------------------------------------------

    def _generate_in_place(self, ui_timetable=None):
        """
        Internal generation routine.

        This operates on a temporary Timetable instance when
        called through generate().
        """

        free_periods = sum(
            period.id == FreePeriod.id
            for periods in self.table.values()
            for period in periods
        )

        if free_periods < len(self.table_remains):
            raise TimetableGeneratorError(
                f"Not enough free periods in "
                f"{self.cls.level.name.full()} {self.cls.name}.\n\n"
                f"Free periods: {free_periods}\n"
                f"Subjects remaining: {len(self.table_remains)}"
            )

        if self.cls.id not in self.gen_data.randomize:
            self.gen_data.randomize[self.cls.id] = False

        if self.gen_data.randomize[self.cls.id]:

            random.shuffle(self.table_remains)

        else:

            self.table_remains.sort(
                key=lambda s: (
                    self.cls.level.subjects_occurence[s.id].week_max
                    * self.cls.level.subjects_occurence[s.id].day_max
                    +
                    (
                        self.cls.id
                        in self.gen_data.subject_positioning_weights
                        and s.id
                        in self.gen_data.subject_positioning_weights[
                            self.cls.id
                        ]
                    ) * 3
                ),
                reverse=True
            )

        for subject in self.table_remains.copy():

            scores = self._sps(subject.id)

            selected_period = None
            max_score = -math.inf

            for day, day_scores in scores.items():

                if not day_scores:
                    continue

                day_max_score = max(day_scores)

                if day_max_score > max_score:
                    max_score = day_max_score

                    selected_period = (
                        day,
                        day_scores.index(day_max_score)
                    )

            if selected_period is None or max_score == -math.inf:

                diagnostics = self._log_data.get(
                    subject.id, []
                )

                diagnostic_text = "\n".join(
                    f"  - {day}, Period {period}: {reason}"
                    for (day, period), reason in diagnostics
                )

                raise TimetableGeneratorError(
                    f"Error generating the "
                    f"{self.cls.level.name.full()} "
                    f"{self.cls.name} timetable.\n\n"
                    f"Subject: {subject.name.full()}\n\n"
                    f"Occurrences remaining: "
                    f"{self.table_remains.count(subject)}\n\n"
                    f"Generation diagnostics:\n"
                    f"{diagnostic_text or 'No valid candidate periods found.'}\n\n"
                    "Try:\n"
                    "1. Changing some generation parameters.\n"
                    "2. Unlocking some subjects in this or other classes.\n"
                    "3. Generating related classes together.\n"
                    "4. Removing some existing timetable entries.\n"
                    "5. Randomizing the generation order.\n"
                    "6. Performing a 'Generating New' action."
                )

            day, index = selected_period

            if self.table[day][index].id != FreePeriod.id:
                raise TimetableGeneratorError(
                    f"Selected period on {day}, Period {index + 1} "
                    f"is no longer available."
                )

            self.table[day][index] = self.cls.subjects[
                subject.id
            ]

            self.table_remains.remove(subject)

    def generate(self, ui_timetable=None):
        """
        Transactional timetable generation.

        The original timetable is only modified after successful
        generation. Failed generation leaves the original timetable
        unchanged.
        """

        worker = copy.copy(self)

        worker.table = {
            day: periods.copy()
            for day, periods in self.table.items()
        }

        worker.table_remains = self.table_remains.copy()
        worker._log_data = {}

        try:

            worker._generate_in_place()

        except Exception:

            self._log_data = worker._log_data

            raise

        # Commit only after successful generation.
        old_table = self.table

        self.table = worker.table
        self.table_remains = worker.table_remains
        self._log_data = worker._log_data

        # Update the UI only after the generation succeeds.
        if ui_timetable is not None:

            for day, periods in self.table.items():

                old_periods = old_table.get(day, [])

                for index, subject in enumerate(periods):

                    if (
                        subject.id not in (
                            FreePeriod.id,
                            BreakPeriod.id
                        )
                        and (
                            index >= len(old_periods)
                            or old_periods[index].id != subject.id
                        )
                    ):
                        ui_timetable.visual_add_to_timetable_signal.emit(
                            subject.id,
                            day,
                            index + 1
                        )

    # ---------------------------------------------------------
    # SCRAMBLE
    # ---------------------------------------------------------

    def scramble(self, ui_timetable=None):

        timetable_points = []

        for day, periods in self.table.items():

            for i, subject in enumerate(periods):

                if subject.id != FreePeriod.id:
                    continue

                if self.cls.locked_subjects.get(
                    (day, i + 1)
                ) is not None:
                    continue

                timetable_points.append((day, i))

        random.shuffle(self.table_remains)
        random.shuffle(timetable_points)

        placed = min(
            len(self.table_remains),
            len(timetable_points)
        )

        for i in range(placed):

            day, period_index = timetable_points[i]

            subject = self.table_remains[i]

            self.table[day][period_index] = (
                self.cls.subjects[subject.id]
            )

            if ui_timetable is not None:
                ui_timetable.visual_add_to_timetable_signal.emit(
                    subject.id,
                    day,
                    period_index + 1
                )

        self.table_remains = self.table_remains[placed:]

    # ---------------------------------------------------------
    # TEMPLATE EXPORT
    # ---------------------------------------------------------

    def template(self):
        day_sep = " . "

        ttbl_template = day_sep.join([
            ",".join([
                (
                    str(
                        list(self.cls.subjects).index(
                            periods[i].id
                        ) + 1
                    )
                    if periods[i].id not in (
                        BreakPeriod.id,
                        FreePeriod.id
                    )
                    else (
                        "~"
                        if periods[i].id == BreakPeriod.id
                        else ""
                    )
                )
                for i in range(
                    next(
                        (
                            len(periods) - i
                            for i, s in enumerate(reversed(periods))
                            if (
                                s.id != FreePeriod.id
                                and len(periods) - i
                                != self.cls.level.break_period
                            )
                        ),
                        0
                    )
                )
            ])
            if any(
                s.id not in (
                    FreePeriod.id,
                    BreakPeriod.id
                )
                for s in periods
            )
            else ""
            for periods in self.table.values()
            if any(
                s.id not in (
                    FreePeriod.id,
                    BreakPeriod.id
                )
                for s in periods
            )
        ])

        return (
            ttbl_template
            if ttbl_template.replace(day_sep, "").strip()
            else ""
        )

    # ---------------------------------------------------------
    # TEMPLATE IMPORT
    # ---------------------------------------------------------

    @staticmethod
    def from_template(
        template: str,
        cls: Class,
        school
    ):

        timetable = Timetable(
            cls,
            school.class_levels,
            school.gen_data
        )

        for day_index, day_template in enumerate(
            template.split(".")
        ):

            if day_index >= len(timetable.cls.level.weekdays):
                raise ValueError(
                    "Template contains more days than the class timetable."
                )

            day = timetable.cls.level.weekdays[day_index]

            ttbl_content = day_template.strip().split(",")

            if (
                len(ttbl_content) > timetable.cls.level.break_period
                or "~" in day_template
            ):
                timetable.table[day][
                    timetable.cls.level.break_period - 1
                ] = FreePeriod()

            for p_index, s_index in enumerate(ttbl_content):

                if p_index >= len(timetable.table[day]):
                    raise ValueError(
                        f"Too many periods in the {day} template."
                    )

                s_index_text = s_index.strip()

                if not s_index_text:
                    continue

                if s_index_text == "~":

                    timetable.table[day][p_index] = BreakPeriod()

                else:

                    subject_index = int(s_index_text) - 1

                    subjects = list(cls.subjects.values())

                    if not 0 <= subject_index < len(subjects):
                        raise ValueError(
                            f"Invalid subject index {s_index_text} "
                            f"in the {day} template."
                        )

                    subject = subjects[subject_index]

                    if subject not in timetable.table_remains:
                        raise ValueError(
                            f"Subject {subject.name.full()} "
                            f"occurs more times than permitted."
                        )

                    timetable.table[day][p_index] = subject

                    timetable.table_remains.remove(subject)

            if sum(
                s.id == BreakPeriod.id
                for s in timetable.table[day]
            ) > 1:
                raise ValueError(
                    f"Multiple break periods on {day} in "
                    f"{cls.level.name.full()} {cls.name}."
                )

        return timetable




class TimetableGeneratorError(Exception):
    pass
