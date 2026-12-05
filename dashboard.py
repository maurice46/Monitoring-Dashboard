import tkinter as tk
import time

from tkinter import ttk
from system_monitor import SystemMonitor
from network_monitor import NetworkMonitor
from process_manager import ProcessManager
from alert_manager import AlertManager

class Dashboard:
    BG = "#20242c"
    CARD_BG = "#303744"
    FG = "#ffffff"
    MUTED = "#9ca3af"
    BLUE = "#3b82f6"
    BLUE_ACTIVE = "#2563eb" 
    RED = "#f87171"

    REFRESH_MS = 2000 # how oten dashboard updates
    FIRST_UPDATE_MS = 1000 # wait before first reading so CPU % and speed cover a real interval
    MIN_REFRESH_GAP = 0.5 # seconds; refresh clicks closer together than this are ignored 

    PLACEHOLDER = "--"

# ------------------------------------ setup --------------------------------------
    def __init__(self):
        self.system_monitor = SystemMonitor()
        self.network_monitor = NetworkMonitor()
        self.process_manager = ProcessManager()
        self.alert_manager = AlertManager(monitor=self.system_monitor)

        # id of the pending window.after() call (so Refresh can't stack timers)
        self.update_job = None
        # time.monotonic() of the last refresh 
        self.last_update = 0.0

        self.window = tk.Tk()
        self.window.title("PC Monitoring Dashboard")
        self.window.geometry("800x800")
        self.window.minsize(700, 700)
        self.window.maxsize(800, 1000)
        self.window.config(bg=self.BG)
        self.window.protocol("WM_DELETE_WINDOW", self.close)

        self.setup_styles()
        self.create_metric_widgets()
        self.create_process_widget()
        self.create_alert_widget()

        # the cards start with placeholders, the first real reading comes after a short wait 
        self.update_job = self.window.after(self.FIRST_UPDATE_MS, self.update_monitors)

    def setup_styles(self):
        # dark theme for the process table
        style = ttk.Style(self.window)
        style.theme_use("clam")
        style.configure("Treeview",
                        background=self.CARD_BG,
                        fieldbackground=self.CARD_BG,
                        foreground=self.FG,
                        rowheight=22,
                        borderwidth=0)
        style.configure("Treeview.Heading",
                        background=self.BG,
                        foreground=self.FG,
                        font=("Segoe UI", 10, "bold"),
                        relief="flat")
        style.map("Treeview",
                  background=[("selected", self.BLUE)],
                  foreground=[("selected", "white")])
        style.map("Treeview.Heading",
                  background=[("active", self.CARD_BG)])

    def create_metric_widgets(self):
        self.title_label = tk.Label(self.window, 
                                    text="Monitoring Dashboard", 
                                    font=("Segoe UI", 18, "bold"),
                                    bg=self.BG,
                                    fg=self.FG)
        self.title_label.pack(pady=(10,5))

        # container for the metrics cards
        self.metrics_frame = tk.Frame(self.window, bg=self.BG)
        self.metrics_frame.pack(fill="x", padx=10, pady=5)
        
        # create metric cards 
        self.display_cpu_frame()
        self.display_memory_frame()
        self.display_disk_frame()
        self.display_bytes_frame()
        self.display_network_frame()
        self.display_button_frame()

        # arrange cards in a 3 x 2 grid
        # only the card frames go in the grid, their labels are packed inside each card
        self.cpu_frame.grid(row=0, column=0, padx=8, pady=8, sticky="nsew")
        self.memory_frame.grid(row=0, column=1, padx=8, pady=8, sticky="nsew")
        self.disk_frame.grid(row=0, column=2, padx=8, pady=8, sticky="nsew")
        self.network_stats_frame.grid(row=1, column=0, padx=8, pady=8, sticky="nsew")
        self.network_speed_frame.grid(row=1, column=1, padx=8, pady=8, sticky="nsew")
        self.metrics_refresh_button_frame.grid(row=1, column=2, padx=8, pady=8, sticky="nsew")

        # uniform makes every column the same width no matter how long its text is 
        for col in range(3): # 3 columns 
            self.metrics_frame.grid_columnconfigure(col, weight=1, uniform="cards")
        # together with sticky="nsew", this makes the cards in a row the same height
        for row in range(2): 
            self.metrics_frame.grid_rowconfigure(row, weight=1, uniform="rows") 

    def create_process_widget(self):
        # container for the process table
        self.process_manager_frame = tk.Frame(self.window, bg=self.BG)
        self.process_manager_frame.pack(fill="x", padx=10, pady=5)

        self.display_process_frame()

    def create_alert_widget(self):
        # container for the alert manager 
        self.alert_manager_frame = tk.Frame(self.window, bg=self.BG)
        self.alert_manager_frame.pack(fill="x", padx=10, pady=5)

        self.display_alert_frame()
    
    def create_frame(self, parent, title):
        frame = tk.Frame(parent, bg=self.CARD_BG)
        tk.Label(frame,
                 text=title,
                 font=("Segoe UI", 12, "bold"),
                 bg=self.CARD_BG,
                 fg=self.FG).pack(pady=(5,3))
        return frame

    def add_metric_label(self, parent, text, font=("Segoe UI", 10), bg=CARD_BG, fg=FG, wraplength=None):
        label = tk.Label(parent, text=text, font=font, bg=bg, fg=fg, anchor="w", wraplength=wraplength)
        label.pack(fill="x", padx=10, pady=2)
        return label

    def close(self):
        if self.update_job is not None:
            self.window.after_cancel(self.update_job)
            self.update_job = None
        self.window.destroy()

# ------------------------------ display metric cards ---------------------------------

    def display_cpu_frame(self): 
        self.cpu_frame = self.create_frame(self.metrics_frame, "CPU")
        self.cpu_label = self.add_metric_label(self.cpu_frame, f"Usage: {self.PLACEHOLDER}")

    def display_memory_frame(self):
        self.memory_frame = self.create_frame(self.metrics_frame, "MEMORY")
        self.memory_total = self.add_metric_label(self.memory_frame, f"Total: {self.PLACEHOLDER}")
        self.memory_used = self.add_metric_label(self.memory_frame, f"Used: {self.PLACEHOLDER}")
        self.memory_available = self.add_metric_label(self.memory_frame, f"Available: {self.PLACEHOLDER}")
        self.memory_percent = self.add_metric_label(self.memory_frame, f"Usage: {self.PLACEHOLDER}")

    def display_disk_frame(self):
        self.disk_frame = self.create_frame(self.metrics_frame, "DISK")
        self.disk_total = self.add_metric_label(self.disk_frame, f"Total: {self.PLACEHOLDER}")
        self.disk_used = self.add_metric_label(self.disk_frame, f"Used: {self.PLACEHOLDER}")
        self.disk_free = self.add_metric_label(self.disk_frame, f"Free: {self.PLACEHOLDER}")
        self.disk_percent = self.add_metric_label(self.disk_frame, f"Usage: {self.PLACEHOLDER}")

    def display_bytes_frame(self):
        self.network_stats_frame = self.create_frame(self.metrics_frame, "BYTES")
        self.network_bytes_received = self.add_metric_label(self.network_stats_frame, f"Bytes Received: {self.PLACEHOLDER}")
        self.network_bytes_sent = self.add_metric_label(self.network_stats_frame, f"Bytes Sent: {self.PLACEHOLDER}")

    def display_network_frame(self):
        self.network_speed_frame = self.create_frame(self.metrics_frame, "SPEED")
        self.upload_mbps = self.add_metric_label(self.network_speed_frame, f"Upload: {self.PLACEHOLDER}")
        self.download_mbps = self.add_metric_label(self.network_speed_frame, f"Download: {self.PLACEHOLDER}")

    def display_button_frame(self):
            self.metrics_refresh_button_frame = self.create_frame(self.metrics_frame, "MONITORING")

            self.metrics_refresh_button = tk.Button(self.metrics_refresh_button_frame,
                                                    text="Refresh",
                                                    font=("Segoe UI", 10, "bold"),
                                                    bg=self.BLUE,
                                                    fg="white",
                                                    activebackground=self.BLUE_ACTIVE,
                                                    activeforeground="white",
                                                    relief="flat",
                                                    command=self.manual_refresh,
                                                    cursor="hand2")  
            self.metrics_refresh_button.pack(padx=10, pady=(5,4))
           
            self.metrics_status_label = tk.Label(self.metrics_refresh_button_frame,
                                             text="Starting...",
                                             font=("Segoe UI", 9),
                                             bg=self.CARD_BG,
                                             fg=self.MUTED,
                                             wraplength=180,
                                             justify="center")
            self.metrics_status_label.pack(padx=10, pady=(0,5))

    def display_process_frame(self):
        self.process_frame = self.create_frame(self.process_manager_frame, "PROCESSES")
        self.process_frame.pack(fill="x")

        columns = (("pid", "PID", 70), ("name", "Name", 250), ("cpu", "CPU %", 80),
               ("memory", "Memory (MB)", 110), ("status", "Status", 100))
        
        self.process_tree = ttk.Treeview(self.process_frame,
                                         columns=[c[0] for c in columns],
                                         show="headings", 
                                         height=6)
        
        for key, heading, width in columns:
            self.process_tree.heading(key, text=heading)
            self.process_tree.column(key, width=width, anchor="w")

        self.process_tree.pack(fill="x", padx=10, pady=(0, 10))

    def display_alert_frame(self):
        self.alert_frame = self.create_frame(self.alert_manager_frame, "ALERTS")
        self.alert_frame.pack(fill="x")
        self.alert_text = self.add_metric_label(self.alert_frame, text="No active alerts", wraplength=740)

 
# ------------------------------ updating stuff --------------------------
    def manual_refresh(self):
        # rapid clicks would measure CPU and speed over a few milliseconds (meaningless numbers)
        # and rescan every process each time, so ignore clicks that come too soon
        if time.monotonic() - self.last_update < self.MIN_REFRESH_GAP:
            return
        self.update_monitors()


    def update_monitors(self):
        if self.update_job is not None:
            self.window.after_cancel(self.update_job)
            self.update_job = None

        try:
            cpu = self.system_monitor.get_cpu_usage()
            memory = self.system_monitor.get_memory_usage()
            disk = self.system_monitor.get_disk_usage()

            self.update_cpu(cpu)
            self.update_memory(memory)
            self.update_disk(disk)
            self.update_bytes(self.network_monitor.get_network_stats())
            self.update_speed(self.network_monitor.get_network_speed())
            self.update_process_table()
            self.update_alerts(cpu, memory, disk)
            self.metrics_status_label.config(text=f"Last updated {time.strftime('%H:%M:%S')}",
                                             fg=self.MUTED)
        except Exception as error:
            # show the problem instead of failing silently, the next refresh will try again
            self.metrics_status_label.config(text=f"Update failed: {error}", fg=self.RED)
        finally:
            # always schedule the next refresh, even if this one failed
            self.last_update = time.monotonic()
            self.update_job = self.window.after(self.REFRESH_MS, self.update_monitors)

# ------------------------------ updating functions --------------------------
    def update_cpu(self, cpu):
        self.cpu_label.config(text=f"Usage: {cpu:.1f}%")

    def update_memory(self, memory):
        self.memory_total.config(text=f"Total: {memory['total']:.2f} GB")
        self.memory_used.config(text=f"Used: {memory['used']:.2f} GB")
        self.memory_available.config(text=f"Available: {memory['available']:.2f} GB")
        self.memory_percent.config(text=f"Usage: {memory['percent']:.1f}%")

    def update_disk(self, disk):
        self.disk_total.config(text=f"Total: {disk['total']:.2f} GB")
        self.disk_used.config(text=f"Used: {disk['used']:.2f} GB")
        self.disk_free.config(text=f"Free: {disk['free']:.2f} GB")
        self.disk_percent.config(text=f"Usage: {disk['percent']:.1f}%")

    def update_bytes(self, stats):
        gb = 1024 ** 3
        self.network_bytes_received.config(text=f"Received: {stats['bytes_received'] / gb:.2f} GB")
        self.network_bytes_sent.config(text=f"Sent: {stats['bytes_sent'] / gb:.2f} GB")

    def update_speed(self, speed):
        self.upload_mbps.config(text=f"Upload: {speed['upload_mbps']:.2f} Mbps")
        self.download_mbps.config(text=f"Download: {speed['download_mbps']:.2f} Mbps")

    def update_process_table(self):
        processes = self.process_manager.get_running_processes()
        top = sorted(processes.values(), key=lambda p: p["memory_rss"], reverse=True)[:6]

        # remember the selected row so it survives the refresh
        selected = self.process_tree.selection()

        self.process_tree.delete(*self.process_tree.get_children())

        for p in top:
            # use the PID as the row id so the same process keeps the same row
            self.process_tree.insert("", "end", iid=str(p["pid"]), values=(
                p["pid"], p["name"], f"{p['cpu_percent']:.1f}", f"{p['memory_mb']:.2f}", p["status"]
            ))

        still_listed = [iid for iid in selected if self.process_tree.exists(iid)]
        if still_listed:
            self.process_tree.selection_set(still_listed)

    def update_alerts(self, cpu, memory, disk):
        alerts = self.alert_manager.check_all(cpu, memory, disk)[:20]
        text = "\n".join(f"Alert: {a}" for a in alerts) if alerts else "No active alerts"
        self.alert_text.config(text=text)

    def run(self):
        self.window.mainloop()

