from __future__ import annotations

from conftest import become_member, forwarding_address, post_inbound, sign_in

from cull import simulate
from cull.models import Inquiry


def test_admin_only(client):
    sign_in(client, "dana@example.com")
    assert client.get("/cull/api/admin/overview").status_code == 403
    client.cookies.clear()
    assert client.get("/cull/api/admin/overview").status_code == 401


def test_overview_and_purge(client, gateway, db):
    sign_in(client, "dana@example.com")
    become_member(client)
    post_inbound(client, simulate.fixture("knot_html_table", forwarding_address(client)))
    post_inbound(client, simulate.fixture("empty_email", forwarding_address(client)))
    client.cookies.clear()
    sign_in(client, "admin@example.com")
    ov = client.get("/cull/api/admin/overview").json()
    dana = next(a for a in ov["accounts"] if a["email"] == "dana@example.com")
    assert dana["status"] == "active" and dana["in_refund_window"] and dana["this_month"]["real"] == 1
    assert ov["founding"] == {"taken": 1, "left": 19}
    assert any(i["type"] == "inbound" and "no inquiry found" in i["why"] for i in ov["queue"])
    assert any(e["kind"] == "billing.status_changed" for e in ov["events"])
    # events never carry customer text
    assert "Olivia" not in str(ov["events"])
    r = client.post(f"/cull/api/admin/accounts/{dana['id']}/purge", json={})
    assert r.json()["inquiries"] == 1 and db.query(Inquiry).count() == 0
