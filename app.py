
from flask import Flask, render_template, jsonify
import psutil
import time
import platform

app = Flask(__name__)

# Find when the computer started
boot_time = psutil.boot_time()


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/api/system")
def system_info():

    # CPU usage
    cpu = psutil.cpu_percent(interval=0.2)

    # RAM information
    memory = psutil.virtual_memory()

    # Disk information
    disk = psutil.disk_usage("/")

    # Network information
    network = psutil.net_io_counters()

    # Calculate system uptime
    uptime_seconds = int(time.time() - boot_time)

    hours = uptime_seconds // 3600
    minutes = (uptime_seconds % 3600) // 60

    data = {
        "cpu": cpu,
        "ram": memory.percent,
        "ram_total": round(memory.total / (1024 ** 3), 2),
        "disk": disk.percent,
        "disk_total": round(disk.total / (1024 ** 3), 2),
        "network_sent": round(network.bytes_sent / (1024 ** 2), 2),
        "network_received": round(network.bytes_recv / (1024 ** 2), 2),
        "uptime": f"{hours} hours {minutes} minutes",
        "system": platform.system()
    }

    return jsonify(data)


if __name__ == "__main__":
    app.run(debug=True)
