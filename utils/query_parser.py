  

def parse_query(sentence):
    sentence = sentence.lower()

    # 🔥 Summary trigger (MUST be inside function)
    if any(phrase in sentence for phrase in [
        "what do you know about me",
        "tell me about me",
        "my details",
        "my info"
    ]):
        return ("summary", "all")


    # Wake time
    if any(phrase in sentence for phrase in [
        "wake up", "wake time", "when do i wake"
    ]):
        return ("routine", "wake_time")

    # Sleep time
    if any(phrase in sentence for phrase in [
        "sleep", "sleep time", "when do i sleep"
    ]):
        return ("routine", "sleep_time")

    # Profession
    if any(phrase in sentence for phrase in [
        "profession", "what do i do", "my job", "my work"
    ]):
        return ("personal", "profession")

    # Name
    if any(phrase in sentence for phrase in [
        "my name", "who am i"
    ]):
        return ("personal", "name")

    return (None, None)


