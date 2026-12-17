from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Any, Callable


@dataclass(frozen=True)
class ShipmentEvent:
    kind: str
    occurred_at: str
    location: str


@dataclass(frozen=True)
class ProofOfDelivery:
    name: str
    content_type: str
    size_bytes: int


@dataclass(frozen=True)
class ShipmentException:
    code: str
    detail: str


@dataclass(frozen=True)
class ShipmentUpdate:
    shipment_id: str
    phone: str
    event: ShipmentEvent
    proof_files: tuple[ProofOfDelivery, ...] = ()
    exception: ShipmentException | None = None


@dataclass
class SuppressionList:
    numbers: set[str] = field(default_factory=set)

    def contains(self, phone: str) -> bool:
        return phone in self.numbers


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"Infrai request rejected: {code}")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiSmsClient:
    def __init__(self, key: str | None = None, opener: Callable[..., Any] | None = None):
        self.key = key or os.environ.get("INFRAI_API_KEY", "")
        self.opener = opener or urllib.request.urlopen

    def send_batch(self, phone: str, message: str, request_id: str) -> dict[str, Any]:
        if not self.key:
            raise ValueError("INFRAI_API_KEY is required for live sending")
        body = json.dumps({"messages": [{"to": phone, "body": message}]}).encode()
        # Canonical request: POST /v1/sms/batch/send.
        request = urllib.request.Request(
            "https://api.infrai.cc/v1/sms/batch/send",
            data=body,
            method="POST",
            headers={
                "Authorization": f"Bearer {self.key}",
                "Content-Type": "application/json",
                "Idempotency-Key": request_id,
            },
        )
        for attempt in range(3):
            try:
                response = self.opener(request, timeout=15)
                payload = json.loads(response.read().decode())
                status = getattr(response, "status", 200)
            except urllib.error.HTTPError as error:
                payload = json.loads(error.read().decode())
                status = error.code
                if status == 429 and attempt < 2:
                    time.sleep(float(error.headers.get("Retry-After", 2**attempt)))
                    continue
            except (urllib.error.URLError, TimeoutError) as error:
                raise RuntimeError("SMS transport failed") from error
            if not payload.get("ok"):
                error = payload.get("error") or {}
                raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, status)
            return payload
        raise RuntimeError("SMS retry budget exhausted")


def notification_text(update: ShipmentUpdate) -> str:
    if update.exception:
        return f"Shipment {update.shipment_id}: {update.exception.detail}"
    return f"Shipment {update.shipment_id}: {update.event.kind} at {update.event.location}"


def send_shipment_update(
    update: ShipmentUpdate,
    suppressions: SuppressionList,
    client: InfraiSmsClient,
) -> dict[str, Any]:
    if suppressions.contains(update.phone):
        return {"decision": "suppressed", "shipment_id": update.shipment_id}
    result = client.send_batch(
        update.phone,
        notification_text(update),
        request_id=f"shipment-{update.shipment_id}-{update.event.occurred_at}",
    )
    return {"decision": "sent", "shipment_id": update.shipment_id, "provider": result}
