# Bản đồ trồng trọt Kiên Lương – bản tự động

Bản đồ số 3D cho vườn quanh xã Kiên Lương (An Giang): mưa, mực nước, nhiệt độ, gió **thực đo** từ
[VNDMS – Cục Quản lý đê điều & PCTT](https://vndms.gov.vn) (trạm ngành KTTV), cảnh báo theo mức báo động,
gợi ý đóng/mở cống, độ mặn (bạn tự nhập), lịch chăm sóc, dẫn đường GPS. Dự báo Open-Meteo chỉ là **mô hình**, ghi rõ.

## Tự động hoàn toàn
- `.github/workflows/update.yml` chạy **mỗi giờ** (phút 10 UTC) + chạy tay được:
  1. `python3 update_data.py` lấy số đo VNDMS (thử 3 lần), ghi `official.json` và khối dữ liệu nhúng trong `index.html`;
  2. commit nếu có thay đổi; 3. xuất bản lên GitHub Pages.
- Nếu VNDMS lỗi: không ghi đè dữ liệu cũ, workflow báo đỏ; trang tự ẩn số đo cũ hơn 24 giờ ("không có dữ liệu hiện tại").
- Ứng dụng tự đọc `official.json` (không dùng bộ đệm) khi mở, mỗi 30 phút, khi mở lại app và khi có mạng trở lại.
- Thông báo đẩy khi số đo **mới** vượt mức báo động/mưa to (chỉ báo khi chuyển mức, không báo lặp).
- PWA: “Thêm vào màn hình chính” trên Android; service worker chỉ lưu vỏ ứng dụng, **không lưu số đo**.

## Cài lần đầu
```bash
gh auth login -h github.com -p https -w -s workflow   # đăng nhập bằng mã thiết bị
./publish_github.sh                                    # tạo repo công khai, bật Pages, chạy workflow, kiểm tra
```
Trang: `https://<tài-khoản>.github.io/kienluong-bando-trongtrot/`

## Chạy tay
```bash
python3 update_data.py            # cập nhật index.html + official.json
python3 -m http.server 8765       # xem thử tại http://localhost:8765
```
