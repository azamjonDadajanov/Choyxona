from datetime import time, timedelta

import pytest
from django.utils import timezone

from apps.notifications.models import Notification
from apps.reservations.models import Reservation

pytestmark = pytest.mark.django_db


def future_day(days=1):
    return timezone.localdate() + timedelta(days=days)


def payload(table, **extra):
    data = {
        "table": table.id,
        "customer_name": "Nodira",
        "customer_phone": "+998901112233",
        "guests": 2,
        "date": str(future_day()),
        "start_time": "10:00",
        "end_time": "12:00",
        "note": "",
    }
    data.update(extra)
    return data


def test_customer_creates_reservation_and_staff_is_notified(client_for, customer, waiter, table):
    res = client_for(customer).post("/api/reservations/", payload(table), format="json")
    assert res.status_code == 201, res.data
    assert res.data["status"] == "PENDING"
    assert res.data["user"] == customer.id
    assert Notification.objects.filter(user=waiter, notification_type="NEW_RESERVATION").count() == 1


def test_overlapping_reservation_is_prevented(client_for, customer, other_customer, table):
    first = client_for(customer).post("/api/reservations/", payload(table), format="json")
    assert first.status_code == 201
    overlap = client_for(other_customer).post(
        "/api/reservations/", payload(table, start_time="11:00", end_time="13:00"), format="json"
    )
    assert overlap.status_code == 400
    assert "already reserved" in overlap.data["detail"]
    # Adjacent slot is allowed.
    adjacent = client_for(other_customer).post(
        "/api/reservations/", payload(table, start_time="12:00", end_time="13:00"), format="json"
    )
    assert adjacent.status_code == 201
    # Cancelled reservation frees the slot.
    client_for(customer).post(f"/api/reservations/{first.data['id']}/transition/", {"action": "cancel"}, format="json")
    rebook = client_for(other_customer).post(
        "/api/reservations/", payload(table, start_time="10:30", end_time="11:30"), format="json"
    )
    assert rebook.status_code == 201


def test_capacity_check(client_for, customer, table):
    res = client_for(customer).post("/api/reservations/", payload(table, guests=10), format="json")
    assert res.status_code == 400
    assert "seats only" in res.data["detail"]


def test_working_hours_and_past_date_validation(client_for, customer, table):
    client = client_for(customer)
    early = client.post("/api/reservations/", payload(table, start_time="08:00", end_time="09:30"), format="json")
    assert early.status_code == 400
    late = client.post("/api/reservations/", payload(table, start_time="22:00", end_time="23:30"), format="json")
    assert late.status_code == 400
    past = client.post("/api/reservations/", payload(table, date=str(future_day(-1))), format="json")
    assert past.status_code == 400
    bad_order = client.post("/api/reservations/", payload(table, start_time="12:00", end_time="11:00"), format="json")
    assert bad_order.status_code == 400


def test_staff_manual_reservation_is_confirmed_and_validates_restaurant(client_for, waiter, table, other_owner, other_restaurant):
    res = client_for(waiter).post("/api/reservations/", payload(table, customer_name="Phone guest"), format="json")
    assert res.status_code == 201, res.data
    assert res.data["status"] == "CONFIRMED"
    # Other restaurant staff cannot book this table.
    foreign = client_for(other_owner).post("/api/reservations/", payload(table), format="json")
    assert foreign.status_code == 400


def test_reservation_status_transitions_and_notifications(client_for, customer, waiter, table):
    created = client_for(customer).post("/api/reservations/", payload(table), format="json").data
    res_id = created["id"]
    waiter_client = client_for(waiter)

    confirmed = waiter_client.post(f"/api/reservations/{res_id}/transition/", {"action": "confirm"}, format="json")
    assert confirmed.status_code == 200
    assert confirmed.data["status"] == "CONFIRMED"
    assert Notification.objects.filter(user=customer, notification_type="RESERVATION_STATUS", data__reservation_id=res_id).exists()

    # Reject requires a reason.
    second = client_for(customer).post("/api/reservations/", payload(table, start_time="14:00", end_time="15:00"), format="json").data
    assert waiter_client.post(f"/api/reservations/{second['id']}/transition/", {"action": "reject"}, format="json").status_code == 400
    rejected = waiter_client.post(
        f"/api/reservations/{second['id']}/transition/", {"action": "reject", "reason": "Private event"}, format="json"
    )
    assert rejected.status_code == 200
    assert rejected.data["status"] == "REJECTED"

    done = waiter_client.post(f"/api/reservations/{res_id}/transition/", {"action": "complete"}, format="json")
    assert done.data["status"] == "COMPLETED"
    # No further transitions from COMPLETED.
    assert waiter_client.post(f"/api/reservations/{res_id}/transition/", {"action": "no_show"}, format="json").status_code == 400


def test_no_show_transition(client_for, customer, waiter, table):
    created = client_for(customer).post("/api/reservations/", payload(table), format="json").data
    client_for(waiter).post(f"/api/reservations/{created['id']}/transition/", {"action": "confirm"}, format="json")
    res = client_for(waiter).post(f"/api/reservations/{created['id']}/transition/", {"action": "no_show"}, format="json")
    assert res.status_code == 200
    assert res.data["status"] == "NO_SHOW"


def test_customers_only_see_their_reservations(client_for, customer, other_customer, table, waiter):
    mine = client_for(customer).post("/api/reservations/", payload(table), format="json").data
    other = client_for(other_customer)
    assert other.get("/api/reservations/").data["count"] == 0
    assert other.get(f"/api/reservations/{mine['id']}/").status_code == 404
    assert other.post(f"/api/reservations/{mine['id']}/transition/", {"action": "cancel"}, format="json").status_code == 404
    # Customer cannot confirm their own reservation.
    assert client_for(customer).post(f"/api/reservations/{mine['id']}/transition/", {"action": "confirm"}, format="json").status_code == 403
    # Staff sees it.
    assert client_for(waiter).get(f"/api/reservations/{mine['id']}/").status_code == 200


def test_available_tables_endpoint(api, restaurant, table, big_table, customer, client_for):
    day = future_day()
    res = api.get(f"/api/tables/available/?date={day}&start_time=10:00&end_time=12:00&guests=2")
    assert res.status_code == 200
    assert {t["number"] for t in res.data} == {"1", "2"}

    client_for(customer).post("/api/reservations/", payload(table), format="json")
    res = api.get(f"/api/tables/available/?date={day}&start_time=10:00&end_time=12:00&guests=2")
    assert {t["number"] for t in res.data} == {"2"}
    # Large group can only use the big table.
    res = api.get(f"/api/tables/available/?date={day}&start_time=10:00&end_time=12:00&guests=6")
    assert {t["number"] for t in res.data} == {"2"}


def test_table_crud_and_permissions(client_for, owner, waiter, customer):
    owner_client = client_for(owner)
    res = owner_client.post(
        "/api/tables/", {"number": "11", "capacity": 4, "table_type": "OUTDOOR", "description": "Terrace"}, format="json"
    )
    assert res.status_code == 201, res.data
    table_id = res.data["id"]
    assert owner_client.patch(f"/api/tables/{table_id}/", {"capacity": 6}, format="json").status_code == 200
    assert client_for(waiter).post("/api/tables/", {"number": "12", "capacity": 2}, format="json").status_code == 201
    assert client_for(customer).post("/api/tables/", {"number": "13", "capacity": 2}, format="json").status_code == 403
    dup = owner_client.post("/api/tables/", {"number": "11", "capacity": 2}, format="json")
    assert dup.status_code == 400
    assert owner_client.delete(f"/api/tables/{table_id}/").status_code == 204
