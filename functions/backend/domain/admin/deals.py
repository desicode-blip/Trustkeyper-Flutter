"""Where a home being taken stands. Same ten stages as the app's deal page."""

from backend.domain.admin.rows import listed, ms, record, text, whole

STAGES = ("Token paid", "Documents", "Agreement draft", "Changes and approval", "Stamp paper and signing",
          "Payments", "Key handover", "7-day repair window", "Society move-in", "Living there")
REPAIR_WINDOW = 7 * 86_400_000
AGREEMENT_FEE_SHARE = 250


# Only the server may say these happened; a copy in a person's own part is ignored.
CONFIRMED = {"t": ("tokenPaid", "tokenAt", "paid", "paidAt", "signed", "signedAt"),
             "o": ("feePaid", "feeAt", "brokPaid", "paidAt", "signed", "signedAt")}


def parts(deal):
    """The broker's, tenant's and owner's parts, joined the way the app does it."""
    done = record(deal.get("completion"))
    sides = {"b": record(deal.get("b"))}
    for side, fields in CONFIRMED.items():
        own, server = record(deal.get(side)), record(done.get(side))
        sides[side] = {**{key: value for key, value in own.items() if key not in fields},
                       **{key: server[key] for key in fields if key in server}}
    approvals, paid = record(sides["o"].get("repairApprovals")), record(record(done.get("o")).get("rep"))
    sides["o"]["rep"] = {key: {"ok": approvals.get(key), "paid": record(paid.get(key)).get("paid") is True}
                         for key in {*approvals, *paid}}
    return sides["b"], sides["t"], sides["o"]


def owner_due(deal):
    own = parts(deal)[2]
    return (0 if own.get("feePaid") is True else AGREEMENT_FEE_SHARE) + (
        0 if own.get("brokPaid") is True else whole(deal.get("ownerBrokerage")))


def handover_at(deal):
    return ms(record(parts(deal)[0].get("handover")).get("at"))


def open_repairs(deal):
    broker, tenant, owner = parts(deal)
    answers = record(owner.get("rep"))
    return [row for row in listed(tenant.get("repairs")) if row.get("off") is not True
            and record(answers.get(text(row.get("id")))).get("ok") is not False
            and record(answers.get(text(row.get("id")))).get("paid") is not True]


def society_done(deal):
    broker, tenant, owner = parts(deal)
    society = record(broker.get("soc"))
    steps = listed(society.get("steps"))
    side = {"tenant": tenant, "owner": owner}
    return society.get("none") is True or bool(steps) and all(
        record(side.get(row.get("who"), broker).get("soc")).get(str(index)) is True for index, row in enumerate(steps))


def stage(deal, now):
    """(number from 0, who has to act)"""
    broker, tenant, owner = parts(deal)
    ok, version = record(broker.get("docsOk")), broker.get("v") or 0
    both = (("tenant", tenant), ("owner", owner))

    def reply(side):
        said = record(side.get("reply"))
        return said.get("ok") if said.get("v") == version else None

    def waiting(missing):
        return " and ".join(name for name, _ in missing)

    if tenant.get("tokenPaid") is not True:
        return 0, "tenant"
    if not (ok.get("tenant") is True and ok.get("owner") is True):
        missing = [row for row in both if ok.get(row[0]) is not True and not ms(row[1].get("docsAt"))]
        return 1, waiting(missing) or "broker"
    if not version:
        return 2, "broker"
    if not all(reply(side) is True for _, side in both):
        return 3, waiting([row for row in both if reply(row[1]) is None]) or "broker"
    unsigned = [row for row in both if not text(row[1].get("signed"))]
    if not text(broker.get("stamp")) or unsigned:
        return 4, waiting(unsigned) if text(broker.get("stamp")) else "broker"
    unpaid = [name for name, missing in (("tenant", tenant.get("paid") is not True), ("owner", owner_due(deal) > 0)) if missing]
    if unpaid:
        return 5, " and ".join(unpaid)
    handed = handover_at(deal)
    if not handed or tenant.get("keysOk") is not True:
        return 6, "tenant" if handed else "broker"
    if now < handed + REPAIR_WINDOW or open_repairs(deal):
        return 7, "broker" if open_repairs(deal) else ""
    if not society_done(deal):
        return 8, "broker"
    return 9, ""


def last_change(deal):
    newest = ms(deal.get("createdAt"))
    queue = [deal.get(side) for side in ("b", "t", "o", "completion")]
    while queue:
        value = queue.pop()
        if isinstance(value, dict):
            for key, item in value.items():
                if isinstance(item, (dict, list)):
                    queue.append(item)
                elif str(key).endswith("At") or key in ("at", "done"):
                    newest = max(newest, ms(item))
        elif isinstance(value, list):
            queue.extend(value)
    return newest


def deal_row(snapshot, deal):
    number, waiting = stage(deal, snapshot.now)
    ended = text(parts(deal)[0].get("ended"))
    uid = text(deal.get("brokerUid"))
    return {
        "id": deal["id"], "brokerUid": uid, "brokerName": snapshot.name(uid), "home": text(deal.get("title")) or "Home without a name",
        "tenantName": text(deal.get("tenantName")), "ownerName": text(deal.get("ownerName")), "stageNo": number + 1,
        "stage": f"Stopped by the {ended}" if ended else STAGES[number], "ended": ended, "waitingFor": "" if ended else waiting,
        "rentRupees": whole(deal.get("rent")), "depositRupees": whole(deal.get("deposit")), "tokenRupees": whole(deal.get("token")),
        "createdMs": ms(deal.get("createdAt")), "lastMs": last_change(deal),
    }
