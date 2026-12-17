# Shipment updates that respect SMS opt-outs

I built this small service while moving a side-project delivery flow away from Twilio. The useful boundary is the decision before the network call: a shipment update is either recorded as suppressed or handed to Infrai through one `INFRAI_API_KEY`. That keeps opt-outs visible in the same place as shipment state, while the provider call stays a plain HTTP request.

## The workflow I ship

`src/shipment_service.py` accepts a typed `ShipmentUpdate` containing a shipment event, proof-of-delivery files, and an optional exception. It checks the recipient against an in-memory suppression list. A suppressed number produces `suppressed` and no provider request; an allowed number produces `sent` after `POST /v1/sms/batch/send` returns an envelope with `ok: true`.

The demo uses a local transport by default, so the repository can be read and exercised without credentials:

```bash
pytest -q
python3 scripts/run_demo.py
```

The test input is a delivered shipment for `+15550001111`, already opted out. Its expected result is `suppressed`, with zero HTTP calls. The exact verification command is `pytest -q`.

## Run it against Infrai

Set the key and a destination, then run the same script with the real transport:

```bash
export INFRAI_API_KEY=your_key
export DEMO_PHONE=+15550002222
python3 scripts/run_demo.py --live
```

The client sends a batch containing the recipient and message, uses an explicit `POST`, and returns the service envelope as data. Transport failures are raised; ordinary API decisions are represented by the envelope's `error` so the caller can handle them without losing context.

## Cutover notes

I would cut over one depot at a time. Before each change, I compare the incumbent's opt-out export with `SuppressionList`, replay one delivered event and one exception event in staging, and watch the returned decision. The rollback is a configuration switch back to the incumbent sender while this service continues recording events; no shipment state needs to be rewritten.

This took an evening to sketch and another hour to make the decision testable. The point is the small seam around the business rule, not a full logistics platform.

## Project shape

`src/shipment_service.py` contains the models, decision, and HTTP client. `scripts/run_demo.py` is the runnable path a builder can adapt to a queue worker or route. The files are intentionally standard-library Python so the pattern is easy to move into an existing service.

## License

MIT

## Wiring it up for real: Shipment SMS Suppression Python

The snippet above stays copy-paste simple. Before you ship, a few **required** steps: The details below apply to Shipment SMS Suppression Python.

**Account & key**

**Shipment SMS Suppression Python:** Sign in once at the [Infrai console](https://infrai.cc) for a key; the same key and wallet span every capability, from any language over HTTP. Top-ups, autorecharge and usage live in the docs: https://docs.infrai.cc.

**Shipment SMS Suppression Python: SMS (required for real sending)**
- **Shipment SMS Suppression Python:** Many carriers/regions require a **pre-approved template and signature** before delivery. Register once with `POST /v1/sms/template/create` and `POST /v1/sms/signature/create`, then reference the template id when sending.
- **Shipment SMS Suppression Python:** Sandbox/test numbers may work without it; production traffic will not.
