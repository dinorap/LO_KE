#!/usr/bin/env python3
"""Port preflight for locket_selfhost.py.

Kills stale copies of this server that still hold 443/8080/8888/8899
(the usual cause of "server won't start" after a closed window), and reports
any foreign process holding them. Run elevated; exits 0 when all ports are free.

Usage: python locket_preflight.py <ip> <port> [port ...]
"""
import socket
import subprocess
import sys


def can_bind(ip: str, port: int):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind((ip, port))
        return True, None
    except OSError as e:
        return False, e
    finally:
        s.close()


def listening_pids(port: int):
    try:
        out = subprocess.run(["netstat", "-ano", "-p", "TCP"],
                             capture_output=True, text=True, timeout=25).stdout
    except Exception:
        return []
    pids = []
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 5 and parts[0].upper() == "TCP" and parts[3].upper() == "LISTENING":
            if parts[1].rsplit(":", 1)[-1] == str(port) and parts[4] not in pids:
                pids.append(parts[4])
    return pids


def proc_cmdline(pid: str) -> str:
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "(Get-CimInstance Win32_Process -Filter \"ProcessId=%s\").CommandLine" % pid],
            capture_output=True, text=True, timeout=25).stdout
        return (out or "").strip()
    except Exception:
        return ""


def main() -> int:
    if len(sys.argv) < 3:
        print("usage: locket_preflight.py <ip> <port> [port ...]")
        return 1
    ip = sys.argv[1]
    ports = [int(x) for x in sys.argv[2:]]
    bad = 0
    for port in ports:
        ok, err = can_bind(ip, port)
        if ok:
            print("[ok] %s:%d free" % (ip, port), flush=True)
            continue
        if getattr(err, "winerror", None) == 10013:
            print("[!!] %s:%d -> access denied, run as Administrator" % (ip, port), flush=True)
            bad = 1
            continue
        pids = listening_pids(port)
        if not pids:
            print("[!!] %s:%d busy, owner unknown (%s)" % (ip, port, err), flush=True)
            bad = 1
            continue
        for pid in pids:
            cmd = proc_cmdline(pid)
            if "locket_selfhost" in cmd.lower():
                subprocess.run(["taskkill", "/F", "/PID", pid], capture_output=True)
                print("[..] killed stale locket_selfhost pid=%s on :%d" % (pid, port), flush=True)
            else:
                print("[!!] %s:%d held by pid=%s: %s" % (ip, port, pid, cmd[:140] or "?"), flush=True)
                bad = 1
        ok2, err2 = can_bind(ip, port)
        if ok2:
            print("[ok] %s:%d free" % (ip, port), flush=True)
        else:
            bad = 1
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
