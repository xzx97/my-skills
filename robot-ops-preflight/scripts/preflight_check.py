#!/usr/bin/env python3
"""Read-only multi-host preflight checker for robot + GPU inference clusters.

Pure Python 3.10+ stdlib. Reads host profiles from:
  ~/.config/robot-ops-preflight/targets.json
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

DEFAULT_CONFIG_PATH = Path.home() / ".config" / "robot-ops-preflight" / "targets.json"


def load_targets(config_path: Path) -> dict[str, Any]:
    if not config_path.is_file():
        raise FileNotFoundError(
            f"Config file not found: {config_path}. "
            "Create ~/.config/robot-ops-preflight/targets.json with your machine-local cluster profiles."
        )
    data = json.loads(config_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("profiles"), dict):
        raise ValueError(f"Invalid targets.json schema in {config_path}: missing 'profiles' object")
    return data


def run_ssh(host: str, remote_cmd: str, timeout_s: int = 8) -> tuple[int, str, str]:
    cmd = [
        "ssh",
        "-o",
        "BatchMode=yes",
        "-o",
        f"ConnectTimeout={min(timeout_s, 6)}",
        "-o",
        "StrictHostKeyChecking=accept-new",
        host,
        remote_cmd,
    ]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_s, check=False)
        return res.returncode, res.stdout, res.stderr
    except subprocess.TimeoutExpired:
        return 124, "", f"SSH command timed out after {timeout_s}s"
    except Exception as exc:
        return 1, "", str(exc)


def parse_chrony_tracking_offset_ms(text: str) -> float | None:
    """Parse 'System time : 0.000123456 seconds fast/slow of NTP time' into signed ms."""
    m = re.search(r"System time\s*:\s*([0-9.]+)\s+seconds\s+(fast|slow)", text)
    if not m:
        return None
    val_ms = float(m.group(1)) * 1000.0
    return val_ms if m.group(2) == "fast" else -val_ms


def parse_chrony_sources_lock(text: str, expected_master: str) -> dict[str, Any]:
    locked_host = None
    locked_reach = None
    for line in text.splitlines():
        m = re.match(r"^\^\*\s+(\S+)\s+\S+\s+\S+\s+(\S+)", line.strip())
        if m:
            locked_host = m.group(1)
            locked_reach = m.group(2)
            break
    matches_expected = bool(locked_host and (not expected_master or expected_master in locked_host))
    return {
        "locked_host": locked_host,
        "reach": locked_reach,
        "matches_expected": matches_expected,
    }


def evaluate_chrony_master(ls_conf_out: str, ss_123_out: str, master_conf: str) -> dict[str, Any]:
    conf_name = Path(master_conf).name if master_conf else "robot_master_server.conf"
    lines = [ln.strip() for ln in ls_conf_out.splitlines() if ln.strip()]
    has_active = any(ln.endswith(conf_name) or f" {conf_name}" in ln for ln in lines)
    disabled_files = [ln for ln in lines if ".disabled" in ln]
    udp_123_open = ":123" in ss_123_out

    if not has_active or not udp_123_open:
        status = "FAIL"
        reasons = []
        if not has_active:
            reasons.append(f"missing active {conf_name}")
        if disabled_files:
            reasons.append(f"found disabled regression file(s): {len(disabled_files)}")
        if not udp_123_open:
            reasons.append("UDP :123 not listening")
        summary = "; ".join(reasons)
    elif disabled_files:
        status = "WARN"
        summary = f"active {conf_name} & UDP :123 OK, but {len(disabled_files)} .disabled backup file(s) exist"
    else:
        status = "PASS"
        summary = f"active {conf_name} present and UDP :123 listening"

    return {
        "status": status,
        "summary": summary,
        "has_active_conf": has_active,
        "udp_123_open": udp_123_open,
        "disabled_entries": disabled_files[:5],
    }


def evaluate_chrony_client(sources_out: str, tracking_out: str, expected_master: str) -> dict[str, Any]:
    lock = parse_chrony_sources_lock(sources_out, expected_master)
    offset_ms = parse_chrony_tracking_offset_ms(tracking_out)

    if not lock["locked_host"] or not lock["matches_expected"]:
        status = "FAIL"
        summary = f"not locked on expected master ({expected_master or 'any'}); current={lock['locked_host']}"
    elif offset_ms is None:
        status = "WARN"
        summary = f"locked on {lock['locked_host']} (reach={lock['reach']}), unable to parse offset"
    elif abs(offset_ms) > 50.0:
        status = "FAIL"
        summary = f"clock offset {offset_ms:+.2f} ms exceeds 50 ms threshold (master={lock['locked_host']})"
    elif abs(offset_ms) > 5.0 or (lock["reach"] and lock["reach"] != "377"):
        status = "WARN"
        summary = f"offset {offset_ms:+.2f} ms, reach={lock['reach']} (master={lock['locked_host']})"
    else:
        status = "PASS"
        summary = f"locked on {lock['locked_host']} (reach={lock['reach']}), offset {offset_ms:+.3f} ms"

    return {
        "status": status,
        "summary": summary,
        "locked_host": lock["locked_host"],
        "reach": lock["reach"],
        "offset_ms": offset_ms,
    }


def evaluate_rmw_env(raw_lines: str, expected_rmw: str) -> dict[str, Any]:
    """Parse lines formatted as 'PID|COMM|RMW=...|DOMAIN=...|URI=...'."""
    procs: list[dict[str, str]] = []
    rmws: set[str] = set()
    domains: set[str] = set()
    for ln in raw_lines.splitlines():
        if "|" not in ln:
            continue
        parts = ln.split("|")
        if len(parts) < 5:
            continue
        pid, comm = parts[0].strip(), parts[1].strip()
        rmw = parts[2].split("=", 1)[-1].strip() or "(default/FastDDS)"
        dom = parts[3].split("=", 1)[-1].strip() or "(default/0)"
        uri = parts[4].split("=", 1)[-1].strip() or "(unset)"
        procs.append({"pid": pid, "comm": comm, "rmw": rmw, "domain": dom, "uri": uri})
        rmws.add(rmw)
        domains.add(dom)

    if not procs:
        return {"status": "WARN", "summary": "no matching ROS/runtime processes found", "processes": []}

    issues = []
    if len(rmws) > 1:
        issues.append(f"mixed RMW implementations: {sorted(rmws)}")
    elif expected_rmw and expected_rmw not in rmws:
        issues.append(f"RMW={next(iter(rmws))} != expected {expected_rmw}")
    if len(domains) > 1:
        issues.append(f"mixed ROS_DOMAIN_ID values: {sorted(domains)}")

    if issues:
        return {
            "status": "FAIL",
            "summary": "; ".join(issues) + f" across {len(procs)} proc(s)",
            "rmws": sorted(rmws),
            "domains": sorted(domains),
            "processes": procs[:12],
        }
    return {
        "status": "PASS",
        "summary": f"{len(procs)} proc(s) aligned on RMW={next(iter(rmws))}, DOMAIN={next(iter(domains))}",
        "rmws": sorted(rmws),
        "domains": sorted(domains),
        "processes": procs[:12],
    }


def evaluate_gpus(nvidia_csv: str) -> dict[str, Any]:
    gpus: list[dict[str, Any]] = []
    worst = "PASS"
    notes: list[str] = []
    for ln in nvidia_csv.splitlines():
        cols = [c.strip() for c in ln.split(",")]
        if len(cols) < 6:
            continue
        try:
            idx = int(cols[0])
            name = cols[1]
            util = float(cols[2])
            mem_used = float(cols[3])
            mem_total = float(cols[4])
            temp = float(cols[5])
        except ValueError:
            continue
        mem_pct = (mem_used / mem_total * 100.0) if mem_total > 0 else 0.0
        gpus.append({
            "index": idx,
            "name": name,
            "util_pct": util,
            "mem_used_mib": mem_used,
            "mem_total_mib": mem_total,
            "mem_pct": round(mem_pct, 1),
            "temp_c": temp,
        })
        if mem_pct > 92.0 or temp >= 88.0:
            worst = "FAIL"
            notes.append(f"GPU{idx} hot/full ({mem_pct:.0f}% VRAM, {temp:.0f}C)")
        elif (mem_pct > 85.0 or temp >= 82.0) and worst != "FAIL":
            worst = "WARN"
            notes.append(f"GPU{idx} high load ({mem_pct:.0f}% VRAM, {temp:.0f}C)")

    if not gpus:
        return {"status": "WARN", "summary": "no GPU metrics parsed from nvidia-smi", "gpus": []}
    if not notes:
        summary = ", ".join(
            f"GPU{g['index']} {g['util_pct']:.0f}% util / {g['mem_used_mib']:.0f}/{g['mem_total_mib']:.0f} MiB ({g['mem_pct']}%) / {g['temp_c']:.0f}C"
            for g in gpus
        )
    else:
        summary = "; ".join(notes)
    return {"status": worst, "summary": summary, "gpus": gpus}


def build_rmw_probe_cmd(proc_pattern: str) -> str:
    safe_pat = re.sub(r"[^A-Za-z0-9_|.-]", "", proc_pattern or "ros2|bringup")
    return (
        f"for p in $(pgrep -f '{safe_pat}' 2>/dev/null | head -n 20); do "
        "if [ -r /proc/$p/environ ]; then "
        "comm=$(tr '\\0' ' ' < /proc/$p/comm 2>/dev/null); "
        "env_s=$(tr '\\0' '\\n' < /proc/$p/environ 2>/dev/null); "
        "rmw=$(printf '%s\\n' \"$env_s\" | grep '^RMW_IMPLEMENTATION=' | head -n1 | cut -d= -f2-); "
        "dom=$(printf '%s\\n' \"$env_s\" | grep '^ROS_DOMAIN_ID=' | head -n1 | cut -d= -f2-); "
        "uri=$(printf '%s\\n' \"$env_s\" | grep '^CYCLONEDDS_URI=' | head -n1 | cut -d= -f2-); "
        "echo \"$p|$comm|RMW=$rmw|DOMAIN=$dom|URI=$uri\"; "
        "fi; done"
    )


def probe_robot_host(profile: dict[str, Any], timeout_s: int) -> dict[str, Any]:
    host = profile.get("robot_host")
    if not host:
        return {"skipped": True}
    master_conf = profile.get("chrony_master_conf", "/etc/chrony/conf.d/robot_master_server.conf")
    rmw_cmd = build_rmw_probe_cmd(profile.get("ros_proc_pattern", "ros2|bringup"))
    remote = (
        "echo '===CONF==='; ls -la /etc/chrony/conf.d/ 2>&1; "
        "echo '===SS123==='; ss -ulnp 2>/dev/null | grep ':123' || true; "
        "echo '===RMW==='; " + rmw_cmd
    )
    rc, out, err = run_ssh(host, remote, timeout_s=timeout_s)
    if rc != 0 and not out:
        return {
            "host": host,
            "reachable": False,
            "chrony_master": {"status": "FAIL", "summary": f"SSH failed (rc={rc}): {err.strip()}"},
            "rmw": {"status": "FAIL", "summary": f"SSH failed (rc={rc})"},
        }
    sec_conf = out.split("===CONF===")[-1].split("===SS123===")[0] if "===CONF===" in out else ""
    sec_ss = out.split("===SS123===")[-1].split("===RMW===")[0] if "===SS123===" in out else ""
    sec_rmw = out.split("===RMW===")[-1] if "===RMW===" in out else ""
    return {
        "host": host,
        "reachable": True,
        "chrony_master": evaluate_chrony_master(sec_conf, sec_ss, master_conf),
        "rmw": evaluate_rmw_env(sec_rmw, profile.get("expected_rmw", "")),
    }


def probe_infer_host(profile: dict[str, Any], timeout_s: int) -> dict[str, Any]:
    host = profile.get("infer_host")
    if not host:
        return {"skipped": True}
    health_urls = profile.get("health_urls") or []
    curl_parts = []
    for idx, url in enumerate(health_urls):
        safe_url = url.replace("'", "")
        curl_parts.append(
            f"echo '===URL_{idx}==='; curl -fsS --max-time 3 '{safe_url}' 2>&1 || echo '__CURL_ERR__'"
        )
    remote = (
        "echo '===SOURCES==='; chronyc sources -v 2>&1 || true; "
        "echo '===TRACKING==='; chronyc tracking 2>&1 || true; "
        "echo '===GPU==='; nvidia-smi --query-gpu=index,name,utilization.gpu,memory.used,memory.total,temperature.gpu "
        "--format=csv,noheader,nounits 2>&1 || true; "
        + "; ".join(curl_parts)
    )
    rc, out, err = run_ssh(host, remote, timeout_s=timeout_s)
    if rc != 0 and not out:
        return {
            "host": host,
            "reachable": False,
            "chrony_client": {"status": "FAIL", "summary": f"SSH failed (rc={rc}): {err.strip()}"},
            "gpu": {"status": "FAIL", "summary": f"SSH failed (rc={rc})"},
            "health_endpoints": [],
        }

    sec_sources = out.split("===SOURCES===")[-1].split("===TRACKING===")[0] if "===SOURCES===" in out else ""
    sec_tracking = out.split("===TRACKING===")[-1].split("===GPU===")[0] if "===TRACKING===" in out else ""
    gpu_tail = out.split("===GPU===")[-1] if "===GPU===" in out else ""
    sec_gpu = gpu_tail.split("===URL_0===")[0] if "===URL_0===" in gpu_tail else gpu_tail

    endpoints: list[dict[str, Any]] = []
    for idx, url in enumerate(health_urls):
        marker = f"===URL_{idx}==="
        next_marker = f"===URL_{idx + 1}==="
        raw = ""
        if marker in out:
            raw = out.split(marker)[-1]
            if next_marker in raw:
                raw = raw.split(next_marker)[0]
        raw = raw.strip()
        if not raw or "__CURL_ERR__" in raw:
            endpoints.append({"url": url, "status": "FAIL", "summary": f"unreachable ({raw[:80]})"})
        else:
            snippet = raw[:180].replace("\n", " ")
            try:
                parsed = json.loads(raw)
                ok_keys = {k: parsed[k] for k in list(parsed.keys())[:5]} if isinstance(parsed, dict) else snippet
                endpoints.append({"url": url, "status": "PASS", "summary": json.dumps(ok_keys, ensure_ascii=False)[:180]})
            except Exception:
                endpoints.append({"url": url, "status": "PASS", "summary": snippet})

    return {
        "host": host,
        "reachable": True,
        "chrony_client": evaluate_chrony_client(sec_sources, sec_tracking, profile.get("expected_ntp_master", "")),
        "gpu": evaluate_gpus(sec_gpu),
        "health_endpoints": endpoints,
    }


def check_profile(name: str, profile: dict[str, Any], timeout_s: int) -> dict[str, Any]:
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        f_robot = pool.submit(probe_robot_host, profile, timeout_s)
        f_infer = pool.submit(probe_infer_host, profile, timeout_s)
        robot_res = f_robot.result()
        infer_res = f_infer.result()

    statuses = []
    for block in (robot_res.get("chrony_master"), robot_res.get("rmw"), infer_res.get("chrony_client"), infer_res.get("gpu")):
        if isinstance(block, dict) and block.get("status"):
            statuses.append(block["status"])
    for ep in infer_res.get("health_endpoints") or []:
        statuses.append(ep.get("status", "WARN"))

    overall = "FAIL" if "FAIL" in statuses else ("WARN" if "WARN" in statuses else "PASS")
    return {
        "profile": name,
        "label": profile.get("label", name),
        "overall": overall,
        "robot": robot_res,
        "infer": infer_res,
    }


def icon(status: str) -> str:
    return {"PASS": "🟢", "WARN": "🟡", "FAIL": "🔴"}.get(status, "⚪")


def print_markdown(report: dict[str, Any]) -> None:
    print(f"## {icon(report['overall'])} Preflight `{report['profile']}` ({report['label']}) — {report['overall']}\n")
    r = report["robot"]
    if not r.get("skipped"):
        cm = r["chrony_master"]
        rmw = r["rmw"]
        print(f"- **Robot Chrony Master** (`{r['host']}`): {icon(cm['status'])} {cm['summary']}")
        print(f"- **Robot ROS 2 RMW** (`{r['host']}`): {icon(rmw['status'])} {rmw['summary']}")
    inf = report["infer"]
    if not inf.get("skipped"):
        cc = inf["chrony_client"]
        gpu = inf["gpu"]
        print(f"- **Infer Chrony Client** (`{inf['host']}`): {icon(cc['status'])} {cc['summary']}")
        print(f"- **Infer GPU / VRAM** (`{inf['host']}`): {icon(gpu['status'])} {gpu['summary']}")
        for ep in inf.get("health_endpoints") or []:
            print(f"- **Health `{ep['url']}`**: {icon(ep['status'])} {ep['summary']}")
    print()


def run_self_test() -> int:
    # 1. Chrony master disabled regression
    m_fail = evaluate_chrony_master(
        "robot_master_server.conf.disabled-20261225\n", "", "/etc/chrony/conf.d/robot_master_server.conf"
    )
    assert m_fail["status"] == "FAIL" and not m_fail["has_active_conf"], m_fail

    m_pass = evaluate_chrony_master(
        "-rw-r--r-- 1 root root 80 Dec 26 robot_master_server.conf\n",
        "UNCONN 0 0 0.0.0.0:123 0.0.0.0:*",
        "/etc/chrony/conf.d/robot_master_server.conf",
    )
    assert m_pass["status"] == "PASS", m_pass

    # 2. Chrony client drift vs locked
    c_pass = evaluate_chrony_client(
        "^* robot-master-lan   10   6   377   12   +12us[ +18us] +/- 200us\n",
        "System time     : 0.000166000 seconds fast of NTP time\n",
        "robot-master-lan",
    )
    assert c_pass["status"] == "PASS", c_pass

    c_fail = evaluate_chrony_client(
        "^* robot-master-lan   10   6   377   12   +514ms\n",
        "System time     : 0.514000000 seconds slow of NTP time\n",
        "robot-master-lan",
    )
    assert c_fail["status"] == "FAIL", c_fail

    # 3. RMW mismatch detection
    r_fail = evaluate_rmw_env(
        "101|camera|RMW=rmw_cyclonedds_cpp|DOMAIN=42|URI=/etc/c.xml\n"
        "102|bringup|RMW=|DOMAIN=42|URI=\n",
        "rmw_cyclonedds_cpp",
    )
    assert r_fail["status"] == "FAIL" and "mixed RMW" in r_fail["summary"], r_fail

    r_pass = evaluate_rmw_env(
        "101|camera|RMW=rmw_cyclonedds_cpp|DOMAIN=42|URI=/etc/c.xml\n"
        "102|bringup|RMW=rmw_cyclonedds_cpp|DOMAIN=42|URI=/etc/c.xml\n",
        "rmw_cyclonedds_cpp",
    )
    assert r_pass["status"] == "PASS", r_pass

    # 4. GPU evaluation
    g_pass = evaluate_gpus("0, NVIDIA RTX 4090, 22, 8192, 24564, 54\n")
    assert g_pass["status"] == "PASS", g_pass
    g_fail = evaluate_gpus("0, NVIDIA RTX 4090, 99, 23800, 24564, 89\n")
    assert g_fail["status"] == "FAIL", g_fail

    print("robot-ops-preflight self-test: ALL 8 ASSERTIONS PASSED")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only robot & inference cluster preflight check")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG_PATH, help="Path to targets.json")
    parser.add_argument("--list", action="store_true", help="List available profiles")
    parser.add_argument("--profile", help="Run preflight on a single named profile")
    parser.add_argument("--all", action="store_true", help="Run preflight on all profiles")
    parser.add_argument("--timeout", type=int, default=8, help="Per-host SSH timeout seconds")
    parser.add_argument("--json", action="store_true", help="Emit JSON instead of Markdown")
    parser.add_argument("--self-test", action="store_true", help="Run offline unit tests")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()

    cfg = load_targets(args.config)
    profiles: dict[str, Any] = cfg["profiles"]

    if args.list or (not args.profile and not args.all):
        for k, v in profiles.items():
            print(f"- {k}: {v.get('label', k)} (infer={v.get('infer_host')}, robot={v.get('robot_host')})")
        return 0

    selected = list(profiles.keys()) if args.all else [args.profile]
    for name in selected:
        if name not in profiles:
            print(f"Unknown profile '{name}'. Available: {', '.join(profiles.keys())}", file=sys.stderr)
            return 2

    reports = [check_profile(name, profiles[name], args.timeout) for name in selected]
    if args.json:
        print(json.dumps(reports, ensure_ascii=False, indent=2))
    else:
        for rep in reports:
            print_markdown(rep)
    return 0 if all(r["overall"] != "FAIL" for r in reports) else 1


if __name__ == "__main__":
    raise SystemExit(main())
