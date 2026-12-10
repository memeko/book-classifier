"""Классификатор книги v2: открытый сокращённый набор УДК/ББК."""
import re
import tkinter as tk
from bisect import bisect_right
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from author_table import AUTHOR_BOUNDARIES
from classification_data import AUDIENCE_MODIFIERS, CLASSIFICATION, PURPOSE_MODIFIERS


def normalize_word(value):
    value = value.strip().lower().replace("ё", "е").replace("й", "и")
    return re.sub(r"[^а-яъь]", "", value)


AUTHOR_RANGES = {}
for boundary, code in AUTHOR_BOUNDARIES:
    word = normalize_word(boundary)
    if word:
        words, codes = AUTHOR_RANGES.setdefault(word[0], ([], []))
        words.append(word); codes.append(code)


def author_entry_word(title, authors):
    people = [part.strip() for part in authors.split(",") if part.strip()]
    if 1 <= len(people) <= 3:
        return people[0].split()[0].split("-", 1)[0], "по фамилии первого автора (1–3 автора)"
    words = re.findall(r"[А-ЯЁа-яё]+", title)
    return (words[0] if words else ""), "по первому слову заглавия (нет автора или 4+ автора)"


def author_mark(title, authors):
    source, rule = author_entry_word(title, authors)
    word = normalize_word(source)
    if not word or word[0] not in AUTHOR_RANGES:
        return "—", rule
    # Персональный знак Л. Н. Толстого закреплён правилами таблицы.
    if word == "толстои":
        return "Т53", f"{rule}; персональный знак Л. Н. Толстого"
    words, codes = AUTHOR_RANGES[word[0]]
    code = codes[max(0, bisect_right(words, word) - 1)]
    if code[0] in "ЗОЧ":
        code = code[0] + "-" + code[1:]
    return code, f"{rule}; определяющее слово: «{source}»"


def compose_indices(base_udc, base_bbk, purpose, audience):
    pu, pb = PURPOSE_MODIFIERS[purpose]
    au, ab = AUDIENCE_MODIFIERS[audience]
    return base_udc + au + pu, base_bbk + pb + ab


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Классификатор книги v2 — УДК, ББК, авторский знак")
        self.geometry("940x790"); self.minsize(820, 700)
        style = ttk.Style(self)
        if "vista" in style.theme_names(): style.theme_use("vista")
        style.configure("Title.TLabel", font=("Segoe UI", 18, "bold"), foreground="#17324d")
        style.configure("Hint.TLabel", foreground="#5b6873")
        style.configure("Accent.TButton", font=("Segoe UI", 10, "bold"))
        self.build_ui()

    @staticmethod
    def entry_row(parent, row, label):
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", padx=(0, 14), pady=5)
        item = ttk.Entry(parent); item.grid(row=row, column=1, sticky="ew", pady=5)
        parent.columnconfigure(1, weight=1); return item

    @staticmethod
    def combo_row(parent, row, label, values):
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", padx=(0, 14), pady=5)
        item = ttk.Combobox(parent, state="readonly", values=values)
        item.grid(row=row, column=1, sticky="ew", pady=5)
        parent.columnconfigure(1, weight=1); return item

    def build_ui(self):
        root = ttk.Frame(self, padding=22); root.pack(fill="both", expand=True)
        ttk.Label(root, text="Классификатор книги — версия 2", style="Title.TLabel").pack(anchor="w")
        ttk.Label(root, text="Открытый сокращённый набор с поэтапным уточнением тематики", style="Hint.TLabel").pack(anchor="w", pady=(2, 14))
        info = ttk.LabelFrame(root, text="1. Сведения об издании", padding=14); info.pack(fill="x")
        self.title_input = self.entry_row(info, 0, "Название книги")
        self.authors = self.entry_row(info, 1, "Авторы (каждый автор через запятую)")
        self.purpose = self.combo_row(info, 2, "Целевое назначение", list(PURPOSE_MODIFIERS))
        self.audience = self.combo_row(info, 3, "Читательское назначение", list(AUDIENCE_MODIFIERS))
        self.purpose.current(0); self.audience.current(0)
        topics = ttk.LabelFrame(root, text="2. Поэтапное уточнение тематики", padding=14); topics.pack(fill="x", pady=(12, 0))
        self.level1 = self.combo_row(topics, 0, "Раздел знаний", list(CLASSIFICATION))
        self.level2 = self.combo_row(topics, 1, "Направление", [])
        self.level3 = self.combo_row(topics, 2, "Точная тема", [])
        self.level1.bind("<<ComboboxSelected>>", self.update_level2)
        self.level2.bind("<<ComboboxSelected>>", self.update_level3)
        ttk.Label(topics, text="Выберите наиболее узкую тему. Назначение добавляет типовые деления.", style="Hint.TLabel").grid(row=3, column=0, columnspan=2, sticky="w", pady=(8, 0))
        buttons = ttk.Frame(root); buttons.pack(fill="x", pady=12)
        ttk.Button(buttons, text="Сформировать индексы", command=self.calculate, style="Accent.TButton").pack(side="left")
        ttk.Button(buttons, text="Очистить", command=self.clear).pack(side="left", padx=8)
        ttk.Button(buttons, text="Сохранить…", command=self.save).pack(side="right")
        ttk.Button(buttons, text="Копировать", command=self.copy).pack(side="right", padx=8)
        box = ttk.LabelFrame(root, text="3. Результат и путь классификации", padding=12); box.pack(fill="both", expand=True)
        self.result = tk.Text(box, wrap="word", font=("Segoe UI", 10), bg="white", relief="flat", padx=12, pady=12)
        self.result.pack(fill="both", expand=True); self.result.configure(state="disabled")
        ttk.Label(root, text="Предварительный результат по открытому сокращённому набору. Перед выпуском индексы проверяет специалист.", style="Hint.TLabel", wraplength=860).pack(anchor="w", pady=(10, 0))
        self.title_input.focus_set()

    def update_level2(self, _event=None):
        self.level2.configure(values=list(CLASSIFICATION.get(self.level1.get(), {})))
        self.level2.set(""); self.level3.configure(values=[]); self.level3.set("")

    def update_level3(self, _event=None):
        items = CLASSIFICATION.get(self.level1.get(), {}).get(self.level2.get(), {})
        self.level3.configure(values=list(items)); self.level3.set("")

    def calculate(self):
        title, authors = self.title_input.get().strip(), self.authors.get().strip()
        section, direction, subject = self.level1.get(), self.level2.get(), self.level3.get()
        if not title or not all((section, direction, subject)):
            messagebox.showwarning("Не хватает данных", "Введите название и выберите все три уровня тематики."); return
        base_udc, base_bbk = CLASSIFICATION[section][direction][subject]
        udk, bbk = compose_indices(base_udc, base_bbk, self.purpose.get(), self.audience.get())
        mark, rule = author_mark(title, authors)
        text = (f"НАЗВАНИЕ\n{title}\n\nАВТОРЫ\n{authors or 'не указаны'}\n\n"
                f"ПУТЬ ТЕМАТИКИ\n{section} → {direction} → {subject}\n\n"
                f"НАЗНАЧЕНИЕ\n{self.purpose.get()}; {self.audience.get()}\n\n"
                f"УДК\n{udk}\n\nББК\n{bbk}\n\nАВТОРСКИЙ ЗНАК\n{mark}\n{rule}\n\n"
                "СТАТУС\nПредварительная классификация по открытому сокращённому набору; требуется редакторская проверка.")
        self.set_result(text)

    def set_result(self, value):
        self.result.configure(state="normal"); self.result.delete("1.0", "end")
        self.result.insert("1.0", value); self.result.configure(state="disabled")

    def result_text(self): return self.result.get("1.0", "end-1c").strip()

    def clear(self):
        self.title_input.delete(0, "end"); self.authors.delete(0, "end")
        for item in (self.level1, self.level2, self.level3): item.set("")
        self.purpose.current(0); self.audience.current(0); self.set_result("")

    def copy(self):
        value = self.result_text()
        if not value: messagebox.showinfo("Нет результата", "Сначала сформируйте индексы."); return
        self.clipboard_clear(); self.clipboard_append(value); self.update()

    def save(self):
        value = self.result_text()
        if not value: messagebox.showinfo("Нет результата", "Сначала сформируйте индексы."); return
        name = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Текстовый файл", "*.txt")])
        if name: Path(name).write_text(value, encoding="utf-8-sig")


if __name__ == "__main__": App().mainloop()
