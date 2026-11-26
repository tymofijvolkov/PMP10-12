import csv
import json
import sqlite3
from datetime import datetime
import tkinter as tk
from tkinter import messagebox


class DataManager:
    # Клас для роботи з питаннями (JSON), статистикою (SQLite) та експортом (CSV)
    def __init__(self, json_file="questions.json", db_file="quiz_stats.db"):
        self._json_file = json_file
        self._db_file = db_file
        self._init_db()

    def _init_db(self):
        # Створення таблиці результатів у базі даних SQLite
        with sqlite3.connect(self._db_file) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS results (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL,
                    topic TEXT NOT NULL,
                    score INTEGER NOT NULL,
                    total INTEGER NOT NULL,
                    percent REAL NOT NULL,
                    passed_at TEXT NOT NULL
                )
            """)

    def create_default_questions(self):
        # Створення початкового файлу питань, якщо його немає на диску
        default_data = [
            {"topic": "Основи Python", "q": "Який тип даних у Python є незмінним?", "options": ["list", "dict", "tuple", "set"], "ans": "tuple"},
            {"topic": "Основи Python", "q": "Яке ключове слово створює функцію?", "options": ["func", "def", "lambda", "class"], "ans": "def"},
            {"topic": "Основи Python", "q": "Що повертає функція len([1, 2, 3])?", "options": ["2", "3", "4", "Помилку"], "ans": "3"},
            {"topic": "Бібліотеки", "q": "Який модуль відповідає за графічний інтерфейс у Python?", "options": ["sqlite3", "json", "tkinter", "csv"], "ans": "tkinter"},
            {"topic": "Бібліотеки", "q": "Який модуль працює з локальною реляційною БД?", "options": ["sqlite3", "os", "math", "random"], "ans": "sqlite3"},
            {"topic": "Бібліотеки", "q": "Яка функція модуля json зчитує дані з файлу?", "options": ["json.read()", "json.load()", "json.dump()", "json.open()"], "ans": "json.load()"}
        ]
        with open(self._json_file, "w", encoding="utf-8") as f:
            json.dump(default_data, f, ensure_ascii=False, indent=4)

    def load_questions(self):
        # Зчитування та очищення даних із JSON-файлу
        with open(self._json_file, "r", encoding="utf-8") as f:
            raw_data = json.load(f)

        if not isinstance(raw_data, list):
            raise TypeError

        clean_data = []
        for item in raw_data:
            q_text = str(item.get("q", "")).strip()
            topic = str(item.get("topic", "Загальна")).strip()
            ans = str(item.get("ans", "")).strip()
            options = [str(opt).strip() for opt in item.get("options", []) if str(opt).strip()]

            if q_text and ans in options and len(options) >= 2:
                clean_data.append({
                    "topic": topic,
                    "q": q_text,
                    "options": options,
                    "ans": ans
                })
        return clean_data

    def save_result(self, username, topic, score, total):
        # Підрахунок відсотка та запис результату в SQLite
        percent = round((score / total) * 100, 2)
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        with sqlite3.connect(self._db_file) as conn:
            conn.execute(
                "INSERT INTO results (username, topic, score, total, percent, passed_at) VALUES (?, ?, ?, ?, ?, ?)",
                (username, topic, score, total, percent, now)
            )
        return percent

    def get_statistics(self):
        # Отримання зведеної статистики по темах із БД
        with sqlite3.connect(self._db_file) as conn:
            cur = conn.execute("""
                SELECT topic, COUNT(*), ROUND(AVG(percent), 2), MAX(percent)
                FROM results
                GROUP BY topic
            """)
            return cur.fetchall()

    def export_to_csv(self, csv_file="results.csv"):
        # Експорт результатів тестування у зовнішній CSV-файл
        with sqlite3.connect(self._db_file) as conn:
            rows = conn.execute(
                "SELECT username, topic, score, total, percent, passed_at FROM results"
            ).fetchall()

        with open(csv_file, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f, delimiter=";")
            writer.writerow(["Користувач", "Тема", "Бали", "Усього", "Відсоток", "Дата"])
            writer.writerows(rows)
        return len(rows)


class QuizApp:
    # Клас графічного інтерфейсу програми на tkinter
    def __init__(self, root):
        self.root = root
        self.root.title("Тестування знань")
        self.root.geometry("460x360")

        self.manager = DataManager()
        self.all_questions = self._safe_load_questions()
        self.test_questions = []
        self.index = 0
        self.score = 0
        self.username = ""
        self.current_topic = ""

        self.selected_answer = tk.StringVar(value="__none__")
        self.show_start_screen()

    def _safe_load_questions(self):
        # Обробка помилок при відсутності або пошкодженні файлу питань
        try:
            return self.manager.load_questions()
        except FileNotFoundError:
            self.manager.create_default_questions()
            messagebox.showinfo("Інформація", "Файл questions.json не знайдено. Створено базовий набір питань.")
            return self.manager.load_questions()
        except (json.JSONDecodeError, TypeError, AttributeError):
            messagebox.showerror("Помилка", "Файл questions.json пошкоджено або має некоректний формат.")
            return []

    def clear_window(self):
        # Очищення вікна перед відображенням нового екрана
        for widget in self.root.winfo_children():
            widget.destroy()

    def show_start_screen(self):
        # Головний екран із вибором параметрів тестування
        self.clear_window()
        tk.Label(self.root, text="Програма тестування знань", font=("Arial", 14, "bold")).pack(pady=12)

        tk.Label(self.root, text="Ім'я користувача:").pack()
        self.name_entry = tk.Entry(self.root, width=28)
        self.name_entry.pack(pady=4)

        topics = ["Усі теми"] + sorted(list({q["topic"] for q in self.all_questions}))
        self.topic_var = tk.StringVar(value=topics[0])
        tk.Label(self.root, text="Оберіть тему:").pack()
        tk.OptionMenu(self.root, self.topic_var, *topics).pack(pady=4)

        tk.Label(self.root, text="Кількість питань:").pack()
        self.count_entry = tk.Entry(self.root, width=10)
        self.count_entry.insert(0, str(len(self.all_questions)))
        self.count_entry.pack(pady=4)

        tk.Button(self.root, text="Почати тест", width=20, command=self.start_quiz).pack(pady=8)
        tk.Button(self.root, text="Переглянути статистику", width=20, command=self.show_stats).pack(pady=3)
        tk.Button(self.root, text="Експорт у CSV", width=20, command=self.export_csv).pack(pady=3)

    def start_quiz(self):
        # Перевірка введених даних та формування списку питань
        self.username = self.name_entry.get().strip()
        if not self.username:
            messagebox.showwarning("Помилка введення", "Введіть ім'я користувача.")
            return

        try:
            count = int(self.count_entry.get())
            if count <= 0:
                raise ValueError
        except ValueError:
            messagebox.showwarning("Помилка введення", "Кількість питань має бути цілим числом більше 0.")
            return

        self.current_topic = self.topic_var.get()
        if self.current_topic == "Усі теми":
            filtered = self.all_questions
        else:
            filtered = [q for q in self.all_questions if q["topic"] == self.current_topic]

        if not filtered:
            messagebox.showerror("Помилка", "Немає доступних питань для обраної теми.")
            return

        self.test_questions = filtered[:count]
        self.index = 0
        self.score = 0
        self.show_question_screen()

    def show_question_screen(self):
        # Екран із поточним питанням і варіантами відповіді
        self.clear_window()
        item = self.test_questions[self.index]
        self.selected_answer.set("__none__")

        progress_text = f"Питання {self.index + 1} із {len(self.test_questions)} | Тема: {item['topic']}"
        tk.Label(self.root, text=progress_text, fg="gray").pack(pady=8)
        tk.Label(self.root, text=item["q"], font=("Arial", 12), wraplength=420).pack(pady=10)

        for opt in item["options"]:
            tk.Radiobutton(self.root, text=opt, variable=self.selected_answer, value=opt).pack(anchor="w", padx=40, pady=2)

        tk.Button(self.root, text="Відповісти", width=16, command=self.next_question).pack(pady=18)

    def next_question(self):
        # Перевірка обраної відповіді та перехід далі
        answer = self.selected_answer.get()
        if answer == "__none__":
            messagebox.showwarning("Увага", "Оберіть варіант відповіді.")
            return

        if answer == self.test_questions[self.index]["ans"]:
            self.score += 1

        self.index += 1
        if self.index < len(self.test_questions):
            self.show_question_screen()
        else:
            self.finish_quiz()

    def finish_quiz(self):
        # Збереження результату та показ оцінки
        try:
            total = len(self.test_questions)
            percent = self.manager.save_result(self.username, self.current_topic, self.score, total)
            messagebox.showinfo(
                "Результат тесту",
                f"Користувач: {self.username}\nПравильних відповідей: {self.score} із {total} ({percent}%)"
            )
        except sqlite3.Error as err:
            messagebox.showerror("Помилка БД", f"Не вдалося зберегти результат: {err}")
        self.show_start_screen()

    def show_stats(self):
        # Показ зведеної статистики по темах із БД
        try:
            stats = self.manager.get_statistics()
            if not stats:
                messagebox.showinfo("Статистика", "Статистика поки що порожня.")
                return

            lines = [f"{topic}: спроб — {cnt}, середній — {avg}%, кращий — {best}%"
                     for topic, cnt, avg, best in stats]
            messagebox.showinfo("Статистика по темах", "\n".join(lines))
        except sqlite3.Error as err:
            messagebox.showerror("Помилка БД", f"Не вдалося отримати статистику: {err}")

    def export_csv(self):
        # Збереження всіх записів із БД у файл results.csv
        try:
            count = self.manager.export_to_csv("results.csv")
            if count == 0:
                messagebox.showinfo("Експорт", "Немає записів для експорту.")
            else:
                messagebox.showinfo("Експорт завершено", f"Збережено {count} записів у файл results.csv")
        except (sqlite3.Error, OSError) as err:
            messagebox.showerror("Помилка експорту", f"Не вдалося створити файл: {err}")


if __name__ == "__main__":
    root = tk.Tk()
    app = QuizApp(root)
    root.mainloop()
