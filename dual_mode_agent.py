import sqlite3
import os
from datetime import datetime
import hashlib
import getpass

# Try importing ollama
try:
    import ollama
    OLLAMA_AVAILABLE = True
except:
    OLLAMA_AVAILABLE = False

# DB paths
GENERAL_DB = "databases/general_memory.db"
PERSONAL_DB = "databases/personal_memory.db"

# Create table if not exists
def init_db(db_path):
    conn = sqlite3.connect(db_path)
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
    conn.close()

# Store memory
def store(db_path, user_input, response, source="chat"):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute(
        "INSERT INTO memory (timestamp, user_input, agent_response, source) VALUES (?, ?, ?, ?)",
        (datetime.now().isoformat(), user_input, response, source)
    )

    conn.commit()
    conn.close()

# View memory
def view(db_path, filter_type="all"):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    if filter_type == "chat":
        cursor.execute("SELECT * FROM memory WHERE source='chat'")
    elif filter_type == "transfer":
        cursor.execute("SELECT * FROM memory WHERE source='transfer'")
    else:
        cursor.execute("SELECT * FROM memory")

    rows = cursor.fetchall()
    conn.close()

    if not rows:
        print("No data found.\n")
        return

    for r in rows:
        print(f"[{r[0]}] ({r[4]}) {r[2]} | {r[3]}")

# Delete memory
def delete(db_path, mem_id):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM memory WHERE id=?", (mem_id,))
    conn.commit()
    conn.close()
    print("Deleted.")

# Ollama response
def ask_ollama(prompt):
    if not OLLAMA_AVAILABLE:
        return "Ollama not available."
    response = ollama.chat(
        model="llama3.2",
        messages=[{"role": "user", "content": prompt}]
    )
    return response["message"]["content"]



# previous chat

def prev_chats(db_path, limit=5):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT user_input, agent_response FROM memory ORDER BY id DESC LIMIT ?",
        (limit,)
    )
    rows = cursor.fetchall()
    conn.close()

    if not rows:
        print("No previous chats found.\n")
        return

    print(f"\n--- Last {len(rows)} chats ---")
    for ui, ar in reversed(rows):
        print(f"You: {ui}")
        print(f"Agent: {ar}\n")


# Search chats
def search_chats(db_path, keyword):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT user_input, agent_response FROM memory WHERE user_input LIKE ? OR agent_response LIKE ?",
        (f"%{keyword}%", f"%{keyword}%")
    )
    rows = cursor.fetchall()
    conn.close()

    if not rows:
        print(f"No results for '{keyword}'\n")
        return

    print(f"\n--- Search results for '{keyword}' ---")
    for ui, ar in rows:
        print(f"You: {ui}")
        print(f"Agent: {ar}\n")


# Summary
def summarize_chats(db_path, limit=10):
    if not OLLAMA_AVAILABLE:
        print("Ollama not available for summary.\n")
        return

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT user_input, agent_response FROM memory ORDER BY id DESC LIMIT ?",
        (limit,)
    )
    rows = cursor.fetchall()
    conn.close()

    if not rows:
        print("No chats to summarize.\n")
        return

    text = "\n".join([f"You: {ui} | Agent: {ar}" for ui, ar in reversed(rows)])

    response = ollama.chat(
        model="llama3.2",
        messages=[{
            "role": "user",
            "content": f"Summarize this conversation:\n{text}"
        }]
    )

    print("\n--- Summary ---")
    print(response["message"]["content"])
    print()



# pssword function
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()


def set_password():
    pwd = input("Set your private mode password: ")
    confirm = input("Confirm password: ")

    if pwd != confirm:
        print("Passwords do not match!")
        return False

    with open("agent_password.txt", "w") as f:
        f.write(hash_password(pwd))

    print("Password set successfully!\n")
    return True


def verify_password():
    if not os.path.exists("agent_password.txt") or os.stat("agent_password.txt").st_size == 0:
        return set_password()

    pwd = input("Enter private mode password: ")


    with open("agent_password.txt", "r") as f:
        stored_hash = f.read()

    if hash_password(pwd) == stored_hash:
        print("Access granted 🔓\n")
        return True
    else:
        print("Wrong password ❌\n")
        return False



# masking function
def mask_data(text):
    import re

    # Mask numbers (like passwords, phone numbers)
    text = re.sub(r'\b\d+\b', '[MASKED]', text)

    # Mask common sensitive keywords (basic level)
    keywords = ['password', 'pass', 'secret', 'pin']
    for word in keywords:
        text = re.sub(word, '[MASKED]', text, flags=re.IGNORECASE)

    return text


# transfer function
def transfer_to_general(mem_id):
    # Read from personal DB
    conn_p = sqlite3.connect(PERSONAL_DB)
    cursor_p = conn_p.cursor()

    cursor_p.execute("SELECT user_input, agent_response FROM memory WHERE id=?", (mem_id,))
    row = cursor_p.fetchone()
    conn_p.close()

    if not row:
        print("No such memory in private DB.\n")
        return

    user_input, response = row

    # Mask data
    safe_input = mask_data(user_input)
    safe_response = mask_data(response)

    # Store into general DB
    conn_g = sqlite3.connect(GENERAL_DB)
    cursor_g = conn_g.cursor()

    cursor_g.execute("""
        INSERT INTO memory (timestamp, user_input, agent_response, source)
        VALUES (?, ?, ?, ?)
    """, (datetime.now().isoformat(), safe_input, safe_response, "transfer"))

    conn_g.commit()
    conn_g.close()

    print("✅ Data transferred safely to General DB (masked)\n")


#stats function
def show_stats(db_path):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Total entries
    cursor.execute("SELECT COUNT(*) FROM memory")
    total = cursor.fetchone()[0]

    # Chat entries
    try:
        cursor.execute("SELECT COUNT(*) FROM memory WHERE source='chat'")
        chat_count = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM memory WHERE source='transfer'")
        transfer_count = cursor.fetchone()[0]
    except:
        # fallback if source column not used
        chat_count = total
        transfer_count = 0

    conn.close()

    print("\n📊 Stats:")
    print(f"Total entries: {total}")
    print(f"Chat entries: {chat_count}")
    print(f"Transferred entries: {transfer_count}\n")


def delete_by_type(db_path, data_type):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    if data_type == "chat":
        cursor.execute("DELETE FROM memory WHERE source='chat'")
    elif data_type == "transfer":
        cursor.execute("DELETE FROM memory WHERE source='transfer'")
    else:
        print("Invalid type")
        conn.close()
        return

    conn.commit()
    conn.close()

    print(f"✅ Deleted all {data_type} entries\n")


def clear_all(db_path):
    confirm = input("⚠️ Are you sure? This will delete ALL data (yes/no): ")

    if confirm.lower() == "yes":
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        cursor.execute("DELETE FROM memory")

        conn.commit()
        conn.close()

        print("🔥 All data cleared\n")
    else:
        print("Cancelled\n")



def process_input(user_input, mode, db):
    # Handle commands
    if user_input == "/view":
        return "Use CLI for full view (UI support coming soon)"

    elif user_input == "/stats":
        return "Use CLI for stats (UI upgrade later)"

    # Normal chat
    if mode == "general":
        try:
            from ollama import chat
            response = chat(model="llama3.2", messages=[
                {"role": "user", "content": user_input}
            ])
            reply = response["message"].content
        except:
            reply = "⚠️ Ollama not responding"

        store(db, user_input, reply)
        return reply

    elif mode == "private":
        store(db, user_input, "Stored privately")
        return "🔐 Stored in private memory"

#processing function
def process_input(user_input, mode, db):
    # Commands (basic support for UI)
    if user_input.startswith("/view"):
        return "⚠️ Use CLI for full view (UI upgrade coming)"

    if user_input == "/stats":
        return "⚠️ Stats shown in CLI (UI coming)"

    # -------- GENERAL MODE --------
    if mode == "general":
        try:
            from ollama import chat
            response = chat(
                model="llama3.2",
                messages=[{"role": "user", "content": user_input}]
            )
            reply = response["message"]["content"]
        except:
            reply = "⚠️ Ollama not responding"

        store(db, user_input, reply)
        return reply

    # -------- PRIVATE MODE --------
    elif mode == "private":
        store(db, user_input, "Stored privately")
        return "🔐 Stored in private memory"


# ---------------- MAIN ----------------
def run():
    while True:
        print("\nSelect Mode:")
        print("1. Private")
        print("2. General")
        print("Type 'exit' to quit completely")

        choice = input("Enter choice: ").strip()

        if choice.lower() == "exit":
            print("Goodbye mama 😎")
            break

        if choice == "1":
            if not verify_password():
                continue

            mode = "private"
            db = PERSONAL_DB
            print("\n🔐 Private Mode Activated")

        elif choice == "2":
            mode = "general"
            db = GENERAL_DB
            print("\n🤖 General Mode Activated")
        else:
            print("Invalid choice")
            continue

        # Initialize DB
        init_db(db)

        print("\nCommands:")
        print("/view → view all data")
        print("/view chat → view normal chats")
        print("/view transfer → view transferred data")
        print("/delete <id> → delete data")
        print("/transfer <id> → move private → general (masked)")
        print("/switch → change mode")
        print("/stats → show memory stats")
        print("/delete chat → delete all normal chats")
        print("/delete transfer → delete transferred data")
        print("/clear all → delete everything")
        print("exit → close agent\n")
        

        # ---- CHAT LOOP ----
        while True:
            user_input = input("You: ").strip()

            if user_input.lower() == "exit":
                print("Goodbye mama 😎")
                return

            elif user_input == "/switch":
                print("Switching mode...\n")
                break   # go back to mode selection

            elif user_input.startswith("/view"):
                parts = user_input.split()

                if len(parts) == 1:
                    view(db, "all")
                elif parts[1] == "chat":
                    view(db, "chat")
                elif parts[1] == "transfer":
                    view(db, "transfer")
                else:
                    print("Usage: /view [chat|transfer|all]")

                continue

            elif user_input.startswith("/delete"):
                parts = user_input.split()

                if len(parts) == 2 and parts[1].isdigit():
                    delete(db, int(parts[1]))

                elif len(parts) == 2 and parts[1] in ["chat", "transfer"]:
                    delete_by_type(db, parts[1])

                else:
                    print("Usage:")
                    print("/delete <id>")
                    print("/delete chat")
                    print("/delete transfer")

                continue

            elif user_input == "/clear all":
                clear_all(db)
                continue 

            elif user_input == "/prev":
                prev_chats(db)
                continue

            elif user_input.startswith("/search"):
                try:
                    _, keyword = user_input.split(maxsplit=1)
                    search_chats(db, keyword)
                except:
                    print("Usage: /search <keyword>")
                continue

            elif user_input == "/summary":
                summarize_chats(db)
                continue


            elif user_input.startswith("/transfer"):
                if mode != "private":
                    print("⚠️ Transfer allowed only in private mode\n")
                    continue

                try:
                    _, mem_id = user_input.split()
                    transfer_to_general(int(mem_id))
                except:
                    print("Usage: /transfer <id>\n")

                continue


            elif user_input == "/stats":
                show_stats(db)
                continue

            # -------- Mode Behavior --------
            if mode == "general":
                response = ask_ollama(user_input)
            else:
                response = "Stored privately."

            print("Agent:", response)

            store(db, user_input, response)


if __name__ == "__main__":
    run()