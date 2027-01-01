import pytest
from django.urls import reverse

from apps.users.models import User

pytestmark = pytest.mark.django_db


def test_register_login_refresh_logout(api, restaurant):
    res = api.post(
        "/api/auth/register/",
        {
            "email": "new@test.uz",
            "password": "StrongPass123!",
            "password_confirm": "StrongPass123!",
            "first_name": "New",
            "phone": "+998901112299",
        },
        format="json",
    )
    assert res.status_code == 201, res.data
    assert res.data["user"]["role"] == User.Role.CUSTOMER
    assert res.data["access"] and res.data["refresh"]
    assert "password" not in res.data["user"]

    login = api.post("/api/auth/login/", {"email": "new@test.uz", "password": "StrongPass123!"}, format="json")
    assert login.status_code == 200
    access, refresh = login.data["access"], login.data["refresh"]

    api.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
    me = api.get("/api/users/me/")
    assert me.status_code == 200
    assert me.data["email"] == "new@test.uz"

    refreshed = api.post("/api/auth/refresh/", {"refresh": refresh}, format="json")
    assert refreshed.status_code == 200
    new_refresh = refreshed.data["refresh"]

    logout = api.post("/api/auth/logout/", {"refresh": new_refresh}, format="json")
    assert logout.status_code == 200

    # Blacklisted refresh token cannot be reused.
    reuse = api.post("/api/auth/refresh/", {"refresh": new_refresh}, format="json")
    assert reuse.status_code == 401


def test_register_rejects_mismatched_passwords(api, restaurant):
    res = api.post(
        "/api/auth/register/",
        {"email": "x@test.uz", "password": "StrongPass123!", "password_confirm": "Different123!"},
        format="json",
    )
    assert res.status_code == 400


def test_login_rejects_bad_password(api, customer):
    res = api.post("/api/auth/login/", {"email": customer.email, "password": "wrong"}, format="json")
    assert res.status_code == 400


def test_profile_update_and_telegram_link_code(client_for, customer):
    client = client_for(customer)
    res = client.patch("/api/users/profile/", {"first_name": "Updated", "language": "ru", "phone": "+998900000000"}, format="json")
    assert res.status_code == 200
    assert res.data["first_name"] == "Updated"
    assert res.data["language"] == "ru"

    code_res = client.post("/api/users/telegram/link-code/")
    assert code_res.status_code == 200
    assert len(code_res.data["code"]) == 8

    customer.refresh_from_db()
    assert customer.telegram_link_code == code_res.data["code"]


def test_unauthenticated_access_blocked(api, restaurant):
    assert api.get("/api/users/me/").status_code == 401
    assert api.get("/api/orders/").status_code == 401


def test_customer_cannot_manage_staff(client_for, customer):
    client = client_for(customer)
    assert client.get("/api/users/staff/").status_code == 403
    res = client.post(
        "/api/users/staff/",
        {"email": "newstaff@test.uz", "role": "WAITER", "password": "StrongPass123!"},
        format="json",
    )
    assert res.status_code == 403


def test_owner_creates_staff_and_manager_permissions(client_for, owner, manager, restaurant):
    client = client_for(owner)
    res = client.post(
        "/api/users/staff/",
        {"email": "newstaff@test.uz", "role": "WAITER", "password": "StrongPass123!", "first_name": "New"},
        format="json",
    )
    assert res.status_code == 201, res.data
    assert res.data["restaurant"] == restaurant.id

    manager_client = client_for(manager)
    # Manager may create a waiter...
    ok = manager_client.post(
        "/api/users/staff/",
        {"email": "waiter2@test.uz", "role": "WAITER", "password": "StrongPass123!"},
        format="json",
    )
    assert ok.status_code == 201
    # ...but not an owner.
    forbidden = manager_client.post(
        "/api/users/staff/",
        {"email": "owner2@test.uz", "role": "OWNER", "password": "StrongPass123!"},
        format="json",
    )
    assert forbidden.status_code == 400

    # Duplicate email is rejected.
    dup = client_for(owner).post(
        "/api/users/staff/",
        {"email": "newstaff@test.uz", "role": "WAITER", "password": "StrongPass123!"},
        format="json",
    )
    assert dup.status_code == 400


def test_profile_partial_validation(client_for, customer):
    client = client_for(customer)
    res = client.patch("/api/users/profile/", {"language": "de"}, format="json")
    assert res.status_code == 400


def test_restaurant_isolation_for_staff(client_for, other_owner, waiter, other_restaurant):
    other_client = client_for(other_owner)
    res = other_client.get("/api/users/staff/")
    assert res.status_code == 200
    emails = [u["email"] for u in res.data["results"]]
    assert waiter.email not in emails
