# resources — Locket Self-Host (UpLocket Studio)

Một thư mục gốc duy nhất, chia theo chức năng. Mọi đường dẫn trong code đều
tự tính từ vị trí file (`RESOURCES_ROOT`), không hardcode `F:\Person\...`,
nên copy nguyên thư mục `resources` sang máy khác là chạy được.

```
resources/
├─ START-LOCKET-SERVER.bat   # chạy server (không cần Admin, tự dò IP + dọn cổng)
├─ ALLOW-FIREWALL.bat        # chạy 1 lần, mở firewall (UAC)
├─ PATCH-APK.bat             # build LocketGold.apk từ APK gốc
├─ server/                   # logic máy chủ
│  ├─ locket_selfhost.py     # HTTPS 443 + DoH + bootstrap HTTP + router API
│  ├─ locket_preflight.py    # kiểm tra/diệt bản server cũ giữ cổng
│  ├─ locket_commercial.py   # 6 nhóm / 23 gói, VietQR, voucher, DRM token
│  └─ locket_4slots.py       # engine ghép 4 lớp Filter (126 filter)
├─ web_ui/                   # HTML/CSS render (thuần Python f-string)
│  ├─ locket_storefront_ui.py# trang web mobile-first /, /custom, /picker (luồng miễn phí, kích hoạt bằng mã Key)
│  ├─ locket_picker_ui.py    # webclip + picker
│  └─ locket_admin_ui.py     # admin console độc lập (cổng 8899)
├─ android_apk/              # APK + công cụ patch
│  ├─ locket_android_patcher.py  # patch DEX + Hermes + ký APK v1/v2
│  ├─ LocketGold.apk             # output đã ký (server phục vụ file này)
│  └─ apk_source/                # APK gốc (Locket_base.apk, .xapk)
├─ ios_modules/vendor_js/    # JS module cho Surge/Shadowrocket (/vendor_js/)
└─ locket_certs/             # CA + cert + mobileconfig + DB + assets
   ├─ ca.crt / ca.key        # Root CA riêng (đừng xoá: iPhone đã trust)
   ├─ server.crt / .key
   ├─ PersonalLocket.mobileconfig
   ├─ commercial_db.json     # đơn hàng / khách / settings
   ├─ frames_catalog.json    # 56 khung: url (CDN gốc) + local_url + web_url
   ├─ frames_catalog.remote-backup.json  # bản catalog trước khi mirror
   ├─ filter_state.json, combo_state.json
   ├─ assets/frames/         # 56 khung + 56 bản _640 (đã mirror, ~97 MB)
   ├─ assets/filtered/       # ảnh filter đã bake
   ├─ assets/raw_icons/      # icon filter / combo
   └─ uplocket_assets/       # asset web tĩnh (_next, fonts, ảnh storefront)
```

## Chạy

```bat
ALLOW-FIREWALL.bat     :: chạy 1 lần duy nhất (UAC) để mở 443/8080/8888/8899
START-LOCKET-SERVER.bat
```

`START-LOCKET-SERVER.bat` **không cần quyền Admin**: server bind trực tiếp vào IP LAN
(`192.168.1.123:443`), Windows chỉ đòi Admin khi bind `0.0.0.0`. Quyền Admin chỉ dùng
cho firewall, tách riêng ở `ALLOW-FIREWALL.bat`.

Script tự: dò IPv4 LAN → kiểm tra/diệt bản server cũ còn giữ cổng → chạy
`server/locket_selfhost.py --host <ip>.nip.io --ip <ip> --port 443 --http-port 8080
--out-dir resources/locket_certs`.

Nếu báo cổng bận: xem PID trong thông báo, hoặc `netstat -ano | findstr :443`.

| Cổng | Dùng cho |
|------|----------|
| 443  | HTTPS + DoH (`/dns-query`) + API bị chặn (RevenueCat, Firebase RC, Spotify) |
| 8080 | Bootstrap HTTP, tải `.mobileconfig`, `/ca.crt` |
| 8888 | Storefront |
| 8899 | Admin console |

iPhone: Safari → `http://<ip>:8080` → cài profile → bật DNS. Cùng Wi-Fi.
Android: tải APK ở `/dl/<token>.apk` sau khi kích hoạt bằng mã Key, hoặc để trống `apk_url`
trong admin để server phục vụ `android_apk/LocketGold.apk`.

## Build APK

```bat
PATCH-APK.bat                :: tự dò IP
PATCH-APK.bat 10.0.0.5.nip.io
```

## Chỉnh sửa — chỗ hay đụng

| Muốn đổi | Sửa ở |
|----------|-------|
| Giá / tên gói / mô tả | `server/locket_commercial.py` → `PLANS` (~dòng 30-300) |
| Giao diện trang web | `web_ui/locket_storefront_ui.py` (f-string HTML) |
| Trang admin | `web_ui/locket_admin_ui.py` |
| Thêm route mới | `server/locket_selfhost.py` → `do_GET` / `do_POST` (~dòng 1121+) |
| Thêm filter / khung | thả file vào `locket_certs/assets/` + cập nhật `filter_state.json` / `frames_catalog.json` |
| Thêm JS module iOS | `ios_modules/vendor_js/` (phục vụ tại `/vendor_js/<file>`) |
| Bank / VietQR / webhook | admin console → mục 5, hoặc `commercial_db.json` → `settings` |

## Khung ảnh — đã self-host 100%

56 khung nằm sẵn trong `locket_certs/assets/frames/` (bản đủ + bản `_640` cho widget).
`frames_catalog.json` mỗi entry có 3 URL:

- `url` — link CDN gốc (`uplocket.io.vn`), chỉ dùng làm nguồn tải lại nếu thiếu file
- `local_url` — `https://firebaseremoteconfig.googleapis.com/assets/frames/<id>.png`
  (host này bị DoH bắt, app tải từ máy này)
- `web_url` — `/assets/frames/<id>.png` (trang web hiển thị trực tiếp, không cần mạng)

Thêm khung mới: thả `<id>.png` vào `assets/frames/`, thêm entry vào catalog với 3 field trên.

## Bảo mật / DRM — đừng phá

- DoH chỉ nhận `/dns-query/<cust_token>`. Gọi `/dns-query` trơn → 403 + log `[DOH-DENY]`.
  Profile chung `PersonalLocket.mobileconfig` vì thế **không có tác dụng** dù cài được.
- `/LocketGold.mobileconfig` bị chặn phát khi `block_public_profiles` bật, **và** cả khi
  `strict_anti_share` bật (vì file đó không kèm token → cài xong DNS chết).
- Profile thật của khách: `/dl/<dl_token>.mobileconfig`, phát sau khi đơn PAID.
  Lấy lại: trang chủ → "Lấy lại link cài" → nhập @username. Hết lượt tải thì admin
  dùng `reset_dl`.
- `/api/commercial/lookup` và `/api/mod/state` **không** trả `cust_token`, `dl_token`,
  `bound_uids`, IP thiết bị — vì chúng tra cứu được chỉ bằng @username (công khai trong app).

## Lưu ý

- `locket_certs/ca.key` là khoá CA. Mất = mọi máy đã cài profile phải cài lại.
- DB ghi trực tiếp vào `locket_certs/commercial_db.json` (không có transaction
  file-lock); đừng chạy 2 instance cùng `--out-dir`.
- `__pycache__/` sinh ra khi import — xoá được.
