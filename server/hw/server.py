"""hw: a one-off page that reports this server's hardware (CPU, memory, GPU, disk).

Python standard library only. Listens on 127.0.0.1:<port>; Caddy serves it at /hw/.
Temporary: remove from apps.json once the hardware is known.
"""
import http.server
import shutil
import subprocess
import sys

PS = r"""
$ErrorActionPreference = 'SilentlyContinue'
$cpu = Get-CimInstance Win32_Processor
$cs  = Get-CimInstance Win32_ComputerSystem
$os  = Get-CimInstance Win32_OperatingSystem
$gpu = Get-CimInstance Win32_VideoController
$mem = Get-CimInstance Win32_PhysicalMemory
$dsk = Get-CimInstance Win32_LogicalDisk -Filter "DriveType=3"
"== CPU"
foreach ($c in $cpu) { "{0} | cores {1} | threads {2} | max {3} MHz" -f $c.Name.Trim(), $c.NumberOfCores, $c.NumberOfLogicalProcessors, $c.MaxClockSpeed }
"== Memory"
"total {0:N1} GB, free {1:N1} GB" -f ($cs.TotalPhysicalMemory/1GB), ($os.FreePhysicalMemory*1KB/1GB)
foreach ($m in $mem) { "  module {0:N0} GB at {1} MHz" -f ($m.Capacity/1GB), $m.Speed }
"== GPU"
foreach ($g in $gpu) { "{0} | driver {1} | reported memory {2:N1} GB" -f $g.Name, $g.DriverVersion, ($g.AdapterRAM/1GB) }
"== Disk"
foreach ($d in $dsk) { "{0} size {1:N0} GB, free {2:N0} GB" -f $d.DeviceID, ($d.Size/1GB), ($d.FreeSpace/1GB) }
"== System"
"{0} {1} | {2} {3}" -f $cs.Manufacturer, $cs.Model, $os.Caption, $os.Version
"""


def report():
    parts = []
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", PS],
            capture_output=True, text=True, timeout=60)
        parts.append(out.stdout.strip() or out.stderr.strip())
    except Exception as e:  # report the failure instead of crashing
        parts.append("powershell failed: %r" % (e,))
    smi = shutil.which("nvidia-smi")
    if smi:
        try:
            out = subprocess.run([smi], capture_output=True, text=True, timeout=30)
            parts.append("== nvidia-smi\n" + out.stdout.strip())
        except Exception as e:
            parts.append("nvidia-smi failed: %r" % (e,))
    else:
        parts.append("== nvidia-smi\nnot found")
    return "\n\n".join(parts) + "\n"


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        body = report().encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 5901
    http.server.ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
