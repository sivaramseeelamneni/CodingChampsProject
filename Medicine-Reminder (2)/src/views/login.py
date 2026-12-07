"""Login, account creation and guest access."""
import flet as ft
import theme
from components.feedback import show_message
from components.screen import Screen
from localization import tr
from state import StateContext

@ft.component
def LoginScreen():
    state = ft.use_context(StateContext)
    page = ft.context.page
    username, set_username = ft.use_state('')
    password, set_password = ft.use_state('')
    creating, set_creating = ft.use_state(False)
    language, set_language = ft.use_state(state.language)
    lang = language

    async def submit():
        if creating:
            ok, message = await state.add_user(username, password)
        else:
            ok, message = await state.login(username, password)
        if ok:
            page.navigate('/')
        elif message:
            show_message(message)

    async def guest():
        await state.guest_login()
        page.navigate('/')

    def forget():
        async def action():
            await state.forget_login()
            show_message(tr(lang,'forever_info'))
        import asyncio
        asyncio.create_task(action())

    body = ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, spacing=theme.Space.L,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=[
        ft.Container(padding=theme.Space.XL, border_radius=theme.Radius.L, bgcolor=theme.PALE_BLUE,
            content=ft.Column(tight=True, spacing=theme.Space.S, horizontal_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                ft.Icon(ft.Icons.MEDICATION, size=52, color=theme.SEED),
                ft.Text(tr(lang,'app'), theme_style=theme.Text.DISPLAY, weight=ft.FontWeight.BOLD, color=theme.NAVY, text_align=ft.TextAlign.CENTER),
                ft.Text(tr(lang,'subtitle'), color=ft.Colors.ON_SURFACE_VARIANT, text_align=ft.TextAlign.CENTER),
            ])),
        ft.Text(tr(lang,'login'), theme_style=theme.Text.TITLE, weight=ft.FontWeight.BOLD, color=theme.NAVY),
        ft.Text(tr(lang,'login_sub'), color=ft.Colors.ON_SURFACE_VARIANT),
        ft.Dropdown(label=tr(lang,'choose_user'), value=username if any(u.username==username for u in state.users) else None, expand=True,
            options=[ft.DropdownOption(key=u.username,text=u.display_name) for u in state.users if u.id!='guest'],
            on_select=lambda e:set_username(e.control.value)),
        ft.Dropdown(label=tr(lang,'language'), value=language, expand=True,
            options=[ft.DropdownOption(key='en',text='English'),ft.DropdownOption(key='hi',text='हिन्दी'),ft.DropdownOption(key='te',text='తెలుగు')],
            on_select=lambda e:set_language(e.control.value)),
        ft.TextField(label=tr(lang,'username'), value=username, autofocus=True,
            on_change=lambda e:set_username(e.control.value), on_submit=submit),
        ft.TextField(label=tr(lang,'password'), value=password, password=True, can_reveal_password=True,
            on_change=lambda e:set_password(e.control.value), on_submit=submit),
        ft.FilledButton(tr(lang,'create_user' if creating else 'save_login'), icon=ft.Icons.LOGIN, on_click=submit),
        ft.OutlinedButton(tr(lang,'add_user' if not creating else 'cancel'), icon=ft.Icons.PERSON_ADD,
            on_click=lambda:set_creating(not creating)),
        ft.OutlinedButton(tr(lang,'remove_now'), icon=ft.Icons.VISIBILITY_OUTLINED, on_click=guest),
        ft.TextButton(tr(lang,'remove_forever'), on_click=forget),
        ft.Text(tr(lang,'no_users') if not state.users else '', color=ft.Colors.ON_SURFACE_VARIANT),
    ])
    return Screen(tr(lang,'app'), body)
