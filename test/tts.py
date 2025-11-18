import glados

tts = glados.TTS()


def main():
    sample_text = \
    """Why are you here? Oh, that's adorable"""
    # Say the text
    tts.speak_text_aloud(sample_text)

if __name__ == '__main__':
    main()