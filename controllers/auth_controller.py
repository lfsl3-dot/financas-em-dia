"""Authentication and profile operations."""

import logging
import os
from typing import Any
from urllib.parse import parse_qs, urlparse

from supabase import Client

logger = logging.getLogger(__name__)


class DatabaseSetupError(RuntimeError):
    """Raised when required Supabase tables have not been created yet."""


class AuthController:
    def __init__(self, client: Client) -> None:
        self.client = client
        self.user: Any | None = None

    @staticmethod
    def _email_redirect_url() -> str:
        return os.environ.get("APP_URL", "http://localhost:8080").strip().rstrip("/")

    def sign_in(self, email: str, password: str) -> None:
        try:
            result = self.client.auth.sign_in_with_password({"email": email, "password": password})
        except Exception as exc:
            self._log_auth_failure("sign-in", exc)
            raise
        self.user = result.user
        if self.user is not None:
            metadata = getattr(self.user, "user_metadata", {}) or {}
            self._ensure_profile(str(metadata.get("display_name", "")))

    def sign_up(self, name: str, email: str, password: str) -> bool:
        try:
            result = self.client.auth.sign_up({
                "email": email,
                "password": password,
                "options": {
                    "data": {"display_name": name},
                    "email_redirect_to": self._email_redirect_url(),
                },
            })
        except Exception as exc:
            self._log_auth_failure("signup", exc)
            raise
        self.user = result.user if result.session else None
        if self.user is not None:
            self._ensure_profile(name)
        return self.user is not None

    def request_password_reset(self, email: str) -> None:
        """Ask Supabase Auth to send its standard password recovery email."""
        try:
            self.client.auth.reset_password_email(
                email,
                {"redirect_to": self._email_redirect_url()},
            )
        except Exception as exc:
            self._log_auth_failure("password recovery request", exc)
            raise

    def verify_password_recovery(self, email: str, code_or_link: str) -> None:
        """Verify a recovery OTP or the URL copied from the recovery email."""
        candidate = code_or_link.strip()
        if not candidate:
            raise ValueError("Informe o código ou cole o link de recuperação.")

        if candidate.startswith(("https://", "http://")):
            parsed = urlparse(candidate)
            query = parse_qs(parsed.query)
            fragment = parse_qs(parsed.fragment)
            params = {**query, **fragment}
            access_token = params.get("access_token", [None])[0]
            refresh_token = params.get("refresh_token", [None])[0]
            if access_token and refresh_token:
                result = self.client.auth.set_session(access_token, refresh_token)
            else:
                token_hash = (
                    params.get("token_hash", [None])[0]
                    or params.get("token", [None])[0]
                )
                if not token_hash:
                    raise ValueError("O link não contém um token de recuperação válido.")
                result = self.client.auth.verify_otp({
                    "token_hash": token_hash,
                    "type": "recovery",
                })
        else:
            result = self.client.auth.verify_otp({
                "email": email,
                "token": candidate,
                "type": "recovery",
            })

        if result.session is None:
            raise ValueError("O código de recuperação expirou ou não é válido.")
        self.user = result.user

    def change_password(self, password: str) -> None:
        if len(password) < 8:
            raise ValueError("A senha deve ter pelo menos 8 caracteres.")
        if self.client.auth.get_session() is None:
            raise ValueError("A sessão de recuperação expirou. Solicite outro link.")
        result = self.client.auth.update_user({"password": password})
        self.user = result.user

    @staticmethod
    def _log_auth_failure(operation: str, error: Exception) -> None:
        logger.warning(
            "Supabase %s failed (type=%s, status=%s, code=%s)",
            operation,
            type(error).__name__,
            getattr(error, "status", None),
            getattr(error, "code", None),
        )

    def _ensure_profile(self, name: str = "") -> None:
        if self.user is None:
            return
        try:
            existing = self.client.table("profiles").select("id").eq("id", self.user.id).execute()
            if not existing.data:
                self.client.table("profiles").upsert(
                    {"id": self.user.id, "display_name": name or self.user.email},
                    on_conflict="id",
                ).execute()
        except Exception as exc:
            code = getattr(exc, "code", None)
            if code in {"PGRST205", "42501"}:
                logger.warning("Supabase schema/table access needs setup (code=%s)", code)
                raise DatabaseSetupError("Execute the current supabase/schema.sql in the Supabase SQL Editor") from exc
            raise

    def profile(self) -> dict[str, Any] | None:
        if self.user is None:
            return None
        result = self.client.table("profiles").select("display_name").eq("id", self.user.id).execute()
        return result.data[0] if result.data else None

    def update_display_name(self, name: str) -> None:
        cleaned = name.strip()
        if not 2 <= len(cleaned) <= 80:
            raise ValueError("O nome deve ter de 2 a 80 caracteres.")
        if self.user is None:
            raise ValueError("Sessão não autenticada.")
        self.client.table("profiles").update({"display_name": cleaned}).eq("id", self.user.id).execute()

    def sign_out(self) -> None:
        self.client.auth.sign_out()
        self.user = None
