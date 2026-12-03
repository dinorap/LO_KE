#!/usr/bin/env python3
"""
Floating-Button Popup Picker (/picker) + iOS Web Clip Profile generator for Locket Gold.
Designed to launch cleanly as an iOS Floating Modal Sheet via:
  - AssistiveTouch (Nút Nổi) -> Apple Shortcuts ("Hiển thị trang web / Show Web Page" -> https://<host>/picker)
  - OR Back Tap (Chạm 2 lần mặt lưng iPhone) -> Show Web Page
  - OR 1-tap Home Screen Web Clip (/dl/locket_mix_app.mobileconfig)
"""

import uuid
from locket_storefront_ui import render_picker_page


def build_picker_webclip_mobileconfig(host: str) -> bytes:
    """Generates a 1-tap iOS Web Clip mobileconfig that adds 'Locket Mix' fullscreen icon to Home Screen."""
    url = f"https://{host}/picker"
    p_uuid = str(uuid.uuid4()).upper()
    c_uuid = str(uuid.uuid4()).upper()
    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>PayloadContent</key>
  <array>
    <dict>
      <key>FullScreen</key>
      <true/>
      <key>IsRemovable</key>
      <true/>
      <key>Label</key>
      <string>Locket Mix</string>
      <key>PayloadDescription</key>
      <string>Mở nhanh bảng phối 2/3/4 Filter Locket Gold</string>
      <key>PayloadDisplayName</key>
      <string>Locket Mix</string>
      <key>PayloadIdentifier</key>
      <string>com.locketgold.mix.webclip</string>
      <key>PayloadType</key>
      <string>com.apple.webClip.managed</string>
      <key>PayloadUUID</key>
      <string>{c_uuid}</string>
      <key>PayloadVersion</key>
      <integer>1</integer>
      <key>Precomposed</key>
      <true/>
      <key>URL</key>
      <string>{url}</string>
    </dict>
  </array>
  <key>PayloadDisplayName</key>
  <string>Locket Mix — Phối 2/3/4 Filter</string>
  <key>PayloadIdentifier</key>
  <string>com.locketgold.mix.profile</string>
  <key>PayloadOrganization</key>
  <string>Locket Gold VIP</string>
  <key>PayloadRemovalDisallowed</key>
  <false/>
  <key>PayloadType</key>
  <string>Configuration</string>
  <key>PayloadUUID</key>
  <string>{p_uuid}</string>
  <key>PayloadVersion</key>
  <integer>1</integer>
</dict>
</plist>
"""
    return xml.encode("utf-8")


def render_picker_html(host_display: str = "192.168.1.123.nip.io") -> bytes:
    return render_picker_page(host_display=host_display)
