"""App-wide contexts, persistence and routes."""
import asyncio
import theme
import flet as ft
import flet_notifications as ftn
from components.screen import CompactContext
from localization import tr
from state import AppState, StateContext
from storage import Storage
from views.dashboard import DashboardScreen
from views.login import LoginScreen
from views.profile import ProfileScreen
from views.reminder_form import ReminderFormScreen
from views.settings import SettingsScreen

ROUTES = [
    ft.Route(component=DashboardScreen, children=[
        ft.Route(path='reminders/new',component=ReminderFormScreen,modal=True),
        ft.Route(path='reminders/:id/edit',component=ReminderFormScreen,modal=True),
    ]),
    ft.Route(path='login',component=LoginScreen),
    ft.Route(path='settings',component=SettingsScreen),
    ft.Route(path='profile',component=ProfileScreen),
]

def is_compact(width):
    return not width or width < theme.COMPACT_BREAKPOINT

@ft.component
def App():
    page=ft.context.page
    compact,set_compact=ft.use_state(lambda:is_compact(page.width))
    state,_=ft.use_state(lambda:AppState(Storage(),ftn.Notifications(),ft.SharedPreferences()))
    notifications=state._notifications

    def watch_width():
        def on_resize(e):set_compact(is_compact(e.width))
        page.on_resize=on_resize
        return lambda:setattr(page,'on_resize',None)

    def register_actions():
        def action_received(event):
            asyncio.create_task(state.handle_notification_action(event))
        notifications.on_action=action_received
        return lambda:setattr(notifications,'on_action',None)

    def route_after_load():
        if state.loading:return
        if state.active_user and page.route=='/login':page.navigate('/')
        elif not state.active_user and page.route!='/login':page.navigate('/login')

    ft.use_effect(watch_width,[])
    ft.use_effect(register_actions,[])
    ft.use_effect(state.load,[])
    ft.use_effect(route_after_load,[state.loading,state.active_user.id if state.active_user else None])
    return StateContext(state,lambda:CompactContext(compact,lambda:ft.Router(ROUTES,manage_views=True)))
