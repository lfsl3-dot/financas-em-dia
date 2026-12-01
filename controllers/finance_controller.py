"""Finance use cases and input validation."""

from datetime import date
from decimal import Decimal, InvalidOperation

from models.finance_model import FinanceModel
from supabase import Client


class ValidationError(ValueError):
    """Raised when form input does not meet the application rules."""


class FinanceController:
    def __init__(self, client: Client, user_id: str) -> None:
        self.model = FinanceModel(client, user_id)

    def categories(self):
        return self.model.list_categories()

    def save_category(self, name: str, kind_label: str, category_id: str | None = None) -> None:
        cleaned = name.strip()
        if not 2 <= len(cleaned) <= 40:
            raise ValidationError("O nome da categoria deve ter de 2 a 40 caracteres.")
        kind = "income" if kind_label == "Receita" else "expense"
        values = {"name": cleaned, "kind": kind, "color": "#2E7D68" if kind == "income" else "#D97757"}
        if category_id:
            self.model.update_category(category_id, values)
        else:
            self.model.create_category(cleaned, kind, values["color"])

    def delete_category(self, category_id: str) -> None:
        if not category_id:
            raise ValidationError("Não foi possível identificar a categoria.")
        self.model.delete_category(category_id)

    def transactions(self, kind: str = "Todas"):
        return self.model.list_transactions(kind)

    def save_transaction(
        self,
        title: str,
        amount_text: str,
        kind_label: str,
        category_id: str,
        occurred_on: str,
        notes: str,
        transaction_id: str | None = None,
    ) -> None:
        cleaned_title = title.strip()
        if not 2 <= len(cleaned_title) <= 80:
            raise ValidationError("A descrição deve ter de 2 a 80 caracteres.")
        try:
            normalized_amount = amount_text.strip().replace("R$", "").replace(" ", "")
            if "," in normalized_amount:
                normalized_amount = normalized_amount.replace(".", "").replace(",", ".")
            amount = Decimal(normalized_amount)
        except (InvalidOperation, ValueError):
            raise ValidationError("Informe um valor numérico válido.") from None
        if not amount.is_finite() or amount <= 0 or amount > Decimal("999999999.99"):
            raise ValidationError("O valor deve ser maior que zero e menor que R$ 1 bilhão.")
        try:
            parsed_date = date.fromisoformat(occurred_on.strip())
        except ValueError:
            raise ValidationError("Informe uma data válida no formato AAAA-MM-DD.") from None
        if not category_id:
            raise ValidationError("Escolha uma categoria antes de salvar.")
        notes_clean = notes.strip()
        if len(notes_clean) > 250:
            raise ValidationError("As observações devem ter no máximo 250 caracteres.")

        values = {
            "title": cleaned_title,
            "amount": str(amount.quantize(Decimal("0.01"))),
            "kind": "income" if kind_label == "Receita" else "expense",
            "category_id": category_id,
            "occurred_on": parsed_date.isoformat(),
            "notes": notes_clean or None,
        }
        if transaction_id:
            self.model.update_transaction(transaction_id, values)
        else:
            self.model.create_transaction(values)

    def delete_transaction(self, transaction_id: str) -> None:
        if not transaction_id:
            raise ValidationError("Não foi possível identificar o lançamento.")
        self.model.delete_transaction(transaction_id)
