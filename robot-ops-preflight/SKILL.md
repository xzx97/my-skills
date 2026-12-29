---
name: robot-ops-preflight
description: >-
  Strictly read-only one-command preflight health and diagnostics check for
  distributed robot-controller and GPU inference-host deployments: verifies
  Chrony NTP master/client clock sync and disabled-config regressions, detects
  ROS 2 RMW_IMPLEMENTATION / ROS_DOMAIN_ID process environment drift across
  heterogeneous shells, inspects GPU VRAM/temperature, and polls gateway HTTP
  health endpoints. Use whenever the user says 真机体检 / 集群预检 / 检查时钟同步 /
  检查 RMW / 真机健康检查 / 推理机体检 / robot preflight / cluster health check.
---

# Robot Ops Preflight（真机与推理机只读一键体检）

Use this skill to run a fast, **100% read-only** health check across a robot controller and its paired GPU inference server before live testing or when debugging latency spikes, silent ROS 2 topic/service drops, or clock drift.

All probes are executed by [preflight_check.py](./scripts/preflight_check.py) (Python 3.10+ stdlib only; zero external dependencies).

## Machine-Local Target Configuration (Zero-Leak Boundary)

This skill never hardcodes hostnames, private IPs, or internal project names. Machine-local cluster profiles live strictly outside Git at:

```text
~/.config/robot-ops-preflight/targets.json
```

Schema example:

```json
{
  "protected_ssh_hosts": ["<robot-alias>", "<infer-alias>"],
  "profiles": {
    "infer-a": {
      "label": "Infer Host A <-> Robot Controller",
      "infer_host": "<ssh-alias-infer>",
      "robot_host": "<ssh-alias-robot>",
      "health_urls": [
        "http://127.0.0.1:18099/api/v1/link/health",
        "http://127.0.0.1:18099/api/v1/system/resources"
      ],
      "expected_ntp_master": "<robot-lan-ip>",
      "expected_rmw": "rmw_cyclonedds_cpp",
      "chrony_master_conf": "/etc/chrony/conf.d/robot_master_server.conf",
      "ros_proc_pattern": "ros2|bringup|realsense|bridge"
    }
  }
}
```

## Standard Workflow

### 1. List Available Profiles

```bash
python3 "$HOME/.gemini/config/skills/robot-ops-preflight/scripts/preflight_check.py" --list
```

### 2. Run Read-Only Preflight on a Target Profile

```bash
python3 "$HOME/.gemini/config/skills/robot-ops-preflight/scripts/preflight_check.py" --profile <profile_name>
```

- Pass `--all` to check every configured profile.
- Pass `--json` for structured output when chaining into another diagnostic step.
- Pass `--timeout 8` if connecting over a slower ProxyJump link.

### 3. Interpret Traffic-Light Diagnostics

| Check | 🟢 PASS | 🟡 WARN | 🔴 FAIL (Action Needed) |
| :--- | :--- | :--- | :--- |
| **Chrony Master (Robot)** | Master conf active & UDP `:123` listening | Extra `.disabled*` backup files present alongside active conf | Master conf missing/renamed (`.disabled*`) or UDP `:123` closed |
| **Chrony Client (Infer)** | Locked (`^*`) on expected master, `\|offset\| <= 5 ms`, `Reach = 377` | `5 ms < \|offset\| <= 50 ms` or `Reach < 377` | Not locked on expected master or `\|offset\| > 50 ms` |
| **ROS 2 RMW / Domain** | All matched processes share identical `expected_rmw` and single `ROS_DOMAIN_ID` | No matching ROS processes running yet | Mixed `RMW_IMPLEMENTATION` (e.g., CycloneDDS vs implicit FastDDS) or multiple `ROS_DOMAIN_ID`s |
| **GPU Compute / VRAM** | VRAM `< 85%` and Temp `< 82 °C` | VRAM `85–92%` or Temp `82–87 °C` | VRAM `> 92%` or Temp `>= 88 °C` or `nvidia-smi` error |
| **Gateway Health URLs** | HTTP 200 and link/camera latencies within normal bounds | Endpoint reachable with degraded/stale sensors | Endpoint unreachable or HTTP error |

### 4. Propose Minimal Fixes (Never Auto-Mutate)

If any check reports `🔴 FAIL`:
- Present the exact red/yellow findings concisely with root cause and exact remediation command(s).
- **Never** automatically restart services, edit `/etc/chrony/conf.d/`, or run `chronyc makestep` during a preflight run — wait for explicit user approval first.

## Verification

Run built-in parser self-tests (works offline with zero SSH access):

```bash
python3 "$HOME/.gemini/config/skills/robot-ops-preflight/scripts/preflight_check.py" --self-test
```
