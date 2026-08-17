# Nhật ký kiểm thử (Test Cases) API MedCare

Dưới đây là mô tả kết quả test các luồng API phân quyền theo yêu cầu đề bài.

## Trường hợp 1: Bác sĩ đăng nhập & tạo đơn thuốc
1. **Đăng nhập thành công (Role = `doctor`):** 
   - Bác sĩ gọi `POST /api/v1/medical/login`.
   - Kết quả: Server trả về JWT hợp lệ kèm thời hạn 20 phút.
2. **Tạo đơn thuốc thành công:** 
   - Bác sĩ gửi request tới `POST /api/v1/prescriptions` với Token trong Header.
   - Kết quả: Trả về `200 OK` (Thông báo tạo đơn thuốc thành công).

## Trường hợp 2: Dược sĩ đăng nhập & kiểm tra phân quyền
1. **Đăng nhập thành công (Role = `pharmacist`):** 
   - Dược sĩ gọi `POST /api/v1/medical/login`.
   - Kết quả: Nhận được Token hợp lệ có chứa claim `role: pharmacist`.
2. **Gọi API tạo đơn thuốc (Bị từ chối):** 
   - Dược sĩ thử gọi API `POST /api/v1/prescriptions`.
   - Kết quả: Trả về lỗi `403 Forbidden` do `role_checker` chặn lại vì không đủ quyền hạn.
3. **Gọi API xem đơn thuốc (Thành công):** 
   - Dược sĩ gửi request tới `GET /api/v1/prescriptions/view`.
   - Kết quả: Trả về `200 OK` do route này cho phép cả `doctor` và `pharmacist`.

## Trường hợp 3: Gọi API với Token giả mạo/chỉnh sửa
1. **Tình huống:** Kẻ xấu (hoặc nhân viên cố tình thao tác) có một Token hợp lệ nhưng đã tự sửa đổi 1 ký tự trong chuỗi Token đó nhằm qua mặt hệ thống.
2. **Gọi API:** Gửi token đã sửa lên API `GET /api/v1/prescriptions/view`.
3. **Kết quả:** Lập tức bị chặn và trả về lỗi `401 Unauthorized` (Token không hợp lệ hoặc sai chữ ký - do PyJWT phát hiện chữ ký không khớp).
