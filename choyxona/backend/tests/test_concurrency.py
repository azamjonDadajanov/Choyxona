"""Concurrency checks for stock reservation.

SQLite does not support row-level locks (`SELECT ... FOR UPDATE` is a no-op)
and in-memory databases cannot be shared between threads, so these tests run
only against PostgreSQL (TEST_DB_ENGINE=postgres).
"""
import threading

import pytest
from django.db import close_old_connections, connection

from apps.orders import services as order_services
from apps.warehouse import services as warehouse_services

pytestmark = pytest.mark.django_db(transaction=True)


requires_postgres = pytest.mark.skipif(
    connection.vendor != "postgresql",
    reason="Row locks require PostgreSQL. Set TEST_DB_ENGINE=postgres to run this test.",
)


@requires_postgres
def test_concurrent_reservations_do_not_oversell(customer, waiter, menu_item, ingredient, recipe, restaurant):
    # Only 3 portions of rice are available (0.2 kg each). Two orders want 2 portions each.
    ingredient.current_stock = 0.6
    ingredient.save()
    order_ids = []
    for _ in range(2):
        order, _ = order_services.create_order(
            restaurant=restaurant, actor=customer, items=[{"menu_item": menu_item.id, "quantity": 2}], customer=customer
        )
        order_ids.append(order.id)

    barrier = threading.Barrier(2)
    results = []

    def worker(order_id):
        close_old_connections()
        barrier.wait()
        try:
            order_services.transition_order(order_id, "accept", waiter)
            results.append("ok")
        except Exception as exc:  # BusinessError expected for one worker
            results.append(str(exc))
        finally:
            close_old_connections()

    threads = [threading.Thread(target=worker, args=(oid,)) for oid in order_ids]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert results.count("ok") == 1, results
    ingredient.refresh_from_db()
    assert ingredient.reserved_stock <= ingredient.current_stock


@requires_postgres
def test_concurrent_stock_outflow_never_goes_negative(ingredient, warehouse_user):
    ingredient.current_stock = 5
    ingredient.save()
    barrier = threading.Barrier(2)
    results = []

    def worker():
        close_old_connections()
        barrier.wait()
        try:
            warehouse_services.write_off_stock(ingredient.pk, 4, user=warehouse_user, note="race")
            results.append("ok")
        except Exception as exc:
            results.append(str(exc))
        finally:
            close_old_connections()

    threads = [threading.Thread(target=worker) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert results.count("ok") == 1, results
    ingredient.refresh_from_db()
    assert ingredient.current_stock == 1


def test_disabled_without_postgres():
    if connection.vendor != "postgresql":
        pytest.skip("Concurrency tests require PostgreSQL row locks.")
