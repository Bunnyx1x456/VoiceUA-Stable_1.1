import os
import re
import json
import webbrowser
import threading
from fractions import Fraction
from tkinter import messagebox
import customtkinter
from PIL import Image, ImageTk, ImageSequence
import ffmpeg
import whisper
from googletrans import Translator
from TTS.api import TTS

# Застосунок можна запускати з будь-якої папки
os.chdir(os.path.dirname(os.path.abspath(__file__)))


class Video:
    """Описує характеристики відео."""
    def __init__(self, file_path):
        self.file_path = file_path
        self.probe = ffmpeg.probe(file_path)
        self.file_size = os.path.getsize(file_path)
        self.duration = float(self.probe["format"]["duration"])
        # Першою у файлі може бути звукова доріжка, а не зображення
        stream = next((s for s in self.probe['streams'] if s['codec_type'] == 'video'), None)
        if stream is None:
            raise ValueError("У файлі немає відео.")
        self.fps = round(float(Fraction(stream['r_frame_rate'])), 2)
        self.resolution = (int(stream['width']), int(stream['height']))


def split_text(text, limit=4500):
    """Ділить текст на частини по реченнях: Google Translate приймає до 5000 символів за раз."""
    chunks = [""]
    for sentence in re.split(r'(?<=[.!?…。！？])\s*', ' '.join(text.split())):
        # Речення, довше за ліміт, доводиться різати
        for i in range(0, len(sentence), limit):
            piece = sentence[i:i + limit]
            if len(chunks[-1]) + len(piece) + 1 > limit:
                chunks.append("")
            chunks[-1] = f"{chunks[-1]} {piece}".strip()
    return [chunk for chunk in chunks if chunk]


def translate_chunk(text, target_language):
    """Перекладає частину тексту. Речення, які Google залишив без перекладу, перекладає окремо."""
    translator = Translator()
    result = translator.translate(text, dest=target_language)
    sentences = [part.text for part in result.parts]
    if result.src != target_language:
        sentences = [
            translator.translate(sentence, dest=target_language).text if sentence in text else sentence
            for sentence in sentences
        ]
    return ' '.join(sentences)


class App(customtkinter.CTk):
    """Головний клас застосунку."""

    def __init__(self):
        super().__init__()
        self.title("VoiceUA")
        self.iconbitmap("icons/logo.ico")
        self.geometry("820x700")
        self.resizable(False, False)

        self.load_settings()
        self.appearance = customtkinter.StringVar(value=self.settings['appearance'])
        self.language = customtkinter.StringVar(value=self.settings['language'])
        self.auto_play_videos_var = customtkinter.BooleanVar(value=self.settings['auto_play_videos'])
        self.delete_temp_files = customtkinter.BooleanVar(value=self.settings['delete_temp_files'])
        self.delete_output_audio = customtkinter.BooleanVar(value=self.settings['delete_output_audio'])
        self.change_appearance(self.appearance.get())

        self.video = None
        self.create_widgets()

    def create_widgets(self):
        """Створює всі віджети застосунку."""
        # Іконки
        self.settings_img = self.load_image("icons/settings.ico", size=(32, 32))
        self.ofd_button_img = self.load_image("icons/oFD_button.png", size=(68, 60))
        self.back_button_img = self.load_image("icons/back_button.png", size=(64, 64))
        self.save_button_img = self.load_image("icons/save_button.png", size=(52, 52))
        self.logotype = self.load_image("icons/logo.ico", size=(256, 256))
        self.progressbar_frames = [ImageTk.PhotoImage(frame) for frame in ImageSequence.Iterator(Image.open("icons/progressbar.gif"))]

        # Рамки
        self.info_frame = customtkinter.CTkFrame(
            self, width=700, height=515, corner_radius=30, fg_color="#212132"
        )
        self.info_frame.pack(padx=25, pady=(25, 0), fill="both", expand=True)

        self.action_frame = customtkinter.CTkFrame(
            self, width=700, height=110, corner_radius=30, fg_color="#212132"
        )
        self.action_frame.pack(padx=25, pady=(25, 25))

        # Текстова мітка для інформації про відео
        self.info_label = customtkinter.CTkLabel(
            self.info_frame,
            text="""1. Інформація про відео:
2. Оцифрування мовлення.
3. Переклад тексту.
4. Синтез мовлення.
5. Заміна мовлення.
6. Збереження, шлях:""",
            text_color="#E4E4E4",
            font=("Roboto", 22, "bold"),
            anchor="nw",
            justify="left",
            wraplength=640
        )
        self.info_label.pack(padx=(25, 25), pady=(25, 0))

        self.progressbar_label = customtkinter.CTkLabel(self.info_frame, text="", font=("Inter", 25, "bold", "italic"), text_color="#f89014", compound="left")
        self.progressbar_label.pack(padx=(25, 25), pady=(15, 25), side="bottom", fill="both", expand=True, anchor="s")
        self.current_frame = 0

        # Кнопки
        self.settings_button = customtkinter.CTkButton(
            self.action_frame,
            text="",
            fg_color="#D7D7D7",
            hover_color="#B4B4B4",
            width=0,
            height=80,
            corner_radius=30,
            image=self.settings_img,
            command=self.open_settings
        )
        self.settings_button.grid(row=0, column=0, padx=(25, 0), pady=16)

        self.open_file_dialog_button = customtkinter.CTkButton(
            self.action_frame,
            text="Оглянути ",
            text_color="#004D85",
            font=("Inter", 24, "bold", "italic"),
            fg_color="#FFCB65",
            hover_color="#CD8903",
            width=237,
            height=80,
            corner_radius=30,
            image=self.ofd_button_img,
            compound="right",
            command=self.open_file_dialog
        )
        self.open_file_dialog_button.grid(row=0, column=2, padx=(25, 0), pady=16)

        self.start_button = customtkinter.CTkButton(
            self.action_frame,
            text="Оберіть відео",
            text_color="#004D85",
            font=("Inter", 24, "bold", "italic"),
            fg_color="#75AC4A",
            hover_color="#53BB02",
            width=237,
            height=80,
            corner_radius=30,
            anchor="center",
            state="disabled",
            text_color_disabled="#004D85",
            command=self.handle_start
        )
        self.start_button.grid(row=0, column=3, padx=25, pady=16)
        

    def open_settings(self):
        """Відкриває вікно налаштувань."""
        self.withdraw()
        settings_window = customtkinter.CTkToplevel()
        settings_window.title("Налаштування")
        settings_window.iconbitmap("icons/logo.ico")
        settings_window.geometry("750x700")
        settings_window.resizable(False, False)

        setting_frame = customtkinter.CTkScrollableFrame(
            settings_window,
            width=700,
            height=450,
            corner_radius=30,
            fg_color="#212132",
        )
        setting_frame.pack(padx=25, pady=25, fill="both", expand=True)

        buttons_frame = customtkinter.CTkFrame(
            settings_window,
            width=700,
            height=110,
            corner_radius=30,
            fg_color="#212132",
        )
        buttons_frame.pack(padx=25, pady=(0, 25), side="bottom")

        settings_label = customtkinter.CTkLabel(
            setting_frame,
            text="Налаштування",
            text_color="#E4E4E4",
            font=("Inter", 26, "bold"),
        )
        settings_label.pack(padx=25, pady=(0, 10), anchor="w")

        self.appearance_label = customtkinter.CTkLabel(
            setting_frame,
            text="Тема:",
            text_color="#E4E4E4",
            font=("Inter", 20, "bold", "italic"),
        )
        self.appearance_label.pack(padx=25, pady=(10, 0), anchor="w")

        self.appearance_combobox = customtkinter.CTkComboBox(
            setting_frame,
            values=["Системна", "Ніч", "День"],
            variable=self.appearance,
            text_color="#E4E4E4",
            font=("Inter", 20, "bold", "italic"),
            fg_color="#212132",
            width=270,
            height=35,
            corner_radius=10,
            command=self.change_appearance,
        )
        self.appearance_combobox.pack(padx=25, pady=7, anchor="w")

        self.language_label = customtkinter.CTkLabel(
            setting_frame,
            text="Мова нового відео:",
            text_color="#E4E4E4",
            font=("Inter", 20, "bold", "italic"),
        )
        self.language_label.pack(padx=25, pady=(10, 0), anchor="w")

        self.language_combobox = customtkinter.CTkComboBox(
            setting_frame,
            values=["Українська", "English"],
            variable=self.language,
            text_color="#E4E4E4",
            font=("Inter", 20, "bold", "italic"),
            fg_color="#212132",
            width=270,
            height=35,
            corner_radius=10,
        )
        self.language_combobox.pack(padx=25, pady=7, anchor="w")

        self.auto_play_videos = customtkinter.CTkCheckBox(
            setting_frame,
            text="Показувати відео до та після",
            text_color="#E4E4E4",
            font=("Inter", 20, "bold", "italic"),
            variable=self.auto_play_videos_var,
        )
        self.auto_play_videos.pack(padx=25, pady=10, anchor="w")

        self.temp_checkbox = customtkinter.CTkCheckBox(
            setting_frame,
            text="Збереження тимчасових файлів",
            text_color="#E4E4E4",
            font=("Inter", 20, "bold", "italic"),
            variable=self.delete_temp_files,
        )
        self.temp_checkbox.pack(padx=25, pady=10, anchor="w")

        self.save_audio_checkbox = customtkinter.CTkCheckBox(
            setting_frame,
            text="Збереження нового аудіо",
            text_color="#E4E4E4",
            font=("Inter", 20, "bold", "italic"),
            variable=self.delete_output_audio,
        )
        self.save_audio_checkbox.pack(padx=25, pady=10, anchor="w")

        appinfo_label = customtkinter.CTkLabel(
            setting_frame,
            text="""  Інформація про додаток:
  Він створений щоб знищити 
  мовні бар'єри, в цілях освіти 
  та  саморозвитку.
  Dev & UI/UX: Стецюра Олександр
  ВСП "ВіФК НУХТ" група 4ОК2
  ♥♥♥vcnuft.vn.ua♥♥♥""",
            text_color="#E4E4E4",
            font=("Inter", 20, "bold"),
            image=self.logotype,
            anchor="nw",
            justify="left",
            compound="left",
            wraplength=370,
        )
        appinfo_label.pack(padx=10, pady=10, side="bottom")
        appinfo_label.bind("<Button-1>", lambda e: [webbrowser.open_new(url) for url in 
            ["http://www.vcnuft.vn.ua/", "https://github.com/Bunnyx1x456/VoiceUA-Stable_1.1"]])

        back_button = customtkinter.CTkButton(
            buttons_frame,
            text="Назад ",
            text_color="#004D85",
            font=("Inter", 24, "bold", "italic"),
            anchor="center",
            fg_color="#FFCB65",
            hover_color="#CD8903",
            height=80,
            width=237,
            corner_radius=30,
            image=self.back_button_img,
            command=lambda: [
                settings_window.destroy(),
                self.deiconify()
            ]
        )
        back_button.pack(side="left", padx=(50, 25), pady=10)

        save_button = customtkinter.CTkButton(
            buttons_frame,
            text="Зберегти",
            text_color="#004D85",
            font=("Inter", 24, "bold", "italic"),
            anchor="center",
            fg_color="#FFCB65",
            hover_color="#CD8903",
            height=80,
            width=237,
            corner_radius=30,
            image=self.save_button_img,
            command=lambda: [
                self.save_settings(),
                settings_window.destroy(),
                self.deiconify()
            ]
        )
        save_button.pack(side="right", padx=(25, 50), pady=10)

    def load_image(self, path, size):
        """Завантажує та повертає зображення."""
        return customtkinter.CTkImage(Image.open(path), size=size)

    def load_settings(self):
        """Завантажує налаштування з файлу settings.json."""
        try:
            with open('settings.json', 'r', encoding='utf-8') as f:
                self.settings = json.load(f)
        except FileNotFoundError:
            self.settings = {
                'appearance': "Системна",
                'language': "Українська",
                'auto_play_videos': False,
                'delete_temp_files': True,
                'delete_output_audio': True
            }

    def save_settings(self):
        """Зберігає налаштування у файл settings.json."""
        with open('settings.json', 'w', encoding='utf-8') as f:
            json.dump({
                "appearance": self.appearance.get(),
                "language": self.language.get(),
                "auto_play_videos": self.auto_play_videos.get(),
                "delete_temp_files": self.delete_temp_files.get(),
                "delete_output_audio": self.delete_output_audio.get()
            }, f)

    def change_appearance(self, new_appearance):
        """Змінює тему застосунку."""
        appearance_mode = {
            "Системна": "System",
            "Ніч": "Dark",
            "День": "Light"
        }.get(new_appearance, "System")
        customtkinter.set_appearance_mode(appearance_mode)
        self.appearance.set(new_appearance)

    def open_file_dialog(self):
        """Відкриває діалогове вікно вибору відео."""
        file_path = customtkinter.filedialog.askopenfilename(
            filetypes=[("Відеофайли", "*.mp4 *.avi *.mov")]
        )
        if file_path:
            try:
                self.video = Video(file_path)
            except Exception as e:
                messagebox.showerror("Помилка", f"Не вдалося відкрити відео:\n{e}")
                return
            self.show_video_info("Збереження, шлях:")
            self.start_button.configure(state="normal", text="Розпочати")

    def show_video_info(self, last_step):
        """Показує характеристики відео та етапи обробки."""
        width, height = self.video.resolution
        self.info_label.configure(
            text=f"""1. Інформація про відео:
Шлях: {self.video.file_path}
Розмір: {self.video.file_size} байт
Тривалість: {self.video.duration} сек
Частота кадрів: {self.video.fps} к/сек
Роздільна здатність: {width}×{height}

2. Оцифрування мовлення.
3. Переклад тексту.
4. Синтез мовлення.
5. Заміна мовлення.
6. {last_step}"""
        )

    def handle_start(self):
        """Запускає процес обробки відео в окремому потоці."""
        # Друге натискання запустило б ще одну обробку тих самих файлів
        self.start_button.configure(state="disabled")
        self.open_file_dialog_button.configure(state="disabled")
        threading.Thread(target=self.run_processing, daemon=True).start()

    def run_processing(self):
        """Обробляє відео та показує помилку, якщо щось пішло не так."""
        try:
            self.process_video()
        except Exception as e:
            print(f"Помилка обробки: {e}")
            self.progressbar_label.configure(text="  Помилка")
            messagebox.showerror("Помилка", f"Не вдалося обробити відео:\n{e}")
        finally:
            self.start_button.configure(state="normal")
            self.open_file_dialog_button.configure(state="normal")

    def process_video(self):
        """Обробляє відео послідовно."""
        total_steps = 52 # Кількість кадрів у GIF анімації
        self.update_progressbar(10, total_steps)
        self.recognize_speech()
        self.update_progressbar(18, total_steps)
        self.translate_text()
        self.update_progressbar(39, total_steps)
        self.synthesize_speech()
        self.update_progressbar(45, total_steps)
        self.save_video()
        self.update_progressbar(52, total_steps)
        self.cleanup_files()

    def update_progressbar(self, current_step, total_steps):
        """Оновлює прогрес бар."""
        progress_percent = int((current_step / total_steps) * 100)
        progress = int((current_step / total_steps) * len(self.progressbar_frames))
        self.current_frame = min(progress, len(self.progressbar_frames) - 1)
        self.progressbar_label.configure(text=f"  {progress_percent}%", image=self.progressbar_frames[self.current_frame])
        self.progressbar_label.update() 
        
    def recognize_speech(self):
        """Розпізнає мовлення у відео."""
        if self.auto_play_videos_var.get():
            webbrowser.open(self.video.file_path)
        model = whisper.load_model("small")
        result = model.transcribe(self.video.file_path)
        if not result["text"].strip():
            raise ValueError("У відео не знайдено мовлення.")
        with open("output.txt", "w", encoding="utf-8") as text_file:
            text_file.write(result["text"])

    def translate_text(self):
        """Перекладає розпізнаний текст."""
        language_options = {
            "Українська": 'uk',
            "English": 'en'
        }
        target_language = language_options.get(self.language.get(), 'uk')
        with open('output.txt', 'r', encoding='utf-8') as file:
            chunks = split_text(file.read())
        translated = []
        while len(translated) < len(chunks):
            try:
                translated.append(translate_chunk(chunks[len(translated)], target_language))
            except Exception as e:
                print(f"Помилка перекладу: {e}")
                if not messagebox.askretrycancel("Помилка", "Не вдалося перекласти текст.\nПеревірте з'єднання з інтернетом."):
                    raise
        with open('output.txt', 'w', encoding='utf-8') as file:
            file.write(' '.join(translated))

    def synthesize_speech(self):
        """Синтезує мовлення з перекладеного тексту."""
        tts_model_options = {
            "Українська": "tts_models/uk/mai/vits",
            "English": "tts_models/en/ljspeech/tacotron2-DDC"
        }
        tts_model = tts_model_options.get(self.language.get(), "tts_models/uk/mai/vits")
        with open('output.txt', 'r', encoding='utf-8') as file:
            text = file.read()
        tts = TTS(model_name=tts_model)
        tts.tts_to_file(text, file_path="output.wav")

    def save_video(self):
        """Зберігає нове відео з перекладеною озвучкою."""
        save_path = customtkinter.filedialog.asksaveasfilename(
            defaultextension=".mp4", filetypes=[("MP4 файли", "*.mp4")]
        )
        if save_path:
            input_video = ffmpeg.input(self.video.file_path)
            input_audio = ffmpeg.input("output.wav")
            ffmpeg.output(
                input_video['v'], input_audio, save_path,
                vcodec='copy', acodec='aac', strict='experimental'
            ).run(overwrite_output=True)
            self.show_video_info(f"Відео збережено успішно, шлях: {save_path}")
            if self.auto_play_videos_var.get():
                webbrowser.open(save_path)

    def cleanup_files(self):
        """Видаляє тимчасові файли."""
        if not self.delete_temp_files.get():
            try:
                os.remove("output.txt")
            except FileNotFoundError:
                pass
        if not self.delete_output_audio.get():
            try:
                os.remove("output.wav")
            except FileNotFoundError:
                pass


if __name__ == "__main__":
    app = App()
    app.mainloop()