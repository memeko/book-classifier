"""Графическое присвоение ориентировочных УДК, ББК и авторского знака."""

from __future__ import annotations

import re
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk


TWO_LETTER = {
    "АА": "01", "АБ": "02", "АВ": "03", "АГ": "04", "АД": "05",
    "АЕ": "06", "АЖ": "07", "АЗ": "08", "АЙ": "09", "АК": "10",
    "АЛ": "11", "АМ": "12", "АН": "13", "Б": "14", "БА": "15",
    "БЕ": "16", "БИ": "17", "БЛ": "18", "БО": "19", "БР": "20",
    "БУ": "21", "БЬ": "22", "БЭ": "23", "БЮ": "24", "БЯ": "25",
    "БЁ": "26", "В": "27", "ВА": "28", "ВЕ": "29", "ВИ": "30",
    "ВЛ": "31", "ВО": "32", "ВР": "33", "ВЫ": "34", "ВЬ": "35",
    "ВЭ": "36", "ВЮ": "37", "ВЁ": "38",
}

ONE_LETTER = {
    "А": "01", "Б": "02", "В": "03", "Г": "04", "Д": "05",
    "Е": "06", "Ж": "07", "З": "08", "И": "09", "К": "10",
    "Л": "11", "М": "12", "Н": "13", "О": "14", "П": "15",
    "Р": "16", "С": "17", "Т": "18", "У": "19", "Ф": "20",
    "Х": "21", "Ц": "22", "Ч": "23", "Ш": "24", "Щ": "25",
    "Э": "26", "Ю": "27", "Я": "28",
}

TOPICS = [
    ("00", "1", "Общие вопросы науки и культуры"),
    ("01", "1", "Библиография. Каталоги. Указатели литературы"),
    ("02", "78.34", "Библиотековедение"),
    ("03", "92", "Справочные издания. Энциклопедии. Словари"),
    ("04", "32.97", "Информационные технологии. Компьютерные технологии"),
    ("05", "76.1", "Периодические издания"), ("1", "87", "Философия"),
    ("2", "86.2", "Религия"), ("31", "60.6", "Статистика"),
    ("32", "66", "Политика"), ("33", "65", "Экономика"),
    ("34", "67", "Право"), ("35", "67.4", "Государственное управление"),
    ("37", "74", "Образование"), ("39", "63.5", "Этнография"),
    ("51", "22.1", "Математика"), ("52", "22.6", "Астрономия"),
    ("53", "22.3", "Физика"), ("54", "24.1", "Химия"),
    ("55", "26.3", "Геология"), ("57", "28", "Биология"),
    ("58", "28.5", "Ботаника"), ("59", "28.6", "Зоология"),
    ("61", "51.1", "Медицина"), ("62", "3", "Инженерное дело. Техника"),
    ("63", "4", "Сельское хозяйство"), ("65", "65.29", "Управление. Менеджмент"),
    ("72", "85.11", "Архитектура"), ("75", "85.14", "Живопись"),
    ("82", "83.3", "Художественная литература"),
]


def author_mark(surname: str) -> str:
    """Вернуть цифровую часть авторского знака по данным исходной программы."""
    cleaned = re.sub(r"^[^А-ЯЁ]+", "", surname.strip().upper())
    if not cleaned:
        return "00"
    return TWO_LETTER.get(cleaned[:2], ONE_LETTER.get(cleaned[0], "00"))


def first_surname(authors: str) -> str:
    """Извлечь первую фамилию из строки вида «Фамилия И.О., ...»."""
    first_author = authors.split(",", 1)[0].strip()
    return first_author.split()[0] if first_author else ""


class BookClassifierApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Классификация книги — УДК, ББК, авторский знак")
        self.geometry("820x680")
        self.minsize(720, 620)
        self.configure(bg="#f3f5f8")
        self._build_style()
        self._build_ui()

    def _build_style(self) -> None:
        style = ttk.Style(self)
        if "vista" in style.theme_names():
            style.theme_use("vista")
        style.configure("Title.TLabel", font=("Segoe UI", 18, "bold"), foreground="#18324a")
        style.configure("Hint.TLabel", foreground="#5f6b76")
        style.configure("Result.TLabel", font=("Segoe UI", 12, "bold"), foreground="#0b5b40")
        style.configure("Accent.TButton", font=("Segoe UI", 10, "bold"))

    def _build_ui(self) -> None:
        root = ttk.Frame(self, padding=24)
        root.pack(fill="both", expand=True)
        ttk.Label(root, text="Классификация книги", style="Title.TLabel").pack(anchor="w")
        ttk.Label(root, text="Ориентировочное присвоение УДК, ББК и авторского знака", style="Hint.TLabel").pack(anchor="w", pady=(2, 18))

        form = ttk.LabelFrame(root, text="Сведения об издании", padding=16)
        form.pack(fill="x")
        self.entries: dict[str, ttk.Entry] = {}
        fields = [
            ("title", "Название книги"), ("authors", "Авторы (Фамилия И.О., через запятую)"),
            ("target", "Целевое назначение"), ("reader", "Читательское назначение"),
        ]
        for row, (key, label) in enumerate(fields):
            ttk.Label(form, text=label).grid(row=row, column=0, sticky="w", padx=(0, 14), pady=6)
            entry = ttk.Entry(form)
            entry.grid(row=row, column=1, sticky="ew", pady=6)
            self.entries[key] = entry
        form.columnconfigure(1, weight=1)

        ttk.Label(form, text="Тема книги").grid(row=4, column=0, sticky="w", padx=(0, 14), pady=6)
        self.topic = ttk.Combobox(form, state="readonly", values=[item[2] for item in TOPICS])
        self.topic.grid(row=4, column=1, sticky="ew", pady=6)

        buttons = ttk.Frame(root)
        buttons.pack(fill="x", pady=14)
        ttk.Button(buttons, text="Рассчитать", style="Accent.TButton", command=self.calculate).pack(side="left")
        ttk.Button(buttons, text="Очистить", command=self.clear).pack(side="left", padx=8)
        ttk.Button(buttons, text="Сохранить результат…", command=self.save_result).pack(side="right")
        ttk.Button(buttons, text="Копировать", command=self.copy_result).pack(side="right", padx=8)

        result_box = ttk.LabelFrame(root, text="Результат", padding=16)
        result_box.pack(fill="both", expand=True)
        self.result = tk.Text(result_box, height=12, wrap="word", font=("Segoe UI", 11), relief="flat", bg="#ffffff", padx=12, pady=12)
        self.result.pack(fill="both", expand=True)
        self.result.configure(state="disabled")
        ttk.Label(root, text="Важно: индексы укрупнённые. Финальное решение следует сверить с полными таблицами УДК и ББК.", style="Hint.TLabel", wraplength=760).pack(anchor="w", pady=(12, 0))
        self.entries["title"].focus_set()

    def calculate(self) -> None:
        title = self.entries["title"].get().strip()
        authors = self.entries["authors"].get().strip()
        topic_index = self.topic.current()
        if not title or not authors or topic_index < 0:
            messagebox.showwarning("Не хватает данных", "Заполните название, авторов и выберите тему книги.")
            return
        udk, bbk, label = TOPICS[topic_index]
        mark = author_mark(first_surname(authors))
        output = (
            f"Название: {title}\nАвторы: {authors}\n"
            f"Целевое назначение: {self.entries['target'].get().strip() or '—'}\n"
            f"Читательское назначение: {self.entries['reader'].get().strip() or '—'}\n\n"
            f"Тема: {label}\nУДК: {udk}\nББК: {bbk}\nАвторский знак (цифровая часть): {mark}"
        )
        self._set_result(output)

    def _set_result(self, text: str) -> None:
        self.result.configure(state="normal")
        self.result.delete("1.0", "end")
        self.result.insert("1.0", text)
        self.result.configure(state="disabled")

    def clear(self) -> None:
        for entry in self.entries.values():
            entry.delete(0, "end")
        self.topic.set("")
        self._set_result("")
        self.entries["title"].focus_set()

    def _result_text(self) -> str:
        return self.result.get("1.0", "end-1c").strip()

    def copy_result(self) -> None:
        text = self._result_text()
        if not text:
            messagebox.showinfo("Нет результата", "Сначала выполните расчёт.")
            return
        self.clipboard_clear()
        self.clipboard_append(text)
        self.update()

    def save_result(self) -> None:
        text = self._result_text()
        if not text:
            messagebox.showinfo("Нет результата", "Сначала выполните расчёт.")
            return
        filename = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Текстовый файл", "*.txt"), ("Все файлы", "*.*")])
        if filename:
            Path(filename).write_text(text, encoding="utf-8-sig")


def main() -> None:
    BookClassifierApp().mainloop()


if __name__ == "__main__":
    main()
