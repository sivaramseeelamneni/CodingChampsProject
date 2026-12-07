"""Language, notification preferences and account controls."""
import asyncio
import flet as ft
import theme
from components.feedback import show_message
from components.screen import Screen
from localization import tr
from state import StateContext

async def _exact_access(state,lang):
    _,message=await state.request_exact_alarm_access()
    show_message(message)

@ft.component
def SettingsScreen():
    state=ft.use_context(StateContext);page=ft.context.page;lang=state.language
    new_password,set_new_password=ft.use_state('')
    dialog,set_dialog=ft.use_state('')

    async def test_notification():
        ok,message=await state.test_notification();show_message(message)

    async def change_password():
        ok,message=await state.change_password(new_password)
        set_dialog('');set_new_password('');show_message(message)

    async def delete_account():
        await state.delete_account();set_dialog('');page.navigate('/login')

    ft.use_dialog(
        ft.AlertDialog(title=ft.Text(tr(lang,'change_password')),
            content=ft.TextField(label=tr(lang,'password_new'),password=True,can_reveal_password=True,
                value=new_password,on_change=lambda e:set_new_password(e.control.value)),
            actions=[ft.TextButton(tr(lang,'cancel'),on_click=lambda:set_dialog('')),
                     ft.FilledButton(tr(lang,'confirm'),on_click=change_password)])
        if dialog=='password' else
        ft.AlertDialog(title=ft.Text(tr(lang,'delete_account')),
            content=ft.Text(tr(lang,'account_confirm')),
            actions=[ft.TextButton(tr(lang,'cancel'),on_click=lambda:set_dialog('')),
                     ft.FilledButton(tr(lang,'delete_account'),on_click=delete_account,bgcolor=ft.Colors.ERROR)])
        if dialog=='delete' else None)

    body=ft.Column(expand=True,scroll=ft.ScrollMode.AUTO,spacing=theme.Space.L,controls=[
        ft.Text(tr(lang,'language'),theme_style=theme.Text.TITLE,weight=ft.FontWeight.BOLD,color=theme.NAVY),
        ft.Dropdown(label=tr(lang,'language'),value=lang,expand=True,
            options=[ft.DropdownOption(key='en',text='English'),ft.DropdownOption(key='hi',text='हिन्दी'),ft.DropdownOption(key='te',text='తెలుగు')],
            on_select=lambda e:asyncio.create_task(state.set_setting('language',e.control.value))),
        ft.Container(padding=theme.Space.L,border_radius=theme.Radius.M,bgcolor=theme.PALE_BLUE,
            content=ft.Column(spacing=theme.Space.M,controls=[
                ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN,controls=[ft.Text(tr(lang,'notifications'),weight=ft.FontWeight.BOLD),
                    ft.Switch(value=state.settings['notifications'],on_change=lambda e:asyncio.create_task(state.set_setting('notifications',e.control.value)))]),
                ft.Text(tr(lang,'notification_actions'),theme_style=theme.Text.LABEL,color=ft.Colors.ON_SURFACE_VARIANT),
                ft.FilledButton(tr(lang,'test_notification'),icon=ft.Icons.NOTIFICATIONS_ACTIVE,on_click=test_notification),
                ft.Text(tr(lang,'exact_info'),theme_style=theme.Text.LABEL,color=ft.Colors.ON_SURFACE_VARIANT),
                ft.OutlinedButton(tr(lang,'exact_alarms'),icon=ft.Icons.ALARM,on_click=lambda:asyncio.create_task(_exact_access(state,lang))),
            ])),
        ft.Container(padding=theme.Space.L,border_radius=theme.Radius.M,bgcolor=theme.PALE_TEAL,
            content=ft.Column(spacing=theme.Space.M,controls=[
                ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN,controls=[ft.Text(tr(lang,'voice'),weight=ft.FontWeight.BOLD),
                    ft.Switch(value=state.settings['voice'],disabled=True)]),
                ft.Text(tr(lang,'voice_note'),color=ft.Colors.ON_SURFACE_VARIANT),
                ft.OutlinedButton(tr(lang,'test_voice'),icon=ft.Icons.VOLUME_UP,on_click=lambda:asyncio.create_task(state.test_voice())),
            ])),
        ft.OutlinedButton(tr(lang,'change_password'),icon=ft.Icons.LOCK_RESET,on_click=lambda:set_dialog('password')),
        ft.OutlinedButton(tr(lang,'delete_account'),icon=ft.Icons.DELETE_FOREVER,on_click=lambda:set_dialog('delete')),
    ])
    return Screen(tr(lang,'settings'),body,tab='/settings')
