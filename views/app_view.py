"""Flet views for authentication and the personal-finance dashboard."""

import logging
from datetime import date
from decimal import Decimal
from typing import Any, Callable

import flet as ft

from controllers.auth_controller import AuthController, DatabaseSetupError
from controllers.finance_controller import FinanceController, ValidationError

GREEN = "#1F6B58"
DARK = "#173D35"
MUTED = "#71817B"
BG = "#F5F7F6"
WHITE = "#FFFFFF"
RED = "#C45349"
CENTER = ft.Alignment(0, 0)
SIDEBAR_ACTIVE = "#24564A"
SIDEBAR_PANEL = "#1B493F"
logger = logging.getLogger(__name__)


def _notify(page: ft.Page, message: str, error: bool = False) -> None:
    page.show_dialog(ft.SnackBar(content=ft.Text(message), bgcolor=RED if error else GREEN))


def _show_dialog(page: ft.Page, dialog: ft.DialogControl) -> None:
    page.show_dialog(dialog)


def _close_dialog(page: ft.Page) -> None:
    page.pop_dialog()


def show_login(page: ft.Page, auth: AuthController, on_authenticated: Callable[[], None]) -> None:
    page.clean()
    page.scroll = ft.ScrollMode.AUTO
    page.bgcolor = BG
    name_field = ft.TextField(label="Como podemos te chamar?", prefix_icon=ft.Icons.PERSON_OUTLINE, visible=False)
    email_field = ft.TextField(label="E-mail", prefix_icon=ft.Icons.MAIL_OUTLINE, keyboard_type=ft.KeyboardType.EMAIL)
    password_field = ft.TextField(label="Senha", prefix_icon=ft.Icons.LOCK_OUTLINE, password=True, can_reveal_password=True)
    recovery_token_field = ft.TextField(
        label="Código ou link de recuperação",
        multiline=True,
        min_lines=2,
        max_lines=3,
        visible=False,
    )
    confirm_password_field = ft.TextField(
        label="Confirme a nova senha",
        prefix_icon=ft.Icons.LOCK_OUTLINE,
        password=True,
        can_reveal_password=True,
        visible=False,
    )
    recovery_hint = ft.Text("", size=12, color=MUTED, text_align=ft.TextAlign.CENTER, visible=False)
    status = ft.Text("", color=RED, size=13)
    is_signup = {"value": False}
    auth_mode = {"value": "login"}
    submit = ft.FilledButton("Entrar", icon=ft.Icons.LOGIN, width=320)
    switch = ft.TextButton("Ainda não tem cadastro? Criar conta", width=320)
    forgot_password = ft.TextButton("Esqueci minha senha", width=320)
    cancel_recovery = ft.TextButton("Voltar ao login", width=320, visible=False)

    def toggle_mode(_: Any) -> None:
        if auth_mode["value"] != "login" and auth_mode["value"] != "signup":
            return
        is_signup["value"] = not is_signup["value"]
        auth_mode["value"] = "signup" if is_signup["value"] else "login"
        name_field.visible = is_signup["value"]
        submit.text = "Criar minha conta" if is_signup["value"] else "Entrar"
        submit.icon = ft.Icons.PERSON_ADD_ALT_1 if is_signup["value"] else ft.Icons.LOGIN
        switch.text = "Já tem cadastro? Entrar" if is_signup["value"] else "Ainda não tem cadastro? Criar conta"
        forgot_password.visible = not is_signup["value"]
        status.value = ""
        page.update()

    def restore_login(_: Any = None) -> None:
        auth_mode["value"] = "login"
        is_signup["value"] = False
        name_field.visible = False
        password_field.visible = True
        password_field.label = "Senha"
        recovery_token_field.visible = False
        confirm_password_field.visible = False
        recovery_hint.visible = False
        switch.visible = True
        switch.text = "Ainda não tem cadastro? Criar conta"
        forgot_password.visible = True
        cancel_recovery.visible = False
        submit.text = "Entrar"
        submit.icon = ft.Icons.LOGIN
        status.value = ""
        page.update()

    def start_password_recovery(_: Any) -> None:
        email = email_field.value.strip() if email_field.value else ""
        if not email or "@" not in email or len(email) > 254:
            status.value = "Informe o e-mail da conta para solicitar a redefinição."
            page.update()
            return
        try:
            auth.request_password_reset(email)
        except Exception as exc:
            if getattr(exc, "code", None) == "over_email_send_rate_limit":
                status.value = "Muitas solicitações recentes. Aguarde cerca de 1 hora antes de pedir outro e-mail."
            else:
                status.value = "Não foi possível solicitar a redefinição. Tente novamente mais tarde."
            page.update()
            return
        auth_mode["value"] = "recovery_code"
        is_signup["value"] = False
        name_field.visible = False
        password_field.visible = False
        recovery_token_field.visible = True
        confirm_password_field.visible = False
        recovery_hint.value = (
            "Abra o e-mail mais recente. No link “Redefinir senha”, use o botão direito e escolha "
            "“Copiar endereço do link”; cole-o aqui sem abrir. Também aceitamos um código OTP."
        )
        recovery_hint.visible = True
        switch.visible = False
        forgot_password.visible = False
        cancel_recovery.visible = True
        submit.text = "Validar link ou código"
        submit.icon = ft.Icons.MARK_EMAIL_READ_OUTLINED
        status.value = "Se a conta puder receber recuperação, enviaremos as instruções por e-mail."
        page.update()

    def do_submit(_: Any) -> None:
        email = email_field.value.strip() if email_field.value else ""
        password = password_field.value or ""
        name = name_field.value.strip() if name_field.value else ""
        if not email or "@" not in email or len(email) > 254:
            status.value = "Informe um e-mail válido."
            page.update()
            return

        if auth_mode["value"] == "recovery_code":
            recovery_value = recovery_token_field.value or ""
            if not recovery_value.strip():
                status.value = "Cole o link ou informe o código recebido por e-mail."
                page.update()
                return
            submit.disabled = True
            status.value = "Validando..."
            page.update()
            try:
                auth.verify_password_recovery(email, recovery_value)
                auth_mode["value"] = "recovery_password"
                recovery_token_field.visible = False
                password_field.visible = True
                password_field.label = "Nova senha"
                confirm_password_field.visible = True
                recovery_hint.value = "Link validado. Defina uma nova senha com pelo menos 8 caracteres."
                submit.text = "Salvar nova senha"
                submit.icon = ft.Icons.LOCK_RESET
                status.value = ""
            except Exception:
                status.value = "Link/código inválido ou expirado. Solicite uma nova redefinição."
            finally:
                submit.disabled = False
                page.update()
            return

        if auth_mode["value"] == "recovery_password":
            confirmation = confirm_password_field.value or ""
            if len(password) < 8:
                status.value = "A nova senha deve ter pelo menos 8 caracteres."
                page.update()
                return
            if password != confirmation:
                status.value = "As senhas não conferem."
                page.update()
                return
            submit.disabled = True
            status.value = "Salvando nova senha..."
            page.update()
            try:
                auth.change_password(password)
                on_authenticated()
            except ValueError as exc:
                status.value = str(exc)
            except Exception:
                status.value = "Não foi possível salvar a senha. Solicite um novo link e tente novamente."
            finally:
                submit.disabled = False
                page.update()
            return

        if len(password) < 8:
            status.value = "A senha deve ter pelo menos 8 caracteres."
            page.update()
            return
        if is_signup["value"] and not 2 <= len(name) <= 80:
            status.value = "Informe seu nome (de 2 a 80 caracteres)."
            page.update()
            return
        submit.disabled = True
        status.value = "Aguarde..."
        page.update()
        try:
            if is_signup["value"]:
                signed_in = auth.sign_up(name, email, password)
                if not signed_in:
                    status.value = "Cadastro enviado. Confirme seu e-mail e depois entre."
                    _notify(page, "Confira sua caixa de entrada para confirmar o cadastro.")
                    return
            else:
                auth.sign_in(email, password)
            on_authenticated()
        except DatabaseSetupError:
            status.value = "Ajuste o banco: execute novamente supabase/schema.sql no SQL Editor do Supabase."
        except Exception as exc:
            if is_signup["value"] and getattr(exc, "code", None) in {"user_already_exists", "email_exists"}:
                status.value = "Este e-mail já tem cadastro. Entre com sua conta ou redefina a senha."
                page.update()
                return
            if getattr(exc, "code", None) == "email_not_confirmed":
                status.value = "Esta conta antiga ainda não foi confirmada. Confirme-a no Supabase ou crie uma conta nova."
                page.update()
                return
            if getattr(exc, "code", None) == "invalid_credentials":
                status.value = "E-mail ou senha incorretos. Confira os dados ou redefina a senha."
                page.update()
                return
            status.value = (
                "Não foi possível cadastrar. Confira a configuração do Supabase e tente novamente."
                if is_signup["value"]
                else "Não foi possível autenticar. Confira os dados e confirme seu e-mail."
            )
        finally:
            submit.disabled = False
            page.update()

    submit.on_click = do_submit
    switch.on_click = toggle_mode
    forgot_password.on_click = start_password_recovery
    cancel_recovery.on_click = restore_login
    card = ft.Container(
        width=min(430, max(300, int(page.width or 430) - 32)),
        height=min(600, max(360, int(page.height or 432) - 16)),
        padding=24,
        border_radius=24,
        bgcolor=WHITE,
        shadow=ft.BoxShadow(blur_radius=28, color="#163C3512", offset=ft.Offset(0, 10)),
        content=ft.Column(
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=8,
            controls=[
                ft.Container(width=54, height=54, border_radius=18, bgcolor="#E5F2ED", alignment=CENTER,
                             content=ft.Icon(ft.Icons.ACCOUNT_BALANCE_WALLET_OUTLINED, color=GREEN, size=30)),
                ft.Text("Finanças em Dia", size=28, weight=ft.FontWeight.BOLD, color=DARK),
                ft.Text("Seu dinheiro, com mais clareza e tranquilidade.", color=MUTED, text_align=ft.TextAlign.CENTER),
                name_field, email_field, password_field, recovery_token_field,
                confirm_password_field, recovery_hint, status, submit, switch,
                forgot_password, cancel_recovery,
                ft.Text("Acesso seguro com Supabase Auth", size=12, color=MUTED),
            ],
        ),
    )
    page.add(ft.Container(expand=True, alignment=CENTER, padding=20, content=card))


def show_dashboard(
    page: ft.Page,
    auth: AuthController,
    finance: FinanceController,
    reopen: Callable[[], None],
) -> None:
    selected_filter = {"value": "Todas"}

    def show_render_error(message: str) -> None:
        page.clean()
        page.bgcolor = BG
        page.add(
            ft.Container(
                expand=True,
                alignment=CENTER,
                padding=24,
                content=ft.Container(
                    width=520,
                    padding=28,
                    bgcolor=WHITE,
                    border_radius=18,
                    border=ft.Border.all(1, "#E8EEEB"),
                    content=ft.Column(
                        tight=True,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=16,
                        controls=[
                            ft.Icon(ft.Icons.CLOUD_OFF_OUTLINED, color=RED, size=38),
                            ft.Text("Acesso feito, mas o painel não carregou", size=20,
                                    weight=ft.FontWeight.BOLD, color=DARK,
                                    text_align=ft.TextAlign.CENTER),
                            ft.Text(message, color=MUTED, text_align=ft.TextAlign.CENTER),
                            ft.FilledButton("Tentar novamente", icon=ft.Icons.REFRESH,
                                            on_click=lambda _: refresh()),
                            ft.TextButton("Sair", on_click=lambda _: logout()),
                        ],
                    ),
                ),
            )
        )

    def refresh() -> None:
        page.clean()
        page.bgcolor = BG
        page.padding = 0
        try:
            categories = finance.categories()
            all_transactions = finance.transactions("Todas")
            profile = auth.profile() or {}
        except Exception as exc:
            error_code = getattr(exc, "code", None)
            logger.warning(
                "Dashboard load failed (type=%s, status=%s, code=%s)",
                type(exc).__name__,
                getattr(exc, "status", None),
                error_code,
            )
            if error_code in {"PGRST205", "42501"}:
                message = "O banco ainda não está pronto para esta conta. Execute novamente o supabase/schema.sql atualizado no SQL Editor do Supabase."
            else:
                message = "Não foi possível carregar os dados agora. Confira a conexão e tente novamente."
            show_render_error(message)
            return

        visible_transactions = [
            item for item in all_transactions
            if selected_filter["value"] == "Todas"
            or item.get("kind") == ("income" if selected_filter["value"] == "Receita" else "expense")
        ]
        income = sum((Decimal(str(item["amount"])) for item in all_transactions if item.get("kind") == "income"), Decimal("0"))
        expenses = sum((Decimal(str(item["amount"])) for item in all_transactions if item.get("kind") == "expense"), Decimal("0"))
        balance = income - expenses
        email = getattr(auth.user, "email", "") or "Conta pessoal"
        display_name = profile.get("display_name") or email
        is_mobile = (page.width or 1200) < 760

        def edit_profile(_: Any = None) -> None:
            name_field = ft.TextField(label="Nome", value=display_name, max_length=80, autofocus=True)
            dialog = ft.AlertDialog(
                modal=True,
                title=ft.Text("Seu perfil"),
                content=ft.Column([ft.Text(f"Conta: {email}", color=MUTED), name_field], tight=True, width=360),
                actions=[ft.TextButton("Cancelar", on_click=lambda _: _close_dialog(page)),
                         ft.FilledButton("Salvar", on_click=lambda _: save_profile())],
                actions_alignment=ft.MainAxisAlignment.END,
            )

            def save_profile() -> None:
                try:
                    auth.update_display_name(name_field.value or "")
                    _close_dialog(page)
                    _notify(page, "Perfil atualizado.")
                    refresh()
                except ValueError as exc:
                    _notify(page, str(exc), True)
                except Exception:
                    _notify(page, "Não foi possível atualizar o perfil.", True)

            _show_dialog(page, dialog)

        def add_category(category: dict[str, Any] | None = None) -> None:
            category = category or {}
            category_name = ft.TextField(label="Nome da categoria", value=category.get("name", ""), max_length=40, autofocus=True)
            kind_value = "Receita" if category.get("kind") == "income" else "Despesa"
            category_kind = ft.Dropdown(label="Tipo", value=kind_value, options=[
                ft.dropdown.Option("Despesa"), ft.dropdown.Option("Receita")
            ])
            dialog = ft.AlertDialog(
                modal=True,
                title=ft.Text("Editar categoria" if category else "Nova categoria"),
                content=ft.Column([category_name, category_kind], tight=True, width=360),
                actions=[ft.TextButton("Cancelar", on_click=lambda _: _close_dialog(page)),
                         ft.FilledButton("Salvar", on_click=lambda _: save_category())],
                actions_alignment=ft.MainAxisAlignment.END,
            )

            def save_category() -> None:
                try:
                    finance.save_category(category_name.value or "", category_kind.value or "Despesa",
                                          str(category["id"]) if category.get("id") else None)
                    _close_dialog(page)
                    _notify(page, "Categoria salva.")
                    refresh()
                except ValidationError as exc:
                    _notify(page, str(exc), True)
                except Exception:
                    _notify(page, "Não foi possível salvar a categoria.", True)

            _show_dialog(page, dialog)

        def manage_categories(_: Any = None) -> None:
            category_rows = [ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[
                ft.Column(spacing=3, controls=[ft.Text(category["name"], weight=ft.FontWeight.W_600, color=DARK),
                    ft.Text("Receita" if category["kind"] == "income" else "Despesa", size=12, color=MUTED)]),
                ft.Row(spacing=0, controls=[
                    ft.IconButton(icon=ft.Icons.EDIT_OUTLINED, tooltip="Editar categoria", on_click=lambda _, row=category: edit_category(row)),
                    ft.IconButton(icon=ft.Icons.DELETE_OUTLINE, tooltip="Excluir categoria", icon_color=RED,
                                  on_click=lambda _, row_id=str(category["id"]): remove_category(row_id)),
                ]),
            ]) for category in categories]
            dialog = ft.AlertDialog(
                modal=True,
                title=ft.Text("Categorias"),
                content=ft.Column([*category_rows, ft.FilledButton("Nova categoria", icon=ft.Icons.ADD,
                    on_click=lambda _: create_from_manager())], tight=True, width=390, scroll=ft.ScrollMode.AUTO),
                actions=[ft.TextButton("Concluir", on_click=lambda _: _close_dialog(page))],
            )

            def create_from_manager() -> None:
                _close_dialog(page)
                add_category()

            def edit_category(category: dict[str, Any]) -> None:
                _close_dialog(page)
                add_category(category)

            def remove_category(category_id: str) -> None:
                _close_dialog(page)
                confirm_category_delete(category_id)

            _show_dialog(page, dialog)

        def confirm_category_delete(category_id: str) -> None:
            dialog = ft.AlertDialog(
                modal=True,
                title=ft.Text("Excluir categoria?"),
                content=ft.Text("Categorias usadas por lançamentos não podem ser excluídas."),
                actions=[ft.TextButton("Cancelar", on_click=lambda _: _close_dialog(page)),
                         ft.FilledButton("Excluir", icon=ft.Icons.DELETE_OUTLINE, on_click=lambda _: delete_category_now())],
                actions_alignment=ft.MainAxisAlignment.END,
            )

            def delete_category_now() -> None:
                try:
                    finance.delete_category(category_id)
                    _close_dialog(page)
                    _notify(page, "Categoria excluída.")
                    refresh()
                except Exception:
                    _notify(page, "Não foi possível excluir. A categoria pode estar em uso.", True)

            _show_dialog(page, dialog)

        def transaction_form(item: dict[str, Any] | None = None) -> None:
            if not isinstance(item, dict):
                item = None
            if not categories:
                _notify(page, "Crie uma categoria primeiro para organizar seus lançamentos.", True)
                add_category()
                return
            item = item or {}
            category_id = item.get("category_id") or categories[0]["id"]
            kind_value = "Receita" if item.get("kind") == "income" else "Despesa"
            title_field = ft.TextField(label="Descrição", value=item.get("title", ""), max_length=80, autofocus=True)
            amount_field = ft.TextField(label="Valor (ex.: 125,50)", value=str(item.get("amount", "")), keyboard_type=ft.KeyboardType.NUMBER)
            kind_field = ft.Dropdown(label="Tipo", value=kind_value, options=[ft.dropdown.Option("Despesa"), ft.dropdown.Option("Receita")])
            category_field = ft.Dropdown(label="Categoria", value=category_id,
                options=[ft.dropdown.Option(key=category["id"], text=category["name"]) for category in categories])
            date_field = ft.TextField(label="Data (AAAA-MM-DD)", value=item.get("occurred_on", date.today().isoformat()), max_length=10)
            notes_field = ft.TextField(label="Observações (opcional)", value=item.get("notes") or "", max_length=250, multiline=True, min_lines=2, max_lines=3)
            dialog = ft.AlertDialog(
                modal=True,
                title=ft.Text("Editar lançamento" if item else "Novo lançamento"),
                content=ft.Column([title_field, amount_field, kind_field, category_field, date_field, notes_field], tight=True, width=420, scroll=ft.ScrollMode.AUTO),
                actions=[ft.TextButton("Cancelar", on_click=lambda _: _close_dialog(page)),
                         ft.FilledButton("Salvar lançamento", on_click=lambda _: save_transaction())],
                actions_alignment=ft.MainAxisAlignment.END,
            )

            def save_transaction() -> None:
                try:
                    finance.save_transaction(
                        title_field.value or "", amount_field.value or "", kind_field.value or "Despesa",
                        category_field.value or "", date_field.value or "", notes_field.value or "",
                        str(item["id"]) if item.get("id") else None,
                    )
                    _close_dialog(page)
                    _notify(page, "Lançamento salvo.")
                    refresh()
                except ValidationError as exc:
                    _notify(page, str(exc), True)
                except Exception:
                    _notify(page, "Não foi possível salvar o lançamento.", True)

            _show_dialog(page, dialog)

        def confirm_delete(item_id: str) -> None:
            dialog = ft.AlertDialog(
                modal=True,
                title=ft.Text("Excluir lançamento?"),
                content=ft.Text("Esta ação não pode ser desfeita."),
                actions=[ft.TextButton("Cancelar", on_click=lambda _: _close_dialog(page)),
                         ft.FilledButton("Excluir", icon=ft.Icons.DELETE_OUTLINE, on_click=lambda _: delete_now())],
                actions_alignment=ft.MainAxisAlignment.END,
            )

            def delete_now() -> None:
                try:
                    finance.delete_transaction(item_id)
                    _close_dialog(page)
                    _notify(page, "Lançamento excluído.")
                    refresh()
                except Exception:
                    _notify(page, "Não foi possível excluir o lançamento.", True)

            _show_dialog(page, dialog)

        def stat_card(label: str, value: Decimal, icon: str, tint: str, accent: str) -> ft.Control:
            return ft.Container(
                expand=True, padding=20, bgcolor=WHITE, border_radius=18,
                border=ft.Border.all(1, "#E8EEEB"),
                content=ft.Column(spacing=12, controls=[
                    ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[
                        ft.Text(label, color=MUTED, size=13, weight=ft.FontWeight.W_500),
                        ft.Container(width=38, height=38, border_radius=12, bgcolor=tint, alignment=CENTER,
                                     content=ft.Icon(icon, color=accent, size=20)),
                    ]),
                    ft.Text(_money(value), size=24, weight=ft.FontWeight.BOLD, color=DARK),
                ]),
            )

        rows: list[ft.Control] = []
        for transaction in visible_transactions:
            joined = transaction.get("categories") or {}
            kind = transaction.get("kind")
            amount = Decimal(str(transaction.get("amount", "0")))
            rows.append(ft.Container(
                padding=ft.Padding.symmetric(horizontal=16, vertical=13),
                border=ft.Border.only(bottom=ft.BorderSide(1, "#EDF1EF")),
                content=ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, spacing=12, controls=[
                    ft.Container(width=42, height=42, border_radius=14, bgcolor="#EAF3EF" if kind == "income" else "#FBEFEB",
                                 alignment=CENTER,
                                 content=ft.Icon(ft.Icons.NORTH_EAST if kind == "income" else ft.Icons.SOUTH_WEST,
                                                 color=GREEN if kind == "income" else RED, size=19)),
                    ft.Column(expand=True, spacing=3, controls=[
                        ft.Text(transaction.get("title", "Lançamento"), weight=ft.FontWeight.W_600, color=DARK, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                        ft.Text(f"{joined.get('name', 'Sem categoria')} · {transaction.get('occurred_on', '')}", size=12, color=MUTED),
                    ]),
                    ft.Text(("+ " if kind == "income" else "− ") + _money(amount),
                            weight=ft.FontWeight.BOLD, color=GREEN if kind == "income" else DARK),
                    ft.IconButton(icon=ft.Icons.EDIT_OUTLINED, tooltip="Editar", icon_color=MUTED,
                                  on_click=lambda _, row=transaction: transaction_form(row)),
                    ft.IconButton(icon=ft.Icons.DELETE_OUTLINE, tooltip="Excluir", icon_color=RED,
                                  on_click=lambda _, row_id=str(transaction["id"]): confirm_delete(row_id)),
                ]),
            ))

        filter_dropdown = ft.Dropdown(
            value=selected_filter["value"], width=150, dense=True,
            options=[ft.dropdown.Option(value) for value in ("Todas", "Receita", "Despesa")],
            on_select=lambda event: set_filter(event.control.value),
        )

        def set_filter(value: str) -> None:
            selected_filter["value"] = value
            refresh()

        empty_content = ft.Column(horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=10, controls=[
            ft.Icon(ft.Icons.RECEIPT_LONG_OUTLINED, size=38, color="#A9B7B1"),
            ft.Text("Nenhum lançamento por aqui", size=16, weight=ft.FontWeight.W_600, color=DARK),
            ft.Text("Adicione receitas e despesas para acompanhar seu mês.", color=MUTED, text_align=ft.TextAlign.CENTER),
            ft.FilledButton("Adicionar lançamento", icon=ft.Icons.ADD, on_click=transaction_form),
        ])
        transaction_list: ft.Control = ft.Column(controls=rows, spacing=0) if rows else ft.Container(padding=40, alignment=CENTER, content=empty_content)

        sidebar_controls = [
                ft.Row(spacing=10, controls=[ft.Icon(ft.Icons.ACCOUNT_BALANCE_WALLET, color="#9DD2BD", size=27),
                                             ft.Text("Em Dia", color=WHITE, size=20, weight=ft.FontWeight.BOLD, visible=not is_mobile)]),
                ft.Container(height=35),
                ft.Container(padding=12, border_radius=12, bgcolor=SIDEBAR_ACTIVE, content=ft.Row(spacing=12, controls=[
                    ft.Icon(ft.Icons.GRID_VIEW, color=WHITE, size=19), ft.Text("Visão geral", color=WHITE, weight=ft.FontWeight.W_600, visible=not is_mobile)
                ])),
                ft.Container(expand=True),
            ]
        if is_mobile:
            sidebar_controls.extend([
                ft.IconButton(icon=ft.Icons.PERSON_OUTLINE, tooltip="Editar perfil", icon_color="#D7E5DF", on_click=edit_profile),
                ft.IconButton(icon=ft.Icons.LOGOUT, tooltip="Sair da conta", icon_color="#D7E5DF", on_click=logout),
            ])
        else:
            sidebar_controls.extend([
                ft.Container(padding=12, border_radius=12, bgcolor=SIDEBAR_PANEL, content=ft.Column(spacing=4, controls=[
                    ft.Text(email, color=WHITE, size=12, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                    ft.Text("Conta protegida", color="#B7C9C2", size=11),
                ])),
                ft.TextButton("Editar perfil", icon=ft.Icons.PERSON_OUTLINE, style=ft.ButtonStyle(color="#D7E5DF"), on_click=edit_profile),
                ft.TextButton("Sair da conta", icon=ft.Icons.LOGOUT, style=ft.ButtonStyle(color="#D7E5DF"), on_click=logout),
            ])
        sidebar = ft.Container(
            width=64 if is_mobile else 236, bgcolor=DARK, padding=10 if is_mobile else 22,
            content=ft.Column(expand=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER if is_mobile else ft.CrossAxisAlignment.START,
                              controls=sidebar_controls),
        )
        body = ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, spacing=22, controls=[
            ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                ft.Column(spacing=4, controls=[ft.Text("Visão geral", size=27, weight=ft.FontWeight.BOLD, color=DARK),
                                               ft.Text(f"Olá, {display_name}. Acompanhe suas entradas e saídas.", color=MUTED)]),
                ft.FilledButton("Novo lançamento", icon=ft.Icons.ADD, on_click=transaction_form),
            ]),
            ft.ResponsiveRow(spacing=14, run_spacing=14, controls=[
                ft.Container(col=12 if is_mobile else 4, content=stat_card("Saldo total", balance, ft.Icons.ACCOUNT_BALANCE_WALLET_OUTLINED, "#E5F2ED", GREEN)),
                ft.Container(col=12 if is_mobile else 4, content=stat_card("Receitas", income, ft.Icons.TRENDING_UP, "#E5F2ED", GREEN)),
                ft.Container(col=12 if is_mobile else 4, content=stat_card("Despesas", expenses, ft.Icons.TRENDING_DOWN, "#FBEFEB", RED)),
            ]),
            ft.Container(padding=20, bgcolor=WHITE, border_radius=18, border=ft.Border.all(1, "#E8EEEB"), content=ft.Column(spacing=12, controls=[
                ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[
                    ft.Column(spacing=3, controls=[ft.Text("Lançamentos", size=18, weight=ft.FontWeight.BOLD, color=DARK),
                                                   ft.Text(f"{len(all_transactions)} registros", size=12, color=MUTED)]),
                    ft.Row(spacing=8, controls=[filter_dropdown, ft.OutlinedButton("Categorias", icon=ft.Icons.LABEL_OUTLINE, on_click=manage_categories)]),
                ]),
                ft.Divider(height=1, color="#EDF1EF"), transaction_list,
            ])),
            ft.Text("Seus dados são privados e vinculados à sua conta.", size=12, color=MUTED),
        ])
        page.add(ft.Row(expand=True, spacing=0, controls=[sidebar, ft.Container(expand=True, padding=14 if is_mobile else 28, content=body)]))

    render_dashboard = refresh

    def refresh() -> None:
        try:
            render_dashboard()
        except Exception as exc:
            error_code = getattr(exc, "code", None)
            logger.error(
                "Dashboard rendering failed (type=%s, status=%s, code=%s)",
                type(exc).__name__,
                getattr(exc, "status", None),
                error_code,
            )
            show_render_error(
                "O login foi concluído, mas ocorreu um erro ao montar a interface. "
                "Tente novamente ou saia e entre de novo. Se persistir, confira o terminal do app."
            )

    def logout(_: Any) -> None:
        try:
            auth.sign_out()
        except Exception:
            _notify(page, "Não foi possível encerrar a sessão. Tente novamente.", True)
            return
        show_login(page, auth, reopen)

    page.on_resize = lambda _: refresh()
    refresh()


def _money(amount: Decimal) -> str:
    value = f"{amount:,.2f}"
    value = value.replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {value}"
