"""Small shared action feedback helpers."""
import logging
import flet as ft

log = logging.getLogger('app.feedback')

def show_message(message: str):
    if message:
        ft.context.page.show_dialog(ft.SnackBar(ft.Text(message)))

async def run_action(awaitable, error='Something went wrong. Please try again.'):
    try:
        return True, await awaitable
    except Exception:
        log.exception('User action failed')
        show_message(error)
        return False, None
