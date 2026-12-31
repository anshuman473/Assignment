# Root causes: the largest case in each of the top 3 loss types

## SLA breach: ORD036 (USD 448.60)

- Ordered 2026-12-10 09:00, promised 2026-12-14 09:00. Enterprise, DHL.
- PickedUp: 2026-12-10 09:00
- InTransit: 2026-12-11 09:00
- Invoice INV036 (2026-12-14 09:00): invoiced USD 55.00, contracted USD 55.00.

**Cause:** The shipment was not delivered by the promised time. The data does not show why; ask the carrier. The penalty is our assumed rate.

## Overcharge: ORD051 (USD 70.00)

- Ordered 2026-12-05 09:00, promised 2026-12-09 09:00. Standard, FEDX.
- PickedUp: 2026-12-05 09:00
- InTransit: 2026-12-06 09:00
- OutForDelivery: 2026-12-07 09:00
- Delivered: 2026-12-08 09:00
- Invoice INV051 (2026-12-09 09:00): invoiced USD 70.00, contracted USD 70.00.

**Cause:** The ERP says cancelled, but tracking says delivered. Confirm which is right before disputing this bill.

## Orphan: ORD888 (USD 40.00)

- There is no ERP order with this ID, so there is no contracted amount to compare.
- Invoice INV900 (2026-12-08 09:00): invoiced USD 40.00.

**Cause:** The carrier billed an order ID that is not in the ERP. Either the ID is wrong or the order is missing.
