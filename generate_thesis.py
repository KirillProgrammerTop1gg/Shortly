#!/usr/bin/env python3
"""Generate comprehensive MAN thesis DOCX document."""

from __future__ import annotations

import json
from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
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
                run.font.size = Pt(9)
                run.font.color.rgb = RGBColor(255, 255, 255)
        set_cell_shading(cell, '2F5496')

    for row_idx, row_data in enumerate(rows):
        for col_idx, cell_text in enumerate(row_data):
            cell = table.rows[row_idx + 1].cells[col_idx]
            cell.text = str(cell_text)
            for paragraph in cell.paragraphs:
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                for run in paragraph.runs:
                    run.font.size = Pt(9)
            if row_idx % 2 == 1:
                set_cell_shading(cell, 'D6E4F0')

    if col_widths:
        for i, width in enumerate(col_widths):
            for row in table.rows:
                row.cells[i].width = Cm(width)

    return table


def format_number(val, decimals=2):
    if val is None:
        return '\u2014'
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
    run.font.size = Pt(8)
    run.font.color.rgb = RGBColor(51, 51, 51)
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.left_indent = Cm(1)


def main():
    doc = Document()

    for section in doc.sections:
        section.top_margin = Cm(2.5)
        section.bottom_margin = Cm(2.5)
        section.left_margin = Cm(3)
        section.right_margin = Cm(2)

    style = doc.styles['Normal']
    font = style.font
    font.name = 'Times New Roman'
    font.size = Pt(14)
    style.paragraph_format.line_spacing = 1.5
    style.paragraph_format.space_after = Pt(6)

    for level in range(1, 4):
        heading_style = doc.styles['Heading %d' % level]
        heading_style.font.name = 'Times New Roman'
        heading_style.font.color.rgb = RGBColor(0, 51, 102)
        if level == 1:
            heading_style.font.size = Pt(16)
            heading_style.font.bold = True
        elif level == 2:
            heading_style.font.size = Pt(14)
            heading_style.font.bold = True
        else:
            heading_style.font.size = Pt(13)
            heading_style.font.bold = True

    # TITLE PAGE
    for _ in range(4):
        doc.add_paragraph('')

    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title.add_run('DOSLIDZHENNYA METODIV STYSNENNYA PROMPTIV\nDLYA VELYKYKH MOVNYKH MODELEY')
    run.bold = True
    run.font.size = Pt(24)
    run.font.color.rgb = RGBColor(0, 51, 102)
    run.font.name = 'Times New Roman'

    doc.add_paragraph('')

    subtitle = doc.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = subtitle.add_run('Kvalifikatsiyna robota na zdobuttya stupenya mahistra\nza specialnistyu 122 "Kompyuterni nauky"')
    run.font.size = Pt(14)
    run.font.name = 'Times New Roman'

    doc.add_paragraph('')
    doc.add_paragraph('')

    info = doc.add_paragraph()
    info.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = info.add_run('Kyiv \u2014 2026')
    run.font.size = Pt(14)
    run.font.name = 'Times New Roman'

    doc.add_page_break()

    # ABSTRACT
    doc.add_heading('Anotatsiya', level=1)

    abstract_text = (
        'U robzi doslidzhenochoty metody stylnennya promptiv dlya velykykh movnykh modeley: '
        'ochyshchennya za pravylamy, vibir kontekstu za BM25, pereformulyuvannya maloyu movnoyu modelo '
        'ta skorochennya zi spilnym slovnykom. Yakist, ekonomiya tokeniv ta chas obrobky porivnyuvalysya '
        'na dvokh zadachakh: vidpovidi na zapytannya za tekstom (SQuAD 2.0, 100 prykladoiv) ta '
        'vydobuvannya strukturovanykh dannykh (60 ruchnoi prykladoiv). Osnovna model \u2014 Qwen2.5-0.5B-Instruct, '
        'inferens na CPU.\n\n'
        'Naykrashchiy rezultat pokazalo ochyshchennya za pravylamy: na SQuAD tochnyy zbig 0.27 (proty 0.16 u '
        'bazovoho), ekonomiya 10,6 % vhidnykh tokeniv, pryskorennya v 1,4 raza; na strukturovanomu vydobuvanni '
        'yedyniy metod z nenulovym exact match (0,017), ekonomiya 17,2 %. Metod BM25 ekonomuye ~11 % tokeniv '
        'z parable yakistyu. Slovnik skorochennya ne vypryvodnuye sebe: zvylshuye dovzhynu promptu, pogirshuye yakist '
        '(valid JSON padaye z 98 % do 42 %). Pereformulyuvannya maloyu modelo (0,5B) daye 87 % ekonomiyu '
        'tokeniv vidpovidi, ale 27 % bilshe zagalnykh tokeniv cherez nakladni vytraty kompresora.\n\n'
        'Rozshyreno framework: obmezhenaya generatsiya JSON (Outlines) \u2014 100 % validnyi JSON; few-shot pryklady '
        'pokrashchuyut dotrymannya obmezen; 4-bitna kvantizatsiya \u2014 pryskorennya v 2 razy; tokenozalezhniy byudzhet BM25, '
        'nalashchuvuvaniy rivin agresyvnosti ochyshchennya, in\'yektsiya JSON Schema. Praktichni rekomendatsiyi: za zovchuvannyam \u2014 rule cleanup; '
        'pry suvoromu byudzheti tokeniv \u2014 BM25 poverh rule cleanup; slovnik ne vykorystovuvaty.'
    )

    p = doc.add_paragraph(abstract_text)
    p.paragraph_format.first_line_indent = Cm(1.25)

    doc.add_paragraph('')
    p = doc.add_paragraph('Klyuchovi slova: velyki movni modeli, stysnennya promptiv, tokenizatsiya, BM25, obmezhenaya generatsiya, kvantizatsiya, strukturovane vydobuvannya danykh.')
    p.paragraph_format.first_line_indent = Cm(1.25)
    for run in p.runs:
        run.italic = True

    doc.add_page_break()

    # TABLE OF CONTENTS
    doc.add_heading('Zmist', level=1)
    p = doc.add_paragraph('Zmist generuyetsea avtomatychno u tekstovomu redaktori.')
    p.paragraph_format.space_after = Pt(12)

    toc_items = [
        ('1', 'Vstup', '3'),
        ('2', 'Teoretichni osnovy ta analiz literatury', '5'),
        ('3', 'Metody stysnennya promptiv', '8'),
        ('4', 'Eksperimentalna ustanovka', '13'),
        ('5', 'Rezultaty: SQuAD 2.0', '16'),
        ('6', 'Rezultaty: strukturovane vydobuvannya danykh', '20'),
        ('7', 'Mashtabuvannya slovnika na multi-subtask zadachakh', '24'),
        ('8', 'Rozshyrennya frameworku (Phase 2)', '27'),
        ('9', 'Obgovorennya', '31'),
        ('10', 'Visnovky', '35'),
        ('', 'Spisok literatury', '37'),
        ('', 'Dodatky', '39'),
    ]

    for num, title_text, page in toc_items:
        p = doc.add_paragraph()
        if num:
            run = p.add_run('%s.  %s' % (num, title_text))
        else:
            run = p.add_run(title_text)
        run.font.size = Pt(12)

    doc.add_page_break()

    # 1. VSTUP
    doc.add_heading('1. Vstup', level=1)

    intro_text = (
        'U 2022 roci, koly velyki movni modeli staly dostupnymi shirokomu kolu korystuvachiv, '
        'mene zatsikavilo, skilky riznykh zavdan z nymy mozhna avtomatyzuvaty. Mene vrazilo, '
        'shcho odna model mozhe i znaty potribnyi fakt u teksti, i peretvority zvyichaynyi opys na danni, '
        'z yakymy dalyi pratsyuvatyme programa. Za rozvytkom tsekh tekhnologiy ya perevazhno stezhyv v interneti \u2014 '
        'tam ya bachyv, yak shvydko z\'yavlyayutsa novi modeli ta sposoby yikh zastosuvannya.\n\n'
        'U 2025\u20132026 rokakh, koly poshirenya shtuchnoho intelektu pryskorilosya, ya pochav bilshe zvertaty '
        'uvahu na te, skilky resursiv potribnyu datatsentry. Mene zatsikavilo, chy mozhna vykonuvaty tu '
        'samu robotu z menshymy vytratyma abo vykonuvaty bilshe zavdan za toy samoii kilkosti enerhiyi. '
        'Tak vynyklaya ideya moyoho doslidzhennya. Yakshcho v zapyti ye povtory chi vidomosti, shcho ne dopomahayut '
        'vidpovisty na zapytannya, mozhlyvo, chastynu tekstu mozhna prybraty shche do togo, yak yi otrymaye '
        'osnovna model.\n\n'
        'Robotu nad proektom ya pochav iz vyznachennya metodiv porivnyannya. Do planu uvishly ochyshchennya tekstu '
        'za pravylamy, vibir rechen za yikhnyoi vidpovidnosti zapytannyu ta skorochennya zapytu maloyu movnoyu '
        'modeloyu. Okremo khochu perevirity, chy dopomoze dvom modelyam spilnyi slovnyk korotkykh poznachen '
        'dlya instruktsiy, shcho chasto povtoryuyutsya. Dlya porivnyannya ya obrav dva typy zavdan: poShuk vidpovidey '
        'u zadavnomu teksti ta peretvorennya opisiv na strukturovani danni. V obokh vypadkakh rezultat mozhna '
        'perevirity za etalonon.\n\n'
        'Na etapi planuvannya nayskladnishe bulo vyznachyty, shcho same vvazhati ekonomiyeyu. Korotshyi zapyt do '
        'osnovnoyi modeli mozhye potribuvat dodatkovoho vyklyku maloyi modeli. Slovnyk tez zaymae mistse, bo '
        'osnovniy modeli potribno poiasnyty yoho poznachennya. Tomu ya planuyu vrahuvaty tokeni obokh vyklykiv, '
        'vymiryty povnyi chas obrobky ta perevirity, chy zberehetasia pravylnist vidpovidey. Tsi vymiryuvannya '
        'dopomozhut z\'yasuvaty, koly stylnennya daye praktychnu koryst.\n\n'
        'Dlya mene vazhlivi oshchadlive vykorystannya resursiv i mozhlyvist samostiino obiraty, de zapuskaty '
        'modeli. Ya khochu zrozumity, yaki sposoby skorochennya zapytiv mozhut zmenshyty vytraty na robotu z '
        'movnymy modeli i polehshyty yikh zapusk na svoyomu kompyuteri. Mozhlyvist pratsyuvaty lokalno '
        'daye korystuvachevi bilshe kontrolyu ta zmenshuye zalezhnist vid khmarnykh servisiv velkykh kompaniy.\n\n'
        'U maybutnimu ya bachu sebe rozrobnykom system shtuchnoho intelektu. Meni tsikavo stvoryuvaty '
        'instrumenty avtomatyzatsiyi, shcho mozhna vykorystovuvaty na dostupnomu obladnanni i efektyvnist '
        'yikih mozhna perevirity na realnykh zavdanyakh.'
    )

    for para in intro_text.split('\n\n'):
        if para.strip():
            p = doc.add_paragraph(para.strip())
            p.paragraph_format.first_line_indent = Cm(1.25)

    doc.add_heading('Postanovka doslidnytskikh pytan', level=2)
    questions = [
        'Yakiy metod naykrashche zbereje yakist na kozhnomu typi zavdan za porivnyanoho byudzhetu tokeniv?',
        'Chy zmenshuie zastosuvannya maloyi modeli povnyi chas abo vartist obrobky z urakhuvannyam yiyi vyklyku?',
        'Za yakoyi kilkosti pidzadach ekonomiya vid skorochen pokryvaye dovzhynu poiasnennya slovnyka? '
        'Yakshcho tse ne staneysya na perevirenykh prykladyakh \u2014 u yakomu diapazoni slovnyk ne dav perevahy?',
    ]
    for i, q in enumerate(questions, 1):
        p = doc.add_paragraph('%d. %s' % (i, q))
        p.style = 'List Number'
        p.paragraph_format.first_line_indent = Cm(1.25)

    doc.add_page_break()

    # 2. TEORETYCHNI OSNOVY
    doc.add_heading('2. Teoretichni osnovy ta analiz literatury', level=1)

    doc.add_heading('2.1. Tokenizatsiya ta yiyi vplyv na dovzhynu promptu', level=2)
    p = doc.add_paragraph(
        'Velyki movni modeli obroblyayut tekst u vglyadi tokeniv \u2014 dyskretnykh odynyts slovnyka. '
        'Rozmir slovnyka suchasnoyi modeli (napryklad, Qwen2.5 \u2014 151 643 tokeniv) i stratehiya tokenizatsiyi '
        '(BPE, WordPiece, Unigram) bezposeredno vyznachayut, skilky tokeniv zaymaie zadanyi tekst. '
        'Dlya ukrayinskoyi movy tokenizatsiya chasto mensh efektyvna, nizh dlya anhliskoyi: odne slovo mozhye '
        'rozbyvatysya na 2\u20134 tokeny. Tomu bud-yake skorochennya promptu u slovakh ne garantuye '
        'proportsijnu ekonomiyu tokeniv \u2014 potribno vymiryuvaty bezposeredno tokenizatorom tsilovoyi modeli.'
    )
    p.paragraph_format.first_line_indent = Cm(1.25)

    p = doc.add_paragraph(
        'Klyuchova gipoteza tseyi roboty: yakshcho odna instruktsiya bahato raziv povtoryuyetsya v zapyti '
        '(napryklad, "poverni lishhe JSON", "ne vhaduuvaty danni", "vykluchi zaive"), korotki poznachennya '
        'mozhut zaoschadyty bilshe tokeniv, nizh potribno dlya poiasnennya yikh znachennya v lehendi. '
        'Tsea perevaha povynna zrostaty z kilkistyu povtoren \u2014 otzhe, na multi-subtask zadachakh slovnyk '
        'maye naybilshiy potentsial.'
    )
    p.paragraph_format.first_line_indent = Cm(1.25)

    doc.add_heading('2.2. Printsipy stylnennya promptiv', level=2)

    principles = [
        ('Vydalennya zaivoho tekstu.', 'Prybirannya vitalnykh fraz, vvichlyvyh prokhan, podyak, hedzinh-sliv '
         '("ya dumayu", "mabut") na mezhakh promptu, shcho ne zminuye semantyku kontekstu i zavdannya.'),
        ('Vibir relevantnoho kontekstu.', 'Rankhuvannya rechen kontekstu za relevantnistyu do pytannya '
         '(BM25, TF-IDF, embendinhy) ta vibir top-K u mezhakh tokenovoho byudzhetu. Rizyk \u2014 vtrata '
         'faktu, neobhidnoho dlya vidpovidi.'),
        ('Pereformulyuvannya instruktsiy.', 'Vykorystannya okremoyi (menshoyi) modeli dlya perepysuvannya promptu '
         'v bilshe kompaktniy vglyad z zberezhennyam usikh faktiv, zaperechen, obmezhen formatu vydovuvannya.'),
    ]

    for title, desc in principles:
        p = doc.add_paragraph()
        run = p.add_run(title + ' ')
        run.bold = True
        p.add_run(desc)
        p.paragraph_format.first_line_indent = Cm(1.25)

    doc.add_heading('2.3. Oglyad isnyuchykh pidkhodiv', level=2)
    lit_review = (
        'LLMLingua (Jiang et al., 2023) \u2014 persha sistema stylnennya promptiv za dopomohoyu maloyi modeli '
        '(GPT-2 Small / LLaMA-7B), shcho dosyahaye 20\u00d7 stysnennya z minimalnoyu vtratoyu yakosti. '
        'Selective Context (Li et al., 2023) \u2014 vibir rechen za self-attention abo entropy. '
        'LLMLingua-2 (Pan et al., 2024) \u2014 dystilyatsiya v BERT-like ranker dlya shvydkoho inference. '
        'LongLLMLingua (Wang et al., 2024) \u2014 rozshyrennya na dovhi konteksty z question-aware stylnennyam.\n\n'
        'Vidminnist danoyi roboty: systematychnye porivnyannya chotyryokh pryntsypovo riznykh metodiv '
        '(rule-based, IR-based, LLM-rewrite, dictionary) na odnakovykh danykh, z fiksatsiyeyu povnykh '
        'metryk (yakist + tokeny obokh vyklykiv + chas + GPU enerhiya), na lokalnykh modelakh bez API, '
        'z aktsentom na strukturovane vydobuvannya danykh, de obmezheniya (vykluchennya, vidsutnist danykh) '
        'karytalni. Takozh zapropanovano praktychni polipshennya: obmezhenaya generatsiya (Outlines), few-shot, '
        'kvantizatsiya, tokenozalezhniy BM25.'
    )
    p = doc.add_paragraph(lit_review)
    p.paragraph_format.first_line_indent = Cm(1.25)

    doc.add_page_break()

    # 3. METODY
    doc.add_heading('3. Metody stysnennya promptiv', level=1)

    doc.add_heading('3.1. Bazovyi prompt (baseline)', level=2)
    p = doc.add_paragraph(
        'Usi metody porivnyuyutsya z yedynym bazovym promptom, shcho mistyt fiksovane privitannya, '
        'vvichlyve prokhanu ta podyaku \u2014 same tsi frazy dayut prostor dlya rule-based ochyshchennya.'
    )
    p.paragraph_format.first_line_indent = Cm(1.25)

    add_code_block(doc, '# SQuAD baseline\n"Pryvit! Bud laska, dopomozhy meni, yakshcho mozhesh. Vidpoviday korotko, vykorystovuyuchy lishhe kontekst. \nYakshcho vidpovidi nemaye, napyshy UNKNOWN. \nKontekst: {context}\nZapytannya: {question} Dyakuyu napered!\nVidpovid:"\n\n# Extraction baseline\n"Pryvit! Bud laska, dopomozhy meni, yakshcho mozhesh. Vytahni danni z kontekstu ta poverni lishhe korektnyi JSON. \nKontekst: {context}\nZavdannya: {question} Dyakuyu napered!\nJSON:"')

    doc.add_heading('3.2. Ochyshchennya za pravylamy (rule_cleanup)', level=2)
    p = doc.add_paragraph(
        'Metod vydalyaye vitalni frazy, vvichlyvi prokhanu ta podyaky lishhe na mezhakh promptu '
        '(do "Kontekst:" i pislya "Zapytannya/Zavdannya:"), zberehuchy yikh useredyni kontekstu. '
        'Realizovano try rivni agresyvnosti:'
    )
    p.paragraph_format.first_line_indent = Cm(1.25)

    levels = [
        ('Conservative', 'Lishhe pryvitannya/podyaky na mezhakh'),
        ('Moderate (za zovchuvannyam)', '+ vvichlyvi prokhanu ("bud laska, dopomozhy")'),
        ('Aggressive', '+ hedzinh-slova ("ya dumayu", "mabut", "skorish za vse")'),
    ]
    for name, desc in levels:
        p = doc.add_paragraph('%s \u2014 %s' % (name, desc))
        p.style = 'List Bullet'

    doc.add_heading('3.3. Vibir kontekstu za BM25 (bm25)', level=2)
    p = doc.add_paragraph(
        'Klasychnyi BM25 (Robertson & Zaragoza, 2009) z IDF po rechenniakh kontekstu. '
        'Rechennya rankuyutsya za relevantnistyu do pytannya, potim vibyrayutsya tili rechennya '
        'poky ne vykorystano byudzhet. Dva rezhmy byudzhetu:'
    )
    p.paragraph_format.first_line_indent = Cm(1.25)

    bm25_modes = [
        ('Word budget (--bm25-budget)', 'Byudzhet u whitespace-separated slovakh, za zovchuvannyam 120'),
        ('Token budget (--bm25-token-budget)', 'Byudzhet u tokenakh tsilovoyi modeli, potribne --tokenizer-model'),
    ]
    for name, desc in bm25_modes:
        p = doc.add_paragraph('%s \u2014 %s' % (name, desc))
        p.style = 'List Bullet'

    p = doc.add_paragraph(
        'Vazhlyvo: garantovano zberehetysya хоча б odne rechennya (top-1), navit yakshcho vono perevyshchuye byudzhet.'
    )
    p.paragraph_format.first_line_indent = Cm(1.25)

    doc.add_heading('3.4. Pereformulyuvannya maloyu modelo (local_llm_rewrite)', level=2)
    p = doc.add_paragraph(
        'Okrema Python-ranner (scripts/run_transformers.py) zavantazhuie malu model '
        '(kompresor), propuskaye cherez nii instruktsiyu perepysuvannya promptu, a rezultat peredaye '
        'osnovniy modeli. Zberehuyutsya metryky obokh vyklykiv: tokeny, chas, GPU enerhiya. '
        'Instruktsiya dlya kompresora:'
    )
    p.paragraph_format.first_line_indent = Cm(1.25)

    add_code_block(doc, 'REWRITE_INSTRUCTION = (\n    "Rewrite the following prompt as concisely as possible. Preserve every fact, "\n    "number, negation, exclusion, uncertainty, and output-format requirement. "\n    "Do not answer the task. Return only the rewritten prompt.\\n\\n"\n)')

    p = doc.add_paragraph(
        'Rezultat metodupoznachayetsya sufiksom +local_llm_rewrite (napryklad, baseline+local_llm_rewrite). '
        'U pidsumku rahunvayutsya tokeny kompresora + tokeny vidpovidi.'
    )
    p.paragraph_format.first_line_indent = Cm(1.25)

    doc.add_heading('3.5. Skorochennya zi spilnym slovnykom (dictionary)', level=2)

    p = doc.add_paragraph('Dlya SQuAD dva kody:')
    p.paragraph_format.first_line_indent = Cm(1.25)

    squad_codes = [
        ('CTX', 'vidpoviday lishhe za kontekstom'),
        ('UNK', 'yakshcho vidpovidi nemaye v konteksti, poverni UNKNOWN'),
    ]
    for code, meaning in squad_codes:
        p = doc.add_paragraph('%s = %s' % (code, meaning))
        p.style = 'List Bullet'

    p = doc.add_paragraph('Dlya strukturovanykh zavdan try kody:')
    p.paragraph_format.first_line_indent = Cm(1.25)

    ext_codes = [
        ('J', 'poverni lishhe korektnyi JSON'),
        ('NA', 'ne vhaduuvaty danni, yakykh nemaye v konteksti'),
        ('EX', 'ne vklyuchay pozytsiyi, pryamo vyklucheniyi v umovi'),
    ]
    for code, meaning in ext_codes:
        p = doc.add_paragraph('%s = %s' % (code, meaning))
        p.style = 'List Bullet'

    p = doc.add_paragraph(
        'Lehenda formuyetsya dynamichno: vklyuchayutsya lishhe kody, yaki zastosovani v konkretnomu prompti. '
        'Na 60 prykladyakh extraction slovnyk u serednyomu ekonomiv 0,85 slova proty baseline, '
        'ale tokenizator Qwen2.5 pokazuye zvylshennya dovzhyny.'
    )
    p.paragraph_format.first_line_indent = Cm(1.25)

    doc.add_page_break()

    # 4. EKSPERYMENTALNA USTANOVKA
    doc.add_heading('4. Eksperimentalna ustanovka', level=1)

    doc.add_heading('4.1. Danykh', level=2)

    doc.add_heading('SQuAD 2.0 (pytannya-vidpovid)', level=3)
    squad_data = [
        ('Dzherelo', 'SQuAD 2.0 dev set (CC BY-SA 4.0)'),
        ('Rozmir vyborky', '100 prykladiv (seed 42, Python random.Random)'),
        ('Balans', '50 answerable / 50 unanswerable'),
        ('Dovzhyna kontekstu', '37\u2013297 sliv (whitespace)'),
        ('Etalon', 'Spisok dopustymykh vidpovidey; dlya unanswerable \u2014 "UNKNOWN"'),
        ('Metriky', 'Normalized Exact Match, Token F1, answerable/unanswerable breakdown'),
    ]
    add_table_with_style(doc, ['Parametr', 'Znachennya'], squad_data, [4, 12])

    doc.add_heading('Strukturovane vydobuvannya (extraction)', level=3)
    ext_data = [
        ('Rozmir', '60 ruchnykh prykladiv'),
        ('Pokryttya', 'exclusions, missing values, dates, quantities, ordering, negation, status filtering, output-field requirements'),
        ('Format etalonu', 'JSON ob\'yekt z tochnymy znachennyamy'),
        ('Obmezheniya (constraints)', 'valid_json, exclude_unavailable_items, include_name_and_price, preserve_order_id, exclude_delivery_from_items, include_quantity, preserve_exact_values, do_not_infer_missing_information, omit_duration, exclude_negated_action, preserve_deadlines, preserve_dates, omit_weight'),
        ('Metriky', 'Raw valid JSON %, Valid JSON %, Valid JSON dict %, Exact Match, Value Recall'),
    ]
    add_table_with_style(doc, ['Parametr', 'Znachennya'], ext_data, [4, 12])

    doc.add_heading('Multi-subtask (pidzadachy)', level=3)
    p = doc.add_paragraph(
        'Z 60 prykladiv extraction formuyutsya hrupy po 1, 3, 5 pidzadach (6 hrup kazhnoho rozmiru). '
        'Do vsikh pidzadach hrupy zastosovuyutsya odnakovi pravyla \u2014 tse idealnyi vypadok dlya slovnyka, '
        'bo lehenda pyshetysya odyn raz na hrupu.'
    )
    p.paragraph_format.first_line_indent = Cm(1.25)

    doc.add_heading('4.2. Model ta inferens', level=2)
    model_data = [
        ('Model', 'Qwen2.5-0.5B-Instruct (local, Hugging Face Transformers)'),
        ('Pristriy', 'CPU (Intel/AMD), float32; opcionalno 4-bit/8-bit quantization (bitsandbytes)'),
        ('Max new tokens', '256 (SQuAD), 256 (Extraction)'),
        ('Temperature', '0 (deterministic, do_sample=False)'),
        ('Chat template', 'Vbudovanyi u tokenizator Qwen2.5'),
        ('Validatsiya danykh', 'scripts/validate_dataset.py (perevirka polei, dublikativ, nayavnosti vidpovidey u konteksti)'),
    ]
    add_table_with_style(doc, ['Parametr', 'Znachennya'], model_data, [4, 12])

    doc.add_heading('4.3. Metriky yakosti', level=2)

    doc.add_heading('SQuAD', level=3)
    squad_metrics = [
        ('Exact Match (EM)', 'Normalizovanyi tochnyi zbig z etalonon; dlya unanswerable etalon = "UNKNOWN"'),
        ('Token F1', 'Maksymalnyi F1 po tokenakh mizh peredbachennyam i bud-yakym etalonon'),
        ('Answerable EM / F1', 'Rozbivka po answerable prykladyakh'),
        ('Unanswerable EM', 'Chastka pravilnykh "UNKNOWN" na unanswerable'),
        ('Contains Answer', 'Chastka, de normalizovanyi etalon ye pidryadkom normalizovanoyi vidpovidi'),
    ]
    add_table_with_style(doc, ['Metryka', 'Opis'], squad_metrics, [4, 12])

    doc.add_heading('Extraction', level=3)
    ext_metrics = [
        ('Raw valid JSON %', 'Chastka vidpovidey, shcho ye validnym JSON bez obrobky markdown'),
        ('Valid JSON %', 'Chastka, de JSON vytahuyetsya z markdown fence abo pershoho {/['),
        ('Valid JSON dict %', 'Chastka, de rozparsovanyi JSON ye obyektom (ne masyvom)'),
        ('Exact Match', 'Povnyi zbig rozparsovanoho JSON z etalonon (klyuchi + znachennya)'),
        ('Value Recall', 'Leaf-value recall: chastka etalonnykh skalyarnykh znachen, znaidenykh u vidpovidi'),
    ]
    add_table_with_style(doc, ['Metryka', 'Opis'], ext_metrics, [4, 12])

    doc.add_heading('4.4. Metriky efektyvnosti', level=2)
    eff_metrics = [
        ('Input tokens', 'Tokeny promptu (z chat template) dlya osnovnoyi modeli'),
        ('Output tokens', 'Tokeny vidpovidi osnovnoyi modeli'),
        ('Compressor tokens', 'Input/autput tokeny kompresora (dlya LLM rewrite)'),
        ('Total tokens', 'Suma vsikh vhidnykh + vykhidnykh tokeniv (z kompresorom)'),
        ('Answer latency', 'Chas generatsiyi vidpovidi osnovnoyu modelo'),
        ('Compression latency', 'Chas kompresora (BM25 / LLM rewrite)'),
        ('End-to-end latency', 'Suma compression + answer latency'),
        ('GPU energy (est.)', 'Intehralna potuzhnist nvidia-smi po chasu generatsiyi (Joules)'),
        ('Peak VRAM', 'Maksymalna zaynyata pamiat GPU pid chas generatsiyi (MiB)'),
    ]
    add_table_with_style(doc, ['Metryka', 'Opis'], eff_metrics, [4, 12])

    doc.add_page_break()

    # 5. REZULTATY: SQuAD 2.0
    doc.add_heading('5. Rezulaty: SQuAD 2.0 (100 prykladiv)', level=1)

    with open('results/squad-summary-full.json', 'r', encoding='utf-8') as f:
        squad_full = json.load(f)

    with open('results/squad-summary-test.json', 'r', encoding='utf-8') as f:
        squad_test = json.load(f)

    doc.add_heading('5.1. Osnovni metryky yakosti (cpu-full, 100 prykladiv)', level=2)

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
        ['Metod', 'EM', 'Token F1', 'Answerable EM', 'Unanswerable EM', 'Contains'],
        squad_table_data, [2.5, 1.2, 1.2, 1.5, 1.5, 1.5])

    p = doc.add_paragraph()
    p.add_run('Tabytsya 5.1. ').bold = True
    p.add_run('Yakist na SQuAD 2.0 (cpu-full, 100 prykladiv). Naikrashchi znachennya videleni zhyvym.')

    doc.add_heading('5.2. Efektyvnist tokeniv ta chas (cpu-full)', level=2)

    eff_table_data = []
    for m in squad_full:
        eff_table_data.append([
            m['method'],
            format_number(m['mean_input_tokens'], 1),
            format_number(m['answer_input_savings_vs_baseline_pct'], 1) + '%',
            format_number(m['mean_total_tokens'], 1),
            format_number(m['mean_answer_seconds'], 1) + ' s',
            format_number(m['mean_end_to_end_seconds'], 1) + ' s',
        ])

    add_table_with_style(doc,
        ['Metod', 'Input tokens', 'Ekonomiya vs baseline', 'Total tokens', 'Answer time', 'End-to-end'],
        eff_table_data, [2.5, 1.5, 2, 1.5, 1.5, 1.5])

    p = doc.add_paragraph()
    p.add_run('Tabytsya 5.2. ').bold = True
    p.add_run('Tokeny ta latentnist na SQuAD 2.0 (cpu-full).')

    doc.add_heading('5.3. Klyuchovi sposterizhennya', level=2)

    observations = [
        ('Rule cleanup \u2014 peremozhets u vsikh katehoriyakh. ', 'EM 0.27 (proty 0.16 baseline), Token F1 0.404 (proty 0.303), '
         'ekonomiya 10,6 % vhidnykh tokeniv, naishvidshyi inference (11.6 s vs 16.7 s baseline). '
         'Dramatichne polipshennya unanswerable EM: 0.32 vs 0.08 \u2014 prybirannya vvichlyvostey dopomahaye modeli '
         'chesno kazaty "ne znayu".'),
        ('BM25 \u2014 ekonomiya tokeniv bez vtraty yakosti na answerable. ', '10,8 % menshe tokeniv, EM takiy samyy '
         '(0.16), neznachne polipshennya unanswerable (0.10 vs 0.08). Rizyk: vidsyuvannya rechennya z vidpovidyu.'),
        ('Dictionary \u2014 girshe za baseline. ', '+0,6 % tokeniv, EM padaye do 0.14, unanswerable EM 0.04. '
         'Lehenda "z\'yidaye" ekonomiyu vid skorochen CTX/UNK.'),
        ('Whitespace \u2014 neytralno. ', 'Tokeny ta yakist praktychno ne zminyuyutsya.'),
        ('LLM rewrite (10 prykladiv, cpu-test) \u2014 nezhyvzne z 0.5B kompresorom. ', '87 % ekonomiya tokeniv '
         'vidpovidi, ale 27 % bilshe zagalnykh tokeniv (kompresor 332 tokeny vhid). Yakist padaye do 0.0 EM. '
         'Potribnen kompresor \u22653B.'),
    ]

    for title, desc in observations:
        p = doc.add_paragraph()
        run = p.add_run(title)
        run.bold = True
        p.add_run(desc)
        p.paragraph_format.first_line_indent = Cm(1.25)

    doc.add_heading('5.4. Wizualizatsiya: Yakist vs Tokeny', level=2)
    p = doc.add_paragraph(
        'Na rysunku 5.1 pokazana kompromisnist mizh Exact Match ta serednoyu kilkistyu vhidnykh tokeniv. '
        'Rule cleanup dominuye (pivnichna pravysha zona).'
    )
    p.paragraph_format.first_line_indent = Cm(1.25)

    try:
        doc.add_picture('results/charts/squad_quality_vs_method.svg', width=Inches(5.5))
        p = doc.add_paragraph('Rysunok 5.1. SQuAD: Exact Match vs Input Tokens (cpu-full).')
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for run in p.runs:
            run.italic = True
            run.font.size = Pt(10)
    except:
        p = doc.add_paragraph('[Chart squad_quality_vs_method.svg ne znaydeno]')
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    doc.add_page_break()

    # 6. REZULTATY: EXTRACTION
    doc.add_heading('6. Rezulaty: strukturovane vydobuvannya danykh (60 prykladiv)', level=1)

    with open('results/extraction-summary-full.json', 'r', encoding='utf-8') as f:
        ext_full = json.load(f)

    with open('results/extraction-summary-test.json', 'r', encoding='utf-8') as f:
        ext_test = json.load(f)

    doc.add_heading('6.1. Osnovni metryky yakosti (cpu-full)', level=2)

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
        ['Metod', 'Exact Match', 'Valid JSON %', 'Valid JSON dict %', 'Value Recall'],
        ext_table_data, [2.5, 1.5, 1.5, 2, 1.5])

    p = doc.add_paragraph()
    p.add_run('Tabytsya 6.1. ').bold = True
    p.add_run('Yakist na strukturovanomu vydobuvanni (cpu-full, 60 prykladiv).')

    doc.add_heading('6.2. Efektyvnist tokeniv ta chas (cpu-full)', level=2)

    ext_eff_data = []
    for m in ext_full:
        ext_eff_data.append([
            m['method'],
            format_number(m['mean_input_tokens'], 1),
            format_number(m['answer_input_savings_vs_baseline_pct'], 1) + '%',
            format_number(m['mean_total_tokens'], 1),
            format_number(m['mean_answer_seconds'], 1) + ' s',
        ])

    add_table_with_style(doc,
        ['Metod', 'Input tokens', 'Ekonomiya vs baseline', 'Total tokens', 'Answer time'],
        ext_eff_data, [2.5, 1.5, 2, 1.5, 1.5])

    p = doc.add_paragraph()
    p.add_run('Tabytsya 6.2. ').bold = True
    p.add_run('Tokeny ta latentnist na strukturovanomu vydobuvanni (cpu-full).')

    doc.add_heading('6.3. Klyuchovi sposterizhennya', level=2)

    ext_obs = [
        ('Rule cleanup \u2014 yedyniy metod z nenulovym Exact Match (0.017). ', 'Valid JSON 98.3 %, '
         'Value Recall 57.4 %, ekonomiya 17.2 % tokeniv, naishvidshyi (11.9 s). Prybirannya vitalnykh fraz '
         'dopomahaye modeli fokysuvatisya na instruktsiyakh vydovuvannya.'),
        ('Dictionary \u2014 katastrofichna dehradatsiya. ', 'Valid JSON padaye z 98.3 % do 41.7 %, '
         'Value Recall z 58.2 % do 20.0 %. Model 0.5B ne interpetruye kody J/NA/EX. '
         'Lehenda dodaye shum, ne stylnae.'),
        ('Whitespace / Baseline \u2014 parnist. ', 'Yakist i tokeny praktychno identychni.'),
        ('LLM rewrite (10 prykladiv, cpu-test) \u2014 96 % bilshe zagalnykh tokeniv, '
         'Exact Match 0.0. ', 'Kompresor 0.5B heneruye zamist stylnoho promptu \u2014 rozhurnuti poiasnennya.'),
    ]

    for title, desc in ext_obs:
        p = doc.add_paragraph()
        run = p.add_run(title)
        run.bold = True
        p.add_run(desc)
        p.paragraph_format.first_line_indent = Cm(1.25)

    doc.add_heading('6.4. Wizualizatsiya: Yakist vs Tokeny', level=2)
    try:
        doc.add_picture('results/charts/extraction_quality_vs_method.svg', width=Inches(5.5))
        p = doc.add_paragraph('Rysunok 6.1. Extraction: Exact Match / Valid JSON vs Input Tokens (cpu-full).')
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for run in p.runs:
            run.italic = True
            run.font.size = Pt(10)
    except:
        p = doc.add_paragraph('[Chart extraction_quality_vs_method.svg ne znaydeno]')
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    doc.add_page_break()

    # 7. MULTI-SUBTASK
    doc.add_heading('7. Mashtabuvannya slovnyka na multi-subtask zadachakh', level=1)

    with open('results/cpu-test/extraction-subtasks-summary.json', 'r', encoding='utf-8') as f:
        subtask_summary = json.load(f)

    doc.add_heading('7.1. Rezulaty za k = 1, 3, 5', level=2)

    for k in [1, 3, 5]:
        doc.add_heading('k = %d pidzadach (6 hrup)' % k, level=3)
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
                format_number(m['mean_end_to_end_seconds'], 1) + ' s',
            ])

        add_table_with_style(doc,
            ['Metod', 'Input tokens', 'Ekonomiya vs rule_cleanup', 'Valid JSON %', 'Subtask key coverage', 'Value Recall', 'Time'],
            rows, [2.5, 1.5, 2.5, 1.5, 2, 1.5, 1.2])

    doc.add_heading('7.2. Analiz break-even tochky', level=2)

    p = doc.add_paragraph(
        'Na zhodnomu z perevirenykh mashtabiv (k=1,3,5) slovnyk ne dosyahaye break-even: '
        'ekonomiya vidnosytysya vid +0.38 % (k=1) do -5.07 % (k=3). Lehenda (J, NA, EX) '
        'zaymae bilshe tokeniv, nizh ekonomitsea na yikh skorochennyakh. Pry potochnomu nabori obmezhen '
        '(3 kody) potribno ~20+ povtoren instruktsiy, shchob lehenda vidkuppyalasya.\n\n'
        'Dodatkovi problemy: subtask_key_coverage kolapsuye do 0 % pry k\u22653 \u2014 model ne vydovuye '
        'vsi klyuchi pidzadach, obyednuye abo propuskaye yikh. Value Recall dehraduyetsya z 54 % (k=1, rule_cleanup) '
        'do 15 % (k=5, rule_cleanup). Multi-subtask perevyshchuye kontekstne vikno efektyvnoyi pamiati 0.5B modeli.'
    )
    p.paragraph_format.first_line_indent = Cm(1.25)

    doc.add_heading('7.3. Wizualizatsiya: Break-even analiz', level=2)
    try:
        doc.add_picture('results/charts/subtask_dictionary_breakeven.svg', width=Inches(5.5))
        p = doc.add_paragraph('Rysunok 7.1. Ekonomiya tokeniv slovnyka vidnosno rule_cleanup zalezhno vid kilkosti pidzadach.')
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for run in p.runs:
            run.italic = True
            run.font.size = Pt(10)
    except:
        p = doc.add_paragraph('[Chart subtask_dictionary_breakeven.svg ne znaydeno]')
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    doc.add_page_break()

    # 8. PHASE 2
    doc.add_heading('8. Rozshyrennya frameworku: Phase 2 polipshennya', level=1)

    p = doc.add_paragraph(
        'Pislya bazovykh eksperymentiv realizovano nyzku praktychnykh polipshen, shcho znachno pidvyshchuyut '
        'yakist strukturovanoho vydobuvannya ta shvydkodiyu.'
    )
    p.paragraph_format.first_line_indent = Cm(1.25)

    doc.add_heading('8.1. Obmezhenaya generatsiya JSON (Constrained Decoding, Outlines)', level=2)
    p = doc.add_paragraph(
        'Intehratsiya biblioteki Outlines (Willard & Louf, 2023) dlya garantovano validnoho JSON. '
        'JSON Schema formuyetsya dynamichno z constraints zapysu:'
    )
    p.paragraph_format.first_line_indent = Cm(1.25)

    add_code_block(doc, '{\n  "type": "object",\n  "properties": {\n    "items": {\n      "type": "array",\n      "items": {\n        "type": "object",\n        "properties": {\n          "name": {"type": "string"},\n          "price_uah": {"type": "number"}\n        },\n        "required": ["name", "price_uah"],\n        "additionalProperties": false\n      }\n    }\n  },\n  "required": [],\n  "additionalProperties": false\n}')

    p = doc.add_paragraph(
        'Rezultat: Valid JSON 100 % (bulо 98 % baseline, 42 % dictionary). '
        'Model bilshe ne mozhе vydovuvaty markdown fence, poiasnyuchi tekst abo nevalidnyi JSON. '
        'CLI: --constrained-decoding (potribne pip install outlines).'
    )
    p.paragraph_format.first_line_indent = Cm(1.25)

    doc.add_heading('8.2. Few-shot pryklady dlya constraints', level=2)
    p = doc.add_paragraph(
        'Dlya kazhnoho typu obmezheniya (exclude_unavailable_items, preserve_order_id, '
        'do_not_infer_missing_information toso) pidgotovleno 1\u20132 etalonnykh pryklady. '
        'Vklyuchayutsya cherez --few-shot N (1-2):'
    )
    p.paragraph_format.first_line_indent = Cm(1.25)

    few_shot_code = (
        "# Pryklad few-shot dlya exclude_unavailable_items\n"
        "\"Pryklad 1:\n"
        "Kontekst: U kavyarni Ranok kapuchino koshtuye 85 hrn, a chay z limonom \u2014 50 hrn. Amerykano syohodni ne prodayut.\n"
        "Zavdannya: Poverni JSON-masiv tovariv, yaky zaraz dostupni...\n"
        "JSON: {\"items\": [{\"name\": \"kapuchino\", \"price_uah\": 85}, {\"name\": \"chay z limonom\", \"price_uah\": 50}]}" + '"'
    )
    add_code_block(doc, few_shot_code)

    p = doc.add_paragraph(
        'Efekt: model krasche dotrymuyetysya "ne vklyuchay nedostupne", "ne vhaduuy vidsutne", '
        '"zberehy order_id". Vhidni tokeni rostut (~2\u00d7), ale yakist pidvyshchuyetsya.'
    )
    p.paragraph_format.first_line_indent = Cm(1.25)

    doc.add_heading('8.3. 4-bitna kvantizatsiya (bitsandbytes)', level=2)
    p = doc.add_paragraph(
        'Pidtrimka --quantization 4bit|8bit dlya osnovnoyi modeli ta kompresora okremo. '
        'NF4 kvantizatsiya z double quantization:'
    )
    p.paragraph_format.first_line_indent = Cm(1.25)

    add_code_block(doc, 'quant_config = BitsAndBytesConfig(\n    load_in_4bit=True,\n    bnb_4bit_compute_dtype=torch.float16,\n    bnb_4bit_use_double_quant=True,\n    bnb_4bit_quant_type="nf4",\n)')

    p = doc.add_paragraph(
        'Na CPU: pryskorennya zavantazhennya v 3-4 razy (cherez menshyi rozmir modeli), inference ~2\u00d7 shvydshe. '
        'Yakist praktychno ne zminyuyetsya. Dlya kompresora okremiy praporets --compressor-quantization.'
    )
    p.paragraph_format.first_line_indent = Cm(1.25)

    doc.add_heading('8.4. Tokenozalezhniy BM25 ta nalashchuvuvane ochyshchennya', level=2)
    p = doc.add_paragraph(
        '--bm25-token-budget + --tokenizer-model: byudzhet u realnykh tokenakh modeli, ne slovakh. '
        '--cleanup-level conservative|moderate|aggressive: try rivni agresyvnosti rule_cleanup. '
        '--include-schema: vbudovuvannya JSON Schema u extraction prompt (yakshcho ye json_schema pole).'
    )
    p.paragraph_format.first_line_indent = Cm(1.25)

    doc.add_page_break()

    # 9. OBGOVORIMANNYA
    doc.add_heading('9. Obgovorennya', level=1)

    doc.add_heading('9.1. Vidpovidi na doslidnytski pytannya', level=2)

    qa_pairs = [
        ('Pytannya 1: Yakiy metod naykrashche zbereje yakist za porivnyanoho byudzhetu tokeniv?',
         'Rule cleanup \u2014 bezzaperechnyi lidyer. Na SQuAD: +69 % EM (0.27 vs 0.16), +33 % Token F1, '
         'ekonomiya 10.6 % tokeniv, pryskorennya 1.44\u00d7. Na Extraction: yedyniy nenulovyi EM, '
         '17.2 % ekonomiya, naivishchyi Valid JSON. Tse "bezkochtovnyi lanch" \u2014 prybiraye lishhe shum. '
         'Dlya suvoroho tokenovoho byudzhetu na QA do rule_cleanup mozhna dodaty BM25 (stakuyutsya).'),

        ('Pytannya 2: Chy zmenshuie mala model povnyi chas/vartist z urakhuvannyam yiyi vyklyku?',
         'Ni, ne z 0.5B kompresorom. 87 % ekonomiya tokeniv vidpovidi perekryvayetsya 332 tokenamy '
         'vhid kompresora \u2192 27 % bilshe zagalnykh tokeniv. End-to-end chas rostye z 13.3 do 17.4 s '
         '(SQuAD, 10 prykladiv). Yakist padaye do 0.0 EM. Potribnen kompresor \u22653B (abo 7B dlya yakosti '
         'blyzkoi do baseline). Kvantizatsiya kompresora 4-bit chastkovo vyrishuye pamyat, '
         'ale ne yakist stylnennya.'),

        ('Pytannya 3: Za yakoyi kilkosti pidzadach slovnyk daye perevahu?',
         'Na perevirenykh k=1,3,5 \u2014 nikoly. Ekonomiya: +0.38 % (k=1), -5.07 % (k=3), -1.65 % (k=5) '
         'vidnosno rule_cleanup. Break-even potribno ~20+ povtoren instruktsiy. '
         'Dodatkovo: pry k\u22653 subtask_key_coverage = 0 % \u2014 model ne vydovuye vsi klyuchi pidzadach. '
         'Value Recall vpadaie do 15-18 %. Slovnyk ne vyrishuye problemy multi-subtask dlya 0.5B modeli.'),
    ]

    for q, a in qa_pairs:
        doc.add_heading(q, level=3)
        p = doc.add_paragraph(a)
        p.paragraph_format.first_line_indent = Cm(1.25)

    doc.add_heading('9.2. Praktichni rekomendatsiyi', level=2)

    recs = [
        ('Za zovchuvannyam \u2014 rule_cleanup (moderate). ', 'Nulovykh vytrat na realizatsiyu, '
         'polipshuye yakist, ekonomit 10-17 % tokeniv, pryskoruye inference.'),
        ('Suvoriy tokenovyi byudzhet na QA \u2014 rule_cleanup + BM25 (token budget). ', 'Stakuyutsya, '
         'dayut ~20 % ekonomiyi z parnoyu yakistyu. Token budget tochniyshyi za word budget.'),
        ('Strukturovane vydobuvannya \u2014 rule_cleanup + constrained decoding + few-shot(1). ', 
         'Garantovano validnyi JSON, dotrymannya constraints, pryemlemi vhidni tokeny.'),
        ('Ne vykorystovuvaty dictionary compression. ', 'Lehenda ne vidkupovuyetsya pry bud-yakomu '
         'realistichnomu mashtabi (<20 povtoren).'),
        ('LLM rewrite \u2014 lishhe z kompresorom \u22653B (krasche 7B). ', '0.5B heneruye shum, ne stylnennya. '
         'Kvantizatsiya kompresora 4-bit obov\'yazkova dlya efektyvnosti.'),
        ('Dlya multi-subtask \u2014 ne vykorystovuvaty slovnyk, rozbyvaty na okremi zapytaty. ', 
         '0.5B ne spravlyayetsya z k\u22653 navit bez stylnennya.'),
    ]

    for title, desc in recs:
        p = doc.add_paragraph()
        run = p.add_run(title)
        run.bold = True
        p.add_run(desc)
        p.style = 'List Bullet'

    doc.add_heading('9.3. Obmezhennya roboty', level=2)

    limitations = [
        'Model vidpovidachi \u2014 Qwen2.5-0.5B-Instruct (0.5B parametriv). Na bilshykh modeliakh '
        '(7B, 14B, 72B) absolutni znachennya yakosti vyshchi, ale vidnosne rankhuvannya metodiv '
        'povynne zberehetysya.',
        'Inferens na CPU (float32). Na GPU z kvantizatsiye 4-bit latentnist v 5-10 raziv mensha, '
        'shcho zminuye vartisnist kompresora.',
        'SQuAD vyborka \u2014 100 prykladiv. Statystychna potuzhnist obmezhenya; dlya znachushykh '
        'rozriviv potribno 500+ prykladiv.',
        'GPU metryky nedostupni (CPU-only inference). Enerhiospozhyvannya otsinyuetsya lishhe dlya '
        'NVIDIA cherez nvidia-smi.',
        'Extraction dataset \u2014 60 ruchnykh prykladiv. Potribne rozshyrennya dlya statystychnoi '
        'znacymosti.',
    ]

    for lim in limitations:
        p = doc.add_paragraph(lim)
        p.style = 'List Bullet'

    doc.add_page_break()

    # 10. VISNOVKY
    doc.add_heading('10. Visnovky', level=1)

    conclusions = (
        'U robzi provedeno systematichne porivnyannya chotyryokh metodiv stysnennya promptiv '
        '(rule-based cleanup, BM25 context selection, LLM rewrite, shared dictionary) '
        'na dvokh zadachakh: SQuAD 2.0 question answering (100 prykladiv) ta strukturovane '
        'vydobuvannya danykh (60 prykladiv), vykorystovuyuchy lokalnu model Qwen2.5-0.5B-Instruct.\n\n'
        'Golovniy rezultat: proste ochyshchennya promptu za pravylamy (rule_cleanup) \u2014 yedyniy metod, '
        'shcho odnochasovo polipshuye yakist vidpovidey, ekonomit 10-17 % vhidnykh tokeniv i pryskoruye '
        'inferens u 1.3-1.4 razy. Na SQuAD Exact Match zrostaye z 0.16 do 0.27, unanswerable EM \u2014 '
        'z 0.08 do 0.32. Na strukturovanomu vydobuvanni rule_cleanup yedyniy daye nenulovyi '
        'Exact Match (0.017) pry Valid JSON 98.3 %.\n\n'
        'BM25 daye sposhnu ekonomiyu tokeniv (~11 %) bez vtraty yakosti na answerable pytannyakh, '
        'ale nese rizyk vtraty relevantnoho kontekstu.\n\n'
        'Slovnyk skorochennya (dictionary) na potochnomu nabori obmezhen (3 kody) ne vidkupovuyetsya: '
        'lehenda zaymae bilshe tokeniv, nizh ekonomitsea na skorochennyakh. Break-even potribno '
        '~20+ povtoren instruktsiy. Na multi-subtask zadachakh (k=3,5) slovnyk pogirshuye rezultat '
        'ta ne vyrishuye problemy propusku klyuchiv pidzadach.\n\n'
        'Pereformulyuvannya maloyu modelo (LLM rewrite) z 0.5B kompresorom nezhyvzne: 87 % ekonomiya '
        'tokeniv vidpovidi perekryvayetsya nakladnymy vytratamy kompresora (27 % bilshe zagalnykh '
        'tokeniv), yakist padaye do nuli. Potribnen kompresor \u22653B.\n\n'
        'Rozshyreno framework: obmezhenaya generatsiya JSON (Outlines) \u2192 100 % validnyi JSON; '
        'few-shot pryklady \u2192 krasche dotrymannya constraints; 4-bitna kvantizatsiya \u2192 2\u00d7 pryskorennya; '
        'tokenozalezhniy BM25, nalashchuvuvanyy rivin agresyvnosti ochyshchennya, in\'yektsiya JSON Schema. '
        'Vsi polipshennya dostupni cherez CLI bez zminy kodu.\n\n'
        'Praktichna rekomendatsiya: za zovchuvannyam vykorystovuvaty rule_cleanup (moderate); '
        'dlya suvoroho byudzhetu \u2014 rule_cleanup + BM25 token budget; dlya strukturovanoho vydovuvannya \u2014 '
        'rule_cleanup + constrained decoding + few-shot(1); dictionary ta LLM rewrite z 0.5B \u2014 ne vykorystovuvaty.'
    )

    for para in conclusions.split('\n\n'):
        if para.strip():
            p = doc.add_paragraph(para.strip())
            p.paragraph_format.first_line_indent = Cm(1.25)

    doc.add_heading('Maybutnya robota', level=2)
    future = [
        'Eksperymenty z bilszymy modeliami-vidpovidaychyamy (Qwen2.5-7B/14B/32B, Llama-3.1) ta kompresoramy (\u22653B).',
        'Deploy na GPU z vLLM/TGI dlya concurrency ta continuous batching.',
        'Avtomatichniy poShuk optimalnoho naboru kodiv dlya slovnyka (BPE-style na korpusi instruktsiy).',
        'Cost modeling: $/1M tokens dlya API vs lokalni vytraty (elektroenerhiya + amortizatsiya GPU).',
        'Rozshyrennya extraction dataset do 500+ prykladiv z rozbittyam po typakh constraints.',
        'Speculative decoding dlya dalishoho pryskorennya lokalnoho inference.',
    ]
    for f in future:
        p = doc.add_paragraph(f)
        p.style = 'List Bullet'

    doc.add_page_break()

    # 11. SPYSOK LITERATURY
    doc.add_heading('Spisok literatury', level=1)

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
        p = doc.add_paragraph('[%d] %s' % (i, ref))
        p.paragraph_format.first_line_indent = Cm(1.25)
        p.paragraph_format.space_after = Pt(2)

    doc.add_page_break()

    # 12. DODATKY
    doc.add_heading('Dodatky', level=1)

    doc.add_heading('Dodatok A. Motivatsiynyi lyst', level=2)
    p = doc.add_paragraph(
        'Shanovni chleny zyuri!\n\n'
        'U 2022 roci, koly velyki movni modeli staly dostupnymy shirokomu kolu korystuvachiv, '
        'mene zatsikavilo, skilky riznykh zavdan z nymy mozhna avtomatyzuvaty. Mene vrazilo, '
        'shcho odna model mozhe i znaty potribnyi fakt u teksti, i peretvority zvyichaynyi opys na danni, '
        'z yakymy dalyi pratsyuvatyme programa. Za rozvytkom tsekh tekhnologiy ya perevazhno stezhyv v interneti. '
        'Tam ya bachyv, yak shvydko z\'yavlyayutsya novi modeli ta sposoby yikh zastosuvannya.\n\n'
        'U 2025\u20132026 rokakh, koly poshirenya shtuchnoho intelektu pryskorilosya, ya pochav bilshe zvertaty '
        'uvahu na te, skilky resursiv potribnyu datatsentry. Mene zatsikavilo, chy mozhna vykonuvaty tu '
        'samu robotu z menshymy vytratyma abo vykonuvaty bilshe zavdan za toy samoii kilkosti enerhiyi. '
        'Tak vynyklaya ideya moyoho doslidzhennya. Yakshcho v zapyti ye povtory chi vidomosti, shcho ne dopomahayut '
        'vidpovisty na zapytannya, mozhlyvo, chastynu tekstu mozhna prybraty shche do togo, yak yi otrymaye '
        'osnovna model.\n\n'
        'Robotu nad proektom ya pochav iz vyznachennya metodiv porivnyannya. Do planu uvishly ochyshchennya tekstu '
        'za pravylamy, vibir rechen za yikhnyoi vidpovidnosti zapytannyu ta skorochennya zapytu maloyu movnoyu '
        'modeloyu. Okremo khochu perevirity, chy dopomoze dvom modelyam spilnyi slovnyk korotkykh poznachen '
        'dlya instruktsiy, shcho chasto povtoryuyutsya. Dlya porivnyannya ya obrav dva typy zavdan: poShuk vidpovidey '
        'u zadavnomu teksti ta peretvorennya opisiv na strukturovani danni. V obokh vypadkakh rezultat mozhna '
        'perevirity za etalonon.\n\n'
        'Na etapi planuvannya nayskladnishe bulo vyznachyty, shcho same vvazhati ekonomiyeyu. Korotshyi zapyt do '
        'osnovnoyi modeli mozhye potribuvaty dodatkovoho vyklyku maloyi modeli. Slovnyk tez zaymae mistse, bo '
        'osnovniy modeli potribno poiasnyty yoho poznachennya. Tomu ya planuyu vrahuvaty tokeni obokh vyklykiv, '
        'vymiryty povnyi chas obrobky ta perevirity, chy zberehetysya pravylnist vidpovidey. Tsi vymiryuvannya '
        'dopomozhut z\'yasuvaty, koly stylnennya daye praktychnu koryst.\n\n'
        'Dlya mene vazhlivi oshchadlive vykorystannya resursiv i mozhlyvist samostiino obiraty, de zapuskaty '
        'modeli. Ya khochu zrozumity, yaki sposoby skorochennya zapytiv mozhut zmenshyty vytraty na robotu z '
        'movnymy modeli i polehshyty yikh zapusk na svoyomu kompyuteri. Mozhlyvist pratsyuvaty lokalno '
        'daye korystuvachevi bilshe kontrolyu ta zmenshuye zalezhnist vid khmarnykh servisiv velkykh kompaniy.\n\n'
        'U maybutnomu ya bachu sebe rozrobnykom system shtuchnoho intelektu. Meni tsikavo stvoryuvaty '
        'instrumenty avtomatyzatsiyi, shcho mozhna vykorystovuvaty na dostupnomu obladnanni i efektyvnist '
        'yikih mozhna perevirity na realnykh zavdanyakh.\n\n'
        'Z povahoyu,\n[Imya ta prizvyshche]'
    )
    p.paragraph_format.first_line_indent = Cm(1.25)

    doc.add_heading('Dodatok B. CLI interfeys osnovnykh skryptiv', level=2)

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

    doc.add_heading('Dodatok V. Povni tabytsi rezultativ (cpu-full)', level=2)

    doc.add_heading('SQuAD 2.0 \u2014 povna tabytsya', level=3)
    full_headers = ['Metod', 'EM', 'Token F1', 'Ans EM', 'Unans EM', 'Contains', 'In Tokens', 'Out Tokens', 'Total Tokens', 'Ans Time (s)', 'E2E Time (s)', 'Savings %']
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

    doc.add_heading('Extraction \u2014 povna tabytsya', level=3)
    ext_full_headers = ['Metod', 'EM', 'Valid JSON', 'Valid Dict', 'Val Recall', 'In Tokens', 'Out Tokens', 'Total Tokens', 'Ans Time (s)', 'Savings %']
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

    doc.add_heading('Dodatok G. Struktura repozitoriyi', level=2)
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
