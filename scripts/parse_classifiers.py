"""Извлечение сокращённых деревьев УДК и ББК из предоставленных PDF."""
from __future__ import annotations

import json
import re
from pathlib import Path

import pdfplumber

ROOT = Path(__file__).resolve().parents[1]
UDC_PDF = Path.home() / "Downloads" / "UDC.pdf"
BBK_PDF = Path.home() / "Downloads" / "lbc-ru.pdf"

UDC_CODE = re.compile(r"^([0-9][0-9A-Za-zА-Яа-яЁё'’./:+()=\-]*)(?:\s+|$)(.*)$")
BBK_CODE = re.compile(r"^([0-9]+(?:\.[0-9]+)*(?:/[0-9]+)?(?:\([^)]{1,20}\))?)(?:\s+|$)(.*)$")
BBK_ROOTS = {
    "1": "Общенаучное и междисциплинарное знание",
    "2": "Естественные науки",
    "3": "Техника. Технические науки",
    "4": "Сельское и лесное хозяйство. Сельскохозяйственные и лесохозяйственные науки",
    "5": "Здравоохранение. Медицинские науки",
    "6/8": "Социальные (общественные) и гуманитарные науки",
    "7": "Культура. Наука. Просвещение",
    "9": "Литература универсального содержания",
}


def clean(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("", "").replace("→", "")).strip(" ;")


def extract(path: Path, pages: range, pattern: re.Pattern[str], kind: str) -> list[dict]:
    records: list[dict] = []
    with pdfplumber.open(path) as pdf:
        for page_number in pages:
            text = pdf.pages[page_number - 1].extract_text() or ""
            current: dict | None = None
            for raw in text.splitlines():
                line = clean(raw)
                match = pattern.match(line)
                if match and not line.isdigit():
                    code, label = match.groups()
                    if valid_code(code, label, kind):
                        current = {"code": code.replace("’", "'"), "label": clean(label), "page": page_number}
                        records.append(current)
                        continue
                if current and continuation(line):
                    current["label"] = clean(current["label"] + " " + line)
    # Сохраняем первое содержательное описание каждого индекса.
    unique: dict[str, dict] = {}
    for record in records:
        if len(record["label"]) >= 3 and record["code"] not in unique:
            unique[record["code"]] = record
    return list(unique.values())


def valid_code(code: str, label: str, kind: str) -> bool:
    if not label or len(code) > 40 or code.endswith("."):
        return False
    if kind == "udc":
        if code.startswith(("20", "19")) and len(code) == 4:  # годы в примерах
            return False
        return bool(re.match(r"^[0-9]{1,3}", code)) and not code.startswith("10.")
    return int(re.match(r"\d+", code).group()) <= 99


def continuation(line: str) -> bool:
    if not line or line.isdigit() or line.startswith(("Таблица ", "Например", "Подразделять", "Специальные определители")):
        return False
    return not re.match(r"^[0-9][0-9A-Za-zА-Яа-яЁё'’./:+()=\-]*\s+", line)


def base_key(code: str) -> str:
    return code.split(":", 1)[0].split("+", 1)[0].split("/", 1)[0]


def is_parent(parent: str, child: str) -> bool:
    range_match = re.fullmatch(r"(\d+)/(\d+)", parent)
    child_match = re.match(r"\d+", child)
    if range_match and child_match:
        start, end = map(int, range_match.groups())
        number = int(child_match.group())
        if len(range_match.group(1)) == 1 and number >= 10:
            number = int(str(number)[0])
        if start <= number <= end and child != parent:
            return True
    p, c = base_key(parent), base_key(child)
    if p == c or not c.startswith(p):
        return False
    if len(p) == 1:
        return c[0] == p
    return len(p) < len(c)


def build_tree(records: list[dict]) -> list[dict]:
    codes = {r["code"] for r in records}
    result = []
    for record in records:
        code = record["code"]
        parents = [candidate for candidate in codes if is_parent(candidate, code)]
        parent = max(parents, key=lambda value: len(base_key(value)), default=None)
        result.append({**record, "parent": parent})
    return result


def clean_bbk(records: list[dict]) -> list[dict]:
    # Одноразрядные числа внутри описаний в PDF являются локальными делениями,
    # а не самостоятельными корневыми классами. Оставляем только объявленные корни.
    cleaned = []
    for record in records:
        code = record["code"]
        if code.startswith("0"):
            continue
        if (len(code) == 1 or "/" in code and len(code) <= 3) and code not in BBK_ROOTS:
            continue
        if code in BBK_ROOTS:
            record = {**record, "label": BBK_ROOTS[code]}
        cleaned.append(record)
    return cleaned


def write(name: str, records: list[dict]) -> None:
    payload = {"source": name, "count": len(records), "items": records}
    for target in (ROOT / "data" / f"{name}.json", ROOT / "web" / "src" / f"{name}.json"):
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def main() -> None:
    udc_records = extract(UDC_PDF, range(59, 164), UDC_CODE, "udc")
    # В PDF заголовок класса 0 и его название находятся на разных строках,
    # поэтому добавляем пропущенный верхний уровень явно.
    if not any(record["code"] == "0" for record in udc_records):
        udc_records.append({"code": "0", "label": "ОБЩИЙ ОТДЕЛ", "page": 59})
    udc = build_tree(udc_records)
    bbk = build_tree(clean_bbk(extract(BBK_PDF, range(17, 25), BBK_CODE, "bbk")))
    write("udc", udc)
    write("bbk", bbk)
    print(f"УДК: {len(udc)} рубрик; ББК: {len(bbk)} рубрик")


if __name__ == "__main__":
    main()
