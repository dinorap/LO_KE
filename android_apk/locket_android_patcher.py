#!/usr/bin/env python3
"""
Automated Locket Gold Android APK Patcher & Pure-Python v1/v2 APK Signer.

Fixes Android 14/15 (Realme Neo 7 Turbo, etc.) startup crash ("mở lên tự đóng"):
  1. Disables native C++ time-bomb / anti-tamper loader (Lcom/google/firebase/analytics/connector/ads->void
     in libelamods.so) by NOP-ing its 3 invoke-static/range call sites in classes.dex (LU2/r->onCreate)
     and classes2.dex (LT8/s->onResume, MainActivity->onResume).
  2. Disables third-party popup dialog (Lbin/mt/signature/KillerApplicationmt->ELA) by NOP-ing its
     single invoke-static/range call site at the end of MainActivity->onCreate in classes2.dex,
     without corrupting multi-word instruction boundaries or try/catch tables.
  3. Prevents Android 14/15 ART HiddenApiBypass crash in Lbin/mt/signature/elamods$j-><clinit>
     and Lbin/mt/signature/elamods->killPM (in classes5.dex) by replacing their catch-block
     `throw new ExceptionInInitializerError` / `throw new RuntimeException` with `return-void; nop...`.
  4. Unlocks RevenueCat Locket Gold in classes2.dex (EntitlementInfo->isActive()Z = true,
     getWillRenew()Z = true).
  5. Preserves original assets and zipaligns + signs with APK Signature Scheme v1 & v2 (0x7109871a).
"""

import argparse
import base64
import datetime
import hashlib
import os
import struct
import zipfile
import zlib

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.serialization import pkcs7
from cryptography.x509.oid import NameOID


def read_uleb128(buf: bytes, pos: int):
    result, shift = 0, 0
    while True:
        b = buf[pos]
        pos += 1
        result |= (b & 0x7F) << shift
        if not (b & 0x80):
            return result, pos
        shift += 7


def update_dex_hashes(dex_buf: bytearray) -> bytes:
    """Recalculates DEX SHA-1 signature (12..32) and Adler32 checksum (8..12)."""
    sha1_digest = hashlib.sha1(memoryview(dex_buf)[32:]).digest()
    dex_buf[12:32] = sha1_digest
    adler = zlib.adler32(memoryview(dex_buf)[12:]) & 0xFFFFFFFF
    struct.pack_into("<I", dex_buf, 8, adler)
    return bytes(dex_buf)


def find_dex_method_code_offsets(dex: bytes, target_class: str) -> dict:
    """Returns {method_name: (code_off, insns_size_words)} for a class in a DEX file."""
    string_ids_size, string_ids_off = struct.unpack_from("<II", dex, 56)
    type_ids_size, type_ids_off = struct.unpack_from("<II", dex, 64)
    method_ids_size, method_ids_off = struct.unpack_from("<II", dex, 88)
    class_defs_size, class_defs_off = struct.unpack_from("<II", dex, 96)

    def get_str(idx):
        s_off = struct.unpack_from("<I", dex, string_ids_off + idx * 4)[0]
        _, p = read_uleb128(dex, s_off)
        return dex[p : dex.find(b"\x00", p)].decode("utf-8", "ignore")

    def get_type(t_idx):
        return get_str(struct.unpack_from("<I", dex, type_ids_off + t_idx * 4)[0])

    def get_method_name(m_idx):
        _, _, n_idx = struct.unpack_from("<HHI", dex, method_ids_off + m_idx * 8)
        return get_str(n_idx)

    out = {}
    for i in range(class_defs_size):
        off = class_defs_off + i * 32
        c_idx, _, _, _, _, _, data_off, _ = struct.unpack_from("<IIIIIIII", dex, off)
        if get_type(c_idx) != target_class or not data_off:
            continue
        p = data_off
        sf_sz, p = read_uleb128(dex, p)
        if_sz, p = read_uleb128(dex, p)
        dm_sz, p = read_uleb128(dex, p)
        vm_sz, p = read_uleb128(dex, p)
        for _ in range(sf_sz + if_sz):
            _, p = read_uleb128(dex, p)
            _, p = read_uleb128(dex, p)
        for cnt in (dm_sz, vm_sz):
            m_idx = 0
            for _ in range(cnt):
                d_idx, p = read_uleb128(dex, p)
                m_idx += d_idx
                _, p = read_uleb128(dex, p)
                code_off, p = read_uleb128(dex, p)
                if code_off:
                    insns_sz = struct.unpack_from("<I", dex, code_off + 12)[0]
                    out[get_method_name(m_idx)] = (code_off, insns_sz)
    return out


def patch_classes1_dex(raw_dex: bytes) -> bytes:
    """
    Patches classes.dex:
      - NOPs out the 3-word call `invoke-static/range {v1..v1}, Lcom/google/firebase/analytics/connector/ads;->void`
        at the start of LU2/r;->onCreate so libelamods.so time-bomb / killswitch is never invoked.
    """
    dex = bytearray(raw_dex)
    patched = []
    m_u2 = find_dex_method_code_offsets(dex, "LU2/r;")
    if "onCreate" in m_u2:
        code_off, _ = m_u2["onCreate"]
        insns_off = code_off + 16
        if dex[insns_off : insns_off + 6] == b"\x77\x01\x8a\xa8\x01\x00":
            dex[insns_off : insns_off + 6] = b"\x00\x00\x00\x00\x00\x00"
            patched.append("LU2/r->onCreate(nop ads->void)")
    print(f"[+] Patched classes.dex: {', '.join(patched)}")
    return update_dex_hashes(dex)


def patch_classes2_dex(raw_dex: bytes) -> bytes:
    """
    Patches classes2.dex:
      1. Forces RevenueCat EntitlementInfo.isActive()Z and getWillRenew()Z to return true (1).
      2. NOPs out `invoke-static/range {v2..v2}, KillerApplicationmt->ELA` at end of MainActivity->onCreate.
      3. NOPs out `invoke-static/range {v2..v2}, ads->void` at start of MainActivity->onResume and LT8/s->onResume.
    """
    dex = bytearray(raw_dex)
    patched = []

    methods = find_dex_method_code_offsets(dex, "Lcom/revenuecat/purchases/EntitlementInfo;")
    for mname in ("isActive", "getWillRenew"):
        if mname in methods:
            code_off, words = methods[mname]
            if words == 3:
                insns_off = code_off + 16
                dex[insns_off : insns_off + 6] = b"\x12\x10\x0f\x00\x00\x00"
                patched.append(f"EntitlementInfo->{mname}()Z=true")

    m_act = find_dex_method_code_offsets(dex, "Lcom/locket/Locket/MainActivity;")
    if "onCreate" in m_act:
        code_off, words = m_act["onCreate"]
        end_off = code_off + 16 + words * 2
        if dex[end_off - 8 : end_off] == b"\x77\x01\xad\x5b\x02\x00\x0e\x00":
            dex[end_off - 8 : end_off - 2] = b"\x00\x00\x00\x00\x00\x00"
            patched.append("MainActivity->onCreate(nop KillerApplicationmt->ELA)")
    if "onResume" in m_act:
        code_off, _ = m_act["onResume"]
        insns_off = code_off + 16
        if dex[insns_off : insns_off + 6] == b"\x77\x01\x41\xb6\x02\x00":
            dex[insns_off : insns_off + 6] = b"\x00\x00\x00\x00\x00\x00"
            patched.append("MainActivity->onResume(nop ads->void)")

    m_t8 = find_dex_method_code_offsets(dex, "LT8/s;")
    if "onResume" in m_t8:
        code_off, _ = m_t8["onResume"]
        insns_off = code_off + 16
        if dex[insns_off : insns_off + 6] == b"\x77\x01\x41\xb6\x01\x00":
            dex[insns_off : insns_off + 6] = b"\x00\x00\x00\x00\x00\x00"
            patched.append("LT8/s->onResume(nop ads->void)")

    print(f"[+] Patched classes2.dex: {', '.join(patched)}")
    return update_dex_hashes(dex)


def patch_classes5_dex(raw_dex: bytes) -> bytes:
    """
    Patches classes5.dex so Android 14/15 (Realme Neo 7 Turbo, SDK 34/35) never crashes
    in Lbin/mt/signature/elamods$j-><clinit> (HiddenApiBypass) or Lbin/mt/signature/elamods->killPM:
      - Replaces the 6-word `throw new ExceptionInInitializerError(v0)` at the end of elamods$j-><clinit>
        with `return-void; nop x 5`.
      - Replaces the 6-word `throw new RuntimeException(v3)` at the end of elamods->killPM
        with `return-void; nop x 5`.
    """
    dex = bytearray(raw_dex)
    patched = []

    mj = find_dex_method_code_offsets(dex, "Lbin/mt/signature/elamods$j;")
    if "<clinit>" in mj:
        code_off, words = mj["<clinit>"]
        end_off = code_off + 16 + words * 2
        if dex[end_off - 12 : end_off] == b"\x22\x01\x0b\x03\x70\x20\x68\x07\x01\x00\x27\x01":
            dex[end_off - 12 : end_off] = b"\x0e\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00"
            patched.append("elamods$j-><clinit>(swallow Android 15 HiddenApiBypass error)")

    me = find_dex_method_code_offsets(dex, "Lbin/mt/signature/elamods;")
    if "killPM" in me:
        code_off, words = me["killPM"]
        end_off = code_off + 16 + words * 2
        if dex[end_off - 12 : end_off] == b"\x22\x04\x23\x03\x70\x20\xb7\x07\x34\x00\x27\x04":
            dex[end_off - 12 : end_off] = b"\x0e\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00"
            patched.append("elamods->killPM(swallow Android 15 reflection error)")

    print(f"[+] Patched classes5.dex: {', '.join(patched)}")
    return update_dex_hashes(dex)


def patch_hermes_bundle(raw_bundle: bytes) -> bytes:
    """
    Patches assets/index.android.bundle (Hermes v96 bytecode):
      1. fn#33733 `doesUserHaveGoldBadge` (offset 7059208, 16 bytes):
         Replaces `StrictEq r0, r0, r1` (`badge === 'locket_gold'`) with `LoadConstTrue r0; Ret r0`
         so `AvatarV2` (`renderAvatarBadge`) renders the Gold Heart Avatar Badge (`ic_gold_heart`)
         and `useCustomization` initializes `goldBadgeEnabled = true`.
      2. fn#45623 `onToggleGoldBadge` async generator (offset 8280553, 252 bytes):
         Replaces the post-yield error revert (`setGoldBadgeEnabled(oldValue)`) at +102 and +178
         with `CompleteGenerator; LoadConstUndefined r0; Ret r0` (`88 76 00 5c 00`) so toggling the
         Gold Badge switch in AccountManagementSheet succeeds locally without reverting on server 400.
    """
    b = bytearray(raw_bundle)
    patched = []

    off_33733 = 7059208
    orig_33733 = bytes.fromhex("2900002e0100026c00010f0000015c00")
    new_33733 = bytes.fromhex("78005c00000000000000000000000000")
    if b[off_33733 : off_33733 + 16] in (orig_33733, new_33733):
        b[off_33733 : off_33733 + 16] = new_33733
        patched.append("fn#33733:doesUserHaveGoldBadge()=true")

    off_45623 = 8280553
    if b[off_45623 : off_45623 + 4] == bytes.fromhex("866c0201"):
        b[off_45623 + 102 : off_45623 + 107] = bytes.fromhex("8876005c00")
        b[off_45623 + 178 : off_45623 + 183] = bytes.fromhex("8876005c00")
        patched.append("fn#45623:onToggleGoldBadge(no-revert)")

    print(f"[+] Patched assets/index.android.bundle: {', '.join(patched)}")
    return bytes(b)


def patch_hermes_bundle(raw_bundle: bytes) -> bytes:
    """
    Patches assets/index.android.bundle (Hermes v96 bytecode):
      1. fn#33733 `doesUserHaveGoldBadge` (offset 7059208, 16 bytes):
         Replaces `StrictEq r0, r0, r1` (`badge === 'locket_gold'`) with `LoadConstTrue r0; Ret r0`
         so `AvatarV2` (`renderAvatarBadge`) renders the Gold Heart Avatar Badge (`ic_gold_heart`)
         and `useCustomization` initializes `goldBadgeEnabled = true`.
      2. fn#45623 `onToggleGoldBadge` async generator (offset 8280553, 252 bytes):
         Replaces the post-yield error revert (`setGoldBadgeEnabled(oldValue)`) at +102 and +178
         with `CompleteGenerator; LoadConstUndefined r0; Ret r0` (`88 76 00 5c 00`) so toggling the
         Gold Badge switch in AccountManagementSheet succeeds locally without reverting on server 400.
    """
    b = bytearray(raw_bundle)
    patched = []

    off_33733 = 7059208
    orig_33733 = bytes.fromhex("2900002e0100026c00010f0000015c00")
    new_33733 = bytes.fromhex("78005c00000000000000000000000000")
    if b[off_33733 : off_33733 + 16] in (orig_33733, new_33733):
        b[off_33733 : off_33733 + 16] = new_33733
        patched.append("fn#33733:doesUserHaveGoldBadge()=true")

    off_45623 = 8280553
    if b[off_45623 : off_45623 + 4] == bytes.fromhex("866c0201"):
        b[off_45623 + 102 : off_45623 + 107] = bytes.fromhex("8876005c00")
        b[off_45623 + 178 : off_45623 + 183] = bytes.fromhex("8876005c00")
        patched.append("fn#45623:onToggleGoldBadge(no-revert)")

    print(f"[+] Patched assets/index.android.bundle: {', '.join(patched)}")
    return bytes(b)


def patch_hermes_bundle(raw_bundle: bytes) -> bytes:
    """
    Patches assets/index.android.bundle (Hermes v96 bytecode):
      1. fn#33733 `doesUserHaveGoldBadge` (offset 7059208, 16 bytes):
         Replaces `StrictEq r0, r0, r1` (`badge === 'locket_gold'`) with `LoadConstTrue r0; Ret r0`
         so `AvatarV2` (`renderAvatarBadge`) renders the Gold Heart Avatar Badge (`ic_gold_heart`)
         and `useCustomization` initializes `goldBadgeEnabled = true`.
      2. fn#45623 `onToggleGoldBadge` async generator (offset 8280553, 252 bytes):
         Replaces the post-yield error revert (`setGoldBadgeEnabled(oldValue)`) at +102 and +178
         with `CompleteGenerator; LoadConstUndefined r0; Ret r0` (`88 76 00 5c 00`) so toggling the
         Gold Badge switch in AccountManagementSheet succeeds locally without reverting on server 400.
    """
    b = bytearray(raw_bundle)
    patched = []

    off_33733 = 7059208
    orig_33733 = bytes.fromhex("2900002e0100026c00010f0000015c00")
    new_33733 = bytes.fromhex("78005c00000000000000000000000000")
    if b[off_33733 : off_33733 + 16] in (orig_33733, new_33733):
        b[off_33733 : off_33733 + 16] = new_33733
        patched.append("fn#33733:doesUserHaveGoldBadge()=true")

    off_45623 = 8280553
    if b[off_45623 : off_45623 + 4] == bytes.fromhex("866c0201"):
        b[off_45623 + 102 : off_45623 + 107] = bytes.fromhex("8876005c00")
        b[off_45623 + 178 : off_45623 + 183] = bytes.fromhex("8876005c00")
        patched.append("fn#45623:onToggleGoldBadge(no-revert)")

    print(f"[+] Patched assets/index.android.bundle: {', '.join(patched)}")
    return bytes(b)


def patch_spotify_classes9_dex(raw_dex: bytes) -> bytes:
    """
    Patches Spotify classes9.dex:
      1. ProductStateProto->C(): calls ProductStateProto.B(this) to ensure values_ (Lp/i9z;)
         is a mutable Map instance before passing it to UnlockPremiumPatch.overrideAttributes(Map).
      2. UnlockPremiumPatch->overrideAttributes(Map): when an attribute is missing from the server
         map (attributes.get(key) == null), instead of calling Logger.printException("Attribute ...
         expected but not found"), creates a new AccountAttribute, puts (key, attr) into the map,
         and sets both attr.value_ and attr.valueCase_ (2 for Boolean, 4 for String).
    """
    dex = bytearray(raw_dex)
    patched = []

    # 1. Make AccountAttribute->valueCase_ (field 0x3a0) and AccountAttribute-><init> (meth 0x10f3) PUBLIC
    #    so UnlockPremiumPatch (in package app.revanced.extension.spotify.misc) never throws IllegalAccessError!
    if dex[1561748:1561752] in (b"\x07\x02\x01\x01", b"\x07\x01\x01\x01"):
        dex[1561749] = 0x01  # ACC_PUBLIC on valueCase_
        patched.append("AccountAttribute->valueCase_(ACC_PUBLIC)")
    if dex[1561760:1561764] in (b"\x01\x82\x80\x04", b"\x01\x81\x80\x04"):
        dex[1561761] = 0x81  # ACC_PUBLIC | ACC_CONSTRUCTOR on <init>
        patched.append("AccountAttribute-><init>(ACC_PUBLIC)")

    ms_ps = find_dex_method_code_offsets(dex, "Lcom/spotify/remoteconfig/internal/ProductStateProto;")
    if "C" in ms_ps:
        code_off, words = ms_ps["C"]
        insns_off = code_off + 16
        orig_c = bytes.fromhex("5410a5037110260200007110f61400000c001100")
        new_c = bytes.fromhex("7110041101000c00711026020000110000000000")
        if words == 10 and dex[insns_off : insns_off + 20] in (orig_c, new_c):
            dex[insns_off : insns_off + 20] = new_c
            patched.append("ProductStateProto->C(ensure mutable values_ map)")

    ms_up = find_dex_method_code_offsets(dex, "Lapp/revanced/extension/spotify/misc/UnlockPremiumPatch;")
    if "overrideAttributes" in ms_up:
        code_off, words = ms_up["overrideAttributes"]
        insns_off = code_off + 16
        if words == 74:
            new_ov = bytes.fromhex(
                # w=0..11: if (v6.size() < 16) { v6.clear(); return; }
                "7210461506000a00130110003510060072103c1506000e00"
                # w=12..40: loop PREMIUM_OVERRIDES & Map.get(v3=v1.key); if (v2 != null) goto w=52; goto w=43
                "620033007210241500000c0072100a1500000a013801330072100b1500000c01"
                "1f01e300541330007220401536000c021f021a0339020e002803"
                # w=41..42: catch handler trampoline (must stay at w=41 = 0x29)
                "0d062817"
                # w=43..51: when v2 == null, v2 = new AccountAttribute(); v6.put(v3, v2); nop
                "22021a037010f31002007230441536020000"
                # w=52..64: set v2.value_ and v2.valueCase_ (2=Boolean, 4=String), goto w=18
                "541331005b23a10320342b0412253904030012455925a00328d2"
                # w=65..73: catch handler & return-void (at w=73)
                "2200da007010f90100007120420160000e00"
            )
            assert len(new_ov) == 74 * 2, f"Bad overrideAttributes length: {len(new_ov)}"
            dex[insns_off : insns_off + 74 * 2] = new_ov
            patched.append("UnlockPremiumPatch->overrideAttributes(guard size<16 & insert missing AccountAttributes)")

    # Ensure ApplicationScopeConfiguration keeps iOS clientId & UA and Lp/za3; launches SpoofClientPatch listener(4345)
    ms_asc = find_dex_method_code_offsets(dex, "Lcom/spotify/connectivity/ApplicationScopeConfiguration;")
    if "setClientId" in ms_asc:
        code_off, words = ms_asc["setClientId"]
        insns_off = code_off + 16
        ios_sci = bytes.fromhex("1a01d0015b013a030e00")
        if words == 5:
            dex[insns_off : insns_off + 10] = ios_sci
    if "setDefaultHTTPUserAgent" in ms_asc:
        code_off, words = ms_asc["setDefaultHTTPUserAgent"]
        insns_off = code_off + 16
        ios_sua = bytes.fromhex("1a01f41c5b013e030e00")
        if words == 5:
            dex[insns_off : insns_off + 10] = ios_sua
    if "setEncryptedPersistedClientToken" in ms_asc:
        code_off, words = ms_asc["setEncryptedPersistedClientToken"]
        insns_off = code_off + 16
        orig_sep = bytes.fromhex("5b0145030e00")
        if words == 3:
            dex[insns_off : insns_off + 6] = orig_sep

    ms_za3 = find_dex_method_code_offsets(dex, "Lp/za3;")
    if "invokeSuspend" in ms_za3:
        code_off, words = ms_za3["invokeSuspend"]
        insns_off = code_off + 16
        orig_za3 = bytes.fromhex("1300f91071102f020000")
        dex[insns_off : insns_off + 10] = orig_za3

    print(f"[+] Patched Spotify classes9.dex: {', '.join(patched)}")
    return update_dex_hashes(dex)


_DALVIK_WIDTHS = [1] * 256
for _op in (
    [
        0x02, 0x05, 0x08, 0x13, 0x15, 0x16, 0x19, 0x1A, 0x1C, 0x1F,
        0x20, 0x22, 0x23, 0x29, 0x2D, 0x2E, 0x2F, 0x30, 0x31, 0x32,
        0x33, 0x34, 0x35, 0x36, 0x37, 0x38, 0x39, 0x3A, 0x3B, 0x3C, 0x3D,
    ]
    + list(range(0x44, 0x6E))
    + list(range(0x90, 0xB0))
    + list(range(0xD0, 0xE0))
):
    _DALVIK_WIDTHS[_op] = 2
for _op in (
    [0x03, 0x06, 0x09, 0x14, 0x17, 0x1B, 0x24, 0x25, 0x26, 0x2A, 0x2B, 0x2C]
    + list(range(0x6E, 0x73))
    + list(range(0x74, 0x79))
):
    _DALVIK_WIDTHS[_op] = 3
for _op in [0xFA, 0xFB]:
    _DALVIK_WIDTHS[_op] = 4
_DALVIK_WIDTHS[0x18] = 5


def patch_spotify_client_id_dex(raw_dex: bytes, dname: str) -> bytes:
    """
    Replaces Android clientId '9a8d2f0ce77a4e248bb71fefcb557637' with iOS clientId
    '58bd3c95768941ea9eb4350aaa033eb3' in classes4/5/7/8.dex while preserving strict
    lexicographical order of string_ids for ART DexFileVerifier.
    """
    old_b = b"9a8d2f0ce77a4e248bb71fefcb557637"
    new_b = b"58bd3c95768941ea9eb4350aaa033eb3"
    if old_b not in raw_dex:
        return raw_dex

    dex = bytearray(raw_dex)
    string_ids_size, string_ids_off = struct.unpack_from("<II", dex, 0x38)
    class_defs_size, class_defs_off = struct.unpack_from("<II", dex, 0x60)

    def get_raw_str(idx: int) -> bytes:
        off = struct.unpack_from("<I", dex, string_ids_off + idx * 4)[0]
        _, pos = read_uleb128(dex, off)
        end = dex.find(b"\x00", pos)
        return bytes(dex[pos:end])

    old_idx = None
    new_idx = None
    for i in range(string_ids_size):
        s = get_raw_str(i)
        if new_idx is None and not s.startswith(b"\xc0") and s > new_b:
            new_idx = i
        if s == old_b:
            old_idx = i
            break

    if old_idx is None or new_idx is None or new_idx >= old_idx:
        return raw_dex

    # 1. Overwrite the 32-byte string content in string_data_item
    target_data_off = struct.unpack_from("<I", dex, string_ids_off + old_idx * 4)[0]
    _, str_pos = read_uleb128(dex, target_data_off)
    assert dex[str_pos : str_pos + 32] == old_b
    dex[str_pos : str_pos + 32] = new_b

    # 2. Shift string_ids[new_idx .. old_idx-1] up by 1 and place target_data_off at new_idx
    shifted = [struct.unpack_from("<I", dex, string_ids_off + k * 4)[0] for k in range(new_idx, old_idx)]
    struct.pack_into("<I", dex, string_ids_off + new_idx * 4, target_data_off)
    for idx_off, val in enumerate(shifted, start=new_idx + 1):
        struct.pack_into("<I", dex, string_ids_off + idx_off * 4, val)

    # 3. Update const-string / const-string/jumbo instructions in [new_idx .. old_idx]
    rewritten = 0
    for i in range(class_defs_size):
        _, _, _, _, _, _, class_data_off, _ = struct.unpack_from("<IIIIIIII", dex, class_defs_off + i * 32)
        if class_data_off == 0:
            continue
        pos = class_data_off
        sf_sz, pos = read_uleb128(dex, pos)
        if_sz, pos = read_uleb128(dex, pos)
        dm_sz, pos = read_uleb128(dex, pos)
        vm_sz, pos = read_uleb128(dex, pos)
        for _ in range(sf_sz + if_sz):
            _, pos = read_uleb128(dex, pos)
            _, pos = read_uleb128(dex, pos)
        for count in (dm_sz, vm_sz):
            m_idx = 0
            for _ in range(count):
                diff, pos = read_uleb128(dex, pos)
                _, pos = read_uleb128(dex, pos)
                code_off, pos = read_uleb128(dex, pos)
                m_idx += diff
                if code_off == 0:
                    continue
                insns_sz = struct.unpack_from("<I", dex, code_off + 12)[0]
                base = code_off + 16
                w = 0
                while w < insns_sz:
                    word0 = struct.unpack_from("<H", dex, base + w * 2)[0]
                    if word0 == 0x0100:
                        sz = struct.unpack_from("<H", dex, base + (w + 1) * 2)[0]
                        w += 4 + sz * 2
                        continue
                    elif word0 == 0x0200:
                        sz = struct.unpack_from("<H", dex, base + (w + 1) * 2)[0]
                        w += 2 + sz * 4
                        continue
                    elif word0 == 0x0300:
                        ew = struct.unpack_from("<H", dex, base + (w + 1) * 2)[0]
                        sz = struct.unpack_from("<I", dex, base + (w + 2) * 2)[0]
                        w += 4 + (sz * ew + 1) // 2
                        continue
                    op = word0 & 0xFF
                    width = _DALVIK_WIDTHS[op]
                    if op == 0x1A:
                        sid = struct.unpack_from("<H", dex, base + w * 2 + 2)[0]
                        if sid == old_idx:
                            struct.pack_into("<H", dex, base + w * 2 + 2, new_idx)
                            rewritten += 1
                        elif new_idx <= sid < old_idx:
                            struct.pack_into("<H", dex, base + w * 2 + 2, sid + 1)
                            rewritten += 1
                    elif op == 0x1B:
                        sid = struct.unpack_from("<I", dex, base + w * 2 + 2)[0]
                        if sid == old_idx:
                            struct.pack_into("<I", dex, base + w * 2 + 2, new_idx)
                            rewritten += 1
                        elif new_idx <= sid < old_idx:
                            struct.pack_into("<I", dex, base + w * 2 + 2, sid + 1)
                            rewritten += 1
                    w += width

    print(f"[+] Patched Spotify {dname}: clientId {old_idx}->sorted {new_idx} ({rewritten} refs updated)")
    return update_dex_hashes(dex)


def patch_spotify_classes1_dex(raw_dex: bytes) -> bytes:
    """
    Patches Spotify classes.dex:
      - Replaces unused string_ids[50172] ('i9031') in-place with 'iOS' (preserving lexicographical
        sort order between 'i7' and 'iTunSMPB').
      - Patches Lp/v7a;->a (w=44) to send 'App-Platform: iOS' instead of 'App-Platform: Android'.
    """
    dex = bytearray(raw_dex)
    patched = []
    _, string_ids_off = struct.unpack_from("<II", dex, 0x38)
    s_off = struct.unpack_from("<I", dex, string_ids_off + 50172 * 4)[0]
    if dex[s_off : s_off + 7] in (b"\x05i9031\x00", b"\x03iOS\x00\x31\x00"):
        dex[s_off : s_off + 5] = b"\x03iOS\x00"
        patched.append("string_ids[50172]='iOS'")

    ms_v7a = find_dex_method_code_offsets(dex, "Lp/v7a;")
    if "a" in ms_v7a:
        co, words = ms_v7a["a"]
        off_44 = co + 16 + 44 * 2
        if words == 58 and dex[off_44 : off_44 + 4] in (b"\x1a\x00\x5e\x0f", b"\x1a\x00\xfc\xc3"):
            dex[off_44 : off_44 + 4] = b"\x1a\x00\xfc\xc3"
            patched.append("Lp/v7a;->a(App-Platform='iOS')")

    print(f"[+] Patched Spotify classes.dex: {', '.join(patched)}")
    return update_dex_hashes(dex)


def patch_spotify_classes8_ios_headers(raw_dex: bytes) -> bytes:
    """
    Patches Spotify classes8.dex (after clientId patch):
      - Replaces string_ids[40578] (0x9e82, 'SpotifyAlarmLauncherService...') in-place with
        'Spotify/9.0.58 iOS/17.7.2 (iPhone16,1)' and makes Lp/kfg;->b (w=675) return it as User-Agent.
      - Replaces '9.0.70.254' in-place with '9.0.58' and makes Lp/cj20;->c() return '9.0.58'
        as Spotify-App-Version.
    """
    dex = bytearray(raw_dex)
    patched = []
    string_ids_size, string_ids_off = struct.unpack_from("<II", dex, 0x38)

    # 1. User-Agent at string_ids[40578] (0x9e82)
    ua_off = struct.unpack_from("<I", dex, string_ids_off + 40578 * 4)[0]
    ua_str = b"Spotify/9.0.58 iOS/17.7.2 (iPhone16,1)"
    dex[ua_off : ua_off + 1 + len(ua_str) + 1] = bytes([len(ua_str)]) + ua_str + b"\x00"
    ms_kfg = find_dex_method_code_offsets(dex, "Lp/kfg;")
    if "b" in ms_kfg:
        co, words = ms_kfg["b"]
        off_675 = co + 16 + 675 * 2
        dex[off_675 : off_675 + 6] = b"\x1a\x01\x82\x9e\x11\x01"
        patched.append("Lp/kfg;->b(User-Agent='Spotify/9.0.58 iOS/17.7.2 (iPhone16,1)')")

    # 2. Spotify-App-Version ('9.0.58')
    ver_sid = None
    for i in range(3535, 3545):
        o = struct.unpack_from("<I", dex, string_ids_off + i * 4)[0]
        if dex[o : o + 12] in (b"\x0a9.0.70.254\x00", b"\x069.0.58\x00.254"):
            dex[o : o + 8] = b"\x069.0.58\x00"
            ver_sid = i
            break
    ms_cj = find_dex_method_code_offsets(dex, "Lp/cj20;")
    if ver_sid is not None and "c" in ms_cj:
        co, words = ms_cj["c"]
        ins_off = co + 16
        dex[ins_off : ins_off + 6] = b"\x1a\x00" + struct.pack("<H", ver_sid) + b"\x11\x00"
        patched.append(f"Lp/cj20;->c(Spotify-App-Version='9.0.58' sid=0x{ver_sid:04x})")

    print(f"[+] Patched Spotify classes8.dex iOS headers: {', '.join(patched)}")
    return update_dex_hashes(dex)


def patch_spotify_classes2_dex(raw_dex: bytes) -> bytes:
    """
    Patches Spotify classes2.dex:
      1. Lp/hc6;->call (w=183..188): requires cached ProductStateProto file length >= 512 bytes
         (instead of != 0) so any truncated 12-attribute cache file from V2/V4 is treated as a
         cache miss (Lp/tb90) and triggers a fresh /bootstrap/v1/bootstrap fetch.
      2. Lp/agx;->v: overrides core Premium attributes (type=premium, on-demand=1, streaming-rules="",
         ads=0, shuffle=0) on the direct /bootstrap/v1/bootstrap migration map.
    """
    dex = bytearray(raw_dex)
    patched = []

    ms_hc6 = find_dex_method_code_offsets(dex, "Lp/hc6;")
    if "call" in ms_hc6:
        co, words = ms_hc6["call"]
        off_183 = co + 16 + 183 * 2
        orig_len_chk = bytes.fromhex("160700003100050739000300")
        new_len_chk = bytes.fromhex("16070002310005073b000300")
        if dex[off_183 : off_183 + 12] in (orig_len_chk, new_len_chk):
            dex[off_183 : off_183 + 12] = new_len_chk
            patched.append("Lp/hc6;->call(require cached ProductStateProto >= 512 bytes)")

    ms_agx = find_dex_method_code_offsets(dex, "Lp/agx;")
    if "v" in ms_agx:
        co, words = ms_agx["v"]
        if words == 192:
            base = co + 16
            # w=79..80: if-eqz v1, +0x2c (jump to w=123 on loop end)
            dex[base + 79 * 2 : base + 81 * 2] = bytes.fromhex("38012c00")
            # w=114..115: if-eq v3, v4, -39 (jump to w=75)
            dex[base + 114 * 2 : base + 116 * 2] = bytes.fromhex("3243d9ff")
            # w=122..145 (24 words): goto w=146 (at w=122); then at w=123..145 put type/on-demand/streaming-rules & goto w=179
            dex[base + 122 * 2 : base + 146 * 2] = bytes.fromhex(
                "2818"
                "1a00b1d21a0151c7723094540601"
                "1a000bc41a01970c723094540601"
                "1a000ad11a010000723094540601"
                "28230000"
            )
            # w=179..191 (13 words): put ads=0, shuffle=0, return-object v6
            dex[base + 179 * 2 : base + 192 * 2] = bytes.fromhex(
                "1a018c0c"
                "1a004fa8723094540601"
                "1a00edce723094540601"
                "1106"
            )
            patched.append("Lp/agx;->v(override bootstrap AccountAttributes map)")

    print(f"[+] Patched Spotify classes2.dex: {', '.join(patched)}")
    return update_dex_hashes(dex)


def patch_spotify_classes11_dex(raw_dex: bytes) -> bytes:
    """
    Patches Spotify classes11.dex:
      - Forces Lapp/revanced/extension/shared/Logger;->shouldShowErrorToast()Z to return false (0)
        so no ReVanced error toast ever pops up on screen.
    """
    dex = bytearray(raw_dex)
    patched = []
    ms_log = find_dex_method_code_offsets(dex, "Lapp/revanced/extension/shared/Logger;")
    if "shouldShowErrorToast" in ms_log:
        code_off, words = ms_log["shouldShowErrorToast"]
        insns_off = code_off + 16
        if words == 20:
            dex[insns_off : insns_off + 40] = b"\x12\x00\x0f\x00" + (b"\x00\x00" * 18)
            patched.append("Logger->shouldShowErrorToast()Z=false")
    print(f"[+] Patched Spotify classes11.dex: {', '.join(patched)}")
    return update_dex_hashes(dex)


def patch_and_sign_spotify_apk(apk_in: str, apk_out: str, cert_dir: str):
    priv_key, cert = load_or_create_signing_identity(cert_dir)
    os.makedirs(os.path.dirname(os.path.abspath(apk_out)), exist_ok=True)
    tmp_zip = apk_out + ".unsigned.tmp"

    file_hashes = []
    with zipfile.ZipFile(apk_in, "r") as zin, zipfile.ZipFile(tmp_zip, "w") as zout:
        for info in zin.infolist():
            fname = info.filename
            if fname.startswith("META-INF/") and (
                fname.upper().endswith((".SF", ".RSA", ".DSA", ".EC"))
                or fname.upper() == "META-INF/MANIFEST.MF"
            ):
                continue

            raw = zin.read(fname)
            if fname == "classes.dex":
                raw = patch_spotify_classes1_dex(raw)
            elif fname == "classes2.dex":
                raw = patch_spotify_classes2_dex(raw)
            elif fname == "classes4.dex":
                d4 = bytearray(patch_spotify_client_id_dex(raw, fname))
                if d4[9164174:9164178] in (b"\x01\x02\x01\x02", b"\x01\x01\x01\x02"):
                    d4[9164175] = 0x01  # ACC_PUBLIC on Section->sectionTypeCase_
                    print("[+] Patched Spotify classes4.dex: Section->sectionTypeCase_(ACC_PUBLIC)")
                raw = update_dex_hashes(d4)
            elif fname == "classes5.dex":
                raw = patch_spotify_client_id_dex(raw, fname)
            elif fname == "classes7.dex":
                d7 = bytearray(patch_spotify_client_id_dex(raw, fname))
                if d7[9830860:9830864] in (b"\x01\x02\x01\x02", b"\x01\x01\x01\x02"):
                    d7[9830861] = 0x01  # ACC_PUBLIC on Section->featureTypeCase_
                    print("[+] Patched Spotify classes7.dex: Section->featureTypeCase_(ACC_PUBLIC)")
                raw = update_dex_hashes(d7)
            elif fname == "classes8.dex":
                raw = patch_spotify_client_id_dex(raw, fname)
                raw = patch_spotify_classes8_ios_headers(raw)
            elif fname == "classes9.dex":
                raw = patch_spotify_classes9_dex(raw)
            elif fname == "classes11.dex":
                raw = patch_spotify_classes11_dex(raw)
            elif fname == "lib/arm64-v8a/liborbit-jni-spotify.so":
                so_ba = bytearray(raw)
                spoof_url = b"http://127.0.0.1:4345/v1/clienttoken\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00"
                real_url = b"https://clienttoken.spotify.com/v1/clienttoken\x00"
                if real_url in so_ba:
                    idx_u = so_ba.find(real_url)
                    so_ba[idx_u : idx_u + 47] = spoof_url
                r_off, r_info, r_add = struct.unpack_from("<QQQ", so_ba, 0x191710)
                if r_off == 0x01259E40 and r_add in (0x00EFAF00, 0x00EFAEF0):
                    struct.pack_into("<Q", so_ba, 0x191720, 0x00EFAEF0)
                    print("[+] Patched liborbit-jni-spotify.so WebgateUserAgentPlatform.android() -> ios() (0xefaef0)")
                raw = bytes(so_ba)

            new_info = zipfile.ZipInfo(filename=fname, date_time=info.date_time)
            new_info.compress_type = info.compress_type
            new_info.external_attr = info.external_attr
            new_info.create_system = info.create_system
            new_info.flag_bits = info.flag_bits & ~0x08

            if new_info.compress_type == zipfile.ZIP_STORED:
                align = 4096 if fname.endswith(".so") else 4
                cur_off = zout.fp.tell()
                hdr_len = 30 + len(fname.encode("utf-8"))
                pad = (align - ((cur_off + hdr_len) % align)) % align
                new_info.extra = b"\x00" * pad
            else:
                new_info.extra = b""

            zout.writestr(new_info, raw, compress_type=new_info.compress_type)
            sha256_b64 = base64.b64encode(hashlib.sha256(raw).digest()).decode("ascii")
            file_hashes.append((fname, sha256_b64))

        mf_bytes, sf_bytes, rsa_bytes = build_v1_signature_files(file_hashes, priv_key, cert)
        for sname, sbytes in (
            ("META-INF/MANIFEST.MF", mf_bytes),
            ("META-INF/ANDROID.SF", sf_bytes),
            ("META-INF/ANDROID.RSA", rsa_bytes),
        ):
            zi = zipfile.ZipInfo(filename=sname, date_time=(2026, 1, 1, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = 0o644 << 16
            zout.writestr(zi, sbytes, compress_type=zipfile.ZIP_DEFLATED)

    inject_apk_v2_signature_block(tmp_zip, apk_out, priv_key, cert)
    try:
        os.remove(tmp_zip)
    except Exception:
        pass
    print(f"[+] Final signed SpotifyPremium APK ready: {apk_out} ({os.path.getsize(apk_out):,} bytes)")


def load_or_create_signing_identity(cert_dir: str):
    key_p = os.path.join(cert_dir, "ca.key")
    crt_p = os.path.join(cert_dir, "ca.crt")
    if os.path.isfile(key_p) and os.path.isfile(crt_p):
        with open(key_p, "rb") as f:
            priv_key = serialization.load_pem_private_key(f.read(), password=None)
        with open(crt_p, "rb") as f:
            cert = x509.load_pem_x509_certificate(f.read())
        return priv_key, cert

    now = datetime.datetime.now(datetime.timezone.utc)
    priv_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([
        x509.NameAttribute(NameOID.COUNTRY_NAME, "VN"),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Locket Gold VIP Studio"),
        x509.NameAttribute(NameOID.COMMON_NAME, "Locket Gold Android Signer"),
    ])
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(priv_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - datetime.timedelta(days=1))
        .not_valid_after(now + datetime.timedelta(days=3650))
        .sign(priv_key, hashes.SHA256())
    )
    return priv_key, cert


def build_v1_signature_files(file_hashes: list, priv_key, cert) -> tuple:
    """Builds META-INF/MANIFEST.MF, META-INF/ANDROID.SF, and META-INF/ANDROID.RSA (PKCS#7 DER)."""
    mf_lines = [
        "Manifest-Version: 1.0",
        "Created-By: Locket Gold VIP Studio",
        "",
    ]
    sf_body_chunks = []
    for fname, sha256_b64 in file_hashes:
        entry_block = f"Name: {fname}\r\nSHA-256-Digest: {sha256_b64}\r\n\r\n"
        mf_lines.append(f"Name: {fname}")
        mf_lines.append(f"SHA-256-Digest: {sha256_b64}")
        mf_lines.append("")
        sf_deg = base64.b64encode(hashlib.sha256(entry_block.encode("utf-8")).digest()).decode("ascii")
        sf_body_chunks.append(f"Name: {fname}\r\nSHA-256-Digest: {sf_deg}\r\n\r\n")

    manifest_bytes = "\r\n".join(mf_lines).encode("utf-8")
    mf_digest_b64 = base64.b64encode(hashlib.sha256(manifest_bytes).digest()).decode("ascii")
    sf_header = (
        "Signature-Version: 1.0\r\n"
        "Created-By: 1.0 (Android)\r\n"
        f"SHA-256-Digest-Manifest: {mf_digest_b64}\r\n"
        "X-Android-APK-Signed: 2\r\n\r\n"
    )
    sf_bytes = (sf_header + "".join(sf_body_chunks)).encode("utf-8")

    rsa_bytes = (
        pkcs7.PKCS7SignatureBuilder()
        .set_data(sf_bytes)
        .add_signer(cert, priv_key, hashes.SHA256())
        .sign(serialization.Encoding.DER, [pkcs7.PKCS7Options.DetachedSignature, pkcs7.PKCS7Options.Binary])
    )
    return manifest_bytes, sf_bytes, rsa_bytes


def _lp(b: bytes) -> bytes:
    return struct.pack("<I", len(b)) + b


def inject_apk_v2_signature_block(unsigned_zip_path: str, signed_apk_path: str, priv_key, cert):
    """
    Computes APK Signature Scheme v2 (ID 0x7109871a, algorithm 0x0103 RSA-PKCS1-v1.5-SHA256)
    and inserts a 4096-byte aligned APK Sig Block 42 before the ZIP Central Directory.
    """
    with open(unsigned_zip_path, "rb") as f:
        data = f.read()

    eocd_pos = data.rfind(b"PK\x05\x06")
    if eocd_pos == -1:
        raise ValueError("Invalid ZIP: EOCD not found")
    cd_size, cd_offset = struct.unpack_from("<II", data, eocd_pos + 12)

    sec1 = data[:cd_offset]
    sec2 = data[cd_offset:eocd_pos]
    sec3 = bytearray(data[eocd_pos:])
    struct.pack_into("<I", sec3, 16, cd_offset)
    sec3 = bytes(sec3)

    CHUNK_SZ = 1024 * 1024
    chunk_digests = []
    for sec in (sec1, sec2, sec3):
        for i in range(0, len(sec), CHUNK_SZ):
            chunk = sec[i : i + CHUNK_SZ]
            h = hashlib.sha256()
            h.update(b"\xa5" + struct.pack("<I", len(chunk)))
            h.update(chunk)
            chunk_digests.append(h.digest())

    top = hashlib.sha256()
    top.update(b"\x5a" + struct.pack("<I", len(chunk_digests)))
    for d in chunk_digests:
        top.update(d)
    top_digest = top.digest()

    ALGO_ID = 0x0103
    digest_entry = _lp(struct.pack("<I", ALGO_ID) + _lp(top_digest))
    digests = _lp(digest_entry)

    cert_der = cert.public_bytes(serialization.Encoding.DER)
    certificates = _lp(_lp(cert_der))
    additional_attrs = struct.pack("<I", 0)
    signed_data = digests + certificates + additional_attrs + struct.pack("<I", 0)

    sig_raw = priv_key.sign(signed_data, padding.PKCS1v15(), hashes.SHA256())
    signature_entry = _lp(struct.pack("<I", ALGO_ID) + _lp(sig_raw))
    signatures = _lp(signature_entry)

    pub_key_der = priv_key.public_key().public_bytes(
        serialization.Encoding.DER,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    )

    signer = _lp(signed_data) + signatures + _lp(pub_key_der)
    v2_block_value = _lp(_lp(signer))

    pair_v2 = struct.pack("<QI", 4 + len(v2_block_value), 0x7109871A) + v2_block_value

    base_total = 8 + len(pair_v2) + 8 + 16
    rem = base_total % 4096
    if rem != 0:
        pad_needed = 4096 - rem
        if pad_needed < 12:
            pad_needed += 4096
        pad_val_len = pad_needed - 12
        pair_pad = struct.pack("<QI", 4 + pad_val_len, 0x42726577) + (b"\x00" * pad_val_len)
        pairs_bytes = pair_v2 + pair_pad
    else:
        pairs_bytes = pair_v2

    size_of_block = len(pairs_bytes) + 8 + 16
    sig_block = (
        struct.pack("<Q", size_of_block)
        + pairs_bytes
        + struct.pack("<Q", size_of_block)
        + b"APK Sig Block 42"
    )
    assert len(sig_block) % 4096 == 0, f"Sig block not 4K aligned: {len(sig_block)}"

    new_cd_offset = len(sec1) + len(sig_block)
    new_eocd = bytearray(data[eocd_pos:])
    struct.pack_into("<I", new_eocd, 16, new_cd_offset)

    with open(signed_apk_path, "wb") as f:
        f.write(sec1)
        f.write(sig_block)
        f.write(sec2)
        f.write(new_eocd)

    print(f"[+] Signed APK with Scheme v2 (digest={top_digest.hex()[:16]}..., block={len(sig_block)}B)")


def patch_and_sign_apk(apk_in: str, apk_out: str, cert_dir: str, server_host: str = ""):
    priv_key, cert = load_or_create_signing_identity(cert_dir)
    os.makedirs(os.path.dirname(os.path.abspath(apk_out)), exist_ok=True)
    tmp_zip = apk_out + ".unsigned.tmp"

    file_hashes = []
    with zipfile.ZipFile(apk_in, "r") as zin, zipfile.ZipFile(tmp_zip, "w") as zout:
        for info in zin.infolist():
            fname = info.filename
            if fname.startswith("META-INF/") and (
                fname.upper().endswith((".SF", ".RSA", ".DSA", ".EC"))
                or fname.upper() == "META-INF/MANIFEST.MF"
            ):
                continue

            raw = zin.read(fname)
            if fname == "classes.dex":
                raw = patch_classes1_dex(raw)
            elif fname == "classes2.dex":
                raw = patch_classes2_dex(raw)
            elif fname == "classes5.dex":
                raw = patch_classes5_dex(raw)
            elif fname == "assets/index.android.bundle":
                raw = patch_hermes_bundle(raw)
            elif fname == "assets/index.android.bundle":
                raw = patch_hermes_bundle(raw)

            new_info = zipfile.ZipInfo(filename=fname, date_time=info.date_time)
            new_info.compress_type = info.compress_type
            new_info.external_attr = info.external_attr
            new_info.create_system = info.create_system
            new_info.flag_bits = info.flag_bits & ~0x08

            if new_info.compress_type == zipfile.ZIP_STORED:
                align = 4096 if fname.endswith(".so") else 4
                cur_off = zout.fp.tell()
                hdr_len = 30 + len(fname.encode("utf-8"))
                pad = (align - ((cur_off + hdr_len) % align)) % align
                new_info.extra = b"\x00" * pad
            else:
                new_info.extra = b""

            zout.writestr(new_info, raw, compress_type=new_info.compress_type)
            sha256_b64 = base64.b64encode(hashlib.sha256(raw).digest()).decode("ascii")
            file_hashes.append((fname, sha256_b64))

        mf_bytes, sf_bytes, rsa_bytes = build_v1_signature_files(file_hashes, priv_key, cert)
        for sname, sbytes in (
            ("META-INF/MANIFEST.MF", mf_bytes),
            ("META-INF/ANDROID.SF", sf_bytes),
            ("META-INF/ANDROID.RSA", rsa_bytes),
        ):
            zi = zipfile.ZipInfo(filename=sname, date_time=(2026, 1, 1, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = 0o644 << 16
            zout.writestr(zi, sbytes, compress_type=zipfile.ZIP_DEFLATED)

    inject_apk_v2_signature_block(tmp_zip, apk_out, priv_key, cert)
    try:
        os.remove(tmp_zip)
    except Exception:
        pass
    print(f"[+] Final signed LocketGold APK ready: {apk_out} ({os.path.getsize(apk_out):,} bytes)")


def main():
    _self_d = os.path.dirname(os.path.abspath(__file__))
    _res_root = os.path.dirname(_self_d) if os.path.basename(_self_d).lower() == "android_apk" else _self_d
    _default_apk = os.path.join(_self_d, "apk_source", "Locket_base.apk") if os.path.isdir(os.path.join(_self_d, "apk_source")) else os.path.join(_res_root, "locket_certs", "apk_source", "Locket_base.apk")
    _default_out = os.path.join(_self_d, "LocketGold.apk") if os.path.basename(_self_d).lower() == "android_apk" else os.path.join(_res_root, "locket_certs", "LocketGold.apk")
    _default_cert = os.path.join(_res_root, "locket_certs")
    ap = argparse.ArgumentParser(description="Build & Sign Locket Gold Android APK")
    ap.add_argument("--apk", default=_default_apk, help="Path to base Locket APK")
    ap.add_argument("--out", default=_default_out, help="Output signed APK")
    ap.add_argument("--cert-dir", default=_default_cert, help="Cert directory")
    ap.add_argument("--server-host", default="", help="Optional server host")
    args = ap.parse_args()
    patch_and_sign_apk(args.apk, args.out, args.cert_dir, args.server_host)


if __name__ == "__main__":
    main()
