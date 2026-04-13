import re

def normalize_time(time_str):
    time_str = time_str.lower().replace(" ", "")
    hour = int(re.findall(r"\d+", time_str)[0])

    if "pm" in time_str and hour != 12:
        hour += 12
    if "am" in time_str and hour == 12:
        hour = 0

    return f"{hour:02d}:00"


def parse_input(sentence):
    sentence = sentence.lower()
    results = []

    # Wake up time (flexible)
    wake_match = re.search(r"wake up.*?(\d+\s?(am|pm))", sentence)
    if wake_match:
        time_val = normalize_time(wake_match.group(1))
        results.append(("routine", "wake_time", time_val))


    # Sleep time (flexible)
    sleep_match = re.search(r"sleep.*?(\d+\s?(am|pm))", sentence)
    if sleep_match:
        time_val = normalize_time(sleep_match.group(1))
        results.append(("routine", "sleep_time", time_val))

    # Profession
    prof_match = re.search(r"(i am|i'm|i work as|i am working as)\s+a[n]?\s+(.+)", sentence)
    if prof_match:
        results.append(("personal", "profession", prof_match.group(2)))

    # Name
    if "my name is" in sentence:
        name = sentence.replace("my name is", "").strip()
        results.append(("personal", "name", name))

    return results