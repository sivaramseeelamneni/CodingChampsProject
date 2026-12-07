"""Daily overview and reminder actions."""
from datetime import date, datetime
import asyncio
import flet as ft
import theme
from components.feedback import show_message
from components.screen import PrimaryAction, Screen
from localization import tr
from state import StateContext

@ft.component
def DashboardScreen():
    state = ft.use_context(StateContext)
    page = ft.context.page
    lang = state.language
    today = date.today()
    due = [r for r in state.reminders if _is_due(r, today)]
    confirming,set_confirming=ft.use_state(None)
    pending = [r for r in due if r.id not in state.taken_ids and _status(r) == 'pending']
    missed = [r for r in due if r.id not in state.taken_ids and _status(r) == 'missed']

    def add():
        page.navigate('/reminders/new')

    def confirm_delete(reminder):
        set_confirming(reminder)

    async def do_delete():
        if confirming:
            await state.delete_reminder(confirming.id)
            set_confirming(None)
            show_message(tr(lang,'deleted_message'))

    ft.use_dialog(ft.AlertDialog(title=ft.Text(tr(lang,'delete')),
        content=ft.Text(f"{tr(lang,'delete')} {confirming.medicine}?"),
        actions=[ft.TextButton(tr(lang,'cancel'),on_click=lambda:set_confirming(None)),
                 ft.FilledButton(tr(lang,'delete'),on_click=do_delete)]) if confirming else None)

    stats = [
        _stat(tr(lang,'total'),len(due),theme.PALE_BLUE,ft.Icons.MEDICATION),
        _stat(tr(lang,'pending'),len(pending),theme.PALE_BLUE,ft.Icons.SCHEDULE),
        _stat(tr(lang,'completed'),len([r for r in due if r.id in state.taken_ids]),theme.PALE_TEAL,ft.Icons.CHECK_CIRCLE),
        _stat(tr(lang,'missed'),len(missed),theme.PALE_BLUE,ft.Icons.ALARM),
    ]
    cards = []
    for reminder in sorted(due,key=lambda r:r.time):
        is_taken = reminder.id in state.taken_ids
        status = tr(lang,'completed') if is_taken else tr(lang,'missed' if _status(reminder)=='missed' else 'pending')
        shown_time = reminder.time
        if reminder.snooze_until:
            try:
                if datetime.fromisoformat(reminder.snooze_until)>datetime.now():
                    shown_time = datetime.fromisoformat(reminder.snooze_until).strftime('%H:%M')
            except ValueError:
                pass
        actions = []
        if not is_taken:
            actions = [ft.FilledButton(tr(lang,'taken'),icon=ft.Icons.CHECK,on_click=lambda e,r=reminder:asyncio.create_task(_taken(state,r,lang))),
                        ft.OutlinedButton(tr(lang,'snooze'),icon=ft.Icons.SNOOZE,on_click=lambda e,r=reminder:asyncio.create_task(_snooze(state,r,lang)))]
        cards.append(ft.Container(padding=theme.Space.L, border_radius=theme.Radius.M,
            bgcolor=ft.Colors.WHITE, border=ft.Border.all(1,theme.PALE_BLUE),
            content=ft.Column(spacing=theme.Space.M, controls=[
                ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[
                    ft.Column(tight=True, spacing=theme.Space.XS, controls=[
                        ft.Text(reminder.medicine,theme_style=theme.Text.TITLE,weight=ft.FontWeight.BOLD,color=theme.NAVY),
                        ft.Text(reminder.dosage,color=ft.Colors.ON_SURFACE_VARIANT),
                    ]),
                    ft.Column(tight=True,horizontal_alignment=ft.CrossAxisAlignment.END,controls=[
                        ft.Text(shown_time,theme_style=theme.Text.TITLE,weight=ft.FontWeight.BOLD,color=theme.SEED),
                        ft.Text(status,color=theme.TEAL if is_taken else (ft.Colors.ERROR if _status(reminder)=='missed' else ft.Colors.ON_SURFACE_VARIANT)),
                    ]),
                ]),
                ft.Row(wrap=True,spacing=theme.Space.S,controls=actions + [
                    ft.IconButton(ft.Icons.EDIT_OUTLINED,tooltip=tr(lang,'edit'),on_click=lambda e,r=reminder:page.navigate(f'/reminders/{r.id}/edit')),
                    ft.IconButton(ft.Icons.DELETE_OUTLINE,tooltip=tr(lang,'delete'),icon_color=ft.Colors.ERROR,on_click=lambda e,r=reminder:confirm_delete(r)),
                ]),
            ])))

    body = ft.Column(expand=True,scroll=ft.ScrollMode.AUTO,spacing=theme.Space.L,controls=[
        ft.Container(padding=theme.Space.L,border_radius=theme.Radius.M,bgcolor=theme.PALE_BLUE,
            content=ft.Column(tight=True,spacing=theme.Space.XS,controls=[
                ft.Text(tr(lang,'subtitle'),theme_style=theme.Text.TITLE,weight=ft.FontWeight.BOLD,color=theme.NAVY),
                ft.Text(today.strftime('%A, %d %B %Y'),color=ft.Colors.ON_SURFACE_VARIANT),
            ])),
        ft.Column(spacing=theme.Space.S,controls=[ft.Row(spacing=theme.Space.S,controls=stats[:2]),ft.Row(spacing=theme.Space.S,controls=stats[2:])]),
        ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN,controls=[ft.Text(tr(lang,'today'),theme_style=theme.Text.TITLE,weight=ft.FontWeight.BOLD,color=theme.NAVY),ft.TextButton(tr(lang,'add_reminder'),icon=ft.Icons.ADD,on_click=add)]),
        *(cards or [ft.Container(padding=theme.Space.XL,border_radius=theme.Radius.M,bgcolor=theme.PALE_BLUE,
            content=ft.Column(tight=True,horizontal_alignment=ft.CrossAxisAlignment.CENTER,controls=[ft.Icon(ft.Icons.EVENT_AVAILABLE,size=36,color=theme.SEED),ft.Text(tr(lang,'empty'),text_align=ft.TextAlign.CENTER)]))]),
    ])
    return Screen(tr(lang,'dashboard'),body,tab='/',primary=PrimaryAction(tr(lang,'add_reminder'),ft.Icons.ADD,add))

def _stat(label, value, color, icon):
    return ft.Container(expand=True,min_width=135,padding=theme.Space.M,border_radius=theme.Radius.M,bgcolor=color,
        content=ft.Column(tight=True,spacing=theme.Space.XS,controls=[ft.Icon(icon,color=theme.SEED),ft.Text(str(value),theme_style=theme.Text.DISPLAY,weight=ft.FontWeight.BOLD,color=theme.NAVY),ft.Text(label,color=ft.Colors.ON_SURFACE_VARIANT)]))

def _is_due(reminder, today):
    start=date.fromisoformat(reminder.start_date)
    if today<start:return False
    if reminder.repeat=='once':return today==start
    if reminder.repeat=='daily':return True
    if reminder.repeat=='weekly':return today.weekday()==start.weekday()
    days={x.strip().lower()[:3] for x in reminder.custom_days.split(',') if x.strip()}
    return today.strftime('%a').lower()[:3] in days

def _status(reminder):
    scheduled=datetime.combine(date.today(),datetime.strptime(reminder.time,'%H:%M').time())
    if reminder.snooze_until:
        try:
            snooze=datetime.fromisoformat(reminder.snooze_until)
            if snooze>datetime.now():scheduled=snooze
        except ValueError:pass
    return 'missed' if scheduled<datetime.now() else 'pending'

async def _taken(state,reminder,lang):
    await state.mark_taken(reminder.id);show_message(tr(lang,'taken_message'))

async def _snooze(state,reminder,lang):
    await state.snooze(reminder.id);show_message(tr(lang,'snoozed_message'))
