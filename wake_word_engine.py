import openwakeword
from openwakeword.model import Model
import pyaudio
import numpy as np
import threading
import time


class WakeWordDetector:
    def __init__(self, callback):
        self.callback = callback
        try:
            openwakeword.utils.download_models()
        except Exception as e:
            print(f"هشدار در دانلود مدل Wake Word: {e}")

        self.model = Model(wakeword_models=["hey_jarvis"])
        self.running = False
        self.audio = pyaudio.PyAudio()
        self.stream = None
        self.thread = None
        self.cooldown = 0
        self.consecutive_hits = 0  # شمارنده برای فریم‌های متوالی

    def start(self):
        if self.running:
            return
        self.running = True
        self.consecutive_hits = 0
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def stop(self):
        self.running = False
        if self.stream:
            try:
                self.stream.stop_stream()
                self.stream.close()
            except:
                pass
            self.stream = None

        if (
            self.thread
            and self.thread.is_alive()
            and threading.current_thread() != self.thread
        ):
            self.thread.join(timeout=1.0)
            self.thread = None

    def _run(self):
        try:
            self.stream = self.audio.open(
                format=pyaudio.paInt16,
                channels=1,
                rate=16000,
                input=True,
                frames_per_buffer=1280,
            )

            print("👂 در حال گوش دادن دقیق به 'Hey Jarvis'...")

            while self.running:
                try:
                    audio_data = self.stream.read(1280, exception_on_overflow=False)
                    audio_frame = np.frombuffer(audio_data, dtype=np.int16)

                    # ۱. فیلتر نویز: اگر صدا بسیار ضعیف است، پردازش نکن
                    if np.max(np.abs(audio_frame)) < 600:
                        self.consecutive_hits = 0
                        continue

                    prediction = self.model.predict(audio_frame)
                    max_score = max(prediction.values()) if prediction else 0

                    # چاپ امتیاز در ترمینال برای عیب‌یابی
                    if max_score > 0.3:
                        print(f"🔊 امتیاز شباهت به Hey Jarvis: {max_score:.2f}")

                    # ۲. شرط سخت‌گیرانه: امتیاز باید بالای 0.75 باشد
                    if max_score > 0.75:
                        self.consecutive_hits += 1
                    else:
                        self.consecutive_hits = 0

                    # ۳. فقط اگر ۳ فریم متوالی (حدود 240 میلی‌ثانیه) امتیاز بالا بود، فعال شود
                    if self.consecutive_hits >= 3:
                        if time.time() - self.cooldown > 5.0:  # زمان کول‌داون 5 ثانیه
                            print("✅ کلمه Hey Jarvis با موفقیت تشخیص داده شد!")
                            self.cooldown = time.time()
                            self.consecutive_hits = 0
                            self.callback()

                            # پاک کردن بافر میکروفون تا صداهای قدیمی دوباره پردازش نشوند
                            try:
                                self.stream.read(
                                    self.stream.get_read_available(),
                                    exception_on_overflow=False,
                                )
                            except:
                                pass
                except Exception:
                    time.sleep(0.1)
        except Exception as e:
            print(f"خطا در باز کردن میکروفون برای Wake Word: {e}")
