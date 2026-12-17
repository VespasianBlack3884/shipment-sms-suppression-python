from src.shipment_service import ShipmentEvent, ShipmentUpdate, SuppressionList, send_shipment_update


class RecordingClient:
    def __init__(self):
        self.calls = []

    def send_batch(self, phone, message, request_id):
        self.calls.append((phone, message, request_id))
        return {"ok": True, "data": {"message_id": "m-1"}}


def test_opted_out_recipient_is_suppressed_before_provider_call():
        client = RecordingClient()
        update = ShipmentUpdate(
            "SHP-1", "+15550001111", ShipmentEvent("delivered", "2026-10-24T09:30:00Z", "Shanghai")
        )
        result = send_shipment_update(update, SuppressionList({"+15550001111"}), client)
        assert result["decision"] == "suppressed"
        assert client.calls == []
