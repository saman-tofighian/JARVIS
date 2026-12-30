import os
import asyncio
import edge_tts
import pygame

VOICE_FA = "fa-IR-DilaraNeural"
VOICE_EN = "en-US-JennyNeural"
OUTPUT_AUDIO_FILE = "response.mp3"


# تابع تولید صدا با زبان مشخص
async def _synthesize_speech(text: str, output_path: str, lang: str):
    if lang == "en":
        selected_voice = VOICE_EN
    else:
        selected_voice = VOICE_FA

    communicate = edge_tts.Communicate(text, selected_voice)
    await communicate.save(output_path)


# ارسال زبان به تابع
def speak(text: str, lang: str = "fa"):
    if not text.strip():
        return

    try:
        asyncio.run(_synthesize_speech(text, OUTPUT_AUDIO_FILE, lang))

        if not pygame.mixer.get_init():
            pygame.mixer.init()

        pygame.mixer.music.load(OUTPUT_AUDIO_FILE)
        pygame.mixer.music.play()

        while pygame.mixer.music.get_busy():
            pygame.time.Clock().tick(10)

        pygame.mixer.music.unload()

        if os.path.exists(OUTPUT_AUDIO_FILE):
            os.remove(OUTPUT_AUDIO_FILE)

    except Exception as e:
        print(f"[TTS Error] ❌ خطا در تولید یا پخش صدا: {e}")


speak_text = speak
