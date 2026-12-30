import os
import subprocess
import webbrowser
import re
import glob

# نگاشت برنامه‌ها به دستورات اجرایی ویندوز
PROGRAMS_MAP = {
    (
        "notepad",
        "نوت پد",
        "نوتپد",
        "نت پد",
        "نتپد",
        "یادداشت",
        "ند پد",
        "نود پد",
        "نو پد",
        "note pad",
        "not pad",
    ): "notepad.exe",
    ("calc", "calculator", "ماشین حساب", "حساب", "ماشین حصاب"): "calc.exe",
    ("chrome", "کروم", "گوگل کروم", "کرومم", "گروم", "کرم"): "chrome",
    ("edge", "ایج", "مایکروسافت ایج", "ایچ"): "msedge",
    ("cmd", "ترمینال", "کامند پرامپت", "سی ام دی", "command prompt"): "cmd.exe",
    ("task manager", "تسک منیجر", "مدیریت وظایف", "taskmgr"): "taskmgr.exe",
    ("explorer", "فایل منیجر", "مای کامپیوتر", "پوشه", "file manager"): "explorer.exe",
    ("paint", "نقاشی", "پینت", "ms paint"): "mspaint.exe",
    ("word", "ورد", "مایکروسافت ورد"): "winword.exe",
    ("excel", "اکسل"): "excel.exe",
    ("camera", "دوربین", "کمرا"): "microsoft.windows.camera:",
    ("photos", "عکس ها", "عکس‌ها", "گالری", "عکس"): "ms-photos:",
}

# نگاشت وب‌سایت‌ها
WEBSITES_MAP = {
    ("google", "گوگل", "گوگلم"): "https://www.google.com",
    ("youtube", "یوتیوب", "یوتیوبم"): "https://www.youtube.com",
    ("github", "گیت هاب", "گیت‌هاب"): "https://www.github.com",
    ("digikala", "دیجی کالا", "دیجیکالا"): "https://www.digikala.com",
}


def normalize_text(text: str) -> str:
    """یکسان‌سازی حروف فارسی، حذف نیم‌فاصله‌ها و کاراکترهای اضافه"""
    if not text:
        return ""
    text = text.lower()
    text = text.replace("ي", "ی").replace("ك", "ک")
    text = text.replace("\u200c", " ").replace("\u200b", " ")
    text = re.sub(r"[^\w\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def find_start_menu_shortcut(app_name):
    """جستجوی فایل‌های میانبر (.lnk) در منوی استارت ویندوز"""
    app_name = app_name.lower().strip()
    if not app_name:
        return None

    # مسیرهای منوی استارت (همگانی و کاربر)
    search_paths = [
        os.path.expandvars(
            r"C:\ProgramData\Microsoft\Windows\Start Menu\Programs\**\*.lnk"
        ),
        os.path.expandvars(r"%APPDATA%\Microsoft\Windows\Start Menu\Programs\**\*.lnk"),
    ]

    for path in search_paths:
        for file in glob.glob(path, recursive=True):
            filename = os.path.basename(file).lower()
            # اگر اسم برنامه در اسم فایل میانبر بود (مثلا "docker desktop.lnk")
            if app_name in filename:
                return file
    return None


def execute_app_command(raw_text: str, lang: str = "fa") -> str:
    """
    بررسی می‌کند آیا دستور مربوط به باز کردن نرم‌افزار یا سایتی هست یا نه.
    """
    text = normalize_text(raw_text)
    is_english = lang == "en"

    trigger_words = [
        "باز کن",
        "بازکن",
        "باز کردن",
        "بازکردن",
        "اجرا کن",
        "اجراکن",
        "اجرا کردن",
        "open",
        "launch",
        "run",
        "برو به",
        "برو توی",
        "استارت",
    ]

    is_open_intent = any(trigger in text for trigger in trigger_words)

    # ۱. بررسی وب‌سایت‌ها
    for aliases, url in WEBSITES_MAP.items():
        for alias in aliases:
            clean_alias = normalize_text(alias)
            if clean_alias in text and (
                is_open_intent or f"برو به {clean_alias}" in text
            ):
                webbrowser.open(url)
                if is_english:
                    return f"Opening {alias.capitalize()} in your browser."
                return f"در حال باز کردن {alias.capitalize()} در مرورگر شما هستم."

    # ۲. بررسی برنامه‌های از پیش تعریف‌شده
    for aliases, target in PROGRAMS_MAP.items():
        for alias in aliases:
            clean_alias = normalize_text(alias)
            if clean_alias in text and is_open_intent:
                try:
                    os.startfile(target)
                except Exception:
                    subprocess.Popen(target, shell=True)

                if is_english:
                    return f"Successfully opened {alias.capitalize()}."
                return f"نرم‌افزار {alias.capitalize()} با موفقیت باز شد."

    # ۳. مکانیزم تشخیص هوشمند (برای برنامه‌های ناشناخته)
    if is_open_intent:
        filler_words = [
            "لطفا",
            "میتونی",
            "میشه",
            "برام",
            "را",
            "رو",
            "برنامه",
            "نرم افزار",
            "اپلیکیشن",
            "please",
            "can",
            "you",
            "the",
            "app",
            "application",
            "program",
        ] + trigger_words

        extracted_name = text
        for word in filler_words:
            extracted_name = extracted_name.replace(word, " ")

        extracted_name = re.sub(r"\s+", " ", extracted_name).strip()

        if extracted_name:
            # روش اول: جستجو در میانبرهای منوی استارت (مثل Docker Desktop یا Spotify)
            shortcut_path = find_start_menu_shortcut(extracted_name)
            if shortcut_path:
                try:
                    os.startfile(shortcut_path)
                    if is_english:
                        return f"Successfully opened {extracted_name}."
                    return f"نرم‌افزار {extracted_name} با موفقیت از منوی استارت باز شد."
                except Exception:
                    pass

            # روش دوم: اجرا با دستور start (برای برنامه‌های ثبت‌شده در رجیستری مثل Photoshop)
            try:
                subprocess.Popen(f'start "" "{extracted_name}"', shell=True)
                if is_english:
                    return f"Attempting to open {extracted_name}..."
                return f"در حال تلاش برای باز کردن {extracted_name}..."
            except Exception:
                pass

    return None
