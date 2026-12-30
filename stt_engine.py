import os
import speech_recognition as sr
from faster_whisper import WhisperModel

# دیکشنری برای کش کردن مدل‌ها (تا هر بار از نو لود نشوند)
_models = {}


def get_whisper_model(lang: str) -> WhisperModel:
    """انتخاب و لود مدل مناسب بر اساس زبان انتخاب شده"""
    global _models

    if lang == "fa":
        model_name = "SadeghK/whisper-large-v3-turbo-ct2"
    else:
        # برای انگلیسی از مدل کوچک استفاده می‌کنیم که بسیار سریع و دقیق است
        model_name = "small"

    if model_name not in _models:
        print(f"⏳ در حال بارگذاری مدل Whisper برای زبان {lang} ({model_name})...")
        _models[model_name] = WhisperModel(
            model_name, device="cpu", compute_type="int8"
        )
        print(f"✅ مدل {model_name} با موفقیت بارگذاری شد.")

    return _models[model_name]


def listen_microphone(lang: str = "fa") -> str:
    recognizer = sr.Recognizer()
    recognizer.pause_threshold = 1.5
    recognizer.non_speaking_duration = 0.8
    recognizer.dynamic_energy_threshold = True

    temp_file = "temp_stt.wav"

    try:
        with sr.Microphone() as source:
            print("\n🎙️ کالیبره کردن نویز...")
            recognizer.adjust_for_ambient_noise(source, duration=0.5)
            print(f"🟢 اکنون صحبت کنید (زبان: {lang})...")
            audio = recognizer.listen(source, timeout=8.0, phrase_time_limit=25.0)

        print("⚡ در حال پردازش صدا...")
        # دریافت مدل مناسب بر اساس زبان
        model = get_whisper_model(lang)

        with open(temp_file, "wb") as f:
            f.write(audio.get_wav_data())

        # تنظیمات بهینه
        segments, info = model.transcribe(
            temp_file,
            beam_size=5 if lang == "en" else 10,  # برای انگلیسی ۵ کافیست، برای فارسی ۱۰
            language=lang,
            vad_filter=True,
            without_timestamps=True,
        )

        text = "".join([segment.text for segment in segments]).strip()

        if text:
            print(f"🗣️ متن تشخیص داده شده: {text}")
            return text
        else:
            return ""

    except sr.WaitTimeoutError:
        print("⌛ کاربر صحبتی نکرد.")
        return ""
    except Exception as e:
        print(f"❌ خطای STT: {e}")
        return ""
    finally:
        if os.path.exists(temp_file):
            try:
                os.remove(temp_file)
            except:
                pass
