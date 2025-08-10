import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import json, os, webbrowser
from datetime import datetime, timedelta

import os

DOCS_DIR = os.path.join(os.path.expanduser("~"), "Documents", "GATE_Syllabus_Tracker")
os.makedirs(DOCS_DIR, exist_ok=True)

CONFIG_FILE = os.path.join(DOCS_DIR, "config.json")
TIME_LOG_FILE = os.path.join(DOCS_DIR, "time_log.json")
LINK_FILE = os.path.join(DOCS_DIR, "subject.json")



# Get or ask for prog.json
def get_data_file():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r") as f:
            return json.load(f).get("data_file")
    else:
        path = filedialog.askopenfilename(title="Select JSON Data File", filetypes=[("JSON files", "*.json")])
        if not path:
            messagebox.showerror("Error", "No JSON file selected. Exiting.")
            exit()
        with open(CONFIG_FILE, "w") as f:
            json.dump({"data_file": path}, f)
        return path

DATA_FILE = get_data_file()

def load_data():
    with open(DATA_FILE, "r") as f:
        return json.load(f)

def save_data():
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=4)

def parse_duration(d):
    if isinstance(d, int): return d
    if isinstance(d, str):
        h = m = s = 0
        for part in d.split():
            if part.endswith('h'): h = int(part[:-1])
            elif part.endswith('m'): m = int(part[:-1])
            elif part.endswith('s'): s = int(part[:-1])
        return h * 3600 + m * 60 + s
    return 0

def format_time(seconds):
    try:
        return str(timedelta(seconds=int(seconds)))
    except:
        return "Invalid"

# Load or initialize time log
if os.path.exists(TIME_LOG_FILE):
    with open(TIME_LOG_FILE, "r") as f:
        time_log = json.load(f)
else:
    time_log = {}

def save_time_log():
    with open(TIME_LOG_FILE, "w") as f:
        json.dump(time_log, f, indent=4)

# Load YouTube links
subject_links = {}
if os.path.exists(LINK_FILE):
    with open(LINK_FILE, "r") as f:
        subject_links = json.load(f)

# Timer logic
def update_timer():
    subject = subject_var.get()
    time_log[subject] = time_log.get(subject, 0) + 1
    save_time_log()
    timer_label.config(text=f"Time: {format_time(time_log[subject])}")
    root.after(1000, update_timer)

def update_total_progress():
    total_videos = total_completed = total_duration = total_completed_duration = 0
    for subject_videos in data.values():
        for v in subject_videos:
            total_videos += 1
            dur = parse_duration(v["duration"])
            total_duration += dur
            if v["completed"]:
                total_completed += 1
                total_completed_duration += dur
    percent = (total_completed / total_videos * 100) if total_videos else 0
    total_progress_bar["value"] = percent
    total_progress_label.config(
        text=f"Total Progress: {percent:.2f}% | {total_completed}/{total_videos} videos"
    )
    total_time_label.config(
        text=f"Total Watched: {format_time(total_completed_duration)} / {format_time(total_duration)}"
    )

def update_subject_progress(subject):
    videos = data[subject]
    completed_videos = [v for v in videos if v["completed"]]
    total = len(videos)
    completed_count = len(completed_videos)
    total_duration = sum(parse_duration(v["duration"]) for v in videos)
    completed_duration = sum(parse_duration(v["duration"]) for v in completed_videos)
    percent = (completed_count / total * 100) if total else 0
    subject_progress_bar["value"] = percent
    subject_progress_label.config(
        text=f"Subject Progress: {percent:.2f}% | {completed_count}/{total} videos"
    )
    subject_time_label.config(
        text=f"Subject Watched: {format_time(completed_duration)} / {format_time(total_duration)}"
    )
    today = datetime.now().strftime("%Y-%m-%d")
    today_done = sum(1 for v in completed_videos if v.get("date") == today)
    today_label.config(text=f"Videos completed today: {today_done}")
    update_total_progress()

def refresh_video_list(subject):
    for widget in scrollable_frame.winfo_children():
        widget.destroy()
    for i, video in enumerate(data[subject]):
        var = tk.BooleanVar(value=video["completed"])
        def create_toggle_command(idx=i, var_ref=var):
            return lambda: (
                data[subject].__setitem__(idx, {
                    **data[subject][idx],
                    "completed": var_ref.get(),
                    "date": datetime.now().strftime("%Y-%m-%d") if var_ref.get() else ""
                }),
                save_data(),
                update_subject_progress(subject)
            )
        cb = tk.Checkbutton(
            scrollable_frame,
            text=f"{video['title']} ({format_time(video['duration'])})",
            variable=var,
            anchor="w",
            justify="left",
            wraplength=700,
            command=create_toggle_command()
        )
        cb.pack(anchor="w", padx=5, pady=2)
    update_subject_progress(subject)
    heading_button.config(text=f"Now Studying: {subject}")
    timer_label.config(text=f"Time: {format_time(time_log.get(subject, 0))}")

def on_subject_change(event):
    refresh_video_list(subject_var.get())

# === GUI Setup ===
data = load_data()

root = tk.Tk()
icon_path = os.path.join("LORD .ico")
if os.path.exists(icon_path):
    root.iconbitmap(icon_path)

root.title("GATE Syllabus Tracker")
root.geometry("980x740")

# Heading Button (Top-Left)
heading_button = tk.Button(root, text="", font=("Arial", 14, "bold"), fg="blue", bg="white", bd=1, relief="solid")
heading_button.place(x=10, y=10)
heading_button.config(command=lambda: webbrowser.open(subject_links.get(subject_var.get(), "#")))

# Timer Label (Top-Right)
timer_label = tk.Label(root, text="Time: 0:00:00", font=("Arial", 12, "bold"), fg="darkgreen")
timer_label.place(relx=1.0, x=-150, y=15, anchor="ne")

# Subject Menu
subject_var = tk.StringVar(value=list(data.keys())[0])
subject_menu = ttk.Combobox(root, textvariable=subject_var, values=list(data.keys()), state="readonly", width=50)
subject_menu.pack(pady=50)
subject_menu.bind("<<ComboboxSelected>>", on_subject_change)

# Progress Indicators
subject_progress_bar = ttk.Progressbar(root, length=600, mode='determinate')
subject_progress_bar.pack(pady=4)
subject_progress_label = tk.Label(root, text="Subject Progress: 0%")
subject_progress_label.pack()
subject_time_label = tk.Label(root, text="Subject Watched: 0:00:00 / 0:00:00")
subject_time_label.pack()

total_progress_bar = ttk.Progressbar(root, length=600, mode='determinate')
total_progress_bar.pack(pady=10)
total_progress_label = tk.Label(root, text="Total Progress: 0%")
total_progress_label.pack()
total_time_label = tk.Label(root, text="Total Watched: 0:00:00 / 0:00:00")
total_time_label.pack()

today_label = tk.Label(root, text="Videos completed today: 0")
today_label.pack()

# Scrollable Video List
frame = tk.Frame(root)
frame.pack(pady=10, fill="both", expand=True)
canvas = tk.Canvas(frame)
scrollbar = ttk.Scrollbar(frame, orient="vertical", command=canvas.yview)
scrollable_frame = tk.Frame(canvas)

scrollable_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
canvas.configure(yscrollcommand=scrollbar.set)

canvas.pack(side="left", fill="both", expand=True)
scrollbar.pack(side="right", fill="y")
canvas.bind_all("<MouseWheel>", lambda e: canvas.yview_scroll(int(-1 * (e.delta / 120)), "units"))

# Start everything
refresh_video_list(subject_var.get())
update_timer()
root.mainloop()
