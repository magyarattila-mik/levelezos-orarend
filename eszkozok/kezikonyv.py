"""A felhasználói kézikönyv PDF-jének elkészítése a kezikonyv/KEZIKONYV.md forrásból.

  python eszkozok/kezikonyv.py [--ki dist/KEZIKONYV.pdf] [--verzio v0.11.0]

A csomagoló (eszkozok/csomag.py) minden csomagba beleteszi KEZIKONYV.pdf néven. A PDF nem kerül a repóba, csak a forrása:
a kezikonyv/KEZIKONYV.md és a kezikonyv/abrak mappa képei (kitalált minta-adatokról készült képernyőképek).

A forrás a Markdown szűk részhalmazát használja: #, ##, ### címsor, bekezdés, számozott és felsorolásjeles lista,
| táblázat |, ![kép](abrak/fájl.jpg), valamint sorközi **félkövér**, `kód` és [hivatkozás](https://...).

A forrás első sora megmondja, melyik kiadáshoz igazították utoljára: <!-- kezikonyv-verzio: vX.Y.Z -->. Kiadási csomag
(--verzio vX.Y.Z) csak akkor készül el, ha ez egyezik a kiadás számával: így a kézikönyv minden kiadással frissül.
"""
import argparse, os, re, sys
from xml.sax.saxutils import escape

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FORRAS = os.path.join(REPO, 'kezikonyv', 'KEZIKONYV.md')
KEK, TURKIZ, SZURKE, HALVANY = '#1f4e79', '#0f7c8a', '#5b6b7a', '#eef3f8'

# Magyar ékezeteket (ő, ű) ismerő betűkészlet: (normál, félkövér). Ugyanaz a sorrend, mint a közzétételi PDF-eknél.
BETUK = [('C:/Windows/Fonts/arial.ttf', 'C:/Windows/Fonts/arialbd.ttf'),
         ('/System/Library/Fonts/Supplemental/Arial.ttf', '/System/Library/Fonts/Supplemental/Arial Bold.ttf'),
         ('/Library/Fonts/Arial.ttf', '/Library/Fonts/Arial Bold.ttf'),
         ('/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf', '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'),
         ('/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf', '/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf'),
         ('/usr/share/fonts/liberation-sans/LiberationSans-Regular.ttf', '/usr/share/fonts/liberation-sans/LiberationSans-Bold.ttf'),
         ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf')]


def betuk():
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    win = os.environ.get('WINDIR')
    jeloltek = ([(os.path.join(win, 'Fonts', 'arial.ttf'), os.path.join(win, 'Fonts', 'arialbd.ttf'))] if win else []) + BETUK
    for normal, felkover in jeloltek:
        if os.path.exists(normal) and os.path.exists(felkover):
            pdfmetrics.registerFont(TTFont('Kezikonyv', normal)); pdfmetrics.registerFont(TTFont('Kezikonyv-B', felkover))
            pdfmetrics.registerFontFamily('Kezikonyv', normal='Kezikonyv', bold='Kezikonyv-B', italic='Kezikonyv', boldItalic='Kezikonyv-B')
            return
    raise SystemExit('A kézikönyv PDF-jéhez nem találtam magyar ékezetes betűkészletet (Arial, Liberation Sans vagy DejaVu Sans).')


def sorkozi(szoveg):
    """Sorközi Markdown → a reportlab Paragraph jelölése. A kódrészletek tartalma betű szerint megmarad."""
    reszek = re.split(r'(`[^`]*`)', szoveg); ki = []
    for r in reszek:
        if len(r) >= 2 and r.startswith('`') and r.endswith('`'):
            # a fordított perjel és az aláhúzás után a sor törhető, hogy a hosszú útvonal ne lógjon ki a cellából
            kod = escape(r[1:-1]).replace('\\', '\\<font size="1"> </font>').replace('_', '_<font size="1"> </font>')
            ki.append(f'<font color="{TURKIZ}">{kod}</font>')
        else:
            r = escape(r).replace('✕', '×')      # a ✕ jel nincs meg minden betűkészletben
            r = re.sub(r'\[([^\]]+)\]\((https://[^)\s]+)\)', rf'<link href="\2" color="{KEK}"><u>\1</u></link>', r)
            r = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', r)
            ki.append(r)
    return ''.join(ki)


def tombok(szoveg):
    """A forrás blokkokra bontása: ('h', szint, szöveg), ('p', szöveg), ('ol'|'ul', [tételek]), ('tabla', [sorok]), ('kep', alt, fájl)."""
    sorok = szoveg.replace('\r\n', '\n').split('\n'); i = 0
    while i < len(sorok):
        s = sorok[i]
        if not s.strip(): i += 1; continue
        m = re.match(r'^(#{1,3}) (.+)$', s)
        if m: yield ('h', len(m.group(1)), m.group(2).strip()); i += 1; continue
        m = re.match(r'^!\[([^\]]*)\]\(([^)]+)\)\s*$', s)
        if m: yield ('kep', m.group(1), m.group(2)); i += 1; continue
        if s.startswith('|'):
            tabla = []
            while i < len(sorok) and sorok[i].startswith('|'):
                cellak = [c.strip() for c in re.split(r'(?<!\\)\|', sorok[i].strip().strip('|'))]
                if not all(re.fullmatch(r':?-+:?', c) for c in cellak): tabla.append(cellak)
                i += 1
            yield ('tabla', tabla); continue
        for fajta, minta in (('ol', r'^\d+\. (.+)$'), ('ul', r'^- (.+)$')):
            if re.match(minta, s):
                tetelek = []
                while i < len(sorok) and re.match(minta, sorok[i]): tetelek.append(re.match(minta, sorok[i]).group(1)); i += 1
                yield (fajta, tetelek); break
        else:
            yield ('p', s.strip()); i += 1


def forras_verzio(forras=FORRAS):
    """A kézikönyv első sorában álló jelzés (<!-- kezikonyv-verzio: vX.Y.Z -->): melyik kiadáshoz igazították utoljára."""
    with open(forras, encoding='utf-8') as f: m = re.match(r'\s*<!--\s*kezikonyv-verzio:\s*(\S+)\s*-->', f.read(300))
    return m.group(1) if m else ''


def ellenoriz_verzio(verzio, forras=FORRAS):
    """Kiadáskor megáll, ha a kézikönyvet nem igazították az új kiadáshoz. Fejlesztői csomagnál (nem vX.Y.Z) nem ellenőriz."""
    if not re.fullmatch(r'v\d+(\.\d+)*', verzio or ''): return
    jel = forras_verzio(forras)
    if jel != verzio:
        raise SystemExit(f'A kézikönyv a(z) {jel or "ismeretlen"} kiadáshoz készült, a csomag viszont {verzio}.\n'
                         'Nézd át a kezikonyv/KEZIKONYV.md szövegét (új funkciók, átnevezett gombok, képernyőképek), '
                         f'majd írd át az első sorát erre: <!-- kezikonyv-verzio: {verzio} -->')


def keszit(ki, verzio='', forras=FORRAS):
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_LEFT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.lib.utils import ImageReader
    from reportlab.platypus import BaseDocTemplate, Frame, Image, ListFlowable, ListItem, PageBreak, PageTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.platypus.tableofcontents import TableOfContents
    ellenoriz_verzio(verzio, forras); betuk()
    with open(forras, encoding='utf-8') as f: szoveg = re.sub(r'<!--.*?-->', '', f.read(), flags=re.S)
    mappa = os.path.dirname(os.path.abspath(forras))
    szeles = A4[0] - 36 * mm

    alap = ParagraphStyle('alap', fontName='Kezikonyv', fontSize=10, leading=14, textColor=colors.HexColor('#1b2733'), alignment=TA_LEFT, spaceAfter=6)
    st = {'p': alap,
          'cim': ParagraphStyle('cim', parent=alap, fontName='Kezikonyv-B', fontSize=24, leading=30, textColor=colors.HexColor(KEK), spaceAfter=6),
          'alcim': ParagraphStyle('alcim', parent=alap, fontSize=11, textColor=colors.HexColor(SZURKE), spaceAfter=14),
          'h2': ParagraphStyle('h2', parent=alap, fontName='Kezikonyv-B', fontSize=16, leading=20, textColor=colors.HexColor(KEK), spaceBefore=6, spaceAfter=8, keepWithNext=1),
          'h3': ParagraphStyle('h3', parent=alap, fontName='Kezikonyv-B', fontSize=12, leading=16, textColor=colors.HexColor(KEK), spaceBefore=10, spaceAfter=5, keepWithNext=1),
          'cella': ParagraphStyle('cella', parent=alap, fontSize=8.5, leading=11.5, spaceAfter=0),
          'fej': ParagraphStyle('fej', parent=alap, fontName='Kezikonyv-B', fontSize=8.5, leading=11.5, spaceAfter=0, textColor=colors.HexColor(KEK)),
          'kepala': ParagraphStyle('kepala', parent=alap, fontSize=8.5, leading=11, textColor=colors.HexColor(SZURKE), spaceBefore=3, spaceAfter=8),
          'tjcim': ParagraphStyle('tjcim', parent=alap, fontName='Kezikonyv-B', fontSize=12, leading=16, textColor=colors.HexColor(KEK), spaceAfter=5),
          'tj': ParagraphStyle('tj', parent=alap, fontSize=11, leading=18, spaceAfter=0)}

    class Dok(BaseDocTemplate):
        def afterFlowable(self, fl):      # a főfejezetek a tartalomjegyzékbe és a PDF könyvjelzői közé
            if isinstance(fl, Paragraph) and fl.style.name in ('h2', 'h3'):
                szint = 0 if fl.style.name == 'h2' else 1; kulcs = 'k%d' % id(fl)
                self.canv.bookmarkPage(kulcs); self.canv.addOutlineEntry(fl.getPlainText(), kulcs, level=szint, closed=True)
                if szint == 0: self.notify('TOCEntry', (0, fl.getPlainText(), self.page, kulcs))

    cim = 'Levelezős órarend – felhasználói kézikönyv'
    lablec = cim + (f' · {verzio}' if verzio else '')

    def lap(c, d):
        c.saveState(); c.setFont('Kezikonyv', 8); c.setFillColor(colors.HexColor(SZURKE))
        c.drawString(18 * mm, 10 * mm, lablec); c.drawRightString(A4[0] - 18 * mm, 10 * mm, str(d.page)); c.restoreState()

    dok = Dok(ki, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=18 * mm, title=cim, author='Pannon Egyetem, Műszaki Informatikai Kar', lang='hu')
    dok.addPageTemplates(PageTemplate(id='lap', frames=[Frame(dok.leftMargin, dok.bottomMargin, dok.width, dok.height, id='f', leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)], onPage=lap))

    def tabla(sorok):
        n = max(len(r) for r in sorok); sorok = [r + [''] * (n - len(r)) for r in sorok]
        # oszlopszélesség a tartalom hossza szerint: a leghosszabb szó elférjen, a hosszú szöveges oszlop kapja a maradékot
        suly = []
        for j in range(n):
            tiszta = [re.sub(r'[`*]|\]\([^)]*\)', '', r[j]) for r in sorok]
            szo = max((len(w) for t in tiszta for w in re.split(r'[\s\\_/]+', t)), default=0)      # a leghosszabb, nem törhető szó
            suly.append(max(min(max(max(map(len, tiszta)), 6) ** 0.75, 26), szo * 0.62))
        ossz = sum(suly); w = [szeles * s / ossz for s in suly]
        adat = [[Paragraph(sorkozi(c), st['fej'] if i == 0 else st['cella']) for c in r] for i, r in enumerate(sorok)]
        t = Table(adat, colWidths=w, repeatRows=1)
        t.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), colors.HexColor(HALVANY)), ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                               ('LINEBELOW', (0, 0), (-1, 0), 0.8, colors.HexColor(KEK)), ('LINEBELOW', (0, 1), (-1, -1), 0.3, colors.HexColor('#c9d3dd')),
                               ('LEFTPADDING', (0, 0), (-1, -1), 5), ('RIGHTPADDING', (0, 0), (-1, -1), 5), ('TOPPADDING', (0, 0), (-1, -1), 4), ('BOTTOMPADDING', (0, 0), (-1, -1), 4)]))
        return t

    elemek = []; elso_fejezet = True
    for b in tombok(szoveg):
        if b[0] == 'h' and b[1] == 1:
            elemek += [Spacer(1, 50 * mm), Paragraph(sorkozi(b[2]), st['cim']),
                       Paragraph('Pannon Egyetem, Műszaki Informatikai Kar' + (f' · a program {verzio} változatához' if verzio else ''), st['alcim'])]
        elif b[0] == 'h':
            if b[1] == 2:
                if elso_fejezet:      # a bevezető után tartalomjegyzék, majd minden főfejezet új oldalon
                    tj = TableOfContents(); tj.levelStyles = [st['tj']]; tj.dotsMinLevel = 0
                    elemek += [Spacer(1, 8 * mm), Paragraph('Tartalom', st['tjcim']), tj]; elso_fejezet = False
                elemek.append(PageBreak())
            elemek.append(Paragraph(sorkozi(b[2]), st['h2' if b[1] == 2 else 'h3']))
        elif b[0] == 'p': elemek.append(Paragraph(sorkozi(b[1]), st['p']))
        elif b[0] in ('ol', 'ul'):
            elemek.append(ListFlowable([ListItem(Paragraph(sorkozi(t), st['p']), leftIndent=16) for t in b[1]], bulletType='1' if b[0] == 'ol' else 'bullet',
                                       bulletFontName='Kezikonyv', bulletFontSize=10, leftIndent=16, bulletFormat='%s.' if b[0] == 'ol' else None, start=None if b[0] == 'ol' else '•'))
            elemek.append(Spacer(1, 4))
        elif b[0] == 'tabla': elemek += [tabla(b[1]), Spacer(1, 8)]
        elif b[0] == 'kep':
            fajl = os.path.join(mappa, *b[2].split('/'))
            if not os.path.exists(fajl): raise SystemExit(f'A kézikönyv hiányzó képre hivatkozik: {b[2]}')
            kw, kh = ImageReader(fajl).getSize(); kep = Image(fajl, width=szeles, height=szeles * kh / kw); kep.hAlign = 'LEFT'
            elemek += [kep, Paragraph(sorkozi(b[1]), st['kepala'])]
    os.makedirs(os.path.dirname(os.path.abspath(ki)) or '.', exist_ok=True)
    dok.multiBuild(elemek)
    return ki


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--ki', default=os.path.join(REPO, 'dist', 'KEZIKONYV.pdf')); ap.add_argument('--verzio', default='')
    a = ap.parse_args()
    print('Kézikönyv:', keszit(a.ki, a.verzio))


if __name__ == '__main__':
    sys.exit(main())
