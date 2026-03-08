import datetime
import requests
import subprocess
import sys
import os
import re
import ollama
import num2words
import psutil
import sounddevice as sd
import numpy as np
from faster_whisper import WhisperModel

# ================= CONFIG =================
CITY = "Mumbai"
LLM_MODEL = "gpt-oss:120b-cloud"
WHISPER_MODEL_SIZE = "base"
SAMPLE_RATE = 16000

# ================= MUSIC CONFIG =================
MUSIC_FILE = r"C:\Users\Yash Purohit\Downloads\Fa9La (PenduJatt.Com.Se).mp3"

# ================= INIT WHISPER =================
whisper_model = WhisperModel(
    WHISPER_MODEL_SIZE,
    device="cpu",
    compute_type="int8"
)

# ================= SPEECH NORMALIZATION =================
def normalize_for_speech(text: str) -> str:
    text = re.sub(r'\$(\d+)', lambda m: f"{num2words.num2words(int(m.group(1)))} dollars", text)
    text = re.sub(r'₹(\d+)', lambda m: f"{num2words.num2words(int(m.group(1)))} rupees", text)
    text = re.sub(r'(\d+)%', lambda m: f"{num2words.num2words(int(m.group(1)))} percent", text)
    return text

# ================= WINDOWS TTS =================
def speak(text: str):
    if not text:
        return

    text = normalize_for_speech(text)
    print(f"\nJarvis: {text}")

    safe_text = text.replace('"', "'").replace("\n", " ").replace("\r", " ")

    ps_script = f"""
    Add-Type -AssemblyName System.Speech;
    $voice = New-Object System.Speech.Synthesis.SpeechSynthesizer;
    $voice.Rate = 0;
    $voice.Volume = 100;
    $voice.Speak("{safe_text}");
    """

    subprocess.run(
        ["powershell", "-NoProfile", "-Command", ps_script],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )

# ================= WEATHER =================
def get_weather():
    try:
        url = f"https://wttr.in/{CITY}?format=j1"
        data = requests.get(url, timeout=5).json()
        temp = data["current_condition"][0]["temp_C"]
        humidity = data["current_condition"][0]["humidity"]
        desc = data["current_condition"][0]["weatherDesc"][0]["value"]
        return temp, humidity, desc
    except:
        return None, None, None

# ================= SPEECH TO TEXT =================
def listen():
    print("\nListening...")

    duration = 4
    audio = sd.rec(
        int(duration * SAMPLE_RATE),
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype="float32"
    )
    sd.wait()

    audio = np.squeeze(audio)

    segments, _ = whisper_model.transcribe(
    audio,
    language="hi",
    vad_filter=True,
    beam_size=5
)



    text = " ".join(seg.text for seg in segments).strip().lower()
    if text:
        print("You:", text)
        return text

    return ""

# ================= LLM =================
def ask_llm(prompt: str) -> str:
    try:
        response = ollama.chat(
            model=LLM_MODEL,
            messages=[
                {"role": "system", "content": "You are Jarvis, a practical and intelligent assistant. Address the user as sir."},
                {"role": "user", "content": prompt}
            ]
        )
        return response["message"]["content"]
    except:
        return "Sorry sir, my AI brain is currently unavailable."

# ================= OS COMMANDS =================
def open_app(command):
    apps = {
        "chrome": "chrome",
        "browser": "chrome",
        "file explorer": "explorer",
        "explorer": "explorer",
        "notepad": "notepad",
        "vs code": "code",
        "vscode": "code",
        "minecraft": "TLauncher.exe"
    }

    for key in apps:
        if key in command:
            os.system(f"start {apps[key]}")
            return f"Opening {key}, sir."

    return "I don't recognize that application yet, sir."

def system_info():
    cpu = psutil.cpu_percent(interval=1)
    ram = psutil.virtual_memory().percent
    return f"CPU usage is {cpu} percent and RAM usage is {ram} percent."

def create_folder(command):
    name = command.replace("create folder", "").replace("folder", "").strip()
    if not name:
        return "Please tell me the folder name, sir."

    try:
        os.makedirs(name, exist_ok=True)
        return f"Folder {name} created, sir."
    except:
        return "I could not create the folder, sir."

def play_music(command: str):
    keywords = ["play", "play music", "play song"]

    if any(k in command for k in keywords):
        if not os.path.exists(MUSIC_FILE):
            return "Sir, the music file was not found on the system."

        try:
            os.startfile(MUSIC_FILE)
            return "Playing music, sir."
        except:
            return "Sorry sir, I could not play the music."

    return None

# ================= COMMAND ROUTER =================
def handle_os_command(command: str):
    music_response = play_music(command)
    if music_response:
        return music_response

    if command.startswith("open"):
        return open_app(command)

    if "system info" in command or "system status" in command:
        return system_info()

    if "create folder" in command:
        return create_folder(command)

    return None

# ================= MAIN =================
def main():
    speak("Jarvis online.")

    time_now = datetime.datetime.now().strftime("%I:%M %p")
    temp, humidity, desc = get_weather()

    if temp:
        speak(
            f"Hello sir. The time is {time_now}. "
            f"The weather is {desc}. "
            f"The temperature is {temp} degrees Celsius "
            f"and humidity is {humidity} percent."
        )
    else:
        speak(f"Hello sir. The time is {time_now}. Weather data unavailable.")

    while True:
        user_input = listen()

        if not user_input:
            continue

        if user_input in ["exit", "quit", "shutdown"]:
            speak("Shutting down. Goodbye sir.")
            sys.exit()

        os_response = handle_os_command(user_input)
        if os_response:
            speak(os_response)
        else:
            answer = ask_llm(user_input)
            speak(answer)

# ================= START =================
if __name__ == "__main__":
    main()
