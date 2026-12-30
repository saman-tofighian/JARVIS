import sys
import threading
import winsound
import time
import re
import customtkinter as ctk
import arabic_reshaper
from bidi.algorithm import get_display

from llm_engine import ask_llm
from tts_engine import speak_text
from stt_engine import listen_microphone
from system_controller import execute_app_command
from system_monitor import execute_monitor_command
from wake_word_engine import WakeWordDetector

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class JarvisUI(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("J.A.R.V.I.S - دستیار صوتی دوزبانه")
        self.geometry("680x750")
        self.minsize(520, 620)
        self.configure(fg_color="#0F111A")

        self.current_lang = "fa"
        self.is_busy = False

        self.wake_word_detector = WakeWordDetector(callback=self._on_wake_word)

        self.header_frame = ctk.CTkFrame(self, fg_color="#1A1D2E", corner_radius=12)
        self.header_frame.pack(fill="x", padx=16, pady=(16, 8))

        self.title_label = ctk.CTkLabel(
            self.header_frame,
            text="⚡ J.A.R.V.I.S",
            font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold"),
            text_color="#00D2FF",
        )
        self.title_label.pack(side="left", padx=16, pady=12)

        self.lang_switch = ctk.CTkSegmentedButton(
            self.header_frame,
            values=["فارسی", "English"],
            command=self.change_language,
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            selected_color="#007ACC",
            selected_hover_color="#005A9E",
        )
        self.lang_switch.set("فارسی")
        self.lang_switch.pack(side="right", padx=10, pady=12)

        self.status_label = ctk.CTkLabel(
            self.header_frame,
            text="در حال گوش دادن به 'Hey Jarvis'... 🔴",
            font=ctk.CTkFont(family="Segoe UI", size=13),
            text_color="#E02424",
        )
        self.status_label.pack(side="right", padx=10, pady=12)

        self.chat_box = ctk.CTkTextbox(
            self,
            wrap="word",
            font=ctk.CTkFont(family="Segoe UI", size=14),
            fg_color="#141724",
            text_color="#E0E6ED",
            corner_radius=12,
        )
        self.chat_box.pack(fill="both", expand=True, padx=16, pady=8)
        self.chat_box.configure(state="disabled")

        self.chat_box.tag_config("user_fa", foreground="#00D2FF", justify="right")
        self.chat_box.tag_config("bot_fa", foreground="#4ECCA3", justify="right")
        self.chat_box.tag_config("error_fa", foreground="#FFAA00", justify="right")

        self.chat_box.tag_config("user_en", foreground="#00D2FF", justify="left")
        self.chat_box.tag_config("bot_en", foreground="#4ECCA3", justify="left")
        self.chat_box.tag_config("error_en", foreground="#FFAA00", justify="left")

        self.append_message(
            "جارویس",
            "سیستم فعال شد. کافیست بگویید 'Hey Jarvis' تا آماده شنیدن دستور شما شوم.",
        )

        self.input_frame = ctk.CTkFrame(self, fg_color="#1A1D2E", corner_radius=12)
        self.input_frame.pack(fill="x", padx=16, pady=(8, 16))

        self.mic_btn = ctk.CTkButton(
            self.input_frame,
            text="🎙️",
            width=46,
            height=42,
            font=ctk.CTkFont(size=18),
            fg_color="#2A2F45",
            hover_color="#3D4463",
            corner_radius=8,
            command=self.manual_mic_click,
        )
        self.mic_btn.pack(side="left", padx=(10, 4), pady=10)

        self.user_entry = ctk.CTkEntry(
            self.input_frame,
            placeholder_text="دستور خود را بنویسید...",
            font=ctk.CTkFont(family="Segoe UI", size=13),
            fg_color="#0F111A",
            border_color="#2A2F45",
            corner_radius=8,
            height=42,
        )
        self.user_entry.pack(side="left", fill="x", expand=True, padx=6, pady=10)
        self.user_entry.bind("<Return>", lambda event: self.send_text_message())

        self.send_btn = ctk.CTkButton(
            self.input_frame,
            text="ارسال 🚀",
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            width=85,
            height=42,
            fg_color="#007ACC",
            hover_color="#005A9E",
            corner_radius=8,
            command=self.send_text_message,
        )
        self.send_btn.pack(side="right", padx=(4, 10), pady=10)

        self.after(1000, self._start_wake_word)

    def _fix_rtl(self, text: str) -> str:
        if not text:
            return text
        try:
            lines = text.split("\n")
            fixed_lines = []
            for line in lines:
                if re.search(r"[\u0600-\u06FF]", line):
                    reshaped = arabic_reshaper.reshape(line)
                    fixed_lines.append(
                        get_display(reshaped, base_dir="R", override=False)
                    )
                else:
                    fixed_lines.append(line)
            return "\n".join(fixed_lines)
        except Exception:
            return text

    def _start_wake_word(self):
        if not self.is_busy:
            self.wake_word_detector.start()
            self.set_status("در حال گوش دادن به 'Hey Jarvis'... 🔴", "#E02424")

    def _on_wake_word(self):
        if self.is_busy:
            return

        self.is_busy = True
        winsound.Beep(1200, 150)
        msg = (
            "بله مهران جان، آماده‌ام..."
            if self.current_lang == "fa"
            else "Yes Mehran, I'm ready..."
        )
        self.after(0, lambda: self.append_message("جارویس", msg))
        self.after(0, lambda: self.set_status("در حال ضبط صدای شما... 🎙️", "#00D2FF"))

        def _process_wake():
            self.wake_word_detector.stop()
            time.sleep(0.3)
            self._voice_worker()

        threading.Thread(target=_process_wake, daemon=True).start()

    def manual_mic_click(self):
        if self.is_busy:
            return
        self.is_busy = True
        self.set_status("در حال ضبط صدای شما... 🎙️", "#00D2FF")

        def _manual_action():
            self.wake_word_detector.stop()
            time.sleep(0.2)
            self._voice_worker()

        threading.Thread(target=_manual_action, daemon=True).start()

    def change_language(self, choice):
        if choice == "فارسی":
            self.current_lang = "fa"
            self.user_entry.configure(placeholder_text="دستور خود را بنویسید...")
        else:
            self.current_lang = "en"
            self.user_entry.configure(placeholder_text="Type your command here...")

        if not self.is_busy:
            self.wake_word_detector.start()
            status_msg = (
                "در حال گوش دادن به 'Hey Jarvis'... 🔴"
                if self.current_lang == "fa"
                else "Listening for 'Hey Jarvis'... 🔴"
            )
            self.set_status(status_msg, "#E02424")

    def append_message(self, sender: str, message: str):
        self.chat_box.configure(state="normal")

        lang_suffix = "_fa" if self.current_lang == "fa" else "_en"

        sender_fixed = self._fix_rtl(sender)
        message_fixed = self._fix_rtl(message)

        if sender in ["شما", "You"]:
            tag_name = f"user{lang_suffix}"
            self.chat_box.insert(
                "end", f"\n👤 {sender_fixed}:\n{message_fixed}\n", tag_name
            )
        elif sender in ["خطا", "Error"]:
            tag_name = f"error{lang_suffix}"
            self.chat_box.insert(
                "end", f"\n⚠️ {sender_fixed}:\n{message_fixed}\n", tag_name
            )
        else:
            tag_name = f"bot{lang_suffix}"
            self.chat_box.insert(
                "end", f"\n🤖 {sender_fixed}:\n{message_fixed}\n", tag_name
            )

        self.chat_box.see("end")
        self.chat_box.configure(state="disabled")

    def set_status(self, text: str, color: str = "#4ECCA3"):
        self.status_label.configure(text=self._fix_rtl(text), text_color=color)

    def send_text_message(self):
        user_text = self.user_entry.get().strip()
        if not user_text or self.is_busy:
            return
        self.user_entry.delete(0, "end")
        self.is_busy = True

        def _text_action():
            self.wake_word_detector.stop()
            self._dispatch_processing(user_text)

        threading.Thread(target=_text_action, daemon=True).start()

    def _voice_worker(self):
        try:
            self.after(
                0, lambda: self.mic_btn.configure(fg_color="#E02424", state="disabled")
            )
            self.after(0, lambda: self.send_btn.configure(state="disabled"))

            spoken_text = listen_microphone(lang=self.current_lang)

            if spoken_text:
                self._dispatch_processing(spoken_text)
            else:
                msg_err = (
                    "صدایی دریافت نشد ⚠️"
                    if self.current_lang == "fa"
                    else "No audio detected ⚠️"
                )
                self.after(0, lambda: self.set_status(msg_err, "#FFAA00"))
                self._finish_processing()
        except Exception as e:
            print(f"Voice Worker Error: {e}")
            self._finish_processing()

    def _dispatch_processing(self, text: str):
        sender = "شما" if self.current_lang == "fa" else "You"
        self.after(0, lambda: self.append_message(sender, text))

        msg_think = (
            "در حال تفکر... ⏳" if self.current_lang == "fa" else "Thinking... ⏳"
        )
        self.after(0, lambda: self.set_status(msg_think, "#FFAA00"))

        self.after(0, lambda: self.send_btn.configure(state="disabled"))
        self.after(0, lambda: self.mic_btn.configure(state="disabled"))

        threading.Thread(
            target=self._process_and_speak, args=(text,), daemon=True
        ).start()

    def _process_and_speak(self, prompt: str):
        try:
            monitor_reply = execute_monitor_command(prompt, lang=self.current_lang)
            if monitor_reply:
                reply = monitor_reply
            else:
                system_reply = execute_app_command(prompt, lang=self.current_lang)
                if system_reply:
                    reply = system_reply
                else:
                    reply = ask_llm(prompt, lang=self.current_lang)

            bot_name = "جارویس" if self.current_lang == "fa" else "Jarvis"
            self.after(0, lambda: self.append_message(bot_name, reply))

            msg_speak = (
                "در حال صحبت... 🔊" if self.current_lang == "fa" else "Speaking... 🔊"
            )
            self.after(0, lambda: self.set_status(msg_speak, "#9D4EDD"))

            speak_text(reply, lang=self.current_lang)

        except Exception as error:
            err_title = "خطا" if self.current_lang == "fa" else "Error"
            err_msg = (
                f"مشکل در پردازش: {error}"
                if self.current_lang == "fa"
                else f"Processing error: {error}"
            )
            self.after(0, lambda: self.append_message(err_title, err_msg))
        finally:
            self._finish_processing()

    def _finish_processing(self):
        self.is_busy = False
        self.after(0, lambda: self.send_btn.configure(state="normal"))
        self.after(
            0, lambda: self.mic_btn.configure(fg_color="#2A2F45", state="normal")
        )

        self.after(1500, self._start_wake_word)


if __name__ == "__main__":
    app = JarvisUI()
    app.mainloop()


# TEST SHODE
