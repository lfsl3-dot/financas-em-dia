"""Supabase data access for categories and finance transactions."""

from typing import Any

from supabase import Client


class FinanceModel:
    def __init__(self, client: Client, user_id: str) -> None:
        self.client = client
        self.user_id = user_id

    def list_categories(self) -> list[dict[str, Any]]:
        result = (
            self.client.table("categories")
            .select("id, name, kind, color")
            .eq("user_id", self.user_id)
            .order("name")
            .execute()
        )
        return result.data or []

    def create_category(self, name: str, kind: str, color: str) -> dict[str, Any]:
        result = self.client.table("categories").insert(
            {"user_id": self.user_id, "name": name, "kind": kind, "color": color}
        ).execute()
        return result.data[0]

    def update_category(self, category_id: str, values: dict[str, Any]) -> None:
        self.client.table("categories").update(values).eq("id", category_id).eq(
            "user_id", self.user_id
        ).execute()

    def delete_category(self, category_id: str) -> None:
        self.client.table("categories").delete().eq("id", category_id).eq(
            "user_id", self.user_id
        ).execute()

    def list_transactions(self, kind: str = "Todas") -> list[dict[str, Any]]:
        query = (
            self.client.table("transactions")
            .select("id, title, amount, kind, occurred_on, notes, category_id, categories(name, color)")
            .eq("user_id", self.user_id)
        )
        if kind in ("Receita", "Despesa"):
            query = query.eq("kind", "income" if kind == "Receita" else "expense")
        result = query.order("occurred_on", desc=True).execute()
        return result.data or []

    def create_transaction(self, values: dict[str, Any]) -> dict[str, Any]:
        payload = {**values, "user_id": self.user_id}
        result = self.client.table("transactions").insert(payload).execute()
        return result.data[0]

    def update_transaction(self, transaction_id: str, values: dict[str, Any]) -> None:
        self.client.table("transactions").update(values).eq("id", transaction_id).eq(
            "user_id", self.user_id
        ).execute()

    def delete_transaction(self, transaction_id: str) -> None:
        self.client.table("transactions").delete().eq("id", transaction_id).eq(
            "user_id", self.user_id
        ).execute()
