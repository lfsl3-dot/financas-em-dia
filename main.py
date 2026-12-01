"""Flet entry point for Finanças em Dia."""

import logging
import os
from collections.abc import Callable

import flet as ft
from dotenv import load_dotenv

from controllers.auth_controller import AuthController
from controllers.finance_controller import FinanceController
from models.supabase_client import create_supabase_client
from views.app_view import show_dashboard, show_login

logger = logging.getLogger(__name__)


def _show_dashboard_failure(page: ft.Page, retry: Callable[[], None]) -> None:
    """Keep the page usable if dashboard construction raises after clearing login."""
    try:
        page.clean()
        page.bgcolor = "#F5F7F6"
        page.add(
            ft.Container(
                expand=True,
                alignment=ft.Alignment(0, 0),
                padding=24,
                content=ft.Container(
                    width=520,
                    padding=28,
                    bgcolor="#FFFFFF",
                    border_radius=18,
                    content=ft.Column(
                        tight=True,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=14,
                        controls=[
                            ft.Icon(ft.Icons.ERROR_OUTLINE, color="#C45349", size=38),
                            ft.Text("Não foi possível abrir o painel financeiro", size=20,
                                    weight=ft.FontWeight.BOLD, color="#173D35",
                                    text_align=ft.TextAlign.CENTER),
                            ft.Text(
                                "A sessão foi iniciada, mas ocorreu um erro ao montar a tela. "
                                "Tente carregar novamente; se persistir, confira o terminal do app.",
                                color="#71817B",
                                text_align=ft.TextAlign.CENTER,
                            ),
                            ft.FilledButton(
                                "Tentar novamente",
                                icon=ft.Icons.REFRESH,
                                on_click=lambda _: retry(),
                            ),
                        ],
                    ),
                ),
            )
        )
    except Exception as exc:
        logger.error(
            "Could not render dashboard fallback (type=%s, code=%s)",
            type(exc).__name__,
            getattr(exc, "code", None),
        )


def main(page: ft.Page) -> None:
    load_dotenv()
    page.title = "Finanças em Dia"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.theme = ft.Theme(
        color_scheme_seed="#1F6B58",
        scaffold_bgcolor="#F5F7F6",
        use_material3=True,
        filled_button_theme=ft.FilledButtonTheme(
            style=ft.ButtonStyle(bgcolor="#1F6B58", color="#FFFFFF")
        ),
        text_button_theme=ft.TextButtonTheme(
            style=ft.ButtonStyle(color="#1F6B58")
        ),
        outlined_button_theme=ft.OutlinedButtonTheme(
            style=ft.ButtonStyle(color="#1F6B58")
        ),
    )
    page.bgcolor = "#F5F7F6"
    page.padding = 0
    page.window_min_width = 360
    page.window_min_height = 640

    try:
        client = create_supabase_client()
    except ValueError:
        page.add(
            ft.Container(
                expand=True,
                alignment=ft.alignment.center,
                content=ft.Column(
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Text("Configuração necessária", size=25, weight=ft.FontWeight.BOLD, color="#163C35"),
                        ft.Text("Configure SUPABASE_URL e SUPABASE_KEY nas variáveis de ambiente.", color="#52615D"),
                    ],
                ),
            )
        )
        return

    auth = AuthController(client)

    def open_dashboard() -> None:
        try:
            if auth.user is None:
                show_login(page, auth, open_dashboard)
                return
            finance = FinanceController(client, auth.user.id)
            show_dashboard(page, auth, finance, open_dashboard)
        except Exception as exc:
            logger.error(
                "Post-auth dashboard failed (type=%s, code=%s)",
                type(exc).__name__,
                getattr(exc, "code", None),
            )
            _show_dashboard_failure(page, open_dashboard)

    show_login(page, auth, open_dashboard)


if __name__ == "__main__":
    ft.run(
        main,
        view=ft.AppView.WEB_BROWSER,
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "8080")),
    )
