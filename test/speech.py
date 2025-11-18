import speech_recognition as sr


test_phrases = [
    "Play music",
    "Play Gulab by Mitraz on Youtube",
    "Change the brightness",
]


def listen():
    recognizer = sr.Recognizer()
    with sr.Microphone() as source:
        print("🎙️ Listening...")
        audio = recognizer.listen(source)
    try:
        query = recognizer.recognize_google(audio)
        return query
    except sr.UnknownValueError:
        print("❌ Didn't catch that.")
        return None


def main():
    score = 0
    for phrase in test_phrases:
        print(f"\nSAY: '{phrase}'")
        response = listen()
        print("🗣️ You said:", response, end=" ")
        if response and response.lower() == phrase.lower():
            print("✅ test passed")
            score += 1
        else:
            print("❌ test failed")

    print(f"\nFinal Score: {100*score/len(test_phrases):.2f}%")


if __name__ == '__main__':
    main()