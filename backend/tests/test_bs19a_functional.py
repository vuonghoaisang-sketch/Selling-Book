import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from werkzeug.security import generate_password_hash

from backend.app import create_app
from backend.db import check_db_connection, get_database_url
from backend.models import Admin, Base, Book, Order, OrderItem


@pytest.fixture
def session_factory():
    """Database SQLite in-memory cho kiểm thử chức năng cô lập."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    yield sessionmaker(bind=engine)
    engine.dispose()


@pytest.fixture
def client(session_factory, monkeypatch):
    monkeypatch.setenv("FLASK_SECRET_KEY", "test-secret-key-bs19a")
    app = create_app(session_factory=session_factory)
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


@pytest.fixture
def admin_client(client, session_factory):
    with session_factory() as db_session:
        db_session.add(
            Admin(
                username="admin_bs19a",
                password_hash=generate_password_hash("secret123"),
            )
        )
        db_session.commit()

    resp = client.post(
        "/api/auth/login",
        json={"username": "admin_bs19a", "password": "secret123"},
    )
    assert resp.status_code == 200
    return client


def add_book(session_factory, title="Sách mẫu", author="Tác giả", price=50000, stock=10):
    with session_factory() as db_session:
        book = Book(title=title, author=author, price=price, stock=stock)
        db_session.add(book)
        db_session.commit()
        db_session.refresh(book)
        return book.id


# ==============================================================================
# PHẦN 1: BỔ SUNG CÁC TRƯỜNG HỢP BIÊN CÒN THIẾU TRÊN CÁC NHÓM API
# ==============================================================================


def test_public_books_sorted_by_id_and_invalid_id_returns_404(client, session_factory):
    """GET /api/books sắp xếp tăng dần theo ID; ID <= 0 hoặc không phải số trả về 404."""
    id_1 = add_book(session_factory, title="Sách 1")
    id_2 = add_book(session_factory, title="Sách 2")
    id_3 = add_book(session_factory, title="Sách 3")

    resp = client.get("/api/books")
    assert resp.status_code == 200
    assert [b["id"] for b in resp.get_json()] == [id_1, id_2, id_3]

    assert client.get("/api/books/0").status_code == 404
    assert client.get("/api/books/abc").status_code == 404


def test_login_trims_username_and_rejects_non_json(client, session_factory):
    """POST /api/auth/login tự cắt khoảng trắng username và từ chối body không phải JSON."""
    with session_factory() as db_session:
        db_session.add(
            Admin(
                username="admin_trim",
                password_hash=generate_password_hash("pass123"),
            )
        )
        db_session.commit()

    non_json_resp = client.post(
        "/api/auth/login", data="not-json", content_type="text/plain"
    )
    assert non_json_resp.status_code == 400

    login_resp = client.post(
        "/api/auth/login",
        json={"username": "  admin_trim  ", "password": "pass123"},
    )
    assert login_resp.status_code == 200
    assert login_resp.get_json()["admin"]["username"] == "admin_trim"


def test_auth_me_rejects_when_admin_deleted_from_db(admin_client, session_factory):
    """GET /api/auth/me trả về 401 nếu tài khoản Admin của session đã bị xóa khỏi DB."""
    with session_factory() as db_session:
        for admin in db_session.scalars(select(Admin)).all():
            db_session.delete(admin)
        db_session.commit()

    resp = admin_client.get("/api/auth/me")
    assert resp.status_code == 401
    assert resp.get_json() == {"error": "Unauthorized"}


def test_delete_book_used_in_order_returns_409_conflict(admin_client, session_factory):
    """DELETE /api/admin/books/<id> trả về 409 nếu sách đã nằm trong đơn hàng."""
    book_id = add_book(session_factory, title="Sách đã đặt", price=60000, stock=5)

    order_resp = admin_client.post(
        "/api/orders",
        json={
            "customer_name": "Trần Văn B",
            "phone": "0909888777",
            "shipping_address": "12 Lê Lợi",
            "items": [{"book_id": book_id, "quantity": 1}],
        },
    )
    assert order_resp.status_code == 201

    delete_resp = admin_client.delete(f"/api/admin/books/{book_id}")
    assert delete_resp.status_code == 409
    assert delete_resp.get_json() == {
        "error": "Book is used in orders and cannot be deleted"
    }

    # Sách vẫn còn nguyên trong database
    with session_factory() as db_session:
        book = db_session.get(Book, book_id)
        assert book is not None
        assert book.stock == 4


def test_create_order_trims_customer_fields(client, session_factory):
    """POST /api/orders cắt khoảng trắng thừa của tên, SĐT và địa chỉ trước khi lưu DB."""
    book_id = add_book(session_factory, price=45000, stock=5)

    resp = client.post(
        "/api/orders",
        json={
            "customer_name": "  Nguyễn Thị D  ",
            "phone": "  0912345678  ",
            "shipping_address": "  99 Nguyễn Huệ, Huế  ",
            "items": [{"book_id": book_id, "quantity": 2}],
        },
    )
    assert resp.status_code == 201
    order_id = resp.get_json()["order"]["id"]

    with session_factory() as db_session:
        order = db_session.get(Order, order_id)
        assert order.customer_name == "Nguyễn Thị D"
        assert order.customer_phone == "0912345678"
        assert order.customer_address == "99 Nguyễn Huệ, Huế"


def test_admin_update_status_non_json_returns_400(admin_client, session_factory):
    """PATCH /api/admin/orders/<id>/status với body không phải JSON trả về 400."""
    book_id = add_book(session_factory, stock=5)
    order_resp = admin_client.post(
        "/api/orders",
        json={
            "customer_name": "Khách Test",
            "phone": "0901112223",
            "shipping_address": "Địa chỉ Test",
            "items": [{"book_id": book_id, "quantity": 1}],
        },
    )
    order_id = order_resp.get_json()["order"]["id"]

    resp = admin_client.patch(
        f"/api/admin/orders/{order_id}/status",
        data="invalid-body",
        content_type="text/plain",
    )
    assert resp.status_code == 400
    assert resp.get_json() == {"error": "Request body must be a JSON object"}


def test_restored_stock_after_cancel_can_be_ordered_again(admin_client, session_factory):
    """Sau khi hủy đơn và hoàn kho, khách hàng mới có thể đặt lại đúng số lượng tồn kho."""
    book_id = add_book(session_factory, price=70000, stock=4)

    # Đơn 1 mua hết 4 cuốn -> tồn kho còn 0
    first_order = admin_client.post(
        "/api/orders",
        json={
            "customer_name": "Khách 1",
            "phone": "0901000001",
            "shipping_address": "Địa chỉ 1",
            "items": [{"book_id": book_id, "quantity": 4}],
        },
    )
    assert first_order.status_code == 201
    order_1_id = first_order.get_json()["order"]["id"]

    # Hủy đơn 1 -> hoàn lại 4 cuốn vào kho
    cancel_resp = admin_client.patch(
        f"/api/admin/orders/{order_1_id}/status", json={"status": "cancelled"}
    )
    assert cancel_resp.status_code == 200

    # Đặt vượt 4 cuốn (5 cuốn) -> bị từ chối 409
    over_order = admin_client.post(
        "/api/orders",
        json={
            "customer_name": "Khách 2",
            "phone": "0901000002",
            "shipping_address": "Địa chỉ 2",
            "items": [{"book_id": book_id, "quantity": 5}],
        },
    )
    assert over_order.status_code == 409

    # Đặt đúng 4 cuốn vừa hoàn kho -> thành công 201, tồn kho về 0
    second_order = admin_client.post(
        "/api/orders",
        json={
            "customer_name": "Khách 2",
            "phone": "0901000002",
            "shipping_address": "Địa chỉ 2",
            "items": [{"book_id": book_id, "quantity": 4}],
        },
    )
    assert second_order.status_code == 201
    with session_factory() as db_session:
        assert db_session.get(Book, book_id).stock == 0


# ==============================================================================
# PHẦN 2: KIỂM THỬ TÍCH HỢP TRỰC TIẾP TRÊN POSTGRESQL 17 (ROLLBACK AN TOÀN)
# ==============================================================================

PG_AVAILABLE, _ = check_db_connection()


@pytest.fixture
def pg_isolated_session_factory():
    """Kết nối PostgreSQL 17 thật nhưng bọc trong transaction ngoài và rollback sau test."""
    if not PG_AVAILABLE:
        pytest.skip("PostgreSQL 17 không hoạt động")

    engine = create_engine(get_database_url())
    connection = engine.connect()
    outer_transaction = connection.begin()
    factory = sessionmaker(bind=connection, join_transaction_mode="create_savepoint")

    yield factory

    outer_transaction.rollback()
    connection.close()
    engine.dispose()


@pytest.fixture
def pg_admin_client(pg_isolated_session_factory, monkeypatch):
    monkeypatch.setenv("FLASK_SECRET_KEY", "test-pg-secret-key-bs19a")
    app = create_app(session_factory=pg_isolated_session_factory)
    app.config["TESTING"] = True

    with pg_isolated_session_factory() as db_session:
        db_session.add(
            Admin(
                username="pg_temp_admin_bs19a",
                password_hash=generate_password_hash("pgsecret123"),
            )
        )
        db_session.commit()

    with app.test_client() as test_client:
        login_resp = test_client.post(
            "/api/auth/login",
            json={"username": "pg_temp_admin_bs19a", "password": "pgsecret123"},
        )
        assert login_resp.status_code == 200
        yield test_client


def test_postgres_order_lifecycle_and_stock_integrity(
    pg_admin_client, pg_isolated_session_factory
):
    """Kiểm thử đặt hàng, lưu orders/order_items/total_amount và hủy hoàn kho trên PostgreSQL 17."""
    with pg_isolated_session_factory() as db_session:
        book_a = Book(title="PG Test Book A", author="Author A", price=80000, stock=6)
        book_b = Book(title="PG Test Book B", author="Author B", price=40000, stock=3)
        db_session.add_all([book_a, book_b])
        db_session.commit()
        book_a_id, book_b_id = book_a.id, book_b.id

    # 1. Đặt hàng qua API thật trên PostgreSQL 17
    create_resp = pg_admin_client.post(
        "/api/orders",
        json={
            "customer_name": "Khách PostgreSQL",
            "phone": "0987654321",
            "shipping_address": "100 Trần Hưng Đạo, Huế",
            "items": [
                {"book_id": book_a_id, "quantity": 2},
                {"book_id": book_b_id, "quantity": 3},
            ],
        },
    )
    assert create_resp.status_code == 201
    order_id = create_resp.get_json()["order"]["id"]

    # 2. Truy vấn trực tiếp PostgreSQL kiểm tra orders, order_items, total_amount và stock
    with pg_isolated_session_factory() as db_session:
        order = db_session.get(Order, order_id)
        assert order is not None
        assert order.status == "pending"
        assert order.total_amount == 2 * 80000 + 3 * 40000 == 280000
        assert len(order.items) == 2
        assert db_session.get(Book, book_a_id).stock == 4
        assert db_session.get(Book, book_b_id).stock == 0

    # 3. Admin hủy đơn -> PostgreSQL hoàn kho đầy đủ
    cancel_resp = pg_admin_client.patch(
        f"/api/admin/orders/{order_id}/status", json={"status": "cancelled"}
    )
    assert cancel_resp.status_code == 200
    with pg_isolated_session_factory() as db_session:
        assert db_session.get(Order, order_id).status == "cancelled"
        assert db_session.get(Book, book_a_id).stock == 6
        assert db_session.get(Book, book_b_id).stock == 3


def test_postgres_check_constraints_reject_negative_stock(pg_isolated_session_factory):
    """Kiểm tra PostgreSQL 17 thực thi CheckConstraint (không cho phép stock < 0)."""
    with pg_isolated_session_factory() as db_session:
        invalid_book = Book(
            title="Sách tồn kho âm", author="Tester", price=10000, stock=-1
        )
        db_session.add(invalid_book)
        with pytest.raises(IntegrityError):
            db_session.commit()
        db_session.rollback()
