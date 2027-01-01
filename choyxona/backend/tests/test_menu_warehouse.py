from decimal import Decimal

import pytest

from apps.notifications.models import Notification
from apps.warehouse.models import Ingredient, StockMovement

pytestmark = pytest.mark.django_db


def test_public_menu_only_shows_available_items(api, restaurant, menu_item, drink):
    hidden = type(menu_item).objects.create(
        restaurant=restaurant, category=menu_item.category, name="Hidden dish", price=10000, is_available=False
    )
    res = api.get("/api/menu/items/")
    assert res.status_code == 200
    names = [i["name"] for i in res.data["results"]]
    assert "Osh (Plov)" in names
    assert hidden.name not in names


def test_menu_search_filter_sort(api, restaurant, menu_item, drink):
    api.get("/api/menu/items/")
    res = api.get("/api/menu/items/?search=tea")
    assert [i["name"] for i in res.data["results"]] == ["Green Tea"]
    res = api.get("/api/menu/items/?ordering=-price")
    assert res.data["results"][0]["name"] == "Osh (Plov)"
    res = api.get("/api/menu/items/?is_featured=true")
    assert [i["name"] for i in res.data["results"]] == ["Osh (Plov)"]


def test_menu_rating_zero_without_reviews(api, menu_item, restaurant):
    res = api.get(f"/api/menu/items/{menu_item.id}/")
    assert res.status_code == 200
    assert Decimal(res.data["rating_avg"]) == 0


def test_menu_crud_permissions(client_for, owner, customer, waiter, restaurant, category):
    owner_client = client_for(owner)
    res = owner_client.post("/api/menu/items/", {"category": category.id, "name": "Manti", "price": "9000"}, format="json")
    assert res.status_code == 201, res.data
    item_id = res.data["id"]

    assert owner_client.patch(f"/api/menu/items/{item_id}/", {"price": "9500"}, format="json").status_code == 200
    assert owner_client.delete(f"/api/menu/items/{item_id}/").status_code == 204

    # Waiters and customers cannot modify the menu.
    assert client_for(waiter).post("/api/menu/items/", {"category": category.id, "name": "X", "price": "1000"}, format="json").status_code == 403
    assert client_for(customer).post("/api/menu/items/", {"category": category.id, "name": "Y", "price": "1000"}, format="json").status_code == 403


def test_menu_validation_rejects_bad_price_and_duplicate(client_for, owner, category, menu_item):
    client = client_for(owner)
    bad = client.post("/api/menu/items/", {"category": category.id, "name": "Bad", "price": "-5"}, format="json")
    assert bad.status_code == 400
    dup = client.post("/api/menu/items/", {"category": category.id, "name": "Osh (Plov)", "price": "1000"}, format="json")
    assert dup.status_code == 400


def test_recipe_cost_is_calculated(api, restaurant, menu_item, recipe, owner):
    res = api.get(f"/api/menu/items/{menu_item.id}/")
    # 0.2 kg * 5000 = 1000
    assert Decimal(res.data["recipe_cost"]) == Decimal("1000.00")
    assert Decimal(res.data["margin"]) == Decimal("29000.00")
    assert len(res.data["recipe"]) == 1


def test_recipe_crud_and_validation(client_for, owner, menu_item, ingredient, restaurant, category):
    client = client_for(owner)
    res = client.post(
        "/api/recipes/",
        {"menu_item": menu_item.id, "ingredient": ingredient.id, "quantity": "0.5"},
        format="json",
    )
    assert res.status_code == 201, res.data
    recipe_id = res.data["id"]
    # Duplicate ingredient in the same recipe is rejected.
    dup = client.post("/api/recipes/", {"menu_item": menu_item.id, "ingredient": ingredient.id, "quantity": "0.1"}, format="json")
    assert dup.status_code == 400
    # Zero quantity rejected.
    bad = client.patch(f"/api/recipes/{recipe_id}/", {"quantity": "0"}, format="json")
    assert bad.status_code == 400
    assert client.delete(f"/api/recipes/{recipe_id}/").status_code == 204


def test_warehouse_stock_operations(client_for, owner, warehouse_user, ingredient):
    client = client_for(warehouse_user)
    res = client.post(
        f"/api/warehouse/ingredients/{ingredient.id}/receive/",
        {"quantity": "5", "unit_cost": "6000", "note": "Delivery"},
        format="json",
    )
    assert res.status_code == 201, res.data
    ingredient.refresh_from_db()
    assert ingredient.current_stock == Decimal("15")
    # Weighted average: (10*5000 + 5*6000) / 15 = 5333.33
    assert ingredient.purchase_price == Decimal("5333.33")

    out = client.post(
        f"/api/warehouse/ingredients/{ingredient.id}/write-off/",
        {"quantity": "2", "movement_type": "WASTE", "note": "Spoiled"},
        format="json",
    )
    assert out.status_code == 201
    ingredient.refresh_from_db()
    assert ingredient.current_stock == Decimal("13")

    adjust = client.post(
        f"/api/warehouse/ingredients/{ingredient.id}/adjust/",
        {"new_stock": "12.5", "note": "Stock count"},
        format="json",
    )
    assert adjust.status_code == 201
    ingredient.refresh_from_db()
    assert ingredient.current_stock == Decimal("12.5")
    assert StockMovement.objects.filter(ingredient=ingredient).count() == 3


def test_warehouse_prevents_negative_stock(client_for, warehouse_user, ingredient):
    client = client_for(warehouse_user)
    res = client.post(
        f"/api/warehouse/ingredients/{ingredient.id}/write-off/",
        {"quantity": "999", "movement_type": "OUT"},
        format="json",
    )
    assert res.status_code == 400
    ingredient.refresh_from_db()
    assert ingredient.current_stock == Decimal("10")


def test_warehouse_permissions(client_for, waiter, customer, ingredient):
    assert client_for(waiter).post(
        f"/api/warehouse/ingredients/{ingredient.id}/receive/", {"quantity": "1"}, format="json"
    ).status_code == 403
    assert client_for(customer).get("/api/warehouse/ingredients/").status_code == 403
    assert client_for(waiter).get("/api/warehouse/ingredients/").status_code == 200


def test_low_stock_creates_one_notification(client_for, owner, warehouse_user, ingredient, manager, waiter):
    client = client_for(warehouse_user)
    # Available 10 -> 9.5, min is 2: still fine.
    client.post(f"/api/warehouse/ingredients/{ingredient.id}/write-off/", {"quantity": "0.5"}, format="json")
    assert Notification.objects.filter(notification_type="LOW_STOCK").count() == 0

    # Cross the threshold.
    res = client.post(
        f"/api/warehouse/ingredients/{ingredient.id}/write-off/", {"quantity": "8"}, format="json"
    )
    assert res.status_code == 201
    assert Notification.objects.filter(notification_type="LOW_STOCK", user=owner).count() == 1
    assert Notification.objects.filter(notification_type="LOW_STOCK", user=manager).count() == 1

    # A second change while the alert is unread does not duplicate it.
    client.post(f"/api/warehouse/ingredients/{ingredient.id}/write-off/", {"quantity": "0.1"}, format="json")
    assert Notification.objects.filter(notification_type="LOW_STOCK", user=owner).count() == 1

    low = client_for(waiter).get("/api/warehouse/ingredients/?low_stock=true")
    assert low.status_code == 200
    assert [i["name"] for i in low.data["results"]] == ["Rice"]


def test_stock_adjust_cannot_go_below_reserved(client_for, warehouse_user, ingredient):
    ingredient.reserved_stock = Decimal("4")
    ingredient.save()
    res = client_for(warehouse_user).post(
        f"/api/warehouse/ingredients/{ingredient.id}/adjust/", {"new_stock": "3"}, format="json"
    )
    assert res.status_code == 400


def test_other_restaurant_cannot_see_ingredients(client_for, other_owner, ingredient):
    res = client_for(other_owner).get("/api/warehouse/ingredients/")
    assert res.status_code == 200
    assert res.data["count"] == 0
    res = client_for(other_owner).get(f"/api/warehouse/ingredients/{ingredient.id}/")
    assert res.status_code == 404
    write = client_for(other_owner).post(
        f"/api/warehouse/ingredients/{ingredient.id}/receive/", {"quantity": "1"}, format="json"
    )
    assert write.status_code == 404
