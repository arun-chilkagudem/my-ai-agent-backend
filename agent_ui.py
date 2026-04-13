import tkinter as tk
from tkinter import ttk, scrolledtext, simpledialog, messagebox
import sqlite3
import shutil
from datetime import datetime
from dual_mode_agent import process_input, GENERAL_DB, PERSONAL_DB

mode = "general"
current_db = GENERAL_DB

# ---------- SECURITY ----------
def ask_password():
    pwd = simpledialog.askstring("Private Mode", "Enter Password:", show='*')
    return pwd == "1234"  # change later


# ---------- SMART DETECTION ----------
def is_sensitive(text):
    keywords = ["password", "secret", "bank", "otp"]
    return any(k in text.lower() for k in keywords)


# ---------- FUNCTIONS ----------
def switch_mode():
    global mode, current_db

    if mode == "general":
        if not ask_password():
            messagebox.showerror("Error", "Wrong Password ❌")
            return

        mode = "private"
        current_db = PERSONAL_DB
        mode_label.config(text="Mode: Private 🔐")

    else:
        mode = "general"
        current_db = GENERAL_DB
        mode_label.config(text="Mode: General 🤖")


def send():
    global mode, current_db

    msg = entry.get()
    if msg.strip() == "":
        return

    # Smart routing
    if is_sensitive(msg):
        mode = "private"
        current_db = PERSONAL_DB
        mode_label.config(text="Mode: Private 🔐")

    add_bubble("You", msg, right=True)

    response = process_input(msg, mode, current_db)

    add_bubble("Agent", response, right=False)

    entry.delete(0, tk.END)


def add_bubble(sender, text, right=False):
    frame = tk.Frame(chat_area, bg="#f0f0f0")

    bubble = tk.Label(
        frame,
        text=f"{sender}: {text}",
        bg="#DCF8C6" if right else "#FFFFFF",
        wraplength=400,
        justify="left",
        padx=10,
        pady=5
    )

    if right:
        bubble.pack(anchor="e", padx=10, pady=2)
    else:
        bubble.pack(anchor="w", padx=10, pady=2)

    chat_area.window_create("end", window=frame)
    chat_area.insert("end", "\n")
    chat_area.see("end")


def backup_db():
    filename = f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
    shutil.copy(current_db, filename)
    messagebox.showinfo("Backup", f"Saved as {filename}")


# ---------- UI ----------
root = tk.Tk()
root.title("My AI Agent")
root.geometry("750x600")

top = tk.Frame(root)
top.pack(fill=tk.X)

mode_label = tk.Label(top, text="Mode: General 🤖")
mode_label.pack(side=tk.LEFT, padx=10)

tk.Button(top, text="Switch", command=switch_mode).pack(side=tk.LEFT)

tk.Button(top, text="Backup", command=backup_db).pack(side=tk.RIGHT, padx=10)

# Tabs
tabs = ttk.Notebook(root)
tabs.pack(fill=tk.BOTH, expand=True)

# CHAT TAB
chat_tab = tk.Frame(tabs)
tabs.add(chat_tab, text="Chat")

chat_area = scrolledtext.ScrolledText(chat_tab, bg="#f0f0f0")
chat_area.pack(fill=tk.BOTH, expand=True)

input_frame = tk.Frame(chat_tab)
input_frame.pack(fill=tk.X)

entry = tk.Entry(input_frame)
entry.pack(side=tk.LEFT, fill=tk.X, expand=True)

tk.Button(input_frame, text="Send", command=send).pack(side=tk.RIGHT)

# MEMORY TAB
memory_tab = tk.Frame(tabs)
tabs.add(memory_tab, text="Memory")

memory_area = scrolledtext.ScrolledText(memory_tab)
memory_area.pack(fill=tk.BOTH, expand=True)

def load_memory():
    conn = sqlite3.connect(current_db)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM memory ORDER BY id DESC LIMIT 20")
    rows = cursor.fetchall()
    conn.close()

    memory_area.delete("1.0", tk.END)
    for r in rows:
        memory_area.insert(tk.END, f"{r[2]} → {r[3]}\n\n")

tk.Button(memory_tab, text="Load Memory", command=load_memory).pack()

# STATS TAB
stats_tab = tk.Frame(tabs)
tabs.add(stats_tab, text="Stats")

stats_area = scrolledtext.ScrolledText(stats_tab)
stats_area.pack(fill=tk.BOTH, expand=True)

def load_stats():
    conn = sqlite3.connect(current_db)
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM memory")
    total = cursor.fetchone()[0]

    conn.close()

    stats_area.delete("1.0", tk.END)
    stats_area.insert(tk.END, f"Total Entries: {total}")

tk.Button(stats_tab, text="Load Stats", command=load_stats).pack()

root.mainloop()