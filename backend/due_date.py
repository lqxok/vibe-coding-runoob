from datetime import date, datetime, time
import re
from typing import Optional


DUE_DATE_PATTERN = re.compile(
    r"(?P<date>\d{4}-\d{2}-\d{2})(?: (?P<hour>\d{2}):(?P<minute>\d{2}))?"
)


def validate_due_date(value: object) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, datetime):
        if value.second or value.microsecond or value.tzinfo is not None:
            raise ValueError("dueDate time must use local YYYY-MM-DD HH:mm format")
        return value.strftime("%Y-%m-%d %H:%M")
    if isinstance(value, date):
        return value.isoformat()
    if not isinstance(value, str):
        raise ValueError("dueDate must use YYYY-MM-DD or YYYY-MM-DD HH:mm format or be null")

    match = DUE_DATE_PATTERN.fullmatch(value)
    if match is None:
        raise ValueError(
            "dueDate must use YYYY-MM-DD or YYYY-MM-DD HH:mm format or be null"
        )
    try:
        date.fromisoformat(match.group("date"))
    except ValueError as error:
        raise ValueError("dueDate must be a valid calendar date") from error

    hour = match.group("hour")
    minute = match.group("minute")
    if hour is not None and minute is not None:
        try:
            time(int(hour), int(minute))
        except ValueError as error:
            raise ValueError("dueDate time must be a valid 24-hour time") from error
    return value
