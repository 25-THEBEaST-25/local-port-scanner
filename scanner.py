import socket
import re
import concurrent.futures
from flask import Flask, render_template, request

app = Flask(__name__)

def is_valid_target(target):
    # Regex for IP, Hostname, or localhost
    ip_pattern = r"^(?:[0-9]{1,3}\.){3}[0-9]{1,3}$"
    host_pattern = r"^[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    if re.match(ip_pattern, target) or re.match(host_pattern, target) or target == "localhost":
        return True
    return False

def check_port(target, port):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(0.5) # 0.5s is plenty for most networks
    result = s.connect_ex((target, port))
    s.close()
    return {"port": port, "status": "OPEN" if result == 0 else "CLOSED"}

def perform_scan(target):
    common_ports = [21, 22, 23, 25, 53, 80, 110, 443, 3000, 3306, 5000, 8080]
    results = []
    
    # Run scans in parallel so it takes 0.5s total instead of 6s+
    with concurrent.futures.ThreadPoolExecutor(max_workers=20) as executor:
        futures = [executor.submit(check_port, target, port) for port in common_ports]
        for future in concurrent.futures.as_completed(futures):
            results.append(future.result())
    
    return sorted(results, key=lambda x: x['port'])

@app.route("/", methods=["GET", "POST"])
def index():
    results = None
    target = ""
    error = None

    if request.method == "POST":
        target = request.form.get("target", "").strip()
        
        if not target:
            error = "Please enter an IP or Hostname."
        elif not is_valid_target(target):
            error = "Invalid format! Try 127.0.0.1 or google.com"
        else:
            try:
                results = perform_scan(target)
            except Exception as e:
                error = f"Scan failed: {str(e)}"
            
    return render_template("index.html", results=results, target=target, error=error)

if __name__ == "__main__":
    app.run(debug=True)