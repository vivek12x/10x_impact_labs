"""Render a reviewed programme report on one A4 page."""

import io


def pdf_bytes(sections):
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen.canvas import Canvas

    buffer = io.BytesIO()
    c = Canvas(buffer, pagesize=A4)
    c.setTitle("Impact Analysis | " + sections[0][0])
    c.setFillColorRGB(0.04, 0.35, 0.29)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(46, 790, "IMPACT ANALYSIS     /     FICTIONAL SAMPLE")
    from reportlab.lib.utils import simpleSplit

    for size in (12, 11, 10, 9):
        layout = [
            (
                heading,
                [part for line in lines for part in simpleSplit(line, "Helvetica", size, 500)],
            )
            for heading, *lines in sections
        ]
        if sum(32 + len(lines) * (size + 4) for _, lines in layout) <= 680:
            break
    else:
        return "This report exceeds one page. Use the text report to review all updates."
    y = 746
    for title, lines in layout:
        c.setFont("Helvetica-Bold", 20 if y == 746 else 15)
        c.drawString(46, y, title)
        c.setFont("Helvetica", size)
        for line in lines:
            y -= size + 4
            c.drawString(46, y, line)
        y -= 32
    c.save()
    return buffer.getvalue()
