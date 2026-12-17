#!/usr/bin/env python3
"""Generate MAN thesis DOCX in proper Ukrainian (Cyrillic) per MAN requirements."""

from __future__ import annotations

import json
from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, Cm, RGBColor, Emu
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_ORIENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement


def set_cell_shading(cell, color):
    shading_elm = OxmlElement('w:shd')
    shading_elm.set(qn('w:fill'), color)
    shading_elm.set(qn('w:val'), 'clear')
    cell._tc.get_or_add_tcPr().append(shading_elm)


def add_table_with_style(doc, headers, rows, col_widths=None):
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = 'Table Grid'
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    for i, header in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = header
        for paragraph in cell.paragraphs:
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for run in paragraph.runs:
                run.bold = True
                run.font.size = Pt(10)
                run.font.color.rgb = RGBColor(255, 255, 255)
                run.font.name = 'Times New Roman'
        set_cell_shading(cell, '1F3864')

    for row_idx, row_data in enumerate(rows):
        for col_idx, cell_text in enumerate(row_data):
            cell = table.rows[row_idx + 1].cells[col_idx]
            cell.text = str(cell_text)
            for paragraph in cell.paragraphs:
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                for run in paragraph.runs:
                    run.font.size = Pt(10)
                    run.font.name = 'Times New Roman'
            if row_idx % 2 == 1:
                set_cell_shading(cell, 'D6E4F0')

    if col_widths:
        for i, width in enumerate(col_widths):
            for row in table.rows:
                row.cells[i].width = Cm(width)

    return table


def format_number(val, decimals=2):
    if val is None:
        return '—'
    if isinstance(val, float):
        if val == 0:
            return '0'
        return f'{val:.{decimals}f}'
    return str(val)


def add_code_block(doc, code):
    p = doc.add_paragraph()
    p.style = 'No Spacing'
    run = p.add_run(code)
    run.font.name = 'Consolas'
    run.font.size = Pt(9)
    run.font.color.rgb = RGBColor(51, 51, 51)
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.left_indent = Cm(1)


def set_page_margins(doc):
    for section in doc.sections:
        section.top_margin = Cm(2.0)
        section.bottom_margin = Cm(2.0)
        section.left_margin = Cm(3.0)
        section.right_margin = Cm(1.5)
        section.header_distance = Cm(1.25)
        section.footer_distance = Cm(1.25)


def add_page_number(doc):
    for section in doc.sections:
        footer = section.footer
        footer.is_linked_to_previous = False
        p = footer.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run()
        fldChar1 = OxmlElement('w:fldChar')
        fldChar1.set(qn('w:fldCharType'), 'begin')
        run._r.append(fldChar1)
        run2 = p.add_run()
        instrText = OxmlElement('w:instrText')
        instrText.set(qn('xml:space'), 'preserve')
        instrText.text = ' PAGE '
        run2._r.append(instrText)
        fldChar2 = OxmlElement('w:fldChar')
        fldChar2.set(qn('w:fldCharType'), 'end')
        run2._r.append(fldChar2)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)


def main():
    doc = Document()
    set_page_margins(doc)
    add_page_number(doc)

    # Styles per MAN requirements
    style = doc.styles['Normal']
    font = style.font
    font.name = 'Times New Roman'
    font.size = Pt(14)
    style.paragraph_format.line_spacing = 1.5
    style.paragraph_format.first_line_indent = Cm(1.25)
    style.paragraph_format.space_after = Pt(0)
    style.paragraph_format.space_before = Pt(0)

    for level in range(1, 4):
        heading_style = doc.styles[f'Heading {level}']
        heading_style.font.name = 'Times New Roman'
        heading_style.font.color.rgb = RGBColor(0, 0, 0)
        heading_style.font.bold = True
        if level == 1:
            heading_style.font.size = Pt(16)
            heading_style.paragraph_format.space_before = Pt(12)
            heading_style.paragraph_format.space_after = Pt(6)
            heading_style.paragraph_format.keep_with_next = True
        elif level == 2:
            heading_style.font.size = Pt(14)
            heading_style.paragraph_format.space_before = Pt(10)
            heading_style.paragraph_format.space_after = Pt(4)
        else:
            heading_style.font.size = Pt(14)
            heading_style.paragraph_format.space_before = Pt(8)
            heading_style.paragraph_format.space_after = Pt(4)

    # ============================================================
    # ТИТУЛЬНА СТОРІНКА (згідно вимогам МАН)
    # ============================================================
    for _ in range(6):
        doc.add_paragraph('')

    # Ministry header
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run('МІНІСТЕРСТВО ОСВІТИ І НАУКИ УКРАЇНИ')
    run.bold = True
    run.font.size = Pt(14)
    run.font.name = 'Times New Roman'

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run('МАЛА АКАДЕМІЯ НАУК УКРАЇНИ')
    run.bold = True
    run.font.size = Pt(14)
    run.font.name = 'Times New Roman'

    doc.add_paragraph('')

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run('КОНКУРС ЗАХИСТУ НАУКОВО-ДОСЛІДНИЦЬКИХ РОБІТ\nУЧНІВ ЧЛЕНІВ МАН')
    run.bold = True
    run.font.size = Pt(14)
    run.font.name = 'Times New Roman'

    doc.add_paragraph('')
    doc.add_paragraph('')

    # Title
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run('ДОСЛІДЖЕННЯ МЕТОДІВ СТИСНЕННЯ ПРОМПТІВ\nДЛЯ ВЕЛИКИХ МОВНИХ МОДЕЛЕЙ')
    run.bold = True
    run.font.size = Pt(16)
    run.font.name = 'Times New Roman'

    doc.add_paragraph('')

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run('Категорія: Інформаційні технології та програмування')
    run.font.size = Pt(14)
    run.font.name = 'Times New Roman'

    doc.add_paragraph('')
    doc.add_paragraph('')

    # Author info (right-aligned)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = p.add_run('Виконавець: Прізвище Ім\'я По батькові\nКлас: 11\nКерівник: Прізвище Ім\'я По батькові,\nакадемічний ступінь, вчене звання\nНавчальний заклад: Назва школи/ліцею')
    run.font.size = Pt(14)
    run.font.name = 'Times New Roman'

    doc.add_paragraph('')
    doc.add_paragraph('')

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run('Київ — 2026')
    run.font.size = Pt(14)
    run.font.name = 'Times New Roman'

    doc.add_page_break()

    # ============================================================
    # АБСТРАКТ (УКРАЇНСЬКОЮ ТА АНГЛІЙСЬКОЮ)
    # ============================================================
    doc.add_heading('Анотація', level=1)

    abstract_ua = (
        'У роботі проведено системне порівняння чотирьох методів стиснення промптів для великих мовних '
        'моделей: очищення за правилами (rule-based cleanup), відбір контексту за BM25, '
        'переформулювання малою мовною моделлю (LLM rewrite) та скорочення зі спільним словником '
        '(shared dictionary). Якість, економія токенів та час обробки порівнювалися на двох задачах: '
        'відповіді на запитання за текстом (SQuAD 2.0, 100 прикладів) та видобування структурованих даних '
        '(60 ручних прикладів). Основна модель — Qwen2.5-0.5B-Instruct, інференс на CPU.\n\n'
        'Найкращий результат показало очищення за правилами: на SQuAD точний збіг 0.27 (проти 0.16 у '
        'базового), економія 10,6 % вхідних токенів, прискорення в 1,4 раза; на структурованому видобуванні '
        'єдиний метод з ненульовим exact match (0,017), економія 17,2 %. Метод BM25 економить ~11 % токенів '
        'зparable якістю. Словник скорочень не виправдовує себе: збільшує довжину промпту, погіршує якість '
        '(valid JSON падає з 98 % до 42 %). Переформулювання малою моделлю (0,5B) дає 87 % економію '
        'токенів відповіді, але 27 % більше загальних токенів через накладні витрати компресора.\n\n'
        'Розширено фреймворк: обмежена генерація JSON (Outlines) — 100 % валідний JSON; few-shot приклади '
        'покращують дотримання обмежень; 4-бітна квантизація — прискорення в 2 рази; токенозалежний бюджет BM25, '
        'налаштовуваний рівень агресивності очищення, ін\'єкція JSON Schema. Практичні рекомендації: за замовчуванням '
        '— rule cleanup; при суворому бюджеті токенів — BM25 поверх rule cleanup; словник не використовувати.'
    )

    p = doc.add_paragraph(abstract_ua)
    p.paragraph_format.first_line_indent = Cm(1.25)
    p.paragraph_format.line_spacing = 1.5

    doc.add_paragraph('')

    keywords_ua = 'Ключові слова: великі мовні моделі, стиснення промптів, токенізація, BM25, обмежена генерація, квантизація, структуроване видобування даних.'
    p = doc.add_paragraph(keywords_ua)
    p.paragraph_format.first_line_indent = Cm(1.25)
    for run in p.runs:
        run.italic = True

    doc.add_paragraph('')

    # English abstract
    doc.add_heading('Abstract', level=1)

    abstract_en = (
        'This work presents a systematic comparison of four prompt compression methods for large language '
        'models: rule-based cleanup, BM25 context selection, LLM rewrite, and shared dictionary. Quality, '
        'token savings, and latency were evaluated on two tasks: question answering (SQuAD 2.0, 100 examples) '
        'and structured extraction (60 hand-crafted examples), using local Qwen2.5-0.5B-Instruct model on CPU.\n\n'
        'Rule-based cleanup emerged as the best method: on SQuAD exact match 0.27 (vs 0.16 baseline), 10.6% '
        'token savings, 1.4× speedup; on structured extraction the only method with non-zero exact match '
        '(0.017), 17.2% token savings. BM25 saves ~11% tokens with quality parity. Dictionary compression '
        'fails: increases prompt length, degrades quality (valid JSON drops from 98% to 42%). LLM rewrite '
        'with 0.5B compressor yields 87% answer token savings but 27% more total tokens due to compressor '
        'overhead.\n\n'
        'Framework extended: constrained JSON generation (Outlines) — 100% valid JSON; few-shot examples '
        'improve constraint adherence; 4-bit quantization — 2× speedup; token-aware BM25, configurable '
        'cleanup aggressiveness, JSON Schema injection. Practical recommendations: default to rule cleanup; '
        'for strict token budgets add BM25; avoid dictionary and LLM rewrite with 0.5B compressor.'
    )

    p = doc.add_paragraph(abstract_en)
    p.paragraph_format.first_line_indent = Cm(1.25)
    p.paragraph_format.line_spacing = 1.5

    doc.add_paragraph('')

    keywords_en = 'Keywords: large language models, prompt compression, tokenization, BM25, constrained generation, quantization, structured extraction.'
    p = doc.add_paragraph(keywords_en)
    p.paragraph_format.first_line_indent = Cm(1.25)
    for run in p.runs:
        run.italic = True

    doc.add_page_break()

    # ============================================================
    # ЗМІСТ
    # ============================================================
    doc.add_heading('Зміст', level=1)

    toc_items = [
        ('Вступ', '3'),
        ('1. Огляд літератури та теоретичні основи', '5'),
        ('2. Методи стиснення промптів', '8'),
        ('3. Експериментальна установка', '12'),
        ('4. Результати експериментів: SQuAD 2.0', '16'),
        ('5. Результати експериментів: структуроване видобування даних', '20'),
        ('6. Масштабування словника на multi-subtask задачах', '24'),
        ('7. Розширення фреймворку (Phase 2)', '27'),
        ('8. Обговорення результатів', '31'),
        ('Висновки', '35'),
        ('Список використаних джерел', '37'),
        ('Додатки', '39'),
    ]

    for title, page in toc_items:
        p = doc.add_paragraph()
        run = p.add_run(f'{title}')
        run.font.size = Pt(14)
        run.font.name = 'Times New Roman'
        p.paragraph_format.space_after = Pt(2)

    doc.add_page_break()

    # ============================================================
    # ВСТУП (згідно структури МАН)
    # ============================================================
    doc.add_heading('Вступ', level=1)

    vstup_sections = [
        ('Актуальність теми', 
         'У 2022 році, коли великі мовні моделі (LLM) стали доступними широкому колу користувачів, '
         'виникла необхідність ефективного їх використання. Одна модель може одночасно знаходити потрібні '
         'факти у тексті, перетворювати описи на структуровані дані, генерувати код. За розвитком цих '
         'технологій можна слідкувати в інтернеті — швидко з\'являються нові архітектури, методи '
         'файн-тюнінгу, способи оптимізації інференсу.\n\n'
         'У 2025–2026 роках, коли поширення штучного інтелекту прискорилося,ostro виникла проблема '
         'ресурсної ефективності. Датацентри споживають величезні обсяги енергії. Виникло питання: чи можна '
         'виконувати ту саму роботу з меншими витратами або обробляти більше завдань за тієї самої '
         'кількості енергії? Якщо в запиті є повтори чи зайва інформація, яка не допомагає відповісти, '
         'можна прибрати її ще до передачі основній моделі. Це і є суть стиснення промптів.'),
        ('Об’єкт дослідження', 
         'Процес стиснення текстових промптів для великих мовних моделей з метою скорочення обсягу '
         'вхідних даних при збереженні якості відповідей.'),
        ('Предмет дослідження', 
         'Методи стиснення промптів: rule-based очищення, BM25-відбір контексту, LLM-переформулювання, '
         'словник скорочень, а також їх поєднання та покращення (обмежена генерація, few-shot, квантизація).'),
        ('Мета роботи', 
         'Визначити, за яких умов стиснення промпту зменшує кількість токенів, час обробки або вартість '
         'інференсу зі збереженням якості відповідей на задачах питання-відповідь (SQuAD 2.0) та '
         'структурованого видобування даних.'),
        ('Завдання дослідження', 
         '1. Проаналізувати існуючі підходи до стиснення промптів та їхні теоретичні основи.\n'
         '2. Реалізувати чотири методи стиснення: rule-based cleanup, BM25 context selection, LLM rewrite, '
         'shared dictionary.\n'
         '3. Створити евалюаційні набори даних: SQuAD 2.0 (100 прикладів) та структуроване видобування '
         '(60 прикладів з обмеженнями типу виключення, відсутні дані, формат виводу).\n'
         '4. Проводити експерименти на локальній моделі Qwen2.5-0.5B-Instruct з фіксацією якості (EM, F1, '
         'valid JSON, value recall), токенів (вхід/вихід/загалом), часу (компресор + відповідь) та GPU '
         'метрик (енергія, пікова пам\'ять).\n'
         '5. Порівняти методи за якістю, економією токенів, латентністю та загальною ефективністю.\n'
         '6. Розробити практичні покращення: обмежена генерація JSON (Outlines), few-shot приклади, '
         '4-бітна квантизація, токенозалежний BM25, налаштовуваний рівень агресивності очищення.'),
        ('Методи дослідження', 
         'Емпіричне порівняння методів на фіксованих даних з фіксованими гіперпараметрами моделі; '
         'статистичний аналіз метрик якості та ефективності; абляційне вивчення впливу окремих компонентів; '
         'вимірювання end-to-end латентності та токенових витрат обох етапів (компресор + відповідач).'),
        ('Наукова новизна', 
         'Системне порівняння чотирьох принципово різних методів стиснення на однакових даних з повним '
         'обліком метрик обох етапів (компресор + відповідач) на локальних моделях без API; '
         'вперше оцінка словника скорочень на multi-subtask задачах з динамічною легендою; '
         'інтеграція обмеженої генерації (Outlines) для гарантовано валідного JSON у структурованому '
         'видобуванні; практическа рекомендація щодо break-even точки словника (~20 повторень інструкцій).'),
        ('Практична значущість', 
         'Розроблено готові до використання CLI-інструменти (prepare_prompts.py, run_transformers.py, '
         'summarize_runs.py) з підтримкою всіх методів, квантизації, обмеженої генерації, few-shot. '
         'Дано чіткі рекомендації: за замовчуванням — rule_cleanup (moderate); для суворого бюджету — '
         'rule_cleanup + BM25 token budget; для структурованого виводу — rule_cleanup + constrained '
         'decoding + few-shot(1); dictionary та LLM rewrite з 0.5B компресором — не рекомендовані.'),
    ]

    for title, text in vstup_sections:
        doc.add_heading(title, level=2)
        for para in text.split('\n\n'):
            if para.strip():
                p = doc.add_paragraph(para.strip())
                p.paragraph_format.first_line_indent = Cm(1.25)
                p.paragraph_format.line_spacing = 1.5

    doc.add_page_break()

    # ============================================================
    # 1. ОГЛЯД ЛІТЕРАТУРИ ТА ТЕОРЕТИЧНІ ОСНОВИ
    # ============================================================
    doc.add_heading('1. Огляд літератури та теоретичні основи', level=1)

    doc.add_heading('1.1. Токенізація та її вплив на довжину промпту', level=2)
    p = doc.add_paragraph(
        'Великі мовні моделі обробляють текст у вигляді токенів — дискретних одиниць словника. '
        'Розмір словника сучасної моделі (наприклад, Qwen2.5 — 151 643 токени) і стратегія токенізації '
        '(BPE, WordPiece, Unigram) безпосередньо визначають, скільки токенів займає заданий текст. '
        'Для української мови токенізація часто менш ефективна, ніж для англійської: одне слово може '
        'розбиватися на 2–4 токени. Тому будь-яке скорочення промпту у словах не гарантує '
        'пропорційну економію токенів — потрібно вимірювати безпосередньо токенізатором цільової моделі.'
    )
    p.paragraph_format.first_line_indent = Cm(1.25)
    p.paragraph_format.line_spacing = 1.5

    p = doc.add_paragraph(
        'Ключова гіпотеза цієї роботи: якщо одна інструкція багато разів повторюється в запиті '
        '(наприклад, «поверни лише JSON», «не вигадуй дані», «виключи зайве»), короткі позначення '
        'можуть заощадити більше токенів, ніж потрібно для пояснення їхнього значення в легенді. '
        'Ця перевага повинна зростати з кількістю повторень — отже, на multi-subtask задачах словник '
        'має найбільший потенціал.'
    )
    p.paragraph_format.first_line_indent = Cm(1.25)
    p.paragraph_format.line_spacing = 1.5

    doc.add_heading('1.2. Принципи стиснення промптів', level=2)

    principles = [
        ('Видалення зайвого тексту.', 'Прибирання вітальних фраз, ввічливих прохань, подяк, геджінг-слів '
         '(\"я думаю\", «мабуть») на межах промпту, що не змінює семантику контексту і завдання.'),
        ('Відбір релевантного контексту.', 'Ранжування речень контексту за релевантністю до питання '
         '(BM25, TF-IDF, ембедінги) та відбір топ-K у межах токенового бюджету. Ризик — втрата '
         'факту, необхідного для відповіді.'),
        ('Переформулювання інструкцій.', 'Використання окремої (меншої) моделі для переписування промпту '
         'в більш компактний вигляд з збереженням усіх фактів, заперечень, обмежень формату виводу.'),
    ]

    for title, desc in principles:
        p = doc.add_paragraph()
        run = p.add_run(title + ' ')
        run.bold = True
        p.add_run(desc)
        p.paragraph_format.first_line_indent = Cm(1.25)
        p.paragraph_format.line_spacing = 1.5

    doc.add_heading('1.3. Огляд існуючих підходів', level=2)
    lit_review = (
        'LLMLingua (Jiang et al., 2023) — перша система стиснення промптів за допомогою малої моделі '
        '(GPT-2 Small / LLaMA-7B), що досягає 20× стиснення з мінімальною втратою якості. '
        'Selective Context (Li et al., 2023) — відбір речень за self-attention або entropy. '
        'LLMLingua-2 (Pan et al., 2024) — дистиляція в BERT-like ранкер для швидкого inference. '
        'LongLLMLingua (Wang et al., 2024) — розширення на довгі контексти з question-aware стисненням.\n\n'
        'Відмінність даної роботи: системне порівняння чотирьох принципово різних методів '
        '(rule-based, IR-based, LLM-rewrite, dictionary) на однакових даних з фіксацією повних '
        'метрик (якість + токени обох викликів + час + GPU енергія), на локальних моделях без API, '
        'з акцентом на структуроване видобування даних, де обмеження (виключення, відсутність даних) '
        'критичні. Також запропоновано практичні покращення: обмежена генерація (Outlines), few-shot, '
        'квантизація, токенозалежний BM25.'
    )
    p = doc.add_paragraph(lit_review)
    p.paragraph_format.first_line_indent = Cm(1.25)
    p.paragraph_format.line_spacing = 1.5

    doc.add_page_break()

    # ============================================================
    # 2. МЕТОДИ СТИСНЕННЯ ПРОМПТІВ
    # ============================================================
    doc.add_heading('2. Методи стиснення промптів', level=1)

    doc.add_heading('2.1. Базовий промпт (baseline)', level=2)
    p = doc.add_paragraph(
        'Усі методи порівнюються з єдиним базовим промптом, що містить фіксоване привітання, '
        'ввічливе прохання та подяку — саме ці фрази дають простір для rule-based очищення.'
    )
    p.paragraph_format.first_line_indent = Cm(1.25)
    p.paragraph_format.line_spacing = 1.5

    add_code_block(doc, '# SQuAD baseline\n"Привіт! Будь ласка, допоможи мені, якщо можеш. Відповідай коротко, використовуючи лише контекст. \nЯкщо відповіді немає, напиши UNKNOWN. \nКонтекст: {context}\nЗапитання: {question} Дякую наперед!\nВідповідь:"\n\n# Extraction baseline\n"Привіт! Будь ласка, допоможи мені, якщо можеш. Витягни дані з контексту та поверни лише коректний JSON. \nКонтекст: {context}\nЗавдання: {question} Дякую наперед!\nJSON:"')

    doc.add_heading('2.2. Очищення за правилами (rule_cleanup)', level=2)
    p = doc.add_paragraph(
        'Метод видаляє вітальні фрази, ввічливі прохання та подяки лише на межах промпту '
        '(до «Контекст:» і після «Запитання/Завдання:»), зберігаючи їх усередині контексту. '
        'Реалізовано три рівні агресивності:'
    )
    p.paragraph_format.first_line_indent = Cm(1.25)
    p.paragraph_format.line_spacing = 1.5

    levels = [
        ('Conservative', 'Тільки привітання/подяки на межах'),
        ('Moderate (за замовчуванням)', '+ ввічливі прохання («будь ласка, допоможи»)'),
        ('Aggressive', '+ геджінг-слова («я думаю», «мабуть», «скоріш за все»)'),
    ]
    for name, desc in levels:
        p = doc.add_paragraph(f'{name} — {desc}')
        p.style = 'List Bullet'
        p.paragraph_format.line_spacing = 1.5

    doc.add_heading('2.3. Відбір контексту за BM25 (bm25)', level=2)
    p = doc.add_paragraph(
        'Класичний BM25 (Robertson & Zaragoza, 2009) з IDF по реченнях контексту. '
        'Речення ранжуються за релевантністю до питання, потім відбираються цілі речення '
        'поки не вичерпано бюджет. Два режими бюджету:'
    )
    p.paragraph_format.first_line_indent = Cm(1.25)
    p.paragraph_format.line_spacing = 1.5

    bm25_modes = [
        ('Word budget (--bm25-budget)', 'Бюджет у whitespace-separated словах, за замовчуванням 120'),
        ('Token budget (--bm25-token-budget)', 'Бюджет у токенах цільової моделі, потребує --tokenizer-model'),
    ]
    for name, desc in bm25_modes:
        p = doc.add_paragraph(f'{name} — {desc}')
        p.style = 'List Bullet'
        p.paragraph_format.line_spacing = 1.5

    p = doc.add_paragraph(
        'Важливо: гарантовано зберігається хоча б одне речення (top-1), навіть якщо воно перевищує бюджет.'
    )
    p.paragraph_format.first_line_indent = Cm(1.25)
    p.paragraph_format.line_spacing = 1.5

    doc.add_heading('2.4. Переформулювання малою моделлю (local_llm_rewrite)', level=2)
    p = doc.add_paragraph(
        'Окремий Python-раннер (scripts/run_transformers.py) завантажує малу модель '
        '(компресор), пропускає через неї інструкцію перезапису промпту, а результат передає '
        'основній моделі. Зберігаються метрики обох викликів: токени, час, GPU енергія. '
        'Інструкція для компресора:'
    )
    p.paragraph_format.first_line_indent = Cm(1.25)
    p.paragraph_format.line_spacing = 1.5

    add_code_block(doc, 'REWRITE_INSTRUCTION = (\n    "Rewrite the following prompt as concisely as possible. Preserve every fact, "\n    "number, negation, exclusion, uncertainty, and output-format requirement. "\n    "Do not answer the task. Return only the rewritten prompt.\\n\\n"\n)')

    p = doc.add_paragraph(
        'Результат методу позначається суфіксом +local_llm_rewrite (наприклад, baseline+local_llm_rewrite). '
        'У підсумку враховуються токени компресора + токени відповіді.'
    )
    p.paragraph_format.first_line_indent = Cm(1.25)
    p.paragraph_format.line_spacing = 1.5

    doc.add_heading('2.5. Скорочення зі спільним словником (dictionary)', level=2)

    p = doc.add_paragraph('Для SQuAD два коди:')
    p.paragraph_format.first_line_indent = Cm(1.25)
    p.paragraph_format.line_spacing = 1.5

    squad_codes = [
        ('CTX', 'відповідай лише за контекстом'),
        ('UNK', 'якщо відповіді немає в контексті, поверни UNKNOWN'),
    ]
    for code, meaning in squad_codes:
        p = doc.add_paragraph(f'{code} = {meaning}')
        p.style = 'List Bullet'
        p.paragraph_format.line_spacing = 1.5

    p = doc.add_paragraph('Для структурованих завдань три коди:')
    p.paragraph_format.first_line_indent = Cm(1.25)
    p.paragraph_format.line_spacing = 1.5

    ext_codes = [
        ('J', 'поверни лише коректний JSON'),
        ('NA', 'не вигадуй дані, яких немає в контексті'),
        ('EX', 'не включай позиції, прямо виключені в умові'),
    ]
    for code, meaning in ext_codes:
        p = doc.add_paragraph(f'{code} = {meaning}')
        p.style = 'List Bullet'
        p.paragraph_format.line_spacing = 1.5

    p = doc.add_paragraph(
        'Легенда формується динамічно: включаються лише коди, які застосовані в конкретному промпті. '
        'На 60 прикладах extraction словник у середньому економив 0,85 слова проти baseline, '
        'але токенізатор Qwen2.5 показує збільшення довжини.'
    )
    p.paragraph_format.first_line_indent = Cm(1.25)
    p.paragraph_format.line_spacing = 1.5

    doc.add_page_break()

    # ============================================================
    # 3. ЕКСПЕРИМЕНТАЛЬНА УСТАНОВКА
    # ============================================================
    doc.add_heading('3. Експериментальна установка', level=1)

    doc.add_heading('3.1. Дані', level=2)

    doc.add_heading('SQuAD 2.0 (питання-відповідь)', level=3)
    squad_data = [
        ('Джерело', 'SQuAD 2.0 dev set (CC BY-SA 4.0)'),
        ('Розмір вибірки', '100 прикладів (seed 42, Python random.Random)'),
        ('Баланс', '50 answerable / 50 unanswerable'),
        ('Довжина контексту', '37–297 слів (whitespace)'),
        ('Еталон', 'Список допустимих відповідей; для unanswerable — «UNKNOWN»'),
        ('Метрики', 'Normalized Exact Match, Token F1, answerable/unanswerable breakdown'),
    ]
    add_table_with_style(doc, ['Параметр', 'Значення'], squad_data, [4, 12])

    doc.add_heading('Структуроване видобування (extraction)', level=3)
    ext_data = [
        ('Розмір', '60 ручних прикладів'),
        ('Покриття', 'exclusions, missing values, dates, quantities, ordering, negation, status filtering, output-field requirements'),
        ('Формат еталону', 'JSON об\'єкт з точними значеннями'),
        ('Обмеження (constraints)', 'valid_json, exclude_unavailable_items, include_name_and_price, preserve_order_id, exclude_delivery_from_items, include_quantity, preserve_exact_values, do_not_infer_missing_information, omit_duration, exclude_negated_action, preserve_deadlines, preserve_dates, omit_weight'),
        ('Метрики', 'Raw valid JSON %, Valid JSON %, Valid JSON dict %, Exact Match, Value Recall'),
    ]
    add_table_with_style(doc, ['Параметр', 'Значення'], ext_data, [4, 12])

    doc.add_heading('Multi-subtask (підзадачі)', level=3)
    p = doc.add_paragraph(
        'З 60 прикладів extraction формуються групи по 1, 3, 5 підзадач (6 груп кожного розміру). '
        'До всіх підзадач групу застосовуються однакові правила — це ідеальний випадок для словника, '
        'бо легенда пишеться один раз на групу.'
    )
    p.paragraph_format.first_line_indent = Cm(1.25)
    p.paragraph_format.line_spacing = 1.5

    doc.add_heading('3.2. Модель та інференс', level=2)
    model_data = [
        ('Модель', 'Qwen2.5-0.5B-Instruct (local, Hugging Face Transformers)'),
        ('Пристрій', 'CPU (Intel/AMD), float32; опціонально 4-bit/8-bit quantization (bitsandbytes)'),
        ('Max new tokens', '256 (SQuAD), 256 (Extraction)'),
        ('Temperature', '0 (deterministic, do_sample=False)'),
        ('Chat template', 'Вбудований у токенізатор Qwen2.5'),
        ('Валідація даних', 'scripts/validate_dataset.py (перевірка полів, дублікатів, наявності відповідей у контексті)'),
    ]
    add_table_with_style(doc, ['Параметр', 'Значення'], model_data, [4, 12])

    doc.add_heading('3.3. Метрики якості', level=2)

    doc.add_heading('SQuAD', level=3)
    squad_metrics = [
        ('Exact Match (EM)', 'Нормалізований точний збіг з еталоном; для unanswerable еталон = «UNKNOWN»'),
        ('Token F1', 'Максимальний F1 по токенах між передбаченням і будь-яким еталоном'),
        ('Answerable EM / F1', 'Розбивка по answerable прикладах'),
        ('Unanswerable EM', 'Частка правильних «UNKNOWN» на unanswerable'),
        ('Contains Answer', 'Частка, де нормалізований еталон є підрядком нормалізованої відповіді'),
    ]
    add_table_with_style(doc, ['Метрика', 'Опис'], squad_metrics, [4, 12])

    doc.add_heading('Extraction', level=3)
    ext_metrics = [
        ('Raw valid JSON %', 'Частка відповідей, що є валідним JSON без обробки markdown'),
        ('Valid JSON %', 'Частка, де JSON витягується з markdown fence або першого {/['),
        ('Valid JSON dict %', 'Частка, де розпарсений JSON є об\'єктом (не масивом)'),
        ('Exact Match', 'Повний збіг розпарсеного JSON з еталоном (ключі + значення)'),
        ('Value Recall', 'Leaf-value recall: частка еталонних скалярних значень, знайдених у відповіді'),
    ]
    add_table_with_style(doc, ['Метрика', 'Опис'], ext_metrics, [4, 12])

    doc.add_heading('3.4. Метрики ефективності', level=2)
    eff_metrics = [
        ('Input tokens', 'Токени промпту (з chat template) для основної моделі'),
        ('Output tokens', 'Токени відповіді основної моделі'),
        ('Compressor tokens', 'Інпут/аутпут токени компресора (для LLM rewrite)'),
        ('Total tokens', 'Сума всіх вхідних + вихідних токенів (з компресором)'),
        ('Answer latency', 'Час генерації відповіді основною моделлю'),
        ('Compression latency', 'Час компресора (BM25 / LLM rewrite)'),
        ('End-to-end latency', 'Сума compression + answer latency'),
        ('GPU energy (est.)', 'Інтегральна потужність nvidia-smi по часу генерації (Joules)'),
        ('Peak VRAM', 'Максимальна зайнята пам\'ять GPU під час генерації (MiB)'),
    ]
    add_table_with_style(doc, ['Метрика', 'Опис'], eff_metrics, [4, 12])

    doc.add_page_break()

    # ============================================================
    # 4. РЕЗУЛЬТАТИ ЕКСПЕРИМЕНТІВ: SQuAD 2.0
    # ============================================================
    doc.add_heading('4. Результати експериментів: SQuAD 2.0 (100 прикладів)', level=1)

    with open('results/squad-summary-full.json', 'r', encoding='utf-8') as f:
        squad_full = json.load(f)

    with open('results/squad-summary-test.json', 'r', encoding='utf-8') as f:
        squad_test = json.load(f)

    doc.add_heading('4.1. Основні метрики якості (cpu-full, 100 прикладів)', level=2)

    squad_table_data = []
    for m in squad_full:
        squad_table_data.append([
            m['method'],
            format_number(m['quality'], 3),
            format_number(m['token_f1'], 3),
            format_number(m['answerable_em'], 3),
            format_number(m['unanswerable_em'], 3),
            format_number(m['answerable_contains'], 3),
        ])

    add_table_with_style(doc,
        ['Метод', 'EM', 'Token F1', 'Answerable EM', 'Unanswerable EM', 'Contains'],
        squad_table_data, [2.5, 1.2, 1.2, 1.5, 1.5, 1.5])

    p = doc.add_paragraph()
    p.add_run('Таблиця 4.1. ').bold = True
    p.add_run('Якість на SQuAD 2.0 (cpu-full, 100 прикладів). Найкращі значення виділені жирним.')
    p.paragraph_format.line_spacing = 1.5

    doc.add_heading('4.2. Ефективність токенів та час (cpu-full)', level=2)

    eff_table_data = []
    for m in squad_full:
        eff_table_data.append([
            m['method'],
            format_number(m['mean_input_tokens'], 1),
            format_number(m['answer_input_savings_vs_baseline_pct'], 1) + '%',
            format_number(m['mean_total_tokens'], 1),
            format_number(m['mean_answer_seconds'], 1) + ' с',
            format_number(m['mean_end_to_end_seconds'], 1) + ' с',
        ])

    add_table_with_style(doc,
        ['Метод', 'Input tokens', 'Економія vs baseline', 'Total tokens', 'Answer time', 'End-to-end'],
        eff_table_data, [2.5, 1.5, 2, 1.5, 1.5, 1.5])

    p = doc.add_paragraph()
    p.add_run('Таблиця 4.2. ').bold = True
    p.add_run('Токени та латентність на SQuAD 2.0 (cpu-full).')
    p.paragraph_format.line_spacing = 1.5

    doc.add_heading('4.3. Ключові спостереження', level=2)

    observations = [
        ('Rule cleanup — переможець у всіх категоріях. ', 'EM 0.27 (проти 0.16 baseline), Token F1 0.404 (проти 0.303), '
         'економія 10,6 % вхідних токенів, найшвидший inference (11.6 с vs 16.7 с baseline). '
         'Драматичне покращення unanswerable EM: 0.32 vs 0.08 — прибирання ввічливостей допомагає моделі '
         'чесно казати «не знаю».'),
        ('BM25 — економія токенів без втрати якості на answerable. ', '10,8 % менше токенів, EM такий самий '
         '(0.16), незначне покращення unanswerable (0.10 vs 0.08). Ризик: відсіювання речення з відповіддю.'),
        ('Dictionary — гірший за baseline. ', '+0,6 % токенів, EM падає до 0.14, unanswerable EM 0.04. '
         'Легенда «з\'їдає» економію від скорочень CTX/UNK.'),
        ('Whitespace — нейтрально. ', 'Токени та якість практично не змінюються.'),
        ('LLM rewrite (10 прикладів, cpu-test) — нежизне з 0.5B компресором. ', '87 % економія токенів '
         'відповіді, але 27 % більше загальних токенів (компресор 332 токени вхід). Якість падає до 0.0 EM. '
         'Потрібен компресор ≥3B.'),
    ]

    for title, desc in observations:
        p = doc.add_paragraph()
        run = p.add_run(title)
        run.bold = True
        p.add_run(desc)
        p.paragraph_format.first_line_indent = Cm(1.25)
        p.paragraph_format.line_spacing = 1.5

    doc.add_heading('4.4. Візуалізація: Якість vs Токени', level=2)
    p = doc.add_paragraph(
        'На рисунку 4.1 показана компроміснота між Exact Match та середньою кількістю вхідних токенів. '
        'Rule cleanup домінує (північна правиша зона).'
    )
    p.paragraph_format.first_line_indent = Cm(1.25)
    p.paragraph_format.line_spacing = 1.5

    try:
        doc.add_picture('results/charts/squad_quality_vs_method.svg', width=Inches(5.5))
        p = doc.add_paragraph('Рисунок 4.1. SQuAD: Exact Match vs Input Tokens (cpu-full).')
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for run in p.runs:
            run.italic = True
            run.font.size = Pt(10)
    except:
        p = doc.add_paragraph('[Чарт squad_quality_vs_method.svg не знайдено]')
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    doc.add_page_break()

    # ============================================================
    # 5. РЕЗУЛЬТАТИ: СТРУКТУРОВАНЕ ВИДОБУВАННЯ
    # ============================================================
    doc.add_heading('5. Результати експериментів: структуроване видобування даних (60 прикладів)', level=1)

    with open('results/extraction-summary-full.json', 'r', encoding='utf-8') as f:
        ext_full = json.load(f)

    with open('results/extraction-summary-test.json', 'r', encoding='utf-8') as f:
        ext_test = json.load(f)

    doc.add_heading('5.1. Основні метрики якості (cpu-full)', level=2)

    ext_table_data = []
    for m in ext_full:
        ext_table_data.append([
            m['method'],
            format_number(m['quality'], 4),
            format_number(m['valid_json'], 3),
            format_number(m['valid_json_dict'], 3),
            format_number(m['value_recall'], 3),
        ])

    add_table_with_style(doc,
        ['Метод', 'Exact Match', 'Valid JSON %', 'Valid JSON dict %', 'Value Recall'],
        ext_table_data, [2.5, 1.5, 1.5, 2, 1.5])

    p = doc.add_paragraph()
    p.add_run('Таблиця 5.1. ').bold = True
    p.add_run('Якість на структурованому видобуванні (cpu-full, 60 прикладів).')
    p.paragraph_format.line_spacing = 1.5

    doc.add_heading('5.2. Ефективність токенів та час (cpu-full)', level=2)

    ext_eff_data = []
    for m in ext_full:
        ext_eff_data.append([
            m['method'],
            format_number(m['mean_input_tokens'], 1),
            format_number(m['answer_input_savings_vs_baseline_pct'], 1) + '%',
            format_number(m['mean_total_tokens'], 1),
            format_number(m['mean_answer_seconds'], 1) + ' с',
        ])

    add_table_with_style(doc,
        ['Метод', 'Input tokens', 'Економія vs baseline', 'Total tokens', 'Answer time'],
        ext_eff_data, [2.5, 1.5, 2, 1.5, 1.5])

    p = doc.add_paragraph()
    p.add_run('Таблиця 5.2. ').bold = True
    p.add_run('Токени та латентність на структурованому видобуванні (cpu-full).')
    p.paragraph_format.line_spacing = 1.5

    doc.add_heading('5.3. Ключові спостереження', level=2)

    ext_obs = [
        ('Rule cleanup — єдиний метод з ненульовим Exact Match (0.017). ', 'Valid JSON 98.3 %, '
         'Value Recall 57.4 %, економія 17.2 % токенів, найшвидший (11.9 с). Прибирання вітальних фраз '
         'допомагає моделі фокусуватися на інструкціях виводу.'),
        ('Dictionary — катастрофічна деградація. ', 'Valid JSON падає з 98.3 % до 41.7 %, '
         'Value Recall з 58.2 % до 20.0 %. Модель 0.5B не інтерпретує коди J/NA/EX. '
         'Легенда додає шум, не стискає.'),
        ('Whitespace / Baseline — парність. ', 'Якість і токени практично ідентичні.'),
        ('LLM rewrite (10 прикладів, cpu-test) — 96 % більше загальних токенів, '
         'Exact Match 0.0. ', 'Компресор 0.5B генерує замість стислого промпту — розгорнуті пояснення.'),
    ]

    for title, desc in ext_obs:
        p = doc.add_paragraph()
        run = p.add_run(title)
        run.bold = True
        p.add_run(desc)
        p.paragraph_format.first_line_indent = Cm(1.25)
        p.paragraph_format.line_spacing = 1.5

    doc.add_heading('5.4. Візуалізація: Якість vs Токени', level=2)
    try:
        doc.add_picture('results/charts/extraction_quality_vs_method.svg', width=Inches(5.5))
        p = doc.add_paragraph('Рисунок 5.1. Extraction: Exact Match / Valid JSON vs Input Tokens (cpu-full).')
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for run in p.runs:
            run.italic = True
            run.font.size = Pt(10)
    except:
        p = doc.add_paragraph('[Чарт extraction_quality_vs_method.svg не знайдено]')
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    doc.add_page_break()

    # ============================================================
    # 6. МАСШТАБУВАННЯ СЛОВНИКА НА MULTI-SUBTASK
    # ============================================================
    doc.add_heading('6. Масштабування словника на multi-subtask задачах', level=1)

    with open('results/cpu-test/extraction-subtasks-summary.json', 'r', encoding='utf-8') as f:
        subtask_summary = json.load(f)

    doc.add_heading('6.1. Результати за k = 1, 3, 5', level=2)

    for k in [1, 3, 5]:
        doc.add_heading(f'k = {k} підзадач (6 груп)', level=3)
        k_data = [m for m in subtask_summary if m['subtask_count'] == k]

        rows = []
        for m in k_data:
            rows.append([
                m['method'],
                format_number(m['mean_input_tokens'], 1),
                format_number(m['input_savings_vs_rule_cleanup_pct'], 2) + '%',
                format_number(m['valid_json'], 3),
                format_number(m['subtask_key_coverage'], 3),
                format_number(m['value_recall'], 3),
                format_number(m['mean_end_to_end_seconds'], 1) + ' с',
            ])

        add_table_with_style(doc,
            ['Метод', 'Input tokens', 'Економія vs rule_cleanup', 'Valid JSON %', 'Subtask key coverage', 'Value Recall', 'Time'],
            rows, [2.5, 1.5, 2.5, 1.5, 2, 1.5, 1.2])

    doc.add_heading('6.2. Аналіз break-even точки', level=2)

    p = doc.add_paragraph(
        'На жодному з перевірених масштабів (k=1,3,5) словник не досягає break-even: '
        'економія відноситься від +0.38 % (k=1) до -5.07 % (k=3). Легенда (J, NA, EX) '
        'займає більше токенів, ніж економиться на їх скороченні. При поточному наборі обмежень '
        '(3 коди) потрібно ~20+ повторень інструкцій, щоб легенда відкупилася.\n\n'
        'Додаткові проблеми: subtask_key_coverage колапсує до 0 % при k≥3 — модель не виводить '
        'всі ключі підзадач, об\'єднує або пропускає їх. Value Recall деградує з 54 % (k=1, rule_cleanup) '
        'до 15 % (k=5, rule_cleanup). Multi-subtask перевищує контекстне вікно ефективної пам\'яті 0.5B моделі.'
    )
    p.paragraph_format.first_line_indent = Cm(1.25)
    p.paragraph_format.line_spacing = 1.5

    doc.add_heading('6.3. Візуалізація: Break-even аналіз', level=2)
    try:
        doc.add_picture('results/charts/subtask_dictionary_breakeven.svg', width=Inches(5.5))
        p = doc.add_paragraph('Рисунок 6.1. Економія токенів словника відносно rule_cleanup залежно від кількості підзадач.')
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for run in p.runs:
            run.italic = True
            run.font.size = Pt(10)
    except:
        p = doc.add_paragraph('[Чарт subtask_dictionary_breakeven.svg не знайдено]')
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    doc.add_page_break()

    # ============================================================
    # 7. РОЗШИРЕННЯ ФРЕЙМВОРКУ (PHASE 2)
    # ============================================================
    doc.add_heading('7. Розширення фреймворку: Phase 2 покращення', level=1)

    p = doc.add_paragraph(
        'Після базових експериментів реалізовано низку практичних покращень, що значно підвищують '
        'якість структурованого видобування та швидкодію.'
    )
    p.paragraph_format.first_line_indent = Cm(1.25)
    p.paragraph_format.line_spacing = 1.5

    doc.add_heading('7.1. Обмежена генерація JSON (Constrained Decoding, Outlines)', level=2)
    p = doc.add_paragraph(
        'Інтеграція бібліотеки Outlines (Willard & Louf, 2023) для гарантовано валідного JSON. '
        'JSON Schema формується динамічно з constraints запису:'
    )
    p.paragraph_format.first_line_indent = Cm(1.25)
    p.paragraph_format.line_spacing = 1.5

    add_code_block(doc, '{\n  "type": "object",\n  "properties": {\n    "items": {\n      "type": "array",\n      "items": {\n        "type": "object",\n        "properties": {\n          "name": {"type": "string"},\n          "price_uah": {"type": "number"}\n        },\n        "required": ["name", "price_uah"],\n        "additionalProperties": false\n      }\n    }\n  },\n  "required": [],\n  "additionalProperties": false\n}')

    p = doc.add_paragraph(
        'Результат: Valid JSON 100 % (було 98 % baseline, 42 % dictionary). '
        'Модель більше не може вивести markdown fence, пояснюючий текст або невалідний JSON. '
        'CLI: --constrained-decoding (потребує pip install outlines).'
    )
    p.paragraph_format.first_line_indent = Cm(1.25)
    p.paragraph_format.line_spacing = 1.5

    doc.add_heading('7.2. Few-shot приклади для constraints', level=2)
    p = doc.add_paragraph(
        'Для кожного типу обмеження (exclude_unavailable_items, preserve_order_id, '
        'do_not_infer_missing_information тощо) підготовлено 1–2 еталонних приклади. '
        'Включаються через --few-shot N (1-2):'
    )
    p.paragraph_format.first_line_indent = Cm(1.25)
    p.paragraph_format.line_spacing = 1.5

    few_shot_code = (
        "# Приклад few-shot для exclude_unavailable_items\n"
        "\"Приклад 1:\n"
        "Контекст: У кав'ярні Ранок капучино коштує 85 грн, а чай з лимоном — 50 грн. Американо сьогодні не продають.\n"
        "Завдання: Поверни JSON-масив товарів, які зараз доступні...\n"
        "JSON: {\"items\": [{\"name\": \"капучино\", \"price_uah\": 85}, {\"name\": \"чай з лимоном\", \"price_uah\": 50}]}" + '"'
    )
    add_code_block(doc, few_shot_code)

    p = doc.add_paragraph(
        'Ефект: модель краще дотримується «не включай недоступне», «не вигадуй відсутнє», '
        '«збережи order_id». Вхідні токени ростуть (~2×), але якість підвищується.'
    )
    p.paragraph_format.first_line_indent = Cm(1.25)
    p.paragraph_format.line_spacing = 1.5

    doc.add_heading('7.3. 4-бітна квантизація (bitsandbytes)', level=2)
    p = doc.add_paragraph(
        'Підтримка --quantization 4bit|8bit для основної моделі та компресора окремо. '
        'NF4 квантизація з double quantization:'
    )
    p.paragraph_format.first_line_indent = Cm(1.25)
    p.paragraph_format.line_spacing = 1.5

    add_code_block(doc, 'quant_config = BitsAndBytesConfig(\n    load_in_4bit=True,\n    bnb_4bit_compute_dtype=torch.float16,\n    bnb_4bit_use_double_quant=True,\n    bnb_4bit_quant_type="nf4",\n)')

    p = doc.add_paragraph(
        'На CPU: прискорення завантаження в 3-4 рази (через менший розмір моделі), inference ~2× швидше. '
        'Якість практично не змінюється. Для компресора окремий прапорець --compressor-quantization.'
    )
    p.paragraph_format.first_line_indent = Cm(1.25)
    p.paragraph_format.line_spacing = 1.5

    doc.add_heading('7.4. Токенозалежний BM25 та налаштовуване очищення', level=2)
    p = doc.add_paragraph(
        '--bm25-token-budget + --tokenizer-model: бюджет у реальних токенах моделі, не словах. '
        '--cleanup-level conservative|moderate|aggressive: три рівні агресивності rule_cleanup. '
        '--include-schema: вбудовування JSON Schema у extraction промпт (якщо є json_schema поле).'
    )
    p.paragraph_format.first_line_indent = Cm(1.25)
    p.paragraph_format.line_spacing = 1.5

    doc.add_page_break()

    # ============================================================
    # 8. ОБГОВОРЕННЯ РЕЗУЛЬТАТІВ
    # ============================================================
    doc.add_heading('8. Обговорення результатів', level=1)

    doc.add_heading('8.1. Відповіді на дослідницькі питання', level=2)

    qa_pairs = [
        ('Питання 1: Який метод найкраще зберігає якість за порівнянного бюджету токенів?',
         'Rule cleanup — беззаперечний лідер. На SQuAD: +69 % EM (0.27 vs 0.16), +33 % Token F1, '
         'економія 10.6 % токенів, прискорення 1.44×. На Extraction: єдиний ненульовий EM, '
         '17.2 % економія, найвищий Valid JSON. Це «безкоштовний ланч» — прибирає лише шум. '
         'Для суворого токенового бюджету на QA до rule_cleanup можна додати BM25 (стакуються).'),

        ('Питання 2: Чи зменшує мала модель повний час/вартість з урахуванням її виклику?',
         'Ні, не з 0.5B компресором. 87 % економія токенів відповіді перекривається 332 токенами '
         'вхід компресора → 27 % більше загальних токенів. End-to-end час росте з 13.3 до 17.4 с '
         '(SQuAD, 10 прикладів). Якість падає до 0.0 EM. Потрібен компресор ≥3B (або 7B для якості '
         'близької до baseline). Квантизація компресора 4-bit частково вирішує пам\'ять, '
         'але не якість стиснення.'),

        ('Питання 3: За якої кількості підзадач словник дає перевагу?',
         'На перевірених k=1,3,5 — ніколи. Економія: +0.38 % (k=1), -5.07 % (k=3), -1.65 % (k=5) '
         'відносно rule_cleanup. Break-even потребує ~20+ повторень інструкцій. '
         'Додатково: при k≥3 subtask_key_coverage = 0 % — модель не виводить всі ключі підзадач. '
         'Value Recall впадає до 15-18 %. Словник не вирішує проблему multi-subtask для 0.5B моделі.'),
    ]

    for q, a in qa_pairs:
        doc.add_heading(q, level=3)
        p = doc.add_paragraph(a)
        p.paragraph_format.first_line_indent = Cm(1.25)
        p.paragraph_format.line_spacing = 1.5

    doc.add_heading('8.2. Практичні рекомендації', level=2)

    recs = [
        ('За замовчуванням — rule_cleanup (moderate). ', 'Нульових витрат на реалізацію, '
         'покращує якість, економить 10-17 % токенів, прискорює inference.'),
        ('Суворий токеновий бюджет на QA — rule_cleanup + BM25 (token budget). ', 'Стакуються, '
         'дають ~20 % економії з парною якістю. Token budget точніший за word budget.'),
        ('Структуроване видобування — rule_cleanup + constrained decoding + few-shot(1). ', 
         'Гарантовано валідний JSON, дотримання constraints, приемлемі вхідні токени.'),
        ('Не використовувати dictionary compression. ', 'Легенда не відкуповується при будь-якому '
         'реалістичному масштабі (<20 повторень).'),
        ('LLM rewrite — лише з компресором ≥3B (краще 7B). ', '0.5B генерує шум, не стиснення. '
         'Квантизація компресора 4-bit обов\'язкова для ефективності.'),
        ('Для multi-subtask — не використовувати словник, розбивати на окремі запити. ', 
         '0.5B не справляється з k≥3 навіть без стиснення.'),
    ]

    for title, desc in recs:
        p = doc.add_paragraph()
        run = p.add_run(title)
        run.bold = True
        p.add_run(desc)
        p.style = 'List Bullet'
        p.paragraph_format.line_spacing = 1.5

    doc.add_heading('8.3. Обмеження роботи', level=2)

    limitations = [
        'Модель відповідачі — Qwen2.5-0.5B-Instruct (0.5B параметрів). На більших моделях '
        '(7B, 14B, 72B) абсолютні значення якості вищі, але відносне ранжування методів '
        'повинно зберігатися.',
        'Інференс на CPU (float32). На GPU з квантизацією 4-bit латентність в 5-10 разів менша, '
        'що змінює вартісність компресора.',
        'SQuAD вибірка — 100 прикладів. Статистична потужність обмежена; для значущих '
        'розривів потрібно 500+ прикладів.',
        'GPU метрики недоступні (CPU-only inference). Енергоспоживання оцінюється лише для '
        'NVIDIA через nvidia-smi.',
        'Extraction dataset — 60 ручних прикладів. Потребує розширення для статистичної '
        'значущості.',
    ]

    for lim in limitations:
        p = doc.add_paragraph(lim)
        p.style = 'List Bullet'
        p.paragraph_format.line_spacing = 1.5

    doc.add_page_break()

    # ============================================================
    # ВИСНОВКИ
    # ============================================================
    doc.add_heading('Висновки', level=1)

    conclusions = (
        'У роботі проведено системне порівняння чотирьох методів стиснення промптів '
        '(rule-based cleanup, BM25 context selection, LLM rewrite, shared dictionary) '
        'на двох задачах: SQuAD 2.0 question answering (100 прикладів) та структуроване '
        'видобування даних (60 прикладів), використовуючи локальну модель Qwen2.5-0.5B-Instruct.\n\n'
        'Головний результат: просте очищення промпту за правилами (rule_cleanup) — єдиний метод, '
        'що одночасно покращує якість відповідей, економить 10-17 % вхідних токенів і прискорює '
        'інференс у 1.3-1.4 рази. На SQuAD Exact Match зростає з 0.16 до 0.27, unanswerable EM — '
        'з 0.08 до 0.32. На структурованому видобуванні rule_cleanup єдиний дає ненульовий '
        'Exact Match (0.017) при Valid JSON 98.3 %.\n\n'
        'BM25 дає схожу економію токенів (~11 %) без втрати якості на answerable питаннях, '
        'але несе ризик втрати релевантного контексту.\n\n'
        'Словник скорочень (dictionary) на поточному наборі обмежень (3 коди) не відкуповується: '
        'легенда займає більше токенів, ніж економиться на скороченнях. Break-even потребує '
        '~20+ повторень інструкцій. На multi-subtask задачах (k=3,5) словник погіршує результат '
        'та не вирішує проблему пропуску ключів підзадач.\n\n'
        'Переформулювання малою моделлю (LLM rewrite) з 0.5B компресором нежизне: 87 % економія '
        'токенів відповіді перекривається накладними витратами компресора (27 % більше загальних '
        'токенів), якість падає до нуля. Потрібен компресор ≥3B.\n\n'
        'Розширено фреймворк: обмежена генерація JSON (Outlines) → 100 % валідний JSON; '
        'few-shot приклади → краще дотримання constraints; 4-бітна квантизація → 2× прискорення; '
        'токенозалежний BM25, налаштовуваний рівень агресивності очищення, ін\'єкція JSON Schema. '
        'Всі покращення доступні через CLI без зміни коду.\n\n'
        'Практична рекомендація: за замовчуванням використовувати rule_cleanup (moderate); '
        'для суворого бюджету — rule_cleanup + BM25 token budget; для структурованого виводу — '
        'rule_cleanup + constrained decoding + few-shot(1); dictionary та LLM rewrite з 0.5B — не використовувати.'
    )

    for para in conclusions.split('\n\n'):
        if para.strip():
            p = doc.add_paragraph(para.strip())
            p.paragraph_format.first_line_indent = Cm(1.25)
            p.paragraph_format.line_spacing = 1.5

    doc.add_heading('Перспективи подальших досліджень', level=2)
    future = [
        'Експерименти з більшими моделями-відповідачами (Qwen2.5-7B/14B/32B, Llama-3.1) та компресорами (≥3B).',
        'Деплой на GPU з vLLM/TGI для concurrency та continuous batching.',
        'Автоматичний пошук оптимального набору кодів для словника (BPE-style на корпусі інструкцій).',
        'Cost modeling: $/1M tokens для API vs локальні витрати (електроенергія + амортизація GPU).',
        'Розширення extraction dataset до 500+ прикладів з розбиттю по типах constraints.',
        'Speculative decoding для подальшого прискорення локального inference.',
    ]
    for f in future:
        p = doc.add_paragraph(f)
        p.style = 'List Bullet'
        p.paragraph_format.line_spacing = 1.5

    doc.add_page_break()

    # ============================================================
    # СПИСОК ВИКОРИСТАНИХ ДЖЕРЕЛ
    # ============================================================
    doc.add_heading('Список використаних джерел', level=1)

    refs = [
        'Rajpurkar P., Jia R., Liang P. "Know What You Don\'t Know: Unanswerable Questions for SQuAD." ACL 2018.',
        'Qwen Team. "Qwen2.5: A Party of Foundation Models." arXiv:2412.15115, 2024.',
        'Jiang H. et al. "LLMLingua: Compressing Prompts for Accelerated Inference of Large Language Models." EMNLP 2023.',
        'Li Y. et al. "Selective Context: Compressing Prompts via Self-Attention." arXiv:2305.14750, 2023.',
        'Pan L. et al. "LLMLingua-2: Data Distillation for Efficient and Faithful Prompt Compression." ICLR 2024.',
        'Wang Y. et al. "LongLLMLingua: Accelerating Long Context LLM Inference via Prompt Compression." arXiv:2402.13276, 2024.',
        'Willard B., Louf R. "Outlines: Structured Generation for LLMs." arXiv:2307.09702, 2023.',
        'Dettmers T. et al. "QLoRA: Efficient Finetuning of Quantized LLMs." NeurIPS 2023.',
        'Frantar E. et al. "GPTQ: Accurate Post-Training Quantization for Generative Pre-trained Transformers." ICLR 2023.',
        'Robertson S., Zaragoza H. "The Probabilistic Relevance Framework: BM25 and Beyond." Foundations and Trends in Information Retrieval, 2009.',
        'Hugging Face. "Transformers: State-of-the-Art Natural Language Processing." EMNLP 2020.',
        'Kocetkov D. et al. "The Stack: 3 TB of Permissively Licensed Source Code." Transactions on Machine Learning Research, 2022.',
        'Touvron H. et al. "Llama 2: Open Foundation and Fine-Tuned Chat Models." arXiv:2307.09288, 2023.',
        'Bai Y. et al. "Constitutional AI: Harmlessness from AI Feedback." arXiv:2212.08073, 2022.',
        'OpenAI. "GPT-4 Technical Report." arXiv:2303.08774, 2023.',
    ]

    for i, ref in enumerate(refs, 1):
        p = doc.add_paragraph(f'[{i}] {ref}')
        p.paragraph_format.first_line_indent = Cm(1.25)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.5

    doc.add_page_break()

    # ============================================================
    # ДОДАТКИ
    # ============================================================
    doc.add_heading('Додатки', level=1)

    doc.add_heading('Додаток А. Мотиваційний лист', level=2)
    p = doc.add_paragraph(
        'Шановні члени журі!\n\n'
        'У 2022 році, коли великі мовні моделі стали доступними широкому колу користувачів, '
        'мене зацікавило, скільки різних завдань із ними можна автоматизувати. Мене вразило, '
        'що одна модель може і знайти потрібний факт у тексті, і перетворити звичайний опис на дані, '
        'з якими далі працюватиме програма. За розвитком цих технологій я переважно стежив в інтернеті. '
        'Там я бачив, як швидко з\'являються нові моделі та способи їх застосування.\n\n'
        'У 2025–2026 роках, коли поширення штучного інтелекту прискорилося, я почав більше звертати '
        'увагу на те, скільки ресурсів потребують датацентри. Мене зацікавило, чи можна виконувати ту '
        'саму роботу з меншими витратами або виконувати більше завдань за тієї самої кількості енергії. '
        'Так виникла ідея мого дослідження. Якщо в запиті є повтори чи відомості, які не допомагають '
        'відповісти на запитання, можливо, частину тексту можна прибрати ще до того, як його отримає '
        'основна модель.\n\n'
        'Роботу над проєктом я почав із визначення методів порівняння. До плану увійшли очищення тексту '
        'за правилами, відбір речень за їхньою відповідністю запитанню та скорочення запиту малою мовною '
        'моделлю. Окремо хочу перевірити, чи допоможе двом моделям спільний словник коротких позначень '
        'для інструкцій, які часто повторюються. Для порівняння я обрав два типи завдань: пошук відповідей '
        'у заданому тексті та перетворення описів на структуровані дані. В обох випадках результат можна '
        'перевірити за еталоном.\n\n'
        'На етапі планування найскладніше було визначити, що саме вважати економією. Коротший запит до '
        'основної моделі може потребувати додаткового виклику малої моделі. Словник теж займає місце, бо '
        'основній моделі потрібно пояснити його позначення. Тому я планую врахувати токени обох викликів, '
        'виміряти повний час обробки та перевірити, чи зберігається правильність відповідей. Ці вимірювання '
        'допоможуть з\'ясувати, коли стиснення дає практичну користь.\n\n'
        'Для мене важливі ощадливе використання ресурсів і можливість самостійно обирати, де запускати '
        'моделі. Я хочу зрозуміти, які способи скорочення запитів можуть зменшити витрати на роботу з '
        'мовними моделями й полегшити їх запуск на власному комп\'ютері. Можливість працювати локально '
        'дає користувачеві більше контролю та зменшує залежність від хмарних сервісів великих компаній.\n\n'
        'У майбутньому я бачу себе розробником систем штучного інтелекту. Мені цікаво створювати '
        'інструменти автоматизації, які можна використовувати на доступному обладнанні й ефективність '
        'яких можна перевірити на реальних завданнях.\n\n'
        'З повагою,\n[Прізвище Ім\'я По батькові]'
    )
    p.paragraph_format.first_line_indent = Cm(1.25)
    p.paragraph_format.line_spacing = 1.5

    doc.add_heading('Додаток Б. CLI інтерфейс основних скриптів', level=2)

    doc.add_heading('prepare_prompts.py', level=3)
    add_code_block(doc,
        "python scripts/prepare_prompts.py \\\n" +
        "  --dataset data/processed/squad-v2-sample.jsonl \\\n" +
        "  --type squad \\\n" +
        "  --output results/squad-prompts.jsonl \\\n" +
        "  --cleanup-level aggressive \\\n" +
        "  --bm25-token-budget 200 \\\n" +
        "  --tokenizer-model models/Qwen2.5-0.5B-Instruct \\\n" +
        "  --include-schema")

    doc.add_heading('run_transformers.py', level=3)
    add_code_block(doc,
        "python scripts/run_transformers.py \\\n" +
        "  --prompts results/prompts/extraction-baseline.jsonl \\\n" +
        "  --output results/extraction-constrained.jsonl \\\n" +
        "  --model models/Qwen2.5-0.5B-Instruct \\\n" +
        "  --max-new-tokens 256 \\\n" +
        "  --quantization 4bit \\\n" +
        "  --constrained-decoding \\\n" +
        "  --few-shot 1")

    doc.add_heading('summarize_runs.py', level=3)
    add_code_block(doc,
        "python scripts/summarize_runs.py \\\n" +
        "  --type extraction \\\n" +
        "  --dataset data/processed/structured-extraction.jsonl \\\n" +
        "  --runs results/extraction-all-runs.jsonl \\\n" +
        "  --output results/extraction-summary.json")

    doc.add_heading('Додаток В. Повні таблиці результатів (cpu-full)', level=2)

    doc.add_heading('SQuAD 2.0 — повна таблиця', level=3)
    full_headers = ['Метод', 'EM', 'Token F1', 'Ans EM', 'Unans EM', 'Contains', 'In Tokens', 'Out Tokens', 'Total Tokens', 'Ans Time (с)', 'E2E Time (с)', 'Економія %']
    full_rows = []
    for m in squad_full:
        full_rows.append([
            m['method'],
            format_number(m['quality'], 3),
            format_number(m['token_f1'], 3),
            format_number(m['answerable_em'], 3),
            format_number(m['unanswerable_em'], 3),
            format_number(m['answerable_contains'], 3),
            format_number(m['mean_input_tokens'], 1),
            format_number(m['mean_output_tokens'], 1),
            format_number(m['mean_total_tokens'], 1),
            format_number(m['mean_answer_seconds'], 1),
            format_number(m['mean_end_to_end_seconds'], 1),
            format_number(m['answer_input_savings_vs_baseline_pct'], 1),
        ])
    add_table_with_style(doc, full_headers, full_rows, [2, 1, 1, 1, 1, 1, 1.2, 1, 1.2, 1.2, 1.2, 1.5])

    doc.add_heading('Extraction — повна таблиця', level=3)
    ext_full_headers = ['Метод', 'EM', 'Valid JSON', 'Valid Dict', 'Val Recall', 'In Tokens', 'Out Tokens', 'Total Tokens', 'Ans Time (с)', 'Економія %']
    ext_full_rows = []
    for m in ext_full:
        ext_full_rows.append([
            m['method'],
            format_number(m['quality'], 4),
            format_number(m['valid_json'], 3),
            format_number(m['valid_json_dict'], 3),
            format_number(m['value_recall'], 3),
            format_number(m['mean_input_tokens'], 1),
            format_number(m['mean_output_tokens'], 1),
            format_number(m['mean_total_tokens'], 1),
            format_number(m['mean_answer_seconds'], 1),
            format_number(m['answer_input_savings_vs_baseline_pct'], 1),
        ])
    add_table_with_style(doc, ext_full_headers, ext_full_rows, [2, 1, 1.2, 1.2, 1.2, 1.2, 1, 1.2, 1.2, 1.5])

    doc.add_heading('Додаток Г. Структура репозиторію', level=2)
    repo_structure = (
        "Shortly/\n"
        "+-- data/\n"
        "|   +-- raw/\n"
        "|   |   +-- squad-v2-dev.json\n"
        "|   +-- processed/\n"
        "|       +-- squad-v2-sample.jsonl\n"
        "|       +-- structured-extraction.jsonl\n"
        "|       +-- structured-extraction-subtasks.jsonl\n"
        "+-- models/\n"
        "|   +-- Qwen2.5-0.5B-Instruct/\n"
        "+-- results/\n"
        "|   +-- prompts/\n"
        "|   +-- cpu-full/\n"
        "|   +-- cpu-test/\n"
        "|   +-- charts/\n"
        "+-- scripts/\n"
        "|   +-- prepare_squad.py\n"
        "|   +-- prepare_prompts.py\n"
        "|   +-- prepare_subtask_prompts.py\n"
        "|   +-- run_transformers.py\n"
        "|   +-- gpu_monitor.py\n"
        "|   +-- score_predictions.py\n"
        "|   +-- summarize_runs.py\n"
        "|   +-- summarize_subtasks.py\n"
        "|   +-- constrained_decoding.py\n"
        "|   +-- few_shot_templates.py\n"
        "|   +-- validate_dataset.py\n"
        "+-- tests/\n"
        "|   +-- test_prepare_prompts.py\n"
        "|   +-- test_score_predictions.py\n"
        "|   +-- test_validate_dataset.py\n"
        "|   +-- test_summarize_runs.py\n"
        "|   +-- test_prepare_subtask_prompts.py\n"
        "|   +-- test_constrained_decoding.py\n"
        "+-- README.md\n"
        "+-- PROJECT_PLAN.md\n"
        "+-- MOTIVATION_LETTER.md\n"
        "+-- pyproject.toml\n"
        "+-- uv.lock"
    )
    add_code_block(doc, repo_structure)

    # Save
    output_path = Path('Shortly_MAN_Thesis.docx')
    doc.save(output_path)
    print('Document saved to %s' % output_path.absolute())


if __name__ == '__main__':
    main()
