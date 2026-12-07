"""Create or update a medicine reminder."""
from datetime import date
import flet as ft
import theme
from components.feedback import show_message
from components.screen import Screen
from localization import tr
from state import StateContext

@ft.component
def ReminderFormScreen():
    state=ft.use_context(StateContext);page=ft.context.page;lang=state.language
    params=ft.use_route_params(); reminder_id=params.get('id')
    current=next((r for r in state.reminders if r.id==reminder_id),None)
    medicine,set_medicine=ft.use_state(current.medicine if current else '')
    dosage,set_dosage=ft.use_state(current.dosage if current else '')
    start,set_start=ft.use_state(current.start_date if current else date.today().isoformat())
    clock,set_clock=ft.use_state(current.time if current else '08:00')
    repeat,set_repeat=ft.use_state(current.repeat if current else 'daily')
    days,set_days=ft.use_state(current.custom_days if current else '')
    notes,set_notes=ft.use_state(current.notes if current else '')
    saving,set_saving=ft.use_state(False)

    async def save():
        set_saving(True)
        ok,message=await state.save_reminder({'medicine':medicine,'dosage':dosage,'start_date':start,'time':clock,'repeat':repeat,'custom_days':days,'notes':notes},reminder_id)
        set_saving(False)
        if ok:
            show_message(message);page.navigate('/')
        else:show_message(message)

    controls=[
        ft.TextField(label=tr(lang,'medicine'),value=medicine,autofocus=True,on_change=lambda e:set_medicine(e.control.value)),
        ft.TextField(label=tr(lang,'dosage'),value=dosage,on_change=lambda e:set_dosage(e.control.value)),
        ft.TextField(label=tr(lang,'start_date'),value=start,on_change=lambda e:set_start(e.control.value),hint_text='2026-07-20'),
        ft.TextField(label=tr(lang,'time'),value=clock,on_change=lambda e:set_clock(e.control.value),hint_text='08:30'),
        ft.Dropdown(label=tr(lang,'repeat'),value=repeat,expand=True,
            options=[ft.DropdownOption(key='once',text=tr(lang,'once')),ft.DropdownOption(key='daily',text=tr(lang,'daily')),ft.DropdownOption(key='weekly',text=tr(lang,'weekly')),ft.DropdownOption(key='custom',text=tr(lang,'custom'))],
            on_select=lambda e:set_repeat(e.control.value)),
    ]
    if repeat=='custom':
        controls.append(ft.TextField(label=tr(lang,'days'),value=days,hint_text=tr(lang,'custom_days_hint'),on_change=lambda e:set_days(e.control.value)))
    controls.extend([ft.TextField(label=tr(lang,'notes'),value=notes,multiline=True,min_lines=2,max_lines=4,on_change=lambda e:set_notes(e.control.value)),
        ft.FilledButton(tr(lang,'save'),icon=ft.Icons.SAVE,on_click=save,disabled=saving)])
    body=ft.Column(expand=True,scroll=ft.ScrollMode.AUTO,spacing=theme.Space.L,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,controls=controls)
    return Screen(tr(lang,'edit') if current else tr(lang,'add_reminder'),body,modal=True)
