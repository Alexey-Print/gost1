# -*- coding: utf-8 -*-
"""
Проверка ГОСТ СССР — сфотографировал продукт, получил ответ.
Kivy: APK (buildozer) или Pydroid 3 на Android. Распознавание — через GigaChat API (Сбер).
"""
import os, re, json, uuid, threading, time, ssl, urllib.request, urllib.error

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.lang import Builder
from kivy.metrics import dp
from kivy.utils import platform, escape_markup
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout  # noqa: F401  нужен для KV
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.textinput import TextInput
from kivy.uix.filechooser import FileChooserListView

Window.softinput_mode = "resize"

# GigaChat: сначала самая умная модель, если её бесплатный лимит кончился — следующая
MODELS = ["GigaChat-2-Max", "GigaChat-2-Pro"]
OAUTH_URL = "https://ngw.devices.sberbank.ru:9443/api/v2/oauth"
API_BASE = "https://api.giga.chat/v1"
SCOPE = "GIGACHAT_API_PERS"  # физлица, бесплатный пакет
KEY_URL = "https://developers.sber.ru/docs/ru/gigachat/individuals-quickstart"
HERE = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------------------
# База эталонных рецептур (советские ГОСТ). Справочно, без претензии на полноту.
# ---------------------------------------------------------------------------
GOST_DB = [
    {"key": "сгущёнка", "name": "Молоко цельное сгущённое с сахаром",
     "gost": "ГОСТ 2903-78", "modern": "ГОСТ 31688-2012",
     "recipe": "молоко цельное, сахар",
     "bad": "растительные жиры, пальмовое масло, заменитель молочного жира, "
            "«молокосодержащий продукт», крахмал, ароматизаторы"},
    {"key": "масло сливочное", "name": "Масло сливочное (Крестьянское, Вологодское, Бутербродное)",
     "gost": "ГОСТ 37-91", "modern": "ГОСТ 32261-2013",
     "recipe": "сливки (для солёного — соль)",
     "bad": "растительные жиры, пальмовое масло, «спред», красители, ароматизаторы"},
    {"key": "докторская", "name": "Колбаса вареная «Докторская»",
     "gost": "ГОСТ 23670-79", "modern": "ГОСТ Р 52196-2011",
     "recipe": "говядина высшего сорта, свинина полужирная, яйца или меланж, "
               "молоко коровье сухое, соль, сахар, мускатный орех или кардамон, нитрит натрия",
     "bad": "соевый белок, крахмал, каррагинан, мясо птицы, механически обваленное мясо, "
            "глутамат натрия, ароматизаторы, кожа, клетчатка"},
    {"key": "молочные сосиски", "name": "Сосиски «Молочные»",
     "gost": "ГОСТ 23670-79", "modern": "ГОСТ Р 52196-2011",
     "recipe": "говядина, свинина, молоко коровье или сухое, яйца или меланж, "
               "соль, сахар, перец или мускатный орех, нитрит натрия",
     "bad": "соевый белок, крахмал, каррагинан, мясо птицы, механически обваленное мясо, "
            "глутамат натрия, ароматизаторы"},
    {"key": "тушёнка", "name": "Говядина тушёная (тушёнка)",
     "gost": "ГОСТ 5284-84", "modern": "ГОСТ 32125-2013",
     "recipe": "говядина, жир говяжий, лук репчатый, соль, перец чёрный, лавровый лист",
     "bad": "соевый белок, крахмал, мясо птицы, шкурка, ароматизаторы, загустители, "
            "глутамат натрия"},
    {"key": "шоколад", "name": "Шоколад",
     "gost": "ГОСТ 6534-89", "modern": "ГОСТ 31721-2012",
     "recipe": "какао тёртое, сахар, масло какао (допустимы ванилин, лецитин)",
     "bad": "эквивалент масла какао, растительные жиры, пальмовое масло, "
            "«кондитерская плитка», ароматизаторы, кроме ванилина"},
    {"key": "мармелад", "name": "Мармелад",
     "gost": "ГОСТ 6442-89", "modern": "ГОСТ 6442-2014",
     "recipe": "сахар, патока, фруктово-ягодное пюре и/или пектин, агар, кислота лимонная",
     "bad": "желатин, синтетические красители, ароматизаторы, глюкозно-фруктозный сироп"},
    {"key": "горошек", "name": "Горошек зелёный консервированный",
     "gost": "ГОСТ 15842-90", "modern": "ГОСТ 34112-2017",
     "recipe": "горошек зелёный, вода, соль, сахар",
     "bad": "красители, загустители, консерванты"},
    {"key": "сметана", "name": "Сметана",
     "gost": "ГОСТ 6859-72", "modern": "ГОСТ 31452-2012",
     "recipe": "сливки нормализованные, закваска",
     "bad": "растительные жиры, пальмовое масло, стабилизаторы, крахмал, "
            "«сметанный продукт», сухое молоко"},
    {"key": "пломбир", "name": "Мороженое пломбир",
     "gost": "ГОСТ 117-41 (затем отраслевые стандарты СССР)", "modern": "ГОСТ 31457-2012",
     "recipe": "молоко, сливки, масло сливочное, сахар, стабилизатор (агар или желатин), ванилин",
     "bad": "растительные жиры, пальмовое масло, заменитель молочного жира, "
            "«мороженое с растительным жиром», ароматизаторы"},
    {"key": "бородинский", "name": "Хлеб «Бородинский»",
     "gost": "ГОСТ 2077-84", "modern": "ГОСТ 2077-84 (действует)",
     "recipe": "мука ржаная обойная, мука пшеничная 2 сорта, солод ржаной, патока, "
               "сахар, кориандр, соль, дрожжи (закваска)",
     "bad": "красители (колер), ароматизаторы, улучшители, консерванты"},
    {"key": "чай", "name": "Чай чёрный байховый",
     "gost": "ГОСТ 1938-90", "modern": "ГОСТ 32573-2013",
     "recipe": "чайный лист",
     "bad": "ароматизаторы, добавки"},
    {"key": "томатная паста", "name": "Томатная паста",
     "gost": "ГОСТ 3343-89", "modern": "ГОСТ 3343-2017",
     "recipe": "томаты (иногда соль)",
     "bad": "крахмал, загустители, красители, сахар, консерванты"},
    # --- без номера ГОСТ в базе: номер подскажет модель, рецептура классическая ---
    {"key": "молоко", "name": "Молоко питьевое пастеризованное",
     "gost": "ГОСТ 13277-79", "modern": "ГОСТ 31450-2013",
     "recipe": "молоко коровье нормализованное",
     "bad": "сухое (восстановленное) молоко, растительные жиры, стабилизаторы, консерванты"},
    {"key": "кефир", "name": "Кефир",
     "gost": "", "modern": "ГОСТ 31454-2012",
     "recipe": "молоко нормализованное, закваска на кефирных грибках",
     "bad": "сухое молоко, растительные жиры, стабилизаторы, крахмал, «кефирный продукт»"},
    {"key": "ряженка", "name": "Ряженка",
     "gost": "", "modern": "ГОСТ 31455-2012",
     "recipe": "молоко топлёное (можно со сливками), закваска (термофильный стрептококк)",
     "bad": "растительные жиры, крахмал, стабилизаторы, красители, ароматизаторы"},
    {"key": "творог", "name": "Творог",
     "gost": "", "modern": "ГОСТ 31453-2013",
     "recipe": "молоко нормализованное или обезжиренное, закваска, сычужный фермент "
               "(хлористый кальций)",
     "bad": "растительные жиры, сухое молоко, крахмал, стабилизаторы, консерванты, "
            "«творожный продукт»"},
    {"key": "сыр", "name": "Сыр твёрдый (Российский, Голландский, Пошехонский)",
     "gost": "", "modern": "ГОСТ 32260-2013",
     "recipe": "молоко коровье, закваска, сычужный фермент, соль, хлористый кальций",
     "bad": "растительные жиры, пальмовое масло, «сырный продукт», крахмал, ароматизаторы"},
    {"key": "любительская", "name": "Колбаса вареная «Любительская»",
     "gost": "ГОСТ 23670-79", "modern": "ГОСТ Р 52196-2011",
     "recipe": "говядина, свинина полужирная, шпик, соль, сахар, перец, мускатный орех, "
               "нитрит натрия",
     "bad": "соевый белок, крахмал, каррагинан, мясо птицы, механически обваленное мясо, "
            "глутамат натрия, ароматизаторы"},
    {"key": "молочная колбаса", "name": "Колбаса вареная «Молочная»",
     "gost": "ГОСТ 23670-79", "modern": "ГОСТ Р 52196-2011",
     "recipe": "говядина, свинина, молоко коровье или сухое, яйца или меланж, соль, сахар, "
               "мускатный орех, нитрит натрия",
     "bad": "соевый белок, крахмал, каррагинан, мясо птицы, механически обваленное мясо, "
            "глутамат натрия, ароматизаторы"},
    {"key": "сервелат", "name": "Сервелат (варёно-копчёная колбаса)",
     "gost": "ГОСТ 16351-86", "modern": "ГОСТ 33708-2015",
     "recipe": "говядина, свинина полужирная, шпик, соль, сахар, перец, мускатный орех, "
               "нитрит натрия",
     "bad": "соевый белок, крахмал, каррагинан, мясо птицы, жидкий дым, глутамат натрия, "
            "ароматизаторы"},
    {"key": "свинина тушёная", "name": "Свинина тушёная",
     "gost": "ГОСТ 697-84", "modern": "ГОСТ 32125-2013",
     "recipe": "свинина, жир свиной, лук репчатый, соль, перец чёрный, лавровый лист",
     "bad": "соевый белок, крахмал, мясо птицы, шкурка, ароматизаторы, загустители, "
            "глутамат натрия"},
    {"key": "шпроты", "name": "Шпроты в масле",
     "gost": "", "modern": "ГОСТ 7457-2015",
     "recipe": "шпроты (килька) горячего копчения, масло растительное",
     "bad": "жидкий дым, ароматизаторы, красители, усилители вкуса"},
    {"key": "килька в томате", "name": "Килька в томатном соусе",
     "gost": "", "modern": "",
     "recipe": "килька, томатное пюре, масло растительное, сахар, соль, специи",
     "bad": "крахмал, загустители, ароматизаторы, усилители вкуса"},
    {"key": "сайра", "name": "Сайра натуральная",
     "gost": "", "modern": "",
     "recipe": "сайра, соль (перец, лавровый лист)",
     "bad": "масло, загустители, ароматизаторы, усилители вкуса"},
    {"key": "кабачковая икра", "name": "Икра кабачковая",
     "gost": "", "modern": "ГОСТ 2654-2017",
     "recipe": "кабачки, томатная паста, морковь, лук, масло растительное, соль, сахар, "
               "перец, зелень",
     "bad": "крахмал, загустители, консерванты, усилители вкуса, ароматизаторы"},
    {"key": "майонез", "name": "Майонез «Провансаль»",
     "gost": "", "modern": "ГОСТ 31761-2012",
     "recipe": "масло подсолнечное, яичный порошок, молоко сухое, горчичный порошок, "
               "сахар, соль, уксус, сода",
     "bad": "крахмал, загустители, консерванты (сорбат, бензоат), ароматизаторы, "
            "«майонезный соус»"},
    {"key": "подсолнечное масло", "name": "Масло подсолнечное",
     "gost": "ГОСТ 1129-73", "modern": "ГОСТ 1129-2013",
     "recipe": "масло подсолнечное",
     "bad": "смесь масел, ароматизаторы"},
    {"key": "какао", "name": "Какао-порошок",
     "gost": "ГОСТ 108-76", "modern": "ГОСТ 108-2014",
     "recipe": "какао-порошок (из какао тёртого)",
     "bad": "сахар, сухое молоко, ароматизаторы, «какао-напиток»"},
    {"key": "мёд", "name": "Мёд натуральный",
     "gost": "ГОСТ 19792-87", "modern": "ГОСТ 19792-2017",
     "recipe": "мёд натуральный пчелиный",
     "bad": "сахарный или инвертный сироп, крахмал, ароматизаторы"},
    {"key": "зефир", "name": "Зефир",
     "gost": "", "modern": "ГОСТ 6441-2014",
     "recipe": "сахар, пюре яблочное, белок яичный, агар или пектин, патока",
     "bad": "желатин, синтетические красители, ароматизаторы, глюкозно-фруктозный сироп"},
    {"key": "халва", "name": "Халва подсолнечная",
     "gost": "", "modern": "ГОСТ 6502-2014",
     "recipe": "ядро подсолнечника, сахар, патока, корень солодки или мыльный корень",
     "bad": "растительные жиры, пальмовое масло, ароматизаторы"},
    {"key": "батон", "name": "Батон нарезной",
     "gost": "ГОСТ 27844-88", "modern": "",
     "recipe": "мука пшеничная высшего сорта, дрожжи, соль, сахар, маргарин или масло, вода",
     "bad": "улучшители, консерванты, усилители, ароматизаторы"},
    {"key": "лимонад", "name": "Лимонад («Буратино», «Дюшес», «Тархун»)",
     "gost": "", "modern": "",
     "recipe": "вода, сахар, лимонная кислота, натуральные настои и эссенции",
     "bad": "сахарозаменители (аспартам, ацесульфам), консерванты (бензоат), "
            "синтетические красители"},
]


def db_text():
    rows = []
    for e in GOST_DB:
        rows.append("- [%s] %s — %s. Состав: %s. Не допускалось: %s."
                    % (e["key"], e["name"], e["gost"] or "советский стандарт (номер вспомни сам)",
                       e["recipe"], e["bad"]))
    return "\n".join(rows)


SYSTEM = (
    "Ты эксперт по пищевым стандартам СССР и помогаешь обычному покупателю в магазине. "
    "Тебе присылают фото продукта — чаще всего просто лицевую сторону упаковки "
    "(бренд, название), иногда этикетку с составом.\n"
    "1) Определи по фото бренд, название, вид продукта, жирность/вес, если видно.\n"
    "2) Если стандарт (ГОСТ/ТУ/СТО) или состав на фото не видны — возьми их из найденных "
    "в базе Open Food Facts данных (их пришлют вместе с фото), выбрав запись именно этого "
    "бренда и вида продукта. Если подходящей записи нет — вспомни, что знаешь об этом "
    "бренде, но не выдумывай.\n"
    "3) Сравни состав с классической советской рецептурой. Сначала ищи продукт в базе ниже; "
    "если его нет — опирайся на свои знания о советских ГОСТ и напиши в комментарии «по памяти».\n"
    "В deviations перечисли всё, чего не было в советской рецептуре "
    "(растительные/пальмовые жиры, соя, крахмал, Е-добавки, ароматизаторы и т.п.). "
    "В standard_text впиши стандарт точно как на упаковке (или как обычно у этого бренда). "
    "В source напиши, откуда данные: «с фото», «Open Food Facts» или «по знаниям о бренде». "
    "Не выдумывай: "
    "если не знаешь — оставь пусто и recipe_match «неизвестно». "
    "Комментарий — 1–3 простых предложения для обычного покупателя, по-русски.\n\n"
    "Ответ дай ТОЛЬКО одним JSON-объектом без пояснений, с полями: "
    + json.dumps({
        "photo_readable": "true/false — понятно ли, что за продукт",
        "product_name": "бренд и название",
        "db_key": "ключ из базы в [скобках] или пусто",
        "standard_text": "ГОСТ/ТУ/СТО как напечатано",
        "ingredients": ["состав по пунктам"],
        "deviations": ["чего не было в СССР"],
        "recipe_match": "полное | частичное | нет | неизвестно",
        "soviet_gost": "советский ГОСТ на такой продукт",
        "source": "с фото / Open Food Facts / по знаниям о бренде",
        "comment": "вывод для покупателя",
    }, ensure_ascii=False) +
    "\n\nБаза советских рецептур:\n" + db_text()
)


# ---------------------------------------------------------------------------
# Логика: что за стандарт напечатан и итоговый вердикт (считается в приложении)
# ---------------------------------------------------------------------------
GOST_RE = re.compile(r"ГОСТ\s*(Р\s*)?(?:ИСО\s*)?([\d.]+)\s*[-–—]\s*(\d{2,4})", re.I)


def classify_standard(text):
    """Вернуть (вид, пояснение). вид: soviet / modern_gost / gost_r / tu / none."""
    t = (text or "").upper().replace("Ё", "Е")
    m = GOST_RE.search(t)
    if m:
        is_r = bool(m.group(1))
        y = m.group(3)
        year = int(y) if len(y) == 4 else 1900 + int(y)
        num = "ГОСТ %s%s-%s" % ("Р " if is_r else "", m.group(2), y)
        if is_r:
            return "gost_r", "%s — российский ГОСТ (после 1992 г.), не советский." % num
        if year <= 1991:
            return "soviet", "%s — советский ГОСТ (%d г.)." % (num, year)
        return "modern_gost", "%s — современный ГОСТ (%d г.), не советский." % (num, year)
    if re.search(r"\bТУ\b|ТУ\s*\d", t):
        return "tu", "Сделано по ТУ (техническим условиям завода) — это не ГОСТ."
    if re.search(r"\bСТО\b", t):
        return "tu", "Сделано по СТО (стандарту предприятия) — это не ГОСТ."
    if "ГОСТ" in t:
        return "modern_gost", "Упомянут ГОСТ, но номер не разобрать."
    return "none", "Номер стандарта не найден."


def normalize(res):
    """Привести ответ модели к ожидаемому виду (модель иногда отвечает вольно)."""
    if not isinstance(res, dict):
        res = {}
    out = {}
    for k in ("product_name", "db_key", "standard_text", "soviet_gost", "source", "comment"):
        v = res.get(k)
        out[k] = v.strip() if isinstance(v, str) else ("" if v is None else str(v))
    out["db_key"] = out["db_key"].strip("[]«»\"' ").lower().replace("ё", "е")
    pr = res.get("photo_readable", True)
    out["photo_readable"] = pr if isinstance(pr, bool) else str(pr).strip().lower() in (
        "true", "да", "1", "yes")
    for k in ("ingredients", "deviations"):
        v = res.get(k)
        if isinstance(v, str):
            v = [x.strip() for x in v.split(",") if x.strip()]
        elif not isinstance(v, list):
            v = []
        out[k] = [str(x).strip() for x in v if str(x).strip()]
    m = str(res.get("recipe_match", "")).strip().lower()
    for opt in ("частичное", "полное", "неизвестно", "нет"):
        if opt in m:
            m = opt
            break
    else:
        m = "неизвестно"
    out["recipe_match"] = m
    return out


def find_db(key):
    key = (key or "").lower().replace("ё", "е")
    for e in GOST_DB:
        if key and e["key"].replace("ё", "е") == key:
            return e
    return None


def verdict(res):
    """Вернуть (заголовок, цвет rgba)."""
    kind, _ = classify_standard(res.get("standard_text", ""))
    match = res.get("recipe_match", "неизвестно")
    bad = res.get("deviations") or []
    GREEN, YELLOW, RED, GREY = (0.2, 0.65, 0.3, 1), (0.85, 0.6, 0.1, 1), (0.8, 0.2, 0.2, 1), (0.45, 0.45, 0.5, 1)
    if not res.get("photo_readable", True) and match == "неизвестно":
        return "НЕ ВИДНО ЭТИКЕТКУ", GREY
    if kind == "soviet" and match == "полное" and not bad:
        return "КАК В СССР", GREEN
    if match == "полное" and not bad:
        return "СОСТАВ КАК В СССР", GREEN
    if match == "нет" or len(bad) >= 2:
        return "НЕ ПО ГОСТ СССР", RED
    if match == "неизвестно":
        return "НЕ ХВАТАЕТ ДАННЫХ", GREY
    return "ЧАСТИЧНО КАК В СССР", YELLOW


def details_text(res):
    E = lambda s: escape_markup(str(s))
    kind, std_note = classify_standard(res.get("standard_text", ""))
    out = []
    if res.get("product_name"):
        out.append("[b]Продукт:[/b] " + E(res["product_name"]))
    out.append("[b]Стандарт:[/b] " + E(res.get("standard_text") or "не найден"))
    out.append(E(std_note))
    e = find_db(res.get("db_key"))
    if e:
        sg = e["gost"] or res.get("soviet_gost") or ""
        out.append("[b]Как было в СССР%s:[/b] %s"
                   % ((" (%s)" % E(sg)) if sg else "", E(e["recipe"])))
    elif res.get("soviet_gost"):
        out.append("[b]Советский стандарт на такой продукт:[/b] " + E(res["soviet_gost"]))
    if res.get("ingredients"):
        out.append("[b]Состав сейчас:[/b] " + E(", ".join(res["ingredients"])))
    bad = res.get("deviations") or []
    if bad:
        out.append("[b][color=ff6666]Не как в СССР:[/color][/b] " + E(", ".join(bad)))
    if res.get("source"):
        out.append("[b]Откуда данные:[/b] " + E(res["source"]))
    if res.get("comment"):
        out.append("")
        out.append(E(res["comment"]))
    return "\n".join(out)


# ---------------------------------------------------------------------------
# Фото → байты JPEG (уменьшаем, чтобы влезло в лимит API)
# ---------------------------------------------------------------------------
MAX_SIDE = 1400


def prepare_image(src_path, dst_dir):
    """Уменьшить фото средствами Kivy (без Pillow). Вызывать в главном потоке.
    Возвращает путь к уменьшенной копии (или исходный путь, если не вышло)."""
    try:
        from kivy.core.image import Image as CoreImage
        from kivy.graphics import Fbo, Rectangle, Color, ClearColor, ClearBuffers
        tex = CoreImage(src_path).texture
        w, h = tex.size
        k = min(1.0, float(MAX_SIDE) / max(w, h))
        nw, nh = max(1, int(w * k)), max(1, int(h * k))
        fbo = Fbo(size=(nw, nh))
        with fbo:
            ClearColor(1, 1, 1, 1)
            ClearBuffers()
            Color(1, 1, 1, 1)
            Rectangle(texture=tex, pos=(0, 0), size=(nw, nh))
        fbo.draw()
        for ext in (".jpg", ".png"):
            out = os.path.join(dst_dir, "send" + ext)
            try:
                if os.path.exists(out):
                    os.remove(out)
                fbo.texture.save(out, flipped=True)
                if os.path.exists(out) and os.path.getsize(out) > 1000:
                    return out
            except Exception:
                pass
    except Exception:
        pass
    return src_path


def image_mime(path):
    with open(path, "rb") as f:
        head = f.read(12)
    if head[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "image/webp"
    return "image/jpeg"


def ssl_context():
    """Сертификаты: обычные (certifi) + российский корневой (Минцифры), он нужен для Сбера."""
    try:
        import certifi
        ctx = ssl.create_default_context(cafile=certifi.where())
    except Exception:
        ctx = ssl.create_default_context()
    ru = os.path.join(HERE, "ru_ca.pem")
    if os.path.exists(ru):
        try:
            ctx.load_verify_locations(cafile=ru)
        except Exception:
            pass
    return ctx


def parse_json(txt):
    """Достать JSON-объект из ответа (на случай лишнего текста вокруг)."""
    txt = txt.strip()
    if txt.startswith("```"):
        txt = txt.strip("`")
        if txt.lower().startswith("json"):
            txt = txt[4:]
    try:
        return json.loads(txt)
    except Exception:
        pass
    i, j = txt.find("{"), txt.rfind("}")
    if i >= 0 and j > i:
        return json.loads(txt[i:j + 1])
    raise RuntimeError("Не понял ответ. Попробуй ещё раз.")


class ApiError(RuntimeError):
    def __init__(self, code, msg):
        RuntimeError.__init__(self, msg)
        self.code = code


def _request(url, data=None, headers=None, method="POST", timeout=120):
    req = urllib.request.Request(url, data=data, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ssl_context()) as r:
            body = r.read()
            return json.loads(body.decode("utf-8")) if body else {}
    except urllib.error.HTTPError as e:
        code = e.code
        try:
            raw = e.read().decode("utf-8", "replace")
            msg = json.loads(raw).get("message", raw)
        except Exception:
            msg = ""
        if code == 401:
            raise ApiError(code, "Ключ не подходит. Проверь его в «Ключ».")
        if code == 402:
            raise ApiError(code, "Закончился бесплатный лимит GigaChat.")
        if code == 429:
            raise ApiError(code, "Слишком много запросов. Подожди минуту.")
        if code >= 500:
            raise ApiError(code, "Сервер Сбера занят (%d). Попробуй ещё раз." % code)
        raise ApiError(code, "Ошибка %d: %s" % (code, str(msg)[:300]))
    except urllib.error.URLError as e:
        if "CERTIFICATE" in str(e.reason).upper():
            raise RuntimeError("Не удалось проверить сертификат Сбера. Обнови приложение.")
        raise RuntimeError("Нет интернета или сервер недоступен: %s" % e.reason)
    except (TimeoutError, OSError) as e:
        raise RuntimeError("Сервер долго не отвечает. Попробуй ещё раз. (%s)" % e)


_token = {"key": None, "value": None, "exp": 0}


def get_token(auth_key):
    """Обменять «Ключ авторизации» на токен доступа (живёт 30 минут)."""
    k = auth_key.strip()
    if k.lower().startswith("basic "):
        k = k[6:].strip()
    now = time.time()
    if _token["key"] == k and _token["value"] and now < _token["exp"] - 60:
        return _token["value"]
    resp = _request(OAUTH_URL, data=("scope=" + SCOPE).encode("ascii"), headers={
        "Content-Type": "application/x-www-form-urlencoded",
        "Accept": "application/json",
        "RqUID": str(uuid.uuid4()),
        "Authorization": "Basic " + k,
    }, timeout=30)
    tok = resp.get("access_token")
    if not tok:
        raise RuntimeError("Сбер не выдал токен. Проверь ключ.")
    exp = float(resp.get("expires_at") or 0)
    if exp > 1e12:  # миллисекунды
        exp /= 1000.0
    _token.update(key=k, value=tok, exp=exp or now + 1500)
    return tok


def upload_image(token, path):
    boundary = "----gost" + uuid.uuid4().hex
    mt = image_mime(path)
    ext = {"image/png": "png", "image/webp": "webp"}.get(mt, "jpg")
    with open(path, "rb") as f:
        data = f.read()
    if len(data) > 14_000_000:
        raise RuntimeError("Фото слишком большое.")
    body = b"".join([
        ("--%s\r\nContent-Disposition: form-data; name=\"purpose\"\r\n\r\ngeneral\r\n"
         % boundary).encode("ascii"),
        ("--%s\r\nContent-Disposition: form-data; name=\"file\"; filename=\"photo.%s\"\r\n"
         "Content-Type: %s\r\n\r\n" % (boundary, ext, mt)).encode("ascii"),
        data,
        ("\r\n--%s--\r\n" % boundary).encode("ascii"),
    ])
    resp = _request(API_BASE + "/files", data=body, headers={
        "Authorization": "Bearer " + token,
        "Accept": "application/json",
        "Content-Type": "multipart/form-data; boundary=" + boundary,
    }, timeout=120)
    fid = resp.get("id")
    if not fid:
        raise RuntimeError("Не удалось загрузить фото.")
    return fid


def delete_file(token, fid):
    try:
        _request(API_BASE + "/files/%s/delete" % fid, data=b"",
                 headers={"Authorization": "Bearer " + token}, timeout=20)
    except Exception:
        pass


EXTRACT = (
    "На фото продукт из магазина. Перепиши, что видно на упаковке, и ответь ТОЛЬКО одним "
    "JSON-объектом с полями: "
    + json.dumps({
        "brand": "бренд/производитель или пусто",
        "name": "название продукта как на упаковке",
        "kind": "что это за продукт простыми словами (масло сливочное, сгущёнка...)",
        "fat_weight": "жирность/вес, если видно",
        "barcode": "цифры штрихкода, если видны полностью, иначе пусто",
        "standard_text": "ГОСТ/ТУ/СТО, если напечатан, иначе пусто",
        "ingredients_text": "состав, если напечатан на фото, иначе пусто",
    }, ensure_ascii=False)
)

OFF_HOSTS = ["https://ru.openfoodfacts.org", "https://world.openfoodfacts.org"]
OFF_FIELDS = ("code,product_name,product_name_ru,brands,quantity,ingredients_text_ru,"
              "ingredients_text,categories,generic_name_ru,generic_name")
UA = "GOST-proverka/1.4 (Android; open source)"


def _get_json(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout, context=ssl_context()) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def _off_item(p):
    ing = (p.get("ingredients_text_ru") or p.get("ingredients_text") or "").strip()
    name = (p.get("product_name_ru") or p.get("product_name") or "").strip()
    if not ing or not name:
        return None
    return {"name": name, "brand": (p.get("brands") or "").strip(),
            "quantity": (p.get("quantity") or "").strip(),
            "ingredients": ing[:700], "barcode": p.get("code", ""),
            "category": " ".join(x for x in (p.get("generic_name_ru") or p.get("generic_name") or "",
                                              (p.get("categories") or "")[:200]) if x)}


def search_off(info):
    """Найти товар в открытой базе Open Food Facts (бесплатно, без ключа)."""
    from urllib.parse import quote
    found = []
    code = re.sub(r"\D", "", info.get("barcode") or "")
    if len(code) in (8, 12, 13, 14):
        for host in OFF_HOSTS:
            try:
                d = _get_json("%s/api/v2/product/%s.json?fields=%s" % (host, code, OFF_FIELDS))
                it = _off_item(d.get("product") or {})
                if it:
                    return [it]
            except Exception:
                pass
    queries = []
    q1 = " ".join(x for x in (info.get("brand"), info.get("name")) if x).strip()
    q2 = " ".join(x for x in (info.get("brand"), info.get("kind")) if x).strip()
    for q in (q1, q2):
        if q and q not in queries:
            queries.append(q)
    for q in queries:
        for host in OFF_HOSTS:
            try:
                d = _get_json("%s/cgi/search.pl?search_terms=%s&search_simple=1&action=process"
                              "&json=1&page_size=8&fields=%s" % (host, quote(q), OFF_FIELDS))
            except Exception:
                continue
            for p in d.get("products") or []:
                it = _off_item(p)
                if it and it not in found:
                    found.append(it)
            if found:
                return found[:5]
    return found[:5]


_dead_models = set()  # модели, у которых кончился лимит (до перезапуска приложения)


# ---------------------------------------------------------------------------
# Режим без ключа: штрихкод → Open Food Facts → проверка состава по правилам
# ---------------------------------------------------------------------------
def luma_variants(path, max_side=1600):
    """Яркость фото (0° и 90°) для поиска штрихкода. Вызывать в главном потоке (OpenGL)."""
    out = []
    try:
        from kivy.core.image import Image as CoreImage
        from kivy.graphics import (Fbo, Rectangle, Color, ClearColor, ClearBuffers,
                                   PushMatrix, PopMatrix, Rotate)
        tex = CoreImage(path).texture
        w, h = tex.size
        k = min(1.0, float(max_side) / max(w, h))
        w, h = max(1, int(w * k)), max(1, int(h * k))
        for ang in (0, 90):
            fw, fh = (w, h) if ang == 0 else (h, w)
            fbo = Fbo(size=(fw, fh))
            with fbo:
                ClearColor(1, 1, 1, 1)
                ClearBuffers()
                Color(1, 1, 1, 1)
                PushMatrix()
                Rotate(angle=ang, origin=(fw / 2.0, fh / 2.0))
                Rectangle(texture=tex, pos=((fw - w) / 2.0, (fh - h) / 2.0), size=(w, h))
                PopMatrix()
            fbo.draw()
            out.append((bytes(fbo.pixels[1::4]), fw, fh))  # зелёный канал ≈ яркость
    except Exception:
        pass
    return out


_zx = {}


def decode_barcode(variants):
    """Распознать штрихкод на телефоне (библиотека ZXing). Без интернета."""
    try:
        if not _zx:
            from jnius import autoclass
            _zx.update(
                src=autoclass("com.google.zxing.PlanarYUVLuminanceSource"),
                bb=autoclass("com.google.zxing.BinaryBitmap"),
                hb=autoclass("com.google.zxing.common.HybridBinarizer"),
                reader=autoclass("com.google.zxing.MultiFormatReader"),
                hm=autoclass("java.util.HashMap"),
                dht=autoclass("com.google.zxing.DecodeHintType"),
                jbool=autoclass("java.lang.Boolean"))
    except Exception:
        return None
    for luma, w, h in variants:
        try:
            src = _zx["src"](luma, w, h, 0, 0, w, h, False)
            hints = _zx["hm"]()
            hints.put(_zx["dht"].TRY_HARDER, _zx["jbool"].TRUE)
            txt = _zx["reader"]().decode(_zx["bb"](_zx["hb"](src)), hints).getText()
            code = re.sub(r"\D", "", txt or "")
            if len(code) in (8, 12, 13, 14):
                return code
        except Exception:
            continue
    return None


def off_by_barcode(code):
    for host in OFF_HOSTS:
        try:
            d = _get_json("%s/api/v2/product/%s.json?fields=%s" % (host, code, OFF_FIELDS))
        except Exception:
            continue
        p = d.get("product") or {}
        if p:
            name = (p.get("product_name_ru") or p.get("product_name") or "").strip()
            it = _off_item(p) or {"name": name, "brand": (p.get("brands") or "").strip(),
                                  "quantity": "", "ingredients": "", "barcode": code,
                                  "category": (p.get("categories") or "")}
            return it
    return None


# слова-признаки продукта → ключ в базе
KW = [
    ("сгущ", "сгущёнка"), ("масло слив", "масло сливочное"), ("сливочное масло", "масло сливочное"),
    ("докторск", "докторская"), ("молочные сосиски", "молочные сосиски"),
    ("сосиски молочн", "молочные сосиски"), ("говядина туш", "тушёнка"), ("тушён", "тушёнка"),
    ("тушен", "тушёнка"), ("свинина туш", "свинина тушёная"), ("шоколад", "шоколад"),
    ("мармелад", "мармелад"), ("горош", "горошек"), ("сметан", "сметана"), ("пломбир", "пломбир"),
    ("бородинск", "бородинский"), ("чай", "чай"), ("томатная паста", "томатная паста"),
    ("кефир", "кефир"), ("ряженк", "ряженка"), ("творог", "творог"), ("сыр", "сыр"),
    ("любительск", "любительская"), ("колбаса молочн", "молочная колбаса"),
    ("сервелат", "сервелат"), ("шпрот", "шпроты"), ("кильк", "килька в томате"),
    ("сайр", "сайра"), ("кабачков", "кабачковая икра"), ("майонез", "майонез"),
    ("подсолнечное масло", "подсолнечное масло"), ("масло подсолн", "подсолнечное масло"),
    ("какао", "какао"), ("мёд", "мёд"), ("мед ", "мёд"), ("зефир", "зефир"), ("халв", "халва"),
    ("батон", "батон"), ("лимонад", "лимонад"), ("молоко", "молоко"),
]
# что считается «не как в СССР» в любом продукте (корень слова → как назвать)
BAD = [
    ("пальм", "пальмовое масло"), ("растительн", "растительный жир"),
    ("заменител", "заменитель молочного жира"), ("соев", "соя"), ("соя", "соя"),
    ("крахмал", "крахмал"), ("каррагинан", "каррагинан"), ("ароматизатор", "ароматизатор"),
    ("усилител", "усилитель вкуса"), ("глутамат", "глутамат натрия"),
    ("консервант", "консервант"), ("сорбат", "консервант (сорбат)"),
    ("бензоат", "консервант (бензоат)"), ("краситель", "краситель"),
    ("загустител", "загуститель"), ("стабилизатор", "стабилизатор"),
    ("эквивалент масла какао", "эквивалент масла какао"), ("мсм", "механически обваленное мясо"),
    ("механической обвалки", "механически обваленное мясо"), ("птиц", "мясо птицы"),
    ("курин", "мясо птицы"), ("сухое молоко", "сухое молоко"), ("сухого молока", "сухое молоко"),
    ("молоко сухое", "сухое молоко"), ("молоко цельное сухое", "сухое молоко"),
    ("сахарозаменител", "сахарозаменитель"), ("аспартам", "сахарозаменитель"),
    ("глюкозно-фруктоз", "глюкозно-фруктозный сироп"), ("желатин", "желатин"),
]
# что допускалось в советской рецептуре конкретного продукта
ALLOW = {
    "докторская": ["сухое молоко"], "молочные сосиски": ["сухое молоко"],
    "молочная колбаса": ["сухое молоко"],
    "пломбир": ["стабилизатор", "желатин", "сухое молоко"],
    "шпроты": ["растительный жир"], "килька в томате": ["растительный жир"],
    "кабачковая икра": ["растительный жир"], "майонез": ["сухое молоко", "растительный жир"],
    "подсолнечное масло": ["растительный жир"], "халва": ["растительный жир"],
    "батон": ["растительный жир"],
}
E_OK = {"250", "330", "322", "500", "509", "270", "296", "440"}  # нитрит, кислоты, лецитин, сода, CaCl2, пектин


def find_key(text):
    t = " " + (text or "").lower().replace("ё", "е") + " "
    for kw, key in KW:
        if kw.replace("ё", "е") in t:
            return key
    return ""


def rule_check(item):
    """Проверить состав по правилам, без нейросети. Возвращает результат как у нейросети."""
    name = " ".join(x for x in (item.get("brand"), item.get("name")) if x).strip()
    ing = (item.get("ingredients") or "").strip()
    key = find_key(item.get("name", "") + " " + item.get("category", ""))
    e = find_db(key)
    allowed = set(ALLOW.get(key, []))
    low = ing.lower().replace("ё", "е")
    dev = []
    for root, label in BAD:
        if root in low and label not in allowed and label not in dev:
            if root in ("растительн",) and key in ("шоколад",) and "масло какао" in low \
                    and "растительн" not in low.replace("масло какао", ""):
                continue
            dev.append(label)
    for m in re.finditer(r"(?<![a-zа-я0-9])[еe]\s?-?\s?(\d{3,4}[a-z]?)", low):
        code = m.group(1)
        if code[:3] not in E_OK and ("Е" + code) not in dev:
            dev.append("Е" + code)
    std = ""
    mm = GOST_RE.search(ing.upper()) or re.search(r"(ТУ|СТО)\s*[\d.\-]+", ing.upper())
    if mm:
        std = mm.group(0)
    if not ing:
        match = "неизвестно"
    elif not dev:
        match = "полное" if e else "неизвестно"
    elif len(dev) == 1:
        match = "частичное"
    else:
        match = "нет"
    items = [x.strip() for x in re.split(r",(?![^()]*\))", ing) if x.strip()][:25]
    if not ing:
        comment = ("Товар найден, но состава в базе нет. Сфотографируй состав на упаковке "
                   "или введи ключ GigaChat для проверки по фото.")
    elif not e:
        comment = ("Этого вида продукта нет в базе советских рецептур, проверил только "
                   "на добавки, которых в СССР не было.")
    elif dev:
        comment = "В составе есть то, чего не было в советской рецептуре."
    else:
        comment = "Состав совпадает с советской рецептурой."
    comment += " Проверка по штрихкоду, без нейросети."
    return normalize({
        "photo_readable": True, "product_name": name or "товар " + item.get("barcode", ""),
        "db_key": key if e else "", "standard_text": std, "ingredients": items,
        "deviations": dev, "recipe_match": match, "soviet_gost": (e or {}).get("gost", ""),
        "source": "Open Food Facts (штрихкод %s)" % item.get("barcode", ""), "comment": comment,
    })


def check_by_barcode(code):
    item = off_by_barcode(code)
    if not item:
        raise RuntimeError("Штрихкод %s прочитан, но такого товара нет в базе Open Food Facts.\n"
                           "Введи ключ GigaChat (кнопка «Ключ») — тогда проверю по фото "
                           "упаковки или состава." % code)
    return rule_check(item)


def _chat(token, messages, max_tokens=2000):
    last = None
    for model in [m for m in MODELS if m not in _dead_models] or MODELS:
        body = {"model": model, "temperature": 0.1, "max_tokens": max_tokens,
                "messages": messages}
        try:
            resp = _request(API_BASE + "/chat/completions",
                            data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
                            headers={"Authorization": "Bearer " + token,
                                     "Content-Type": "application/json",
                                     "Accept": "application/json"}, timeout=180)
        except ApiError as e:
            last = e
            if e.code in (402, 403, 404):  # лимит модели кончился / модель недоступна
                _dead_models.add(model)
                continue
            raise
        ch = (resp.get("choices") or [{}])[0]
        if ch.get("finish_reason") == "blacklist":
            raise RuntimeError("Нейросеть не стала отвечать на это фото. Попробуй другое.")
        txt = (ch.get("message") or {}).get("content") or ""
        if not txt.strip():
            raise RuntimeError("Пустой ответ. Попробуй ещё раз.")
        return txt
    raise last or RuntimeError("Нет доступной модели GigaChat.")


def ask_ai(auth_key, path, progress=None, barcode=None):
    say = progress or (lambda t: None)
    token = get_token(auth_key)
    fid = upload_image(token, path)
    try:
        say("Читаю упаковку...")
        try:
            info = parse_json(_chat(token, [
                {"role": "user", "content": EXTRACT, "attachments": [fid]}], 800))
            if not isinstance(info, dict):
                info = {}
        except ApiError:
            raise
        except Exception:
            info = {}
        if barcode:
            info["barcode"] = barcode
        found = []
        if len((info.get("ingredients_text") or "").strip()) < 15:
            say("Ищу состав в базе продуктов...")
            try:
                found = search_off(info)
            except Exception:
                found = []
        say("Сверяю с ГОСТ СССР...")
        extra = "Что видно на фото: " + json.dumps(info, ensure_ascii=False)
        if found:
            extra += ("\nНайдено в базе Open Food Facts (выбери запись этого бренда и вида, "
                      "если подходит): " + json.dumps(found, ensure_ascii=False))
        else:
            extra += "\nВ базе Open Food Facts этот товар не найден."
        txt = _chat(token, [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": extra + "\n\nЧто это за продукт и сделан ли он по "
                                                  "ГОСТ СССР? Ответь одним JSON-объектом.",
             "attachments": [fid]},
        ])
        res = normalize(parse_json(txt))
        if not found and not res.get("ingredients"):
            res["comment"] = ((res.get("comment") or "") + " Состав не нашёлся — "
                              "сфотографируй заднюю сторону упаковки с составом.").strip()
        return res
    finally:
        delete_file(token, fid)


# ---------------------------------------------------------------------------
# Интерфейс
# ---------------------------------------------------------------------------
KV = '''
<RotCamera@Camera>:
    angle: 0
    canvas.before:
        PushMatrix
        Rotate:
            angle: self.angle
            origin: self.center
    canvas.after:
        PopMatrix

<Root>:
    orientation: "vertical"
    padding: dp(8)
    spacing: dp(8)
    canvas.before:
        Color:
            rgba: 0.1, 0.1, 0.12, 1
        Rectangle:
            pos: self.pos
            size: self.size
    BoxLayout:
        size_hint_y: None
        height: dp(44)
        spacing: dp(6)
        Label:
            text: "[b]ГОСТ СССР[/b]"
            markup: True
            font_size: "18sp"
            halign: "left"
            text_size: self.size
            valign: "middle"
        Button:
            text: "История"
            size_hint_x: None
            width: dp(84)
            on_release: app.open_history()
        Button:
            text: "Ключ"
            size_hint_x: None
            width: dp(64)
            on_release: app.open_key()
    FloatLayout:
        id: cam_box
        size_hint_y: 0.55
    Label:
        id: verdict
        text: "Сфотографируй штрихкод товара и нажми «Проверить».\\nС ключом GigaChat — любую сторону упаковки."
        markup: True
        font_size: "16sp"
        size_hint_y: None
        height: dp(56)
        text_size: self.width, None
        halign: "center"
        valign: "middle"
        canvas.before:
            Color:
                rgba: app.vcolor
            RoundedRectangle:
                pos: self.pos
                size: self.size
                radius: [dp(10)]
    ScrollView:
        size_hint_y: 0.45
        Label:
            id: details
            text: ""
            markup: True
            font_size: "14sp"
            size_hint_y: None
            text_size: self.width, None
            height: self.texture_size[1] + dp(10)
            padding: dp(6), dp(4)
    BoxLayout:
        size_hint_y: None
        height: dp(64)
        spacing: dp(6)
        Button:
            id: shoot
            text: "ПРОВЕРИТЬ"
            font_size: "20sp"
            bold: True
            background_normal: ""
            background_color: 0.2, 0.5, 0.85, 1
            on_release: app.shoot()
        Button:
            text: "Из галереи"
            size_hint_x: 0.38
            on_release: app.open_gallery()
'''


class Root(BoxLayout):
    pass


Builder.load_string(KV)


PERMS = ["android.permission.CAMERA",
         "android.permission.READ_MEDIA_IMAGES",
         "android.permission.READ_EXTERNAL_STORAGE"]


class GostApp(App):
    from kivy.properties import ListProperty
    vcolor = ListProperty([0.25, 0.25, 0.3, 1])

    def build(self):
        self.title = "ГОСТ"
        self.icon = "icon.png"
        self.root_w = Root()
        self.cam = None
        self.busy = False
        Clock.schedule_once(lambda dt: self.ask_perms(), 0.3)
        return self.root_w

    # ---- разрешения ----
    def ask_perms(self):
        if platform != "android":
            self.start_camera()
            return
        try:
            from android.permissions import request_permissions, check_permission
        except Exception:
            self.start_camera()
            return
        if check_permission(PERMS[0]):
            self.start_camera()
            need = [p for p in PERMS[1:] if not check_permission(p)]
            if need:
                request_permissions(need)
            return
        self.cam_message("Разреши доступ к камере, чтобы фотографировать продукты.")

        def cb(perms, grants):
            Clock.schedule_once(lambda dt: self.start_camera(), 0)
        request_permissions(PERMS, cb)

    # ---- настройки ----
    def cfg_path(self):
        return os.path.join(self.user_data_dir, "gost_cfg.json")

    def load_key(self):
        try:
            with open(self.cfg_path(), encoding="utf-8") as f:
                k = json.load(f).get("key", "")
                if k:
                    return k
        except Exception:
            pass
        return os.environ.get("GIGACHAT_CREDENTIALS", "")

    def save_key(self, k):
        try:
            with open(self.cfg_path(), "w", encoding="utf-8") as f:
                json.dump({"key": k.strip()}, f)
        except Exception as e:
            self.show_error("Не удалось сохранить ключ: %s" % e)

    def open_url(self, url):
        try:
            if platform == "android":
                from jnius import autoclass, cast
                Intent = autoclass("android.content.Intent")
                Uri = autoclass("android.net.Uri")
                act = autoclass("org.kivy.android.PythonActivity").mActivity
                it = Intent(Intent.ACTION_VIEW, Uri.parse(url))
                cast("android.app.Activity", act).startActivity(it)
            else:
                import webbrowser
                webbrowser.open(url)
        except Exception as e:
            self.show_error("Не удалось открыть браузер: %s\nАдрес: %s" % (e, url))

    def open_key(self, after=None):
        box = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(8))
        info = Label(
            text="Ключ GigaChat — бесплатно, один раз, 2–3 минуты:\n"
                 "1) Нажми «Получить ключ» — откроется сайт Сбера.\n"
                 "2) Войди по Сбер ID, открой GigaChat API.\n"
                 "3) Нажми «Получить ключ» и скопируй «Ключ авторизации».\n"
                 "4) Вернись сюда, нажми «Вставить из буфера», потом «Сохранить».\n\n"
                 "Без ключа тоже работает — по штрихкоду.",
            size_hint_y=None, height=dp(170), halign="left", valign="top")
        info.bind(width=lambda w, v: setattr(w, "text_size", (v, None)))
        info.bind(texture_size=lambda w, v: setattr(w, "height", v[1] + dp(6)))
        box.add_widget(info)
        b_get = Button(text="Получить ключ (сайт Сбера)", size_hint_y=None, height=dp(52),
                       background_normal="", background_color=(0.13, 0.63, 0.35, 1))
        b_get.bind(on_release=lambda *_: self.open_url(KEY_URL))
        box.add_widget(b_get)
        ti = TextInput(text=self.load_key(), multiline=False, size_hint_y=None,
                       height=dp(48), password=True)
        box.add_widget(ti)
        b_paste = Button(text="Вставить из буфера", size_hint_y=None, height=dp(48))

        def paste(*_):
            try:
                from kivy.core.clipboard import Clipboard
                ti.text = (Clipboard.paste() or "").strip()
            except Exception:
                pass
        b_paste.bind(on_release=paste)
        box.add_widget(b_paste)
        btn = Button(text="Сохранить", size_hint_y=None, height=dp(52))
        box.add_widget(btn)
        box.add_widget(Label())
        pop = Popup(title="Ключ GigaChat", content=box, size_hint=(0.95, 0.9),
                    pos_hint={"top": 0.98})

        def ok(*_):
            k = ti.text.strip()
            self.save_key(k)
            pop.dismiss()
            if after and k:
                after()
        btn.bind(on_release=ok)
        pop.open()

    # ---- камера ----
    def cam_message(self, text):
        box = self.root_w.ids.cam_box
        box.clear_widgets()
        lb = Label(text=text, halign="center", valign="middle", markup=True,
                   size_hint=(1, 1), pos_hint={"x": 0, "y": 0})
        lb.bind(size=lambda w, v: setattr(w, "text_size", v))
        box.add_widget(lb)

    def start_camera(self):
        if self.cam is not None:
            return
        box = self.root_w.ids.cam_box
        try:
            from kivy.factory import Factory
            cam = Factory.RotCamera(play=True, resolution=(1280, 720), index=0)
            if cam.texture is None and platform != "android":
                raise RuntimeError("нет камеры")
        except Exception as e:
            self.cam = None
            self.cam_message("Камера недоступна.\nНажми «Из галереи» и выбери фото.\n\n"
                             "[size=11sp](%s)[/size]" % escape_markup(str(e)))
            return
        box.clear_widgets()
        cam.angle = -90 if platform == "android" else 0
        cam.size_hint = (1, 1)
        cam.pos_hint = {"x": 0, "y": 0}
        box.add_widget(cam)
        rot = Button(text="Повернуть", size_hint=(None, None), size=(dp(100), dp(36)),
                     pos_hint={"right": 1, "top": 1})
        rot.bind(on_release=lambda *_: setattr(cam, "angle", (cam.angle - 90) % 360))
        box.add_widget(rot)
        self.cam = cam

    def snap_path(self):
        return os.path.join(self.user_data_dir, "snap.png")

    def shoot(self):
        if self.busy:
            return
        if not self.cam or not self.cam.texture:
            self.open_gallery()
            return
        path = self.snap_path()
        ok = False
        try:
            self.cam.texture.save(path, flipped=True)
            ok = os.path.exists(path) and os.path.getsize(path) > 1000
        except Exception:
            ok = False
        if not ok:
            try:
                self.cam.export_to_png(path)
                ok = os.path.exists(path) and os.path.getsize(path) > 1000
            except Exception:
                ok = False
        if not ok:
            self.show_error("Не удалось снять кадр. Сфотографируй обычной камерой "
                            "и нажми «Из галереи».")
            return
        self.check(path)

    # ---- галерея ----
    def open_gallery(self):
        if self.busy:
            return
        start = os.path.expanduser("~")
        for p in ("/storage/emulated/0/DCIM/Camera", "/storage/emulated/0/DCIM",
                  "/storage/emulated/0/Pictures", "/storage/emulated/0"):
            if os.path.isdir(p):
                start = p
                break

        def newest_first(files, fs):
            dirs, fl = [], []
            for f in files:
                try:
                    (dirs if fs.is_dir(f) else fl).append(f)
                except Exception:
                    pass

            def mt(f):
                try:
                    return os.path.getmtime(f)
                except Exception:
                    return 0
            fl.sort(key=mt, reverse=True)
            return sorted(dirs) + fl

        box = BoxLayout(orientation="vertical", spacing=dp(6))
        fc = FileChooserListView(path=start, sort_func=newest_first,
                                 filters=["*.jpg", "*.jpeg", "*.png", "*.webp",
                                          "*.JPG", "*.JPEG", "*.PNG", "*.WEBP"])
        box.add_widget(fc)
        row = BoxLayout(size_hint_y=None, height=dp(52), spacing=dp(6))
        b_ok = Button(text="Проверить это фото")
        b_no = Button(text="Отмена", size_hint_x=0.4)
        row.add_widget(b_ok)
        row.add_widget(b_no)
        box.add_widget(row)
        pop = Popup(title="Выбери фото (свежие сверху)", content=box, size_hint=(0.98, 0.95))

        def ok(*_):
            sel = [s for s in fc.selection if os.path.isfile(s)]
            if sel:
                pop.dismiss()
                self.check(sel[0])
        b_ok.bind(on_release=ok)
        b_no.bind(on_release=lambda *_: pop.dismiss())
        fc.bind(on_submit=lambda *a: ok())
        pop.open()

    # ---- проверка ----
    def check(self, path):
        if self.busy:
            return
        key = self.load_key()
        code = decode_barcode(luma_variants(path))
        if not key and not code:
            self.show_error("Не вижу штрихкод на фото.\n\nБез ключа приложение проверяет по "
                            "штрихкоду: сфотографируй его крупно и ровно.\n\nС ключом GigaChat "
                            "(кнопка «Ключ», бесплатно) можно фотографировать упаковку или состав.")
            self.vcolor = [0.45, 0.45, 0.5, 1]
            self.root_w.ids.verdict.text = "[b]Нет штрихкода[/b]"
            return
        small = prepare_image(path, self.user_data_dir) if key else path
        self.busy = True
        ids = self.root_w.ids
        ids.verdict.text = ("Смотрю фото и сверяю с ГОСТ СССР... (до минуты)" if key
                            else "Штрихкод %s, ищу товар..." % code)
        ids.details.text = ""
        ids.shoot.disabled = True
        self.vcolor = [0.25, 0.25, 0.3, 1]

        def work():
            try:
                if key:
                    res = ask_ai(key, small, barcode=code, progress=lambda t: Clock.schedule_once(
                        lambda dt: setattr(self.root_w.ids.verdict, "text", t)))
                else:
                    res = check_by_barcode(code)
                Clock.schedule_once(lambda dt: self.show_result(res))
            except Exception as e:
                msg = str(e) or e.__class__.__name__
                Clock.schedule_once(lambda dt: self.show_error(msg))
        threading.Thread(target=work, daemon=True).start()

    def show_result(self, res):
        self.busy = False
        ids = self.root_w.ids
        ids.shoot.disabled = False
        title, color = verdict(res)
        self.vcolor = list(color)
        ids.verdict.text = "[b]%s[/b]" % escape_markup(title)
        ids.details.text = details_text(res)
        self.save_history(res, title)

    def show_error(self, msg):
        self.busy = False
        ids = self.root_w.ids
        ids.shoot.disabled = False
        self.vcolor = [0.45, 0.45, 0.5, 1]
        ids.verdict.text = "[b]Не получилось[/b]"
        ids.details.text = escape_markup(msg)

    def history_path(self):
        return os.path.join(self.user_data_dir, "gost_history.json")

    def load_history(self):
        try:
            with open(self.history_path(), encoding="utf-8") as f:
                h = json.load(f)
            return h if isinstance(h, list) else []
        except Exception:
            return []

    def open_history(self):
        from kivy.uix.scrollview import ScrollView
        from kivy.uix.gridlayout import GridLayout
        h = self.load_history()
        box = BoxLayout(orientation="vertical", spacing=dp(6))
        sv = ScrollView()
        grid = GridLayout(cols=1, spacing=dp(4), size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))
        pop = Popup(title="История проверок", content=box, size_hint=(0.98, 0.95))
        if not h:
            grid.add_widget(Label(text="Пока пусто. Проверь первый продукт.",
                                  size_hint_y=None, height=dp(60)))
        for item in h:
            res = normalize(item.get("res") or {})
            try:
                when = time.strftime("%d.%m %H:%M", time.localtime(item.get("ts", 0)))
            except Exception:
                when = ""
            title = item.get("verdict", "")
            _, col = verdict(res)
            b = Button(text="%s  %s\n%s" % (when, title, res.get("product_name") or "без названия"),
                       size_hint_y=None, height=dp(64), halign="left", valign="middle",
                       background_normal="", background_color=[c * 0.8 for c in col[:3]] + [1])
            b.bind(size=lambda w, v: setattr(w, "text_size", (v[0] - dp(16), None)))
            b.bind(on_release=lambda *_, r=res, t=title: (pop.dismiss(), self.show_saved(r, t)))
            grid.add_widget(b)
        sv.add_widget(grid)
        box.add_widget(sv)
        row = BoxLayout(size_hint_y=None, height=dp(52), spacing=dp(6))
        b_clear = Button(text="Очистить", size_hint_x=0.4)
        b_close = Button(text="Закрыть")

        def clear(*_):
            try:
                os.remove(self.history_path())
            except Exception:
                pass
            pop.dismiss()
        b_clear.bind(on_release=clear)
        b_close.bind(on_release=lambda *_: pop.dismiss())
        row.add_widget(b_clear)
        row.add_widget(b_close)
        box.add_widget(row)
        pop.open()

    def show_saved(self, res, title):
        ids = self.root_w.ids
        _, color = verdict(res)
        self.vcolor = list(color)
        ids.verdict.text = "[b]%s[/b]" % escape_markup(title or verdict(res)[0])
        ids.details.text = details_text(res)

    def save_history(self, res, title):
        p = self.history_path()
        h = self.load_history()
        h.insert(0, {"ts": int(time.time()), "verdict": title, "res": res})
        try:
            with open(p, "w", encoding="utf-8") as f:
                json.dump(h[:50], f, ensure_ascii=False)
        except Exception:
            pass

    def on_pause(self):
        if self.cam is not None:
            try:
                self.cam.play = False
            except Exception:
                pass
        return True

    def on_resume(self):
        if self.cam is not None:
            try:
                self.cam.play = True
            except Exception:
                pass


if __name__ == "__main__":
    GostApp().run()
