# personal_agent_with_versioned_backup.py
import ollama
from datetime import datetime
import sqlite3 as sqlite
import shutil
import os

# --- Ask for a password (future encryption) ---
DB_PASSWORD = input("Enter your agent memory password: ")

# --- Database paths ---
DB_FILE = "agent_memory_local.db"
BACKUP_DIR = "backups"

# Ensure backup directory exists
os.makedirs(BACKUP_DIR, exist_ok=True)

# --- Initialize database ---
conn = sqlite.connect(DB_FILE)
cursor = conn.cursor()
cursor.execute("""
CREATE TABLE IF NOT EXISTS memory (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT,
    user_input TEXT,
    agent_response TEXT
)
""")
conn.commit()

# --- Ollama chat function ---
def ask_ollama(question: str) -> str:
    response = ollama.chat(
        model="llama3.2",
        messages=[{"role": "user", "content": question}]
    )
    return response["message"]["content"]

# --- Memory functions ---
def store_memory(user_input, agent_response):
    timestamp = datetime.now().isoformat()
    cursor.execute(
        "INSERT INTO memory (timestamp, user_input, agent_response) VALUES (?, ?, ?)",
        (timestamp, user_input, agent_response)
    )
    conn.commit()
    backup_memory_versioned()

def view_memory():
    cursor.execute("SELECT timestamp, user_input, agent_response FROM memory ORDER BY id")
    rows = cursor.fetchall()
    if not rows:
        print("No memories stored yet.\n")
    for ts, ui, ar in rows:
        print(f"[{ts}] You: {ui} | Agent: {ar}")

def search_memory(keyword):
    cursor.execute(
        "SELECT timestamp, user_input, agent_response FROM memory WHERE user_input LIKE ? OR agent_response LIKE ?",
        (f"%{keyword}%", f"%{keyword}%")
    )
    rows = cursor.fetchall()
    if not rows:
        print(f"No memories found matching '{keyword}'.\n")
    for ts, ui, ar in rows:
        print(f"[{ts}] You: {ui} | Agent: {ar}")

def show_previous_chats(n=5):
    cursor.execute("SELECT timestamp, user_input, agent_response FROM memory ORDER BY id DESC LIMIT ?", (n,))
    rows = cursor.fetchall()
    if not rows:
        print("No previous chats found.\n")
    else:
        print(f"--- Last {len(rows)} chats ---")
        for ts, ui, ar in reversed(rows):
            print(f"[{ts}] You: {ui} | Agent: {ar}")
        print("-------------------------\n")

def summarize_previous_chats(n=10):
    cursor.execute("SELECT user_input, agent_response FROM memory ORDER BY id DESC LIMIT ?", (n,))
    rows = cursor.fetchall()
    if not rows:
        print("No previous chats to summarize.\n")
        return
    conversation_text = "\n".join([f"You: {ui} | Agent: {ar}" for ui, ar in reversed(rows)])
    try:
        summary = ollama.chat(
            model="llama3.2",
            messages=[{"role": "user", "content": f"Summarize this conversation:\n{conversation_text}"}]
        )
        print(f"--- Summary of last {len(rows)} chats ---\n{summary['message']['content']}\n")
    except Exception as e:
        print(f"Error generating summary: {e}\n")

# --- Backup function (timestamped version) ---
def backup_memory_versioned():
    try:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_file = os.path.join(BACKUP_DIR, f"agent_memory_backup_{timestamp}.db")
        shutil.copy(DB_FILE, backup_file)
    except Exception as e:
        print(f"Error creating backup: {e}")

# --- Restore function ---
def restore_memory(latest=True):
    backups = sorted([f for f in os.listdir(BACKUP_DIR) if f.startswith("agent_memory_backup_")])
    if not backups:
        print("No backups found to restore.\n")
        return
    if latest:
        backup_file = os.path.join(BACKUP_DIR, backups[-1])
    else:
        print("Available backups:")
        for idx, b in enumerate(backups):
            print(f"{idx + 1}. {b}")
        choice = input("Enter the backup number to restore: ").strip()
        try:
            backup_file = os.path.join(BACKUP_DIR, backups[int(choice)-1])
        except:
            print("Invalid choice.")
            return
    try:
        shutil.copy(backup_file, DB_FILE)
        global conn, cursor
        conn.close()
        conn = sqlite.connect(DB_FILE)
        cursor = conn.cursor()
        print(f"Memory restored from backup: {os.path.basename(backup_file)}\n")
    except Exception as e:
        print(f"Error restoring memory: {e}\n")

# --- Main loop ---
def run_agent():
    print("Your Local Personal Agent with Versioned Backups is Ready! (type 'exit' to stop)")
    print("Commands: /view, /search <keyword>, /prev, /prev chat summary, /restore\n")
    
    while True:
        user_input = input("You: ").strip()
        
        if user_input.lower() == "exit":
            print("Agent stopped — bye!")
            break
        elif user_input.startswith("/view"):
            view_memory()
            continue
        elif user_input.startswith("/search"):
            parts = user_input.split(maxsplit=1)
            if len(parts) == 2:
                search_memory(parts[1])
            else:
                print("Usage: /search <keyword>")
            continue
        elif user_input.startswith("/prev chat summary"):
            summarize_previous_chats()
            continue
        elif user_input.startswith("/prev"):
            show_previous_chats()
            continue
        elif user_input.startswith("/restore"):
            restore_memory()
            continue
        
        # Chat with Ollama and store memory
        try:
            agent_response = ask_ollama(user_input)
            print(f"Agent: {agent_response}\n")
            store_memory(user_input, agent_response)
        except Exception as e:
            print(f"Error communicating with Ollama: {e}\n")

if __name__ == "__main__":
    run_agent()