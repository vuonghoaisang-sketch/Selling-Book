import { useEffect, useRef, useState } from 'react'
import {
  getAdminOrderDetail,
  getAdminOrders,
  ORDER_STATUS_LABELS,
  ORDER_STATUS_TRANSITIONS,
  updateAdminOrderStatus,
} from '../api/adminOrders'

// Chữ trên nút tương ứng với trạng thái đích
const ACTION_LABELS = {
  confirmed: 'Xác nhận đơn',
  shipping: 'Bắt đầu giao hàng',
  delivered: 'Xác nhận đã giao',
  cancelled: 'Hủy đơn',
}

function formatPrice(price) {
  return `${Number(price).toLocaleString('vi-VN')}đ`
}

function getErrorMessage(err, fallbackMessage) {
  if (err instanceof TypeError) {
    return 'Không thể kết nối tới máy chủ. Vui lòng kiểm tra Backend.'
  }
  return err.message || fallbackMessage
}

// Nhãn màu hiển thị trạng thái đơn hàng
function StatusBadge({ status }) {
  return (
    <span className={`order-status order-status-${status}`}>
      {ORDER_STATUS_LABELS[status] || status}
    </span>
  )
}

// Trang quản lý đơn hàng dành cho Admin (BS-18)
// onLogout: hàm do App truyền xuống, gọi khi phiên đăng nhập Admin hết hạn (401)
function AdminOrders({ onLogout }) {
  // Danh sách đơn hàng
  const [orders, setOrders] = useState([])
  const [loadingOrders, setLoadingOrders] = useState(true)
  const [loadError, setLoadError] = useState('')
  // reloadKey tăng lên để tải lại danh sách (bấm "Thử lại" hoặc sau khi gặp lỗi 409)
  const [reloadKey, setReloadKey] = useState(0)

  // Chi tiết đơn hàng đang xem (null nghĩa là đang đóng)
  const [selectedOrderId, setSelectedOrderId] = useState(null)
  const [detail, setDetail] = useState(null)
  const [loadingDetail, setLoadingDetail] = useState(false)
  const [detailError, setDetailError] = useState('')

  // Cập nhật trạng thái
  const [updating, setUpdating] = useState(false)
  const [confirmCancel, setConfirmCancel] = useState(false)
  const [successMessage, setSuccessMessage] = useState('')
  const [actionError, setActionError] = useState('')

  // Giữ hàm onLogout mới nhất, tránh tải lại danh sách mỗi khi App render lại
  const onLogoutRef = useRef(onLogout)
  useEffect(() => {
    onLogoutRef.current = onLogout
  })

  // Đánh số mỗi lần tải chi tiết để bỏ qua kết quả cũ nếu Admin bấm đơn khác quá nhanh
  const detailRequestRef = useRef(0)
  const detailPanelRef = useRef(null)

  // Tải danh sách đơn hàng khi mở trang (và khi reloadKey thay đổi)
  useEffect(() => {
    let ignore = false

    getAdminOrders()
      .then((data) => {
        if (!ignore) setOrders(data)
      })
      .catch((err) => {
        if (ignore) return
        if (err.status === 401) {
          onLogoutRef.current()
          return
        }
        setLoadError(getErrorMessage(err, 'Không thể tải danh sách đơn hàng.'))
      })
      .finally(() => {
        if (!ignore) setLoadingOrders(false)
      })

    return () => {
      ignore = true
    }
  }, [reloadKey])

  // Cuộn tới khung chi tiết khi mở một đơn hàng
  useEffect(() => {
    if (selectedOrderId !== null) {
      detailPanelRef.current?.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
    }
  }, [selectedOrderId])

  // Cho phép nhấn Escape để đóng hộp thoại xác nhận hủy đơn
  useEffect(() => {
    if (!confirmCancel) return undefined

    function handleKeyDown(event) {
      if (event.key === 'Escape' && !updating) {
        setConfirmCancel(false)
      }
    }

    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [confirmCancel, updating])

  function handleRetry() {
    setLoadingOrders(true)
    setLoadError('')
    setReloadKey((key) => key + 1)
  }

  // Gọi API lấy chi tiết một đơn hàng
  async function loadDetail(orderId) {
    const requestId = detailRequestRef.current + 1
    detailRequestRef.current = requestId
    setLoadingDetail(true)
    setDetailError('')

    try {
      const order = await getAdminOrderDetail(orderId)
      if (detailRequestRef.current !== requestId) return
      setDetail(order)
    } catch (err) {
      if (detailRequestRef.current !== requestId) return
      if (err.status === 401) {
        onLogoutRef.current()
        return
      }
      setDetail(null)
      setDetailError(getErrorMessage(err, 'Không thể tải chi tiết đơn hàng.'))
    } finally {
      if (detailRequestRef.current === requestId) setLoadingDetail(false)
    }
  }

  function handleViewDetail(orderId) {
    setSelectedOrderId(orderId)
    setDetail(null)
    setConfirmCancel(false)
    setSuccessMessage('')
    setActionError('')
    loadDetail(orderId)
  }

  function handleCloseDetail() {
    detailRequestRef.current += 1
    setSelectedOrderId(null)
    setDetail(null)
    setDetailError('')
    setLoadingDetail(false)
    setConfirmCancel(false)
  }

  // Bấm nút chuyển trạng thái: hủy đơn thì hỏi xác nhận trước
  function handleStatusClick(newStatus) {
    if (newStatus === 'cancelled') {
      setConfirmCancel(true)
      return
    }
    handleUpdateStatus(newStatus)
  }

  async function handleUpdateStatus(newStatus) {
    if (!detail) return

    // Không gửi yêu cầu nếu chuyển trạng thái trái quy tắc
    const allowed = ORDER_STATUS_TRANSITIONS[detail.status] || []
    if (!allowed.includes(newStatus)) return

    const orderId = detail.id
    setConfirmCancel(false)
    setUpdating(true)
    setActionError('')
    setSuccessMessage('')

    try {
      const updated = await updateAdminOrderStatus(orderId, newStatus)
      // Cập nhật trạng thái mới cho khung chi tiết và dòng tương ứng trong bảng
      setDetail((current) =>
        current && current.id === orderId ? { ...current, status: updated.status } : current
      )
      setOrders((current) =>
        current.map((order) =>
          order.id === orderId ? { ...order, status: updated.status } : order
        )
      )
      setSuccessMessage(
        `Đã cập nhật đơn hàng #${orderId} sang trạng thái "${ORDER_STATUS_LABELS[updated.status]}".`
      )
    } catch (err) {
      if (err.status === 401) {
        onLogoutRef.current()
        return
      }
      setActionError(getErrorMessage(err, 'Không thể cập nhật trạng thái đơn hàng.'))
      // Dữ liệu trên màn hình có thể đã cũ: tải lại danh sách (và chi tiết nếu bị lỗi 409)
      if (err.status === 409 || err.status === 404) {
        setReloadKey((key) => key + 1)
      }
      if (err.status === 409) {
        loadDetail(orderId)
      }
    } finally {
      setUpdating(false)
    }
  }

  // Các trạng thái mà đơn hàng đang xem được phép chuyển sang
  const nextStatuses = detail ? ORDER_STATUS_TRANSITIONS[detail.status] || [] : []

  return (
    <div className="container page">
      <div className="admin-topbar">
        <div>
          <h2 className="admin-heading">Quản lý đơn hàng</h2>
          <p className="admin-subtext">
            Tổng số đơn hàng: <strong>{orders.length}</strong>
          </p>
        </div>
      </div>

      {/* Thông báo kết quả cập nhật trạng thái */}
      {successMessage && (
        <div className="alert alert-success" role="status">
          <span>{successMessage}</span>
          <button
            type="button"
            className="alert-close"
            onClick={() => setSuccessMessage('')}
            aria-label="Đóng thông báo"
          >
            ×
          </button>
        </div>
      )}

      {actionError && (
        <div className="alert alert-error" role="alert">
          <span>{actionError}</span>
          <button
            type="button"
            className="alert-close"
            onClick={() => setActionError('')}
            aria-label="Đóng thông báo"
          >
            ×
          </button>
        </div>
      )}

      {/* Khung chi tiết đơn hàng */}
      {selectedOrderId !== null && (
        <div className="admin-panel" ref={detailPanelRef}>
          <div className="order-detail-header">
            <h3 className="admin-panel-title">Chi tiết đơn hàng #{selectedOrderId}</h3>
            <button
              type="button"
              className="button button-secondary button-small admin-btn"
              onClick={handleCloseDetail}
              disabled={updating}
            >
              Đóng
            </button>
          </div>

          {loadingDetail ? (
            <p className="status-message">Đang tải chi tiết đơn hàng...</p>
          ) : detailError ? (
            <div className="admin-state-box">
              <p className="error-message">{detailError}</p>
              <button
                type="button"
                className="button admin-btn"
                onClick={() => loadDetail(selectedOrderId)}
              >
                Thử lại
              </button>
            </div>
          ) : detail ? (
            <>
              <dl className="order-info">
                <dt>Mã đơn hàng</dt>
                <dd>#{detail.id}</dd>
                <dt>Khách hàng</dt>
                <dd>{detail.customer_name}</dd>
                <dt>Số điện thoại</dt>
                <dd>{detail.customer_phone}</dd>
                <dt>Địa chỉ giao hàng</dt>
                <dd>{detail.customer_address}</dd>
                <dt>Trạng thái</dt>
                <dd>
                  <StatusBadge status={detail.status} />
                </dd>
              </dl>

              <div className="admin-table-wrapper">
                <table className="admin-table">
                  <thead>
                    <tr>
                      <th>Tên sách</th>
                      <th>Tác giả</th>
                      <th>Số lượng</th>
                      <th>Đơn giá</th>
                      <th>Thành tiền</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(detail.items || []).map((item) => (
                      <tr key={item.id}>
                        <td data-label="Tên sách">{item.title}</td>
                        <td data-label="Tác giả">{item.author}</td>
                        <td data-label="Số lượng">{item.quantity}</td>
                        <td data-label="Đơn giá">{formatPrice(item.unit_price)}</td>
                        <td data-label="Thành tiền">{formatPrice(item.subtotal)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <p className="order-total">
                Tổng tiền đơn hàng: {formatPrice(detail.total_amount)}
              </p>

              {/* Chỉ hiện các nút phù hợp với trạng thái hiện tại */}
              <div className="order-actions">
                {nextStatuses.length === 0 ? (
                  <p className="admin-subtext">
                    Đơn hàng đã ở trạng thái kết thúc, không thể thay đổi.
                  </p>
                ) : (
                  nextStatuses.map((status) => (
                    <button
                      key={status}
                      type="button"
                      className={
                        status === 'cancelled'
                          ? 'button button-danger admin-btn'
                          : 'button admin-btn'
                      }
                      onClick={() => handleStatusClick(status)}
                      disabled={updating}
                    >
                      {updating ? 'Đang cập nhật...' : ACTION_LABELS[status]}
                    </button>
                  ))
                )}
              </div>
            </>
          ) : null}
        </div>
      )}

      {/* Danh sách đơn hàng */}
      <div className="admin-panel">
        {loadingOrders ? (
          <p className="status-message">Đang tải danh sách đơn hàng...</p>
        ) : loadError ? (
          <div className="admin-state-box">
            <p className="error-message">{loadError}</p>
            <button type="button" className="button admin-btn" onClick={handleRetry}>
              Thử lại
            </button>
          </div>
        ) : orders.length === 0 ? (
          <div className="admin-state-box">
            <p className="status-message">Chưa có đơn hàng nào.</p>
          </div>
        ) : (
          <div className="admin-table-wrapper">
            <table className="admin-table">
              <thead>
                <tr>
                  <th>Mã đơn</th>
                  <th>Khách hàng</th>
                  <th>Số điện thoại</th>
                  <th>Tổng tiền</th>
                  <th>Trạng thái</th>
                  <th>Thao tác</th>
                </tr>
              </thead>
              <tbody>
                {orders.map((order) => (
                  <tr key={order.id}>
                    <td data-label="Mã đơn">#{order.id}</td>
                    <td data-label="Khách hàng">{order.customer_name}</td>
                    <td data-label="Số điện thoại">{order.customer_phone}</td>
                    <td data-label="Tổng tiền" className="admin-book-price">
                      {formatPrice(order.total_amount)}
                    </td>
                    <td data-label="Trạng thái">
                      <StatusBadge status={order.status} />
                    </td>
                    <td data-label="Thao tác">
                      <button
                        type="button"
                        className="button button-small admin-btn"
                        onClick={() => handleViewDetail(order.id)}
                        disabled={updating}
                      >
                        Xem chi tiết
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Hộp thoại xác nhận trước khi hủy đơn */}
      {confirmCancel && detail && (
        <div
          className="modal-backdrop"
          role="dialog"
          aria-modal="true"
          aria-labelledby="cancel-modal-title"
          onClick={() => {
            if (!updating) setConfirmCancel(false)
          }}
        >
          <div className="modal-card" onClick={(e) => e.stopPropagation()}>
            <h3 id="cancel-modal-title">Xác nhận hủy đơn hàng</h3>
            <p>
              Bạn có chắc chắn muốn hủy đơn hàng <strong>#{detail.id}</strong> của khách{' '}
              <strong>{detail.customer_name}</strong> không? Hành động này không thể hoàn tác.
            </p>
            <div className="modal-actions">
              <button
                type="button"
                className="button button-secondary admin-btn"
                onClick={() => setConfirmCancel(false)}
                disabled={updating}
              >
                Không hủy
              </button>
              <button
                type="button"
                className="button button-danger admin-btn"
                onClick={() => handleUpdateStatus('cancelled')}
                disabled={updating}
              >
                {updating ? 'Đang hủy...' : 'Xác nhận hủy đơn'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

export default AdminOrders