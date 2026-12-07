"""Android local-notification scheduling and action definitions."""
import hashlib
import logging
from datetime import date, datetime, time, timedelta

import flet_notifications as ftn
from localization import tr
from models import Reminder

log = logging.getLogger('app.services.notifications')

class ReminderNotifications:
    def __init__(self, notifications: ftn.Notifications, web: bool):
        self.api = notifications
        self.web = web
        self.exact_alarms = False

    async def request_exact_access(self):
        if self.web:
            return False
        self.exact_alarms = await self.api.can_schedule_exact_alarms()
        if not self.exact_alarms:
            await self.api.request_exact_alarm_permission()
            self.exact_alarms = await self.api.can_schedule_exact_alarms()
        return self.exact_alarms

    async def cancel_reminder(self, reminder_id: str):
        # A reminder may have a main alert, snooze, and one notification per custom weekday.
        for suffix in ['main','snooze',*(f'day{i}' for i in range(7))]:
            try:
                await self.api.cancel(id=_notification_id(reminder_id+suffix))
            except Exception:
                log.debug('No pending notification for %s/%s', reminder_id, suffix)

    async def schedule_snooze(self, reminder: Reminder, user_id: str, language: str, when: datetime):
        if self.web:
            return
        if reminder.repeat == 'once':
            try:
                await self.api.cancel(id=_notification_id(reminder.id+'main'))
            except Exception:
                pass
        await self._schedule(reminder,user_id,language,when,'snooze')

    async def schedule_all(self, user_id: str | None, reminders: list[Reminder], taken_ids: set[str], settings: dict, language: str):
        if not user_id or not settings['notifications'] or self.web:
            return
        try:
            await self.api.cancel_all_pending()
            self.exact_alarms = await self.api.can_schedule_exact_alarms()
            for item in reminders:
                if item.id in taken_ids:
                    continue
                if item.snooze_until:
                    snooze_at=datetime.fromisoformat(item.snooze_until)
                    if snooze_at>datetime.now():
                        await self._schedule(item,user_id,language,snooze_at,'snooze')
                        continue
                if item.repeat=='custom':
                    for weekday in _custom_weekdays(item.custom_days):
                        await self._schedule(item,user_id,language,_next_time(item.start_date,item.time,weekday),f'day{weekday}',ftn.DateTimeComponents.DAY_OF_WEEK_AND_TIME)
                    continue
                recurring={'daily':ftn.DateTimeComponents.TIME,'weekly':ftn.DateTimeComponents.DAY_OF_WEEK_AND_TIME}.get(item.repeat)
                weekday=date.fromisoformat(item.start_date).weekday() if recurring==ftn.DateTimeComponents.DAY_OF_WEEK_AND_TIME else None
                when=datetime.combine(date.fromisoformat(item.start_date),time.fromisoformat(item.time)) if item.repeat=='once' else _next_time(item.start_date,item.time,weekday)
                await self._schedule(item,user_id,language,when,'main',recurring)
        except Exception:
            log.exception('Scheduling local medicine reminders failed')

    async def _schedule(self,item:Reminder,user_id:str,language:str,when:datetime,suffix='main',match=None):
        if self.web or when<=datetime.now():
            return
        actions=[ftn.NotificationAction(id=f'taken:{item.id}',title=tr(language,'taken')),
                 ftn.NotificationAction(id=f'snooze:{item.id}',title=tr(language,'snooze'))]
        options={'schedule_mode':ftn.AndroidScheduleMode.EXACT_ALLOW_WHILE_IDLE} if self.exact_alarms else {}
        await self.api.schedule(id=_notification_id(item.id+suffix),when=when,
            title=tr(language,'notification_title'),
            body=tr(language,'notification_body',medicine=item.medicine,dosage=item.dosage),
            payload=f'{user_id}:{item.id}',actions=actions,match_components=match,**options)

def _notification_id(value:str)->int:
    return int(hashlib.sha256(value.encode()).hexdigest()[:7],16)

def _custom_weekdays(value:str):
    names={'mon':0,'tue':1,'wed':2,'thu':3,'fri':4,'sat':5,'sun':6}
    return sorted({names[token.strip().lower()[:3]] for token in value.split(',') if token.strip().lower()[:3] in names})

def _next_time(start:str,hhmm:str,weekday:int|None=None):
    today,now=date.today(),datetime.now()
    start_day=date.fromisoformat(start)
    hour,minute=map(int,hhmm.split(':')[:2])
    candidate_day=max(today,start_day)
    if weekday is not None:
        candidate_day+=timedelta(days=(weekday-candidate_day.weekday())%7)
    candidate=datetime.combine(candidate_day,time(hour,minute))
    if candidate<=now and weekday is None:
        candidate+=timedelta(days=1)
    elif candidate<=now and weekday is not None:
        candidate+=timedelta(days=7)
    return candidate
