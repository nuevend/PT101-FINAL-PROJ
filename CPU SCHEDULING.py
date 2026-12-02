from dataclasses import dataclass
from collections import deque
import tkinter as tk
from tkinter import ttk, messagebox
import ctypes

@dataclass
class Process:
    pid: str
    arrival: int
    burst: int
    order: int = 0

@dataclass
class Segment:
    pid: str
    start: int
    end: int
    remaining: int = None

def build_metrics(processes, completion, first_start):
    """Calculate CT, TAT, WT, and RT for every process."""
    metrics = {}
    for p in processes:
        ct = completion[p.pid]
        tat = ct - p.arrival
        wt = tat - p.burst
        rt = first_start[p.pid] - p.arrival
        metrics[p.pid] = {
            "CT": ct,
            "TAT": tat,
            "WT": wt,
            "RT": rt,
        }
    return metrics

def add_segment(timeline, pid, start, end, remaining=None):
    """Append a segment, combining adjacent same-process segments when appropriate."""
    if end <= start:
        return
    if (timeline and timeline[-1].pid == pid
            and timeline[-1].end == start
            and remaining is None
            and timeline[-1].remaining is None):
        timeline[-1].end = end
    else:
        timeline.append(Segment(pid, start, end, remaining))

def simulate_fcfs(processes):
    ordered = sorted(processes, key=lambda p: (p.arrival, p.order))
    time = 0
    completion = {}
    first_start = {}
    timeline = []

    for p in ordered:
        if time < p.arrival:
            add_segment(timeline, "IDLE", time, p.arrival)
            time = p.arrival

        first_start[p.pid] = time
        start = time
        time += p.burst
        completion[p.pid] = time
        add_segment(timeline, p.pid, start, time)

    return build_metrics(processes, completion, first_start), timeline

def simulate_sjf(processes):
    time = 0
    completed = set()
    completion = {}
    first_start = {}
    timeline = []
    total = len(processes)

    while len(completed) < total:
        available = [
            p for p in processes
            if p.pid not in completed and p.arrival <= time
        ]

        if not available:
            next_arrival = min(
                p.arrival for p in processes if p.pid not in completed
            )
            add_segment(timeline, "IDLE", time, next_arrival)
            time = next_arrival
            continue

        p = min(available, key=lambda x: (x.burst, x.arrival, x.order))
        first_start[p.pid] = time
        start = time
        time += p.burst
        completion[p.pid] = time
        completed.add(p.pid)
        add_segment(timeline, p.pid, start, time)

    return build_metrics(processes, completion, first_start), timeline

def simulate_srtf(processes):
    time = 0
    remaining = {p.pid: p.burst for p in processes}
    completion = {}
    first_start = {}
    timeline = []
    total = len(processes)
    completed_count = 0

    while completed_count < total:
        available = [
            p for p in processes
            if p.arrival <= time and remaining[p.pid] > 0
        ]

        if not available:
            next_arrival = min(
                p.arrival for p in processes if remaining[p.pid] > 0
            )
            add_segment(timeline, "IDLE", time, next_arrival)
            time = next_arrival
            continue

        p = min(
            available,
            key=lambda x: (remaining[x.pid], x.arrival, x.order)
        )

        if p.pid not in first_start:
            first_start[p.pid] = time

        start = time
        remaining[p.pid] -= 1
        time += 1
        add_segment(timeline, p.pid, start, time)

        if remaining[p.pid] == 0:
            completion[p.pid] = time
            completed_count += 1

    return build_metrics(processes, completion, first_start), timeline

def simulate_round_robin(processes, quantum):
    if quantum <= 0:
        raise ValueError("Time quantum must be greater than zero.")

    ordered = sorted(processes, key=lambda p: (p.arrival, p.order))
    remaining = {p.pid: p.burst for p in processes}
    completion = {}
    first_start = {}
    timeline = []
    ready = deque()
    time = 0
    next_index = 0
    completed_count = 0
    total = len(processes)

    while completed_count < total:
        # Add all processes that have arrived by the current time.
        while (next_index < total
               and ordered[next_index].arrival <= time):
            ready.append(ordered[next_index])
            next_index += 1

        if not ready:
            if next_index < total:
                next_arrival = ordered[next_index].arrival
                add_segment(timeline, "IDLE", time, next_arrival)
                time = next_arrival
                continue
            break

        p = ready.popleft()

        if p.pid not in first_start:
            first_start[p.pid] = time

        run_for = min(quantum, remaining[p.pid])
        start = time
        time += run_for
        remaining[p.pid] -= run_for

        # New arrivals during this time slice enter the queue before
        # the running process is re-added to the back of the queue.
        while (next_index < total
               and ordered[next_index].arrival <= time):
            ready.append(ordered[next_index])
            next_index += 1

        add_segment(
            timeline, p.pid, start, time,
            remaining=remaining[p.pid]
        )

        if remaining[p.pid] == 0:
            completion[p.pid] = time
            completed_count += 1
        else:
            ready.append(p)

    return build_metrics(processes, completion, first_start), timeline

# =====================================================
# TKINTER GUI
# =====================================================

class CPUSchedulingApp:
    def __init__(self, root):
        self.root = root
        self.root.title("CPU Scheduling Simulator")
        self.root.geometry("1180x780")
        self.root.minsize(980, 650)
        self.root.configure(bg="#0F172A")

        self.processes = []
        self.setup_styles()
        self.create_header()
        self.create_main_interface()

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "TCombobox", padding=8, fieldbackground="#1E293B",
            background="#1E293B", foreground="#F1F5F9",
            bordercolor="#334155", arrowcolor="#CBD5E1",
            font=("Segoe UI", 10)
        )
        style.map(
            "TCombobox",
            fieldbackground=[("readonly", "#1E293B")],
            selectbackground=[("readonly", "#1E293B")],
            selectforeground=[("readonly", "#F1F5F9")]
        )
        style.configure(
            "TEntry", padding=8, fieldbackground="#1E293B",
            foreground="#F1F5F9", bordercolor="#334155",
            font=("Segoe UI", 10)
        )
        style.configure(
            "Treeview", background="#111C30", foreground="#E2E8F0",
            rowheight=32, fieldbackground="#111C30", borderwidth=0,
            font=("Segoe UI", 10)
        )
        style.configure(
            "Treeview.Heading", background="#1E293B", foreground="#94A3B8",
            relief="flat", padding=(8, 9), font=("Segoe UI", 9, "bold")
        )
        style.map(
            "Treeview", background=[("selected", "#29446B")],
            foreground=[("selected", "#FFFFFF")]
        )
        style.configure(
            "Primary.TButton", background="#3B82F6", foreground="#FFFFFF",
            padding=(10, 9), borderwidth=0, font=("Segoe UI", 9, "bold")
        )
        style.map("Primary.TButton", background=[("active", "#2563EB")])
        style.configure(
            "Success.TButton", background="#256D58", foreground="#FFFFFF",
            padding=(10, 8), borderwidth=0, font=("Segoe UI", 9, "bold")
        )
        style.map("Success.TButton", background=[("active", "#1F5A49")])
        style.configure(
            "Danger.TButton", background="#3A2630", foreground="#FCA5A5",
            padding=(10, 8), borderwidth=0, font=("Segoe UI", 9, "bold")
        )
        style.map("Danger.TButton", background=[("active", "#512D38")])
        style.configure(
            "Soft.TButton", background="#263449", foreground="#CBD5E1",
            padding=(10, 8), borderwidth=0, font=("Segoe UI", 9, "bold")
        )
        style.map("Soft.TButton", background=[("active", "#33445D")])

    def create_header(self):
        header = tk.Frame(self.root, bg="#111C30", height=88)
        header.pack(fill="x")
        header.pack_propagate(False)
        inner = tk.Frame(header, bg="#111C30")
        inner.pack(fill="both", expand=True, padx=28, pady=15)

        tk.Label(
            inner, text="CPU Scheduling Simulator",
            font=("Segoe UI", 20, "bold"), fg="#F8FAFC", bg="#111C30"
        ).pack(anchor="w")
   
    def create_main_interface(self):
        container = tk.Frame(self.root, bg="#0F172A")
        container.pack(fill="both", expand=True, padx=22, pady=20)

        # LEFT SIDEBAR: scrollable so controls never disappear on shorter screens.
        left_shell = tk.Frame(container, bg="#0F172A", width=370)
        left_shell.pack(side="left", fill="y", padx=(0, 18))
        left_shell.pack_propagate(False)

        left_canvas = tk.Canvas(
            left_shell, bg="#0F172A", highlightthickness=0, bd=0
        )
        left_scrollbar = ttk.Scrollbar(
            left_shell, orient="vertical", command=left_canvas.yview
        )
        left_canvas.configure(yscrollcommand=left_scrollbar.set)

        left_scrollbar.pack(side="right", fill="y")
        left_canvas.pack(side="left", fill="both", expand=True)

        # All left-side controls live inside this frame and scroll together.
        left = tk.Frame(left_canvas, bg="#0F172A", width=345)
        left_window = left_canvas.create_window(
            (0, 0), window=left, anchor="nw", width=345
        )

        def update_scroll_region(event=None):
            left_canvas.configure(scrollregion=left_canvas.bbox("all"))

        def fit_sidebar_width(event):
            left_canvas.itemconfigure(left_window, width=event.width)

        left.bind("<Configure>", update_scroll_region)
        left_canvas.bind("<Configure>", fit_sidebar_width)

        # Mouse-wheel scrolling when the pointer is over the sidebar.
        def scroll_sidebar(event):
            if getattr(event, "delta", 0):
                left_canvas.yview_scroll(int(-event.delta / 120), "units")
            elif getattr(event, "num", None) == 4:
                left_canvas.yview_scroll(-1, "units")
            elif getattr(event, "num", None) == 5:
                left_canvas.yview_scroll(1, "units")

        for widget in (left_canvas, left):
            widget.bind("<MouseWheel>", scroll_sidebar)
            widget.bind("<Button-4>", scroll_sidebar)
            widget.bind("<Button-5>", scroll_sidebar)

        right = tk.Frame(container, bg="#0F172A")
        right.pack(side="right", fill="both", expand=True)

        # Place algorithm selection above process information.
        self.create_algorithm_panel(left)
        self.create_process_panel(left)
        self.create_result_panel(right)

    def create_card(self, parent):
        return tk.Frame(
            parent, bg="#111C30", highlightbackground="#263449",
            highlightthickness=1, bd=0
        )

    def section_title(self, parent, title):
        tk.Label(
            parent, text=title, font=("Segoe UI", 12, "bold"),
            bg="#111C30", fg="#F1F5F9"
        ).pack(anchor="w", padx=15, pady=(14, 10))

    def create_process_panel(self, parent):
        panel = self.create_card(parent)
        panel.pack(fill="x", pady=(0, 14))
        self.section_title(panel, "Process Table")

        self.pid_entry = self.create_input(panel, "Process ID")
        self.arrival_entry = self.create_input(panel, "Arrival Time")
        self.burst_entry = self.create_input(panel, "Burst Time")

        ttk.Button(
            panel, text="+  Add Process", command=self.add_process,
            style="Success.TButton", cursor="hand2"
        ).pack(fill="x", padx=15, pady=(12, 8))

        table_frame = tk.Frame(panel, bg="#111C30")
        table_frame.pack(fill="x", padx=15, pady=5)
        self.process_table = ttk.Treeview(
            table_frame, columns=("PID", "AT", "BT"),
            show="headings", height=8
        )
        self.process_table.heading("PID", text="PROCESS")
        self.process_table.heading("AT", text="ARRIVAL")
        self.process_table.heading("BT", text="BURST")
        self.process_table.column("PID", width=115, anchor="center")
        self.process_table.column("AT", width=75, anchor="center")
        self.process_table.column("BT", width=75, anchor="center")
        self.process_table.tag_configure("even", background="#111C30")
        self.process_table.tag_configure("odd", background="#162238")
        process_scrollbar = ttk.Scrollbar(
            table_frame, orient="vertical", command=self.process_table.yview
        )
        self.process_table.configure(yscrollcommand=process_scrollbar.set)
        self.process_table.pack(side="left", fill="both", expand=True)
        process_scrollbar.pack(side="right", fill="y")

        self.process_count_label = tk.Label(
            panel, text="0 processes added", bg="#111C30", fg="#94A3B8",
            font=("Segoe UI", 9)
        )
        self.process_count_label.pack(anchor="w", padx=15, pady=(5, 10))

        buttons = tk.Frame(panel, bg="#111C30")
        buttons.pack(fill="x", padx=15, pady=(0, 14))
        ttk.Button(
            buttons, text="Remove Selected", command=self.remove_process,
            style="Danger.TButton", cursor="hand2"
        ).pack(side="left", fill="x", expand=True, padx=(0, 5))
        ttk.Button(
            buttons, text="Clear All", command=self.reset_all,
            style="Soft.TButton", cursor="hand2"
        ).pack(side="left", fill="x", expand=True, padx=(5, 0))

    def create_algorithm_panel(self, parent):
        panel = self.create_card(parent)
        panel.pack(fill="x")
        self.section_title(panel, "Algorithm")

        self.algorithm = tk.StringVar(value="FCFS")
        algorithms = [
            "FCFS", "SJF", "SRTF", "Round Robin",
            "Compare All Algorithms"
        ]
        self.algorithm_menu = ttk.Combobox(
            panel, textvariable=self.algorithm, values=algorithms,
            state="readonly", font=("Segoe UI", 10)
        )
        self.algorithm_menu.pack(fill="x", padx=15, pady=(0, 10))
        self.algorithm_menu.bind(
            "<<ComboboxSelected>>", self.update_quantum_visibility
        )

        self.quantum_frame = tk.Frame(panel, bg="#111C30")
        tk.Label(
            self.quantum_frame, text="Time Quantum", bg="#111C30",
            fg="#94A3B8", font=("Segoe UI", 9)
        ).pack(anchor="w", pady=(2, 5))
        self.quantum_entry = ttk.Entry(self.quantum_frame)
        self.quantum_entry.pack(fill="x", pady=(0, 8))

        ttk.Button(
            panel, text="Run Simulation", command=self.run_simulation,
            style="Primary.TButton", cursor="hand2"
        ).pack(fill="x", padx=15, pady=(10, 15))
        self.update_quantum_visibility()

    def update_quantum_visibility(self, event=None):
        if self.algorithm.get() in ("Round Robin", "Compare All Algorithms"):
            self.quantum_frame.pack(fill="x", padx=15)
        else:
            self.quantum_frame.pack_forget()

    def create_input(self, parent, label):
        frame = tk.Frame(parent, bg="#111C30")
        frame.pack(fill="x", padx=15, pady=4)
        tk.Label(
            frame, text=label, bg="#111C30", fg="#94A3B8",
            font=("Segoe UI", 9)
        ).pack(anchor="w")
        entry = ttk.Entry(frame, font=("Segoe UI", 10))
        entry.pack(fill="x", pady=(4, 0))
        return entry

    def create_result_panel(self, parent):
        panel = self.create_card(parent)
        panel.pack(fill="both", expand=True)

        top = tk.Frame(panel, bg="#111C30")
        top.pack(fill="x", padx=16, pady=15)
        tk.Label(
            top, text="Simulation Results", font=("Segoe UI", 14, "bold"),
            bg="#111C30", fg="#F1F5F9"
        ).pack(side="left")
        self.status_label = tk.Label(
            top, text="Waiting for simulation", bg="#1E293B",
            fg="#94A3B8", font=("Segoe UI", 9), padx=9, pady=5
        )
        self.status_label.pack(side="right")

        output_frame = tk.Frame(panel, bg="#111C30")
        output_frame.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        self.output = tk.Text(
            output_frame, font=("Consolas", 10), bg="#0B1220",
            fg="#DCE5F2", insertbackground="#FFFFFF", relief="flat",
            wrap="none", padx=14, pady=14, state="disabled"
        )
        scrollbar_y = ttk.Scrollbar(
            output_frame, orient="vertical", command=self.output.yview
        )
        scrollbar_x = ttk.Scrollbar(
            panel, orient="horizontal", command=self.output.xview
        )
        self.output.configure(
            yscrollcommand=scrollbar_y.set, xscrollcommand=scrollbar_x.set
        )
        self.output.pack(side="left", fill="both", expand=True)
        scrollbar_y.pack(side="right", fill="y")
        scrollbar_x.pack(side="bottom", fill="x", padx=12)

        self.write_output(
            "CPU SCHEDULING SIMULATOR\n"
            "----------------------------------------\n\n"
            "Add your processes, choose an algorithm, and\n"
            "select Run Simulation to view the results.\n\n"
            "Your Gantt chart and performance metrics will\n"
            "appear here."
        )

    # -------------------------------------------------
    # OUTPUT AND PROCESS MANAGEMENT
    # -------------------------------------------------

    def write_output(self, text):
        self.output.configure(state="normal")
        self.output.delete("1.0", tk.END)
        self.output.insert(tk.END, text)
        self.output.configure(state="disabled")

    def add_process(self):
        pid = self.pid_entry.get().strip()
        arrival_text = self.arrival_entry.get().strip()
        burst_text = self.burst_entry.get().strip()

        if not pid:
            messagebox.showerror("Invalid Input", "Please enter a Process ID.")
            return
        # Only IDs belonging to currently active rows are reserved.
        # Comparing without case sensitivity prevents P1 and p1 being
        # treated as two different processes.
        if any(p.pid.casefold() == pid.casefold() for p in self.processes):
            messagebox.showerror(
                "Duplicate ID",
                "That Process ID is already in the table.\n"
                "Remove the existing process before reusing its ID."
            )
            return

        try:
            arrival = int(arrival_text)
            burst = int(burst_text)
            if arrival < 0 or burst <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror(
                "Invalid Input",
                "Arrival Time must be zero or greater.\n"
                "Burst Time must be greater than zero.\n"
                "Both must be whole numbers."
            )
            return

        process = Process(pid, arrival, burst, len(self.processes))
        self.processes.append(process)
        self.refresh_process_table()

        self.pid_entry.delete(0, tk.END)
        self.arrival_entry.delete(0, tk.END)
        self.burst_entry.delete(0, tk.END)
        self.pid_entry.focus()
        self.status_label.config(text="Process added")
        self.process_count_label.config(
            text=f"{len(self.processes)} process(es) added"
        )

    def refresh_process_table(self):
        """Rebuild the visible table from the active process list."""
        for item in self.process_table.get_children():
            self.process_table.delete(item)

        for index, process in enumerate(self.processes):
            process.order = index
            row_tag = "even" if index % 2 == 0 else "odd"
            self.process_table.insert(
                "", "end",
                values=(process.pid, process.arrival, process.burst),
                tags=(row_tag,)
            )

        count = len(self.processes)
        self.process_count_label.config(
            text=f"{count} process(es) added"
        )

    def remove_process(self):
        selected = self.process_table.selection()
        if not selected:
            messagebox.showwarning(
                "No Selection", "Select a process to remove."
            )
            return

        selected_ids = {
            str(self.process_table.item(item, "values")[0]).casefold()
            for item in selected
        }

        # Remove selected processes from the source list first, then rebuild
        # the table. Once removed, their IDs can immediately be reused.
        self.processes = [
            process for process in self.processes
            if process.pid.casefold() not in selected_ids
        ]
        self.refresh_process_table()
        self.status_label.config(text="Process removed")

    def reset_all(self):
        if self.processes and not messagebox.askyesno(
            "Reset Simulator",
            "Are you sure you want to clear all processes?"
        ):
            return

        self.processes.clear()
        self.refresh_process_table()
        self.pid_entry.delete(0, tk.END)
        self.arrival_entry.delete(0, tk.END)
        self.burst_entry.delete(0, tk.END)
        self.quantum_entry.delete(0, tk.END)
        self.write_output(
            "Welcome to the CPU Scheduling Simulator!\n\n"
            "All process information has been cleared."
        )
        self.status_label.config(text="Waiting for simulation")

    # -------------------------------------------------
    # SIMULATION CONTROL
    # -------------------------------------------------

    def run_simulation(self):
        if not self.processes:
            messagebox.showerror(
                "Missing Processes", "Please add at least one process."
            )
            return

        selected = self.algorithm.get()
        quantum = None

        if selected in ("Round Robin", "Compare All Algorithms"):
            try:
                quantum = int(self.quantum_entry.get())
                if quantum <= 0:
                    raise ValueError
            except ValueError:
                messagebox.showerror(
                    "Invalid Time Quantum",
                    "Enter a whole number greater than zero."
                )
                return

        try:
            if selected == "FCFS":
                self.show_algorithm("FCFS")
            elif selected == "SJF":
                self.show_algorithm("SJF")
            elif selected == "SRTF":
                self.show_algorithm("SRTF")
            elif selected == "Round Robin":
                self.show_algorithm("ROUND ROBIN", quantum)
            else:
                self.compare_algorithms(quantum)
        except Exception as error:
            messagebox.showerror(
                "Simulation Error", f"An unexpected error occurred:\n{error}"
            )
            return

        self.status_label.config(text="Simulation completed")

    def run_selected_algorithm(self, name, quantum=None):
        # Use a separate list so the original process entries remain unchanged.
        processes = [
            Process(p.pid, p.arrival, p.burst, p.order)
            for p in self.processes
        ]
        if name == "FCFS":
            return simulate_fcfs(processes)
        if name == "SJF":
            return simulate_sjf(processes)
        if name == "SRTF":
            return simulate_srtf(processes)
        return simulate_round_robin(processes, quantum)

    # -------------------------------------------------
    # RESULTS DISPLAY
    # -------------------------------------------------

    def show_gantt(self, result, timeline):
        result.append("\nGANTT CHART / EXECUTION TIMELINE\n")
        if not timeline:
            result.append("(No execution segments)")
            return

        result.append("  " + "   ".join(
            f"[ {segment.pid} ]" for segment in timeline
        ))
        boundaries = (
            [timeline[0].start] + [segment.end for segment in timeline]
        )
        result.append("  " + "       ".join(str(t) for t in boundaries))

    def append_metrics(self, result, metrics):
        result.append("\nPROCESS COMPUTATION TABLE\n")
        result.append(
            f"{'Process':<12}{'AT':>6}{'BT':>6}{'CT':>6}"
            f"{'TAT':>7}{'WT':>7}{'RT':>7}"
        )
        result.append("-" * 57)

        for p in self.processes:
            m = metrics[p.pid]
            result.append(
                f"{p.pid:<12}{p.arrival:>6}{p.burst:>6}"
                f"{m['CT']:>6}{m['TAT']:>7}{m['WT']:>7}{m['RT']:>7}"
            )

        count = len(self.processes)
        averages = {
            key: sum(metrics[p.pid][key] for p in self.processes) / count
            for key in ("TAT", "WT", "RT")
        }
        result.append("-" * 57)
        result.append(
            f"\nAverage Turnaround Time : {averages['TAT']:.2f}"
        )
        result.append(f"Average Waiting Time    : {averages['WT']:.2f}")
        result.append(f"Average Response Time   : {averages['RT']:.2f}")

    def show_algorithm(self, name, quantum=None):
        metrics, timeline = self.run_selected_algorithm(name, quantum)
        result = [
            "=" * 65,
            "CPU SCHEDULING SIMULATOR",
            f"ALGORITHM: {name}"
        ]
        if quantum is not None:
            result.append(f"TIME QUANTUM: {quantum}")
        result.append("=" * 65)
        self.show_gantt(result, timeline)

        if name == "ROUND ROBIN":
            result.append("\nROUND ROBIN EXECUTION DETAILS\n")
            result.append(
                f"{'Process':<12}{'Start':<10}{'End':<10}"
                f"{'Remaining BT':<15}"
            )
            for segment in timeline:
                if segment.pid == "IDLE":
                    remaining = "-"
                else:
                    remaining = (
                        segment.remaining
                        if segment.remaining is not None else "-"
                    )
                result.append(
                    f"{segment.pid:<12}{segment.start:<10}"
                    f"{segment.end:<10}{remaining:<15}"
                )

        self.append_metrics(result, metrics)
        self.write_output("\n".join(result))

    def compare_algorithms(self, quantum):
        algorithms = [
            ("FCFS", self.run_selected_algorithm("FCFS")),
            ("SJF", self.run_selected_algorithm("SJF")),
            ("SRTF", self.run_selected_algorithm("SRTF")),
            ("ROUND ROBIN", self.run_selected_algorithm("ROUND ROBIN", quantum))
        ]

        result = [
            "=" * 75,
            "COMPARISON OF ALL CPU SCHEDULING ALGORITHMS",
            f"ROUND ROBIN TIME QUANTUM: {quantum}",
            "=" * 75,
            f"\n{'Algorithm':<18}{'Avg TAT':>14}{'Avg WT':>14}{'Avg RT':>14}",
            "-" * 60
        ]
        count = len(self.processes)

        for name, (metrics, _) in algorithms:
            avg_tat = sum(metrics[p.pid]["TAT"] for p in self.processes) / count
            avg_wt = sum(metrics[p.pid]["WT"] for p in self.processes) / count
            avg_rt = sum(metrics[p.pid]["RT"] for p in self.processes) / count
            result.append(
                f"{name:<18}{avg_tat:>14.2f}{avg_wt:>14.2f}{avg_rt:>14.2f}"
            )

        result.extend([
            "\n",
            "=" * 75,
            "DETAILED SCHEDULING RESULTS",
            "=" * 75
        ])

        for name, (metrics, timeline) in algorithms:
            result.append(f"\n\nALGORITHM: {name}")
            if name == "ROUND ROBIN":
                result.append(f"Time Quantum: {quantum}")
            self.show_gantt(result, timeline)

            if name == "ROUND ROBIN":
                result.append("\nROUND ROBIN EXECUTION DETAILS\n")
                result.append(
                    f"{'Process':<12}{'Start':<10}{'End':<10}"
                    f"{'Remaining BT':<15}"
                )
                for segment in timeline:
                    remaining = (
                        segment.remaining
                        if segment.remaining is not None else "-"
                    )
                    result.append(
                        f"{segment.pid:<12}{segment.start:<10}"
                        f"{segment.end:<10}{remaining:<15}"
                    )

            self.append_metrics(result, metrics)

        self.write_output("\n".join(result))


# =====================================================
# PROGRAM ENTRY POINT
# =====================================================

if __name__ == "__main__":
    # Ask Windows to render the application at the display's native DPI.
    # This helps prevent blurry or pixelated Tkinter text and widgets.
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)  # Per-monitor DPI aware
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()  # Fallback for older Windows
        except Exception:
            pass

    root = tk.Tk()
    app = CPUSchedulingApp(root)
    root.mainloop()