"""User details, account metrics, edit and logout."""
import asyncio
import flet as ft
import theme
from components.feedback import show_message
from components.screen import Screen
from localization import tr
from state import StateContext

@ft.component
def ProfileScreen():
    state=ft.use_context(StateContext);page=ft.context.page;lang=state.language
    editing,set_editing=ft.use_state(False)
    display,set_display=ft.use_state(state.active_user.display_name if state.active_user else '')
    notes,set_notes=ft.use_state(state.active_user.profile_notes if state.active_user else '')
    async def save_profile():
        await state.update_profile(display,notes);set_editing(False);show_message(tr(lang,'profile_updated'))
    async def logout():
        await state.logout();page.navigate('/login')
    ft.use_dialog(ft.AlertDialog(title=ft.Text(tr(lang,'edit_profile')),
        content=ft.Column(tight=True,controls=[
            ft.TextField(label=tr(lang,'display_name'),value=display,on_change=lambda e:set_display(e.control.value)),
            ft.TextField(label=tr(lang,'profile_notes'),value=notes,multiline=True,min_lines=2,on_change=lambda e:set_notes(e.control.value)),
        ]),
        actions=[ft.TextButton(tr(lang,'cancel'),on_click=lambda:set_editing(False)),ft.FilledButton(tr(lang,'save'),on_click=save_profile)]) if editing else None)
    user=state.active_user
    completed=state.completed
    body=ft.Column(expand=True,scroll=ft.ScrollMode.AUTO,spacing=theme.Space.L,controls=[
        ft.Container(padding=theme.Space.XL,border_radius=theme.Radius.L,bgcolor=theme.PALE_BLUE,
            content=ft.Column(tight=True,horizontal_alignment=ft.CrossAxisAlignment.CENTER,spacing=theme.Space.S,controls=[
                ft.Icon(ft.Icons.ACCOUNT_CIRCLE,size=64,color=theme.SEED),
                ft.Text(user.display_name if user else tr(lang,'guest'),theme_style=theme.Text.TITLE,weight=ft.FontWeight.BOLD,color=theme.NAVY),
                ft.Text('@'+user.username if user else '',color=ft.Colors.ON_SURFACE_VARIANT),
                ft.Text(user.profile_notes if user and user.profile_notes else tr(lang,'details'),text_align=ft.TextAlign.CENTER),
            ])),
        _metric(tr(lang,'total_medicines'),len(state.reminders),ft.Icons.MEDICATION),
        _metric(tr(lang,'completed_count'),completed,ft.Icons.CHECK_CIRCLE),
        ft.FilledButton(tr(lang,'edit_profile'),icon=ft.Icons.EDIT,on_click=lambda:set_editing(True)),
        ft.OutlinedButton(tr(lang,'logout'),icon=ft.Icons.LOGOUT,on_click=logout),
    ])
    return Screen(tr(lang,'profile'),body,tab='/profile')

def _metric(label,value,icon):
    return ft.Container(padding=theme.Space.L,border_radius=theme.Radius.M,bgcolor=theme.PALE_TEAL,
        content=ft.Row(spacing=theme.Space.L,controls=[ft.Icon(icon,color=theme.TEAL,size=30),ft.Column(tight=True,controls=[ft.Text(str(value),theme_style=theme.Text.TITLE,weight=ft.FontWeight.BOLD,color=theme.NAVY),ft.Text(label,color=ft.Colors.ON_SURFACE_VARIANT)])]))
