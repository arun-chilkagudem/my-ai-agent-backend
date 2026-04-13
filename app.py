import sqlite3
import re
from parser import parse_input
from query_parser import parse_query

# ---------------------------
# 🧱 Database setup
# ---------------------------
conn = sqlite3.connect("memory.db")
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS memory (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category TEXT,
    key TEXT,
    value TEXT
)
""")
conn.commit()

# ---------------------------
# 🔄 Normalize time helper
# ---------------------------
def normalize_time(time_str):
    """Convert '8 am', '11 PM' etc. → '08:00', '23:00'"""
    time_str = time_str.lower().replace(" ", "")
    hour = int(re.findall(r"\d+", time_str)[0])

    if "pm" in time_str and hour != 12:
        hour += 12
    if "am" in time_str and hour == 12:
        hour = 0

    return f"{hour:02d}:00"

# ---------------------------
# 🔄 Migrate old times
# ---------------------------
for time_key in ["wake_time", "sleep_time"]:
    cursor.execute("SELECT id, value FROM memory WHERE key=?", (time_key,))
    rows = cursor.fetchall()
    for row_id, old_value in rows:
        new_value = normalize_time(old_value)
        if old_value != new_value:
            cursor.execute(
                "UPDATE memory SET value=? WHERE id=?",
                (new_value, row_id)
            )
conn.commit()
print("✅ Old times normalized automatically")

# ---------------------------
# 🧠 Context variable
# ---------------------------
last_category = None

# ---------------------------
# 🔍 Ask memory function
# ---------------------------
def ask_memory(question):
    global last_category
    category, key = parse_query(question)
    q_lower = question.lower()

    # --- Handle follow-ups robustly ---
    if not category:
        # Infer from last category
        if last_category:
            category = last_category
            if "sleep" in q_lower:
                key = "sleep_time"
            elif "wake" in q_lower:
                key = "wake_time"
            elif "work" in q_lower or "profession" in q_lower:
                key = "profession"
            elif "name" in q_lower:
                key = "name"
        else:
            # Try keyword inference even without context
            if "sleep" in q_lower:
                category, key = "routine", "sleep_time"
            elif "wake" in q_lower:
                category, key = "routine", "wake_time"
            elif "work" in q_lower or "profession" in q_lower:
                category, key = "personal", "profession"
            elif "name" in q_lower:
                category, key = "personal", "name"

    # Save context
    if category:
        last_category = category

    # Show summary only if explicitly requested
    if "what do you know" in q_lower or "summary" in q_lower:
        cursor.execute("SELECT category, key, value FROM memory")
        results = cursor.fetchall()
        if results:
            print("\nHere's what I know about you:\n")
            for cat, k, val in results:
                if k == "wake_time":
                    print(f"- You wake up at {val}")
                elif k == "sleep_time":
                    print(f"- You sleep at {val}")
                elif k == "profession":
                    print(f"- You are a {val}")
                elif k == "name":
                    print(f"- Your name is {val}")
        else:
            print("I don't know anything about you yet.")
        return

    # Normal query handling
    if category and key:
        cursor.execute(
            "SELECT value FROM memory WHERE category=? AND key=?",
            (category, key)
        )
        result = cursor.fetchone()
        if result:
            if key == "wake_time":
                print(f"You usually wake up at {result[0]}")
            elif key == "sleep_time":
                print(f"You usually sleep at {result[0]}")
            elif key == "profession":
                print(f"You are a {result[0]}")
            elif key == "name":
                print(f"Your name is {result[0]}")
        else:
            print("I don't know that yet.")
    else:
        print("I didn't understand the question.")

# ---------------------------
# 📝 Main auto mode loop
# ---------------------------
print("Your Memory Agent is Ready! Type 'exit' to stop.\n")

while True:
    user_input = input("You: ").strip()
    
    # 🔥 Exit check first
    if user_input.lower() == "exit":
        print("Goodbye mama 😄")
        break

    # Detect if input is a statement to store
    statement_triggers = ["i ", "i'm", "i am", "wake", "sleep", "work as", "name is"]
    if any(trigger in user_input.lower() for trigger in statement_triggers):
        sentences = re.split(r"[.?!]", user_input)
        final_updates = {}
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
            results = parse_input(sentence)
            for category, key, value in results:
                # Normalize wake/sleep times automatically
                if key in ["wake_time", "sleep_time"]:
                    value = normalize_time(value)
                final_updates[(category, key)] = value

        for (category, key), value in final_updates.items():
            cursor.execute(
                "SELECT * FROM memory WHERE category=? AND key=?",
                (category, key)
            )
            existing = cursor.fetchone()
            if existing:
                cursor.execute(
                    "UPDATE memory SET value=? WHERE category=? AND key=?",
                    (value, category, key)
                )
            else:
                cursor.execute(
                    "INSERT INTO memory (category, key, value) VALUES (?, ?, ?)",
                    (category, key, value)
                )
            print(f"Agent: Noted ✅ [{category}] {key} = {value}")
        conn.commit()
        continue

    # Otherwise, treat input as a question
    ask_memory(user_input)