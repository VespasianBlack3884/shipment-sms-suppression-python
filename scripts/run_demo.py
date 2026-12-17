import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))

from src.shipment_service import (
    InfraiSmsClient,
    ProofOfDelivery,
    ShipmentEvent,
    ShipmentUpdate,
    SuppressionList,
    send_shipment_update,
)


class DemoClient:
    def send_batch(self, phone: str, message: str, request_id: str) -> dict:
        return {"ok": True, "data": {"message_id": "demo-message"}, "phone": phone, "message": message}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    phone = __import__("os").environ.get("DEMO_PHONE", "+15550001111")
    update = ShipmentUpdate(
        shipment_id="SHP-1042",
        phone=phone,
        event=ShipmentEvent("delivered", "2026-10-24T09:30:00Z", "Shanghai"),
        proof_files=(ProofOfDelivery("doorstep.jpg", "image/jpeg", 24831),),
    )
    client = InfraiSmsClient() if args.live else DemoClient()
    suppressions = SuppressionList({"+15550001111"})
    print(json.dumps(send_shipment_update(update, suppressions, client), indent=2))


if __name__ == "__main__":
    main()
