"""Three-machine simulator. Supports status changes and intentional offline periods."""
import argparse, random, time
from datetime import datetime, timezone
import requests

API = "http://localhost:8000/api/v1/telemetry"
MACHINES = [
    {"machine_id":"IMM-001", "product":"PVC-ELBOW-20", "mold":"MOLD-ELB-020", "recipe":"RCP-PVC-01"},
    {"machine_id":"IMM-002", "product":"PVC-TEE-25", "mold":"MOLD-TEE-025", "recipe":"RCP-PVC-02"},
    {"machine_id":"IMM-003", "product":"PVC-SOCKET-32", "mold":"MOLD-SOC-032", "recipe":"RCP-PVC-03"},
]

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--interval", type=float, default=2.0, help="seconds between machine updates")
    parser.add_argument("--offline-machine", default="", help="machine ID to keep offline, e.g. IMM-003")
    parser.add_argument("--offline-after", type=int, default=0, help="stop sending for this machine after N cycles")
    args = parser.parse_args()
    counts = {m["machine_id"]: 0 for m in MACHINES}
    print(f"Simulator running -> {API}; Ctrl+C to stop")
    while True:
        for index, machine in enumerate(MACHINES):
            mid = machine["machine_id"]
            counts[mid] += 1
            if mid == args.offline_machine and args.offline_after and counts[mid] > args.offline_after:
                print(f"{mid}: intentionally OFFLINE (no telemetry sent)")
                continue
            status = "ALARM" if counts[mid] % 31 in (0, 1, 2) else ("STOP" if counts[mid] % 17 == 0 else "RUN")
            job = f"JOB-{mid[-3:]}-{datetime.now().strftime('%y%m%d')}"
            good = max(0, counts[mid] * (2 + index))
            payload = {"machine_id":mid, "timestamp":datetime.now(timezone.utc).isoformat(),
                "machine_status":status, "cycle_time":round(random.uniform(21, 34), 2),
                "shot_count":counts[mid], "injection_pressure":round(random.uniform(75, 115), 2),
                "barrel_temperature":round(random.uniform(185, 215), 2), "job_number":job,
                "product_code":machine["product"], "mold_id":machine["mold"], "recipe_id":machine["recipe"],
                "good_quantity":good, "reject_quantity":max(0, counts[mid] // 25),
                "alarm_code":"INJ-PRESS-HIGH" if status == "ALARM" else None,
                "alarm_message":"Injection pressure exceeded simulated limit" if status == "ALARM" else None}
            try:
                response = requests.post(API, json=payload, timeout=3)
                response.raise_for_status()
                print(f"{mid}: {status} | {job} | shots={counts[mid]}")
            except requests.RequestException as exc:
                print(f"{mid}: send failed: {exc}")
        time.sleep(args.interval)

if __name__ == "__main__": main()
