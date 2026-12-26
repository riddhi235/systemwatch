
from flask import Flask, render_template, jsonify, Response
import psutil
import time
import platform
import csv
import io
import os

app = Flask(__name__)

# Initialise overall CPU measurement
psutil.cpu_percent(interval=None)

# Initialise per-process CPU measurements
for process in psutil.process_iter():
    try:
        process.cpu_percent(interval=None)
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        pass


def get_uptime():
    seconds = int(time.time() - psutil.boot_time())

    days = seconds // 86400
    hours = (seconds % 86400) // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60

    return f"{days}d {hours}h {minutes}m {secs}s"


def get_disk():
    if platform.system() == "Windows":
        path = os.environ.get("SystemDrive", "C:") + "\\"
    else:
        path = "/"

    return psutil.disk_usage(path)


def get_processes():
    processes = []
    cpu_count = psutil.cpu_count() or 1

    for process in psutil.process_iter(
        ["pid", "name", "memory_percent", "cpu_percent"]
    ):
        try:
            info = process.info
            name = info["name"] or "Unknown"

            if info["pid"] == 0 or name.lower() == "system idle process":
                continue

            memory_mb = process.memory_info().rss / (1024 ** 2)

            process_cpu = (info["cpu_percent"] or 0) / cpu_count

            processes.append({
                "pid": info["pid"],
                "name": name,
                "cpu": round(process_cpu, 1),
                "memory": round(info["memory_percent"] or 0, 1),
                "memory_mb": round(memory_mb, 1)
            })

        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    top_cpu = sorted(
        processes,
        key=lambda x: x["cpu"],
        reverse=True
    )[:5]

    top_ram = sorted(
        processes,
        key=lambda x: x["memory"],
        reverse=True
    )[:5]

    return top_cpu, top_ram


def collect_data():
    cpu = psutil.cpu_percent(interval=0.5)

    memory = psutil.virtual_memory()
    disk = get_disk()
    network = psutil.net_io_counters()

    top_cpu, top_ram = get_processes()

    return {
        "cpu": round(cpu, 1),
        "ram": round(memory.percent, 1),
        "ram_total": round(memory.total / (1024 ** 3), 2),
        "disk": round(disk.percent, 1),
        "disk_total": round(disk.total / (1024 ** 3), 2),
        "network_sent": round(network.bytes_sent / (1024 ** 2), 2),
        "network_received": round(network.bytes_recv / (1024 ** 2), 2),
        "uptime": get_uptime(),
        "system": platform.system(),
        "processor": platform.processor(),
        "top_cpu": top_cpu,
        "top_ram": top_ram,
        "timestamp": time.strftime("%H:%M:%S")
    }


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/api/system")
def system_info():
    return jsonify(collect_data())


@app.route("/api/export")
def export_data():
    data = collect_data()

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow(["Metric", "Value"])
    writer.writerow(["CPU Usage", data["cpu"]])
    writer.writerow(["RAM Usage", data["ram"]])
    writer.writerow(["Total RAM (GB)", data["ram_total"]])
    writer.writerow(["Disk Usage", data["disk"]])
    writer.writerow(["Total Disk (GB)", data["disk_total"]])
    writer.writerow(["Network Sent (MB)", data["network_sent"]])
    writer.writerow(["Network Received (MB)", data["network_received"]])
    writer.writerow(["System Uptime", data["uptime"]])
    writer.writerow(["Operating System", data["system"]])

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={
            "Content-Disposition":
            "attachment; filename=systemwatch_report.csv"
        }
    )


if __name__ == "__main__":
    app.run(debug=True)
