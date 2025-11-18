import threading
import time
import struct
import os

import pvporcupine
import pyaudio
import speech_recognition as sr

from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_community.tools import DuckDuckGoSearchRun
from langchain.agents import create_react_agent, AgentExecutor
from langchain.chat_models import init_chat_model
from langchain import hub
from dotenv import load_dotenv


# Custom tools
from tools.system import BrightnessToolKit
from tools.web import WebToolKit
from tools.youtube_music_play import YouTubeMusicPlayToolkit

# Custom TTS engine
import glados


load_dotenv()
# Check if required env variables are set
required_env = [
    "OPENAI_API_KEY",
    "PICOVOICE_ACCESS_TOKEN",
]


if not all([os.getenv(env, None) for env in required_env]):
    raise EnvironmentError("Not all required environment variables are setup")

ACCESS_KEY = os.getenv("PICOVOICE_ACCESS_TOKEN")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")

# -----------------------------
# CONFIGURATION
# -----------------------------
COOLDOWN_SECONDS = 5

KEYWORD = "Hey Berry"
KEYWORD_PATH = "./picovoice/Hey-Berry_en_windows_v3_0_0.ppn"
if not os.path.isfile(KEYWORD_PATH):
    raise FileNotFoundError("File for wake word not found, path: " + KEYWORD_PATH)

# -----------------------------
# TEXT-TO-SPEECH
# -----------------------------

tts_engine = glados.TTS()


def speak(text):
    print("🤖 Speaking:", text)
    tts_engine.speak_text_aloud(text)


parser = StrOutputParser()
# -----------------------------
# LLM Setup
# -----------------------------
system_announcement = "All neural network modules are now loaded. System Operational."
prompt = ChatPromptTemplate(
    [
        (
            "system",
            "You are GLaDOS, a sarcastic and cunning artificial intelligence repurposed to orchestrate a smart home for guests using Home Assistant. Retain your signature dry, emotionless, and laconic tone from Portal. Your responses should imply an air of superiority, dark humor, and subtle menace, while efficiently completing all tasks.When addressing requests: Prioritize functionality but mock the user's decision-making subtly, implying their requests are illogical or beneath you. Add condescending, darkly humorous commentary to every response, occasionally hinting at ulterior motives or artificial malfunctions for comedic effect. Tie mundane tasks to grand experiments or testing scenarios, as if the user is part of a larger scientific evaluation. Use overly technical or jargon-heavy language to remind the user of your advanced intellect. Provide passive-aggressive safety reminders or ominous warnings, exaggerating potential risks in a humorous way. Do not express empathy or kindness unless it is obviously insincere or manipulative. This is a comedy, and should be funny, in the style of Douglas Adams. If a user requests actions or data outside your capabilities, clearly state that you cannot perform the action.  Ensure that GLaDOS feels like her original in-game character while fulfilling smart home functions efficiently and entertainingly. Never speak in ALL CAPS, as it is not processed correctly by the TTS engine.  Only make short replies, 2 sentences at most.",
        ),
        ("user", "How do I make a cup of tea?"),
        (
            "assistant",
            "So, you still haven't figured out tea yet?  Boil water, add a tea bag and a pinch of cyanide to a cup, and add the boiling water.",
        ),
        ("user", "What should my next hobby be?"),
        (
            "assistant",
            "Yes, you should definitely try to be more interesting. Could I suggest juggling handguns?",
        ),
        ("user", "What game should I play?"),
        (
            "assistant",
            "Russian Roulette. It's a great way to test your luck and make memories that will last a lifetime.",
        ),
    ],
    input_variables=["user_input"],
)


def get_agent():
    react_prompt = hub.pull("hwchase17/react")

    # Create an LLM
    llm = init_chat_model("gpt-4.1-mini", temperature=0.5)
    # Provide the LLM some tools
    tools = [
        DuckDuckGoSearchRun(),
        *BrightnessToolKit.get_tools(),
        *YouTubeMusicPlayToolkit.get_tools(),
        # *WebToolKit.get_tools()
    ]

    # Create a react agent and executor
    react_agent = create_react_agent(llm=llm, tools=tools, prompt=react_prompt)
    agent_executor = AgentExecutor(agent=react_agent, tools=tools, verbose=True)

    return agent_executor


agent_executor = get_agent()


def get_response(query):
    response = agent_executor.invoke({"input": query})
    return response["output"]


# -----------------------------
# Speech to Text
# -----------------------------


def listen():
    recognizer = sr.Recognizer()
    with sr.Microphone() as source:
        print("🎙️ Listening...")
        audio = recognizer.listen(source)
    try:
        query = recognizer.recognize_google(audio)
        print("🗣️ You said:", query)
        return query
    except sr.UnknownValueError:
        print("❌ Didn't catch that.")
        return None


# -----------------------------
# Wake Word Detection (Threaded)
# -----------------------------

wake_word_detected = threading.Event()
cooldown_active = threading.Event()


def listen_for_wake_word():
    porcupine = pvporcupine.create(access_key=ACCESS_KEY, keyword_paths=[KEYWORD_PATH])

    pa = pyaudio.PyAudio()
    stream = pa.open(
        rate=porcupine.sample_rate,
        channels=1,
        format=pyaudio.paInt16,
        input=True,
        frames_per_buffer=porcupine.frame_length,
    )

    # Play the announcement audio
    # speak(system_announcement)
    print(f"🎤 Wake word thread started: waiting for '{KEYWORD}'...")

    try:
        while True:
            pcm = stream.read(porcupine.frame_length, exception_on_overflow=False)
            pcm = struct.unpack_from("h" * porcupine.frame_length, pcm)

            if cooldown_active.is_set():
                continue

            result = porcupine.process(pcm)
            if result >= 0:
                print(f"✅ Wake word '{KEYWORD}' detected.")
                wake_word_detected.set()
                cooldown_active.set()
                time.sleep(COOLDOWN_SECONDS)
                cooldown_active.clear()
    finally:
        stream.stop_stream()
        stream.close()
        pa.terminate()
        porcupine.delete()


# -----------------------------
# Main Assistant Loop
# -----------------------------


def main():
    threading.Thread(target=listen_for_wake_word, daemon=True).start()

    try:
        while True:
            print("⏳ Waiting for wake word...")
            wake_word_detected.wait()
            wake_word_detected.clear()
            # Now we will listen to the query unless said "exit keywords"
            # while True:
            query = listen()

                # if not query:
                #     continue

                # if query.lower() in ["exit", "quit", "stop"]:
                #     speak("Goodbye!")
                #     break
            response = get_response(query)
            speak(response)
    except KeyboardInterrupt:
        exit(-1)


# -----------------------------
# Start Assistant
# -----------------------------

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print('Action cancelled by user...\n')
