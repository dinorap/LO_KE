#!/usr/bin/env python3
"""
Commercial Locket Gold & Spotify Premium Automation, Anti-Share / Anti-Crack DRM,
VietQR Checkout, Per-Customer Custom Studio (/custom), and Admin Mass-Activation Engine (/admin).

Supports 5 Commercial Package Categories:
  1. locket_single  — 👑 Locket Gold Riêng (1 Máy Cá Nhân • Khóa 1-1)
  2. locket_group   — 💕 Gói Chung / Couple / Nhóm Bạn (2 – 4 Máy)
  3. spotify_single — 🎧 Spotify Premium Tách Riêng (iOS • Không gồm Locket)
  4. combo_all      — 🔥 Combo Gộp (Locket Gold + Spotify Premium Cùng 1 Hồ Sơ)
  5. android        — 🤖 Gói Android (APK Mod Khóa ANDROID_ID 1 – 4 Máy)
"""

import datetime
import json
import os
import re
import secrets
import threading
import time
import urllib.parse

DB_LOCK = threading.RLock()

PLAN_CATEGORIES = [
    {"id": "locket_single", "title": "👑 Locket Riêng (1 Máy)", "sub": "Khóa bảo mật 1-1 cho 1 máy cá nhân • Đầy đủ 56 Khung & 126 Filter"},
    {"id": "locket_group", "title": "💕 Gói Chung (2 – 4 Máy)", "sub": "Dùng chung cho Cặp Đôi / Nhóm Bạn • Tải được 2–4 máy độc lập tiết kiệm tới 50%"},
    {"id": "spotify_single", "title": "🎧 Spotify Tách Riêng", "sub": "Chỉ mở khóa Spotify Premium iOS (Không quảng cáo, Skip vô hạn, Extreme Audio)"},
    {"id": "youtube_single", "title": "🎬 Chặn Quảng Cáo & YouTube 0 Ads", "sub": "Chặn 100% quảng cáo YouTube, Safari & App + Phát nhạc tắt màn hình, PiP & Lời bài hát tiếng Việt"},
    {"id": "combo_all", "title": "🔥 Combo Gộp (Locket + Spotify + YouTube)", "sub": "Tích hợp cả Locket Gold VIP + Spotify Premium + YouTube 0 Ads chỉ trong 1 Hồ Sơ duy nhất"},
    {"id": "android", "title": "🤖 Gói Android (APK 1–4 Máy)", "sub": "App Mod APK Locket Gold khóa cứng ANDROID_ID (1 đến 4 máy)"},
]

DEFAULT_PLANS = [
    # ==================== 1. LOCKET GOLD RIÊNG (1 MÁY CÁ NHÂN) ====================
    {
        "id": "locket_1m",
        "category": "locket_single",
        "service": "locket",
        "name": "Locket Gold Riêng • 1 Tháng",
        "price": 19000,
        "days": 30,
        "max_uids": 1,
        "badge": "1 Máy • Trải Nghiệm",
        "desc": "Kích hoạt 1 máy cá nhân (30 ngày) • Mở khóa Huy hiệu Gold, 56 Khung Widget, 126 Filter, Phối 4 Ô & Tên 1 Chữ.",
    },
    {
        "id": "locket_1y",
        "category": "locket_single",
        "service": "locket",
        "name": "Locket Gold Riêng • 1 Năm",
        "price": 65000,
        "days": 365,
        "max_uids": 1,
        "badge": "1 Máy • Phổ Biến 🔥",
        "desc": "Kích hoạt 1 máy cá nhân (365 ngày) • Full 56 Khung Widget, 126 Filter + Nút Nổi Phối Combo 4 Ô, Video 60s.",
    },
    {
        "id": "locket_lifetime",
        "category": "locket_single",
        "service": "locket",
        "name": "Locket Gold Riêng • Vĩnh Viễn",
        "price": 119000,
        "days": 36500,
        "max_uids": 1,
        "badge": "1 Máy • Trọn Đời 👑",
        "desc": "Mở khóa Locket Gold Vĩnh Viễn cho 1 máy • Full 56 Khung Widget, 126 Filter, Phối 4 Ô, Tên 1 Chữ & Caption Màu.",
    },

    # ==================== 2. LOCKET NHÓM / COUPLE (2 - 4 MÁY) ====================
    {
        "id": "group_couple_1y",
        "category": "locket_group",
        "service": "locket",
        "name": "Gói Couple • 2 Máy (1 Năm)",
        "price": 99000,
        "days": 365,
        "max_uids": 2,
        "badge": "2 Máy • Cặp Đôi 💕",
        "desc": "Dùng chung cho 2 máy (365 ngày) • Cấp 2 lượt tải hồ sơ & khóa bảo mật đúng 2 UID Locket.",
    },
    {
        "id": "group_couple_lt",
        "category": "locket_group",
        "service": "locket",
        "name": "Gói Couple • 2 Máy (Vĩnh Viễn)",
        "price": 179000,
        "days": 36500,
        "max_uids": 2,
        "badge": "2 Máy • Trọn Đời 💑",
        "desc": "Gói Couple Vĩnh Viễn cho 2 máy (~89k/máy) • Cấp 2 lượt tải & mở khóa Full Locket Gold trọn đời.",
    },
    {
        "id": "group_team_3",
        "category": "locket_group",
        "service": "locket",
        "name": "Gói Nhóm Bạn • 3 Máy (Vĩnh Viễn)",
        "price": 229000,
        "days": 36500,
        "max_uids": 3,
        "badge": "3 Máy • Tiết Kiệm 🎉",
        "desc": "Gói Nhóm 3 Máy Vĩnh Viễn (~76k/máy) • Cấp 3 lượt tải hồ sơ & khóa bảo mật 3 UID Locket.",
    },
    {
        "id": "group_team_4",
        "category": "locket_group",
        "service": "locket",
        "name": "Gói Hội Bạn Thân • 4 Máy (Vĩnh Viễn)",
        "price": 269000,
        "days": 36500,
        "max_uids": 4,
        "badge": "4 Máy • Siêu Rẻ ⭐",
        "desc": "Gói Hội Bạn 4 Máy Vĩnh Viễn (~67k/máy) • Cấp 4 lượt tải hồ sơ & khóa bảo mật 4 UID Locket.",
    },

    # ==================== 3. COMBO GỘP (LOCKET GOLD + SPOTIFY PREMIUM) ====================
    {
        "id": "combo_1m",
        "category": "combo_all",
        "service": "combo",
        "name": "Combo Locket + Spotify • 1 Tháng",
        "price": 35000,
        "days": 30,
        "max_uids": 1,
        "badge": "Gộp 2 Trong 1 ⚡",
        "desc": "Gộp cả Locket Gold VIP + Spotify Premium iOS trong 1 hồ sơ cài đặt duy nhất (30 ngày • 1 máy).",
    },
    {
        "id": "combo_1y",
        "category": "combo_all",
        "service": "combo",
        "name": "Combo Locket + Spotify • 1 Năm",
        "price": 119000,
        "days": 365,
        "max_uids": 1,
        "badge": "Combo Bán Chạy 🔥",
        "desc": "Gộp cả Locket Gold VIP + Spotify Premium iOS (365 ngày • 1 máy) • Tiết kiệm hơn mua lẻ từng dịch vụ.",
    },
    {
        "id": "combo_lt_1",
        "category": "combo_all",
        "service": "combo",
        "name": "Combo Locket + Spotify • Vĩnh Viễn (1 Máy)",
        "price": 189000,
        "days": 36500,
        "max_uids": 1,
        "badge": "Full VIP Trọn Đời 👑",
        "desc": "Mở khóa Vĩnh Viễn cả Locket Gold (56 Khung, 126 Filter, Phối 4 Ô) + Spotify Premium iOS trong 1 hồ sơ.",
    },
    {
        "id": "combo_couple_lt",
        "category": "combo_all",
        "service": "combo",
        "name": "Combo Couple Locket + Spotify • 2 Máy (Vĩnh Viễn)",
        "price": 299000,
        "days": 36500,
        "max_uids": 2,
        "badge": "2 Máy • Full Cặp Đôi 💞",
        "desc": "Mở khóa Vĩnh Viễn cả Locket Gold + Spotify Premium cho 2 máy Cặp Đôi (Cấp 2 lượt tải • Khóa 2 máy).",
    },

    # ==================== 4. SPOTIFY PREMIUM TÁCH RIÊNG (iOS) ====================
    {
        "id": "spotify_1m",
        "category": "spotify_single",
        "service": "spotify",
        "name": "Spotify Premium iOS • 1 Tháng",
        "price": 25000,
        "days": 30,
        "max_uids": 1,
        "badge": "Tách Lẻ • 1 Tháng 🎧",
        "desc": "Chỉ mở khóa Spotify Premium iOS 30 ngày (Chặn quảng cáo, Skip vô hạn, chọn bài tùy ý, không gồm Locket).",
    },
    {
        "id": "spotify_3m",
        "category": "spotify_single",
        "service": "spotify",
        "name": "Spotify Premium iOS • 3 Tháng",
        "price": 49000,
        "days": 90,
        "max_uids": 1,
        "badge": "Tách Lẻ • 3 Tháng 🎵",
        "desc": "Chỉ mở khóa Spotify Premium iOS 90 ngày • Hỗ trợ cả Hồ sơ DNS & Module 5G.",
    },
    {
        "id": "spotify_1y",
        "category": "spotify_single",
        "service": "spotify",
        "name": "Spotify Premium iOS • 1 Năm",
        "price": 79000,
        "days": 365,
        "max_uids": 1,
        "badge": "Tách Lẻ • 1 Năm 🔥",
        "desc": "Chỉ mở khóa Spotify Premium iOS 365 ngày • Nghe nhạc không quảng cáo, tắt Shuffle trên nick chính chủ.",
    },
    {
        "id": "spotify_lifetime",
        "category": "spotify_single",
        "service": "spotify",
        "name": "Spotify Premium iOS • Vĩnh Viễn",
        "price": 129000,
        "days": 36500,
        "max_uids": 1,
        "badge": "Spotify Trọn Đời 👑",
        "desc": "Mở khóa Spotify Premium iOS Vĩnh Viễn cho 1 máy • Hồ sơ độc lập chuyên biệt cho Spotify.",
    },

    # ==================== 4B. CHẶN QUẢNG CÁO & YOUTUBE 0 ADS TÁCH RIÊNG ====================
    {
        "id": "youtube_1m",
        "category": "youtube_single",
        "service": "youtube",
        "name": "Chặn Quảng Cáo & YouTube 0 Ads • 1 Tháng",
        "price": 15000,
        "days": 30,
        "max_uids": 1,
        "badge": "Tách Lẻ • 1 Tháng 🎬",
        "desc": "Chặn quảng cáo toàn hệ thống (Safari, Web, Game/App) & mở khóa YouTube 0 Quảng Cáo, phát nhạc tắt màn hình, PiP (30 ngày).",
    },
    {
        "id": "youtube_3m",
        "category": "youtube_single",
        "service": "youtube",
        "name": "Chặn Quảng Cáo & YouTube 0 Ads • 3 Tháng",
        "price": 35000,
        "days": 90,
        "max_uids": 1,
        "badge": "Tách Lẻ • 3 Tháng 🛡️",
        "desc": "Chặn quảng cáo toàn diện 90 ngày • Hồ sơ DoH DNS + Module YouTube Premium 0 Ads, Phát nền, PiP & Dịch phụ đề tiếng Việt.",
    },
    {
        "id": "youtube_1y",
        "category": "youtube_single",
        "service": "youtube",
        "name": "Chặn Quảng Cáo & YouTube 0 Ads • 1 Năm",
        "price": 59000,
        "days": 365,
        "max_uids": 1,
        "badge": "Bán Chạy • 1 Năm 🔥",
        "desc": "Chặn quảng cáo YouTube & Safari/App suốt 365 ngày • Xem YouTube không quảng cáo, nghe nhạc tắt màn hình & PiP trên cả 5G/Wi-Fi.",
    },
    {
        "id": "youtube_lifetime",
        "category": "youtube_single",
        "service": "youtube",
        "name": "Chặn Quảng Cáo & YouTube 0 Ads • Vĩnh Viễn",
        "price": 99000,
        "days": 36500,
        "max_uids": 1,
        "badge": "0 Ads Trọn Đời 👑",
        "desc": "Mở khóa Vĩnh Viễn Hồ sơ DoH DNS Chặn Quảng Cáo Hệ Thống & Module YouTube 0 Quảng Cáo + Phát nền + PiP cho 1 thiết bị.",
    },

    # ==================== 5. GÓI ANDROID APK MOD (1 - 4 MÁY) ====================
    {
        "id": "android_1",
        "category": "android",
        "service": "android",
        "name": "Locket Gold Android • 1 Máy (Vĩnh Viễn)",
        "price": 39000,
        "days": 36500,
        "max_uids": 1,
        "badge": "1 Máy Android 🤖",
        "desc": "App Mod APK Locket Gold Android Vĩnh Viễn • Khóa cứng 1-1 theo mã thiết bị ANDROID_ID.",
    },
    {
        "id": "android_2",
        "category": "android",
        "service": "android",
        "name": "Locket Gold Android • 2 Máy (Vĩnh Viễn)",
        "price": 69000,
        "days": 36500,
        "max_uids": 2,
        "badge": "2 Máy Android 💕",
        "desc": "App Mod APK Locket Gold Android Vĩnh Viễn cho 2 máy • Cấp 2 lượt tải & khóa 2 mã ANDROID_ID.",
    },
    {
        "id": "android_3",
        "category": "android",
        "service": "android",
        "name": "Locket Gold Android • 3 Máy (Vĩnh Viễn)",
        "price": 95000,
        "days": 36500,
        "max_uids": 3,
        "badge": "3 Máy Android 🎉",
        "desc": "App Mod APK Locket Gold Android Vĩnh Viễn cho 3 máy • Cấp 3 lượt tải & khóa 3 mã ANDROID_ID.",
    },
    {
        "id": "android_4",
        "category": "android",
        "service": "android",
        "name": "Locket Gold Android • 4 Máy (Vĩnh Viễn)",
        "price": 119000,
        "days": 36500,
        "max_uids": 4,
        "badge": "4 Máy Android ⭐",
        "desc": "App Mod APK Locket Gold Android Vĩnh Viễn cho 4 máy • Cấp 4 lượt tải & khóa 4 mã ANDROID_ID.",
    },
]

LEGACY_PLAN_ALIASES = {
    "plan_1m": "locket_1m",
    "plan_1y": "locket_1y",
    "plan_lifetime": "locket_lifetime",
    "plan_couple": "group_couple_1y",
    "plan_spotify_ios": "combo_1y",
    "plan_android": "android_1",
}

LIFETIME_PLAN_IDS = {
    "locket_lifetime", "group_couple_lt", "group_team_3", "group_team_4",
    "spotify_lifetime", "youtube_lifetime", "combo_lt_1", "combo_couple_lt",
    "android_1", "android_2", "android_3", "android_4",
    "plan_lifetime", "plan_android",
}

BOT_UA_KEYWORDS = (
    "zalo", "telegrambot", "facebookexternalhit", "facebot",
    "twitterbot", "discordbot", "whatsapp", "slackbot", "skypeuripreview"
)


def clean_locket_username(raw: str) -> str:
    if not raw:
        return ""
    s = raw.strip()
    s = re.sub(r"^https?://(?:www\.)?locket\.(?:cam|camera)/(?:links/)?", "", s, flags=re.I)
    s = s.split("?")[0].split("#")[0].split("/")[0].strip()
    if s.startswith("@"):
        s = s[1:].strip()
    s = re.sub(r"[^a-zA-Z0-9._-]", "", s)
    return s.lower()


def infer_service_from_plan_id(plan_id: str) -> str:
    pid = LEGACY_PLAN_ALIASES.get(plan_id or "", plan_id or "")
    if pid.startswith("spotify_"):
        return "spotify"
    if pid.startswith("youtube_"):
        return "youtube"
    if pid.startswith("combo_") or pid == "agency_10_ultra":
        return "combo"
    if pid.startswith("android_"):
        return "android"
    return "locket"


class CommercialManager:
    def __init__(self, cert_dir: str):
        self.cert_dir = cert_dir
        self.db_path = os.path.join(cert_dir, "commercial_db.json")
        self._ensure_db()

    def _ensure_db(self):
        with DB_LOCK:
            if os.path.exists(self.db_path):
                try:
                    with open(self.db_path, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    if isinstance(data, dict) and "customers" in data:
                        changed = False
                        # Always synchronize DEFAULT_PLANS so new categories/services are up to date
                        if data.get("plans") != DEFAULT_PLANS:
                            data["plans"] = DEFAULT_PLANS
                            changed = True
                        st = data.setdefault("settings", {})
                        default_st = {
                            "brand_name": "Locket Gold VIP Studio",
                            "admin_key": "admin123",
                            "bank_id": "MB",
                            "bank_account": "001122334400",
                            "bank_owner": "LOCKET GOLD VIP",
                            "webhook_secret": "sepay_secret_2026",
                            "public_domain": "",
                            "strict_anti_share": True,
                            "block_public_profiles": True,
                            "require_ios_safari_dl": False,
                            "allow_legacy_dns_query": True,
                            "zalo_support": "https://zalo.me/",
                            "apk_url": "",
                        }
                        for k, v in default_st.items():
                            if k not in st:
                                st[k] = v
                                changed = True
                        # Backfill service & locked 1-time member_since on existing customers
                        tz_vn = datetime.timezone(datetime.timedelta(hours=7))
                        for uname, c in data.get("customers", {}).items():
                            if isinstance(c, dict):
                                c_ts = int(c.get("created_at") or time.time())
                                act_iso = datetime.datetime.fromtimestamp(c_ts, tz=tz_vn).strftime("%Y-%m-%dT00:00:00Z")
                                if not c.get("activated_date_iso"):
                                    c["activated_date_iso"] = act_iso
                                    changed = True
                                if not c.get("member_since"):
                                    c["member_since"] = c["activated_date_iso"]
                                    changed = True
                                if uname == "adolfd":
                                    if c.get("service") != "combo" or c.get("max_uids", 1) < 4:
                                        c["service"] = "combo"
                                        c["max_uids"] = max(4, int(c.get("max_uids", 4)))
                                        changed = True
                                elif "service" not in c:
                                    c["service"] = infer_service_from_plan_id(c.get("plan_id", ""))
                                    changed = True
                        if changed:
                            self._save_db(data)
                        return
                except Exception:
                    pass
            now_ts = int(time.time())
            init_db = {
                "settings": {
                    "brand_name": "Locket Gold VIP Studio",
                    "admin_key": "admin123",
                    "bank_id": "MB",
                    "bank_account": "001122334400",
                    "bank_owner": "LOCKET GOLD VIP",
                    "webhook_secret": "sepay_secret_2026",
                    "public_domain": "",
                    "strict_anti_share": True,
                    "block_public_profiles": True,
                    "require_ios_safari_dl": False,
                    "allow_legacy_dns_query": True,
                    "zalo_support": "https://zalo.me/",
                    "apk_url": "",
                },
                "plans": DEFAULT_PLANS,
                "customers": {
                    "adolfd": {
                        "username": "adolfd",
                        "plan_id": "combo_lt_1",
                        "plan_name": "Combo Gộp Locket + Spotify • Vĩnh Viễn",
                        "service": "combo",
                        "status": "ACTIVE",
                        "created_at": now_ts,
                        "expires_at": now_ts + 36500 * 86400,
                        "cust_token": "ct_owner_adolfd_vip",
                        "dl_token": "dl_owner_adolfd_vip",
                        "dl_count": 0,
                        "max_downloads": 99,
                        "dl_expires_at": now_ts + 36500 * 86400,
                        "max_uids": 4,
                        "bound_uids": ["bm4SnpOt5BPUmcVDYzxYRm90v863"],
                        "bound_ips": ["192.168.1.228", "192.168.1.123"],
                        "share_blocks": 0,
                        "last_seen_at": now_ts,
                        "custom": {
                            "frame_id": "frame_killua_zoldyck",
                            "bake_on_capture": True,
                            "filter_override": "auto",
                            "single_name": "",
                            "captions": [],
                        },
                    }
                },
                "orders": {},
                "vouchers": {},
                "ip_to_customer": {
                    "192.168.1.228": "adolfd",
                    "192.168.1.123": "adolfd",
                },
                "uid_to_customer": {
                    "bm4SnpOt5BPUmcVDYzxYRm90v863": "adolfd",
                },
                "anti_share_logs": [],
            }
            self._save_db(init_db)

    def _load_db(self) -> dict:
        with DB_LOCK:
            try:
                with open(self.db_path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return {}

    def _save_db(self, db: dict):
        with DB_LOCK:
            tmp = self.db_path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(db, f, ensure_ascii=False, indent=2)
            os.replace(tmp, self.db_path)

    def get_plan(self, db: dict, plan_id: str) -> dict:
        plans = db.get("plans") or DEFAULT_PLANS
        norm_id = LEGACY_PLAN_ALIASES.get(plan_id or "", plan_id or "")
        return next((p for p in plans if p["id"] == norm_id or p["id"] == plan_id), plans[1])

    def activate_customer(self, username: str, plan_id: str, max_downloads: int = 0) -> dict:
        uname = clean_locket_username(username)
        if not uname:
            raise ValueError("Username không hợp lệ")
        with DB_LOCK:
            db = self._load_db()
            plan = self.get_plan(db, plan_id)
            now_ts = int(time.time())
            existing = db["customers"].get(uname, {})
            cust_token = existing.get("cust_token") or ("ct_" + secrets.token_urlsafe(16).replace("-", "").replace("_", "")[:22])
            dl_token = "dl_" + secrets.token_urlsafe(20).replace("-", "").replace("_", "")[:28]
            exp_ts = max(now_ts, existing.get("expires_at", now_ts)) + int(plan.get("days", 30)) * 86400
            if existing.get("plan_id") in LIFETIME_PLAN_IDS or plan["id"] in LIFETIME_PLAN_IDS or int(plan.get("days", 30)) >= 3650:
                exp_ts = now_ts + 36500 * 86400

            new_service = plan.get("service") or infer_service_from_plan_id(plan["id"])
            old_service = existing.get("service", "")
            # If user had Locket and now buys Spotify (or vice-versa), auto-upgrade to combo if both are still valid!
            if old_service in ("locket", "spotify") and new_service in ("locket", "spotify") and old_service != new_service:
                if existing.get("status") == "ACTIVE" and existing.get("expires_at", 0) > now_ts:
                    new_service = "combo"

            plan_max_uids = int(plan.get("max_uids", 1))
            eff_max_dl = max(1, int(max_downloads)) if max_downloads else plan_max_uids
            created_ts = int(existing.get("created_at") or now_ts)
            tz_vn = datetime.timezone(datetime.timedelta(hours=7))
            act_iso = existing.get("activated_date_iso") or datetime.datetime.fromtimestamp(created_ts, tz=tz_vn).strftime("%Y-%m-%dT00:00:00Z")
            locked_member_since = existing.get("member_since") or act_iso

            cust = {
                "username": uname,
                "plan_id": plan["id"],
                "plan_name": plan["name"],
                "service": new_service,
                "category": plan.get("category", "locket_single"),
                "status": "ACTIVE",
                "created_at": created_ts,
                "activated_date_iso": act_iso,
                "member_since": locked_member_since,
                "expires_at": exp_ts,
                "cust_token": cust_token,
                "dl_token": dl_token,
                "dl_count": 0,
                "max_downloads": eff_max_dl,
                "dl_expires_at": now_ts + 3600 * 48,
                "max_uids": max(plan_max_uids, int(existing.get("max_uids", 1)) if existing.get("status") == "ACTIVE" else 1),
                "bound_uids": existing.get("bound_uids") or [],
                "bound_ips": existing.get("bound_ips") or [],
                "share_blocks": existing.get("share_blocks") or 0,
                "last_seen_at": now_ts,
                "custom": existing.get("custom") or {
                    "frame_id": "frame_killua_zoldyck",
                    "bake_on_capture": True,
                    "filter_override": "auto",
                    "single_name": "",
                    "captions": [],
                },
            }
            # Ensure max_uids matches the newly purchased plan when specifically setting a plan
            cust["max_uids"] = plan_max_uids if uname != "adolfd" else max(4, plan_max_uids)
            db["customers"][uname] = cust
            self._save_db(db)
            return cust

    def create_order(self, username: str, plan_id: str) -> dict:
        uname = clean_locket_username(username)
        if not uname:
            raise ValueError("Vui lòng nhập Username hoặc Link Locket / Spotify của bạn!")
        with DB_LOCK:
            db = self._load_db()
            plan = self.get_plan(db, plan_id)
            now_ts = int(time.time())
            code = "LK" + str(secrets.randbelow(900000) + 100000)
            while code in db.get("orders", {}):
                code = "LK" + str(secrets.randbelow(900000) + 100000)
            st = db.get("settings", {})
            bank_id = st.get("bank_id", "MB")
            bank_acc = st.get("bank_account", "001122334400")
            bank_owner = urllib.parse.quote(st.get("bank_owner", "LOCKET GOLD VIP"))
            amt = int(plan["price"])
            info_q = urllib.parse.quote(code)
            qr_url = f"https://img.vietqr.io/image/{bank_id}-{bank_acc}-compact2.png?amount={amt}&addInfo={info_q}&accountName={bank_owner}"
            order = {
                "code": code,
                "username": uname,
                "plan_id": plan["id"],
                "plan_name": plan["name"],
                "service": plan.get("service", "locket"),
                "max_uids": int(plan.get("max_uids", 1)),
                "amount": amt,
                "status": "PENDING",
                "created_at": now_ts,
                "paid_at": None,
                "dl_token": None,
                "qr_url": qr_url,
                "bank_id": bank_id,
                "bank_account": bank_acc,
                "bank_owner": st.get("bank_owner", "LOCKET GOLD VIP"),
            }
            db.setdefault("orders", {})[code] = order
            self._save_db(db)
            return order

    def mark_order_paid(self, code: str) -> dict:
        code = (code or "").strip().upper()
        with DB_LOCK:
            db = self._load_db()
            order = db.get("orders", {}).get(code)
            if not order:
                raise ValueError(f"Không tìm thấy mã đơn {code}")
            if order["status"] == "PAID" and order.get("dl_token"):
                return order
        cust = self.activate_customer(order["username"], order["plan_id"])
        with DB_LOCK:
            db = self._load_db()
            order = db["orders"][code]
            order["status"] = "PAID"
            order["paid_at"] = int(time.time())
            order["dl_token"] = cust["dl_token"]
            order["service"] = cust.get("service", "locket")
            order["max_uids"] = cust.get("max_uids", 1)
            self._save_db(db)
            return order

    def redeem_voucher(self, username: str, voucher_code: str) -> dict:
        uname = clean_locket_username(username)
        vcode = (voucher_code or "").strip().upper()
        if not uname:
            raise ValueError("Vui lòng nhập Username hoặc Link Locket!")
        if not vcode:
            raise ValueError("Vui lòng nhập Mã Kích Hoạt (Key / Voucher)!")
        with DB_LOCK:
            db = self._load_db()
            v = db.get("vouchers", {}).get(vcode)
            if not v:
                raise ValueError("Mã Kích Hoạt không tồn tại hoặc không đúng!")
            if v.get("used"):
                raise ValueError(f"Mã Kích Hoạt này đã được sử dụng bởi @{v.get('used_by')}!")
            plan_id = v["plan_id"]
        cust = self.activate_customer(uname, plan_id)
        with DB_LOCK:
            db = self._load_db()
            v = db["vouchers"][vcode]
            v["used"] = True
            v["used_by"] = uname
            v["used_at"] = int(time.time())
            self._save_db(db)
        return cust

    def generate_vouchers(self, plan_id: str, count: int = 10) -> list:
        count = max(1, min(200, int(count)))
        with DB_LOCK:
            db = self._load_db()
            plan = self.get_plan(db, plan_id)
            now_ts = int(time.time())
            created = []
            for _ in range(count):
                p1 = secrets.token_hex(2).upper()
                p2 = secrets.token_hex(2).upper()
                vcode = f"VIP-{p1}-{p2}"
                while vcode in db.setdefault("vouchers", {}):
                    vcode = f"VIP-{secrets.token_hex(2).upper()}-{secrets.token_hex(2).upper()}"
                vobj = {
                    "code": vcode,
                    "plan_id": plan["id"],
                    "plan_name": plan["name"],
                    "service": plan.get("service", "locket"),
                    "max_uids": int(plan.get("max_uids", 1)),
                    "created_at": now_ts,
                    "used": False,
                    "used_by": None,
                    "used_at": None,
                }
                db["vouchers"][vcode] = vobj
                created.append(vobj)
            self._save_db(db)
            return created

    def consume_download_token(self, dl_token: str, user_agent: str, client_ip: str):
        """
        Validates and consumes a N-time download token (/dl/<dl_token>.mobileconfig or .apk).
        Ignores link-preview crawlers (Zalo/Telegram/Messenger) so previews don't burn the token.
        Returns (ok: bool, msg_or_customer: str|dict)
        """
        ua_lower = (user_agent or "").lower()
        if any(bot in ua_lower for bot in BOT_UA_KEYWORDS):
            return False, "BOT_PREVIEW"
        with DB_LOCK:
            db = self._load_db()
            st = db.get("settings", {})
            target_cust = None
            for uname, c in db.get("customers", {}).items():
                if c.get("dl_token") == dl_token:
                    target_cust = c
                    break
            if not target_cust:
                return False, "Link cài đặt không tồn tại hoặc đã bị hủy chống crack."
            if target_cust.get("status") != "ACTIVE":
                return False, "Tài khoản này đang bị tạm khóa."
            if st.get("require_ios_safari_dl", False) and target_cust.get("service") != "android":
                if not ("iphone" in ua_lower or "ipad" in ua_lower or "cfnetwork" in ua_lower or "safari" in ua_lower):
                    return False, "Chỉ cho phép tải hồ sơ trực tiếp bằng trình duyệt Safari trên iPhone / iPad!"
            now_ts = int(time.time())
            if now_ts > target_cust.get("dl_expires_at", now_ts + 3600):
                return False, "Link cài đặt đã hết thời hạn bảo mật (quá 48h). Vui lòng liên hệ Admin để cấp lại."
            max_dl = max(1, int(target_cust.get("max_downloads", 1)))
            if target_cust.get("dl_count", 0) >= max_dl:
                target_cust["share_blocks"] = target_cust.get("share_blocks", 0) + 1
                db.setdefault("anti_share_logs", []).insert(0, {
                    "time": now_ts,
                    "type": "DL_TOKEN_REUSE",
                    "username": target_cust["username"],
                    "ip": client_ip,
                    "ua": user_agent[:120],
                })
                self._save_db(db)
                return False, f"⛔ Link cài đặt của @{target_cust['username']} ({target_cust.get('plan_name')}) chỉ dùng tối đa {max_dl} LƯỢT TẢI và đã hết lượt! Không thể chia sẻ link cho máy khác."

            target_cust["dl_count"] = target_cust.get("dl_count", 0) + 1
            target_cust["last_seen_at"] = now_ts
            if client_ip:
                ip_seen = target_cust.setdefault("ip_last_seen", {})
                ip_seen[client_ip] = now_ts
                if client_ip not in target_cust.setdefault("bound_ips", []):
                    if len(target_cust["bound_ips"]) < max(1, int(target_cust.get("max_uids", 1))):
                        target_cust["bound_ips"].append(client_ip)
                db.setdefault("ip_to_customer", {})[client_ip] = target_cust["username"]
            self._save_db(db)
            return True, target_cust

    def verify_dns_token(self, cust_token: str, client_ip: str):
        """
        Verifies per-customer DoH endpoint /dns-query/<cust_token>.
        Enforces:
          1. Active status & expiration timestamp.
          2. Strict anti-share concurrent device IP limit (max_uids active IPs within 15-min window).
          3. Service scope isolation ('locket', 'spotify', or 'combo').
        Returns (allowed: bool, service_scope: str)
        """
        with DB_LOCK:
            db = self._load_db()
            st = db.get("settings", {})
            now_ts = int(time.time())
            if not cust_token:
                if not st.get("strict_anti_share", True) and bool(st.get("allow_legacy_dns_query", False)):
                    return True, "combo"
                return False, "none"
            target_cust = None
            for uname, c in db.get("customers", {}).items():
                if c.get("cust_token") == cust_token:
                    target_cust = c
                    break
            if not target_cust:
                return False, "none"
            if target_cust.get("status") != "ACTIVE":
                return False, "none"
            if now_ts > target_cust.get("expires_at", 0):
                target_cust["status"] = "EXPIRED"
                self._save_db(db)
                return False, "none"

            max_u = max(1, int(target_cust.get("max_uids", 1)))
            if client_ip and st.get("strict_anti_share", True):
                ip_seen = target_cust.setdefault("ip_last_seen", {})
                # Keep only IPs active within the last 15 minutes (900 seconds)
                active_ips = {ip: ts for ip, ts in ip_seen.items() if now_ts - int(ts) < 900}
                if client_ip not in active_ips and len(active_ips) >= max_u:
                    target_cust["share_blocks"] = target_cust.get("share_blocks", 0) + 1
                    db.setdefault("anti_share_logs", []).insert(0, {
                        "time": now_ts,
                        "type": "DNS_CONCURRENT_IP_BLOCKED",
                        "username": target_cust["username"],
                        "ip": client_ip,
                        "active_ips": list(active_ips.keys()),
                        "max_uids": max_u,
                    })
                    self._save_db(db)
                    print(f"[ANTI-SHARE-DNS] Blocked concurrent IP {client_ip} on @{target_cust['username']} (active={list(active_ips.keys())}, max={max_u})", flush=True)
                    return False, "none"
                active_ips[client_ip] = now_ts
                target_cust["ip_last_seen"] = active_ips
                target_cust["bound_ips"] = list(active_ips.keys())[:max_u]
                db.setdefault("ip_to_customer", {})[client_ip] = target_cust["username"]

            target_cust["last_seen_at"] = now_ts
            self._save_db(db)
            svc = target_cust.get("service") or infer_service_from_plan_id(target_cust.get("plan_id", ""))
            return True, svc

    def verify_service_access_for_ip(self, client_ip: str, required_service: str = "locket") -> bool:
        """
        Verifies whether client_ip is mapped to an ACTIVE customer whose plan covers required_service
        ('locket' or 'spotify') and has not exceeded concurrent device limits.
        """
        with DB_LOCK:
            db = self._load_db()
            st = db.get("settings", {})
            if not st.get("strict_anti_share", True):
                return True
            uname = db.get("ip_to_customer", {}).get(client_ip)
            if not uname or uname not in db.get("customers", {}):
                return False
            cust = db["customers"][uname]
            now_ts = int(time.time())
            if cust.get("status") != "ACTIVE" or now_ts > cust.get("expires_at", 0):
                return False
            svc = cust.get("service") or infer_service_from_plan_id(cust.get("plan_id", ""))
            if required_service == "spotify" and svc not in ("spotify", "combo"):
                return False
            if required_service == "locket" and svc not in ("locket", "combo", "android"):
                return False
            return True

    def verify_and_bind_uid(self, uid: str, client_ip: str) -> tuple:
        """
        Anti-Share & Anti-Crack UID Lock for Locket Gold:
        1. Rejects customers whose purchased service is 'spotify' (Spotify-only plan cannot unlock Locket Gold!).
        2. Binds up to `max_uids` Locket UIDs per customer (1 for single plans, 2–4 for Couple/Team group plans).
        3. Blocks any extra UID beyond `max_uids`.
        Returns (allowed: bool, customer_or_reason: dict|str)
        """
        with DB_LOCK:
            db = self._load_db()
            st = db.get("settings", {})
            now_ts = int(time.time())
            uid_map = db.setdefault("uid_to_customer", {})
            ip_map = db.setdefault("ip_to_customer", {})

            # 1. Already bound UID?
            uname = uid_map.get(uid)
            if not uname and uid:
                for k, c in db.get("customers", {}).items():
                    if uid in (c.get("bound_uids") or []):
                        uname = k
                        uid_map[uid] = k
                        break

            if uname and uname in db.get("customers", {}):
                cust = db["customers"][uname]
                if cust.get("status") != "ACTIVE" or now_ts > cust.get("expires_at", 0):
                    return False, "EXPIRED_OR_LOCKED"
                svc = cust.get("service") or infer_service_from_plan_id(cust.get("plan_id", ""))
                if svc in ("spotify", "youtube"):
                    return False, "NON_LOCKET_PLAN_NO_LOCKET"
                cust["last_seen_at"] = now_ts
                if client_ip:
                    ip_map[client_ip] = uname
                self._save_db(db)
                return True, cust

            # 2. Check customer mapped from client_ip (via /dns-query/<cust_token>)
            ip_uname = ip_map.get(client_ip)
            if ip_uname and ip_uname in db.get("customers", {}):
                cust = db["customers"][ip_uname]
                if cust.get("status") != "ACTIVE" or now_ts > cust.get("expires_at", 0):
                    return False, "EXPIRED_OR_LOCKED"
                svc = cust.get("service") or infer_service_from_plan_id(cust.get("plan_id", ""))
                if svc in ("spotify", "youtube"):
                    return False, "NON_LOCKET_PLAN_NO_LOCKET"
                if not uid or uid.startswith("$RCAnonymousID:"):
                    return True, cust
                bound = cust.setdefault("bound_uids", [])
                locket_bound = [u for u in bound if not str(u).startswith("adr:")]
                max_u = int(cust.get("max_uids", 1))
                if uid in bound:
                    uid_map[uid] = ip_uname
                    self._save_db(db)
                    return True, cust
                if len(locket_bound) < max_u:
                    bound.append(uid)
                    uid_map[uid] = ip_uname
                    cust["last_seen_at"] = now_ts
                    self._save_db(db)
                    print(f"[DRM-BIND] Bound Locket UID '{uid}' to customer @{ip_uname} ({len(locket_bound) + 1}/{max_u})", flush=True)
                    return True, cust
                else:
                    cust["share_blocks"] = cust.get("share_blocks", 0) + 1
                    db.setdefault("anti_share_logs", []).insert(0, {
                        "time": now_ts,
                        "type": "UID_SHARE_BLOCKED",
                        "username": ip_uname,
                        "attempted_uid": uid,
                        "bound_uids": list(locket_bound),
                        "ip": client_ip,
                    })
                    self._save_db(db)
                    print(f"[ANTI-SHARE-BLOCK] Customer @{ip_uname} profile used by unauthorized UID '{uid}' (bound={locket_bound}/{max_u}) from IP {client_ip} -> BLOCKED!", flush=True)
                    return False, "ANTI_SHARE_UID_MISMATCH"

            # 3. Unknown IP and unknown UID
            if not st.get("strict_anti_share", True):
                return True, None
            return False, "UNREGISTERED_UID"

    def get_customer_for_request(self, username: str = "", client_ip: str = "", uid: str = "") -> dict:
        with DB_LOCK:
            db = self._load_db()
            if username:
                u = clean_locket_username(username)
                if u in db.get("customers", {}):
                    return db["customers"][u]
            if uid and uid in db.get("uid_to_customer", {}):
                u = db["uid_to_customer"][uid]
                if u in db.get("customers", {}):
                    return db["customers"][u]
            if client_ip and client_ip in db.get("ip_to_customer", {}):
                u = db["ip_to_customer"][client_ip]
                if u in db.get("customers", {}):
                    return db["customers"][u]
            return None

    def verify_android_device(self, username: str, android_id: str, token_or_voucher: str = "", client_ip: str = ""):
        """
        Hardware-locked 1..4 device DRM verification for Android Mod APK (/api/commercial/android_verify).
        Binds Settings.Secure.ANDROID_ID (prefixed with 'adr:') into customer bound_uids.
        """
        uname = clean_locket_username(username)
        aid = re.sub(r"[^a-zA-Z0-9._:-]", "", (android_id or "").strip())[:64]
        tok = (token_or_voucher or "").strip()
        if not aid:
            return False, "Thiếu mã thiết bị ANDROID_ID!", None

        if tok.upper().startswith("VIP-") and uname:
            try:
                self.redeem_voucher(uname, tok.upper())
            except Exception:
                pass

        with DB_LOCK:
            db = self._load_db()
            now_ts = int(time.time())
            cust = None
            if uname and uname in db.get("customers", {}):
                cust = db["customers"][uname]
            elif tok:
                for c in db.get("customers", {}).values():
                    if c.get("cust_token") == tok or c.get("dl_token") == tok:
                        cust = c
                        break
            if not cust:
                return False, "Tài khoản chưa kích hoạt gói Locket Gold Android!", None
            if cust.get("status") != "ACTIVE":
                return False, "Tài khoản đang bị khóa hoặc tạm ngưng!", None
            if now_ts > cust.get("expires_at", 0):
                cust["status"] = "EXPIRED"
                self._save_db(db)
                return False, "Gói Locket Gold của bạn đã hết hạn!", None
            svc = cust.get("service") or infer_service_from_plan_id(cust.get("plan_id", ""))
            if svc == "spotify":
                return False, "Tài khoản này chỉ mua gói Spotify iOS, không bao gồm Locket Gold Android!", None

            dev_uid = f"adr:{aid}"
            bound = cust.setdefault("bound_uids", [])
            adr_bound = [u for u in bound if str(u).startswith("adr:")]
            max_u = max(1, int(cust.get("max_uids", 1)))
            if dev_uid not in bound:
                if len(adr_bound) >= max_u:
                    cust["share_blocks"] = cust.get("share_blocks", 0) + 1
                    db.setdefault("anti_share_logs", []).insert(0, {
                        "time": now_ts,
                        "type": "ANDROID_ID_SHARE_BLOCKED",
                        "username": cust["username"],
                        "attempted_uid": dev_uid,
                        "bound_uids": list(adr_bound),
                        "ip": client_ip,
                    })
                    self._save_db(db)
                    return False, f"⛔ Gói Android của @{cust['username']} đã khóa đủ {len(adr_bound)}/{max_u} máy! Không thể cài thêm trên máy khác.", None
                bound.append(dev_uid)
                db.setdefault("uid_to_customer", {})[dev_uid] = cust["username"]

            cust["last_seen_at"] = now_ts
            if client_ip:
                db.setdefault("ip_to_customer", {})[client_ip] = cust["username"]
                if client_ip not in cust.setdefault("bound_ips", []):
                    if len(cust["bound_ips"]) < max_u + 2:
                        cust["bound_ips"].append(client_ip)
            self._save_db(db)
            return True, "OK", cust


def build_free_revenuecat_payload(app_user_id: str) -> bytes:
    """Returned when an unauthorized / shared UID or Spotify-only profile attempts to unlock Locket Gold."""
    now = datetime.datetime.now(datetime.timezone.utc)
    now_iso = now.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
    now_ms = int(now.timestamp() * 1000)
    payload = {
        "request_date": now_iso,
        "request_date_ms": now_ms,
        "subscriber": {
            "aliases": [app_user_id],
            "app_user_id": app_user_id,
            "entitlements": {},
            "first_seen": now_iso,
            "last_seen": now_iso,
            "management_url": None,
            "non_subscriptions": {},
            "original_app_user_id": app_user_id,
            "original_application_version": "4",
            "original_purchase_date": now_iso,
            "other_purchases": {},
            "subscriber_attributes": {},
            "subscriptions": {},
        },
    }
    return json.dumps(payload, separators=(",", ":")).encode("utf-8")


from locket_storefront_ui import (
    render_uplocket_storefront,
    render_custom_studio_page,
    render_dl_blocked_page,
)
from locket_admin_ui import render_standalone_admin_html


def render_dl_blocked_html(reason: str) -> bytes:
    return render_dl_blocked_page(reason)


def render_storefront_html(db: dict, page: str = "home") -> bytes:
    return render_uplocket_storefront(db, page=page)


def render_custom_studio_html(spoof_ip: str) -> bytes:
    return render_custom_studio_page(spoof_ip)


def render_admin_html() -> bytes:
    return render_standalone_admin_html()


def _legacy_unused_studio(spoof_ip: str) -> bytes:
    """
    Separate Custom Studio (/custom) for activated Gold customers ONLY.
    Contains ZERO profile download links or DNS endpoints.
    """
    return f"""<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Locket Gold Custom Studio — Độ Khung Widget, 126 Filter &amp; Tên 1 Chữ</title>
<style>
:root{{--bg:#0b0f19;--card:#151c2c;--border:#263147;--gold:#f59e0b;--text:#f8fafc;--muted:#94a3b8}}
*{{box-sizing:border-box}}body{{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;background:var(--bg);color:var(--text);margin:0;padding:16px}}
.wrap{{max-width:960px;margin:0 auto}}
.hero{{background:linear-gradient(135deg,#1e293b,#0f172a);border:1px solid var(--border);border-radius:18px;padding:18px 20px;margin-bottom:16px;display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:12px}}
.hero h1{{margin:0 0 4px;font-size:21px;color:var(--gold)}}.hero p{{margin:0;color:var(--muted);font-size:13px}}
.btn{{background:var(--gold);color:#000;font-weight:700;padding:10px 18px;border-radius:12px;text-decoration:none;border:none;cursor:pointer;font-size:13.5px;display:inline-block}}
.tabs{{display:flex;gap:8px;margin-bottom:16px;overflow-x:auto}}
.tab{{background:var(--card);color:var(--muted);border:1px solid var(--border);padding:10px 16px;border-radius:12px;cursor:pointer;font-weight:600;white-space:nowrap}}
.tab.active{{background:var(--gold);color:#000;border-color:var(--gold)}}
.panel{{display:none;background:var(--card);border:1px solid var(--border);border-radius:18px;padding:18px}}.panel.active{{display:block}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(135px,1fr));gap:12px;margin-top:14px}}
.fcard{{background:#0f172a;border:1px solid var(--border);border-radius:14px;padding:10px;text-align:center;cursor:pointer;transition:.15s}}
.fcard:hover,.fcard.active{{border-color:var(--gold);transform:translateY(-2px)}}
.fcard img{{width:100%;aspect-ratio:1/1;object-fit:contain;border-radius:10px;background:#1e293b}}
.fcard .fn{{font-size:12px;font-weight:600;margin-top:6px;line-height:1.3;height:32px;overflow:hidden}}
.fcard .fb{{font-size:10px;color:var(--gold);margin-top:2px}}
.row{{display:flex;flex-wrap:wrap;gap:10px;margin-bottom:12px}}
input,select{{background:#0f172a;border:1px solid var(--border);color:#fff;padding:10px 12px;border-radius:10px;font-size:14px;flex:1;min-width:140px}}
.pill{{display:inline-flex;align-items:center;gap:6px;padding:7px 14px;border-radius:999px;font-weight:700;font-size:13px;margin:4px}}
.toast{{position:fixed;bottom:20px;right:20px;background:#10b981;color:#000;font-weight:700;padding:12px 18px;border-radius:12px;display:none;z-index:99}}
</style></head>
<body><div class="wrap">
  <div class="hero">
    <div>
      <h1>🎨 Locket Gold Custom Studio</h1>
      <p>Trang tùy chỉnh cá nhân hóa • 56 Khung Widget &bull; 126 Filter Camera &bull; Tên 1 Chữ &bull; Caption Gradient</p>
    </div>
    <div style="display:flex;gap:8px;flex-wrap:wrap">
      <a class="btn" style="background:linear-gradient(135deg,#8b5cf6,#ec4899);color:#fff" href="/picker">🎛️ Nút Nổi Phối Filter</a>
      <a class="btn" style="background:#1e293b;color:#fff;border:1px solid #334155" href="/">&larr; Trang Chủ Mua Gói</a>
    </div>
  </div>

  <div class="panel active" style="margin-bottom:16px;border-color:var(--gold)">
    <div class="row" style="margin-bottom:0;align-items:center">
      <input id="cust-username" placeholder="Nhập Username hoặc Link Locket đã kích hoạt Gold (VD: @adolfd)">
      <button class="btn" onclick="verifyCustomer()">🔓 Mở Bảng Tùy Chỉnh Của Tôi</button>
    </div>
    <div id="cust-badge" style="margin-top:10px;font-size:13px;color:var(--muted)">Nhập Username Locket đã mua gói Gold để tùy chỉnh khung viền &amp; bộ lọc riêng cho máy của bạn.</div>
  </div>

  <div id="studio-content" style="display:none">
    <div class="panel active" style="margin-bottom:16px;border-color:var(--gold)">
      <h3 style="margin:0 0 6px;color:var(--gold)">✏️ Đổi Tên 1 Chữ (Vợ / Chồng / Crush) &amp; Khóa Huy Hiệu Gold</h3>
      <p style="color:var(--muted);font-size:13px;margin:0 0 10px">Gõ tên 1 chữ vào ô dưới đây rồi bấm Lưu, HOẶC vào thẳng chỗ Sửa tên trong app Locket: ô Tên gõ <code>Vợ</code>, ô Họ gõ dấu chấm <code>.</code> &rarr; Server tự động xóa dấu chấm thành tên 1 chữ duy nhất!</p>
      <div class="row" style="margin-bottom:0">
        <input id="single-name" placeholder="Nhập tên 1 chữ (VD: Vợ, Chồng, Bé, Cục Cưng...)">
        <button class="btn" onclick="setSingleName()">💾 Lưu Tên 1 Chữ &amp; Bật Gold Badge</button>
      </div>
    </div>

    <div class="panel active" style="margin-bottom:16px;border-color:#38bdf8">
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;margin-bottom:8px">
        <div>
          <h3 style="margin:0 0 4px;color:#c084fc">✨ Phối Combo Bộ Lọc (Chọn 1–4 filter &rarr; Ấn Áp Dụng)</h3>
          <p style="color:var(--muted);font-size:13px;margin:0">Gộp 2, 3 hoặc 4 bộ lọc tùy thích (Màu Da + <b>Hiệu Ứng Tuyết/Sao/Tim</b> + Ống Kính + Khung Viền), ấn <b>Áp Dụng</b> rồi chụp ngay bằng ô đầu tiên <b>✨ Combo Tự Phối</b> trên Locket.</p>
        </div>
        <a class="btn" href="/picker" style="background:linear-gradient(135deg,#8b5cf6,#f59e0b);color:#fff;padding:11px 18px;font-size:14px;text-decoration:none;border-radius:14px">🎛️ Mở Nút Nổi Phối Bộ Lọc</a>
      </div>

      <div id="active-filter-banner" style="background:#0f172a;border:1px solid #8b5cf6;border-radius:12px;padding:12px 14px;margin-bottom:0;font-size:13.5px">Đang tải Combo bộ lọc...</div>
    </div>

    <div class="tabs">
      <button class="tab active" onclick="showTab('frames',this)">🖼️ 56 Khung Widget Màn Hình Chính</button>
      <button class="tab" onclick="showTab('captions',this)">💬 Chữ Màu Caption (Dễ Dùng Cho Nữ)</button>
      <button class="tab" onclick="showTab('filters',this)">✨ Tạo Filter Riêng</button>
    </div>

    <div id="tab-frames" class="panel active">
      <h3 style="margin-top:0">Chọn Khung Viền Cho Widget Ngoài Màn Hình Chính iPhone (56 Khung VIP)</h3>
      <p style="color:var(--muted);font-size:13px;margin:0 0 10px">Khung chọn ở đây sẽ hiển thị trên <b>Widget Locket ngoài màn hình chính iPhone</b>.</p>
      <div id="active-frame-banner" style="background:#0f172a;border:1px solid var(--gold);border-radius:14px;padding:12px;margin-bottom:12px;display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:12px">Đang tải khung đang dùng...</div>
      <div id="frames-grid" class="grid">Đang tải 56 khung...</div>
    </div>

    <div id="tab-captions" class="panel">
      <div style="background:#0f172a;border:1px solid #f472b6;border-radius:16px;padding:16px;margin-bottom:16px">
        <h3 style="margin:0 0 8px;color:#f472b6">💖 Gõ Chữ Màu Gradient Ngay Trong App Locket (Siêu Dễ • Không Cần Nhớ Lệnh!)</h3>

        <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:10px;margin-bottom:14px">
          <div style="background:#151c2c;border:1px solid #334155;border-radius:12px;padding:11px">
            <div style="color:#f472b6;font-weight:800;font-size:13px;margin-bottom:4px">📸 Bước 1: Chụp ảnh &amp; Chạm vào ảnh</div>
            <div style="color:#cbd5e1;font-size:12.5px;line-height:1.4">Mở Locket chụp ảnh như bình thường, sau đó chạm vào dòng <b>"Nhập tin nhắn..."</b> trên bức ảnh.</div>
          </div>
          <div style="background:#151c2c;border:1px solid #334155;border-radius:12px;padding:11px">
            <div style="color:#38bdf8;font-weight:800;font-size:13px;margin-bottom:4px">🥰 Bước 2: Gõ chữ + Thả 1 Icon bất kỳ</div>
            <div style="color:#cbd5e1;font-size:12.5px;line-height:1.4">Gõ nội dung kèm 1 icon trên bàn phím iPhone (VD: <code>🩷 Đi trà sữa</code>, <code>❄️ Lạnh quá</code>, <code>🍵 Matcha</code>).</div>
          </div>
          <div style="background:#151c2c;border:1px solid #334155;border-radius:12px;padding:11px">
            <div style="color:#10b981;font-weight:800;font-size:13px;margin-bottom:4px">✨ Bước 3: Bấm Gửi &rarr; Tự động lên màu!</div>
            <div style="color:#cbd5e1;font-size:12.5px;line-height:1.4">App tự đọc icon bạn gõ để biến thành <b>Thẻ Màu Gradient</b> hợp với icon đó (hoặc theo màu bạn chọn sẵn ở dưới)!</div>
          </div>
        </div>

        <div style="font-size:13px;font-weight:700;color:#fff;margin-bottom:8px">🎀 Chọn Kiểu Lên Màu Tự Động Khi Gõ Chữ Trong App Locket (Bấm 1 chạm để chọn):</div>
        <div id="caption-preset-grid" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(195px,1fr));gap:8px;margin-bottom:10px">
          <div class="cap-preset-btn" data-mode="auto_emoji" data-preset="auto" onclick="selectCaptionTheme('auto_emoji','auto','🩷','#FF758C','#FF7EB3')" style="background:linear-gradient(135deg,#FF758C,#A18CD1,#4FACFE);padding:11px 12px;border-radius:12px;cursor:pointer;font-weight:700;font-size:12.5px;color:#fff;border:2px solid #fff">
            🌈 Tự Đổi Màu Theo Icon Bạn Gõ<br><span style="font-size:11px;font-weight:400;opacity:.92">Gõ 🩷🌸 ra Hồng • ❄️🌊 ra Xanh • 👑✨ ra Vàng</span>
          </div>
          <div class="cap-preset-btn" data-mode="random_pastel" data-preset="random" onclick="selectCaptionTheme('random_pastel','random','✨','#A18CD1','#FBC2EB')" style="background:linear-gradient(135deg,#f6d365,#fda085);padding:11px 12px;border-radius:12px;cursor:pointer;font-weight:700;font-size:12.5px;color:#000;border:2px solid transparent">
            🎲 Cầu Vồng Pastel Ngẫu Nhiên<br><span style="font-size:11px;font-weight:400;opacity:.85">Mỗi bức ảnh tự đổi 1 màu Pastel xinh xắn</span>
          </div>
          <div class="cap-preset-btn" data-mode="fixed" data-preset="pink" onclick="selectCaptionTheme('fixed','pink','🩷','#FF758C','#FF7EB3')" style="background:linear-gradient(135deg,#FF758C,#FF7EB3);padding:11px 12px;border-radius:12px;cursor:pointer;font-weight:700;font-size:12.5px;color:#fff;border:2px solid transparent">
            🩷 Hồng Đào Kẹo Ngọt<br><span style="font-size:11px;font-weight:400;opacity:.9">Luôn lên màu Hồng Đào cute</span>
          </div>
          <div class="cap-preset-btn" data-mode="fixed" data-preset="gold" onclick="selectCaptionTheme('fixed','gold','👑','#F59E0B','#D97706')" style="background:linear-gradient(135deg,#F59E0B,#D97706);padding:11px 12px;border-radius:12px;cursor:pointer;font-weight:700;font-size:12.5px;color:#000;border:2px solid transparent">
            👑 Vàng Gold Công Chúa<br><span style="font-size:11px;font-weight:400;opacity:.85">Luôn lên màu Vàng Gold sang chảnh</span>
          </div>
          <div class="cap-preset-btn" data-mode="fixed" data-preset="purple" onclick="selectCaptionTheme('fixed','purple','🦋','#A18CD1','#FBC2EB')" style="background:linear-gradient(135deg,#A18CD1,#FBC2EB);padding:11px 12px;border-radius:12px;cursor:pointer;font-weight:700;font-size:12.5px;color:#000;border:2px solid transparent">
            🦋 Tím Pastel Mộng Mơ<br><span style="font-size:11px;font-weight:400;opacity:.85">Luôn lên màu Tím Hồng nhẹ nhàng</span>
          </div>
          <div class="cap-preset-btn" data-mode="fixed" data-preset="blue" onclick="selectCaptionTheme('fixed','blue','❄️','#4FACFE','#00F2FE')" style="background:linear-gradient(135deg,#4FACFE,#00F2FE);padding:11px 12px;border-radius:12px;cursor:pointer;font-weight:700;font-size:12.5px;color:#000;border:2px solid transparent">
            ❄️ Xanh Băng Muối Biển<br><span style="font-size:11px;font-weight:400;opacity:.85">Luôn lên màu Xanh Băng mát lạnh</span>
          </div>
          <div class="cap-preset-btn" data-mode="fixed" data-preset="green" onclick="selectCaptionTheme('fixed','green','🍵','#11998E','#38EF7D')" style="background:linear-gradient(135deg,#11998E,#38EF7D);padding:11px 12px;border-radius:12px;cursor:pointer;font-weight:700;font-size:12.5px;color:#000;border:2px solid transparent">
            🍵 Xanh Matcha Chữa Lành<br><span style="font-size:11px;font-weight:400;opacity:.85">Luôn lên màu Xanh Matcha tươi mát</span>
          </div>
          <div class="cap-preset-btn" data-mode="fixed" data-preset="dark" onclick="selectCaptionTheme('fixed','dark','🖤','#232526','#FF416C')" style="background:linear-gradient(135deg,#232526,#FF416C);padding:11px 12px;border-radius:12px;cursor:pointer;font-weight:700;font-size:12.5px;color:#fff;border:2px solid transparent">
            🖤 Đen Hồng Blink Luxury<br><span style="font-size:11px;font-weight:400;opacity:.9">Luôn lên màu Đen Hồng cá tính</span>
          </div>
        </div>
        <div id="inapp-cap-status" style="font-size:12.5px;color:#10b981;font-weight:700">✓ Đang bật: Tự động đổi màu theo Icon bạn gõ trong Locket!</div>
      </div>

      <h3 style="margin-top:0">Hoặc Tạo Thẻ Chữ Màu Đưa Sẵn Vào Thanh Vuốt Locket</h3>
      <div class="row">
        <input id="cap-text" placeholder="Nội dung (VD: Đỉnh nóc kịch trần / Đi trà sữa...)">
        <input id="cap-emoji" placeholder="Icon (VD: 🩷✨)" style="max-width:130px" value="🩷✨">
      </div>
      <div class="row">
        <label style="font-size:13px;color:var(--muted)">Màu đầu: <input type="color" id="cap-c1" value="#FF758C" style="min-width:60px;height:38px;padding:2px"></label>
        <label style="font-size:13px;color:var(--muted)">Màu cuối: <input type="color" id="cap-c2" value="#FF7EB3" style="min-width:60px;height:38px;padding:2px"></label>
        <label style="font-size:13px;color:var(--muted)">Màu chữ: <input type="color" id="cap-tc" value="#FFFFFF" style="min-width:60px;height:38px;padding:2px"></label>
        <button class="btn" onclick="addCaption()">+ Bơm Vào Thanh Vuốt Locket</button>
      </div>
      <h4>Các Thẻ Caption đang có sẵn trong thanh vuốt Locket:</h4>
      <div id="caps-list"></div>
    </div>

    <div id="tab-filters" class="panel">
      <h3 style="margin-top:0">Bộ Sưu Tập 126 Filter Camera &amp; Khung Ảnh</h3>
      <div class="row">
        <input id="fil-name" placeholder="Tên Filter mới (VD: ❄️ Tuyết Seoul)">
        <input id="fil-prompt" placeholder="Mô tả hiệu ứng">
        <select id="fil-snow" style="max-width:210px"><option value="snow">❄️ Tuyết rơi (snow)</option><option value="stars">🌠 Sao băng (stars)</option><option value="hearts">💖 Mưa tim (hearts)</option><option value="sakura">🌸 Hoa anh đào (sakura)</option><option value="film">🎞️ Màu Film / Glow</option></select>
        <button class="btn" onclick="addFilter()">+ Thêm Filter</button>
      </div>
      <div id="filters-list"></div>
    </div>
  </div>
</div>
<div id="toast" class="toast"></div>
<script>
let currentUser='';
let lastStateData=null;
function showTab(id,btn){{
  document.querySelectorAll('#studio-content > .panel').forEach(p=>{{if(p.id&&p.id.startsWith('tab-'))p.classList.remove('active');}});
  document.querySelectorAll('.tab').forEach(t=>t.classList.remove('active'));
  document.getElementById('tab-'+id).classList.add('active');
  btn.classList.add('active');
}}
function notify(msg){{
  const t=document.getElementById('toast');
  t.textContent=msg;t.style.display='block';
  setTimeout(()=>t.style.display='none',3000);
}}
async function verifyCustomer(){{
  const u=document.getElementById('cust-username').value.trim();
  if(!u)return alert('Vui lòng nhập Username hoặc Link Locket của bạn!');
  currentUser=u;
  localStorage.setItem('locket_vip_user',u);
  await loadState();
}}
async function loadState(){{
  const r=await fetch('/api/mod/state?u='+encodeURIComponent(currentUser));
  const d=await r.json();
  lastStateData=d;
  const cb=document.getElementById('cust-badge');
  if(!d.authorized){{
    document.getElementById('studio-content').style.display='none';
    cb.innerHTML=`<span style="color:#ef4444;font-weight:700">⛔ ${{d.authMsg||'Tài khoản chưa kích hoạt Locket Gold. Vui lòng mua gói tại Trang Chủ!'}}</span>`;
    return;
  }}
  document.getElementById('studio-content').style.display='block';
  const cust=d.customer||{{username:currentUser,plan_name:'Locket Gold VIP',bound_uids_count:0,max_uids:1}};
  cb.innerHTML=`<span style="color:#10b981;font-weight:700">✓ Đang tùy chỉnh cho: @${{cust.username}}</span> &bull; Gói: <b style="color:var(--gold)">${{cust.plan_name}}</b> &bull; Bảo mật: <b>🔒 Đã khóa (${{(cust.bound_uids_count||0)}}/${{cust.max_uids||1}} máy)</b>`;
  const fg=document.getElementById('frames-grid');
  const afBanner=document.getElementById('active-frame-banner');
  if(afBanner){{
    const imgHtml=d.activeFramePreviewUrl?`<img src="${{d.activeFramePreviewUrl}}" style="width:56px;height:56px;border-radius:10px;background:#1e293b;object-fit:contain;border:1px solid var(--gold)">`:'';
    afBanner.innerHTML=`<div style="display:flex;align-items:center;gap:12px">${{imgHtml}}<div><div style="font-size:14px"><b>🖼️ Khung Widget ngoài màn hình chính:</b> <span style="color:var(--gold);font-weight:700">${{d.activeFrameName}}</span></div><div style="font-size:12px;color:var(--muted);margin-top:3px">Mã: <code>${{d.activeFrameId||'none'}}</code></div></div></div>`;
  }}
  fg.innerHTML=d.frames.map(f=>{{
    const isAct=(d.activeFrameId===f.id||d.activeFrame.uid===f.id);
    return `
    <div class="fcard ${{isAct?'active':''}}" onclick="setFrame('${{f.id}}')" style="${{isAct?'border:2px solid var(--gold);box-shadow:0 0 14px rgba(245,158,11,0.35)':''}}">
      <img src="${{f.web_url||f.url}}" loading="lazy">
      <div class="fn">${{f.name}}</div>
      <div class="fb" style="${{isAct?'color:#10b981;font-weight:800':''}}">${{isAct?'✓ ĐANG DÙNG':(f.badge||'VIP')}}</div>
    </div>`;
  }}).join('');
  const cl=document.getElementById('caps-list');
  if(d.inappCaption){{
    const curMode=d.inappCaption.mode||'auto_emoji';
    const curPreset=d.inappCaption.preset||'auto';
    document.querySelectorAll('.cap-preset-btn').forEach(b=>{{
      const isMatch=(b.dataset.mode===curMode && (curMode!=='fixed' || b.dataset.preset===curPreset));
      b.style.border=isMatch?'2.5px solid #fff':'2px solid transparent';
      b.style.transform=isMatch?'scale(1.02)':'none';
    }});
  }}
  cl.innerHTML=d.customCaptions.map(c=>{{
    const bg=(c.background&&c.background.colors)||['#334155','#1e293b'];
    const em=(c.icon&&c.icon.data)||'';
    return `<span class="pill" style="background:linear-gradient(135deg,${{bg[0]}},${{bg[1]||bg[0]}});color:${{c.text_color||'#fff'}}">${{em}} ${{c.text}}</span>`;
  }}).join('');
  const afb=document.getElementById('active-filter-banner');
  afb.innerHTML=`<div><b>✨ Tổ hợp hiệu ứng đang chọn tại Nút Nổi (/picker):</b> <span style="color:#10b981;font-weight:800">${{d.comboSummary}}</span></div>`;
}}
async function selectCaptionTheme(mode,preset,emoji,c1,c2){{
  notify('🎀 Đang lưu kiểu màu Caption trong app...');
  const r=await fetch('/api/mod/inapp_caption',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{enabled:true,mode,preset,emoji,c1,c2,tc:'#FFFFFF',username:currentUser}})}});
  const d=await r.json();
  if(d.ok){{
    const stEl=document.getElementById('inapp-cap-status');
    if(stEl)stEl.textContent='✓ Đã chọn kiểu màu! Bây giờ vào Locket chụp ảnh rồi gõ chữ trong ô "Nhập tin nhắn..." là tự động lên màu này!';
    notify('✓ '+d.msg);
    loadState();
  }}
}}
async function setSingleName(){{
  const name=document.getElementById('single-name').value.trim();
  if(!name)return alert('Nhập tên 1 chữ bạn muốn đổi (VD: Vợ, Chồng)!');
  notify('Đang đổi tên 1 chữ & khóa Gold Badge...');
  const r=await fetch('/api/mod/name',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{name,username:currentUser}})}});
  const d=await r.json();
  if(d.ok){{notify('✓ '+d.msg);}}
}}
async function setFrame(id){{
  notify('Đang gắn khung cho Widget ngoài màn hình chính...');
  const r=await fetch('/api/mod/frame',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{id,username:currentUser}})}});
  const d=await r.json();
  if(d.ok){{notify('✓ Đã gắn khung Widget: '+d.name+'!');loadState();}}
}}
async function addCaption(){{
  const text=document.getElementById('cap-text').value.trim();
  const emoji=document.getElementById('cap-emoji').value.trim();
  const c1=document.getElementById('cap-c1').value;
  const c2=document.getElementById('cap-c2').value;
  const tc=document.getElementById('cap-tc').value;
  if(!text)return alert('Nhập nội dung caption!');
  const r=await fetch('/api/mod/caption',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{text,emoji,c1,c2,tc,username:currentUser}})}});
  const d=await r.json();
  if(d.ok){{document.getElementById('cap-text').value='';notify('✓ Đã bơm Caption vào Locket!');loadState();}}
}}
async function addFilter(){{
  const name=document.getElementById('fil-name').value.trim();
  const prompt=document.getElementById('fil-prompt').value.trim();
  const particle=document.getElementById('fil-snow').value;
  if(!name||!prompt)return alert('Nhập tên và prompt filter!');
  const r=await fetch('/api/mod/filter',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{name,prompt,particle,username:currentUser}})}});
  const d=await r.json();
  if(d.ok){{document.getElementById('fil-name').value='';document.getElementById('fil-prompt').value='';notify('✓ Đã thêm Filter!');loadState();}}
}}
(function init(){{
  const q=new URLSearchParams(window.location.search).get('u')||localStorage.getItem('locket_vip_user')||'adolfd';
  if(q){{
    document.getElementById('cust-username').value=q;
    currentUser=q;
    loadState();
  }}
}})();
</script></body></html>""".encode("utf-8")


def _legacy_unused_admin() -> bytes:
    """Legacy Admin Panel replaced by locket_storefront_ui.render_admin_page."""
    return """<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Admin Quản Trị Thương Mại — Locket Gold &amp; Spotify VIP</title>
<style>
:root{--bg:#070a12;--card:#111827;--border:#1f2937;--gold:#f59e0b;--text:#f8fafc;--muted:#94a3b8;--green:#10b981;--red:#ef4444}
*{box-sizing:border-box}body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;background:var(--bg);color:var(--text);margin:0;padding:16px}
.wrap{max-width:1180px;margin:0 auto}
.top{display:flex;justify-content:space-between;align-items:center;background:var(--card);border:1px solid var(--border);border-radius:16px;padding:16px 20px;margin-bottom:16px;flex-wrap:wrap;gap:10px}
.top h1{margin:0;font-size:20px;color:var(--gold)}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px;margin-bottom:16px}
.scard{background:var(--card);border:1px solid var(--border);border-radius:16px;padding:16px}
.scard .sv{font-size:26px;font-weight:800;color:var(--gold);margin-top:4px}
.box{background:var(--card);border:1px solid var(--border);border-radius:18px;padding:18px;margin-bottom:16px}
.box h3{margin:0 0 12px;color:var(--gold);font-size:16.5px}
.row{display:flex;gap:10px;flex-wrap:wrap;margin-bottom:10px}
input,select,textarea{background:#070a12;border:1px solid #334155;color:#fff;padding:10px 12px;border-radius:10px;font-size:13.5px;flex:1;min-width:140px}
.btn{background:var(--gold);color:#000;font-weight:700;padding:10px 16px;border-radius:10px;border:none;cursor:pointer;font-size:13.5px;text-decoration:none;display:inline-block}
.btn.green{background:var(--green);color:#000}
.btn.red{background:var(--red);color:#fff}
.btn.blue{background:#38bdf8;color:#000}
table{width:100%;border-collapse:collapse;font-size:13px}
th,td{padding:10px 8px;border-bottom:1px solid var(--border);text-align:left}
th{color:var(--muted);font-weight:600}
.badge{display:inline-block;padding:3px 8px;border-radius:999px;font-size:11px;font-weight:700}
</style></head>
<body><div class="wrap">
  <div class="top">
    <h1>🛡️ Quản Trị Thương Mại • Phân Tách Gói Locket / Spotify / Combo &amp; Chống Crack</h1>
    <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap">
      <input id="adm-key" type="password" placeholder="Mật khẩu Admin (mặc định: admin123)" value="admin123" style="max-width:200px">
      <button class="btn" onclick="loadAdmin()">🔄 Tải Dữ Liệu</button>
      <a class="btn blue" href="/">Trang Khách</a>
      <a class="btn" style="background:#8b5cf6;color:#fff" href="/picker">Nút Nổi /picker</a>
      <a class="btn" href="/custom">Trang Custom</a>
    </div>
  </div>

  <div id="stats-row" class="stats"></div>

  <div class="row" style="align-items:stretch">
    <div class="box" style="flex:1;min-width:340px;margin-bottom:0">
      <h3>⚡ 1. Kích Hoạt Nhanh Cho Khách (Đầy Đủ 19 Gói Riêng / Chung / Spotify / Combo)</h3>
      <div class="row">
        <input id="qa-user" placeholder="Username / Link khách (VD: @ngocanh)">
        <select id="qa-plan" style="max-width:265px"></select>
        <button class="btn green" onclick="quickActivate()">⚡ Tạo Link Cài Đặt</button>
      </div>
      <div id="qa-result" style="display:none;background:#070a12;border:1px solid var(--green);border-radius:12px;padding:12px;margin-top:10px;font-size:13px"></div>
    </div>

    <div class="box" style="flex:1;min-width:340px;margin-bottom:0">
      <h3>🎟️ 2. Tạo Mã Key / Voucher Số Lượng Lớn (Phát Cho Khách / Đại Lý / CTV)</h3>
      <div class="row">
        <select id="vk-plan"></select>
        <input id="vk-count" type="number" value="10" min="1" max="200" style="max-width:90px">
        <button class="btn" onclick="genVouchers()">+ Tạo Key</button>
      </div>
      <textarea id="vk-output" rows="3" placeholder="Danh sách mã Key vừa tạo sẽ hiện ở đây để bạn Copy gửi khách..." readonly style="width:100%;font-family:monospace"></textarea>
    </div>
  </div>

  <div class="box" style="margin-top:16px">
    <h3>💳 3. Đơn Hàng Quét Mã VietQR (Tự Động Qua Webhook Hoặc Duyệt 1 Chạm)</h3>
    <div style="overflow-x:auto"><table id="orders-tbl"><thead><tr><th>Mã Đơn</th><th>Khách Hàng</th><th>Gói Đăng Ký</th><th>Dịch Vụ</th><th>Số Tiền</th><th>Trạng Thái</th><th>Thao Tác</th></tr></thead><tbody></tbody></table></div>
  </div>

  <div class="box">
    <h3>👥 4. Danh Sách Khách Hàng &amp; Trạng Thái Khóa Máy Chống Share / Crack (DRM)</h3>
    <div style="overflow-x:auto"><table id="cust-tbl"><thead><tr><th>Username</th><th>Gói</th><th>Phạm Vi Dịch Vụ</th><th>Lượt Tải Hồ Sơ</th><th>Thiết Bị / UID Đã Khóa</th><th>IP Thiết Bị</th><th>Chặn Share Lậu</th><th>Thao Tác</th></tr></thead><tbody></tbody></table></div>
  </div>

  <div class="box">
    <h3>🌐 5. Cấu Hình Domain Thương Mại (VPS), Chống Crack &amp; Ngân Hàng VietQR</h3>
    <div class="row">
      <input id="st-domain" placeholder="Domain VPS thương mại (VD: vip.tenmiencuaban.com — Để trống nếu chạy LAN)">
      <input id="st-admkey" placeholder="Đổi mật khẩu Admin (Mặc định: admin123)" style="max-width:220px">
      <label style="display:flex;align-items:center;gap:6px;font-size:13px;background:#070a12;padding:8px 12px;border-radius:10px;border:1px solid #334155">
        <input type="checkbox" id="st-block-pub" checked style="min-width:16px;width:16px"> Khóa link tải chùa (/LocketGold.mobileconfig)
      </label>
      <label style="display:flex;align-items:center;gap:6px;font-size:13px;background:#070a12;padding:8px 12px;border-radius:10px;border:1px solid #334155">
        <input type="checkbox" id="st-strict-drm" checked style="min-width:16px;width:16px"> Khóa cứng UID chống share lậu
      </label>
    </div>
    <div class="row">
      <input id="st-bank" placeholder="Mã Ngân Hàng (VD: MB, VCB, ACB, TCB)">
      <input id="st-acc" placeholder="Số Tài Khoản">
      <input id="st-owner" placeholder="Tên Chủ Tài Khoản (Không dấu)">
      <input id="st-secret" placeholder="Webhook Secret (SePay/Casso)">
      <input id="st-apk" placeholder="Link APK Android ngoài (hoặc để trống dùng android_apk/LocketGold.apk)">
      <button class="btn" onclick="saveSettings()">💾 Lưu Cấu Hình Server</button>
    </div>
    <div style="font-size:12.5px;color:var(--muted);line-height:1.5">
      💡 <b>Khi lên VPS có Domain thật:</b> Chỉ cần điền Domain (VD: <code>vip.domaincuaban.com</code>) vào ô <b>Domain VPS thương mại</b> ở trên hoặc chạy lệnh <code>python locket_selfhost.py --host vip.domaincuaban.com --ip &lt;IP-VPS&gt;</code>. Toàn bộ hồ sơ <code>.mobileconfig</code>, DoH DNS, Nút nổi <code>/picker</code> và Webhook SePay <code>https://vip.domaincuaban.com/api/commercial/webhook</code> sẽ tự động chuyển sang Domain thật 100%!
    </div>
  </div>
</div>
<script>
let ALL_PLANS=[];
function admHeaders(){return {'Content-Type':'application/json','X-Admin-Key':document.getElementById('adm-key').value.trim()};}
function svcTag(svc){
  if(svc==='combo')return '<span class="badge" style="background:#4c1d95;color:#e9d5ff">🔥 Gộp Locket+Spotify</span>';
  if(svc==='spotify')return '<span class="badge" style="background:#064e3b;color:#6ee7b7">🎧 Chỉ Spotify</span>';
  if(svc==='android')return '<span class="badge" style="background:#14532d;color:#86efac">🤖 Android APK</span>';
  return '<span class="badge" style="background:#78350f;color:#fde68a">👑 Chỉ Locket</span>';
}
async function loadAdmin(){
  const r=await fetch('/api/commercial/admin_state',{headers:admHeaders()});
  const d=await r.json();
  if(!d.ok)return alert(d.msg||'Sai mật khẩu Admin!');
  ALL_PLANS=d.db.plans||[];
  const qaSel=document.getElementById('qa-plan');
  const vkSel=document.getElementById('vk-plan');
  if(ALL_PLANS.length){
    const curQa=qaSel.value||'locket_1y';
    const curVk=vkSel.value||'locket_1y';
    const opts=ALL_PLANS.map(p=>`<option value="${p.id}">${p.name} (${Number(p.price).toLocaleString('vi-VN')}đ • ${p.max_uids} máy)</option>`).join('');
    qaSel.innerHTML=opts;vkSel.innerHTML=opts;
    qaSel.value=curQa;vkSel.value=curVk;
  }
  const custs=Object.values(d.db.customers||{});
  const orders=Object.values(d.db.orders||{}).sort((a,b)=>b.created_at-a.created_at);
  const vouchers=Object.values(d.db.vouchers||{});
  const revenue=orders.filter(o=>o.status==='PAID').reduce((s,o)=>s+Number(o.amount||0),0);
  const totalBlocks=custs.reduce((s,c)=>s+Number(c.share_blocks||0),0);
  document.getElementById('stats-row').innerHTML=`
    <div class="scard"><div>Khách Hàng Active</div><div class="sv">${custs.length}</div></div>
    <div class="scard"><div>Tổng Gói Thương Mại</div><div class="sv">${ALL_PLANS.length}</div></div>
    <div class="scard"><div>Key / Voucher Chưa Dùng</div><div class="sv">${vouchers.filter(v=>!v.used).length}</div></div>
    <div class="scard"><div>Doanh Thu VietQR</div><div class="sv">${revenue.toLocaleString('vi-VN')}đ</div></div>
    <div class="scard"><div>Số Lần Chặn Crack / Share</div><div class="sv" style="color:#ef4444">${totalBlocks}</div></div>`;
  const st=d.db.settings||{};
  document.getElementById('st-domain').value=st.public_domain||'';
  document.getElementById('st-admkey').value=st.admin_key||'admin123';
  document.getElementById('st-block-pub').checked=(st.block_public_profiles!==false);
  document.getElementById('st-strict-drm').checked=(st.strict_anti_share!==false);
  document.getElementById('st-bank').value=st.bank_id||'MB';
  document.getElementById('st-acc').value=st.bank_account||'';
  document.getElementById('st-owner').value=st.bank_owner||'';
  document.getElementById('st-secret').value=st.webhook_secret||'';
  document.getElementById('st-apk').value=st.apk_url||'';

  document.querySelector('#orders-tbl tbody').innerHTML=orders.slice(0,30).map(o=>{
    const ext=(o.service==='android'||String(o.plan_id).startsWith('android'))?'.apk':'.mobileconfig';
    return `
    <tr>
      <td><b>${o.code}</b></td>
      <td>@${o.username}</td>
      <td>${o.plan_name}</td>
      <td>${svcTag(o.service)}</td>
      <td>${Number(o.amount).toLocaleString('vi-VN')}đ</td>
      <td><span class="badge" style="background:${o.status==='PAID'?'#065f46':'#78350f'};color:#fff">${o.status}</span></td>
      <td>${o.status!=='PAID'?`<button class="btn green" style="padding:5px 10px;font-size:12px" onclick="approveOrder('${o.code}')">✓ Duyệt Đơn Ngay</button>`:`<a href="/dl/${o.dl_token}${ext}" style="color:#38bdf8;font-size:12px">Link Cài (${ext})</a>`}</td>
    </tr>`;}).join('')||'<tr><td colspan="7" style="color:var(--muted)">Chưa có đơn hàng nào.</td></tr>';

  document.querySelector('#cust-tbl tbody').innerHTML=custs.map(c=>`
    <tr>
      <td><b>@${c.username}</b></td>
      <td>${c.plan_name}</td>
      <td>${svcTag(c.service)}</td>
      <td><span class="badge" style="background:${c.dl_count>=c.max_downloads?'#7f1d1d':'#065f46'}">${c.dl_count}/${c.max_downloads} lượt</span></td>
      <td><code>${(c.bound_uids||[]).join(', ')||'Chưa khóa (Tự khóa khi mở app)'}</code> (${(c.bound_uids||[]).length}/${c.max_uids||1} máy)</td>
      <td><code>${(c.bound_ips||[]).join(', ')||'-'}</code></td>
      <td style="color:${c.share_blocks>0?'#ef4444':'#94a3b8'};font-weight:700">${c.share_blocks||0} lần</td>
      <td style="display:flex;gap:6px;flex-wrap:wrap">
        <button class="btn blue" style="padding:5px 10px;font-size:11.5px" onclick="resetCustomerDl('${c.username}')">🔄 Cấp Lại Link &amp; Reset Máy</button>
        <button class="btn ${c.status==='ACTIVE'?'red':'green'}" style="padding:5px 10px;font-size:11.5px" onclick="toggleCustStatus('${c.username}')">${c.status==='ACTIVE'?'🚫 Khóa':'✓ Mở'}</button>
      </td>
    </tr>`).join('');
}
async function quickActivate(){
  const username=document.getElementById('qa-user').value.trim();
  const plan_id=document.getElementById('qa-plan').value;
  if(!username)return alert('Nhập Username khách hàng!');
  const r=await fetch('/api/commercial/admin_action',{method:'POST',headers:admHeaders(),body:JSON.stringify({action:'quick_activate',username,plan_id})});
  const d=await r.json();
  if(!d.ok)return alert(d.msg);
  const c=d.customer;
  const ext=(c.service==='android'||String(c.plan_id).startsWith('android'))?'.apk':'.mobileconfig';
  const dom=(document.getElementById('st-domain').value.trim())||window.location.host;
  const proto=window.location.protocol;
  const fullUrl=`${proto}//${dom}/dl/${c.dl_token}${ext}`;
  const box=document.getElementById('qa-result');
  box.style.display='block';
  box.innerHTML=`<div><b>✓ Đã kích hoạt cho @${c.username} — ${c.plan_name} (Tối đa ${c.max_uids} máy / ${c.max_downloads} lượt tải)!</b></div>
    <div style="margin:6px 0">Link tải bảo mật (${c.max_downloads} lượt tải): <input value="${fullUrl}" readonly onclick="this.select()" style="width:100%;margin-top:4px;font-family:monospace"></div>`;
  loadAdmin();
}
async function genVouchers(){
  const plan_id=document.getElementById('vk-plan').value;
  const count=document.getElementById('vk-count').value;
  const r=await fetch('/api/commercial/admin_action',{method:'POST',headers:admHeaders(),body:JSON.stringify({action:'gen_vouchers',plan_id,count})});
  const d=await r.json();
  if(!d.ok)return alert(d.msg);
  document.getElementById('vk-output').value=d.vouchers.map(v=>v.code).join('\\n');
  loadAdmin();
}
async function approveOrder(code){
  const r=await fetch('/api/commercial/admin_action',{method:'POST',headers:admHeaders(),body:JSON.stringify({action:'approve_order',code})});
  const d=await r.json();
  if(d.ok)loadAdmin();else alert(d.msg);
}
async function resetCustomerDl(username){
  const r=await fetch('/api/commercial/admin_action',{method:'POST',headers:admHeaders(),body:JSON.stringify({action:'reset_dl',username})});
  const d=await r.json();
  if(d.ok){
    const c=d.customer;
    const ext=(c.service==='android'||String(c.plan_id).startsWith('android'))?'.apk':'.mobileconfig';
    const dom=(document.getElementById('st-domain').value.trim())||window.location.host;
    const fullUrl=`${window.location.protocol}//${dom}/dl/${c.dl_token}${ext}`;
    prompt('Đã cấp lại lượt tải mới & xóa khóa thiết bị cũ cho @'+username+'. Copy link mới gửi khách:',fullUrl);
    loadAdmin();
  }
}
async function toggleCustStatus(username){
  const r=await fetch('/api/commercial/admin_action',{method:'POST',headers:admHeaders(),body:JSON.stringify({action:'toggle_status',username})});
  const d=await r.json();
  if(d.ok)loadAdmin();
}
async function saveSettings(){
  const public_domain=document.getElementById('st-domain').value.trim();
  const admin_key=document.getElementById('st-admkey').value.trim()||'admin123';
  const block_public_profiles=document.getElementById('st-block-pub').checked;
  const strict_anti_share=document.getElementById('st-strict-drm').checked;
  const bank_id=document.getElementById('st-bank').value.trim();
  const bank_account=document.getElementById('st-acc').value.trim();
  const bank_owner=document.getElementById('st-owner').value.trim();
  const webhook_secret=document.getElementById('st-secret').value.trim();
  const apk_url=document.getElementById('st-apk').value.trim();
  const r=await fetch('/api/commercial/admin_action',{method:'POST',headers:admHeaders(),body:JSON.stringify({action:'save_settings',public_domain,admin_key,block_public_profiles,strict_anti_share,bank_id,bank_account,bank_owner,webhook_secret,apk_url})});
  const d=await r.json();
  if(d.ok){
    document.getElementById('adm-key').value=admin_key;
    alert('✓ Đã lưu cấu hình Domain, Bảo mật Chống Crack & Ngân hàng!');
    loadAdmin();
  }
}
loadAdmin();
</script></body></html>""".encode("utf-8")
