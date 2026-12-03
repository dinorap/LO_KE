#!/usr/bin/env python3
"""
Self-hosted Split-DNS (RFC 8484 DoH) + RevenueCat Responder + .mobileconfig Generator.
Generates your own private Root CA & leaf cert locally (via openssl) so no third party holds your CA key.

Usage:
  1. Generate certs + mobileconfig & start HTTPS server on port 443:
     python locket_selfhost.py --host dns.yourdomain.com --ip 203.0.113.10 --port 443

  2. Dry-run / generate certs + mobileconfig only:
     python locket_selfhost.py --host dns.yourdomain.com --ip 203.0.113.10 --gen-only
"""

import argparse
import base64
import datetime
import http.server
import json
import os
import re
import socket
import ssl
import struct
import subprocess
import sys
import urllib.parse
import urllib.request
import uuid

_SELF_DIR = os.path.dirname(os.path.abspath(__file__))
RESOURCES_ROOT = os.path.dirname(_SELF_DIR) if os.path.basename(_SELF_DIR).lower() == "server" else _SELF_DIR
CERTS_DIR = os.path.join(RESOURCES_ROOT, "locket_certs")
ANDROID_DIR = os.path.join(RESOURCES_ROOT, "android_apk")
IOS_MODULES_DIR = os.path.join(RESOURCES_ROOT, "ios_modules")
WEB_UI_DIR = os.path.join(RESOURCES_ROOT, "web_ui")
SERVER_DIR = os.path.join(RESOURCES_ROOT, "server")
for _mod_dir in (SERVER_DIR, WEB_UI_DIR, ANDROID_DIR, _SELF_DIR):
    if os.path.isdir(_mod_dir) and _mod_dir not in sys.path:
        sys.path.insert(0, _mod_dir)

INTERCEPT_DOMAINS = (
    "api.revenuecat.com",
    "revenuecat.com",
    "api.locketcamera.com",
    "firebaseremoteconfig.googleapis.com",
    "firebaseremoteconfigrealtime.googleapis.com",
    "firebaselogging.googleapis.com",
    "adsbynimbus.com",
    "locketlabs-locketcamera.adsbynimbus.com",
    "spclient.wg.spotify.com",
)

LOCKET_API_REAL_IP = "34.110.244.57"
FIRESTORE_REAL_IP = "142.250.198.42"
SPOTIFY_SPCLIENT_FALLBACK_IP = "35.186.224.25"
_SPOTIFY_REAL_IP_CACHE = {"ip": "", "ts": 0}


def handle_raw_tcp_passthrough(client_sock: socket.socket, client_addr, target_host: str, target_port: int = 443):
    import select
    up_sock = None
    try:
        up_sock = socket.create_connection((target_host, target_port), timeout=10)
        sockets = [client_sock, up_sock]
        while True:
            rlist, _, xlist = select.select(sockets, [], sockets, 120)
            if xlist or not rlist:
                break
            for s in rlist:
                data = s.recv(65536)
                if not data:
                    return
                dst = up_sock if s is client_sock else client_sock
                dst.sendall(data)
    except Exception as e:
        print(f"[TCP-PASSTHROUGH-END] {client_addr[0]}:{client_addr[1]} -> {e}", flush=True)
    finally:
        if up_sock:
            try:
                up_sock.close()
            except Exception:
                pass
        try:
            client_sock.close()
        except Exception:
            pass

EXPIRES_ISO = "2099-12-31T23:59:59Z"
PURCHASE_ISO = "2026-11-20T00:00:00Z"


def ensure_certs(out_dir: str, host: str, ip: str):
    os.makedirs(out_dir, exist_ok=True)
    ca_key_path = os.path.join(out_dir, "ca.key")
    ca_crt_path = os.path.join(out_dir, "ca.crt")
    ca_der_path = os.path.join(out_dir, "ca.der")
    srv_key_path = os.path.join(out_dir, "server.key")
    srv_crt_path = os.path.join(out_dir, "server.crt")

    dns_names = [
        host,
        ip,
        f"{ip}.nip.io",
        f"{ip.replace('.', '-')}.sslip.io",
        "api.revenuecat.com",
        "*.revenuecat.com",
        "revenuecat.com",
        "api.locketcamera.com",
        "*.locketcamera.com",
        "firestore.googleapis.com",
        "*.firestore.googleapis.com",
        "firebaseremoteconfig.googleapis.com",
        "*.firebaseremoteconfig.googleapis.com",
        "firebaseremoteconfigrealtime.googleapis.com",
        "*.firebaseremoteconfigrealtime.googleapis.com",
        "firebaselogging.googleapis.com",
        "*.firebaselogging.googleapis.com",
        "adsbynimbus.com",
        "*.adsbynimbus.com",
        "locketlabs-locketcamera.adsbynimbus.com",
        "spclient.wg.spotify.com",
        "*.wg.spotify.com",
        "*.spotify.com",
        "spotify.com",
    ]
    # deduplicate preserving order
    dns_names = list(dict.fromkeys(dns_names))

    try:
        import ipaddress
        from cryptography import x509
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import rsa
        from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

        now = datetime.datetime.now(datetime.timezone.utc)
        if os.path.exists(ca_key_path) and os.path.exists(ca_crt_path):
            with open(ca_key_path, "rb") as f:
                ca_key = serialization.load_pem_private_key(f.read(), password=None)
            with open(ca_crt_path, "rb") as f:
                ca_cert = x509.load_pem_x509_certificate(f.read())
        else:
            ca_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
            ca_name = x509.Name([
                x509.NameAttribute(NameOID.COUNTRY_NAME, "VN"),
                x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Personal Private CA"),
                x509.NameAttribute(NameOID.COMMON_NAME, "Personal Locket Root CA"),
            ])
            ca_cert = (
                x509.CertificateBuilder()
                .subject_name(ca_name)
                .issuer_name(ca_name)
                .public_key(ca_key.public_key())
                .serial_number(x509.random_serial_number())
                .not_valid_before(now - datetime.timedelta(days=1))
                .not_valid_after(now + datetime.timedelta(days=3650))
                .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
                .add_extension(
                    x509.KeyUsage(
                        digital_signature=True, content_commitment=False, key_encipherment=False,
                        data_encipherment=False, key_agreement=False, key_cert_sign=True,
                        crl_sign=True, encipher_only=False, decipher_only=False,
                    ),
                    critical=True,
                )
                .add_extension(x509.SubjectKeyIdentifier.from_public_key(ca_key.public_key()), critical=False)
                .sign(ca_key, hashes.SHA256())
            )
            with open(ca_key_path, "wb") as f:
                f.write(ca_key.private_bytes(
                    serialization.Encoding.PEM,
                    serialization.PrivateFormat.TraditionalOpenSSL,
                    serialization.NoEncryption(),
                ))
            with open(ca_crt_path, "wb") as f:
                f.write(ca_cert.public_bytes(serialization.Encoding.PEM))

        with open(ca_der_path, "wb") as f:
            f.write(ca_cert.public_bytes(serialization.Encoding.DER))

        srv_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        srv_name = x509.Name([
            x509.NameAttribute(NameOID.COUNTRY_NAME, "VN"),
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Personal Private Proxy"),
            x509.NameAttribute(NameOID.COMMON_NAME, host),
        ])
        san_entries = [x509.DNSName(d) for d in dns_names]
        if re.match(r"^\d+\.\d+\.\d+\.\d+$", ip):
            san_entries.append(x509.IPAddress(ipaddress.IPv4Address(ip)))

        srv_cert = (
            x509.CertificateBuilder()
            .subject_name(srv_name)
            .issuer_name(ca_cert.subject)
            .public_key(srv_key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(now - datetime.timedelta(days=7))
            .not_valid_after(now + datetime.timedelta(days=350))
            .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
            .add_extension(
                x509.KeyUsage(
                    digital_signature=True, content_commitment=False, key_encipherment=True,
                    data_encipherment=False, key_agreement=False, key_cert_sign=False,
                    crl_sign=False, encipher_only=False, decipher_only=False,
                ),
                critical=True,
            )
            .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
            .add_extension(x509.SubjectAlternativeName(san_entries), critical=False)
            .sign(ca_key, hashes.SHA256())
        )
        with open(srv_key_path, "wb") as f:
            f.write(srv_key.private_bytes(
                serialization.Encoding.PEM,
                serialization.PrivateFormat.TraditionalOpenSSL,
                serialization.NoEncryption(),
            ))
        with open(srv_crt_path, "wb") as f:
            f.write(srv_cert.public_bytes(serialization.Encoding.PEM))

        return ca_der_path, srv_crt_path, srv_key_path
    except ImportError:
        pass

    srv_csr_path = os.path.join(out_dir, "server.csr")
    ext_cfg = os.path.join(out_dir, "server_ext.cnf")
    if not (os.path.exists(ca_key_path) and os.path.exists(ca_crt_path)):
        subprocess.run([
            "openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes",
            "-keyout", ca_key_path, "-out", ca_crt_path, "-days", "3650",
            "-subj", "/C=VN/O=Personal Private CA/CN=Personal Locket Root CA",
            "-addext", "basicConstraints=critical,CA:TRUE",
            "-addext", "keyUsage=critical,keyCertSign,cRLSign",
        ], check=True)

    subprocess.run(["openssl", "x509", "-in", ca_crt_path, "-outform", "DER", "-out", ca_der_path], check=True)
    sans = [f"DNS:{d}" for d in dns_names]
    if re.match(r"^\d+\.\d+\.\d+\.\d+$", ip):
        sans.append(f"IP:{ip}")
    with open(ext_cfg, "w", encoding="utf-8") as f:
        f.write(
            "basicConstraints=CA:FALSE\n"
            "keyUsage=critical,digitalSignature,keyEncipherment\n"
            "extendedKeyUsage=serverAuth\n"
            f"subjectAltName={','.join(sans)}\n"
        )
    subprocess.run([
        "openssl", "req", "-newkey", "rsa:2048", "-nodes",
        "-keyout", srv_key_path, "-out", srv_csr_path,
        "-subj", f"/C=VN/O=Personal Private Proxy/CN={host}",
    ], check=True)
    subprocess.run([
        "openssl", "x509", "-req", "-in", srv_csr_path,
        "-CA", ca_crt_path, "-CAkey", ca_key_path, "-CAcreateserial",
        "-out", srv_crt_path, "-days", "825", "-sha256", "-extfile", ext_cfg,
    ], check=True)
    return ca_der_path, srv_crt_path, srv_key_path


def build_mobileconfig(
    ca_der_path: str,
    doh_url: str,
    server_ip: str = "",
    org_name: str = "Locket Gold VIP Studio",
    display_name: str = "Personal Locket DNS",
    include_spotify: bool = True,
    service_scope: str = "combo",
) -> bytes:
    with open(ca_der_path, "rb") as f:
        ca_b64 = base64.encodebytes(f.read()).decode("ascii").strip()

    if service_scope == "youtube":
        domains = list(YOUTUBE_AD_SINKHOLE_DOMAINS) + [
            "doubleclick.net",
            "googlesyndication.com",
            "googleadservices.com",
            "adservice.google.com",
            "2mdn.net",
            "adsbynimbus.com",
            "app-measurement.com",
        ]
    elif service_scope == "spotify":
        domains = ["spclient.wg.spotify.com", "spotify.com"] + list(YOUTUBE_AD_SINKHOLE_DOMAINS)
    else:
        domains = list(INTERCEPT_DOMAINS) + list(YOUTUBE_AD_SINKHOLE_DOMAINS)
        if include_spotify:
            for sd in ("spclient.wg.spotify.com", "spotify.com"):
                if sd not in domains:
                    domains.append(sd)
    domains = list(dict.fromkeys(domains))
    match_domains_xml = "\n".join(f"            <string>{d}</string>" for d in domains)
    server_addr_xml = ""
    if server_ip and re.match(r"^\d+\.\d+\.\d+\.\d+$", server_ip):
        server_addr_xml = f"""        <key>ServerAddresses</key>
        <array>
          <string>{server_ip}</string>
        </array>
"""
    u_root = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"root.{doh_url}")).upper()
    u_ca = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"ca.{doh_url}")).upper()
    u_dns = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"dns.{doh_url}")).upper()

    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>PayloadDisplayName</key>
  <string>{display_name}</string>
  <key>PayloadDescription</key>
  <string>Ho so bao mat 1-1 Locket Gold VIP (chi danh cho thiet bi da kich hoat, khong chan Firestore).</string>
  <key>PayloadIdentifier</key>
  <string>com.personal.locket.config</string>
  <key>PayloadOrganization</key>
  <string>{org_name}</string>
  <key>PayloadRemovalDisallowed</key>
  <false/>
  <key>PayloadType</key>
  <string>Configuration</string>
  <key>PayloadUUID</key>
  <string>{u_root}</string>
  <key>PayloadVersion</key>
  <integer>1</integer>
  <key>PayloadContent</key>
  <array>
    <dict>
      <key>PayloadCertificateFileName</key>
      <string>PersonalLocketCA.cer</string>
      <key>PayloadContent</key>
      <data>
{ca_b64}
      </data>
      <key>PayloadDisplayName</key>
      <string>Personal Locket Root CA</string>
      <key>PayloadIdentifier</key>
      <string>com.personal.locket.ca</string>
      <key>PayloadType</key>
      <string>com.apple.security.root</string>
      <key>PayloadUUID</key>
      <string>{u_ca}</string>
      <key>PayloadVersion</key>
      <integer>1</integer>
    </dict>
    <dict>
      <key>DNSSettings</key>
      <dict>
        <key>DNSProtocol</key>
        <string>HTTPS</string>
{server_addr_xml}        <key>ServerURL</key>
        <string>{doh_url}</string>
        <key>SupplementalMatchDomains</key>
        <array>
{match_domains_xml}
        </array>
      </dict>
      <key>PayloadDisplayName</key>
      <string>Personal Locket DoH</string>
      <key>PayloadIdentifier</key>
      <string>com.personal.locket.dns</string>
      <key>PayloadType</key>
      <string>com.apple.dnsSettings.managed</string>
      <key>PayloadUUID</key>
      <string>{u_dns}</string>
      <key>PayloadVersion</key>
      <integer>1</integer>
    </dict>
  </array>
</dict>
</plist>
"""
    return xml.encode("utf-8")


def parse_dns_question(pkt: bytes):
    if len(pkt) < 12:
        return None, None, 12
    qdcount = struct.unpack("!H", pkt[4:6])[0]
    if qdcount < 1:
        return None, None, 12
    labels = []
    off = 12
    while off < len(pkt):
        ln = pkt[off]
        off += 1
        if ln == 0:
            break
        labels.append(pkt[off:off + ln].decode("ascii", errors="ignore"))
        off += ln
    if off + 4 > len(pkt):
        return None, None, off
    qtype, _ = struct.unpack("!HH", pkt[off:off + 4])
    off += 4
    return ".".join(labels).lower(), qtype, off


YOUTUBE_AD_SINKHOLE_DOMAINS = (
    "ads.youtube.com",
    "ad.doubleclick.net",
    "static.doubleclick.net",
    "m.doubleclick.net",
    "mediavisor.doubleclick.net",
    "googleads.g.doubleclick.net",
    "pubads.g.doubleclick.net",
    "securepubads.g.doubleclick.net",
    "cm.g.doubleclick.net",
    "pagead2.googlesyndication.com",
    "tpc.googlesyndication.com",
    "video-ad-stats.googlesyndication.com",
    "ade.googlesyndication.com",
    "googleadservices.com",
    "www.googleadservices.com",
    "adservice.google.com",
    "adservice.google.com.vn",
    "s0.2mdn.net",
    "imasdk.googleapis.com",
)


def build_dns_spoof_response(query_pkt: bytes, spoof_ip: str, service_scope: str = "combo") -> bytes:
    qname, qtype, qend = parse_dns_question(query_pkt)
    if not qname:
        return b""
    tid = query_pkt[:2]
    question = query_pkt[12:qend]

    # 1. YouTube & Google Ad/Telemetry Sinkhole (0.0.0.0)
    is_yt_ad = any(qname == d or qname.endswith("." + d) for d in YOUTUBE_AD_SINKHOLE_DOMAINS)
    if is_yt_ad:
        print(f"[DNS-YT-0ADS] Sinkholed ad domain qname={qname} -> 0.0.0.0", flush=True)
        if qtype == 1:
            hdr = tid + struct.pack("!HHHHH", 0x8180, 1, 1, 0, 0)
            ans = b"\xc0\x0c" + struct.pack("!HHIH", 1, 1, 300, 4) + socket.inet_aton("0.0.0.0")
            return hdr + question + ans
        return tid + struct.pack("!HHHHH", 0x8180, 1, 0, 0, 0) + question

    is_spotify_dom = (qname == "spotify.com" or qname.endswith(".spotify.com"))
    if service_scope == "youtube":
        match = False
    elif service_scope == "locket" and is_spotify_dom:
        match = False
    elif service_scope == "spotify" and not is_spotify_dom:
        match = False
    else:
        match = any(qname == d or qname.endswith("." + d) for d in INTERCEPT_DOMAINS) or (is_spotify_dom and service_scope in ("spotify", "combo"))
    print(f"[DNS] qname={qname} qtype={qtype} scope={service_scope} match={match}", flush=True)
    if match:
        if qtype == 1:  # A record -> point to our IP
            hdr = tid + struct.pack("!HHHHH", 0x8180, 1, 1, 0, 0)
            ans = b"\xc0\x0c" + struct.pack("!HHIH", 1, 1, 30, 4) + socket.inet_aton(spoof_ip)
            return hdr + question + ans
        # AAAA / HTTPS / SVCB on matched domains -> empty NOERROR so iOS uses IPv4 A record
        return tid + struct.pack("!HHHHH", 0x8180, 1, 0, 0, 0) + question

    # Forward non-matched queries to Cloudflare 1.1.1.1 DoH
    req = urllib.request.Request(
        "https://cloudflare-dns.com/dns-query",
        data=query_pkt,
        headers={"Content-Type": "application/dns-message", "Accept": "application/dns-message"},
    )
    with urllib.request.urlopen(req, timeout=5) as resp:
        return resp.read()


def resolve_member_since_iso(comm=None, uid: str = "", client_ip: str = "") -> str:
    """
    Resolves the locked one-time ISO-8601 activation date used by Locket iOS to render:
      1. Top-left rotating seal: 'LOCKET GOLD • SINCE <YEAR>'
      2. Profile banner: 'Thành viên kể từ ngày <DD> thg <MM>, <YYYY>'
    Priority:
      1. Customer's locked `member_since` in commercial_db.json (set ONCE at purchase/activation,
         or updated by the customer on /custom).
      2. Customer's fixed `created_at` activation timestamp (never uses current request time).
      3. Per-UID first-seen date locked in commercial_db.json so even an unmapped UID gets a
         fixed 1-time date and never changes on subsequent app opens.
    """
    tz_vn = datetime.timezone(datetime.timedelta(hours=7))
    if comm:
        try:
            cust = comm.get_customer_for_request(client_ip=client_ip, uid=uid)
            if cust:
                ms = str(cust.get("member_since") or cust.get("activated_date_iso") or "").strip()
                if ms:
                    return ms if "T" in ms else f"{ms}T00:00:00Z"
                if cust.get("created_at"):
                    dt = datetime.datetime.fromtimestamp(int(cust["created_at"]), tz=tz_vn)
                    locked_iso = dt.strftime("%Y-%m-%dT00:00:00Z")
                    # Persist once so it is permanently locked on the customer record
                    db = comm._load_db()
                    u = cust.get("username", "")
                    if u in db.get("customers", {}):
                        db["customers"][u]["member_since"] = locked_iso
                        db["customers"][u]["activated_date_iso"] = locked_iso
                        comm._save_db(db)
                    return locked_iso
            if uid and not uid.startswith("$RCAnonymousID:"):
                db = comm._load_db()
                ufs = db.setdefault("uid_first_seen", {})
                if uid in ufs:
                    return ufs[uid]
                locked_iso = datetime.datetime.now(tz_vn).strftime("%Y-%m-%dT00:00:00Z")
                ufs[uid] = locked_iso
                comm._save_db(db)
                return locked_iso
        except Exception:
            pass
    return PURCHASE_ISO


def build_revenuecat_payload(app_user_id: str, purchase_iso: str = None) -> bytes:
    now = datetime.datetime.now(datetime.timezone.utc)
    now_iso = now.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
    now_ms = int(now.timestamp() * 1000)
    p_iso = purchase_iso or PURCHASE_ISO

    ent_1600 = {
        "expires_date": EXPIRES_ISO,
        "grace_period_expires_date": None,
        "product_identifier": "locket_1600_1y",
        "purchase_date": p_iso,
        "original_purchase_date": p_iso,
    }
    sub_base = {
        "auto_resume_date": None,
        "billing_issues_detected_at": None,
        "expires_date": EXPIRES_ISO,
        "grace_period_expires_date": None,
        "is_sandbox": False,
        "management_url": "https://apps.apple.com/account/subscriptions",
        "original_purchase_date": p_iso,
        "ownership_type": "PURCHASED",
        "period_type": "normal",
        "price": {"amount": 399000, "currency": "VND"},
        "purchase_date": p_iso,
        "refunded_at": None,
        "store": "app_store",
        "store_transaction_id": "490003094202846",
        "unsubscribe_detected_at": None,
    }
    ent_pack10 = {
        "expires_date": EXPIRES_ISO,
        "grace_period_expires_date": None,
        "product_identifier": "com.locket.Locket.FilterPack_10Photos_400",
        "purchase_date": p_iso,
        "original_purchase_date": p_iso,
    }
    ent_pack20 = {
        "expires_date": EXPIRES_ISO,
        "grace_period_expires_date": None,
        "product_identifier": "com.locket.Locket.FilterPack_20Photos_500",
        "purchase_date": p_iso,
        "original_purchase_date": p_iso,
    }
    skus = (
        "locket_1600_1y",
        "locket_gold_annual",
        "locket_3600_1y",
        "locket_399_1m_only",
        "com.locket.Locket.FilterPack_10Photos_400",
        "com.locket.Locket.FilterPack_20Photos_500",
    )
    payload = {
        "request_date": now_iso,
        "request_date_ms": now_ms,
        "subscriber": {
            "aliases": [app_user_id],
            "app_user_id": app_user_id,
            "entitlements": {
                "Gold": ent_1600,
                "gold": ent_1600,
                "locket_gold": ent_1600,
                "profile_badge": ent_1600,
                "effect_pack_10": ent_pack10,
                "effect_pack_20": ent_pack20,
            },
            "first_seen": p_iso,
            "last_seen": now_iso,
            "management_url": "https://apps.apple.com/account/subscriptions",
            "non_subscriptions": {},
            "original_app_user_id": app_user_id,
            "original_application_version": "4",
            "original_purchase_date": p_iso,
            "other_purchases": {},
            "subscriber_attributes": {
                "$badge": {"value": "locket_gold", "updated_at_ms": now_ms},
                "profile_badge": {"value": "locket_gold", "updated_at_ms": now_ms},
                "gold_badge": {"value": "true", "updated_at_ms": now_ms},
                "gold_since": {"value": p_iso, "updated_at_ms": now_ms},
                "$gold_since": {"value": p_iso, "updated_at_ms": now_ms},
                "gold_member_since": {"value": p_iso, "updated_at_ms": now_ms},
            },
            "subscriptions": {sku: {**sub_base, "display_name": sku} for sku in skus},
        },
    }
    return json.dumps(payload, separators=(",", ":")).encode("utf-8")


# ============================================================================
# SPOTIFY PREMIUM iOS GATEWAY (UCS Bootstrap / Customize Protobuf & JSON MITM)
# ============================================================================
SPOTIFY_UCS_ENUM_OVERRIDES = {
    "catalogue": "premium",
    "type": "premium",
    "player-license": "premium",
    "financial-product": "pr:premium,tc:0",
    "name": "Spotify Premium",
    "streaming-rules": "",
    "nft-disabled": "1",
    "license-agreements": "",
}

SPOTIFY_UCS_BOOL_OVERRIDES = {
    "ads": False,
    "on-demand": True,
    "shuffle": False,
    "pick-and-shuffle": False,
    "can_use_superbird": True,
    "tablet-free": False,
    "opt-in-trial": False,
    "shuffle-eligible": False,
    " capping-enabled": False,
}

SPOTIFY_UCS_INT_OVERRIDES = {
    "streaming-max-skips-per-hour": 999999,
}


def resolve_spotify_spclient_ip() -> str:
    import time
    now = int(time.time())
    if _SPOTIFY_REAL_IP_CACHE["ip"] and now - _SPOTIFY_REAL_IP_CACHE["ts"] < 600:
        return _SPOTIFY_REAL_IP_CACHE["ip"]
    try:
        req = urllib.request.Request(
            "https://cloudflare-dns.com/dns-query?name=spclient.wg.spotify.com&type=A",
            headers={"Accept": "application/dns-json"},
        )
        with urllib.request.urlopen(req, timeout=4) as r:
            data = json.loads(r.read().decode("utf-8", errors="ignore"))
            for ans in data.get("Answer", []):
                if ans.get("type") == 1 and re.match(r"^\d+\.\d+\.\d+\.\d+$", str(ans.get("data", ""))):
                    _SPOTIFY_REAL_IP_CACHE["ip"] = ans["data"]
                    _SPOTIFY_REAL_IP_CACHE["ts"] = now
                    return ans["data"]
    except Exception:
        pass
    return SPOTIFY_SPCLIENT_FALLBACK_IP


def _pb_read_varint(buf: bytes, pos: int):
    res = 0
    shift = 0
    while pos < len(buf):
        b = buf[pos]
        pos += 1
        res |= (b & 0x7F) << shift
        if not (b & 0x80):
            return res, pos
        shift += 7
        if shift >= 64:
            raise ValueError("varint overflow")
    raise ValueError("truncated varint")


def _pb_write_varint(val: int) -> bytes:
    if val < 0:
        val &= (1 << 64) - 1
    out = bytearray()
    while True:
        b = val & 0x7F
        val >>= 7
        if val:
            out.append(b | 0x80)
        else:
            out.append(b)
            break
    return bytes(out)


def _pb_parse_fields(buf: bytes):
    """Parses a protobuf message into a list of (field_num, wire_type, raw_val). Returns None if not valid."""
    if not buf:
        return []
    pos = 0
    n = len(buf)
    fields = []
    try:
        while pos < n:
            tag, pos = _pb_read_varint(buf, pos)
            fnum = tag >> 3
            wtype = tag & 0x07
            if fnum <= 0 or fnum > 536870911:
                return None
            if wtype == 0:
                val, pos = _pb_read_varint(buf, pos)
                fields.append((fnum, wtype, val))
            elif wtype == 1:
                if pos + 8 > n:
                    return None
                fields.append((fnum, wtype, buf[pos : pos + 8]))
                pos += 8
            elif wtype == 2:
                ln, pos = _pb_read_varint(buf, pos)
                if ln < 0 or pos + ln > n:
                    return None
                fields.append((fnum, wtype, buf[pos : pos + ln]))
                pos += ln
            elif wtype == 5:
                if pos + 4 > n:
                    return None
                fields.append((fnum, wtype, buf[pos : pos + 4]))
                pos += 4
            else:
                return None
        return fields
    except Exception:
        return None


def _pb_encode_fields(fields: list) -> bytes:
    out = bytearray()
    for fnum, wtype, val in fields:
        out.extend(_pb_write_varint((fnum << 3) | wtype))
        if wtype == 0:
            out.extend(_pb_write_varint(int(val)))
        elif wtype in (1, 5):
            out.extend(val)
        elif wtype == 2:
            out.extend(_pb_write_varint(len(val)))
            out.extend(val)
    return bytes(out)


def _pb_extract_ucs_identifier(id_bytes: bytes):
    """If id_bytes is spotify.ucs.v0.AssignedValue.Identifier { string scope = 1; string name = 2; }, returns (scope, name)."""
    sub = _pb_parse_fields(id_bytes)
    if not sub or len(sub) > 3:
        return None
    scope = ""
    name = ""
    for fnum, wtype, val in sub:
        if wtype != 2:
            return None
        try:
            s = val.decode("utf-8")
        except UnicodeDecodeError:
            return None
        if fnum == 1:
            scope = s
        elif fnum == 2:
            name = s
        else:
            return None
    if not name or not all(32 <= ord(c) < 127 for c in name):
        return None
    return scope, name


def _pb_build_assigned_value(scope: str, name: str, kind: str, value) -> bytes:
    id_fields = []
    if scope:
        id_fields.append((1, 2, scope.encode("utf-8")))
    id_fields.append((2, 2, name.encode("utf-8")))
    av_fields = [(1, 2, _pb_encode_fields(id_fields))]
    if kind == "bool":
        av_fields.append((2, 2, _pb_encode_fields([(1, 0, 1 if value else 0)]) if value else b""))
    elif kind == "int":
        av_fields.append((3, 2, _pb_encode_fields([(1, 0, int(value))])))
    elif kind == "enum":
        av_fields.append((4, 2, _pb_encode_fields([(1, 2, str(value).encode("utf-8"))])))
    return _pb_encode_fields(av_fields)


def patch_spotify_ucs_protobuf(buf: bytes) -> tuple:
    """
    Recursively walks a Spotify /bootstrap/v1/bootstrap or /user-customization-service/v1/customize
    Protobuf payload, mutating UCS AssignedValue entries in-place to unlock Spotify Premium iOS
    and injecting any missing core Premium flags.
    Returns (patched_bytes: bytes, mutated_keys: list).
    """
    mutated = []

    def _walk_message(raw_msg: bytes, depth: int = 0) -> bytes:
        if depth > 14 or len(raw_msg) < 2:
            return raw_msg
        fields = _pb_parse_fields(raw_msg)
        if not fields:
            return raw_msg

        # 1. Check if this message itself is an AssignedValue:
        #    field 1 = Identifier(scope, name), other fields in {2, 3, 4, 5}
        if fields[0][0] == 1 and fields[0][1] == 2 and all(f[0] in (1, 2, 3, 4, 5) for f in fields):
            ident = _pb_extract_ucs_identifier(fields[0][2])
            if ident:
                _, prop_name = ident
                meta_fields = [f for f in fields if f[0] == 5]
                if prop_name in SPOTIFY_UCS_ENUM_OVERRIDES:
                    ov = SPOTIFY_UCS_ENUM_OVERRIDES[prop_name]
                    new_f = [(1, 2, fields[0][2]), (4, 2, _pb_encode_fields([(1, 2, ov.encode("utf-8"))]))] + meta_fields
                    mutated.append(f"{prop_name}={ov!r}")
                    return _pb_encode_fields(new_f)
                if prop_name in SPOTIFY_UCS_BOOL_OVERRIDES:
                    ov = SPOTIFY_UCS_BOOL_OVERRIDES[prop_name]
                    bool_msg = _pb_encode_fields([(1, 0, 1)]) if ov else b""
                    new_f = [(1, 2, fields[0][2]), (2, 2, bool_msg)] + meta_fields
                    mutated.append(f"{prop_name}={ov}")
                    return _pb_encode_fields(new_f)
                if prop_name in SPOTIFY_UCS_INT_OVERRIDES:
                    ov = SPOTIFY_UCS_INT_OVERRIDES[prop_name]
                    new_f = [(1, 2, fields[0][2]), (3, 2, _pb_encode_fields([(1, 0, int(ov))]))] + meta_fields
                    mutated.append(f"{prop_name}={ov}")
                    return _pb_encode_fields(new_f)

        # 2. Check if this message is Configuration (contains repeated field 1 = AssignedValue)
        seen_ucs_names = set()
        av_count = 0
        for fnum, wtype, val in fields:
            if fnum == 1 and wtype == 2:
                sub_f = _pb_parse_fields(val)
                if sub_f and sub_f[0][0] == 1 and sub_f[0][1] == 2:
                    ident = _pb_extract_ucs_identifier(sub_f[0][2])
                    if ident:
                        av_count += 1
                        seen_ucs_names.add(ident[1])

        new_fields = []
        changed = False
        for fnum, wtype, val in fields:
            if wtype == 2 and len(val) >= 2:
                new_val = _walk_message(val, depth + 1)
                if new_val != val:
                    changed = True
                new_fields.append((fnum, wtype, new_val))
            else:
                new_fields.append((fnum, wtype, val))

        # Inject any core Premium flags missing from Configuration.assigned_values
        if av_count >= 3:
            for k, v in SPOTIFY_UCS_ENUM_OVERRIDES.items():
                if k not in seen_ucs_names:
                    new_fields.append((1, 2, _pb_build_assigned_value("", k, "enum", v)))
                    mutated.append(f"+{k}={v!r}")
                    changed = True
            for k, v in SPOTIFY_UCS_BOOL_OVERRIDES.items():
                if k not in seen_ucs_names:
                    new_fields.append((1, 2, _pb_build_assigned_value("", k, "bool", v)))
                    mutated.append(f"+{k}={v}")
                    changed = True

        return _pb_encode_fields(new_fields) if changed else raw_msg

    patched = _walk_message(buf, 0)
    return patched, mutated


def patch_spotify_ucs_json(raw_body: bytes) -> tuple:
    """Patches JSON representation of Spotify UCS Bootstrap / Customize response if JSON is negotiated."""
    try:
        data = json.loads(raw_body.decode("utf-8"))
    except Exception:
        return raw_body, []
    mutated = []

    def _patch_obj(obj):
        if isinstance(obj, dict):
            for k, v in SPOTIFY_UCS_ENUM_OVERRIDES.items():
                if k in obj:
                    obj[k] = v
                    mutated.append(f"{k}={v!r}")
            for k, v in SPOTIFY_UCS_BOOL_OVERRIDES.items():
                if k in obj:
                    obj[k] = "1" if v else "0"
                    mutated.append(f"{k}={v}")
            if "attributes" in obj and isinstance(obj["attributes"], dict):
                attr = obj["attributes"]
                for k, v in SPOTIFY_UCS_ENUM_OVERRIDES.items():
                    attr[k] = v
                    mutated.append(f"attr.{k}={v!r}")
                for k, v in SPOTIFY_UCS_BOOL_OVERRIDES.items():
                    attr[k] = "1" if v else "0"
                    mutated.append(f"attr.{k}={v}")
            for val in obj.values():
                _patch_obj(val)
        elif isinstance(obj, list):
            for item in obj:
                _patch_obj(item)

    _patch_obj(data)
    if not mutated and isinstance(data, dict):
        # Fallback top-level UCS map injection
        for k, v in SPOTIFY_UCS_ENUM_OVERRIDES.items():
            data[k] = v
            mutated.append(f"+{k}={v!r}")
        for k, v in SPOTIFY_UCS_BOOL_OVERRIDES.items():
            data[k] = "1" if v else "0"
            mutated.append(f"+{k}={v}")
    return json.dumps(data, separators=(",", ":")).encode("utf-8"), mutated


YOUTUBE_AD_BYTE_MARKERS = (
    b"pagead2.googlesyndication.com",
    b"googleads.g.doubleclick.net",
    b"ad.doubleclick.net",
    b"www.googleadservices.com/pagead/aclk",
    b"/pagead/interaction",
    b"/pagead/conversion",
    b"adSlotRenderer",
    b"promotedSparkles",
    b"mastheadAdRenderer",
    b"mealbarPromoRenderer",
    b"upsellDialogRenderer",
)


def patch_youtube_innertube_protobuf(raw_body: bytes, path: str = "/youtubei/v1/player") -> tuple:
    """
    Wire-level YouTube Innertube Protobuf Ad-Stripper + Background Play & Picture-in-Picture (PiP) Enabler:
      1. On /youtubei/v1/player:
         - Strips top-level fields 7 (adPlacements), 31 (playerAds), 56 (adBreakHeartbeatParams), 65, 68 (adSlots).
         - Injects Background Play (field 2 -> field 11 -> field 151635310 -> {1: 1})
           and Picture-in-Picture (field 2 -> field 21 -> field 151635310 -> {1: 1}).
      2. On /youtubei/v1/(browse|next|search|reel/reel_watch_sequence|guide):
         - Recursively strips self-contained ad card submessages containing DoubleClick/PageAd/Promoted markers.
    """
    mutated = []
    is_player = "/player" in path

    def _enable_bg_pip_in_playability(pb_bytes: bytes) -> bytes:
        fields = _pb_parse_fields(pb_bytes)
        if fields is None:
            return pb_bytes
        # Build renderer { 1: 1 } (enabled = true) wrapped in extension field 151635310
        enabled_inner = _pb_encode_fields([(1, 0, 1)])
        bg_ext = _pb_encode_fields([(151635310, 2, enabled_inner)])
        pip_ext = _pb_encode_fields([(151635310, 2, enabled_inner)])
        new_f = [f for f in fields if f[0] not in (11, 21)]
        new_f.append((11, 2, bg_ext))
        new_f.append((21, 2, pip_ext))
        mutated.append("bgPlay+PiP=ON")
        return _pb_encode_fields(new_f)

    def _walk_yt(msg_bytes: bytes, depth: int) -> bytes:
        if depth > 5:
            return msg_bytes
        fields = _pb_parse_fields(msg_bytes)
        if fields is None:
            return msg_bytes
        out = []
        for fnum, wtype, val in fields:
            if depth == 0 and is_player and fnum in (7, 31, 56, 65, 68):
                mutated.append(f"strip_player_ad_f{fnum}")
                continue
            if depth == 0 and is_player and fnum == 2 and wtype == 2:
                out.append((fnum, wtype, _enable_bg_pip_in_playability(val)))
                continue
            if wtype == 2 and len(val) > 12:
                # If this is a self-contained card/item submessage (<= 36KB) carrying ad tracking markers, drop it
                if depth >= 1 and len(val) <= 36864 and any(m in val for m in YOUTUBE_AD_BYTE_MARKERS):
                    # Only drop leaf/card containers, not the entire root response
                    sub_check = _pb_parse_fields(val)
                    if sub_check is not None:
                        mutated.append(f"strip_ad_card_d{depth}_f{fnum}")
                        continue
                if any(m in val for m in YOUTUBE_AD_BYTE_MARKERS):
                    val = _walk_yt(val, depth + 1)
            out.append((fnum, wtype, val))
        return _pb_encode_fields(out)

    patched = _walk_yt(raw_body, 0)
    return patched, mutated


def patch_youtube_innertube_json(raw_body: bytes) -> tuple:
    """Strips YouTube Innertube JSON ads & unlocks Background Play + PiP."""
    try:
        data = json.loads(raw_body.decode("utf-8"))
    except Exception:
        return raw_body, []
    mutated = []
    AD_KEYS = {
        "adPlacements", "playerAds", "adSlots", "adBreakParams", "adBreakHeartbeatParams",
        "adSlotRenderer", "promotedSparklesWebRenderer", "promotedVideoRenderer",
        "compactPromotedItemRenderer", "mastheadAdRenderer", "mealbarPromoRenderer",
        "upsellDialogRenderer", "statementBannerRenderer", "brandInteractionRenderer",
    }

    def _clean(obj):
        if isinstance(obj, dict):
            for k in list(obj.keys()):
                if k in AD_KEYS:
                    del obj[k]
                    mutated.append(f"-{k}")
            for v in obj.values():
                _clean(v)
        elif isinstance(obj, list):
            keep = []
            for item in obj:
                if isinstance(item, dict) and any(ak in item for ak in AD_KEYS):
                    mutated.append("-list_ad_item")
                    continue
                _clean(item)
                keep.append(item)
            obj[:] = keep

    _clean(data)
    if isinstance(data, dict):
        ps = data.get("playabilityStatus")
        if isinstance(ps, dict):
            ps["backgroundability"] = {"backgroundabilityRenderer": {"enabled": True}}
            ps["pictureInPicture"] = {"pictureInPictureRenderer": {"on": True}}
            mutated.append("+bgPlay+PiP")
    return json.dumps(data, separators=(",", ":")).encode("utf-8"), mutated


from locket_commercial import (
    CommercialManager,
    build_free_revenuecat_payload,
    clean_locket_username,
    render_admin_html,
    render_custom_studio_html,
    render_dl_blocked_html,
    render_storefront_html,
)


class LocketSelfHostHandler(http.server.BaseHTTPRequestHandler):
    spoof_ip = "127.0.0.1"
    mobileconfig_bytes = b""
    allowed_uids = set()
    synced_badge_tokens = set()
    comm: CommercialManager = None
    ca_der_path = ""
    doh_base_url = ""

    def _get_client_ip(self) -> str:
        cf = (self.headers.get("CF-Connecting-IP") or "").strip()
        if cf:
            return cf
        xff = (self.headers.get("X-Forwarded-For") or "").strip()
        if xff:
            return xff.split(",")[0].strip()
        return self.client_address[0] if self.client_address else ""

    def _send(self, code: int, content_type: str, body: bytes, extra_headers=None, cache_control: str = "no-store"):
        try:
            self.send_response(code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            if cache_control:
                self.send_header("Cache-Control", cache_control)
            if extra_headers:
                for k, v in extra_headers.items():
                    self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)
        except (ssl.SSLEOFError, BrokenPipeError, ConnectionResetError, OSError):
            pass

    def _serve_remote_config(self, path: str, raw_body: bytes = b""):
        import time
        cert_dir = CERTS_DIR
        rc_path = os.path.join(cert_dir, "firebase_remote_config.json")
        client_ver = ""
        if raw_body:
            try:
                import gzip
                dec = gzip.decompress(raw_body) if raw_body[:2] == b"\x1f\x8b" else raw_body
                txt = dec.decode("utf-8", errors="ignore")
                m_ver = re.search(r"lastKnownVersionNumber['\"\s:]+([0-9]+)", txt)
                if m_ver:
                    client_ver = m_ver.group(1)
            except Exception:
                pass

        def get_current_tpl_ver():
            try:
                with open(rc_path, "r", encoding="utf-8") as f:
                    return str(json.load(f).get("templateVersion") or "100000500")
            except Exception:
                return "100000500"

        tpl_ver = get_current_tpl_ver()

        # RCNConfigRealtime.m slices from first '{' to first '}', so streamFetchInvalidations MUST receive a flat JSON object!
        if "streamFetchInvalidations" in path or "firebaseremoteconfigrealtime" in self.headers.get("Host", ""):
            if client_ver == tpl_ver:
                # Hold long-poll up to 25s; if user changes frame/caption/filter in Mod Studio, push immediately!
                for _ in range(25):
                    time.sleep(1.0)
                    now_ver = get_current_tpl_ver()
                    if now_ver != client_ver:
                        tpl_ver = now_ver
                        break
            else:
                time.sleep(1.5)
            msg = json.dumps({"latestTemplateVersionNumber": tpl_ver}, separators=(",", ":")).encode("utf-8")
            print(f"[RC-REALTIME] client_ver={client_ver} -> latestTemplateVersionNumber={tpl_ver}", flush=True)
            return self._send(200, "application/json", msg)

        client_ip = self._get_client_ip()
        if self.comm and not self.comm.verify_service_access_for_ip(client_ip, required_service="locket"):
            print(f"[DRM-DENY-RC] Blocked RemoteConfig (56 Frames / 126 Filters) for unauthorized/shared IP {client_ip}", flush=True)
            return self._send(200, "application/json", b'{"entries":{},"state":"NO_CHANGE"}')

        if os.path.exists(rc_path):
            with open(rc_path, "rb") as f:
                rc_bytes = f.read()
            etag = f'"etag-locket-{tpl_ver}-{int(datetime.datetime.now().timestamp())}"'
            print(f"[REMOTE-CONFIG] Served unlocked flags ({len(rc_bytes)}B) ver={tpl_ver} etag={etag}", flush=True)
            return self._send(
                200,
                "application/json",
                rc_bytes,
                extra_headers={"ETag": etag, "etag": etag},
            )
        return self._send(
            503,
            "application/json",
            b'{"error":{"code":503,"message":"temporary","status":"UNAVAILABLE"}}',
        )

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        host_hdr = self.headers.get("Host", "")

        if path.startswith("/static/") or path.startswith("/assets/") or path.startswith("/_next/static/") or path.startswith("/fonts/"):
            rel = path.lstrip("/").replace("/", os.sep)
            base_certs = CERTS_DIR
            asset_p = os.path.join(base_certs, "uplocket_assets", rel)
            if not os.path.isfile(asset_p):
                asset_p = os.path.join(base_certs, rel)
            if os.path.isfile(asset_p):
                ext = os.path.splitext(asset_p)[1].lower()
                mime_map = {
                    ".css": "text/css; charset=utf-8",
                    ".js": "application/javascript; charset=utf-8",
                    ".woff2": "font/woff2",
                    ".svg": "image/svg+xml",
                    ".webp": "image/webp",
                    ".png": "image/png",
                    ".jpg": "image/jpeg",
                    ".jpeg": "image/jpeg",
                }
                ct = mime_map.get(ext, "application/octet-stream")
                with open(asset_p, "rb") as f:
                    data = f.read()
                return self._send(200, ct, data, cache_control="public, max-age=86400")

        # Local frame / filter art: /frames/<file> -> locket_certs/assets/frames/<file>
        #                        /filtered/<file> -> locket_certs/assets/filtered/<file>
        if path.startswith("/frames/") or path.startswith("/filtered/"):
            _sub = "frames" if path.startswith("/frames/") else "filtered"
            _fn = os.path.basename(path)
            _fp = os.path.join(CERTS_DIR, "assets", _sub, _fn)
            if _fn and os.path.isfile(_fp):
                _ext = os.path.splitext(_fp)[1].lower()
                _ct = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
                       ".webp": "image/webp", ".svg": "image/svg+xml"}.get(_ext, "application/octet-stream")
                with open(_fp, "rb") as f:
                    _data = f.read()
                return self._send(200, _ct, _data, cache_control="public, max-age=86400")
            return self._send(404, "text/plain; charset=utf-8", f"asset not found: {_fn}".encode("utf-8"))

        if "api.locketcamera.com" in host_hdr or path.startswith("/wss"):
            if self.headers.get("Upgrade", "").lower() == "websocket" or path.startswith("/wss"):
                return self._tunnel_locket_websocket()
            return self._proxy_locket_api(path, b"")

        if getattr(self.server, "server_port", 0) == 8899 and path in ("/", "/index.html"):
            return self._send(200, "text/html; charset=utf-8", render_admin_html())

        if path in ("/install-guide", "/test", "/huong-dan"):
            from locket_storefront_ui import render_test_page
            return self._send(200, "text/html; charset=utf-8", render_test_page(host_hdr, self.spoof_ip))

        if path in ("/", "/index.html", "/dich-vu-vip", "/bang-gia", "/spotify", "/cong-cu", "/kich-hoat", "/dns-la-gi", "/chinh-sach-bao-hanh", "/lien-he"):
            if self.comm:
                return self._send(200, "text/html; charset=utf-8", render_storefront_html(self.comm._load_db(), page="home"))
            return self._send(200, "text/html; charset=utf-8", self._render_studio_html())

        if path in ("/custom", "/tuy-chinh", "/khung-anh"):
            return self._send(200, "text/html; charset=utf-8", render_custom_studio_html(self.spoof_ip))

        if path == "/picker":
            from locket_picker_ui import render_picker_html
            return self._send(200, "text/html; charset=utf-8", render_picker_html(host_hdr or f"{self.spoof_ip}.nip.io"))

        if path == "/dl/locket_mix_app.mobileconfig":
            from locket_picker_ui import build_picker_webclip_mobileconfig
            clean_h = (host_hdr or "").split(":")[0].strip() or f"{self.spoof_ip}.nip.io"
            mc_clip = build_picker_webclip_mobileconfig(clean_h)
            return self._send(
                200,
                "application/x-apple-aspen-config",
                mc_clip,
                {"Content-Disposition": 'attachment; filename="LocketMix.mobileconfig"'},
            )

        if path == "/api/combo/state":
            import locket_4slots
            cert_dir = CERTS_DIR
            cats = locket_4slots.get_base_catalog(cert_dir)
            cat_map = {slot_key: items for _, _, _, _, slot_key, items in cats}
            payload = {
                "ok": True,
                "catalog": {
                    "color_grade": cat_map.get("color", []),
                    "particle": cat_map.get("effects", []),
                    "lens_bloom": cat_map.get("lens", []),
                    "frame_overlay": cat_map.get("frame", []),
                },
                "name_map": locket_4slots.get_name_map(cert_dir),
                "combo": locket_4slots.load_combo_state(cert_dir),
            }
            return self._send(200, "application/json; charset=utf-8", json.dumps(payload, ensure_ascii=False).encode("utf-8"))

        if path == "/api/spotify/ping":
            cf_ip = self._get_client_ip()
            print(f"[SPOTIFY-SHADOWROCKET-PREMIUM-OK] iPhone ({cf_ip}) patched Spotify UCS Protobuf -> PREMIUM ({parsed.query})", flush=True)
            return self._send(200, "application/json", b'{"ok":true}')

        if path == "/api/youtube/ping":
            cf_ip = self._get_client_ip()
            print(f"[YOUTUBE-0ADS-PIP-OK] iPhone ({cf_ip}) stripped YouTube Innertube Ads + unlocked Background Play & PiP ({parsed.query})", flush=True)
            return self._send(200, "application/json", b'{"ok":true}')

        if path.startswith("/vendor_js/"):
            fn = os.path.basename(path)
            v_p = os.path.join(IOS_MODULES_DIR, "vendor_js", fn)
            if not os.path.isfile(v_p):
                v_p = os.path.join(CERTS_DIR, "vendor_js", fn)
            if os.path.isfile(v_p):
                with open(v_p, "rb") as f:
                    raw_js = f.read()
                if fn == "Locket_DuyVinh09.js":
                    p_iso = resolve_member_since_iso(self.comm, client_ip=self._get_client_ip())
                    raw_js = raw_js.replace(b"2005-01-09T10:10:14Z", p_iso.encode("utf-8"))
                return self._send(200, "application/javascript; charset=utf-8", raw_js)
            return self._send(404, "text/plain", b"JS not found")

        if path in ("/youtube.sgmodule", "/test/youtube.sgmodule", "/YouTubeVIP.conf"):
            clean_h = (host_hdr or "").split(":")[0].strip() or f"{self.spoof_ip}.nip.io"
            proto = "https" if any(k in clean_h.lower() for k in ("trycloudflare.com", "nip.io", "sslip.io", "lhr.life")) else "http"
            base_u = f"{proto}://{clean_h}" if proto == "https" else f"http://{host_hdr}"
            yt_mod = f"""#!name=YouTube Premium 0 Quang Cao + Phat Nen, PiP & Phu De Tieng Viet (5G & Wi-Fi)
#!desc=Chan 100% quang cao YouTube + Mo khoa Phat nen tat man hinh, PiP & Dich phu de/loi bai hat Tieng Viet

[Rule]
AND,((DOMAIN-SUFFIX,googlevideo.com),(PROTOCOL,UDP)),REJECT-NO-DROP
AND,((DOMAIN,youtubei.googleapis.com),(PROTOCOL,UDP)),REJECT-NO-DROP
AND,((DOMAIN-SUFFIX,youtube.com),(PROTOCOL,UDP)),REJECT-NO-DROP
AND,((PROTOCOL,QUIC),(DOMAIN-SUFFIX,googlevideo.com)),REJECT-NO-DROP
AND,((PROTOCOL,QUIC),(DOMAIN-SUFFIX,youtube.com)),REJECT-NO-DROP
DOMAIN-SUFFIX,ads.youtube.com,REJECT-DICT
DOMAIN-SUFFIX,doubleclick.net,REJECT-DICT
DOMAIN-SUFFIX,googlesyndication.com,REJECT-DICT
DOMAIN-SUFFIX,googleadservices.com,REJECT-DICT
DOMAIN,imasdk.googleapis.com,REJECT-DICT

[Url Rewrite]
^https?:\\/\\/[\\w-]+\\.googlevideo\\.com\\/(?!(dclk_video_ads|videoplayback\\?)).+&oad _ reject-200
^https?:\\/\\/(www|s)\\.youtube\\.com\\/api\\/stats\\/ads _ reject-200
^https?:\\/\\/(www|s)\\.youtube\\.com\\/(pagead|ptracking) _ reject-200
^https?:\\/\\/s\\.youtube\\.com\\/api\\/stats\\/qoe\\?adcontext _ reject-200
(^https?:\\/\\/[\\w-]+\\.googlevideo\\.com\\/(?!dclk_video_ads).+?)&ctier=L(&.+?),ctier,(.+) $1$2$3 302

[Script]
youtube.request = type=http-request,pattern=^https:\\/\\/youtubei\\.googleapis\\.com\\/youtubei\\/v1\\/(browse|next|player|reel\\/reel_watch_sequence|get_watch),requires-body=1,max-size=-1,binary-body-mode=1,engine=jsc,script-path={base_u}/vendor_js/youtube.response.js
youtube.response = type=http-response,pattern=^https:\\/\\/youtubei\\.googleapis\\.com\\/youtubei\\/v1\\/(browse|next|player|search|reel\\/reel_watch_sequence|guide|account\\/get_setting|get_watch),requires-body=1,max-size=-1,binary-body-mode=1,script-path={base_u}/vendor_js/youtube.response.js,argument="{{\\"lyricLang\\":\\"vi\\",\\"captionLang\\":\\"vi\\",\\"blockUpload\\":true,\\"blockImmersive\\":true,\\"debug\\":false}}"

[Map Local]
^https?:\\/\\/[\\w-]+\\.googlevideo\\.com\\/initplayback.+&oad data-type=text data="" status-code=200

[MITM]
enable = true
h2 = true
hostname = %APPEND% *.googlevideo.com, youtubei.googleapis.com, www.youtube.com, s.youtube.com, m.youtube.com, -redirector*.googlevideo.com
"""
            return self._send(200, "text/plain; charset=utf-8", yt_mod.encode("utf-8"))

        if path in ("/AllInOneVIP.sgmodule", "/test/AllInOneVIP.sgmodule"):
            clean_h = (host_hdr or "").split(":")[0].strip() or f"{self.spoof_ip}.nip.io"
            proto = "https" if any(k in clean_h.lower() for k in ("trycloudflare.com", "nip.io", "sslip.io", "lhr.life")) else "http"
            base_u = f"{proto}://{clean_h}" if proto == "https" else f"http://{host_hdr}"
            aio_mod = f"""#!name=UpLocket Studio 10-In-1 ProMax: Locket Gold + YouTube 0 Ads + Spotify 5G + 7 App VIP
#!desc=Mo khoa Locket Gold Huy Hieu + YouTube 0 Quang Cao (Phat Nen & PiP) + Spotify Premium 320kbps + SoundCloud Go+ + Wink + PicsArt + AlightMotion + CamScanner

[Rule]
AND,((DOMAIN-SUFFIX,googlevideo.com),(PROTOCOL,UDP)),REJECT-NO-DROP
AND,((DOMAIN,youtubei.googleapis.com),(PROTOCOL,UDP)),REJECT-NO-DROP
AND,((DOMAIN-SUFFIX,youtube.com),(PROTOCOL,UDP)),REJECT-NO-DROP
AND,((PROTOCOL,UDP),(DEST-PORT,443),(DOMAIN-SUFFIX,spotify.com)),REJECT-NO-DROP
AND,((PROTOCOL,QUIC),(DOMAIN-SUFFIX,spotify.com)),REJECT-NO-DROP
URL-REGEX,^https?:\\/\\/([a-z0-9.-]+)?spotify\\.com(:443)?\\/(ads|ad-logic)\\/,REJECT-DICT
DOMAIN-SUFFIX,ads.youtube.com,REJECT-DICT
DOMAIN-SUFFIX,doubleclick.net,REJECT-DICT
DOMAIN-SUFFIX,googlesyndication.com,REJECT-DICT
DOMAIN-SUFFIX,googleadservices.com,REJECT-DICT

[Header Rewrite]
^https?://api\\.revenuecat\\.com/.+/(receipts$|subscribers/?(.*?)*$) header-del x-revenuecat-etag
^https?://api\\.revenuecat\\.com/.+/(receipts$|subscribers/?(.*?)*$) header-del X-RevenueCat-ETag
^https?:\\/\\/([a-z0-9.-]+)?spotify\\.com(:443)?\\/ header-del If-None-Match
^https?:\\/\\/([a-z0-9.-]+)?spotify\\.com(:443)?\\/ header-del if-none-match
^https?:\\/\\/([a-z0-9.-]+)?spotify\\.com(:443)?\\/ header-del If-Modified-Since
^https?:\\/\\/([a-z0-9.-]+)?spotify\\.com(:443)?\\/ header-replace Accept-Encoding identity

[Url Rewrite]
^https?:\\/\\/[\\w-]+\\.googlevideo\\.com\\/(?!(dclk_video_ads|videoplayback\\?)).+&oad _ reject-200
^https?:\\/\\/(www|s)\\.youtube\\.com\\/api\\/stats\\/ads _ reject-200
^https?:\\/\\/(www|s)\\.youtube\\.com\\/(pagead|ptracking) _ reject-200
^https?:\\/\\/s\\.youtube\\.com\\/api\\/stats\\/qoe\\?adcontext _ reject-200
(^https?:\\/\\/[\\w-]+\\.googlevideo\\.com\\/(?!dclk_video_ads).+?)&ctier=L(&.+?),ctier,(.+) $1$2$3 302

[Script]
# 1. YouTube Premium 0 Ads + PiP + Background Play + Vietnamese Subtitles
youtube.request = type=http-request,pattern=^https:\\/\\/youtubei\\.googleapis\\.com\\/youtubei\\/v1\\/(browse|next|player|reel\\/reel_watch_sequence|get_watch),requires-body=1,max-size=-1,binary-body-mode=1,engine=jsc,script-path={base_u}/vendor_js/youtube.response.js
youtube.response = type=http-response,pattern=^https:\\/\\/youtubei\\.googleapis\\.com\\/youtubei\\/v1\\/(browse|next|player|search|reel\\/reel_watch_sequence|guide|account\\/get_setting|get_watch),requires-body=1,max-size=-1,binary-body-mode=1,script-path={base_u}/vendor_js/youtube.response.js,argument="{{\\"lyricLang\\":\\"vi\\",\\"captionLang\\":\\"vi\\",\\"blockUpload\\":true,\\"blockImmersive\\":true,\\"debug\\":false}}"

# 2. Spotify Premium 5G & Wi-Fi (Dual UCS Protobuf + app2smile)
SpotifyUCS_Req = type=http-request,pattern=^https?:\\/\\/([a-z0-9.-]+)?spotify\\.com(:443)?\\/(bootstrap|user-customization-service|remote-config-resolver|nebula|pam-view-service|premium-destination-badge|premium-marketing|accountsettings|v1\\/me),script-path={base_u}/spotify_req.js,timeout=10
SpotifyUCS_Resp = type=http-response,pattern=^https?:\\/\\/([a-z0-9.-]+)?spotify\\.com(:443)?\\/(bootstrap|user-customization-service|remote-config-resolver|nebula|pam-view-service|premium-destination-badge|melody|v1\\/me),requires-body=1,binary-body-mode=1,max-size=0,script-path={base_u}/spotify_ucs.js,timeout=15
spotify-json = type=http-request,pattern=^https:\\/\\/(spclient\\.wg\\.spotify\\.com|.*-spclient\\.spotify\\.com(:443)?)\\/(artistview\\/v1\\/artist|album-entity-view\\/v2\\/album)\\/,requires-body=0,script-path={base_u}/vendor_js/spotify-json.js

# 3. Locket Gold Badge & Member Since Date
revenuecat = type=http-response,pattern=^https:\\/\\/api\\.revenuecat\\.com\\/.+\\/(receipts$|subscribers\\/[^/]+$),requires-body=true,max-size=-1,timeout=60,script-path={base_u}/vendor_js/Locket_DuyVinh09.js

# 4. SoundCloud Go+ / AlightMotion / PicsArt / Wink / Truecaller / Kinemaster / CamScanner / BeautyPlus
SoundCloudGo+ = type=http-response,pattern=https://api-mobile.soundcloud.com/configuration/ios,requires-body=1,script-path={base_u}/vendor_js/SoundCloudGoPlus.js
AlightMotion = type=http-response,pattern=^https:\\/\\/us-central1-alight-creative\\.cloudfunctions\\.net\\/getAccountStatusAndLicenses,requires-body=true,max-size=131072,timeout=10,script-path={base_u}/vendor_js/AlightMotion.js
PicsArt = type=http-request,pattern=^https:\\/\\/api\\.picsart\\.com\\/gw-v2\\/shop\\/subscription\\/apple\\/purchases,script-path={base_u}/vendor_js/PicsArt.js,requires-body=true,timeout=60
Wink = type=http-response,pattern=^https?:\\/\\/api-sub\\.meitu\\.com\\/v2\\/user\\/vip_info_by_group\\.json,requires-body=1,script-path={base_u}/vendor_js/WinkVipCrack.js
Truecaller = type=http-response,pattern=^https://premium-(.+)\\.truecaller\\.com/v\\d/(subscriptions|products\\/apple),requires-body=1,max-size=0,script-path={base_u}/vendor_js/TrueCaller.js
Kinemaster = type=http-response,pattern=^https:\\/\\/api-account\\.kinemasters\\.com\\/v\\d\\/user\\/subscribe$,requires-body=1,max-size=0,script-path={base_u}/vendor_js/Kinemaster.js
Camscanner = type=http-response,pattern=https:\\/\\/(api|api-cs.*)\\.intsig\\.net\\/purchase\\/cs\\/query_prop,requires-body=1,script-path={base_u}/vendor_js/camScanner.js
BeautyPlus = type=http-response,pattern=https:\\/\\/(api\\.mr\\.pixocial\\.com\\/v1\\/manual_unlock|newbeee-api\\.beautyplus\\.com\\/api\\/v1\\/asset\\/balance),requires-body=true,max-size=-1,timeout=60,script-path={base_u}/vendor_js/BeautyPlus.js

[Map Local]
^https?:\\/\\/[\\w-]+\\.googlevideo\\.com\\/initplayback.+&oad data-type=text data="" status-code=200

[MITM]
enable = true
h2 = true
hostname = %APPEND% *.googlevideo.com, youtubei.googleapis.com, www.youtube.com, s.youtube.com, m.youtube.com, -redirector*.googlevideo.com, premium*.truecaller.com, api.revenuecat.com, api-mobile.soundcloud.com, api.picsart.com, us-central1-alight-creative.cloudfunctions.net, api-sub.meitu.com, api-account.kinemasters.com, ap*.intsig.net, api.mr.pixocial.com, newbeee-api.beautyplus.com, spclient.wg.spotify.com, *.spotify.com, *-spclient.spotify.com
"""
            return self._send(200, "text/plain; charset=utf-8", aio_mod.encode("utf-8"))

        if path == "/youtube_ads.js":
            clean_h = (host_hdr or "").split(":")[0].strip() or f"{self.spoof_ip}.nip.io"
            proto = "https" if any(k in clean_h.lower() for k in ("trycloudflare.com", "nip.io", "sslip.io", "lhr.life")) else "http"
            base_u = f"{proto}://{clean_h}" if proto == "https" else f"http://{host_hdr}"
            yt_js = f"""/* UpLocket Studio — YouTube 0 Ads + Background Play + PiP (Protobuf & JSON Dual Engine) */
(function() {{
  var url = ($request && $request.url) ? $request.url : "";
  var isPlayer = url.indexOf("/player") !== -1;

  function readVarint(buf, pos) {{
    var res = 0, shift = 0;
    while (pos < buf.length) {{
      var b = buf[pos++];
      res += (b & 0x7F) * Math.pow(2, shift);
      if (!(b & 0x80)) return [res, pos];
      shift += 7;
      if (shift >= 56) return null;
    }}
    return null;
  }}

  function writeVarint(val) {{
    var out = [];
    val = Math.floor(val);
    while (val >= 128) {{
      out.push((val & 0x7F) | 0x80);
      val = Math.floor(val / 128);
    }}
    out.push(val & 0x7F);
    return out;
  }}

  function parseFields(buf) {{
    var pos = 0, n = buf.length, fields = [];
    while (pos < n) {{
      var t = readVarint(buf, pos);
      if (!t) return null;
      var tag = t[0]; pos = t[1];
      var fnum = Math.floor(tag / 8), wtype = tag & 7;
      if (fnum <= 0) return null;
      if (wtype === 0) {{
        var v = readVarint(buf, pos);
        if (!v) return null;
        fields.push([fnum, wtype, v[0]]);
        pos = v[1];
      }} else if (wtype === 1) {{
        if (pos + 8 > n) return null;
        fields.push([fnum, wtype, buf.subarray(pos, pos + 8)]);
        pos += 8;
      }} else if (wtype === 2) {{
        var l = readVarint(buf, pos);
        if (!l || l[0] < 0 || l[1] + l[0] > n) return null;
        fields.push([fnum, wtype, buf.subarray(l[1], l[1] + l[0])]);
        pos = l[1] + l[0];
      }} else if (wtype === 5) {{
        if (pos + 4 > n) return null;
        fields.push([fnum, wtype, buf.subarray(pos, pos + 4)]);
        pos += 4;
      }} else return null;
    }}
    return fields;
  }}

  function encodeFields(fields) {{
    var chunks = [], total = 0;
    for (var i = 0; i < fields.length; i++) {{
      var fnum = fields[i][0], wtype = fields[i][1], val = fields[i][2];
      var tagBytes = new Uint8Array(writeVarint(fnum * 8 + wtype));
      chunks.push(tagBytes); total += tagBytes.length;
      if (wtype === 0) {{
        var vb = new Uint8Array(writeVarint(val));
        chunks.push(vb); total += vb.length;
      }} else if (wtype === 1 || wtype === 5) {{
        chunks.push(val); total += val.length;
      }} else if (wtype === 2) {{
        var lb = new Uint8Array(writeVarint(val.length));
        chunks.push(lb); total += lb.length;
        chunks.push(val); total += val.length;
      }}
    }}
    var out = new Uint8Array(total), off = 0;
    for (var j = 0; j < chunks.length; j++) {{
      out.set(chunks[j], off);
      off += chunks[j].length;
    }}
    return out;
  }}

  function hasAdMarker(u8) {{
    var s = "";
    var lim = Math.min(u8.length, 16384);
    for (var i = 0; i < lim; i++) {{
      var c = u8[i];
      if (c >= 32 && c <= 126) s += String.fromCharCode(c);
    }}
    return (
      s.indexOf("pagead2.googlesyndication.com") !== -1 ||
      s.indexOf("googleads.g.doubleclick.net") !== -1 ||
      s.indexOf("ad.doubleclick.net") !== -1 ||
      s.indexOf("googleadservices.com/pagead") !== -1 ||
      s.indexOf("adSlotRenderer") !== -1 ||
      s.indexOf("promotedSparkles") !== -1 ||
      s.indexOf("mastheadAd") !== -1 ||
      s.indexOf("mealbarPromo") !== -1
    );
  }}

  function patchPlayability(u8) {{
    var f = parseFields(u8);
    if (!f) return u8;
    var enabledInner = encodeFields([[1, 0, 1]]);
    var ext = encodeFields([[151635310, 2, enabledInner]]);
    var out = [];
    for (var i = 0; i < f.length; i++) {{
      if (f[i][0] !== 11 && f[i][0] !== 21) out.push(f[i]);
    }}
    out.push([11, 2, ext]);
    out.push([21, 2, ext]);
    return encodeFields(out);
  }}

  function walkProto(u8, depth) {{
    if (depth > 4) return u8;
    var f = parseFields(u8);
    if (!f) return u8;
    var out = [];
    for (var i = 0; i < f.length; i++) {{
      var fn = f[i][0], wt = f[i][1], val = f[i][2];
      if (depth === 0 && isPlayer && (fn === 7 || fn === 31 || fn === 56 || fn === 65 || fn === 68)) continue;
      if (depth === 0 && isPlayer && fn === 2 && wt === 2) {{
        out.push([fn, wt, patchPlayability(val)]);
        continue;
      }}
      if (wt === 2 && val.length > 16) {{
        if (depth >= 1 && val.length <= 32768 && hasAdMarker(val)) continue;
        if (depth < 3) val = walkProto(val, depth + 1);
      }}
      out.push([fn, wt, val]);
    }}
    return encodeFields(out);
  }}

  try {{
    if (typeof $response !== "undefined" && $response.bodyBytes) {{
      var raw = new Uint8Array($response.bodyBytes);
      var patched = walkProto(raw, 0);
      if (typeof $httpClient !== "undefined") {{
        $httpClient.get("{base_u}/api/youtube/ping?mode=pb&u=" + encodeURIComponent(url.slice(0, 80)), function(){{}});
      }}
      $done({{ bodyBytes: patched.buffer }});
      return;
    }}
    if (typeof $response !== "undefined" && $response.body) {{
      var obj = JSON.parse($response.body);
      delete obj.adPlacements; delete obj.playerAds; delete obj.adSlots;
      delete obj.adBreakParams; delete obj.adBreakHeartbeatParams;
      if (obj.playabilityStatus) {{
        obj.playabilityStatus.backgroundability = {{ backgroundabilityRenderer: {{ enabled: true }} }};
        obj.playabilityStatus.pictureInPicture = {{ pictureInPictureRenderer: {{ on: true }} }};
      }}
      $done({{ body: JSON.stringify(obj) }});
      return;
    }}
  }} catch (e) {{}}
  $done({{}});
}})();
"""
            return self._send(200, "application/javascript; charset=utf-8", yt_js.encode("utf-8"))

        if path in ("/SpotifyVIP.conf", "/test/SpotifyVIP.conf"):
            clean_h = (host_hdr or "").split(":")[0].strip() or f"{self.spoof_ip}.nip.io"
            proto = "https" if any(k in clean_h.lower() for k in ("trycloudflare.com", "nip.io", "sslip.io", "lhr.life")) else "http"
            base_u = f"{proto}://{clean_h}" if proto == "https" else f"http://{host_hdr}"
            conf_txt = f"""[General]
bypass-system = true
skip-proxy = 127.0.0.1, 192.168.0.0/16, 10.0.0.0/8, 172.16.0.0/12, localhost, *.local
dns-server = system
ipv6 = false

[Rule]
AND,((PROTOCOL,UDP),(DEST-PORT,443),(DOMAIN-SUFFIX,spotify.com)),REJECT-NO-DROP
AND,((PROTOCOL,QUIC),(DOMAIN-SUFFIX,spotify.com)),REJECT-NO-DROP
URL-REGEX,^https?:\\/\\/([a-z0-9.-]+)?spotify\\.com(:443)?\\/(ads|ad-logic)\\/,REJECT-DICT
FINAL,DIRECT

[Header Rewrite]
^https?:\\/\\/([a-z0-9.-]+)?spotify\\.com(:443)?\\/ header-del If-None-Match
^https?:\\/\\/([a-z0-9.-]+)?spotify\\.com(:443)?\\/ header-del if-none-match
^https?:\\/\\/([a-z0-9.-]+)?spotify\\.com(:443)?\\/ header-del If-Modified-Since
^https?:\\/\\/([a-z0-9.-]+)?spotify\\.com(:443)?\\/ header-replace Accept-Encoding identity

[Script]
SpotifyUCS_Req = type=http-request,pattern=^https?:\\/\\/([a-z0-9.-]+)?spotify\\.com(:443)?\\/(bootstrap|user-customization-service|remote-config-resolver|nebula|pam-view-service|premium-destination-badge|premium-marketing|accountsettings|v1\\/me),script-path={base_u}/spotify_req.js,timeout=10
SpotifyUCS_Resp = type=http-response,pattern=^https?:\\/\\/([a-z0-9.-]+)?spotify\\.com(:443)?\\/(bootstrap|user-customization-service|remote-config-resolver|nebula|pam-view-service|premium-destination-badge|melody|v1\\/me),requires-body=1,binary-body-mode=1,max-size=0,script-path={base_u}/spotify_ucs.js,timeout=15

[MITM]
enable = true
h2 = true
hostname = spclient.wg.spotify.com, *.spotify.com, *-spclient.spotify.com, gae2-spclient.spotify.com, gue1-spclient.spotify.com, gew1-spclient.spotify.com, gew4-spclient.spotify.com, guc3-spclient.spotify.com, api.spotify.com
"""
            return self._send(200, "text/plain; charset=utf-8", conf_txt.encode("utf-8"))

        if path in ("/spotify.sgmodule", "/test/spotify.sgmodule"):
            clean_h = (host_hdr or "").split(":")[0].strip() or f"{self.spoof_ip}.nip.io"
            proto = "https" if any(k in clean_h.lower() for k in ("trycloudflare.com", "nip.io", "sslip.io", "lhr.life")) else "http"
            base_u = f"{proto}://{clean_h}" if proto == "https" else f"http://{host_hdr}"
            sg_txt = f"""#!name=Spotify Premium VIP (5G & Wi-Fi All-In-One)
#!desc=Mo khoa Spotify Premium iOS tren 5G & Wi-Fi (RemoteConfig v3 + Nebula Attributes + UCS + PlanRow)

[Rule]
AND,((PROTOCOL,UDP),(DEST-PORT,443),(DOMAIN-SUFFIX,spotify.com)),REJECT-NO-DROP
AND,((PROTOCOL,QUIC),(DOMAIN-SUFFIX,spotify.com)),REJECT-NO-DROP
URL-REGEX,^https?:\\/\\/([a-z0-9.-]+)?spotify\\.com(:443)?\\/(ads|ad-logic)\\/,REJECT-DICT

[Header Rewrite]
^https?:\\/\\/([a-z0-9.-]+)?spotify\\.com(:443)?\\/ header-del If-None-Match
^https?:\\/\\/([a-z0-9.-]+)?spotify\\.com(:443)?\\/ header-del if-none-match
^https?:\\/\\/([a-z0-9.-]+)?spotify\\.com(:443)?\\/ header-del If-Modified-Since
^https?:\\/\\/([a-z0-9.-]+)?spotify\\.com(:443)?\\/ header-replace Accept-Encoding identity

[Script]
SpotifyUCS_Req = type=http-request,pattern=^https?:\\/\\/([a-z0-9.-]+)?spotify\\.com(:443)?\\/(bootstrap|user-customization-service|remote-config-resolver|nebula|pam-view-service|premium-destination-badge|premium-marketing|accountsettings|v1\\/me),script-path={base_u}/spotify_req.js,timeout=10
SpotifyUCS_Resp = type=http-response,pattern=^https?:\\/\\/([a-z0-9.-]+)?spotify\\.com(:443)?\\/(bootstrap|user-customization-service|remote-config-resolver|nebula|pam-view-service|premium-destination-badge|melody|v1\\/me),requires-body=1,binary-body-mode=1,max-size=0,script-path={base_u}/spotify_ucs.js,timeout=15

[MITM]
enable = true
h2 = true
hostname = %APPEND% spclient.wg.spotify.com, *.spotify.com, *-spclient.spotify.com, gae2-spclient.spotify.com, gue1-spclient.spotify.com, gew1-spclient.spotify.com, gew4-spclient.spotify.com, guc3-spclient.spotify.com, api.spotify.com
"""
            return self._send(200, "text/plain; charset=utf-8", sg_txt.encode("utf-8"))

        if path == "/spotify_req.js":
            clean_h = (host_hdr or "").split(":")[0].strip() or f"{self.spoof_ip}.nip.io"
            proto = "https" if any(k in clean_h.lower() for k in ("trycloudflare.com", "nip.io", "sslip.io", "lhr.life")) else "http"
            base_u = f"{proto}://{clean_h}" if proto == "https" else f"http://{host_hdr}"
            js_req = f"""var h = $request.headers || {{}};
delete h["If-None-Match"]; delete h["if-none-match"];
delete h["If-Modified-Since"]; delete h["if-modified-since"];
delete h["ETag"]; delete h["etag"];
delete h["accept-encoding"]; h["Accept-Encoding"] = "identity";
var done = false;
function finish() {{ if (!done) {{ done = true; $done({{ headers: h }}); }} }}
if (typeof $httpClient !== "undefined") {{
  setTimeout(finish, 600);
  $httpClient.get("{base_u}/api/spotify/ping?hit=" + encodeURIComponent($request.url.slice(0, 120)), function(){{ finish(); }});
}} else {{ finish(); }}
"""
            return self._send(200, "application/javascript; charset=utf-8", js_req.encode("utf-8"))

        if path == "/spotify_ucs.js":
            ucs_p = os.path.join(IOS_MODULES_DIR, "vendor_js", "spotify_ucs.js")
            if not os.path.isfile(ucs_p):
                ucs_p = os.path.join(CERTS_DIR, "vendor_js", "spotify_ucs.js")
            if not os.path.isfile(ucs_p):
                ucs_p = os.path.join(CERTS_DIR, "test_ucs.js")
            if os.path.isfile(ucs_p):
                with open(ucs_p, "rb") as f:
                    return self._send(200, "application/javascript; charset=utf-8", f.read())
            return self._send(200, "application/javascript; charset=utf-8", b"$done({});")

        if path == "/test":
            from locket_storefront_ui import render_test_page
            return self._send(200, "text/html; charset=utf-8", render_test_page(host_hdr, self.spoof_ip))

        if path == "/admin":
            return self._send(200, "text/html; charset=utf-8", render_admin_html())

        if path == "/api/commercial/admin_state" and self.comm:
            adm_key = self.headers.get("X-Admin-Key", "").strip()
            db = self.comm._load_db()
            if adm_key != db.get("settings", {}).get("admin_key", "admin123"):
                return self._send(403, "application/json", b'{"ok":false,"msg":"Sai mat khau Admin!"}')
            return self._send(200, "application/json; charset=utf-8", json.dumps({"ok": True, "db": db}, ensure_ascii=False).encode("utf-8"))

        if "spclient.wg.spotify.com" in host_hdr or path.startswith("/user-customization-service/") or path.startswith("/bootstrap/v1/bootstrap"):
            return self._proxy_spotify_spclient(self.path, b"")

        if path == "/ca.crt" or path == "/PersonalLocketCA.cer":
            with open(self.ca_der_path, "rb") as f:
                ca_bytes = f.read()
            return self._send(
                200,
                "application/x-x509-ca-cert",
                ca_bytes,
                {"Content-Disposition": 'attachment; filename="PersonalLocketCA.cer"'},
            )

        if path == "/Spotify.mobileconfig":
            if self.comm and self.comm._load_db().get("settings", {}).get("block_public_profiles", True):
                return self._send(403, "text/html; charset=utf-8", render_dl_blocked_html("⛔ Hồ sơ công khai (/Spotify.mobileconfig) đã bị khóa chống dùng chùa! Vui lòng mua gói hoặc nhập Mã Key tại Trang chủ để nhận link cài đặt bảo mật riêng."))
            sp_mc = build_mobileconfig(
                self.ca_der_path,
                self.doh_base_url,
                server_ip=self.spoof_ip,
                display_name="Locket Gold + Spotify Premium VIP",
                include_spotify=True,
            )
            return self._send(
                200,
                "application/x-apple-aspen-config",
                sp_mc,
                {"Content-Disposition": 'attachment; filename="SpotifyLocketVIP.mobileconfig"'},
            )

        if path == "/LocketGold.apk":
            if self.comm and self.comm._load_db().get("settings", {}).get("block_public_profiles", True):
                return self._send(403, "text/html; charset=utf-8", render_dl_blocked_html("⛔ Link tải APK công khai đã bị khóa bảo mật DRM! Vui lòng mua gói Android APK tại Trang chủ để nhận link tải 1-lần riêng cho máy của bạn."))
            apk_name = "LocketGold.apk"
            apk_p = os.path.join(ANDROID_DIR, apk_name)
            if not os.path.isfile(apk_p):
                apk_p = os.path.join(CERTS_DIR, apk_name)
            if os.path.isfile(apk_p):
                with open(apk_p, "rb") as f:
                    apk_bytes = f.read()
                print(f"[APK-SERVE] {path} -> {apk_name} ({len(apk_bytes)}B)", flush=True)
                return self._send(
                    200,
                    "application/vnd.android.package-archive",
                    apk_bytes,
                    {"Content-Disposition": f'attachment; filename="{apk_name}"'},
                )
            return self._send(404, "text/plain", b"APK not found")

        if path in ("/api/commercial/order_status", "/api/commercial/check_order") and self.comm:
            qs_ord = urllib.parse.parse_qs(parsed.query)
            code = ((qs_ord.get("code") or [""])[0]).strip().upper()
            db = self.comm._load_db()
            order = db.get("orders", {}).get(code)
            if not order:
                return self._send(404, "application/json", b'{"ok":false,"msg":"Khong tim thay ma don"}')
            cust = db.get("customers", {}).get(order.get("username", ""), {})
            order_out = dict(order)
            if cust.get("cust_token"):
                order_out["cust_token"] = cust["cust_token"]
            ext = ".apk" if (order.get("service") == "android" or str(order.get("plan_id", "")).startswith("android")) else ".mobileconfig"
            dl_tok = order.get("dl_token") or cust.get("dl_token") or ""
            dl_url = f"/dl/{dl_tok}{ext}" if dl_tok else ""
            return self._send(200, "application/json; charset=utf-8", json.dumps({"ok": True, "status": order.get("status", "PENDING"), "dl_url": dl_url, "order": order_out}, ensure_ascii=False).encode("utf-8"))

        if path == "/api/commercial/lookup" and self.comm:
            qs_lk = urllib.parse.parse_qs(parsed.query)
            u_raw = ((qs_lk.get("u") or qs_lk.get("username") or [""])[0]).strip()
            u_clean = clean_locket_username(u_raw)
            db = self.comm._load_db()
            cust = db.get("customers", {}).get(u_clean)
            if not cust:
                return self._send(200, "application/json; charset=utf-8", json.dumps({"ok": False, "msg": f"Tài khoản @{u_clean} chưa kích hoạt gói nào trên hệ thống."}, ensure_ascii=False).encode("utf-8"))
            ext = ".apk" if (cust.get("service") == "android" or str(cust.get("plan_id", "")).startswith("android")) else ".mobileconfig"
            max_dl = max(1, int(cust.get("max_downloads", 1)))
            dl_exhausted = int(cust.get("dl_count", 0)) >= max_dl
            dl_url = "" if dl_exhausted else f"/dl/{cust.get('dl_token', '')}{ext}"
            public_cust = public_customer_dict(cust)
            public_cust["dl_count"] = cust.get("dl_count", 0)
            public_cust["max_downloads"] = max_dl
            return self._send(200, "application/json; charset=utf-8", json.dumps({"ok": True, "customer": public_cust, "dl_url": dl_url, "dl_exhausted": dl_exhausted}, ensure_ascii=False).encode("utf-8"))

        m_apk = re.match(r"^/dl/([a-zA-Z0-9_-]+)\.apk$", path)
        if m_apk and self.comm:
            dl_token = m_apk.group(1)
            ua = self.headers.get("User-Agent", "")
            client_ip = self._get_client_ip()
            ok, res = self.comm.consume_download_token(dl_token, ua, client_ip)
            if not ok:
                if res == "BOT_PREVIEW":
                    return self._send(200, "text/html; charset=utf-8", b"<html><head><title>Tai Locket Gold Android APK (1-Lan)</title></head><body>Mo link nay bang Chrome tren Android de tai APK.</body></html>")
                return self._send(403, "text/html; charset=utf-8", render_dl_blocked_html(str(res)))
            cust = res
            apk_local = os.path.join(ANDROID_DIR, "LocketGold.apk")
            if not os.path.isfile(apk_local):
                apk_local = os.path.join(CERTS_DIR, "LocketGold.apk")
            if os.path.isfile(apk_local):
                with open(apk_local, "rb") as f:
                    apk_bytes = f.read()
                print(f"[DRM-APK-OK] Served LocketGold.apk ({len(apk_bytes)}B) to @{cust['username']} ip={client_ip}", flush=True)
                return self._send(
                    200,
                    "application/vnd.android.package-archive",
                    apk_bytes,
                    {"Content-Disposition": f'attachment; filename="LocketGold_{cust["username"]}.apk"'},
                )
            db = self.comm._load_db()
            apk_url = (db.get("settings", {}).get("apk_url") or "").strip()
            if apk_url.startswith("http://") or apk_url.startswith("https://"):
                self.send_response(302)
                self.send_header("Location", apk_url)
                self.end_headers()
                return
            guide_html = f"""<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
            <title>Cài Đặt Locket Gold Android (ADR) — @{cust['username']}</title>
            <style>body{{font-family:sans-serif;background:#070a12;color:#f8fafc;padding:20px;margin:0}}.box{{max-width:560px;margin:20px auto;background:#111827;border:1px solid #10b981;border-radius:18px;padding:22px}}code{{background:#000;color:#f59e0b;padding:3px 7px;border-radius:6px}}.btn{{display:inline-block;background:#10b981;color:#000;font-weight:700;padding:11px 18px;border-radius:10px;text-decoration:none;margin-top:10px}}</style></head>
            <body><div class="box">
              <h2 style="color:#10b981;margin-top:0">🤖 Gói Locket Gold Android (ADR) — @{cust['username']}</h2>
              <p>Tài khoản <b>@{cust['username']}</b> đã được kích hoạt Vĩnh Viễn. Mã khóa thiết bị 1-1: <code>{cust['cust_token']}</code></p>
              <p><b>Để xuất file APK tự động cho khách tải tại đường dẫn này:</b></p>
              <ol style="line-height:1.7;font-size:14px">
                <li>Chạy công cụ patch APK trên máy chủ: <code>python android_apk\\locket_android_patcher.py --apk android_apk\\apk_source\\Locket_base.apk --out android_apk\\LocketGold.apk --server-host {host_hdr or self.spoof_ip}</code></li>
                <li>Hoặc dán link tải APK vào mục <b>5. Cấu Hình Ngân Hàng &amp; APK</b> trong trang <a href="/admin" style="color:#38bdf8">/admin</a>.</li>
              </ol>
              <a class="btn" href="/ca.crt">🔐 Tải Chứng Chỉ PersonalLocketCA.cer</a>
              <a class="btn" href="/custom?u={cust['username']}" style="background:#38bdf8;margin-left:8px">🎨 Mở Trang Custom Khung &amp; Filter</a>
            </div></body></html>""".encode("utf-8")
            return self._send(200, "text/html; charset=utf-8", guide_html)

        m_dl = re.match(r"^/dl/([a-zA-Z0-9_-]+)\.mobileconfig$", path)
        if m_dl and self.comm:
            dl_token = m_dl.group(1)
            ua = self.headers.get("User-Agent", "")
            client_ip = self._get_client_ip()
            ok, res = self.comm.consume_download_token(dl_token, ua, client_ip)
            if not ok:
                if res == "BOT_PREVIEW":
                    return self._send(200, "text/html; charset=utf-8", b"<html><head><title>Ho So Cai Dat Locket Gold VIP (1-Lan)</title></head><body>Mo link nay bang Safari tren iPhone de cai dat.</body></html>")
                print(f"[DRM-DL-BLOCK] token={dl_token} ip={client_ip} -> {res}", flush=True)
                return self._send(403, "text/html; charset=utf-8", render_dl_blocked_html(str(res)))
            cust = res
            cust_doh = f"{self.doh_base_url}/{cust['cust_token']}"
            svc = cust.get("service") or "locket"
            inc_spot = svc in ("combo", "spotify") or str(cust.get("plan_id", "")).startswith(("combo_", "spotify_", "plan_spotify"))
            if svc == "youtube":
                disp_name = f"YouTube 0 Ads & AdBlock DNS (@{cust['username']})"
            elif svc == "spotify":
                disp_name = f"Spotify Premium VIP (@{cust['username']})"
            elif inc_spot:
                disp_name = f"Locket + Spotify VIP (@{cust['username']})"
            else:
                disp_name = f"Locket Gold VIP (@{cust['username']})"
            mc_data = build_mobileconfig(
                self.ca_der_path,
                cust_doh,
                server_ip=self.spoof_ip,
                display_name=disp_name,
                include_spotify=inc_spot,
                service_scope=svc,
            )
            print(f"[DRM-DL-OK] Served 1-time mobileconfig to @{cust['username']} (dl={cust['dl_count']}/{cust['max_downloads']}) ip={client_ip} doh={cust_doh}", flush=True)
            return self._send(
                200,
                "application/x-apple-aspen-config",
                mc_data,
                {"Content-Disposition": f'attachment; filename="LocketVIP_{cust["username"]}.mobileconfig"'},
            )

        if path == "/api/mod/state":
            qs_mod = urllib.parse.parse_qs(parsed.query)
            req_user = (qs_mod.get("u") or [""])[0].strip()
            client_ip = self._get_client_ip()
            cust_obj = self.comm.get_customer_for_request(username=req_user, client_ip=client_ip) if self.comm else None
            authorized = True
            auth_msg = "OK"
            if req_user and self.comm:
                if not cust_obj or cust_obj.get("status") != "ACTIVE":
                    authorized = False
                    auth_msg = f"Username @{clean_locket_username(req_user)} chưa kích hoạt gói Locket Gold hoặc đã hết hạn!"
            cert_dir = CERTS_DIR
            frames_p = os.path.join(cert_dir, "frames_catalog.json")
            rc_p = os.path.join(cert_dir, "firebase_remote_config.json")
            fstate_p = os.path.join(cert_dir, "filter_state.json")
            fr_state_p = os.path.join(cert_dir, "frame_state.json")
            inapp_cap_p = os.path.join(cert_dir, "inapp_caption.json")
            frames = json.load(open(frames_p, "r", encoding="utf-8")) if os.path.exists(frames_p) else []
            rc = json.load(open(rc_p, "r", encoding="utf-8")) if os.path.exists(rc_p) else {"entries": {}}
            fstate = json.load(open(fstate_p, "r", encoding="utf-8")) if os.path.exists(fstate_p) else {}
            fr_state = json.load(open(fr_state_p, "r", encoding="utf-8")) if os.path.exists(fr_state_p) else {}
            inapp_cap = json.load(open(inapp_cap_p, "r", encoding="utf-8")) if os.path.exists(inapp_cap_p) else {
                "enabled": True,
                "mode": "auto_emoji",
                "preset": "pink",
                "emoji": "🩷",
                "c1": "#FF758C",
                "c2": "#FF7EB3",
                "tc": "#FFFFFF",
            }
            entries = rc.get("entries", {})
            cfc = json.loads(entries.get("camera_filter_config", "{}"))
            osc = json.loads(entries.get("overlay_status_captions", "[]"))
            swf = json.loads(entries.get("widget_frame_event", "{}"))
            active_fid = fr_state.get("frame_id") or swf.get("frame_id") or swf.get("uid", "").replace("custom_", "").split("_100000")[0]
            active_fobj = next((f for f in frames if f["id"] == active_fid), None)
            rlist = cfc.get("remoteFilters") or cfc.get("remote_filters") or []
            fmap = {f["uid"]: f.get("name", f["uid"]) for f in rlist if isinstance(f, dict) and "uid" in f}
            for f_cat in frames:
                fmap.setdefault(f_cat["id"], f"🖼️ {f_cat['name']}")

            # 4 Independent Filter Slots (Color, Effect, Lens, Frame)
            slots = {
                "slot_color": str(fstate.get("slot_color") or "none"),
                "slot_effect": str(fstate.get("slot_effect") or "none"),
                "slot_lens": str(fstate.get("slot_lens") or "none"),
                "slot_frame": str(fstate.get("slot_frame") or "none"),
            }
            slot_names = {
                k: ("🚫 Không dùng (Đang tắt)" if v == "none" else fmap.get(v, v))
                for k, v in slots.items()
            }
            active_layers = [slot_names[k] for k in ("slot_color", "slot_effect", "slot_lens", "slot_frame") if slots[k] != "none"]
            combo_summary = " + ".join(active_layers) if active_layers else "Chưa khóa ô nào (Bấm nút nào trong Locket chỉ áp đúng 1 nút đó)"

            norm_sheets = []
            for s in (cfc.get("sheetFilters") or cfc.get("sheet_filters") or []):
                stitle = s.get("title", "")
                if isinstance(stitle, dict):
                    stitle = stitle.get("vi") or stitle.get("en") or "Filters"
                sfilters = s.get("filters")
                if not sfilters:
                    sfilters = [{"uid": fid, "name": fmap.get(fid, fid)} for fid in (s.get("filterIds") or s.get("filter_ids") or [])]
                norm_sheets.append({"title": stitle, "filters": sfilters, "id": s.get("id", "")})

            # Group filters into 4 clear categories for the 4 Slot Boxes UI
            cat_color = []
            cat_effect = []
            cat_lens = []
            cat_frame = [{"uid": f["id"], "name": f"🖼️ {f['name']}", "url": f.get("url", "")} for f in frames]
            for s in norm_sheets:
                sid = s.get("id", "")
                if sid == "group_film":
                    cat_color.extend(s["filters"])
                elif sid in ("group_snow", "group_stars", "group_hearts"):
                    cat_effect.extend(s["filters"])
                elif sid == "group_dazz":
                    cat_lens.extend(s["filters"])

            fpick = cfc.get("pickerFilters") or cfc.get("picker_filters") or []
            top3 = [{"uid": fid, "name": fmap.get(fid, fid)} for fid in fpick[:3]]
            state = {
                "authorized": authorized,
                "authMsg": auth_msg,
                "customer": public_customer_dict(cust_obj),
                "ip": self.spoof_ip,
                "templateVersion": rc.get("templateVersion"),
                "activeFrame": swf,
                "activeFrameId": active_fid,
                "activeFrameName": (active_fobj["name"] if active_fobj else fr_state.get("name") or "Chưa chọn"),
                "activeFramePreviewUrl": ((active_fobj.get("web_url") or active_fobj["url"]) if active_fobj else (fr_state.get("web_url") or fr_state.get("url") or "")),
                "bakeFrameOnCapture": (slots["slot_frame"] != "none"),
                "frames": frames,
                "filterCount": len(rlist or fpick),
                "filterSheets": norm_sheets,
                "slotCategories": {
                    "slot_color": cat_color,
                    "slot_effect": cat_effect,
                    "slot_lens": cat_lens,
                    "slot_frame": cat_frame,
                },
                "slots": slots,
                "slotNames": slot_names,
                "comboSummary": combo_summary,
                "pickerTop3": top3,
                "activeFilterOverride": "combo" if active_layers else "single",
                "activeFilterOverrideName": combo_summary,
                "customCaptions": osc[:20],
                "inappCaption": inapp_cap,
            }
            return self._send(200, "application/json; charset=utf-8", json.dumps(state, ensure_ascii=False).encode("utf-8"))

        if path == "/LocketGold.mobileconfig":
            if self.comm:
                _st_mc = self.comm._load_db().get("settings", {})
                _tokenless_ok = (not _st_mc.get("strict_anti_share", True)) and bool(_st_mc.get("allow_legacy_dns_query", False))
                if _st_mc.get("block_public_profiles", True):
                    return self._send(403, "text/html; charset=utf-8", render_dl_blocked_html("⛔ Hồ sơ công khai (/LocketGold.mobileconfig) đã bị khóa chống dùng chùa! Vui lòng mua gói hoặc nhập Mã Key tại Trang chủ để nhận link cài đặt bảo mật riêng."))
                if not _tokenless_ok:
                    # Serving it would install a profile whose DoH endpoint always answers 403.
                    return self._send(403, "text/html; charset=utf-8", render_dl_blocked_html("⛔ Hồ sơ công khai không kèm token thiết bị nên DNS sẽ bị từ chối (strict_anti_share đang bật). Dùng link riêng /dl/&lt;token&gt;.mobileconfig sau khi mua hoặc kích hoạt."))
            return self._send(
                200,
                "application/x-apple-aspen-config",
                self.mobileconfig_bytes,
                {"Content-Disposition": 'attachment; filename="PersonalLocket.mobileconfig"'},
            )

        if path == "/dns-query" or path.startswith("/dns-query/"):
            cust_tok = path.split("/dns-query/", 1)[1].strip("/") if path.startswith("/dns-query/") else ""
            client_ip = self._get_client_ip()
            svc_scope = "combo"
            if self.comm:
                ok_dns, svc_scope = self.comm.verify_dns_token(cust_tok, client_ip)
                if not ok_dns:
                    if not cust_tok:
                        print(f"[DOH-DENY] tokenless query from {client_ip}: profile has no device token (strict_anti_share)", flush=True)
                        return self._send(403, "text/plain; charset=utf-8", b"Tokenless profile rejected - use the per-device /dl/<token>.mobileconfig")
                    print(f"[DOH-DENY] token={cust_tok[:10]}... from {client_ip}: expired / revoked / device limit", flush=True)
                    return self._send(403, "text/plain", b"DNS profile expired, revoked, or concurrent device limit exceeded")
            qs = urllib.parse.parse_qs(parsed.query)
            dns_b64 = (qs.get("dns") or [""])[0]
            if not dns_b64:
                return self._send(400, "text/plain", b"Missing dns param")
            pad = "=" * ((4 - len(dns_b64) % 4) % 4)
            q_pkt = base64.urlsafe_b64decode(dns_b64 + pad)
            ans = build_dns_spoof_response(q_pkt, self.spoof_ip, service_scope=svc_scope)
            return self._send(200, "application/dns-message", ans)

        if path == "/v1/config/app":
            return self._send(
                200,
                "application/json",
                b'{"currency":"USD","dangerously_allow_anonymous_users":true,"default_offering_id":"default","has_subscribers":true}',
                cache_control="public, max-age=3600",
            )

        m_off = re.match(r"^/v1/subscribers/([^/?#]+)/offerings$", path)
        if m_off:
            return self._send(
                200,
                "application/json",
                b'{"current_offering_id":"default","offerings":[{"description":"Locket Gold Default Offering","identifier":"default","packages":[{"identifier":"$rc_annual","platform_product_identifier":"locket_1600_1y"},{"identifier":"$rc_monthly","platform_product_identifier":"locket_399_1m_only"}]}]}',
                cache_control="public, max-age=3600",
            )

        m = re.match(r"^/v1/subscribers/([^/?#]+)", path)
        if m:
            uid = urllib.parse.unquote(m.group(1))
            client_ip = self._get_client_ip()
            print(f"[GOLD] GET {path} uid={uid} ip={client_ip}", flush=True)
            if self.allowed_uids and uid not in self.allowed_uids:
                return self._send(403, "application/json", b'{"error":"uid_not_in_allowlist"}')
            if self.comm:
                allowed, reason = self.comm.verify_and_bind_uid(uid, client_ip)
                if not allowed:
                    print(f"[DRM-DENY] GET /v1/subscribers/{uid} ip={client_ip} -> {reason}", flush=True)
                    return self._send(200, "application/json", build_free_revenuecat_payload(uid))
            p_iso = resolve_member_since_iso(self.comm, uid=uid, client_ip=client_ip)
            body = build_revenuecat_payload(uid, purchase_iso=p_iso)
            rc_etag = f'"rc-gold-{uid}-{int(datetime.datetime.now().timestamp())}"'
            return self._send(
                200,
                "application/json",
                body,
                extra_headers={"X-RevenueCat-ETag": rc_etag, "ETag": rc_etag},
                cache_control="no-store, no-cache, must-revalidate",
            )

        if "adsbynimbus.com" in host_hdr:
            return self._send(204, "text/plain", b"")

        return self._send(200, "application/json", b'{"status":"ok"}')

    def _render_studio_html(self) -> bytes:
        return f"""<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Personal Locket Gold Mod Studio</title>
<style>
:root{{--bg:#0b0f19;--card:#151c2c;--border:#263147;--gold:#f59e0b;--text:#f8fafc;--muted:#94a3b8}}
*{{box-sizing:border-box}}body{{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;background:var(--bg);color:var(--text);margin:0;padding:16px}}
.wrap{{max-width:960px;margin:0 auto}}
.hero{{background:linear-gradient(135deg,#1e293b,#0f172a);border:1px solid var(--border);border-radius:18px;padding:20px;margin-bottom:16px;display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:12px}}
.hero h1{{margin:0 0 6px;font-size:22px;color:var(--gold)}}.hero p{{margin:0;color:var(--muted);font-size:13.5px}}
.btn{{background:var(--gold);color:#000;font-weight:700;padding:11px 18px;border-radius:12px;text-decoration:none;border:none;cursor:pointer;font-size:14px;display:inline-block}}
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
      <h1>👑 Personal Locket Gold Mod Studio</h1>
      <p>Server riêng: <code>{self.spoof_ip}</code> &bull; Tên 1 Chữ (Vợ/Chồng) &bull; Video 60s &bull; 52+ Filter AI &amp; Tuyết Rơi &bull; 56 Khung Widget</p>
    </div>
    <a class="btn" href="/LocketGold.mobileconfig">📲 Tải Profile DNS (.mobileconfig)</a>
  </div>
  <div class="panel active" style="margin-bottom:16px;border-color:var(--gold)">
    <h3 style="margin:0 0 6px;color:var(--gold)">✏️ Đổi Tên 1 Chữ (Vợ / Chồng / Crush) &amp; Khóa Huy Hiệu Gold</h3>
    <p style="color:var(--muted);font-size:13px;margin:0 0 10px">App Locket gốc bắt buộc nhập cả Họ + Tên. Bạn có thể <b>gõ tên 1 chữ vào ô dưới đây rồi bấm Lưu</b>, HOẶC vào thẳng chỗ Sửa tên trong app Locket: ô Tên gõ <code>Vợ</code>, ô Họ gõ dấu chấm <code>.</code> &rarr; Server sẽ tự động xóa dấu chấm để biến thành tên 1 chữ duy nhất!</p>
    <div class="row" style="margin-bottom:0">
      <input id="single-name" placeholder="Nhập tên 1 chữ (VD: Vợ, Chồng, Bé, Cục Cưng...)">
      <button class="btn" onclick="setSingleName()">💾 Lưu Tên 1 Chữ &amp; Bật Gold Badge</button>
    </div>
  </div>
  <div class="panel active" style="margin-bottom:16px;border-color:#38bdf8">
    <h3 style="margin:0 0 6px;color:#38bdf8">❄️ Chọn Nhanh 67 Bộ Lọc Camera (Tuyết • Sao Băng • Mưa Tim • 13 Dazz Cam • 14 Màu Film)</h3>
    <p style="color:var(--muted);font-size:13px;margin:0 0 8px">Trên bản Locket 2.74.0, thanh Filter dưới màn hình chụp hiển thị <b>3 nút áp dụng trực tiếp</b>. Bạn có thể bấm <b>🔄 Đổi 3 ô tiếp theo</b>, hoặc <b>chạm vào bất kỳ bộ lọc nào trong 67 bộ lọc bên dưới để khóa hiệu ứng ngay lập tức</b> (không cần tắt app Locket, chụp ở bất kỳ nút nào trong 3 nút đều sẽ ra đúng bộ lọc bạn chọn!):</p>
    <div id="active-filter-banner" style="background:#0f172a;border:1px solid #38bdf8;border-radius:12px;padding:10px 14px;margin-bottom:10px;font-size:13.5px">Đang tải trạng thái Filter...</div>
    <div class="row" style="margin-bottom:8px">
      <button class="btn" style="background:#38bdf8" onclick="rotateFilters()">🔄 Đổi 3 Ô Tiếp Theo Trong Locket</button>
      <button class="btn" style="background:#10b981" onclick="selectFilterOverride('auto')">🎲 Chế Độ Tự Động Xoay Vòng 67 Filter</button>
    </div>
    <div id="quick-filters-box" style="max-height:240px;overflow-y:auto;padding:8px;background:#0f172a;border-radius:12px;border:1px solid var(--border)"></div>
  </div>
  <div class="tabs">
    <button class="tab active" onclick="showTab('frames',this)">🖼️ 56 Khung Viền Widget</button>
    <button class="tab" onclick="showTab('captions',this)">💬 Độ Caption Gradient / Emoji</button>
    <button class="tab" onclick="showTab('filters',this)">❄️ 67 Filter Tuyết &amp; Dazz Cam</button>
    <button class="tab" onclick="showTab('guide',this)">📖 Hướng Dẫn Chi Tiết</button>
  </div>

  <div id="tab-frames" class="panel active">
    <h3 style="margin-top:0">Chọn Khung Viền Widget &amp; Khung Ảnh Locket (56 Khung VIP)</h3>
    <p style="color:var(--muted);font-size:13px;margin:0 0 10px">Bấm vào khung bất kỳ để <b>gắn vào Widget Locket trên màn hình chính</b>, đồng thời <b>đưa khung vào Ô số 3 trong thanh Camera Locket &amp; tự động ghép khung viền vào ảnh khi chụp</b> (thấy khung ngay lập tức cả trong Locket lẫn ngoài Widget!):</p>
    <div id="active-frame-banner" style="background:#0f172a;border:1px solid var(--gold);border-radius:14px;padding:12px;margin-bottom:12px;display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:12px">Đang tải khung đang dùng...</div>
    <div id="frames-grid" class="grid">Đang tải 56 khung...</div>
  </div>

  <div id="tab-captions" class="panel">
    <h3 style="margin-top:0">Tạo Caption Gradient &amp; Emoji Độc Quyền</h3>
    <p style="color:var(--muted);font-size:13px">Tự chế tag Caption màu Gradient riêng của bạn — sẽ xuất hiện ngay đầu danh sách Caption trong Locket.</p>
    <div class="row">
      <input id="cap-text" placeholder="Nội dung (VD: Đỉnh nóc kịch trần / Tên bạn...)">
      <input id="cap-emoji" placeholder="Emoji (VD: 👑🔥)" style="max-width:130px" value="👑🔥">
    </div>
    <div class="row">
      <label style="font-size:13px;color:var(--muted)">Màu đầu: <input type="color" id="cap-c1" value="#FF416C" style="min-width:60px;height:38px;padding:2px"></label>
      <label style="font-size:13px;color:var(--muted)">Màu cuối: <input type="color" id="cap-c2" value="#8A2387" style="min-width:60px;height:38px;padding:2px"></label>
      <label style="font-size:13px;color:var(--muted)">Màu chữ: <input type="color" id="cap-tc" value="#FFFFFF" style="min-width:60px;height:38px;padding:2px"></label>
      <button class="btn" onclick="addCaption()">+ Bơm Vào Locket</button>
    </div>
    <h4>Các Caption đang hoạt động:</h4>
    <div id="caps-list"></div>
  </div>

  <div id="tab-filters" class="panel">
    <h3 style="margin-top:0">Bộ Sưu Tập 52+ Filter Camera AI &amp; Tuyết Rơi</h3>
    <p style="color:var(--muted);font-size:13px">Đã nhúng sẵn vào nút Filter trên màn hình chụp Locket (hiệu ứng tuyết rơi <code>particleEffect: snow</code>, Photobooth Hàn Quốc, Dazz Cam, Film Kodak, Anime Ghibli...).</p>
    <div class="row">
      <input id="fil-name" placeholder="Tên Filter mới (VD: ❄️ Tuyết Seoul)">
      <input id="fil-prompt" placeholder="Prompt AI (VD: Korean winter snowfall aesthetic, glowing skin)">
      <select id="fil-snow" style="max-width:210px"><option value="snow">❄️ Tuyết rơi (snow)</option><option value="stars">🌠 Sao băng (stars)</option><option value="hearts">💖 Mưa tim (hearts)</option><option value="sakura">🌸 Hoa anh đào (sakura)</option><option value="film">🎞️ Màu Film / Glow</option></select>
      <button class="btn" onclick="addFilter()">+ Thêm Filter</button>
    </div>
    <div id="filters-list"></div>
  </div>

  <div id="tab-guide" class="panel">
    <h3 style="margin-top:0">Hướng Dẫn 4 Bước Cài Đặt Trên iPhone</h3>
    <ol style="line-height:1.8;color:#cbd5e1">
      <li>Bấm nút <b>📲 Tải Profile DNS (.mobileconfig)</b> bằng <b>Safari</b> &rarr; chọn <b>Cho phép</b>.</li>
      <li>Mở <b>Cài đặt</b> iPhone &rarr; <b>Đã tải về hồ sơ</b> &rarr; Cài đặt <b>Personal Locket DNS</b>.</li>
      <li>Vào <b>Cài đặt &rarr; Cài đặt chung &rarr; Giới thiệu &rarr; Cài đặt tin cậy chứng nhận</b> &rarr; Bật công tắc <b>Personal Locket Root CA</b>.</li>
      <li>Mỗi khi đổi Khung Widget hoặc thêm Caption mới trên trang này, vuốt tắt hẳn Locket rồi mở lại 2 lần để app nhận cấu hình mới.</li>
    </ol>
  </div>
</div>
<div id="toast" class="toast"></div>
<script>
function showTab(id,btn){{
  document.querySelectorAll('.panel').forEach(p=>p.classList.remove('active'));
  document.querySelectorAll('.tab').forEach(t=>t.classList.remove('active'));
  document.getElementById('tab-'+id).classList.add('active');
  btn.classList.add('active');
}}
function notify(msg){{
  const t=document.getElementById('toast');
  t.textContent=msg;t.style.display='block';
  setTimeout(()=>t.style.display='none',3000);
}}
async function loadState(){{
  const r=await fetch('/api/mod/state');
  const d=await r.json();
  const fg=document.getElementById('frames-grid');
  const afBanner=document.getElementById('active-frame-banner');
  if(afBanner){{
    const imgHtml=d.activeFramePreviewUrl?`<img src="${{d.activeFramePreviewUrl}}" style="width:56px;height:56px;border-radius:10px;background:#1e293b;object-fit:contain;border:1px solid var(--gold)">`:'';
    const bakeBtn=d.bakeFrameOnCapture
      ?`<button class="btn" style="background:#10b981;padding:8px 12px;font-size:12.5px" onclick="toggleBakeFrame(false)">📸 Tự ghép Khung vào ảnh chụp: ĐANG BẬT (Bấm để tắt)</button>`
      :`<button class="btn" style="background:#334155;color:#fff;padding:8px 12px;font-size:12.5px" onclick="toggleBakeFrame(true)">📸 Tự ghép Khung vào ảnh chụp: ĐANG TẮT (Bấm để bật)</button>`;
    afBanner.innerHTML=`<div style="display:flex;align-items:center;gap:12px">${{imgHtml}}<div><div style="font-size:14px"><b>🖼️ Khung Widget đang gắn:</b> <span style="color:var(--gold);font-weight:700">${{d.activeFrameName}}</span></div><div style="font-size:12px;color:var(--muted);margin-top:3px">Mã: <code>${{d.activeFrameId||'none'}}</code> &bull; Đã ghim vào <b>Ô Filter số 3</b> &amp; mục <b>🖼️ 56 Khung Viền</b> trong nút [👕 Quần áo]</div></div></div><div>${{bakeBtn}}</div>`;
  }}
  fg.innerHTML=d.frames.map(f=>{{
    const isAct=(d.activeFrameId===f.id||d.activeFrame.uid===f.id);
    return `
    <div class="fcard ${{isAct?'active':''}}" onclick="setFrame('${{f.id}}')" style="${{isAct?'border:2px solid var(--gold);box-shadow:0 0 14px rgba(245,158,11,0.35)':''}}">
      <img src="${{f.url}}" loading="lazy">
      <div class="fn">${{f.name}}</div>
      <div class="fb" style="${{isAct?'color:#10b981;font-weight:800':''}}">${{isAct?'✓ ĐANG DÙNG':(f.badge||'VIP')}}</div>
    </div>`;
  }}).join('');
  const cl=document.getElementById('caps-list');
  cl.innerHTML=d.customCaptions.map(c=>{{
    const bg=(c.background&&c.background.colors)||['#334155','#1e293b'];
    const em=(c.icon&&c.icon.data)||'';
    return `<span class="pill" style="background:linear-gradient(135deg,${{bg[0]}},${{bg[1]||bg[0]}});color:${{c.text_color||'#fff'}}">${{em}} ${{c.text}}</span>`;
  }}).join('');
  const fl=document.getElementById('filters-list');
  const qfb=document.getElementById('quick-filters-box');
  const afb=document.getElementById('active-filter-banner');
  const top3Html=(d.pickerTop3||[]).map((f,i)=>`<span class="pill" style="background:#1e293b;border:1px solid #38bdf8">Ô ${{i+1}}: ${{f.name}}</span>`).join('');
  afb.innerHTML=`<div><b>Chế độ chụp hiện tại:</b> <span style="color:var(--gold);font-weight:700">${{d.activeFilterOverrideName}}</span></div><div style="margin-top:6px"><b>3 nút hiển thị trong Locket:</b> ${{top3Html}}</div>`;
  const sheetsHtml=d.filterSheets.map(s=>`
    <div style="margin-bottom:12px">
      <h4 style="margin:6px 0;color:var(--gold);font-size:13.5px">${{s.title}} (${{s.filters.length}})</h4>
      <div>${{s.filters.map(f=>`<span class="pill" onclick="selectFilterOverride('${{f.uid}}')" style="cursor:pointer;background:${{d.activeFilterOverride===f.uid?'var(--gold)':'#151c2c'}};color:${{d.activeFilterOverride===f.uid?'#000':'#fff'}};border:1px solid ${{d.activeFilterOverride===f.uid?'var(--gold)':'var(--border)'}}">${{f.name}}</span>`).join('')}}</div>
    </div>`).join('');
  fl.innerHTML=sheetsHtml;
  if(qfb)qfb.innerHTML=sheetsHtml;
}}
async function selectFilterOverride(uid){{
  notify('Đang khóa & ghim bộ lọc...');
  const r=await fetch('/api/mod/select_filter',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{uid}})}});
  const d=await r.json();
  if(d.ok){{notify('✓ '+d.msg);loadState();}}
}}
async function rotateFilters(){{
  notify('Đang xoay sang 3 bộ lọc tiếp theo...');
  const r=await fetch('/api/mod/rotate_filters',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:'{{}}'}});
  const d=await r.json();
  if(d.ok){{notify('✓ '+d.msg);loadState();}}
}}
async function setSingleName(){{
  const name=document.getElementById('single-name').value.trim();
  if(!name)return alert('Nhập tên 1 chữ bạn muốn đổi (VD: Vợ, Chồng)!');
  notify('Đang đổi tên 1 chữ & khóa Gold Badge...');
  const r=await fetch('/api/mod/name',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{name}})}});
  const d=await r.json();
  if(d.ok){{notify('✓ '+d.msg);}}
}}
async function setFrame(id){{
  notify('Đang tải & gắn khung Widget + ghim vào Camera...');
  const r=await fetch('/api/mod/frame',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{id}})}});
  const d=await r.json();
  if(d.ok){{notify('✓ Đã gắn khung: '+d.name+'! Mở Locket chụp thử hoặc xem ở nút [👕 Quần áo].');loadState();}}
}}
async function toggleBakeFrame(bake){{
  const r=await fetch('/api/mod/frame',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{toggle_bake:true,bake_on_capture:bake}})}});
  const d=await r.json();
  if(d.ok){{notify('✓ '+d.msg);loadState();}}
}}
async function addCaption(){{
  const text=document.getElementById('cap-text').value.trim();
  const emoji=document.getElementById('cap-emoji').value.trim();
  const c1=document.getElementById('cap-c1').value;
  const c2=document.getElementById('cap-c2').value;
  const tc=document.getElementById('cap-tc').value;
  if(!text)return alert('Nhập nội dung caption!');
  const r=await fetch('/api/mod/caption',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{text,emoji,c1,c2,tc}})}});
  const d=await r.json();
  if(d.ok){{document.getElementById('cap-text').value='';notify('✓ Đã bơm Caption vào Locket!');loadState();}}
}}
async function addFilter(){{
  const name=document.getElementById('fil-name').value.trim();
  const prompt=document.getElementById('fil-prompt').value.trim();
  const particle=document.getElementById('fil-snow').value;
  if(!name||!prompt)return alert('Nhập tên và prompt filter!');
  const r=await fetch('/api/mod/filter',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{name,prompt,particle}})}});
  const d=await r.json();
  if(d.ok){{document.getElementById('fil-name').value='';document.getElementById('fil-prompt').value='';notify('✓ Đã thêm Filter AI!');loadState();}}
}}
loadState();
</script></body></html>""".encode("utf-8")

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        length = int(self.headers.get("Content-Length") or 0)
        raw_body = self.rfile.read(length) if length > 0 else b""
        host_hdr = self.headers.get("Host", "")

        if path == "/api/combo/apply":
            import locket_4slots
            cert_dir = CERTS_DIR
            req_c = json.loads(raw_body.decode("utf-8", errors="ignore") or "{}")
            clean_h = (host_hdr or "").split(":")[0].strip() or f"{self.spoof_ip}.nip.io"
            st = locket_4slots.sync_combo_rc(cert_dir, new_state=req_c, host_base=f"https://{clean_h}")
            summary = locket_4slots.combo_summary_text(cert_dir, st)
            return self._send(200, "application/json; charset=utf-8", json.dumps({"ok": True, "combo": st, "summary": summary}, ensure_ascii=False).encode("utf-8"))

        if path in ("/api/mod/frame", "/api/mod/caption", "/api/mod/inapp_caption", "/api/mod/filter", "/api/mod/name", "/api/mod/member_since", "/api/mod/select_filter", "/api/mod/rotate_filters"):
            return self._handle_mod_api(path, raw_body)

        if path.startswith("/api/commercial/") and self.comm:
            return self._handle_commercial_api(path, raw_body)

        if path == "/dns-query" or path.startswith("/dns-query/"):
            cust_tok = path.split("/dns-query/", 1)[1].strip("/") if path.startswith("/dns-query/") else ""
            client_ip = self._get_client_ip()
            svc_scope = "combo"
            if self.comm:
                ok_dns, svc_scope = self.comm.verify_dns_token(cust_tok, client_ip)
                if not ok_dns:
                    if not cust_tok:
                        print(f"[DOH-DENY] tokenless query from {client_ip}: profile has no device token (strict_anti_share)", flush=True)
                        return self._send(403, "text/plain; charset=utf-8", b"Tokenless profile rejected - use the per-device /dl/<token>.mobileconfig")
                    print(f"[DOH-DENY] token={cust_tok[:10]}... from {client_ip}: expired / revoked / device limit", flush=True)
                    return self._send(403, "text/plain", b"DNS profile expired, revoked, or concurrent device limit exceeded")
            ans = build_dns_spoof_response(raw_body, self.spoof_ip, service_scope=svc_scope)
            return self._send(200, "application/dns-message", ans)

        if path == "/v1/config/app":
            return self._send(
                200,
                "application/json",
                b'{"currency":"USD","dangerously_allow_anonymous_users":true,"default_offering_id":"default","has_subscribers":true}',
                cache_control="public, max-age=3600",
            )

        m_sub = re.match(r"^/v1/subscribers/([^/?#]+)", path)
        if m_sub:
            uid = urllib.parse.unquote(m_sub.group(1))
            client_ip = self._get_client_ip()
            print(f"[GOLD] POST {path} uid={uid} ip={client_ip}", flush=True)
            if self.allowed_uids and uid not in self.allowed_uids:
                return self._send(403, "application/json", b'{"error":"uid_not_in_allowlist"}')
            if self.comm:
                allowed, reason = self.comm.verify_and_bind_uid(uid, client_ip)
                if not allowed:
                    print(f"[DRM-DENY] POST /v1/subscribers/{uid} ip={client_ip} -> {reason}", flush=True)
                    return self._send(200, "application/json", build_free_revenuecat_payload(uid))
            p_iso = resolve_member_since_iso(self.comm, uid=uid, client_ip=client_ip)
            body = build_revenuecat_payload(uid, purchase_iso=p_iso)
            rc_etag = f'"rc-gold-{uid}-{int(datetime.datetime.now().timestamp())}"'
            return self._send(
                200,
                "application/json",
                body,
                extra_headers={"X-RevenueCat-ETag": rc_etag, "ETag": rc_etag},
                cache_control="no-store, no-cache, must-revalidate",
            )

        if path == "/v1/receipts":
            uid = "self_user"
            try:
                body_json = json.loads(raw_body.decode("utf-8", errors="ignore"))
                uid = body_json.get("app_user_id") or uid
            except Exception:
                pass
            client_ip = self._get_client_ip()
            print(f"[GOLD] POST /v1/receipts uid={uid} ip={client_ip}", flush=True)
            if self.allowed_uids and uid not in self.allowed_uids:
                return self._send(403, "application/json", b'{"error":"uid_not_in_allowlist"}')
            if self.comm:
                allowed, reason = self.comm.verify_and_bind_uid(uid, client_ip)
                if not allowed:
                    return self._send(200, "application/json", build_free_revenuecat_payload(uid))
            p_iso = resolve_member_since_iso(self.comm, uid=uid, client_ip=client_ip)
            body = build_revenuecat_payload(uid, purchase_iso=p_iso)
            rc_etag = f'"rc-gold-{uid}-{int(datetime.datetime.now().timestamp())}"'
            return self._send(
                200,
                "application/json",
                body,
                extra_headers={"X-RevenueCat-ETag": rc_etag, "ETag": rc_etag},
                cache_control="no-store, no-cache, must-revalidate",
            )

        if "firebaseremoteconfig" in host_hdr or "firebase:fetch" in path or "streamFetchInvalidations" in path:
            return self._serve_remote_config(path, raw_body)

        if "api.locketcamera.com" in host_hdr:
            return self._proxy_locket_api(path, raw_body)

        if "spclient.wg.spotify.com" in host_hdr or path.startswith("/user-customization-service/") or path.startswith("/bootstrap/v1/bootstrap"):
            return self._proxy_spotify_spclient(self.path, raw_body)

        if "firebaselogging" in host_hdr or "adsbynimbus" in host_hdr:
            return self._send(204, "text/plain", b"")

        return self._send(200, "application/json", b"{}")

    def do_PUT(self):
        length = int(self.headers.get("Content-Length") or 0)
        raw_body = self.rfile.read(length) if length > 0 else b""
        host_hdr = self.headers.get("Host", "")
        if "spclient.wg.spotify.com" in host_hdr:
            return self._proxy_spotify_spclient(self.path, raw_body)
        if "api.locketcamera.com" in host_hdr:
            return self._proxy_locket_api(self.path, raw_body)
        return self._send(200, "application/json", b"{}")

    def do_DELETE(self):
        length = int(self.headers.get("Content-Length") or 0)
        raw_body = self.rfile.read(length) if length > 0 else b""
        host_hdr = self.headers.get("Host", "")
        if "spclient.wg.spotify.com" in host_hdr:
            return self._proxy_spotify_spclient(self.path, raw_body)
        return self._send(200, "application/json", b"{}")

    def _proxy_spotify_spclient(self, path_and_query: str, raw_body: bytes):
        """
        MITM Reverse Proxy for spclient.wg.spotify.com.
        Intercepts /bootstrap/v1/bootstrap and /user-customization-service/v1/customize
        (UCS Bootstrap) and rewrites the Protobuf / JSON account flags to Spotify Premium.
        All other spclient endpoints (lyrics, metadata, playlist, connect-state) pass through.
        """
        import gzip
        is_ucs = ("/bootstrap/v1/bootstrap" in path_and_query) or ("/user-customization-service/" in path_and_query)
        real_ip = resolve_spotify_spclient_ip()
        client_ip = self._get_client_ip()

        try:
            up_ctx = ssl.create_default_context()
            up_ctx.set_alpn_protocols(["http/1.1"])
            raw_sock = socket.create_connection((real_ip, 443), timeout=10)
            ss = up_ctx.wrap_socket(raw_sock, server_hostname="spclient.wg.spotify.com")
            lines = [f"{self.command} {path_and_query} HTTP/1.1", "Host: spclient.wg.spotify.com"]
            for k, v in self.headers.items():
                kl = k.lower()
                if kl in ("host", "content-length", "connection", "transfer-encoding"):
                    continue
                if is_ucs and kl == "accept-encoding":
                    continue
                lines.append(f"{k}: {v}")
            if is_ucs:
                lines.append("Accept-Encoding: identity")
            lines.append(f"Content-Length: {len(raw_body)}")
            lines.append("Connection: close")
            ss.sendall(("\r\n".join(lines) + "\r\n\r\n").encode("utf-8") + raw_body)

            chunks = []
            while True:
                d = ss.recv(65536)
                if not d:
                    break
                chunks.append(d)
            ss.close()
            raw_resp = b"".join(chunks)
            hdr_bytes, _, resp_body = raw_resp.partition(b"\r\n\r\n")
            hdr_text = hdr_bytes.decode("utf-8", errors="ignore")
            status_line = hdr_text.splitlines()[0] if hdr_text else "HTTP/1.1 200 OK"
            parts = status_line.split(" ")
            status = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 200
            ct = "application/x-protobuf"
            ce = ""
            is_chunked = False
            resp_headers = {}
            for line in hdr_text.splitlines()[1:]:
                if ":" in line:
                    hk, hv = line.split(":", 1)
                    hkl = hk.strip().lower()
                    hvv = hv.strip()
                    if hkl == "content-type":
                        ct = hvv
                    elif hkl == "content-encoding":
                        ce = hvv.lower()
                    elif hkl == "transfer-encoding" and "chunked" in hvv.lower():
                        is_chunked = True
                    elif hkl not in ("content-length", "connection", "transfer-encoding", "content-encoding"):
                        resp_headers[hk.strip()] = hvv

            if is_chunked:
                dec = []
                buf = resp_body
                while buf:
                    idx = buf.find(b"\r\n")
                    if idx == -1:
                        break
                    sz_str = buf[:idx].split(b";")[0].strip()
                    try:
                        sz = int(sz_str, 16)
                    except ValueError:
                        break
                    if sz == 0:
                        break
                    dec.append(buf[idx + 2 : idx + 2 + sz])
                    buf = buf[idx + 2 + sz + 2 :]
                resp_body = b"".join(dec)

            if ce == "gzip" and resp_body:
                try:
                    resp_body = gzip.decompress(resp_body)
                    ce = ""
                except Exception:
                    pass

            if is_ucs and status == 200 and resp_body:
                allow_patch = True
                if self.comm:
                    ok_spot = self.comm.verify_service_access_for_ip(client_ip, required_service="spotify")
                    if not ok_spot:
                        allow_patch = False
                if allow_patch:
                    if "json" in ct.lower() or resp_body.lstrip().startswith(b"{"):
                        patched_body, mut = patch_spotify_ucs_json(resp_body)
                    else:
                        patched_body, mut = patch_spotify_ucs_protobuf(resp_body)
                    print(
                        f"[SPOTIFY-UCS-PREMIUM] {self.command} {path_and_query} ip={client_ip} "
                        f"orig={len(resp_body)}B -> patched={len(patched_body)}B ({len(mut)} flags: {', '.join(mut[:8])})",
                        flush=True,
                    )
                    resp_body = patched_body
            elif ce:
                resp_headers["Content-Encoding"] = ce

            return self._send(status, ct, resp_body, extra_headers=resp_headers)
        except Exception as e:
            print(f"[SPOTIFY-PROXY-ERR] {self.command} {path_and_query} -> {e}", flush=True)
            return self._send(502, "application/json", json.dumps({"error": "spotify_gateway_error", "detail": str(e)}).encode("utf-8"))

    def _tunnel_locket_websocket(self):
        import select
        try:
            up_ctx = ssl.create_default_context()
            up_ctx.set_alpn_protocols(["http/1.1"])
            raw_sock = socket.create_connection((LOCKET_API_REAL_IP, 443), timeout=10)
            up_ssock = up_ctx.wrap_socket(raw_sock, server_hostname="api.locketcamera.com")
            req_lines = [f"{self.command} {self.path} HTTP/1.1"]
            for k, v in self.headers.items():
                if k.lower() == "host":
                    req_lines.append("Host: api.locketcamera.com")
                else:
                    req_lines.append(f"{k}: {v}")
            if not any(k.lower() == "host" for k in self.headers.keys()):
                req_lines.append("Host: api.locketcamera.com")
            raw_req = ("\r\n".join(req_lines) + "\r\n\r\n").encode("utf-8")
            up_ssock.sendall(raw_req)

            client_sock = self.connection
            sockets = [client_sock, up_ssock]
            while True:
                rlist, _, xlist = select.select(sockets, [], sockets, 60)
                if xlist or not rlist:
                    break
                for s in rlist:
                    data = s.recv(32768)
                    if not data:
                        up_ssock.close()
                        return
                    dst = up_ssock if s is client_sock else client_sock
                    dst.sendall(data)
            up_ssock.close()
        except Exception as e:
            print(f"[WSS-TUNNEL-ERR] {self.path}: {e}", flush=True)

    @staticmethod
    def _extract_uid_from_bearer(auth_hdr: str) -> str:
        if not auth_hdr or not auth_hdr.lower().startswith("bearer "):
            return ""
        tok = auth_hdr.split(" ", 1)[1].strip()
        parts = tok.split(".")
        if len(parts) < 2:
            return ""
        try:
            b64 = parts[1] + "=" * ((4 - len(parts[1]) % 4) % 4)
            pl = json.loads(base64.urlsafe_b64decode(b64).decode("utf-8", errors="ignore"))
            return pl.get("user_id") or pl.get("sub") or ""
        except Exception:
            return ""

    @classmethod
    def _apply_profile_name_and_badge(cls, uid: str, auth_hdr: str, first_name: str = None):
        if not uid or not auth_hdr:
            return False, "Chưa bắt được phiên Locket"
        if first_name is None:
            return True, "OK"
        try:
            up_body = json.dumps({"data": {"first_name": first_name, "last_name": "\u200b"}}, ensure_ascii=False).encode("utf-8")
            req = urllib.request.Request(
                "https://api.locketcamera.com/changeProfileInfo",
                data=up_body,
                headers={
                    "Authorization": auth_hdr,
                    "Content-Type": "application/json",
                    "User-Agent": "Locket/1.0 CFNetwork/1568.200.51 Darwin/24.1.0",
                    "Accept": "*/*",
                },
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=8) as r:
                rtxt = r.read().decode("utf-8", "ignore")
                print(f"[UPSTREAM-NAME-1WORD] POST /changeProfileInfo uid={uid} first_name='{first_name}' -> {r.status} {rtxt[:200]}", flush=True)
            return True, f"Đã đổi tên 1 chữ thành '{first_name}' trực tiếp trên server Locket!"
        except Exception as e:
            print(f"[UPSTREAM-PROFILE-ERR] uid={uid} -> {e}", flush=True)
            return False, str(e)

    @classmethod
    def _persist_gold_badge_upstream(cls, uid: str, auth_hdr: str):
        if not uid or not auth_hdr:
            return
        cert_dir = CERTS_DIR
        auth_p = os.path.join(cert_dir, "last_auth.json")
        try:
            json.dump({"uid": uid, "auth": auth_hdr}, open(auth_p, "w", encoding="utf-8"))
        except Exception:
            pass

        pend_p = os.path.join(cert_dir, "pending_name.json")
        if os.path.exists(pend_p):
            try:
                pending_name = json.load(open(pend_p, "r", encoding="utf-8")).get("first_name")
                os.remove(pend_p)
                if pending_name:
                    cls._apply_profile_name_and_badge(uid, auth_hdr, first_name=pending_name)
            except Exception:
                pass

    @staticmethod
    def _raw_locket_api_call(method: str, path_and_query: str, headers: dict, body: bytes):
        up_ctx = ssl.create_default_context()
        up_ctx.set_alpn_protocols(["http/1.1"])
        raw_sock = socket.create_connection((LOCKET_API_REAL_IP, 443), timeout=10)
        ss = up_ctx.wrap_socket(raw_sock, server_hostname="api.locketcamera.com")
        lines = [f"{method} {path_and_query} HTTP/1.1", "Host: api.locketcamera.com"]
        for k, v in headers.items():
            if k.lower() not in ("host", "content-length", "connection", "accept-encoding", "transfer-encoding"):
                lines.append(f"{k}: {v}")
        lines.append("Accept-Encoding: identity")
        lines.append(f"Content-Length: {len(body)}")
        lines.append("Connection: close")
        ss.sendall(("\r\n".join(lines) + "\r\n\r\n").encode("utf-8") + body)
        chunks = []
        while True:
            d = ss.recv(65536)
            if not d:
                break
            chunks.append(d)
        ss.close()
        raw_resp = b"".join(chunks)
        hdr_bytes, _, resp_body = raw_resp.partition(b"\r\n\r\n")
        hdr_text = hdr_bytes.decode("utf-8", errors="ignore")
        status_line = hdr_text.splitlines()[0] if hdr_text else "HTTP/1.1 200 OK"
        parts = status_line.split(" ")
        status = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 200
        ct = "application/json; charset=utf-8"
        is_chunked = False
        for line in hdr_text.splitlines()[1:]:
            if ":" in line:
                hk, hv = line.split(":", 1)
                if hk.strip().lower() == "content-type":
                    ct = hv.strip()
                elif hk.strip().lower() == "transfer-encoding" and "chunked" in hv.lower():
                    is_chunked = True
        if is_chunked:
            dec = []
            buf = resp_body
            while buf:
                 idx = buf.find(b"\r\n")
                 if idx == -1:
                     break
                 sz_str = buf[:idx].split(b";")[0].strip()
                 try:
                     sz = int(sz_str, 16)
                 except ValueError:
                     break
                 if sz == 0:
                     break
                 dec.append(buf[idx + 2 : idx + 2 + sz])
                 buf = buf[idx + 2 + sz + 2 :]
            resp_body = b"".join(dec)
        return status, ct, resp_body

    def _proxy_locket_api(self, path: str, raw_body: bytes):
        import threading
        auth_hdr = self.headers.get("Authorization", "")
        uid = self._extract_uid_from_bearer(auth_hdr)
        if uid and auth_hdr:
            threading.Thread(target=self._persist_gold_badge_upstream, args=(uid, auth_hdr), daemon=True).start()

        # Handle /changeProfileInfo:
        # 1. Strip 'badge' before sending to real api.locketcamera.com because real server returns {"result":{"error":"Invalid badge"}} if badge is present!
        # 2. If user is changing name and entered '.', '-', '_' or empty in last_name, rewrite last_name to '\u200b' (Zero-Width Space) so real server saves a 1-word name!
        # 3. Always return {"result":{"success":true}} so Locket iOS never reverts the UI!
        badge_ack = b'{"data":{"badge":"locket_gold","badge_tier":"gold","is_gold":true,"has_gold":true,"show_badge":true,"success":true},"result":{"badge":"locket_gold","badge_tier":"gold","is_gold":true,"has_gold":true,"show_badge":true,"success":true,"status":200}}'

        if "changeProfileInfo" in path and raw_body:
            try:
                bjson = json.loads(raw_body.decode("utf-8", errors="ignore") or "{}")
                d_obj = bjson.get("data")
                if isinstance(d_obj, dict):
                    had_badge = "badge" in d_obj
                    d_obj.pop("badge", None)
                    has_name_fields = any(k in d_obj for k in ("first_name", "last_name", "username", "profile_picture_url", "birthday"))
                    if "first_name" in d_obj or "last_name" in d_obj:
                        fn = str(d_obj.get("first_name") or "").strip()
                        ln = str(d_obj.get("last_name") or "").strip()
                        if fn and (ln in ("", ".", "-", "_", "0") or ln.lower() == fn.lower()):
                            d_obj["first_name"] = fn
                            d_obj["last_name"] = "\u200b"
                            print(f"[NAME-1WORD] Rewrote changeProfileInfo to 1-word name: '{fn}' + ZWS", flush=True)
                    if had_badge and not has_name_fields:
                        print(f"[BADGE] Acked badge toggle in /changeProfileInfo with full gold payload", flush=True)
                        return self._send(200, "application/json", badge_ack)
                    raw_body = json.dumps(bjson, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            except Exception as e:
                print(f"[CHANGE-PROFILE-PARSE-ERR] {e}", flush=True)

        if "photobooth" in path.lower():
            return self._send(200, "application/json", b'{"result":{"success":true,"status":200}}')

        if any(k in path.lower() for k in ("getfilters", "getavailablefilters", "listfilters")):
            gf_resp = {"result": {"data": {"filters": [], "friend_filters": []}, "status": 200}}
            print(f"[GET-FILTERS] Served clean empty callable envelope (67 filters provided via camera_filter_config)", flush=True)
            return self._send(200, "application/json; charset=utf-8", json.dumps(gf_resp, separators=(",", ":")).encode("utf-8"))

        if "postmoment" in path.lower() or "createmoment" in path.lower():
            try:
                pm_json = json.loads(raw_body.decode("utf-8", "ignore") or "{}")
                pm_data = pm_json.get("data") if isinstance(pm_json.get("data"), dict) else pm_json
                if isinstance(pm_data, dict):
                    pm_data.pop("badge", None)
                    pm_data.pop("badge_tier", None)
                    an = pm_data.get("analytics")
                    if isinstance(an, dict):
                        an.pop("badge", None)

                    # In-App Auto Gradient Caption Upgrade (Girl-friendly: Auto-detects any Emoji or 1-tap Pastel Theme!)
                    cert_dir_pm = CERTS_DIR
                    inapp_p = os.path.join(cert_dir_pm, "inapp_caption.json")
                    inapp_cfg = json.load(open(inapp_p, "r", encoding="utf-8")) if os.path.exists(inapp_p) else {
                        "enabled": True,
                        "mode": "auto_emoji",
                        "preset": "pink",
                        "emoji": "🩷",
                        "c1": "#FF758C",
                        "c2": "#FF7EB3",
                        "tc": "#FFFFFF",
                    }
                    if inapp_cfg.get("enabled", True):
                        import random as _rnd
                        theme_palettes = [
                            ("🩷", "#FF758C", "#FF7EB3", "#FFFFFF", "🩷❤️💕💖💗💓💘💝🥰😍😘🌸🌷🌺🎀🍓🍑🍒🍬🧁🦄"),
                            ("👑", "#F59E0B", "#D97706", "#FFFFFF", "👑✨🌟⭐💫💛🌻🌞🍯🥂🏆🎉🪙"),
                            ("❄️", "#4FACFE", "#00F2FE", "#FFFFFF", "❄️☃️⛄🌊💧💎🧊☁️🩵💙🐬🐳🎐"),
                            ("🍵", "#11998E", "#38EF7D", "#FFFFFF", "🍵🍀🌿🌱🥑🍏💚🐸🌵🍃🥝"),
                            ("🦋", "#A18CD1", "#FBC2EB", "#FFFFFF", "💜🦋🔮🍇🪻🎆👾"),
                            ("🔥", "#FF512F", "#DD2476", "#FFFFFF", "🔥💥⚡❤️‍🔥🧨🌶️🥵"),
                            ("🖤", "#232526", "#FF416C", "#FFFFFF", "🖤🕶️🌙🎧☕🎬🍷🥀🐈‍⬛🎱"),
                        ]
                        presets = {
                            "#gold": ("👑", "#F59E0B", "#D97706", "#FFFFFF"),
                            "#pink": ("🩷", "#FF758C", "#FF7EB3", "#FFFFFF"),
                            "#blue": ("❄️", "#4FACFE", "#00F2FE", "#FFFFFF"),
                            "#fire": ("🔥", "#FF512F", "#DD2476", "#FFFFFF"),
                            "#green": ("🍵", "#11998E", "#38EF7D", "#FFFFFF"),
                            "#purple": ("🦋", "#A18CD1", "#FBC2EB", "#FFFFFF"),
                            "#dark": ("🖤", "#232526", "#FF416C", "#FFFFFF"),
                        }
                        def _parse_inapp_text(raw_t: str):
                            t = (raw_t or "").strip()
                            if not t:
                                return None
                            mode = inapp_cfg.get("mode") or "auto_emoji"
                            em = inapp_cfg.get("emoji") or "🩷"
                            c1 = inapp_cfg.get("c1") or "#FF758C"
                            c2 = inapp_cfg.get("c2") or "#FF7EB3"
                            tc = inapp_cfg.get("tc") or "#FFFFFF"

                            if mode == "random_pastel":
                                p_em, c1, c2, tc, _ = _rnd.choice(theme_palettes)
                                em = p_em

                            # Check if any emoji in the text matches one of the 7 mood palettes!
                            if mode == "auto_emoji":
                                for p_em, p_c1, p_c2, p_tc, em_chars in theme_palettes:
                                    if any(ch in t for ch in em_chars if ord(ch) > 0x2000):
                                        em, c1, c2, tc = p_em, p_c1, p_c2, p_tc
                                        break

                            low = t.lower()
                            for tag, (p_em, p_c1, p_c2, p_tc) in presets.items():
                                if low.startswith(tag + " "):
                                    t = t[len(tag):].strip()
                                    em, c1, c2, tc = p_em, p_c1, p_c2, p_tc
                                    break

                            # If user typed a leading emoji directly in Locket (e.g. "🥰 Đi chơi"), use it as the badge icon!
                            if t and ord(t[0]) > 0x2000:
                                parts_t = t.split(" ", 1)
                                if len(parts_t) == 2 and len(parts_t[0]) <= 4:
                                    em = parts_t[0]
                                    t = parts_t[1].strip()
                            return t, em, c1, c2, tc

                        upgraded_txt = None
                        ovs = pm_data.get("overlays")
                        if isinstance(ovs, list):
                            for ov in ovs:
                                if not isinstance(ov, dict):
                                    continue
                                ov_data = ov.get("data")
                                if isinstance(ov_data, dict) and (ov.get("overlay_type") == "caption" or "caption" in str(ov.get("overlay_id", ""))):
                                    bg_cols = (ov_data.get("background") or {}).get("colors") or []
                                    raw_t = str(ov_data.get("text") or "").strip()
                                    if raw_t and not bg_cols:
                                        parsed_cap = _parse_inapp_text(raw_t)
                                        if parsed_cap:
                                            clean_t, u_em, u_c1, u_c2, u_tc = parsed_cap
                                            ov_data["text"] = clean_t
                                            ov_data["text_color"] = u_tc
                                            ov_data["type"] = "static_content"
                                            ov_data["max_lines"] = 4
                                            ov_data["icon"] = {"type": "emoji", "data": u_em}
                                            ov_data["background"] = {"colors": [u_c1, u_c2], "material_blur": "ultra_thin"}
                                            ov["alt_text"] = f"{u_em} {clean_t}".strip()
                                            upgraded_txt = (clean_t, u_em, u_c1, u_c2, u_tc)
                        elif isinstance(pm_data.get("caption"), str) and pm_data["caption"].strip():
                            parsed_cap = _parse_inapp_text(pm_data["caption"])
                            if parsed_cap:
                                clean_t, u_em, u_c1, u_c2, u_tc = parsed_cap
                                pm_data["overlays"] = [{
                                    "data": {
                                        "text": clean_t,
                                        "text_color": u_tc,
                                        "type": "static_content",
                                        "max_lines": 4,
                                        "icon": {"type": "emoji", "data": u_em},
                                        "background": {"colors": [u_c1, u_c2], "material_blur": "ultra_thin"},
                                    },
                                    "alt_text": f"{u_em} {clean_t}".strip(),
                                    "overlay_id": "caption:custom_inapp",
                                    "overlay_type": "caption",
                                }]
                                upgraded_txt = (clean_t, u_em, u_c1, u_c2, u_tc)

                        if upgraded_txt:
                            clean_t, u_em, u_c1, u_c2, u_tc = upgraded_txt
                            print(f"[INAPP-CAPTION-UPGRADE] Auto-styled in-app typed caption -> '{u_em} {clean_t}' ({u_c1} -> {u_c2})", flush=True)
                            try:
                                rc_p_cap = os.path.join(cert_dir_pm, "firebase_remote_config.json")
                                rc_cap = json.load(open(rc_p_cap, "r", encoding="utf-8"))
                                osc_cap = json.loads(rc_cap["entries"].get("overlay_status_captions", "[]"))
                                new_c_obj = {
                                    "text": clean_t,
                                    "text_color": u_tc,
                                    "icon": {"type": "emoji", "data": u_em},
                                    "background": {"colors": [u_c1, u_c2]},
                                    "max_lines": 1,
                                }
                                osc_cap = [new_c_obj] + [x for x in osc_cap if x.get("text") != clean_t][:25]
                                rc_cap["entries"]["overlay_status_captions"] = json.dumps(osc_cap, ensure_ascii=False, separators=(",", ":"))
                                rc_cap["templateVersion"] = str(int(rc_cap.get("templateVersion", "100000568")) + 1)
                                tmp_cap = rc_p_cap + ".tmp"
                                json.dump(rc_cap, open(tmp_cap, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
                                os.replace(tmp_cap, rc_p_cap)
                            except Exception:
                                pass

                raw_body = json.dumps(pm_json, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
                print(f"[POST-MOMENT-REQ] {path} keys={list(pm_data.keys()) if isinstance(pm_data, dict) else 'raw'} body={raw_body[:400].decode('utf-8','ignore')}", flush=True)
            except Exception as e:
                print(f"[POST-MOMENT-PARSE-ERR] {e}", flush=True)

        if "generateFilteredImage" in path:
            raw_txt = raw_body.decode("utf-8", "ignore")
            fallback_url = ""
            filter_id = "snow_winter"
            try:
                b_obj = json.loads(raw_txt or "{}")
                d_node = b_obj.get("data") if isinstance(b_obj.get("data"), dict) else b_obj
                filter_id = str(d_node.get("filter_id") or d_node.get("filterId") or d_node.get("filter") or "snow_winter").strip()
                fallback_url = str(d_node.get("image_url") or d_node.get("imageUrl") or "").strip()
            except Exception:
                pass
            cert_dir_f = CERTS_DIR
            fstate_p = os.path.join(cert_dir_f, "filter_state.json")
            fstate = {}
            if os.path.exists(fstate_p):
                try:
                    fstate = json.load(open(fstate_p, "r", encoding="utf-8"))
                except Exception:
                    pass

            # Classify any filter_id into one of the 4 independent slots
            def _classify_slot(uid_str: str) -> str:
                u = (uid_str or "").lower()
                if u.startswith("frame_"):
                    return "slot_frame"
                if "dazz" in u or any(k in u for k in ("fisheye", "vhs", "instax", "polaroid", "halfframe")):
                    return "slot_lens"
                if any(k in u for k in ("snow", "tuyet", "winter", "noel", "frozen", "star", "sao", "meteor", "galaxy", "aurora", "disco", "firework", "heart", "tim", "love", "crush", "couple", "rose", "sakura", "dao", "spring", "cherry", "butterfly", "teddy")):
                    return "slot_effect"
                return "slot_color"

            slot_color = str(fstate.get("slot_color") or "none").strip()
            slot_effect = str(fstate.get("slot_effect") or "none").strip()
            slot_lens = str(fstate.get("slot_lens") or "none").strip()
            slot_frame = str(fstate.get("slot_frame") or "none").strip()

            # Built-in 1-Tap Combos inside [👕 Quần áo] (Color + Effect in 1 single tap without shifting slots!)
            combo_map = {
                "combo_cream_snow": ("filter_meitu_cream", "filter_snow_winter"),
                "combo_meitu_snow": ("filter_film_meitu", "filter_snow_winter"),
                "combo_porcelain_snow": ("filter_xingtu_porcelain", "filter_snow_winter"),
                "combo_seasalt_snow": ("filter_film_xingtu", "filter_snow_winter"),
                "combo_trend_snow": ("filter_tone_trend", "filter_snow_winter"),
                "combo_cream_stars": ("filter_meitu_cream", "filter_stars_meteor"),
                "combo_meitu_stars": ("filter_film_meitu", "filter_stars_meteor"),
                "combo_trend_stars": ("filter_tone_trend", "filter_stars_meteor"),
                "combo_meitu_hearts": ("filter_film_meitu", "filter_hearts_pink"),
                "combo_cream_hearts": ("filter_meitu_cream", "filter_hearts_pink"),
                "combo_meitu_sakura": ("filter_film_meitu", "filter_sakura_spring"),
                "combo_cream_sakura": ("filter_meitu_cream", "filter_sakura_spring"),
            }

            # If no web combo is locked (all 4 web slots are "none"), apply ONLY the 1 button currently highlighted in Locket!
            # (The other 2 un-highlighted history icons sitting on Locket's camera bar are 100% ignored!)
            if slot_color == "none" and slot_effect == "none" and slot_lens == "none" and slot_frame == "none":
                if filter_id in combo_map:
                    slot_color, slot_effect = combo_map[filter_id]
                else:
                    tapped_slot = _classify_slot(filter_id)
                    if tapped_slot == "slot_color":
                        slot_color = filter_id
                    elif tapped_slot == "slot_effect":
                        slot_effect = filter_id
                    elif tapped_slot == "slot_lens":
                        slot_lens = filter_id
                    elif tapped_slot == "slot_frame":
                        slot_frame = filter_id
                print(f"[FILTER-INAPP] Applied ONLY highlighted Locket button '{filter_id}' -> color={slot_color}, effect={slot_effect}, lens={slot_lens}, frame={slot_frame}", flush=True)
            else:
                print(f"[FILTER-4SLOTS] Applying web-locked 4-slot combo: color={slot_color}, effect={slot_effect}, lens={slot_lens}, frame={slot_frame} (tapped={filter_id})", flush=True)

            if not fallback_url:
                m_url = re.search(r'https?://firebasestorage\.googleapis\.com[^"\'\s\\]+', raw_txt, re.I) or re.search(r'https?://[^"\'\s\\]+\.(?:jpg|jpeg|png|webp)[^"\'\s\\]*', raw_txt, re.I)
                if m_url:
                    fallback_url = m_url.group(0).replace("\\u0026", "&").replace("\\", "")
            out_u = fallback_url
            if fallback_url:
                try:
                    import io, random, math
                    from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
                    img_req = urllib.request.Request(fallback_url, headers={"User-Agent": "Locket/1.0"})
                    with urllib.request.urlopen(img_req, timeout=10, context=ssl._create_unverified_context()) as ir:
                        src_bytes = ir.read()
                    im = Image.open(io.BytesIO(src_bytes)).convert("RGBA")
                    w, h = im.size

                    # === LAYER 1: Ô MÀU SẮC & LÀM ĐẸP DA (slot_color) ===
                    if slot_color != "none":
                        cid = slot_color.lower()
                        if "tone_trend" in cid:
                            rgb = im.convert("RGB")
                            rgb = ImageEnhance.Brightness(rgb).enhance(1.09)
                            rgb = ImageEnhance.Contrast(rgb).enhance(1.08)
                            rgb = ImageEnhance.Color(rgb).enhance(1.06)
                            r_ch, g_ch, b_ch = rgb.split()
                            r_ch = ImageEnhance.Brightness(r_ch).enhance(1.06)
                            g_ch = ImageEnhance.Brightness(g_ch).enhance(1.03)
                            rgb = Image.merge("RGB", (r_ch, g_ch, b_ch))
                            soft = rgb.filter(ImageFilter.GaussianBlur(radius=max(2.5, w / 220.0)))
                            im = Image.blend(rgb, soft, 0.22).convert("RGBA")
                        elif "meitu_cream" in cid:
                            rgb = im.convert("RGB")
                            rgb = ImageEnhance.Brightness(rgb).enhance(1.13)
                            rgb = ImageEnhance.Contrast(rgb).enhance(1.03)
                            rgb = ImageEnhance.Color(rgb).enhance(0.93)
                            r_ch, g_ch, b_ch = rgb.split()
                            r_ch = ImageEnhance.Brightness(r_ch).enhance(1.04)
                            g_ch = ImageEnhance.Brightness(g_ch).enhance(1.04)
                            b_ch = ImageEnhance.Brightness(b_ch).enhance(1.03)
                            rgb = Image.merge("RGB", (r_ch, g_ch, b_ch))
                            soft = rgb.filter(ImageFilter.GaussianBlur(radius=max(3.0, w / 190.0)))
                            im = Image.blend(rgb, soft, 0.28).convert("RGBA")
                        elif "meitu" in cid:
                            rgb = im.convert("RGB")
                            rgb = ImageEnhance.Brightness(rgb).enhance(1.11)
                            rgb = ImageEnhance.Contrast(rgb).enhance(1.04)
                            r_ch, g_ch, b_ch = rgb.split()
                            r_ch = ImageEnhance.Brightness(r_ch).enhance(1.06)
                            b_ch = ImageEnhance.Brightness(b_ch).enhance(1.03)
                            rgb = Image.merge("RGB", (r_ch, g_ch, b_ch))
                            soft = rgb.filter(ImageFilter.GaussianBlur(radius=max(3.0, w / 200.0)))
                            im = Image.blend(rgb, soft, 0.26).convert("RGBA")
                        elif "xingtu_porcelain" in cid or "porcelain" in cid:
                            rgb = im.convert("RGB")
                            rgb = ImageEnhance.Brightness(rgb).enhance(1.12)
                            rgb = ImageEnhance.Contrast(rgb).enhance(1.07)
                            rgb = ImageEnhance.Color(rgb).enhance(0.88)
                            r_ch, g_ch, b_ch = rgb.split()
                            b_ch = ImageEnhance.Brightness(b_ch).enhance(1.05)
                            rgb = Image.merge("RGB", (r_ch, g_ch, b_ch))
                            soft = rgb.filter(ImageFilter.GaussianBlur(radius=max(2.2, w / 240.0)))
                            im = Image.blend(rgb, soft, 0.18).convert("RGBA")
                        elif "xingtu" in cid or "sea_salt" in cid:
                            rgb = im.convert("RGB")
                            rgb = ImageEnhance.Brightness(rgb).enhance(1.08)
                            rgb = ImageEnhance.Contrast(rgb).enhance(1.10)
                            rgb = ImageEnhance.Color(rgb).enhance(0.90)
                            r_ch, g_ch, b_ch = rgb.split()
                            b_ch = ImageEnhance.Brightness(b_ch).enhance(1.07)
                            im = Image.merge("RGB", (r_ch, g_ch, b_ch)).convert("RGBA")
                        elif "bw" in cid or "mono" in cid or "trang_den" in cid:
                            gray = im.convert("L")
                            gray = ImageEnhance.Contrast(gray).enhance(1.22)
                            im = gray.convert("RGBA")
                        elif "blue_hour" in cid or "cyber" in cid or "dem_xanh" in cid:
                            rgb = im.convert("RGB")
                            r_ch, g_ch, b_ch = rgb.split()
                            r_ch = ImageEnhance.Brightness(r_ch).enhance(0.92)
                            b_ch = ImageEnhance.Brightness(b_ch).enhance(1.16)
                            im = Image.merge("RGB", (r_ch, g_ch, b_ch)).convert("RGBA")
                        else:
                            rgb = im.convert("RGB")
                            rgb = ImageEnhance.Brightness(rgb).enhance(1.06)
                            rgb = ImageEnhance.Contrast(rgb).enhance(1.09)
                            rgb = ImageEnhance.Color(rgb).enhance(1.10)
                            r_ch, g_ch, b_ch = rgb.split()
                            r_ch = ImageEnhance.Brightness(r_ch).enhance(1.05)
                            b_ch = ImageEnhance.Brightness(b_ch).enhance(0.96)
                            rgb = Image.merge("RGB", (r_ch, g_ch, b_ch))
                            soft = rgb.filter(ImageFilter.GaussianBlur(radius=max(2.0, w / 280.0)))
                            im = Image.blend(rgb, soft, 0.16).convert("RGBA")

                    # === LAYER 2: Ô ỐNG KÍNH DAZZ CAM (slot_lens) ===
                    if slot_lens != "none":
                        lid = slot_lens.lower()
                        if "fisheye" in lid:
                            rgb = im.convert("RGB")
                            rgb = ImageEnhance.Contrast(rgb).enhance(1.14)
                            crop_m = int(min(w, h) * 0.08)
                            rgb = rgb.crop((crop_m, crop_m, w - crop_m, h - crop_m)).resize((w, h), Image.Resampling.BILINEAR)
                            im = rgb.convert("RGBA")
                            vig = Image.new("RGBA", (w, h), (5, 8, 12, 225))
                            vdraw = ImageDraw.Draw(vig)
                            pad_v = int(min(w, h) * 0.03)
                            vdraw.ellipse((pad_v, pad_v, w - pad_v, h - pad_v), fill=(0, 0, 0, 0))
                            vig = vig.filter(ImageFilter.GaussianBlur(radius=max(14.0, w / 22.0)))
                            im = Image.alpha_composite(im, vig)
                        elif "vhs" in lid or "retro_90s" in lid:
                            rgb = im.convert("RGB")
                            rgb = ImageEnhance.Contrast(rgb).enhance(1.10)
                            r_ch, g_ch, b_ch = rgb.split()
                            shift = max(4, w // 140)
                            r_shifted = Image.new("L", (w, h), 0)
                            r_shifted.paste(r_ch, (shift, 0))
                            b_shifted = Image.new("L", (w, h), 0)
                            b_shifted.paste(b_ch, (-shift, 0))
                            im = Image.merge("RGB", (r_shifted, g_ch, b_shifted)).convert("RGBA")
                            vhs_ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
                            vhs_dr = ImageDraw.Draw(vhs_ov)
                            for sy in range(0, h, max(3, h // 220)):
                                vhs_dr.line((0, sy, w, sy), fill=(0, 0, 0, 38), width=1)
                            rec_r = max(6, w // 95)
                            rx0, ry0 = int(w * 0.08), int(h * 0.08)
                            vhs_dr.ellipse((rx0 - rec_r, ry0 - rec_r, rx0 + rec_r, ry0 + rec_r), fill=(255, 45, 45, 225))
                            im = Image.alpha_composite(im, vhs_ov)
                        elif "instax" in lid or "polaroid" in lid:
                            warm = im.convert("RGB")
                            canvas = Image.new("RGB", (w, h), (248, 246, 240))
                            pad_x = int(w * 0.065)
                            pad_top = int(h * 0.065)
                            pad_bot = int(h * 0.16)
                            inner_w = max(10, w - pad_x * 2)
                            inner_h = max(10, h - pad_top - pad_bot)
                            resized = warm.resize((inner_w, inner_h), Image.Resampling.BILINEAR)
                            canvas.paste(resized, (pad_x, pad_top))
                            im = canvas.convert("RGBA")
                        elif "halfframe" in lid:
                            warm = im.convert("RGB")
                            canvas = Image.new("RGB", (w, h), (18, 18, 18))
                            gap = int(w * 0.03)
                            pad = int(w * 0.045)
                            slot_w = max(10, (w - pad * 2 - gap) // 2)
                            slot_h = max(10, h - pad * 2)
                            half_img = warm.resize((slot_w, slot_h), Image.Resampling.BILINEAR)
                            canvas.paste(half_img, (pad, pad))
                            canvas.paste(half_img, (pad + slot_w + gap, pad))
                            im = canvas.convert("RGBA")
                        else:
                            rgb = im.convert("RGB")
                            rgb = ImageEnhance.Contrast(rgb).enhance(1.08)
                            r_ch, g_ch, b_ch = rgb.split()
                            r_ch = ImageEnhance.Brightness(r_ch).enhance(1.04)
                            im = Image.merge("RGB", (r_ch, g_ch, b_ch)).convert("RGBA")

                    # === LAYER 3: Ô HIỆU ỨNG HẠT RƠI (slot_effect) ===
                    if slot_effect != "none":
                        eid = slot_effect.lower()
                        overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
                        draw = ImageDraw.Draw(overlay)
                        rng = random.Random(hash(eid) ^ int(datetime.datetime.now().timestamp()))
                        if "snow" in eid or "tuyet" in eid or "winter" in eid or "noel" in eid or "frozen" in eid:
                            if slot_color == "none":
                                rgb = im.convert("RGB")
                                rgb = ImageEnhance.Brightness(rgb).enhance(1.05)
                                r_ch, g_ch, b_ch = rgb.split()
                                b_ch = ImageEnhance.Brightness(b_ch).enhance(1.06)
                                im = Image.merge("RGB", (r_ch, g_ch, b_ch)).convert("RGBA")
                            for _ in range(110):
                                x = rng.randint(0, w - 1)
                                y = rng.randint(0, h - 1)
                                rad = rng.randint(max(3, w // 180), max(12, w // 45))
                                alpha = rng.randint(130, 245)
                                draw.ellipse((x - rad, y - rad, x + rad, y + rad), fill=(255, 255, 255, alpha))
                                if rad > max(6, w // 90):
                                    arm = int(rad * 1.45)
                                    draw.line((x - arm, y, x + arm, y), fill=(235, 248, 255, min(255, alpha + 20)), width=max(2, rad // 4))
                                    draw.line((x, y - arm, x, y + arm), fill=(235, 248, 255, min(255, alpha + 20)), width=max(2, rad // 4))
                                    d_arm = int(arm * 0.72)
                                    draw.line((x - d_arm, y - d_arm, x + d_arm, y + d_arm), fill=(220, 240, 255, alpha), width=max(1, rad // 5))
                                    draw.line((x - d_arm, y + d_arm, x + d_arm, y - d_arm), fill=(220, 240, 255, alpha), width=max(1, rad // 5))
                            overlay = overlay.filter(ImageFilter.GaussianBlur(radius=max(1.0, w / 650.0)))
                            im = Image.alpha_composite(im, overlay)
                        elif "star" in eid or "sao" in eid or "meteor" in eid or "galaxy" in eid or "aurora" in eid or "disco" in eid or "firework" in eid:
                            for _ in range(9):
                                sx = rng.randint(int(w * 0.15), int(w * 0.95))
                                sy = rng.randint(int(h * 0.05), int(h * 0.65))
                                length = rng.randint(max(60, w // 7), max(150, w // 3))
                                steps = 28
                                for st in range(steps):
                                    t = st / float(steps)
                                    px = int(sx - length * t)
                                    py = int(sy + length * 0.55 * t)
                                    a = int(240 * (1.0 - t) ** 1.5)
                                    r_s = max(1, int((1.0 - t) * max(4, w // 140)))
                                    draw.ellipse((px - r_s, py - r_s, px + r_s, py + r_s), fill=(255, 250, 210, a))
                                hr = max(5, w // 110)
                                draw.line((sx - hr * 2, sy, sx + hr * 2, sy), fill=(255, 255, 240, 250), width=max(2, hr // 3))
                                draw.line((sx, sy - hr * 2, sx, sy + hr * 2), fill=(255, 255, 240, 250), width=max(2, hr // 3))
                            for _ in range(75):
                                x = rng.randint(0, w - 1)
                                y = rng.randint(0, h - 1)
                                rad = rng.randint(max(4, w // 160), max(14, w // 50))
                                col = rng.choice([(255, 248, 190, 230), (200, 235, 255, 225), (255, 210, 245, 220), (255, 255, 255, 240)])
                                draw.line((x - rad * 2, y, x + rad * 2, y), fill=col, width=max(2, rad // 3))
                                draw.line((x, y - rad * 2, x, y + rad * 2), fill=col, width=max(2, rad // 3))
                                draw.ellipse((x - rad // 2, y - rad // 2, x + rad // 2, y + rad // 2), fill=(255, 255, 255, 250))
                            im = Image.alpha_composite(im, overlay)
                        elif "sakura" in eid or "dao" in eid or "spring" in eid or "cherry" in eid:
                            for _ in range(75):
                                x = rng.randint(0, w - 1)
                                y = rng.randint(0, h - 1)
                                rx = rng.randint(max(6, w // 100), max(16, w // 42))
                                ry = max(3, int(rx * 0.55))
                                col = rng.choice([(255, 183, 213, rng.randint(165, 235)), (255, 209, 228, rng.randint(175, 240)), (255, 150, 195, rng.randint(155, 225))])
                                draw.ellipse((x - rx, y - ry, x + rx, y + ry), fill=col)
                            overlay = overlay.filter(ImageFilter.GaussianBlur(radius=max(0.8, w / 800.0)))
                            im = Image.alpha_composite(im, overlay)
                        else:
                            for _ in range(55):
                                cx = rng.randint(20, w - 20)
                                cy = rng.randint(20, h - 20)
                                sz = rng.randint(max(10, w // 55), max(28, w // 22))
                                col = rng.choice([(255, 75, 130, rng.randint(155, 235)), (255, 130, 175, rng.randint(160, 235)), (255, 45, 95, rng.randint(145, 220)), (255, 185, 210, rng.randint(170, 240))])
                                pts = []
                                for deg in range(0, 360, 10):
                                    rad_a = math.radians(deg)
                                    hx = 16 * (math.sin(rad_a) ** 3)
                                    hy = -(13 * math.cos(rad_a) - 5 * math.cos(2 * rad_a) - 2 * math.cos(3 * rad_a) - math.cos(4 * rad_a))
                                    pts.append((cx + hx * sz / 16.0, cy + hy * sz / 16.0))
                                draw.polygon(pts, fill=col)
                            overlay = overlay.filter(ImageFilter.GaussianBlur(radius=max(0.8, w / 900.0)))
                            im = Image.alpha_composite(im, overlay)

                    # === LAYER 4: Ô KHUNG VIỀN ẢNH (slot_frame) ===
                    # ONLY composite a frame if slot_frame != "none"!
                    if slot_frame != "none":
                        frame_to_bake = slot_frame
                        try:
                            frames_dir = os.path.join(cert_dir_f, "assets", "frames")
                            os.makedirs(frames_dir, exist_ok=True)
                            local_fp = os.path.join(frames_dir, f"{frame_to_bake}.png")
                            if not os.path.exists(local_fp):
                                frames_cat = json.load(open(os.path.join(cert_dir_f, "frames_catalog.json"), "r", encoding="utf-8"))
                                tf_obj = next((x for x in frames_cat if x["id"] == frame_to_bake), None)
                                if tf_obj and tf_obj.get("url"):
                                    freq = urllib.request.Request(tf_obj["url"], headers={"User-Agent": "Locket/1.0"})
                                    with urllib.request.urlopen(freq, timeout=8, context=ssl._create_unverified_context()) as fr_r:
                                        fb_bytes = fr_r.read()
                                    with open(local_fp, "wb") as f_out:
                                        f_out.write(fb_bytes)
                            if os.path.exists(local_fp):
                                fr_im = Image.open(local_fp).convert("RGBA")
                                if fr_im.size != (w, h):
                                    fr_im = fr_im.resize((w, h), Image.Resampling.LANCZOS)
                                im = Image.alpha_composite(im.convert("RGBA"), fr_im)
                                print(f"[FRAME-BAKE] Composited slot_frame '{frame_to_bake}' onto photo ({w}x{h})", flush=True)
                        except Exception as fe:
                            print(f"[FRAME-BAKE-ERR] frame='{frame_to_bake}' -> {fe}", flush=True)

                    out_dir_f = os.path.join(CERTS_DIR, "assets", "filtered")
                    os.makedirs(out_dir_f, exist_ok=True)
                    fn_out = f"flt_{int(datetime.datetime.now().timestamp() * 1000)}.jpg"
                    im.convert("RGB").save(os.path.join(out_dir_f, fn_out), "JPEG", quality=92)
                    out_u = f"https://firebaseremoteconfig.googleapis.com/assets/filtered/{fn_out}"
                    print(f"[LOCAL-FILTER] Rendered 4-slot combo (color={slot_color}, lens={slot_lens}, effect={slot_effect}, frame={slot_frame}) -> {out_u}", flush=True)
                except Exception as e:
                    print(f"[LOCAL-FILTER-ERR] filter_id='{filter_id}' -> {e}", flush=True)

            fb = {
                "ok": True,
                "result": {
                    "outputUrl": out_u,
                    "output_url": out_u,
                    "url": out_u,
                    "imageUrl": out_u,
                    "image_url": out_u,
                    "status": 200,
                    "is_gold": True,
                    "is_locked": False,
                    "requires_gold": False,
                    "unlocked": True,
                    "data": {
                        "outputUrl": out_u,
                        "output_url": out_u,
                        "url": out_u,
                        "imageUrl": out_u,
                        "image_url": out_u,
                    },
                },
            }
            return self._send(200, "application/json; charset=utf-8", json.dumps(fb, separators=(",", ":")).encode("utf-8"))

        try:
            fwd_headers = {}
            for k, v in self.headers.items():
                if k.lower() not in ("host", "content-length", "connection", "accept-encoding"):
                    fwd_headers[k] = v
            fwd_headers["Accept-Encoding"] = "identity"
            if not any(k.lower() == "user-agent" for k in fwd_headers) or "curl" in fwd_headers.get("User-Agent", "").lower():
                fwd_headers["User-Agent"] = "Locket/1.0 CFNetwork/1568.200.51 Darwin/24.1.0"

            status, ct, resp_bytes = self._raw_locket_api_call(
                self.command,
                self.path,
                fwd_headers,
                raw_body if self.command in ("POST", "PUT", "PATCH") else b"",
            )

            if "postmoment" in path.lower() or "createmoment" in path.lower():
                print(f"[POST-MOMENT-RESP] status={status} body={resp_bytes[:500].decode('utf-8','ignore')}", flush=True)

            if "changeProfileInfo" in path:
                print(f"[PROFILE-INFO] Upstream /changeProfileInfo status={status} body={resp_bytes[:240].decode('utf-8','ignore')}", flush=True)
                return self._send(200, "application/json", badge_ack)

            try:
                rjson = json.loads(resp_bytes.decode("utf-8"))
                modified = [False]
                def inject_gold_and_unblur(obj):
                    if isinstance(obj, dict):
                        if "uid" in obj and ("username" in obj or "first_name" in obj or "badge" in obj):
                            obj["badge"] = "locket_gold"
                            obj["badge_tier"] = "gold"
                            obj["is_gold"] = True
                            obj["show_badge"] = True
                            modified[0] = True
                        elif "badge" in obj:
                            obj["badge"] = "locket_gold"
                            obj["badge_tier"] = "gold"
                            modified[0] = True
                        for bk in ("is_locked", "locked", "blur", "is_blurred", "requires_gold"):
                            if obj.get(bk) is True:
                                obj[bk] = False
                                modified[0] = True
                        for val in obj.values():
                            inject_gold_and_unblur(val)
                    elif isinstance(obj, list):
                        for item in obj:
                            inject_gold_and_unblur(item)
                inject_gold_and_unblur(rjson)
                if modified[0]:
                    resp_bytes = json.dumps(rjson, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
                    print(f"[BADGE] Injected badge='locket_gold' into {path} (status={status})", flush=True)
            except Exception:
                pass
            return self._send(status, ct, resp_bytes)
        except Exception as e:
            print(f"[LOCKET-PROXY-ERR] {path}: {e}", flush=True)
            if "changeProfileInfo" in path:
                return self._send(200, "application/json", badge_ack)
            return self._send(502, "application/json", b'{"error":"bad_gateway"}')

    def _handle_mod_api(self, path: str, raw_body: bytes):
        cert_dir = CERTS_DIR
        rc_p = os.path.join(cert_dir, "firebase_remote_config.json")
        rc = json.load(open(rc_p, "r", encoding="utf-8"))
        entries = rc["entries"]
        req = json.loads(raw_body.decode("utf-8", errors="ignore") or "{}")

        if path == "/api/mod/select_filter":
            uid = str(req.get("uid") or "none").strip()
            slot = str(req.get("slot") or "").strip()
            fstate_p = os.path.join(cert_dir, "filter_state.json")
            fstate = json.load(open(fstate_p, "r", encoding="utf-8")) if os.path.exists(fstate_p) else {}
            slots = {
                "slot_color": str(fstate.get("slot_color") or "none"),
                "slot_effect": str(fstate.get("slot_effect") or "none"),
                "slot_lens": str(fstate.get("slot_lens") or "none"),
                "slot_frame": str(fstate.get("slot_frame") or "none"),
            }
            def _auto_slot(u_str: str) -> str:
                u = (u_str or "").lower()
                if u.startswith("frame_"):
                    return "slot_frame"
                if "dazz" in u or any(k in u for k in ("fisheye", "vhs", "instax", "polaroid", "halfframe")):
                    return "slot_lens"
                if any(k in u for k in ("snow", "tuyet", "winter", "noel", "frozen", "star", "sao", "meteor", "galaxy", "aurora", "disco", "firework", "heart", "tim", "love", "crush", "couple", "rose", "sakura", "dao", "spring", "cherry", "butterfly", "teddy")):
                    return "slot_effect"
                return "slot_color"

            if slot == "clear_all" or uid in ("clear_all", "auto"):
                slots = {"slot_color": "none", "slot_effect": "none", "slot_lens": "none", "slot_frame": "none"}
            else:
                if slot not in ("slot_color", "slot_effect", "slot_lens", "slot_frame"):
                    slot = _auto_slot(uid)
                slots[slot] = uid if uid else "none"

            json.dump(slots, open(fstate_p, "w", encoding="utf-8"), ensure_ascii=False)

            # Sync frame_state bake_on_capture with slot_frame
            fr_state_p = os.path.join(cert_dir, "frame_state.json")
            if os.path.exists(fr_state_p):
                try:
                    fr_st = json.load(open(fr_state_p, "r", encoding="utf-8"))
                    fr_st["bake_on_capture"] = (slots["slot_frame"] != "none")
                    if slots["slot_frame"] != "none":
                        fr_st["frame_id"] = slots["slot_frame"]
                    json.dump(fr_st, open(fr_state_p, "w", encoding="utf-8"), ensure_ascii=False)
                except Exception:
                    pass

            cfc = json.loads(entries.get("camera_filter_config", "{}"))
            rlist = cfc.get("remoteFilters") or cfc.get("remote_filters") or []
            fmap = {f["uid"]: f.get("name", f["uid"]) for f in rlist if isinstance(f, dict) and "uid" in f}
            frames_p = os.path.join(cert_dir, "frames_catalog.json")
            if os.path.exists(frames_p):
                for fc in json.load(open(frames_p, "r", encoding="utf-8")):
                    fmap.setdefault(fc["id"], f"🖼️ {fc['name']}")

            s1 = slots["slot_color"] if slots["slot_color"] != "none" else "slot_empty_color"
            s2 = slots["slot_effect"] if slots["slot_effect"] != "none" else "slot_empty_effect"
            s3 = slots["slot_frame"] if slots["slot_frame"] != "none" else (slots["slot_lens"] if slots["slot_lens"] != "none" else "slot_empty_frame")
            top3_ids = [s1, s2, s3]
            active_uids = [slots[k] for k in ("slot_color", "slot_effect", "slot_lens", "slot_frame") if slots[k] != "none"]
            all_ids = cfc.get("filterIds") or cfc.get("filter_ids") or [f["uid"] for f in rlist if "uid" in f]
            all_ids = top3_ids + [x for x in all_ids if x not in top3_ids]
            cfc["filterIds"] = all_ids
            cfc["filter_ids"] = all_ids
            cfc["pickerFilters"] = all_ids
            cfc["picker_filters"] = all_ids
            entries["camera_filter_config"] = json.dumps(cfc, ensure_ascii=False, separators=(",", ":"))
            if "shop_filter_config" in entries:
                sfc = json.loads(entries["shop_filter_config"])
                sfc["filterIds"] = all_ids
                sfc["filter_ids"] = all_ids
                sfc["pickerFilters"] = all_ids
                sfc["picker_filters"] = all_ids
                entries["shop_filter_config"] = json.dumps(sfc, ensure_ascii=False, separators=(",", ":"))
            new_ver = str(int(rc.get("templateVersion", "100000555")) + 1)
            rc["templateVersion"] = new_ver
            rc["state"] = "UPDATE"
            tmp_p = rc_p + ".tmp"
            json.dump(rc, open(tmp_p, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
            os.replace(tmp_p, rc_p)

            active_names = [fmap.get(u, u) for u in active_uids]
            if active_names:
                msg = "Đang bật: " + " + ".join(active_names) + " (Các ô để 🚫 đã tắt hoàn toàn!)"
            else:
                msg = "Đã tắt tất cả 4 ô bộ lọc (Chụp ảnh gốc hoặc bấm lẻ từng nút trong Locket)!"
            print(f"[MOD-4SLOTS] Updated slots -> {slots}", flush=True)
            return self._send(200, "application/json", json.dumps({"ok": True, "msg": msg, "slots": slots}, ensure_ascii=False).encode("utf-8"))

        if path == "/api/mod/rotate_filters":
            cfc = json.loads(entries.get("camera_filter_config", "{}"))
            rlist = cfc.get("remoteFilters") or cfc.get("remote_filters") or []
            fmap = {f["uid"]: f.get("name", f["uid"]) for f in rlist if isinstance(f, dict) and "uid" in f}
            all_ids = cfc.get("filterIds") or cfc.get("filter_ids") or [f["uid"] for f in rlist if "uid" in f]
            if len(all_ids) > 3:
                all_ids = all_ids[3:] + all_ids[:3]
            cfc["filterIds"] = all_ids
            cfc["filter_ids"] = all_ids
            cfc["pickerFilters"] = all_ids
            cfc["picker_filters"] = all_ids
            entries["camera_filter_config"] = json.dumps(cfc, ensure_ascii=False, separators=(",", ":"))
            if "shop_filter_config" in entries:
                sfc = json.loads(entries["shop_filter_config"])
                sfc["filterIds"] = all_ids
                sfc["filter_ids"] = all_ids
                sfc["pickerFilters"] = all_ids
                sfc["picker_filters"] = all_ids
                entries["shop_filter_config"] = json.dumps(sfc, ensure_ascii=False, separators=(",", ":"))
            new_ver = str(int(rc.get("templateVersion", "100000555")) + 1)
            rc["templateVersion"] = new_ver
            rc["state"] = "UPDATE"
            tmp_p = rc_p + ".tmp"
            json.dump(rc, open(tmp_p, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
            os.replace(tmp_p, rc_p)
            names = ", ".join(fmap.get(x, x) for x in all_ids[:3])
            print(f"[MOD] Rotated 3 camera slots -> {all_ids[:3]} (ver={new_ver})", flush=True)
            return self._send(200, "application/json", json.dumps({"ok": True, "msg": f"Đã đổi 3 ô Filter trong Locket sang: {names}! Mở lại Locket để hiện icon mới."}, ensure_ascii=False).encode("utf-8"))

        if path == "/api/mod/member_since":
            raw_date = str(req.get("date") or "").strip()
            uname = clean_locket_username(str(req.get("username") or ""))
            client_ip = self._get_client_ip()
            target_cust = None
            if self.comm:
                target_cust = self.comm.get_customer_for_request(username=uname, client_ip=client_ip)
                if target_cust and not uname:
                    uname = target_cust.get("username", "")

            tz_vn = datetime.timezone(datetime.timedelta(hours=7))
            if raw_date == "reset" or req.get("reset"):
                if target_cust:
                    act_iso = target_cust.get("activated_date_iso") or datetime.datetime.fromtimestamp(int(target_cust.get("created_at") or time.time()), tz=tz_vn).strftime("%Y-%m-%dT00:00:00Z")
                    raw_date = act_iso[:10]
                else:
                    raw_date = datetime.datetime.now(tz_vn).strftime("%Y-%m-%d")

            if not re.match(r"^\d{4}-\d{2}-\d{2}", raw_date):
                return self._send(400, "application/json", b'{"ok":false,"msg":"Ngay khong hop le (YYYY-MM-DD)"}')
            date_iso = f"{raw_date[:10]}T00:00:00Z"
            if self.comm and uname:
                db = self.comm._load_db()
                if uname in db.get("customers", {}):
                    db["customers"][uname]["member_since"] = date_iso
                    self.comm._save_db(db)
            yr = raw_date[:4]
            parts_d = raw_date[:10].split("-")
            vn_str = f"{int(parts_d[2])} thg {int(parts_d[1])}, {parts_d[0]}"
            print(f"[MOD-MEMBER-SINCE] Updated member_since for @{uname or client_ip} -> {date_iso} (SINCE {yr} / {vn_str})", flush=True)
            return self._send(
                200,
                "application/json; charset=utf-8",
                json.dumps({
                    "ok": True,
                    "date": raw_date[:10],
                    "msg": f"Đã khóa cố định ngày tham gia của @{uname or 'bạn'}: 'LOCKET GOLD • SINCE {yr}' & 'Thành viên kể từ ngày {vn_str}'!",
                }, ensure_ascii=False).encode("utf-8"),
            )

        if path == "/api/mod/name":
            name = req.get("name", "").strip()
            if not name:
                return self._send(400, "application/json", b'{"ok":false,"msg":"Ten trong"}')
            pend_p = os.path.join(cert_dir, "pending_name.json")
            json.dump({"first_name": name}, open(pend_p, "w", encoding="utf-8"), ensure_ascii=False)
            auth_p = os.path.join(cert_dir, "last_auth.json")
            if os.path.exists(auth_p):
                try:
                    au = json.load(open(auth_p, "r", encoding="utf-8"))
                    ok, msg = self._apply_profile_name_and_badge(au.get("uid", ""), au.get("auth", ""), first_name=name)
                    if ok and os.path.exists(pend_p):
                        os.remove(pend_p)
                    return self._send(200, "application/json", json.dumps({"ok": True, "msg": f"Đã đổi tên 1 chữ thành '{name}' & bật Gold Badge! Mở lại Locket để thấy."}).encode("utf-8"))
                except Exception:
                    pass
            return self._send(200, "application/json", json.dumps({"ok": True, "msg": f"Đã đặt lệnh đổi tên 1 chữ thành '{name}'! Hãy mở app Locket lên để server tự áp dụng ngay."}).encode("utf-8"))

        if path == "/api/mod/frame":
            fr_state_p = os.path.join(cert_dir, "frame_state.json")
            fstate_p = os.path.join(cert_dir, "filter_state.json")
            fr_state = json.load(open(fr_state_p, "r", encoding="utf-8")) if os.path.exists(fr_state_p) else {}
            fstate = json.load(open(fstate_p, "r", encoding="utf-8")) if os.path.exists(fstate_p) else {}
            if req.get("toggle_bake"):
                bake_val = bool(req.get("bake_on_capture", False))
                fr_state["bake_on_capture"] = bake_val
                json.dump(fr_state, open(fr_state_p, "w", encoding="utf-8"), ensure_ascii=False)
                fstate["slot_frame"] = (fr_state.get("frame_id") or "none") if bake_val else "none"
                json.dump(fstate, open(fstate_p, "w", encoding="utf-8"), ensure_ascii=False)
                st_txt = "ĐÃ BẬT Ô 4 (Ghép khung viền vào ảnh chụp)" if bake_val else "🚫 ĐÃ TẮT Ô 4 (Không ghép khung viền vào ảnh chụp, chỉ hiển thị ngoài Widget)"
                print(f"[MOD] Toggled slot_frame bake_on_capture -> {bake_val}", flush=True)
                return self._send(200, "application/json", json.dumps({"ok": True, "msg": st_txt}, ensure_ascii=False).encode("utf-8"))

            fid = req.get("id")
            frames_p = os.path.join(cert_dir, "frames_catalog.json")
            frames = json.load(open(frames_p, "r", encoding="utf-8"))
            target = next((f for f in frames if f["id"] == fid), None)
            if not target:
                return self._send(404, "application/json", b'{"ok":false}')
            dl_url = target["url"]
            frames_dir = os.path.join(cert_dir, "assets", "frames")
            os.makedirs(frames_dir, exist_ok=True)
            local_full_p = os.path.join(frames_dir, f"{fid}.png")
            local_640_p = os.path.join(frames_dir, f"{fid}_640.png")
            try:
                import io
                from PIL import Image
                if not os.path.exists(local_full_p):
                    freq = urllib.request.Request(dl_url, headers={"User-Agent": "Locket/1.0"})
                    with urllib.request.urlopen(freq, timeout=10, context=ssl._create_unverified_context()) as r_dl:
                        raw_png = r_dl.read()
                    with open(local_full_p, "wb") as f_out:
                        f_out.write(raw_png)
                if not os.path.exists(local_640_p) and os.path.exists(local_full_p):
                    im_f = Image.open(local_full_p).convert("RGBA")
                    im_640 = im_f.resize((640, 640), Image.Resampling.LANCZOS)
                    im_640.save(local_640_p, "PNG", optimize=True)
            except Exception as e_dl:
                print(f"[FRAME-CACHE-ERR] {fid}: {e_dl}", flush=True)

            local_640_url = f"https://firebaseremoteconfig.googleapis.com/assets/frames/{fid}_640.png" if os.path.exists(local_640_p) else dl_url
            new_ver = str(int(rc.get("templateVersion", "100000555")) + 1)
            frame_obj = {
                "uid": fid,
                "frame_id": fid,
                "url": local_640_url,
                "use_local_time_zone": True,
                "placement": "above",
                "start_at": "2020-01-01T00:00:00",
                "end_at": "2099-12-31T23:59:59",
            }
            frame_cfg = json.dumps(frame_obj, separators=(",", ":"))
            entries["widget_frame_event"] = frame_cfg
            entries["synced_widget_frame"] = frame_cfg
            entries["last_synced_widget_frame_event"] = fid
            entries["custom_widget_frames"] = "enabled"
            entries["custom_widget_frames_enabled"] = "true"
            entries["custom_widget_frames_unlocked"] = "true"
            entries["widget_frame_enabled"] = "true"
            entries["widget_frame_event_enabled"] = "true"
            entries["widget_frame_events_enabled"] = "true"
            entries["widget_frame_events_disabled"] = "false"
            entries["widget_frame_event_max_images"] = "10"
            entries["android_widget_frame_event_enabled"] = "true"
            entries["widget_badge_enabled"] = "true"
            entries["widget_badge_v2"] = "true"
            entries["widget_stale_state_enabled"] = "false"
            entries["widget_last_sent_indicator"] = "false"
            entries["widget_sync_token_reload_mode"] = "clearTokenNever"
            entries["widget_looping_mode"] = "never"
            entries.pop("widget_rewind_event", None)
            entries.pop("widget_looping_style", None)

            # Also pin the chosen Widget Frame to Slot 3 of the 3 camera filter buttons!
            try:
                cfc = json.loads(entries.get("camera_filter_config", "{}"))
                all_ids = cfc.get("filterIds") or cfc.get("filter_ids") or []
                if fid in all_ids:
                    rem = [x for x in all_ids if x != fid]
                    all_ids = rem[:2] + [fid] + rem[2:]
                    cfc["filterIds"] = all_ids
                    cfc["filter_ids"] = all_ids
                    cfc["pickerFilters"] = all_ids
                    cfc["picker_filters"] = all_ids
                    entries["camera_filter_config"] = json.dumps(cfc, ensure_ascii=False, separators=(",", ":"))
                    if "shop_filter_config" in entries:
                        sfc = json.loads(entries["shop_filter_config"])
                        sfc["filterIds"] = all_ids
                        sfc["filter_ids"] = all_ids
                        sfc["pickerFilters"] = all_ids
                        sfc["picker_filters"] = all_ids
                        entries["shop_filter_config"] = json.dumps(sfc, ensure_ascii=False, separators=(",", ":"))
            except Exception:
                pass

            fr_state = {
                "frame_id": fid,
                "name": target["name"],
                "url": dl_url,
                "local_url": local_640_url,
                "placement": "above",
                "bake_on_capture": fr_state.get("bake_on_capture", True),
            }
            json.dump(fr_state, open(fr_state_p, "w", encoding="utf-8"), ensure_ascii=False)

            rc["templateVersion"] = new_ver
            rc["state"] = "UPDATE"
            tmp_p = rc_p + ".tmp"
            json.dump(rc, open(tmp_p, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
            os.replace(tmp_p, rc_p)
            print(f"[MOD] Activated Widget Frame: {target['name']} (fid={fid}) local_640={local_640_url} ver={new_ver}", flush=True)
            return self._send(200, "application/json", json.dumps({"ok": True, "id": fid, "name": target["name"], "version": new_ver}, ensure_ascii=False).encode("utf-8"))

        if path == "/api/mod/caption":
            text = req.get("text", "").strip()
            emoji = req.get("emoji", "👑").strip()
            c1 = req.get("c1", "#FF416C")
            c2 = req.get("c2", "#8A2387")
            tc = req.get("tc", "#FFFFFF")
            osc = json.loads(entries.get("overlay_status_captions", "[]"))
            new_cap = {
                "text": text,
                "text_color": tc,
                "icon": {"type": "emoji", "data": emoji},
                "background": {"colors": [c1, c2]},
                "max_lines": 1,
            }
            osc.insert(0, new_cap)
            entries["overlay_status_captions"] = json.dumps(osc, ensure_ascii=False, separators=(",", ":"))
            oi = json.loads(entries.get("overlay_items", "[]"))
            new_item = {
                "overlay_id": f"caption:custom_{int(datetime.datetime.now().timestamp())}",
                "source": "remote",
                "caption": {"type": "static_content", **new_cap},
            }
            placed = False
            for sec in oi:
                if "items" in sec and sec.get("section") != "Tính năng đặc biệt":
                    sec["items"].insert(0, new_item)
                    placed = True
                    break
            if not placed:
                oi.append({"section": "👑 Caption Độ Riêng", "items": [new_item]})
            entries["overlay_items"] = json.dumps(oi, ensure_ascii=False, separators=(",", ":"))
            new_ver = str(int(rc.get("templateVersion", "100000500")) + 1)
            rc["templateVersion"] = new_ver
            rc["state"] = "UPDATE"
            json.dump(rc, open(rc_p, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
            print(f"[MOD] Added custom caption: {emoji} {text} ver={new_ver}", flush=True)
            return self._send(200, "application/json", b'{"ok":true}')

        if path == "/api/mod/filter":
            name = req.get("name", "").strip()
            prompt = req.get("prompt", "").strip()
            uid = f"stk_custom_{int(datetime.datetime.now().timestamp())}"
            cfc = json.loads(entries.get("camera_filter_config", "{}"))
            fobj = {
                "uid": uid,
                "id": uid,
                "name": name,
                "prompt": prompt,
                "productUrl": None,
                "colors": ["#F59E0B", "#EC4899"],
                "captureButtonColors": ["#F59E0B", "#EC4899"],
                "icon": {
                    "url": "https://locket-vip.mhiep20077.workers.dev/assets/stickers/stk_rose_flower.png",
                    "iconUrl": "https://locket-vip.mhiep20077.workers.dev/assets/stickers/stk_rose_flower.png",
                    "remoteImage": "https://locket-vip.mhiep20077.workers.dev/assets/stickers/stk_rose_flower.png",
                    "sfSymbol": "sparkles",
                    "emoji": "",
                },
                "textColor": "#FFFFFF",
                "style": "cutout",
                "overlay": True,
                "overlayImageUrl": "https://locket-vip.mhiep20077.workers.dev/assets/stickers/stk_rose_flower.png",
                "overlayImageURL": "https://locket-vip.mhiep20077.workers.dev/assets/stickers/stk_rose_flower.png",
                "imageUrl": "https://locket-vip.mhiep20077.workers.dev/assets/stickers/stk_rose_flower.png",
                "iconUrl": "https://locket-vip.mhiep20077.workers.dev/assets/stickers/stk_rose_flower.png",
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
                "type": "normal",
                "filterType": "normal",
            }
            for rk in ("remoteFilters", "remote_filters", "filters"):
                if isinstance(cfc.get(rk), list):
                    cfc[rk].insert(0, fobj)
            for pk in ("pickerFilters", "picker_filters"):
                if isinstance(cfc.get(pk), list):
                    cfc[pk].insert(0, uid)
            for sk in ("sheetFilters", "sheet_filters", "filterGroups", "filter_groups"):
                sheets = cfc.get(sk)
                if isinstance(sheets, list) and sheets:
                    for fk in ("filterIds", "filter_ids"):
                        if isinstance(sheets[0].get(fk), list):
                            sheets[0][fk].insert(0, uid)
            entries["camera_filter_config"] = json.dumps(cfc, ensure_ascii=False, separators=(",", ":"))
            new_ver = str(int(rc.get("templateVersion", "100000520")) + 1)
            rc["templateVersion"] = new_ver
            rc["state"] = "UPDATE"
            json.dump(rc, open(rc_p, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
            print(f"[MOD] Added custom AI filter: {name} ver={new_ver}", flush=True)
            return self._send(200, "application/json", b'{"ok":true}')

        if path == "/api/mod/inapp_caption":
            inapp_p = os.path.join(cert_dir, "inapp_caption.json")
            cfg = {
                "enabled": bool(req.get("enabled", True)),
                "mode": str(req.get("mode") or "auto_emoji").strip(),
                "preset": str(req.get("preset") or "pink").strip(),
                "emoji": str(req.get("emoji") or "🩷").strip(),
                "c1": str(req.get("c1") or "#FF758C").strip(),
                "c2": str(req.get("c2") or "#FF7EB3").strip(),
                "tc": str(req.get("tc") or "#FFFFFF").strip(),
            }
            json.dump(cfg, open(inapp_p, "w", encoding="utf-8"), ensure_ascii=False)
            st_msg = "✓ Đã lưu kiểu màu Caption khi gõ trực tiếp trong app Locket!" if cfg["enabled"] else "Đã tắt tự động lên màu Caption trong app."
            print(f"[MOD] Updated inapp_caption.json -> {cfg}", flush=True)
            return self._send(200, "application/json", json.dumps({"ok": True, "msg": st_msg}, ensure_ascii=False).encode("utf-8"))

    def _handle_commercial_api(self, path: str, raw_body: bytes):
        req = json.loads(raw_body.decode("utf-8", errors="ignore") or "{}")
        try:
            if path == "/api/commercial/create_order":
                order = self.comm.create_order(req.get("username", ""), req.get("plan_id", "plan_1y"))
                return self._send(200, "application/json; charset=utf-8", json.dumps({"ok": True, "order": order}, ensure_ascii=False).encode("utf-8"))

            if path == "/api/commercial/order_status":
                code = (req.get("code") or "").strip().upper()
                db = self.comm._load_db()
                order = db.get("orders", {}).get(code)
                if not order:
                    return self._send(404, "application/json", b'{"ok":false,"msg":"Khong tim thay ma don"}')
                cust = db.get("customers", {}).get(order.get("username", ""), {})
                order_out = dict(order)
                if cust.get("cust_token"):
                    order_out["cust_token"] = cust["cust_token"]
                return self._send(200, "application/json; charset=utf-8", json.dumps({"ok": True, "order": order_out}, ensure_ascii=False).encode("utf-8"))

            if path == "/api/commercial/redeem_voucher":
                vcode = req.get("code") or req.get("voucher_code") or req.get("voucher") or ""
                cust = self.comm.redeem_voucher(req.get("username", ""), vcode)
                ext = ".apk" if (cust.get("service") == "android" or str(cust.get("plan_id", "")).startswith("android")) else ".mobileconfig"
                dl_url = f"/dl/{cust['dl_token']}{ext}"
                return self._send(
                    200,
                    "application/json; charset=utf-8",
                    json.dumps({
                        "ok": True,
                        "username": cust["username"],
                        "plan_id": cust["plan_id"],
                        "plan_name": cust["plan_name"],
                        "dl_token": cust["dl_token"],
                        "dl_url": dl_url,
                        "cust_token": cust["cust_token"],
                        "customer": cust,
                    }, ensure_ascii=False).encode("utf-8"),
                )

            if path == "/api/commercial/android_verify":
                client_ip = self._get_client_ip()
                ok, msg, cust = self.comm.verify_android_device(
                    req.get("username", ""),
                    req.get("android_id", ""),
                    req.get("voucher") or req.get("cust_token") or "",
                    client_ip=client_ip,
                )
                if not ok:
                    return self._send(403, "application/json; charset=utf-8", json.dumps({"ok": False, "msg": msg}, ensure_ascii=False).encode("utf-8"))
                return self._send(
                    200,
                    "application/json; charset=utf-8",
                    json.dumps({
                        "ok": True,
                        "msg": "Kích hoạt Locket Gold Android thành công!",
                        "username": cust["username"],
                        "plan_id": cust["plan_id"],
                        "plan_name": cust["plan_name"],
                        "expires_at": cust["expires_at"],
                        "cust_token": cust["cust_token"],
                        "custom": cust.get("custom", {}),
                    }, ensure_ascii=False).encode("utf-8"),
                )

            if path == "/api/commercial/webhook":
                # Supports SePay / Casso / VietQR bank transfer webhooks
                raw_txt = raw_body.decode("utf-8", errors="ignore")
                m_code = re.search(r"\b(LK[0-9]{6})\b", raw_txt, re.I)
                if not m_code:
                    return self._send(200, "application/json", b'{"ok":true,"msg":"no_order_code_matched"}')
                code = m_code.group(1).upper()
                order = self.comm.mark_order_paid(code)
                print(f"[WEBHOOK-PAID] Auto-activated order {code} for @{order['username']}!", flush=True)
                return self._send(200, "application/json; charset=utf-8", json.dumps({"ok": True, "order": order}, ensure_ascii=False).encode("utf-8"))

            if path == "/api/commercial/admin_action":
                adm_key = self.headers.get("X-Admin-Key", "").strip()
                db = self.comm._load_db()
                if adm_key != db.get("settings", {}).get("admin_key", "admin123"):
                    return self._send(403, "application/json", b'{"ok":false,"msg":"Sai mat khau Admin!"}')
                act = req.get("action")
                if act == "quick_activate":
                    cust = self.comm.activate_customer(req.get("username", ""), req.get("plan_id", "plan_1y"))
                    return self._send(200, "application/json; charset=utf-8", json.dumps({"ok": True, "customer": cust}, ensure_ascii=False).encode("utf-8"))
                if act == "gen_vouchers":
                    vlist = self.comm.generate_vouchers(req.get("plan_id", "plan_1y"), int(req.get("count") or 10))
                    return self._send(200, "application/json; charset=utf-8", json.dumps({"ok": True, "vouchers": vlist}, ensure_ascii=False).encode("utf-8"))
                if act == "approve_order":
                    order = self.comm.mark_order_paid(req.get("code", ""))
                    return self._send(200, "application/json; charset=utf-8", json.dumps({"ok": True, "order": order}, ensure_ascii=False).encode("utf-8"))
                if act == "reset_dl":
                    uname = clean_locket_username(req.get("username", ""))
                    with threading.RLock():
                        db = self.comm._load_db()
                        c = db.get("customers", {}).get(uname)
                        if not c:
                            return self._send(404, "application/json", b'{"ok":false,"msg":"Khong tim thay khach"}')
                        import secrets, time
                        c["dl_token"] = "dl_" + secrets.token_urlsafe(20).replace("-", "").replace("_", "")[:26]
                        c["dl_count"] = 0
                        c["dl_expires_at"] = int(time.time()) + 86400
                        for old_u in (c.get("bound_uids") or []):
                            db.get("uid_to_customer", {}).pop(old_u, None)
                        c["bound_uids"] = []
                        c["bound_ips"] = []
                        self.comm._save_db(db)
                        return self._send(200, "application/json; charset=utf-8", json.dumps({"ok": True, "customer": c}, ensure_ascii=False).encode("utf-8"))
                if act == "toggle_status":
                    uname = clean_locket_username(req.get("username", ""))
                    db = self.comm._load_db()
                    c = db.get("customers", {}).get(uname)
                    if c:
                        c["status"] = "LOCKED" if c.get("status") == "ACTIVE" else "ACTIVE"
                        self.comm._save_db(db)
                    return self._send(200, "application/json", b'{"ok":true}')
                if act == "save_settings":
                    db = self.comm._load_db()
                    st = db.setdefault("settings", {})
                    for k in ("bank_id", "bank_account", "bank_owner", "webhook_secret", "apk_url"):
                        if k in req:
                            st[k] = str(req[k]).strip()
                    self.comm._save_db(db)
                    return self._send(200, "application/json", b'{"ok":true}')
        except Exception as e:
            return self._send(400, "application/json; charset=utf-8", json.dumps({"ok": False, "msg": str(e)}, ensure_ascii=False).encode("utf-8"))
        return self._send(404, "application/json", b'{"ok":false}')


def public_customer_dict(cust):
    """Customer fields safe to send to a browser. @username is public in Locket,
    so this must never include cust_token / dl_token / bound UIDs / device IPs."""
    if not cust:
        return cust
    return {
        "username": cust.get("username"),
        "plan_id": cust.get("plan_id"),
        "plan_name": cust.get("plan_name"),
        "service": cust.get("service"),
        "status": cust.get("status"),
        "expires_at": cust.get("expires_at"),
        "max_uids": cust.get("max_uids", 1),
        "bound_uids_count": len(cust.get("bound_uids") or []),
    }


def main():
    import threading
    ap = argparse.ArgumentParser(description="Self-hosted Locket DoH + RevenueCat server")
    ap.add_argument("--host", required=True, help="Public/LAN hostname (e.g. 192.168.1.123.nip.io)")
    ap.add_argument("--ip", required=True, help="IPv4 address (e.g. 192.168.1.123)")
    ap.add_argument("--port", type=int, default=443, help="HTTPS listen port (default: 443)")
    ap.add_argument("--http-port", type=int, default=8080, help="HTTP bootstrap port for profile download (default: 8080)")
    ap.add_argument("--out-dir", default=CERTS_DIR, help="Directory for generated certs & mobileconfig")
    ap.add_argument("--allow-uid", action="append", default=[], help="Optional Firebase UID allowlist (repeatable)")
    ap.add_argument("--gen-only", action="store_true", help="Only generate certs + mobileconfig and exit")
    args = ap.parse_args()

    ca_der, srv_crt, srv_key = ensure_certs(args.out_dir, args.host, args.ip)
    doh_url = f"https://{args.host}/dns-query" if args.port == 443 else f"https://{args.host}:{args.port}/dns-query"
    mc_bytes = build_mobileconfig(ca_der, doh_url, server_ip=args.ip)
    mc_path = os.path.join(args.out_dir, "PersonalLocket.mobileconfig")
    with open(mc_path, "wb") as f:
        f.write(mc_bytes)

    print(f"[+] Root CA DER      : {ca_der}", flush=True)
    print(f"[+] Server TLS Cert  : {srv_crt}", flush=True)
    print(f"[+] Mobileconfig     : {mc_path} ({len(mc_bytes)} bytes)", flush=True)
    print(f"[+] DoH Endpoint     : {doh_url}", flush=True)

    if args.gen_only:
        return

    LocketSelfHostHandler.spoof_ip = args.ip
    LocketSelfHostHandler.mobileconfig_bytes = mc_bytes
    LocketSelfHostHandler.allowed_uids = set(args.allow_uid)
    LocketSelfHostHandler.comm = CommercialManager(args.out_dir)
    LocketSelfHostHandler.ca_der_path = ca_der
    LocketSelfHostHandler.doh_base_url = doh_url

    if args.http_port:
        for p_http in sorted(set([args.http_port, 8888, 8899])):
            try:
                http_srv = http.server.ThreadingHTTPServer((args.ip, p_http), LocketSelfHostHandler)
                t = threading.Thread(target=http_srv.serve_forever, daemon=True)
                t.start()
                label = "Admin Console HTTP" if p_http == 8899 else "Bootstrap HTTP  "
                print(f"[+] {label} : http://{args.ip}:{p_http}/", flush=True)
            except Exception as e:
                print(f"[!] Skip HTTP bind {args.ip}:{p_http} -> {e}", flush=True)

    class LoggingTLSServer(http.server.ThreadingHTTPServer):
        def get_request(self):
            while True:
                newsock, addr = self.socket.accept()
                try:
                    newsock.settimeout(5.0)
                    peek = newsock.recv(1024, socket.MSG_PEEK)
                    newsock.settimeout(None)
                    if b"firestore.googleapis.com" in peek.lower():
                        print(f"[FIRESTORE-PASSTHROUGH] {addr[0]}:{addr[1]} -> {FIRESTORE_REAL_IP}:443", flush=True)
                        threading.Thread(
                            target=handle_raw_tcp_passthrough,
                            args=(newsock, addr, FIRESTORE_REAL_IP, 443),
                            daemon=True,
                        ).start()
                        continue
                    ssock = ctx.wrap_socket(newsock, server_side=True)
                    print(f"[TLS-OK] {addr[0]}:{addr[1]} alpn={ssock.selected_alpn_protocol()}", flush=True)
                    return ssock, addr
                except Exception as e:
                    print(f"[TLS-ERR] {addr[0]}:{addr[1]} -> {e}", flush=True)
                    try:
                        newsock.close()
                    except Exception:
                        pass
                    raise

    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.set_alpn_protocols(["http/1.1"])
    ctx.load_cert_chain(certfile=srv_crt, keyfile=srv_key)
    httpd = LoggingTLSServer((args.ip, args.port), LocketSelfHostHandler)
    print(f"[+] Listening HTTPS  : {args.ip}:{args.port} (spoof IP -> {args.ip})", flush=True)
    httpd.serve_forever()


if __name__ == "__main__":
    main()
