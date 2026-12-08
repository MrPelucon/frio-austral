"""Certificado DEMOSTRATIVO con gráfico térmico, registros completos y huella.

No es firma electrónica ni certificación de conformidad sanitaria.
"""
from hashlib import sha256
from os import PathLike
from datetime import datetime
from .thermal_rules import average_temperature
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.units import cm


def render_certificate(path, records, route_id):
    """Genera un PDF multipágina sobre la trazabilidad disponible en el prototipo.

    `records`: lista de diccionarios id, timestamp_utc, temperature_c.
    Se dibuja el gráfico con el total de lecturas: no se interpolan mediciones
    faltantes ni se afirma que el historial está completo.
    """
    rows = sorted(records, key=lambda r: r['timestamp_utc'])
    if not rows:
        raise ValueError('No existen lecturas para el certificado')
    for r in rows:
        # Validación compartida: se verifica al calcular la media de la serie.
        datetime.fromisoformat(str(r['timestamp_utc']).replace('Z', '+00:00'))
    average = average_temperature(r['temperature_c'] for r in rows)
    raw = '\n'.join(f"{r['timestamp_utc']}|{r['temperature_c']}|{r['id']}" for r in rows)
    data_hash = sha256(raw.encode('utf-8')).hexdigest()
    c = Canvas(str(path) if isinstance(path, (str, PathLike)) else path, pagesize=A4)
    W, H = A4
    margin = 1.7 * cm
    navy = colors.HexColor('#172b4d')
    muted = colors.HexColor('#556274')
    borderline = colors.HexColor('#d6e1ec')
    target = (-22, -18)
    out_of_range = sum(not target[0] <= r['temperature_c'] <= target[1] for r in rows)

    def header(page_number):
        c.setFillColor(navy)
        c.rect(0, H - 2.55*cm, W, 2.55*cm, stroke=0, fill=1)
        c.setFillColor(colors.white)
        c.setFont('Helvetica-Bold', 17)
        c.drawString(margin, H - 1.25*cm, 'FRIO-AUSTRAL TRACK')
        c.setFont('Helvetica', 9)
        c.drawString(margin, H - 1.95*cm, 'Cadena de frio - registro termico de demostracion')
        c.setFillColor(muted)
        c.setFont('Helvetica', 8)
        c.drawString(margin, 1.0*cm, 'Prototipo academico: sin firma digital ni validacion sanitaria.')
        c.drawRightString(W - margin, 1.0*cm, f'Pagina {page_number}')

    def row_line(y, record, index):
        if index % 2 == 0:
            c.setFillColor(colors.HexColor('#eff4f9'))
            c.rect(margin, y - 0.12*cm, W - 2*margin, 0.53*cm, fill=1, stroke=0)
        c.setFillColor(navy)
        c.setFont('Helvetica', 8.0)
        stamp = str(record['timestamp_utc']).replace('T', ' ')
        stamp = stamp[:25]
        c.drawString(margin + .25*cm, y+.05*cm, stamp)
        c.drawRightString(W - margin - .5*cm, y+.05*cm, f"{record['temperature_c']:.2f} C")

    header(1)
    c.setFillColor(navy)
    c.setFont('Helvetica-Bold', 14)
    c.drawString(margin, H - 3.35*cm, 'Certificado termico de ejemplo')
    c.setFillColor(muted)
    c.setFont('Helvetica', 9)
    c.drawString(margin, H - 4.0*cm, f'Ruta: {str(route_id)[:54]}')
    c.drawString(margin, H - 4.55*cm, f'Registros disponibles: {len(rows)}')
    c.drawString(margin, H - 5.1*cm, f'Lecturas fuera de rango meta (-22 a -18 C): {out_of_range}')
    c.drawString(margin, H - 5.65*cm, f'Inicio: {str(rows[0]["timestamp_utc"])[:25]}')
    c.drawString(margin, H - 6.20*cm, f'Fin: {str(rows[-1]["timestamp_utc"])[:25]}')
    c.setFont('Helvetica-Bold', 8)
    c.drawString(margin, H - 6.80*cm, 'SHA-256 del historial completo:')
    c.setFont('Courier', 8.2)
    c.drawString(margin, H - 7.25*cm, data_hash)

    # Gráfico: eje X = orden de las lecturas registradas, no períodos interpolados.
    x0, x1 = margin + 1.6*cm, W - margin - .35*cm
    y0, y1 = H - 14.5*cm, H - 8.35*cm
    temps = [float(r['temperature_c']) for r in rows]
    tmin = min(-23.0, min(temps) - 1.5)
    tmax = max(-10.0, max(temps) + 1.5)
    span = max(1.0, tmax - tmin)
    def ty(temp):
        return y0 + (temp - tmin)/span*(y1 - y0)
    c.setStrokeColor(borderline)
    c.setLineWidth(0.8)
    for target_temp in (-22.0, -18.0, -15.0, -12.0):
        y = ty(target_temp)
        c.line(x0, y, x1, y)
        c.setFillColor(muted)
        c.setFont('Helvetica', 7)
        c.drawRightString(x0 - .12*cm, y - 2, f'{target_temp:g}')
    c.setFillColor(navy)
    c.setFont('Helvetica-Bold', 10)
    c.drawString(margin, H - 7.95*cm, 'Evolucion termica registrada (C)')
    c.setStrokeColor(navy)
    c.setLineWidth(1.6)
    if len(temps) == 1:
        c.setFillColor(navy)
        c.circle(x0 + (x1-x0)/2, ty(temps[0]), 2.6, stroke=0, fill=1)
    else:
        path_obj = c.beginPath()
        for i, temp in enumerate(temps):
            x = x0 + (x1-x0) * i / (len(temps)-1)
            y = ty(temp)
            if i == 0: path_obj.moveTo(x, y)
            else: path_obj.lineTo(x, y)
        c.drawPath(path_obj, stroke=1, fill=0)
    c.setFont('Helvetica', 8)
    c.setFillColor(muted)
    c.drawString(margin, y0 - .55*cm, f'{len(rows)} lecturas disponibles; los huecos de telemetria no estan rellenados.')

    c.setFillColor(navy)
    c.setFont('Helvetica-Bold', 10)
    c.drawString(margin, H - 15.65*cm, 'Historial de mediciones (sin interpolacion)')
    c.setFont('Helvetica', 7.5)
    c.drawString(margin, H - 16.15*cm, 'Fecha y hora registrada (zona del origen)')
    c.drawRightString(W - margin - .5*cm, H - 16.15*cm, 'Temperatura')
    y = H - 16.85*cm
    page = 1
    for i, record in enumerate(rows):
        if y < 2.25*cm:
            c.showPage()
            page += 1
            header(page)
            c.setFillColor(navy)
            c.setFont('Helvetica-Bold', 11)
            c.drawString(margin, H-3.25*cm, f'Historial de mediciones - continuacion ({i+1}/{len(rows)})')
            y = H - 4.05*cm
        row_line(y, record, i)
        y -= .55*cm
    c.showPage()
    c.save()
    return data_hash
