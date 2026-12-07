"""Small immutable records shared by storage, state, and the screens."""
from dataclasses import dataclass

@dataclass(frozen=True)
class User:
    id: str
    username: str
    display_name: str
    profile_notes: str = ""

@dataclass(frozen=True)
class Reminder:
    id: str
    user_id: str
    medicine: str
    dosage: str
    start_date: str
    time: str
    repeat: str
    custom_days: str = ""
    notes: str = ""
    active: bool = True
    snooze_until: str = ""
