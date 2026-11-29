import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool
from werkzeug.security import generate_password_hash

from backend.app import create_app
from backend.models import Admin, Base, Book, Order


@pytest.fixture
def session_factory():
    """Tạo database SQLite tạm trong bộ nhớ, không đụng đến PostgreSQL thật."""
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
    """Tạo Flask test client với SECRET_KEY giả lập cho session."""
    monkeypatch.setenv("FLASK_SECRET_KEY", "test-secret-key-not-for-prod")
    app = create_app(session_factory=session_factory)
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


@pytest.fixture
def admin_client(client, session_factory):
    """Test client đã đăng nhập bằng tài khoản Admin mẫu."""
    with session_factory() as db_session:
        db_session.add(
            Admin(
                username="admin_test",
                password_hash=generate_password_hash("secret123"),
            )
        )
        db_session.commit()

    response = client.post(
        "/api/auth/login",
        json={"username": "admin_test", "password": "secret123"},
    )
    assert response.status_code == 200
    return client


def add_book(session_factory, title="Dế Mèn Phiêu Lưu Ký", author="Tô Hoài",
             price=50000, stock=10):
    """Thêm một cuốn sách vào database tạm và trả về id của nó."""
    with session_factory() as db_session:
        book = Book(
            title=title,
            author=author,
            description=None,
            price=price,
            stock=stock,
        )
        db_session.add(book)
        db_session.commit()
        db_session.refresh(book)
        return book.id


def create_sample_order(client, items, customer_name="Nguyễn Văn A"):
    """Tạo đơn hàng qua API công khai POST /api/orders và trả về order_id."""
    response = client.post(
        "/api/orders",
        json={
            "customer_name": customer_name,
            "phone": "0901234567",
            "shipping_address": "123 Đường ABC",
            "items": items,
        },
    )
    assert response.status_code == 201
    return response.get_json()["order"]["id"]


def get_book_stock(session_factory, book_id):
    with session_factory() as db_session:
        return db_session.get(Book, book_id).stock


def get_order_status(session_factory, order_id):
    with session_factory() as db_session:
        return db_session.get(Order, order_id).status


# ---------- 1, 2, 3: Danh sách đơn hàng ----------

def test_admin_list_orders_empty(admin_client):
    """Khi chưa có đơn hàng, GET /api/admin/orders trả về 200 với orders: []."""
    response = admin_client.get("/api/admin/orders")

    assert response.status_code == 200
    assert response.get_json() == {"orders": []}


def test_admin_list_orders_descending_order(admin_client, session_factory):
    """Admin lấy danh sách đơn hàng sắp xếp theo ID giảm dần."""
    book_id = add_book(session_factory, price=40000, stock=10)
    first_id = create_sample_order(
        admin_client, [{"book_id": book_id, "quantity": 1}], customer_name="Khách 1"
    )
    second_id = create_sample_order(
        admin_client, [{"book_id": book_id, "quantity": 2}], customer_name="Khách 2"
    )

    response = admin_client.get("/api/admin/orders")

    assert response.status_code == 200
    orders = response.get_json()["orders"]
    assert [order["id"] for order in orders] == [second_id, first_id]
    assert orders[0] == {
        "id": second_id,
        "customer_name": "Khách 2",
        "customer_phone": "0901234567",
        "customer_address": "123 Đường ABC",
        "status": "pending",
        "total_amount": 80000,
    }


# ---------- 4, 5, 6: Chi tiết đơn hàng & 404 ----------

def test_admin_get_order_detail_success(admin_client, session_factory):
    """Xem chi tiết đơn hàng gồm thông tin khách, tổng tiền và từng sản phẩm với subtotal."""
    book_1 = add_book(session_factory, title="Sách A", author="Tác giả A", price=60000, stock=10)
    book_2 = add_book(session_factory, title="Sách B", author="Tác giả B", price=35000, stock=5)
    order_id = create_sample_order(
        admin_client,
        [{"book_id": book_1, "quantity": 2}, {"book_id": book_2, "quantity": 3}],
    )

    response = admin_client.get(f"/api/admin/orders/{order_id}")

    assert response.status_code == 200
    order = response.get_json()["order"]
    assert order["id"] == order_id
    assert order["customer_name"] == "Nguyễn Văn A"
    assert order["customer_phone"] == "0901234567"
    assert order["customer_address"] == "123 Đường ABC"
    assert order["status"] == "pending"
    assert order["total_amount"] == 225000
    assert len(order["items"]) == 2
    assert order["items"][0] == {
        "id": order["items"][0]["id"],
        "book_id": book_1,
        "title": "Sách A",
        "author": "Tác giả A",
        "quantity": 2,
        "unit_price": 60000,
        "subtotal": 120000,
    }
    assert order["items"][1] == {
        "id": order["items"][1]["id"],
        "book_id": book_2,
        "title": "Sách B",
        "author": "Tác giả B",
        "quantity": 3,
        "unit_price": 35000,
        "subtotal": 105000,
    }


def test_admin_order_not_found_returns_404(admin_client):
    """Không tìm thấy đơn hàng ở cả GET detail và PATCH status đều trả về 404."""
    detail_resp = admin_client.get("/api/admin/orders/999")
    patch_resp = admin_client.patch(
        "/api/admin/orders/999/status", json={"status": "confirmed"}
    )

    assert detail_resp.status_code == 404
    assert detail_resp.get_json() == {"error": "Order not found"}
    assert patch_resp.status_code == 404
    assert patch_resp.get_json() == {"error": "Order not found"}


# ---------- 7, 8: Bảo vệ xác thực Admin ----------

@pytest.mark.parametrize(
    "method, url, body",
    [
        ("GET", "/api/admin/orders", None),
        ("GET", "/api/admin/orders/1", None),
        ("PATCH", "/api/admin/orders/1/status", {"status": "confirmed"}),
    ],
)
def test_admin_orders_require_login(client, session_factory, method, url, body):
    """Chưa đăng nhập bị từ chối 401 ở cả 3 API quản lý đơn hàng."""
    book_id = add_book(session_factory, stock=10)
    order_id = create_sample_order(client, [{"book_id": book_id, "quantity": 2}])
    assert order_id == 1

    response = client.open(url, method=method, json=body)

    assert response.status_code == 401
    assert response.get_json() == {"error": "Unauthorized"}
    assert get_order_status(session_factory, order_id) == "pending"


def test_admin_orders_reject_deleted_admin_session(admin_client, session_factory):
    """Session cũ nhưng Admin đã bị xóa trong DB vẫn bị từ chối 401."""
    book_id = add_book(session_factory, stock=10)
    order_id = create_sample_order(admin_client, [{"book_id": book_id, "quantity": 1}])

    with session_factory() as db_session:
        for admin in db_session.scalars(select(Admin)).all():
            db_session.delete(admin)
        db_session.commit()

    assert admin_client.get("/api/admin/orders").status_code == 401
    assert admin_client.get(f"/api/admin/orders/{order_id}").status_code == 401
    assert admin_client.patch(
        f"/api/admin/orders/{order_id}/status", json={"status": "confirmed"}
    ).status_code == 401


# ---------- 9, 10, 11: Chuyển trạng thái hợp lệ / không hợp lệ / lỗi input ----------

def test_valid_order_status_lifecycle(admin_client, session_factory):
    """Chuyển trạng thái tuần tự pending -> confirmed -> shipping -> delivered và no-op."""
    book_id = add_book(session_factory, stock=10)
    order_id = create_sample_order(admin_client, [{"book_id": book_id, "quantity": 2}])

    for next_status in ("confirmed", "confirmed", "shipping", "delivered"):
        resp = admin_client.patch(
            f"/api/admin/orders/{order_id}/status",
            json={"status": next_status},
        )
        assert resp.status_code == 200
        assert resp.get_json()["order"]["status"] == next_status
        assert get_order_status(session_factory, order_id) == next_status

    # Đã trừ kho 2 khi đặt hàng, các bước giao hàng không làm thay đổi kho
    assert get_book_stock(session_factory, book_id) == 8


@pytest.mark.parametrize(
    "start_status, target_status",
    [
        ("pending", "shipping"),
        ("pending", "delivered"),
        ("confirmed", "pending"),
        ("confirmed", "delivered"),
        ("shipping", "pending"),
        ("shipping", "confirmed"),
        ("shipping", "cancelled"),
        ("delivered", "pending"),
        ("delivered", "confirmed"),
        ("delivered", "shipping"),
        ("delivered", "cancelled"),
        ("cancelled", "pending"),
        ("cancelled", "confirmed"),
        ("cancelled", "shipping"),
        ("cancelled", "delivered"),
    ],
)
def test_invalid_status_transitions_return_409(
    admin_client, session_factory, start_status, target_status
):
    """Chuyển trạng thái sai quy tắc bị từ chối với HTTP 409 và không đổi dữ liệu."""
    book_id = add_book(session_factory, stock=10)
    order_id = create_sample_order(admin_client, [{"book_id": book_id, "quantity": 2}])

    with session_factory() as db_session:
        order = db_session.get(Order, order_id)
        order.status = start_status
        db_session.commit()

    resp = admin_client.patch(
        f"/api/admin/orders/{order_id}/status",
        json={"status": target_status},
    )

    assert resp.status_code == 409
    assert "error" in resp.get_json()
    assert get_order_status(session_factory, order_id) == start_status
    assert get_book_stock(session_factory, book_id) == 8


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"status": ""},
        {"status": "   "},
        {"status": None},
        {"status": 123},
        {"status": "unknown_status"},
        ["not", "object"],
    ],
)
def test_unsupported_or_invalid_status_payload_returns_400(
    admin_client, session_factory, body
):
    """Thiếu status, sai kiểu hoặc status không được hỗ trợ trả về 400."""
    book_id = add_book(session_factory, stock=10)
    order_id = create_sample_order(admin_client, [{"book_id": book_id, "quantity": 1}])

    resp = admin_client.patch(f"/api/admin/orders/{order_id}/status", json=body)

    assert resp.status_code == 400
    assert "error" in resp.get_json()
    assert get_order_status(session_factory, order_id) == "pending"


# ---------- 12, 13, 14: Hủy đơn và hoàn kho ----------

@pytest.mark.parametrize("via_confirmed", [False, True])
def test_cancel_order_restores_stock(admin_client, session_factory, via_confirmed):
    """Hủy đơn từ pending hoặc confirmed hoàn lại đúng số lượng tồn kho cho từng sách."""
    book_1 = add_book(session_factory, title="Sách 1", stock=10)
    book_2 = add_book(session_factory, title="Sách 2", stock=5)
    order_id = create_sample_order(
        admin_client,
        [{"book_id": book_1, "quantity": 3}, {"book_id": book_2, "quantity": 2}],
    )
    assert get_book_stock(session_factory, book_1) == 7
    assert get_book_stock(session_factory, book_2) == 3

    if via_confirmed:
        assert admin_client.patch(
            f"/api/admin/orders/{order_id}/status", json={"status": "confirmed"}
        ).status_code == 200

    cancel_resp = admin_client.patch(
        f"/api/admin/orders/{order_id}/status", json={"status": "cancelled"}
    )

    assert cancel_resp.status_code == 200
    assert cancel_resp.get_json()["order"]["status"] == "cancelled"
    assert get_order_status(session_factory, order_id) == "cancelled"
    assert get_book_stock(session_factory, book_1) == 10
    assert get_book_stock(session_factory, book_2) == 5


def test_resend_cancelled_does_not_restore_stock_twice(admin_client, session_factory):
    """Gửi lại trạng thái cancelled cho đơn đã hủy không hoàn kho thêm lần nữa."""
    book_id = add_book(session_factory, stock=10)
    order_id = create_sample_order(admin_client, [{"book_id": book_id, "quantity": 4}])
    assert get_book_stock(session_factory, book_id) == 6

    first_cancel = admin_client.patch(
        f"/api/admin/orders/{order_id}/status", json={"status": "cancelled"}
    )
    assert first_cancel.status_code == 200
    assert get_book_stock(session_factory, book_id) == 10

    second_cancel = admin_client.patch(
        f"/api/admin/orders/{order_id}/status", json={"status": "cancelled"}
    )
    assert second_cancel.status_code == 200
    assert second_cancel.get_json()["order"]["status"] == "cancelled"
    assert get_book_stock(session_factory, book_id) == 10


@pytest.mark.parametrize("status", ["shipping", "delivered"])
def test_cannot_cancel_shipping_or_delivered_order(admin_client, session_factory, status):
    """Không cho phép hủy đơn đang shipping hoặc đã delivered; kho giữ nguyên."""
    book_id = add_book(session_factory, stock=10)
    order_id = create_sample_order(admin_client, [{"book_id": book_id, "quantity": 3}])

    admin_client.patch(f"/api/admin/orders/{order_id}/status", json={"status": "confirmed"})
    admin_client.patch(f"/api/admin/orders/{order_id}/status", json={"status": "shipping"})
    if status == "delivered":
        admin_client.patch(
            f"/api/admin/orders/{order_id}/status", json={"status": "delivered"}
        )

    resp = admin_client.patch(
        f"/api/admin/orders/{order_id}/status", json={"status": "cancelled"}
    )

    assert resp.status_code == 409
    assert get_order_status(session_factory, order_id) == status
    assert get_book_stock(session_factory, book_id) == 7


# ---------- 15: Rollback khi lỗi xảy ra ----------

def test_cancel_order_rollback_on_commit_failure(
    admin_client, session_factory, monkeypatch
):
    """Nếu commit lỗi khi hủy đơn, rollback toàn bộ để status và stock giữ nguyên."""
    book_id = add_book(session_factory, stock=10)
    order_id = create_sample_order(admin_client, [{"book_id": book_id, "quantity": 3}])
    assert get_book_stock(session_factory, book_id) == 7

    def broken_commit(self):
        raise SQLAlchemyError("lỗi giả lập nội bộ: secret_db_info")

    monkeypatch.setattr(Session, "commit", broken_commit)

    resp = admin_client.patch(
        f"/api/admin/orders/{order_id}/status", json={"status": "cancelled"}
    )

    assert resp.status_code == 500
    body = resp.get_json()
    assert "error" in body
    assert "secret_db_info" not in body["error"]
    assert "Traceback" not in resp.get_data(as_text=True)

    monkeypatch.undo()
    assert get_order_status(session_factory, order_id) == "pending"
    assert get_book_stock(session_factory, book_id) == 7


# ---------- 16: Các API đặt hàng và quản lý sách cũ vẫn hoạt động ----------

def test_existing_order_and_admin_books_apis_still_work(admin_client, session_factory):
    """API POST /api/orders và GET /api/admin/books vẫn hoạt động bình thường."""
    book_id = add_book(session_factory, title="Sách hiện có", stock=5)

    books_resp = admin_client.get("/api/admin/books")
    assert books_resp.status_code == 200
    assert len(books_resp.get_json()) == 1

    order_resp = admin_client.post(
        "/api/orders",
        json={
            "customer_name": "Lê Văn C",
            "phone": "0912345678",
            "shipping_address": "456 Đường XYZ",
            "items": [{"book_id": book_id, "quantity": 2}],
        },
    )
    assert order_resp.status_code == 201
    assert get_book_stock(session_factory, book_id) == 3
