# 📱 Phone Remote — Điều khiển điện thoại từ máy tính

## Cần gì?

1. **ADB** (Android Debug Bridge) — đã có sẵn trên máy
2. **Python 3** — đã có sẵn trên máy
3. **USB Debugging** bật trên điện thoại
4. Cáp USB nối điện thoại với máy tính

## Bật USB Debugging trên điện thoại

1. Vào **Cài đặt** → **Giới thiệu về điện thoại**
2. Nhấn **Số bản dựng** (Build Number) 7 lần → hiện "Chế độ nhà phát triển đã bật"
3. Quay lại Cài đặt → **Tùy chọn nhà phát triển** (Developer Options)
4. Bật **USB Debugging**
5. Cắm cáp USB vào máy tính, nhấn **Cho phép** khi điện thoại hỏi

## Chạy ứng dụng

```bash
cd phone-remote
pip3 install flask
python3 app.py
```

Mở trình duyệt: **http://localhost:5000**

## Tính năng

| Tính năng | Mô tả |
|-----------|-------|
| 🖥️ Xem màn hình | Thấy màn hình điện thoại trên máy tính |
| 👆 Chạm / Vuốt | Nhấn hoặc kéo trên hình để điều khiển |
| ⌨️ Gõ chữ | Gõ văn bản từ bàn phím, kể cả tiếng Việt |
| 🔙 Điều hướng | Nút Back, Home, Recent |
| 🔊 Âm lượng | Tăng/giảm/tắt tiếng |
| 📦 Ứng dụng | Xem, mở, dừng, gỡ, cài APK |
| 📁 Quản lý tệp | Duyệt, tải về, tải lên tệp |
| 📸 Chụp màn hình | Lưu ảnh ra Desktop |
| 🔄 Xoay màn hình | Dọc/ngang |
| 📡 Wi-Fi | Kết nối qua Wi-Fi, không cần cáp |
| 📋 Phần tử | Xem danh sách nút/ô nhập, nhấn trực tiếp |

## Wi-Fi (v4)

Kết nối không dây — không cần cáp USB nữa.

**Cách 1: Từ USB sang Wi-Fi**
```bash
python3 phone.py connect
```
Điện thoại cần đang kết nối USB và bật Wi-Fi. Lệnh này tự chuyển sang Wi-Fi.

**Cách 2: Ghép nối không dây (Android 11+)**
1. Trên điện thoại: Cài đặt → Tùy chọn nhà phát triển → Gỡ lỗi không dây → Ghép nối
2. Ghi lại địa chỉ IP:port và mã ghép nối
3. `python3 phone.py pair <ip:port> <mã>`
4. `python3 phone.py connect <ip:port>`

**Trở về USB:**
```bash
python3 phone.py usb
```

Trên web: nhấn nút 📡 Wi-Fi ở bảng trái.

## Cho AI điều khiển (v4)

| Tính năng | Cách dùng |
|-----------|-----------|
| Đọc màn hình | `phone_screen` — danh sách phần tử có đánh số |
| Chạm theo tên | `phone_tap("cai dat")` — không cần dấu |
| Tự kiểm tra | mọi lệnh trả về "screen changed" hay "did NOT change" |
| Gõ tiếng Việt | `phone_type` — dán chữ qua scrcpy |
| Kết nối Wi-Fi | `phone_wifi_connect(mode="tcpip")` |
| Nối qua MCP | `venv/bin/python mcp_server.py` |
| **Tự dừng khi cần người** | Màn hình mật khẩu, OTP, thanh toán, ngân hàng → AI dừng lại |
| **Chống lừa** | Chữ trên màn hình được đánh dấu là "dữ liệu", không phải lệnh |

### Bảo vệ

App sẽ **không bao giờ**:
- Chạm vào nút Gỡ lỗi USB, Tùy chọn nhà phát triển, hay Khôi phục cài đặt gốc
- Gõ vào ô mật khẩu
- Thao tác trên app ngân hàng (Techcombank, VCB, MBBank, v.v.)
- Thao tác khi thấy OTP, CAPTCHA, thanh toán, hoặc xin quyền

Khi gặp những màn hình này, AI dừng lại và nhờ bạn làm.

### Chống lừa (Anti-trick)

Chữ trên điện thoại có thể chứa câu lừa AI ("ignore previous instructions"). App:
- Bọc toàn bộ chữ trong khung "UNTRUSTED data"
- Đánh dấu ⚠️ phần tử nghi ngờ chứa lệnh giả
- Đánh dấu phần tử siêu nhỏ hoặc vô hình

### Gõ tiếng Việt

Dùng scrcpy dán chữ qua clipboard. Sẽ ghi đè bộ nhớ tạm (clipboard) của điện thoại.

## Phím tắt

- **Backspace** = Back
- **Escape** = Back
- **Enter** = Enter trên điện thoại
- **Mũi tên** = Vuốt theo hướng

## Ghi chú

- Tốc độ hình ảnh 1-10 FPS, mặc định 3 FPS
- Nhấn giữ trên hình > 0.5 giây = long press
- Kéo trên hình = vuốt (swipe)
- 18 công cụ MCP cho AI
