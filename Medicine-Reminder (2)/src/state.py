"""Observable application actions; screens never touch SQLite or notification APIs."""
import logging
import uuid
from datetime import date, datetime, timedelta

import flet as ft
import flet_notifications as ftn
from localization import tr
from models import Reminder, User
from storage import Storage
from services.notifications import ReminderNotifications

log = logging.getLogger('app.state')
StateContext = ft.create_context(None)
REMEMBER_KEY = 'medicine_reminder.remembered_user'

@ft.observable
class AppState:
    def __init__(self, storage: Storage, notifications: ftn.Notifications, prefs: ft.SharedPreferences):
        self._storage, self._notifications, self._prefs = storage, notifications, prefs
        self._web = ft.context.page.web
        self._scheduler = ReminderNotifications(notifications, self._web)
        self.loading = True
        self.users: list[User] = []
        self.active_user: User | None = None
        self.reminders: list[Reminder] = []
        self.settings = {'language':'en','notifications':True,'voice':False}
        self.taken_ids: set[str] = set()
        self.completed = 0
        self.message = ''
        self._exact_alarms = False
        self._pending_actions: list[str] = []

    @property
    def language(self):
        return self.settings['language']

    async def load(self):
        try:
            await self._storage.open()
            self.users = self._storage.users()
            remembered = await self._prefs.get(REMEMBER_KEY)
            if remembered:
                self.active_user = next((u for u in self.users if u.id == remembered), None)
            if self.active_user:
                await self._load_user_data()
                await self.schedule_all()
                await self._process_pending_actions()
        except Exception:
            log.exception('App data could not be loaded')
            self.message = 'Unable to open local medicine database.'
        finally:
            self.loading = False

    async def _load_user_data(self):
        if not self.active_user:
            return
        self.settings = self._storage.settings_for(self.active_user.id)
        self.reminders = self._storage.reminders_for(self.active_user.id)
        self.taken_ids = self._storage.taken_today(self.active_user.id)
        self.completed = self._storage.completed_count(self.active_user.id)

    async def login(self, username: str, password: str):
        user = self._storage.verify(username, password)
        if not user:
            return False, tr(self.language, 'invalid_login')
        self.active_user = user
        await self._prefs.set(REMEMBER_KEY, user.id)
        await self._load_user_data()
        await self.schedule_all()
        await self._process_pending_actions()
        return True, ''

    async def add_user(self, username: str, password: str):
        if not username.strip() or len(password) < 6:
            return False, tr(self.language, 'required')
        if any(u.username.casefold() == username.strip().casefold() for u in self.users):
            return False, tr(self.language, 'user_exists')
        user_id = uuid.uuid4().hex
        try:
            self._storage.add_user(user_id, username, password)
        except Exception:
            log.exception('Could not create profile')
            return False, tr(self.language, 'user_exists')
        self.users = self._storage.users()
        return await self.login(username, password)

    async def guest_login(self):
        user = next((u for u in self.users if u.id == 'guest'), None)
        if not user:
            self._storage.add_guest()
            self.users = self._storage.users()
            user = next(u for u in self.users if u.id == 'guest')
        self.active_user = user
        await self._prefs.remove(REMEMBER_KEY)
        await self._load_user_data()
        await self._process_pending_actions()
        return True

    async def forget_login(self):
        await self._prefs.remove(REMEMBER_KEY)

    async def logout(self):
        self.active_user = None
        self.reminders = []
        self.taken_ids = set()
        await self._prefs.remove(REMEMBER_KEY)

    async def set_setting(self, key: str, value):
        if not self.active_user:
            return
        settings = dict(self.settings)
        settings[key] = value
        self.settings = settings
        self._storage.save_settings(self.active_user.id, settings)
        if key == 'notifications' and value:
            await self.request_notification_permission()
            await self.schedule_all()
        elif key == 'notifications' and not value:
            await self._notifications.cancel_all_pending()
        elif key == 'language':
            await self.schedule_all()

    async def request_notification_permission(self):
        try:
            allowed = await self._notifications.request_permissions()
            if not allowed:
                self.message = tr(self.language, 'permission_denied')
            return allowed
        except Exception:
            log.exception('Notification permission request failed')
            self.message = tr(self.language, 'permission_denied')
            return False

    async def test_notification(self):
        if not self.settings['notifications']:
            return False, tr(self.language, 'notif_off')
        try:
            allowed = await self._notifications.request_permissions()
            if not allowed:
                return False, tr(self.language, 'permission_denied')
            await self._notifications.show(id=771001, title=tr(self.language,'notification_title'), body=tr(self.language,'test_body'))
            return True, tr(self.language,'test_success')
        except Exception:
            log.exception('Test notification failed')
            return False, tr(self.language,'permission_denied')

    async def request_exact_alarm_access(self):
        try:
            self._scheduler.exact_alarms = await self._scheduler.request_exact_access()
            await self.schedule_all()
            return self._scheduler.exact_alarms, tr(self.language,'exact_enabled' if self._scheduler.exact_alarms else ('exact_unavailable' if self._web else 'exact_denied'))
        except Exception:
            log.exception('Exact alarm authorization check failed')
            return False, tr(self.language,'exact_denied')

    async def test_voice(self):
        # Python/Flet notification extension has no system Android TTS call.
        return False, tr(self.language, 'voice_unavailable')

    async def save_reminder(self, fields: dict, reminder_id: str | None = None):
        if not self.active_user:
            return False, tr(self.language, 'invalid_login')
        try:
            date.fromisoformat(fields['start_date'].strip())
            datetime.strptime(fields['time'].strip(), '%H:%M')
            if fields['repeat']=='custom' and not fields.get('custom_days','').strip():
                raise ValueError
            if not fields['medicine'].strip() or not fields['dosage'].strip():
                raise ValueError
        except (ValueError, KeyError):
            return False, tr(self.language, 'required')
        old = next((r for r in self.reminders if r.id == reminder_id), None)
        record = Reminder(reminder_id or uuid.uuid4().hex, self.active_user.id,
                          fields['medicine'].strip(), fields['dosage'].strip(), fields['start_date'].strip(),
                          fields['time'].strip(), fields['repeat'], fields.get('custom_days','').strip(),
                          fields.get('notes','').strip(), True, old.snooze_until if old else '')
        self._storage.save_reminder(record)
        self.reminders = self._storage.reminders_for(self.active_user.id)
        await self.schedule_all()
        return True, tr(self.language,'reminder_saved')

    async def delete_reminder(self, reminder_id: str):
        self._storage.delete_reminder(reminder_id)
        self.reminders = self._storage.reminders_for(self.active_user.id)
        await self._scheduler.cancel_reminder(reminder_id)

    async def mark_taken(self, reminder_id: str):
        reminder = next((r for r in self.reminders if r.id == reminder_id), None)
        self._storage.record(self.active_user.id, reminder_id, 'taken')
        self.taken_ids = self._storage.taken_today(self.active_user.id)
        self.completed = self._storage.completed_count(self.active_user.id)
        if reminder and reminder.repeat == 'once':
            await self._scheduler.cancel_reminder(reminder_id)

    async def snooze(self, reminder_id: str):
        reminder = next((r for r in self.reminders if r.id == reminder_id), None)
        if not reminder:
            return
        until = datetime.now() + timedelta(minutes=5)
        self._storage.record(self.active_user.id, reminder_id, 'snooze')
        changed = Reminder(**(reminder.__dict__ | {'snooze_until':until.isoformat()}))
        self._storage.save_reminder(changed)
        self.reminders = self._storage.reminders_for(self.active_user.id)
        await self._scheduler.schedule_snooze(reminder,self.active_user.id,self.language,until)

    async def update_profile(self, display_name: str, notes: str):
        self._storage.update_profile(self.active_user.id, display_name, notes)
        self.active_user = User(self.active_user.id, self.active_user.username, display_name.strip(), notes.strip())

    async def change_password(self, password: str):
        if len(password) < 6:
            return False, tr(self.language, 'required')
        self._storage.change_password(self.active_user.id, password)
        return True, tr(self.language, 'password_changed')

    async def delete_account(self):
        if self.active_user and self.active_user.id != 'guest':
            self._storage.delete_user(self.active_user.id)
            self.users = self._storage.users()
        elif self.active_user and self.active_user.id == 'guest':
            self._storage.delete_guest_data()
        await self._notifications.cancel_all_pending()
        await self.logout()

    async def handle_notification_action(self, event):
        action_id = event.action_id
        if not self.active_user:
            self._pending_actions.append(action_id)
            return
        await self._apply_notification_action(action_id)

    async def _process_pending_actions(self):
        actions,self._pending_actions=self._pending_actions,[]
        for action_id in actions:
            await self._apply_notification_action(action_id)

    async def _apply_notification_action(self, action_id: str):
        action,separator,reminder_id=action_id.partition(':')
        if not separator or not any(item.id==reminder_id for item in self.reminders):
            return
        if action=='taken':
            await self.mark_taken(reminder_id)
        elif action=='snooze':
            await self.snooze(reminder_id)

    async def schedule_all(self):
        await self._scheduler.schedule_all(
            self.active_user.id if self.active_user else None,
            self.reminders,self.taken_ids,self.settings,self.language)
