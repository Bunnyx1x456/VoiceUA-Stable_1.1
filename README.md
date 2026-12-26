# VoiceUA 🇺🇦

![Логотип](icons/logo.ico)

Це десктопний застосунок для автоматичного перекладу та переозвучення відео українською та англійською мовами. Проект був розроблений як дипломна робота у ВСП "ВФК НУХТ".

## ✨ Основні можливості

* **Розпізнавання мовлення:** Використовує модель `Whisper` від OpenAI для транскрибування аудіодоріжки відео.
* **Машинний переклад:** Інтеграція з `Google Translate` для перекладу тексту.
* **Синтез мовлення:** Використовує бібліотеку `Coqui TTS` для генерації нової озвучки.
* **Зручний GUI:** Інтерфейс побудований за допомогою `CustomTkinter`.

## 🚀 Встановлення та запуск

Знадобляться:

* [Python 3.10](https://www.python.org/downloads/): бібліотека `Coqui TTS` не працює з Python 3.12 і новішими версіями.
* [FFmpeg](https://ffmpeg.org/download.html), доданий у `PATH`.
* Для Windows — [Microsoft C++ Build Tools](https://visualstudio.microsoft.com/visual-cpp-build-tools/), бо `Coqui TTS` збирається під час встановлення.

1. **Клонуйте репозиторій:**

   ```bash
   git clone https://github.com/Bunnyx1x456/VoiceUA-Stable_1.1.git
   cd VoiceUA-Stable_1.1
   ```

2. **Створіть та активуйте віртуальне оточення:**

   ```bash
   # Для Windows
   py -3.10 -m venv venv
   venv\Scripts\activate
   ```

3. **Встановіть залежності:**

   ```bash
   pip install -r requirements.txt
   ```

4. **Запустіть застосунок:**

   ```bash
   python main.py
   ```

   *Під час першої обробки відео застосунок завантажить моделі розпізнавання та синтезу мовлення (близько 600 МБ), тому потрібен інтернет.*

5. **Графічний інтерфейс системи:**

   ![Етап де система просить користувача завантажити в себе своє відео](VoiceUA_Python1.jpg)
   ![Фінальний етап перекладу і озвучки](VoiceUA_Python2.jpg)

## 🛠 Технологічний стек

* Python 3
* CustomTkinter - для GUI
* OpenAI Whisper - для Speech-to-Text
* Google Translate API - для перекладу
* Coqui TTS - для Text-to-Speech
* FFmpeg - для роботи з відео

## 🌱 Розвиток ідеї

Наступний крок — браузерне розширення [voice-over-translation](https://github.com/Bunnyx1x456/voice-over-translation), яке перекладає й озвучує відео прямо під час перегляду.

---

*Автор: Стецюра Олександр*
