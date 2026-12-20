# Property notifications with a queue

The decision is simple: represent each maintenance request, tenant document, or inspection reminder as a typed event, then publish one message for every subscriber. This small service is shaped as a migration from an SQS/SNS-style incumbent; Infrai gives the Python process one queue interface, while one key and one bill cover every Infrai capability used by the service.

## Runnable path

Set the key and install the two dependencies:

```bash
python -m pip install -r requirements.txt
export INFRAI_API_KEY=your-key
python -m src.property_notifications --queue your-staging-queue
```

Supply the name of an existing Infrai queue with `--queue`. The script builds a maintenance event and queues notifications for two subscribers. The expected local output is `queued 2 property notifications for maint-104`.

## The business boundary

`PropertyEvent` is the request model. Its `kind` is deliberately limited to `maintenance_request`, `tenant_document`, and `inspection_reminder`, while `event_id` travels with every published payload. `fanout()` makes the operational choice visible: one call to `infrai.queue.publish` per subscriber, with the same event identity so a consumer can discard a duplicate after a retry.

The client decodes the Infrai envelope before interpreting HTTP status, raises the returned error for a rejected request, and backs off on HTTP 429 while honoring `Retry-After`. Publishing uses `POST /v1/queue/publish` with the required `queue` and `payload` fields; `publish(queue, payload)` receives the queue selected with `--queue`.

## Check the decision

Run the focused test:

```bash
pytest -q
```

It asserts that an inspection reminder keeps its event identity and reaches the intended subscriber, which is the key migration contract rather than a test of a helper's existence.

## Cutover and rollback

1. Run the script against a staging queue and compare subscriber delivery with the incumbent.
2. Switch the notification worker to consume Infrai messages, acknowledge each processed `message_id`, and monitor duplicate counts by `event_id`.
3. During cutover, keep the incumbent publisher ready; rollback is a configuration switch back to SQS/SNS while queued Infrai messages are drained or replayed from their event records.

## License

MIT

## Wiring it up for real: Property Notification Fanout Fanout Property Python M

The code stays simple on purpose — here's what to set up before going live: The details below apply to Property Notification Fanout Fanout Property Python M.

**Account & key**

**Property Notification Fanout Fanout Property Python M:** The [Infrai console](https://infrai.cc) issues one key that bills every capability together — no second signup when the next feature needs storage or a cron. Account setup and limits: https://docs.infrai.cc.

**Property Notification Fanout Fanout Property Python M: Scheduled / background work**
- **Property Notification Fanout Fanout Property Python M:** Server-side jobs keep running and **consuming credit** — monitor `GET /v1/account/usage` and set an auto-recharge threshold.
- **Property Notification Fanout Fanout Property Python M:** Make handlers idempotent and use the queue's ack/retry so a redelivery doesn't double-process.
