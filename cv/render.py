"""Render the public CVs from content.json, preserving their Calibri layout."""
from pathlib import Path
import argparse
import json
import os

from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph


def render(model, output):
    font_dir = Path(os.environ.get('CV_FONT_DIR', '/Applications/Microsoft Word.app/Contents/Resources/DFonts'))
    for name, file in [('Calibri', 'Calibri.ttf'), ('Calibri-Bold', 'Calibrib.ttf'),
                       ('Calibri-Italic', 'Calibrii.ttf'), ('Calibri-BoldItalic', 'Calibriz.ttf')]:
        pdfmetrics.registerFont(TTFont(name, str(font_dir / file)))
    pdfmetrics.registerFontFamily('Calibri', normal='Calibri', bold='Calibri-Bold',
                                 italic='Calibri-Italic', boldItalic='Calibri-BoldItalic')
    output.mkdir(parents=True, exist_ok=True)
    for kind, pages in model.items():
        path = output / ('cv-one-page.pdf' if kind == 'one' else 'cv-two-pages.pdf')
        canvas = Canvas(str(path), pagesize=(pages[0]['width'], pages[0]['height']), pageCompression=1)
        canvas.setTitle(f'Nemanja Mikić — {"One-page" if kind == "one" else "Detailed"} CV')
        canvas.setAuthor('Nemanja Mikić')
        canvas.setCreator('Nemanja Mikić')
        canvas.setSubject('Software engineering experience, qualifications and public contributions')
        for page_index, page in enumerate(pages, 1):
            width, height, left = page['width'], page['height'], page['left']
            top = page['top']
            canvas.setPageSize((width, height))
            for index, block in enumerate(page['blocks']):
                if index:
                    top += block['gap']
                size = block['size']
                style = ParagraphStyle('CV', fontName='Calibri', fontSize=size,
                                       leading=block['leading'], textColor=HexColor(block['color']),
                                       splitLongWords=False, allowWidows=0, allowOrphans=0)
                available = width - left - block['x']
                html = block['html']
                if block.get('date'):
                    # Inline after the title: poppler and PDFKit read a right-aligned date as a
                    # separate column and move it away from its title in the extracted text.
                    html += (f' <font size="{block["date_size"]}" color="#5d685f">'
                             f'&nbsp;·&nbsp; {block["date"]}</font>')
                paragraph = Paragraph(html, style)
                _, h = paragraph.wrap(available, height)
                baseline = height - top - size
                if block['kind'] == 'bullet':
                    # Drawn before its text so extracted text reads "• item", not "item •".
                    canvas.setFillColor(HexColor(block['color']))
                    canvas.setFont('Calibri', size)
                    canvas.drawString(left + 5, baseline, '•')
                paragraph.drawOn(canvas, block['x'], height - top - h)
                if block['kind'] == 'heading':
                    canvas.setStrokeColor(HexColor('#202c30'))
                    canvas.setLineWidth(.5)
                    canvas.line(left - 1.44, baseline - 4, width - left + 1.44, baseline - 4)
                top += h
            if top > height - 18:
                raise ValueError(f'{kind} page {page_index}: content ends at {top:.2f}, too close to the page edge')
            canvas.showPage()
        canvas.save()
        print(path)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, default=Path('.preview/cv-update/render'))
    args = parser.parse_args()
    render(json.loads(Path(__file__).with_name('content.json').read_text()), args.output)
