from datetime import datetime
from decimal import Decimal
from typing import Literal
import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator


class PaymentTransactionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    booking_id: int
    transaction_ref: uuid.UUID
    amount: Decimal
    status: str
    provider: str
    failure_reason: str | None
    created_at: datetime
    updated_at: datetime


class MockWebhookRequest(BaseModel):
    transaction_ref: uuid.UUID
    outcome: Literal["success", "fail"]
    failure_reason: str | None = Field(default=None, max_length=255)

    @field_validator("failure_reason")
    @classmethod
    def clean_reason(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class MockWebhookResponse(BaseModel):
    transaction: PaymentTransactionResponse
    booking_status: str
