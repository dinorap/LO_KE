#!/usr/bin/env python3
"""
Hybrid Combo + Single-Filter Engine for Locket Gold:
1. ✨ Combo Tự Phối (`filter_my_combo`): executes the exact 2 / 3 / 4 filters chosen on the Floating Button Popup (/picker).
2. 🔥 10 Hot Pre-Mixed 2/3/4-Layer Combos (`combo_*`): 1-tap instant multi-filter combos right inside Locket [👕 Quần áo] (zero web, zero dummy shots!).
3. 126 Clean Single Filters: tapping any normal filter inside Locket runs ONLY that 1 filter (zero bleed-over!).
"""

import io
import json
import os
import ssl
import urllib.request
from PIL import Image, ImageDraw, ImageFont

RAW_ICON_MEM = {}
RENDERED_ICON_MEM = {}


def tw(code: str) -> str:
    return f"https://cdn.jsdelivr.net/gh/jdecked/twemoji@15.1.0/assets/72x72/{code}.png"


# 10 Hot Pre-Mixed 2/3/4-Layer Combos (1-tap inside Locket [👕 Quần áo]!)
PRESET_COMBOS = [
    (
        "combo_meitu_snow",
        "🍑❄️ Meitu + Tuyết (2x)",
        tw("2744"),
        ["filter_film_meitu", "filter_snow_winter"],
        "2x",
    ),
    (
        "combo_cream_snow_star",
        "🥛❄️🌠 Trắng Kem + Tuyết + Sao (3x)",
        tw("1f320"),
        ["filter_meitu_cream", "filter_snow_winter", "filter_stars_meteor"],
        "3x",
    ),
    (
        "combo_trend_hearts",
        "✨💖 Trend + Mưa Tim (2x)",
        tw("1f496"),
        ["filter_tone_trend", "filter_hearts_pink"],
        "2x",
    ),
    (
        "combo_xingtu_dazz_snow",
        "🧊📸❄️ Muối Biển + Dazz + Tuyết (3x)",
        tw("1f4f8"),
        ["filter_film_xingtu", "filter_dazz_classic_u", "filter_snow_seoul"],
        "3x",
    ),
    (
        "combo_porcelain_sakura",
        "🦢🌸 Trắng Sứ + Anh Đào (2x)",
        tw("1f338"),
        ["filter_xingtu_porcelain", "filter_sakura_spring"],
        "2x",
    ),
    (
        "combo_meitu_vhs_star",
        "🍑📼✨ Meitu + VHS + Ánh Sao (3x)",
        tw("1f4fc"),
        ["filter_film_meitu", "filter_dazz_vhs", "filter_stars_sparkle"],
        "3x",
    ),
    (
        "combo_cream_polaroid_heart",
        "🥛🖼️💖 Trắng Kem + Polaroid + Tim (3x)",
        tw("1f5bc"),
        ["filter_meitu_cream", "filter_dazz_polaroid", "filter_hearts_pink"],
        "3x",
    ),
    (
        "combo_trend_fisheye_meteor",
        "✨🐟🌠 Trend + Fisheye + Sao Băng (3x)",
        tw("1f41f"),
        ["filter_tone_trend", "filter_dazz_fisheye", "filter_stars_meteor"],
        "3x",
    ),
    (
        "combo_full_4_winter",
        "👑 4 Lớp: Meitu + Tuyết + CCD + Khung",
        tw("1f451"),
        ["filter_film_meitu", "filter_snow_winter", "filter_dazz_ccd", "frame_cute_teddy_bear"],
        "4x",
    ),
    (
        "combo_full_4_crush",
        "💘 4 Lớp: Trắng Sứ + Tim + Polaroid + Khung",
        tw("1f498"),
        ["filter_xingtu_porcelain", "filter_hearts_pink", "filter_dazz_polaroid", "frame_locketdio_frame01_1794035889731"],
        "4x",
    ),
]

PRESET_COMBO_MAP = {c[0]: c for c in PRESET_COMBOS}


def get_base_catalog(cert_dir: str):
    frames_p = os.path.join(cert_dir, "frames_catalog.json")
    frames = json.load(open(frames_p, "r", encoding="utf-8")) if os.path.exists(frames_p) else []
    frame_items = [(fr["id"], f"🖼️ {fr['name']}", fr["url"]) for fr in frames]

    cats = [
        ("group_film", "🎨 Màu Da (Meitu • Xingtu • Tone Trend • Film)", "camera.filters", ["#10B981", "#3B82F6"], "color", [
            ("filter_tone_trend", "✨ Tone Trend TikTok", tw("2728")),
            ("filter_film_meitu", "🍑 Meitu Da Mọng Nước", tw("1f351")),
            ("filter_meitu_cream", "🥛 Meitu Trắng Kem", tw("1f95b")),
            ("filter_film_xingtu", "🧊 Xingtu Muối Biển", tw("1f9ca")),
            ("filter_xingtu_porcelain", "🦢 Xingtu Trắng Sứ", tw("1f9a2")),
            ("filter_film_peach", "🌸 Đào Ngọt Hàn Quốc", tw("1f338")),
            ("filter_film_golden_hour", "🌇 Hoàng Hôn Golden", tw("1f307")),
            ("filter_film_blue_hour", "🌃 Đêm Xanh Blue Hour", tw("1f303")),
            ("filter_film_matcha", "🍵 Kyoto Matcha Tone", tw("1f375")),
            ("filter_film_milk_tea", "🧋 Trà Sữa Caramel", tw("1f9cb")),
            ("filter_film_cyber", "⚡ Neon Cyberpunk", tw("26a1")),
            ("filter_film_bw", "🎬 Trắng Đen Điện Ảnh", tw("1f3ac")),
            ("filter_film_90s", "🏮 Retro 90s HongKong", tw("1f3ee")),
            ("filter_film_summer", "🏖️ Nắng Hè Địa Trung Hải", tw("1f3d6")),
            ("filter_film_dreamy", "☁️ Mơ Màng Soft Focus", tw("2601")),
            ("filter_film_angel_skin", "💎 Da Phát Sáng Glass", tw("1f48e")),
            ("filter_film_vogue", "🕶️ Tạp Chí Vogue Chic", tw("1f576")),
        ]),
        ("group_effects", "❄️ Hiệu Ứng Hạt (Tuyết Rơi • Sao Băng • Mưa Tim)", "snowflake", ["#38BDF8", "#818CF8"], "effects", [
            ("filter_snow_winter", "❄️ Tuyết Rơi Mùa Đông", tw("2744")),
            ("filter_snow_christmas", "🎄 Giáng Sinh Tuyết", tw("1f384")),
            ("filter_snow_seoul", "⛄ Tuyết Đầu Mùa Seoul", tw("26c4")),
            ("filter_snow_blizzard", "🌨️ Bão Tuyết Bắc Cực", tw("1f328")),
            ("filter_snow_crystal", "💎 Pha Lê Băng Giá", tw("1f48e")),
            ("filter_snow_Hokkaido", "🏔️ Tuyết Hokkaido", tw("1f3d4")),
            ("filter_snow_soft", "🤍 Tuyết Nhẹ Lãng Mạn", tw("1f90d")),
            ("filter_snow_night", "🌙 Đêm Tuyết Lấp Lánh", tw("1f319")),
            ("filter_snow_polar", "🌌 Cực Quang Tuyết", tw("1f30c")),
            ("filter_snow_pastel", "🌸 Tuyết Hồng Pastel", tw("1f338")),
            ("filter_snow_golden", "✨ Tuyết Vàng Ấm Áp", tw("2728")),
            ("filter_snow_velvet", "🧣 Tuyết Nhung Đỏ", tw("1f9e3")),
            ("filter_snow_dream", "☁️ Giấc Mơ Tuyết Trắng", tw("2601")),
            ("filter_snow_frozen", "👑 Nữ Hoàng Băng Giá", tw("1f451")),
            ("filter_stars_meteor", "🌠 Mưa Sao Băng Đêm", tw("1f320")),
            ("filter_stars_galaxy", "🌌 Dải Ngân Hà", tw("1f30c")),
            ("filter_stars_sparkle", "✨ Ánh Sao Lấp Lánh", tw("2728")),
            ("filter_stars_wish", "🌟 Ước Nguyện Sao Băng", tw("1f31f")),
            ("filter_stars_moonlight", "🌙 Ánh Trăng & Sao", tw("1f319")),
            ("filter_stars_twinkle", "⭐ Sao Đêm Lung Linh", tw("2b50")),
            ("filter_stars_nebula", "🔮 Tinh Vân Tím", tw("1f52e")),
            ("filter_stars_gold_dust", "💫 Bụi Sao Vàng", tw("1f4ab")),
            ("filter_stars_diamond", "💎 Kim Cương Lấp Lánh", tw("1f48e")),
            ("filter_stars_angel", "👼 Hào Quang Thiên Thần", tw("1f47c")),
            ("filter_stars_aurora", "🌈 Bầu Trời Cực Quang", tw("1f308")),
            ("filter_stars_disco", "🪩 Đèn Disco 90s", tw("1fa99")),
            ("filter_stars_firework", "🎆 Pháo Hoa Đêm Sao", tw("1f386")),
            ("filter_hearts_pink", "💖 Mưa Tim Hồng", tw("1f496")),
            ("filter_hearts_red", "❤️ Mưa Tim Đỏ", tw("2764")),
            ("filter_hearts_crush", "💘 Tương Tư Crush", tw("1f498")),
            ("filter_hearts_neon", "💜 Tim Neon Tím", tw("1f49c")),
            ("filter_hearts_couple", "💑 Hẹn Hò Lãng Mạn", tw("1f491")),
            ("filter_hearts_bubble", "🫧 Bong Bóng Tình Yêu", tw("1fae7")),
            ("filter_hearts_letter", "💌 Thư Tình Ngọt Ngào", tw("1f48c")),
            ("filter_sakura_spring", "🌸 Hoa Anh Đào Rơi", tw("1f338")),
            ("filter_sakura_kyoto", "💮 Mùa Xuân Kyoto", tw("1f4ae")),
            ("filter_sakura_wind", "🌺 Gió Hoa Anh Đào", tw("1f33a")),
            ("filter_hearts_teddy", "🧸 Gấu Bông Ấm Áp", tw("1f9f8")),
            ("filter_hearts_butterfly", "🦋 Bướm Đêm Lấp Lánh", tw("1f98b")),
            ("filter_hearts_rose", "🌹 Cánh Hồng Nhung", tw("1f339")),
        ]),
        ("group_dazz", "📸 Ống Kính Máy Ảnh (Dazz Cam • Fisheye • Film)", "camera.filters", ["#0EA5E9", "#6366F1"], "lens", [
            ("filter_dazz_fisheye", "🐟 Dazz Fisheye Lens", tw("1f41f")),
            ("filter_dazz_vhs", "📼 Dazz VHS 1998 REC", tw("1f4fc")),
            ("filter_dazz_instax", "📸 Dazz Instax Mini", tw("1f4f8")),
            ("filter_dazz_polaroid", "🖼️ Dazz Polaroid Classic", tw("1f5bc")),
            ("filter_dazz_halfframe", "🎞️ Dazz Half-Frame 2x", tw("1f39e")),
            ("filter_dazz_kodak", "☀️ Dazz Kodak Gold 200", tw("2600")),
            ("filter_dazz_fuji", "🍃 Dazz Fujifilm Superia", tw("1f343")),
            ("filter_dazz_cpm35", "📷 Dazz CPM35 Retro", tw("1f4f7")),
            ("filter_dazz_d3d", "🕶️ Dazz 3D Stereo Glitch", tw("1f576")),
            ("filter_dazz_classic_u", "📽️ Dazz Classic U 135", tw("1f4fd")),
            ("filter_dazz_s67", "🎬 Dazz S67 Medium Format", tw("1f3ac")),
            ("filter_dazz_ccd", "💿 Dazz Digital CCD 2005", tw("1f4bf")),
            ("filter_dazz_nt16", "🎥 Dazz Pocket NT16 Super8", tw("1f3a5")),
        ]),
        ("group_frames_vip", "🖼️ 56 Khung Viền Ảnh & Widget VIP", "photo.artframe", ["#F59E0B", "#EC4899"], "frame", frame_items),
    ]
    return cats


def get_name_map(cert_dir: str) -> dict:
    nm = {"filter_my_combo": "✨ Combo Tự Phối"}
    for c_uid, c_name, _, _, _ in PRESET_COMBOS:
        nm[c_uid] = c_name
    for _, _, _, _, _, items in get_base_catalog(cert_dir):
        for uid, name, _ in items:
            nm[uid] = name
    return nm


def classify_filter_uid(uid: str) -> tuple:
    u = (uid or "").strip()
    ul = u.lower()
    if u in PRESET_COMBO_MAP:
        return ("preset_combo", "combo", u)
    if u in ("filter_my_combo", "my_combo"):
        return ("run_combo", "combo", "filter_my_combo")
    if u in ("filter_clear_all", "clear_all", "none", ""):
        return ("clear_all", "all", "none")
    if ul.startswith("frame_"):
        return ("set_slot", "frame", u)
    if "dazz" in ul or any(k in ul for k in ("fisheye", "vhs", "instax", "polaroid", "halfframe")):
        return ("set_slot", "lens", u)
    if any(k in ul for k in (
        "snow", "tuyet", "winter", "noel", "frozen",
        "star", "sao", "meteor", "galaxy", "aurora", "disco", "firework",
        "heart", "tim", "love", "crush", "couple", "rose",
        "sakura", "dao", "spring", "cherry", "butterfly", "teddy", "bubble", "letter",
    )):
        return ("set_slot", "effects", u)
    return ("set_slot", "color", u)


def load_combo_state(cert_dir: str) -> dict:
    p = os.path.join(cert_dir, "combo_state.json")
    if os.path.exists(p):
        try:
            d = json.load(open(p, "r", encoding="utf-8"))
            mode = int(d.get("mode") or 2)
            if mode not in (1, 2, 3, 4):
                mode = 2
            flts = d.get("filters")
            if not isinstance(flts, list):
                flts = []
            flts = [str(x).strip() for x in flts if x and str(x).strip() not in ("none", "filter_my_combo")][:4]
            return {"mode": mode, "filters": flts}
        except Exception:
            pass
    return {"mode": 2, "filters": ["filter_film_meitu", "filter_snow_winter"]}


def save_combo_state(cert_dir: str, state: dict) -> dict:
    mode = int(state.get("mode") or 1)
    if mode not in (1, 2, 3, 4):
        mode = 1
    flts = []
    for x in (state.get("filters") or []):
        s = str(x).strip()
        if s and s not in ("none", "filter_my_combo") and s not in PRESET_COMBO_MAP and s not in flts:
            flts.append(s)
    flts = flts[:4]

    clean = {"mode": mode, "filters": flts}
    os.makedirs(cert_dir, exist_ok=True)
    with open(os.path.join(cert_dir, "combo_state.json"), "w", encoding="utf-8") as f:
        json.dump(clean, f, ensure_ascii=False, indent=2)

    layers = split_filters_into_layers(flts)
    legacy = {
        "slot_color": layers["colors"][0] if layers["colors"] else "none",
        "slot_effect": layers["effects"][0] if layers["effects"] else "none",
        "slot_lens": layers["lenses"][0] if layers["lenses"] else "none",
        "slot_frame": layers["frames"][0] if layers["frames"] else "none",
    }
    try:
        with open(os.path.join(cert_dir, "filter_state.json"), "w", encoding="utf-8") as f:
            json.dump(legacy, f, ensure_ascii=False)
    except Exception:
        pass
    return clean


def split_filters_into_layers(uids: list) -> dict:
    colors, effects, lenses, frames = [], [], [], []
    for u in (uids or []):
        act, kind, val = classify_filter_uid(u)
        if act != "set_slot" or not val or val == "none":
            continue
        if kind == "color" and val not in colors:
            colors.append(val)
        elif kind == "effects" and val not in effects:
            effects.append(val)
        elif kind == "lens" and val not in lenses:
            lenses.append(val)
        elif kind == "frame" and val not in frames:
            frames.append(val)
    return {"colors": colors, "effects": effects, "lenses": lenses, "frames": frames}


def combo_active_uids(state: dict) -> list:
    return list(state.get("filters") or [])


def combo_summary_text(cert_dir: str, state: dict) -> str:
    nm = get_name_map(cert_dir)
    uids = state.get("filters") or []
    if not uids:
        return "Chưa chọn filter nào (Ảnh Gốc)"
    return " + ".join(nm.get(u, u) for u in uids)


def handle_capture_request(cert_dir: str, filter_id: str) -> dict:
    """
    Zero-dummy-shot capture router:
      1. `filter_my_combo` -> runs the exact 2 / 3 / 4 filters saved from Floating Button /picker!
      2. `combo_*` (10 hot preset combos) -> 1-tap instant 2/3/4-layer combo right inside Locket!
      3. Any of the 126 normal filters -> runs PURE SINGLE FILTER (zero bleed-over!).
    """
    fid = (filter_id or "").strip()
    st = load_combo_state(cert_dir)

    if fid in ("filter_my_combo", "my_combo"):
        uids = st.get("filters") or []
        return {
            "mode_label": f"MY_COMBO_{len(uids)}x",
            "layers": split_filters_into_layers(uids),
            "hud_lines": [],
            "state": st,
        }

    if fid in PRESET_COMBO_MAP:
        _, _, _, preset_uids, badge = PRESET_COMBO_MAP[fid]
        return {
            "mode_label": f"PRESET_{badge}",
            "layers": split_filters_into_layers(preset_uids),
            "hud_lines": [],
            "state": st,
        }

    return {
        "mode_label": "SINGLE",
        "layers": split_filters_into_layers([fid]),
        "hud_lines": [],
        "state": st,
    }


def _load_raw_icon_image(cert_dir: str, uid: str, src_url: str) -> Image.Image:
    if uid in RAW_ICON_MEM:
        return RAW_ICON_MEM[uid].copy()

    raw_dir = os.path.join(cert_dir, "assets", "raw_icons")
    os.makedirs(raw_dir, exist_ok=True)
    if uid.startswith("frame_"):
        for fp in (
            os.path.join(cert_dir, "assets", "frames", f"{uid}_640.png"),
            os.path.join(cert_dir, "assets", "frames", f"{uid}.png"),
        ):
            if os.path.exists(fp):
                try:
                    im = Image.open(fp).convert("RGBA")
                    RAW_ICON_MEM[uid] = im
                    return im.copy()
                except Exception:
                    pass

    cache_p = os.path.join(raw_dir, f"{uid}.png")
    if os.path.exists(cache_p):
        try:
            im = Image.open(cache_p).convert("RGBA")
            RAW_ICON_MEM[uid] = im
            return im.copy()
        except Exception:
            pass

    if src_url:
        try:
            req = urllib.request.Request(src_url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=6, context=ssl._create_unverified_context()) as r:
                data = r.read()
            im = Image.open(io.BytesIO(data)).convert("RGBA")
            im.save(cache_p, "PNG")
            RAW_ICON_MEM[uid] = im
            return im.copy()
        except Exception:
            pass

    return Image.new("RGBA", (96, 96), (30, 41, 59, 255))


def _load_font(size: int):
    for fp in (
        r"C:\Windows\Fonts\segoeuib.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
        r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arial.ttf",
    ):
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


def render_clean_filter_icon(cert_dir: str, uid: str, state: dict = None) -> bytes:
    if state is None:
        state = load_combo_state(cert_dir)
    cur_cnt = len(state.get("filters") or [])
    ck = (uid, cur_cnt if uid == "filter_my_combo" else 0)
    if ck in RENDERED_ICON_MEM:
        return RENDERED_ICON_MEM[ck]

    W, H = 160, 160
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)

    if uid == "filter_my_combo":
        bg_c = (88, 28, 135, 255) if cur_cnt > 0 else (30, 41, 59, 255)
        rim_c = (250, 204, 21, 255) if cur_cnt > 0 else (148, 163, 184, 255)
        draw.rounded_rectangle((8, 8, W - 9, H - 9), radius=34, fill=bg_c, outline=rim_c, width=7)
        raw_im = _load_raw_icon_image(cert_dir, "filter_my_combo_star", tw("2728")).resize((74, 74), Image.Resampling.LANCZOS)
        canvas.alpha_composite(raw_im, (43, 20))
        f_sm = _load_font(23)
        sub = f"MIX {cur_cnt}x" if cur_cnt > 0 else "TỰ MIX"
        bb = draw.textbbox((0, 0), sub, font=f_sm)
        draw.text(((W - (bb[2] - bb[0])) // 2, 108), sub, fill=(250, 204, 21, 255), font=f_sm)
    elif uid in PRESET_COMBO_MAP:
        _, _, icon_url, _, badge = PRESET_COMBO_MAP[uid]
        rim_col = {"2x": (56, 189, 248, 255), "3x": (236, 72, 153, 255), "4x": (245, 158, 11, 255)}.get(badge, (168, 85, 247, 255))
        draw.rounded_rectangle((8, 8, W - 9, H - 9), radius=34, fill=(30, 27, 62, 255), outline=rim_col, width=5)
        raw_im = _load_raw_icon_image(cert_dir, uid, icon_url).resize((84, 84), Image.Resampling.LANCZOS)
        canvas.alpha_composite(raw_im, (38, 28))
        # Crisp 2x / 3x / 4x pill badge in top-right corner
        draw.rounded_rectangle((100, 12, 148, 44), radius=12, fill=rim_col)
        f_b = _load_font(22)
        bb = draw.textbbox((0, 0), badge, font=f_b)
        draw.text((124 - (bb[2] - bb[0]) // 2, 14), badge, fill=(15, 23, 42, 255), font=f_b)
    else:
        src_url = ""
        for _, _, _, _, _, items in get_base_catalog(cert_dir):
            for i_uid, _, i_url in items:
                if i_uid == uid:
                    src_url = i_url
                    break
        raw_im = _load_raw_icon_image(cert_dir, uid, src_url)
        draw.rounded_rectangle((10, 10, W - 11, H - 11), radius=32, fill=(22, 30, 46, 255), outline=(71, 85, 105, 190), width=3)
        inner_sz = 114 if uid.startswith("frame_") else 92
        raw_im = raw_im.resize((inner_sz, inner_sz), Image.Resampling.LANCZOS)
        canvas.alpha_composite(raw_im, ((W - inner_sz) // 2, (H - inner_sz) // 2))

    buf = io.BytesIO()
    canvas.save(buf, "PNG", optimize=True)
    png_bytes = buf.getvalue()
    RENDERED_ICON_MEM[ck] = png_bytes
    return png_bytes


def sync_combo_rc(cert_dir: str, new_state: dict = None, host_base: str = "https://192.168.1.123.nip.io") -> dict:
    if new_state is not None:
        state = save_combo_state(cert_dir, new_state)
    else:
        state = load_combo_state(cert_dir)

    rc_p = os.path.join(cert_dir, "firebase_remote_config.json")
    rc = json.load(open(rc_p, "r", encoding="utf-8"))
    e = rc.setdefault("entries", {})
    new_ver = str(int(rc.get("templateVersion", "100000620")) + 1)

    cur_flts = state["filters"]
    cur_cnt = len(cur_flts)
    summ = combo_summary_text(cert_dir, state)

    combo_hdr = (
        f"🔥 Combo 1 Chạm • Tự Phối ({cur_cnt}x): {summ[:50]}"
        if cur_cnt > 0
        else "🔥 Combo Phối Sẵn 2-3-4 Lớp & Combo Tự Phối"
    )
    combo_disp = f"✨ Combo Tự Phối ({cur_cnt}x)" if cur_cnt > 0 else "✨ Combo Tự Phối"

    fobjs = []
    fgroups = []
    group_id_lists = []

    def _make_fobj(uid, name, cat_title, gsym, gcols, prod_url=None, ver_tag=None):
        v = ver_tag or new_ver
        icon_u = f"https://firebaseremoteconfig.googleapis.com/assets/ficon/{uid}__CLEAN.png?v={v}"
        return {
            "uid": uid,
            "id": uid,
            "name": name,
            "category": cat_title,
            "prompt": name,
            "style": "cutout",
            "type": "normal",
            "filterType": "normal",
            "overlay": True,
            "imageUrl": icon_u,
            "iconUrl": icon_u,
            "overlayImageUrl": icon_u,
            "overlayImageURL": icon_u,
            "primaryImageUrl": icon_u,
            "primary_image_url": icon_u,
            "tintColor": gcols[0],
            "colors": gcols,
            "captureButtonColors": gcols,
            "icon": {
                "url": icon_u,
                "iconUrl": icon_u,
                "remoteImage": icon_u,
                "sfSymbol": gsym,
                "symbol": gsym,
                "emoji": "",
            },
            "outputUrl": None,
            "productUrl": prod_url,
            "productType": None,
            "product_type": None,
            "aspectRatio": 1.0,
            "aspect_ratio": 1.0,
            "feedbackPromptEnabled": False,
            "feedback_prompt_enabled": False,
            "feedbackPromptPercent": 0,
            "feedback_prompt_percent": 0,
            "feedbackPromptOptions": [],
            "feedback_prompt_options": [],
            "confirmationPromptEnabled": False,
            "confirmation_prompt_enabled": False,
            "fileName": f"{uid}.png",
            "textColor": "#FFFFFF",
            "referenceImages": [],
            "requires_gold": False,
            "requiresGold": False,
            "is_gold": False,
            "isGold": False,
            "unlocked": True,
            "is_unlocked": True,
            "isUnlocked": True,
            "free": True,
            "allowsTryFilter": True,
            "allows_try_filter": True,
            "tryButtonEnabled": True,
            "try_button_enabled": True,
        }

    # Group 1: ✨ Combo Tự Phối + 10 Hot Pre-Mixed 2x/3x/4x Combos!
    c_ids = ["filter_my_combo"]
    fobjs.append(_make_fobj("filter_my_combo", combo_disp, combo_hdr, "sparkles", ["#A855F7", "#F59E0B"], prod_url=f"{host_base}/picker", ver_tag=f"{new_ver}_{cur_cnt}"))
    for c_uid, c_name, _, _, _ in PRESET_COMBOS:
        c_ids.append(c_uid)
        fobjs.append(_make_fobj(c_uid, c_name, combo_hdr, "sparkles", ["#EC4899", "#F59E0B"]))
    group_id_lists.append(c_ids)
    fgroups.append({
        "id": "group_hot_combos",
        "title": {"en": combo_hdr, "vi": combo_hdr},
        "filterIds": c_ids,
        "filter_ids": c_ids,
        "requires_gold": False,
        "requiresGold": False,
        "is_gold": False,
        "isGold": False,
        "unlocked": True,
        "is_unlocked": True,
        "isUnlocked": True,
        "free": True,
    })

    # Groups 2..5: 126 Clean Single Filters
    for gid, gtitle, gsym, gcols, _, items in get_base_catalog(cert_dir):
        g_ids = []
        for uid, base_name, _ in items:
            g_ids.append(uid)
            fobjs.append(_make_fobj(uid, base_name, gtitle, gsym, gcols))
        group_id_lists.append(g_ids)
        fgroups.append({
            "id": gid,
            "title": {"en": gtitle, "vi": gtitle},
            "filterIds": g_ids,
            "filter_ids": g_ids,
            "requires_gold": False,
            "requiresGold": False,
            "is_gold": False,
            "isGold": False,
            "unlocked": True,
            "is_unlocked": True,
            "isUnlocked": True,
            "free": True,
        })

    # Camera Bar quick buttons: [✨ Combo Tự Phối, 🍑❄️ Meitu+Tuyết, ❄️ Tuyết Rơi]
    fpick = ["filter_my_combo", "combo_meitu_snow", "filter_snow_winter"]
    for g in group_id_lists:
        for item_id in g:
            if item_id not in fpick:
                fpick.append(item_id)

    cfc = {
        "allows_custom_filters": True,
        "allowsCustomFilters": True,
        "show_filter_button": True,
        "showFilterButton": True,
        "show_shop_button": True,
        "showShopButton": True,
        "referenceImageAttachmentEnabled": True,
        "reference_image_attachment_enabled": True,
        "sheet_enabled": True,
        "sheetEnabled": True,
        "open_sheet_immediately": False,
        "openSheetImmediately": False,
        "filter_ids": fpick,
        "filterIds": fpick,
        "sheet_filters": fgroups,
        "sheetFilters": fgroups,
        "filter_groups": fgroups,
        "filterGroups": fgroups,
        "picker_filters": fpick,
        "pickerFilters": fpick,
        "remote_filters": fobjs,
        "remoteFilters": fobjs,
    }
    e["camera_filter_config"] = json.dumps(cfc, ensure_ascii=False, separators=(",", ":"))
    e["shop_filter_config"] = json.dumps({
        "filterIds": fpick,
        "filter_ids": fpick,
        "pickerFilters": fpick,
        "picker_filters": fpick,
        "sheetFilters": fgroups,
        "sheet_filters": fgroups,
        "promo": None,
        "packUpsell": None,
        "showFilterButton": True,
        "show_filter_button": True,
        "allowsCustomFilters": True,
        "allows_custom_filters": True,
        "sheetEnabled": True,
        "sheet_enabled": True,
        "openSheetImmediately": False,
        "open_sheet_immediately": False,
        "showShopButton": True,
        "show_shop_button": True,
    }, ensure_ascii=False, separators=(",", ":"))

    rc["entries"] = e
    rc["state"] = "UPDATE"
    rc["templateVersion"] = new_ver
    tmp_p = rc_p + ".tmp"
    with open(tmp_p, "w", encoding="utf-8") as f:
        json.dump(rc, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp_p, rc_p)
    return state


def sync_4slot_rc(cert_dir: str, new_slots: dict = None) -> dict:
    return sync_combo_rc(cert_dir)


def apply_tap_to_4slots(cert_dir: str, tapped_uid: str) -> dict:
    return load_combo_state(cert_dir)


def render_glowing_filter_icon(cert_dir: str, uid: str, is_selected: bool = False) -> bytes:
    return render_clean_filter_icon(cert_dir, uid)


if __name__ == "__main__":
    _self_d = os.path.dirname(os.path.abspath(__file__))
    _res_root = os.path.dirname(_self_d) if os.path.basename(_self_d).lower() == "server" else _self_d
    cdir = os.path.join(_res_root, "locket_certs")
    st = sync_combo_rc(cdir, {"mode": 2, "filters": ["filter_film_meitu", "filter_snow_winter"]})
    print("Synced Hybrid Combo RC ->", st)
