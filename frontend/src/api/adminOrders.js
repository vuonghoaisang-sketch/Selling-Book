// Các hàm gọi API quản lý đơn hàng dành cho Admin (BS-17)
// Luôn gọi kèm credentials: 'include' để trình duyệt đính kèm Flask Session cookie
const API_URL = import.meta.env.VITE_API_URL || ''

// Tên hiển thị của từng trạng thái đơn hàng
export const ORDER_STATUS_LABELS = {
  pending: 'Chờ xác nhận',
  confirmed: 'Đã xác nhận',
  shipping: 'Đang giao',
  delivered: 'Đã giao',
  cancelled: 'Đã hủy',
}

// Quy tắc chuyển trạng thái (giống Backend BS-17, chỉ dùng để ẩn/hiện nút)
// delivered và cancelled là trạng thái kết thúc nên không có bước tiếp theo
export const ORDER_STATUS_TRANSITIONS = {
  pending: ['confirmed', 'cancelled'],
  confirmed: ['shipping', 'cancelled'],
  shipping: ['delivered'],
  delivered: [],
  cancelled: [],
}

// Backend trả lỗi bằng tiếng Anh nên đổi sang tiếng Việt theo mã HTTP
function formatApiError(status, fallbackMessage) {
  if (status === 401) {
    return 'Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.'
  }
  if (status === 400) {
    return 'Dữ liệu gửi lên không hợp lệ.'
  }
  if (status === 404) {
    return 'Không tìm thấy đơn hàng này.'
  }
  if (status === 409) {
    return 'Không thể chuyển đơn hàng sang trạng thái này. Vui lòng tải lại đơn hàng.'
  }
  if (status >= 500) {
    return 'Lỗi máy chủ. Vui lòng thử lại sau.'
  }
  return fallbackMessage
}

function createApiError(status, message) {
  const error = new Error(message)
  error.status = status
  return error
}

async function requestAdminOrders(path, options, fallbackMessage, validateData) {
  const response = await fetch(`${API_URL}${path}`, {
    ...options,
    credentials: 'include',
  })

  const data = await response.json().catch(() => null)

  if (!response.ok) {
    throw createApiError(
      response.status,
      formatApiError(response.status, fallbackMessage)
    )
  }

  if (validateData && !validateData(data)) {
    throw createApiError(response.status, 'Phản hồi từ máy chủ không hợp lệ.')
  }

  return data
}

// 1. Lấy danh sách đơn hàng (GET /api/admin/orders)
// Backend trả về { orders: [...] }, đã sắp xếp đơn mới nhất lên đầu
export async function getAdminOrders() {
  const data = await requestAdminOrders(
    '/api/admin/orders',
    { method: 'GET' },
    'Không thể tải danh sách đơn hàng.',
    (body) => body !== null && Array.isArray(body.orders)
  )
  return data.orders
}

// 2. Xem chi tiết một đơn hàng (GET /api/admin/orders/<id>)
// Backend trả về { order: {..., items: [...]} }
export async function getAdminOrderDetail(orderId) {
  const data = await requestAdminOrders(
    `/api/admin/orders/${orderId}`,
    { method: 'GET' },
    'Không thể tải chi tiết đơn hàng.',
    (body) => body !== null && typeof body.order === 'object' && body.order !== null
  )
  return data.order
}

// 3. Cập nhật trạng thái đơn hàng (PATCH /api/admin/orders/<id>/status)
// Backend trả về { message, order } với order là thông tin tóm tắt (không có items)
export async function updateAdminOrderStatus(orderId, status) {
  const data = await requestAdminOrders(
    `/api/admin/orders/${orderId}/status`,
    {
      method: 'PATCH',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ status }),
    },
    'Không thể cập nhật trạng thái đơn hàng. Vui lòng thử lại.',
    (body) => body !== null && typeof body.order === 'object' && body.order !== null
  )
  return data.order
}