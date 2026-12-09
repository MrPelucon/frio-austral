"""Certificado demostrativo con gráfico térmico, registros y evidencia criptográfica.

Una clave Ed25519 configurada firma tanto el manifiesto como el PDF emitido.
"""
from hashlib import sha256
from os import PathLike
from pathlib import Path
from io import BytesIO
from .pdf_signature import sign_pdf_bytes
from datetime import datetime
import os
from textwrap import wrap
from .thermal_rules import average_temperature
from .certificate_signing import canonical_manifest, load_private_key, sign_manifest
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.units import cm


def render_certificate(path, records, route_id, signing_key=None):
    """Genera un PDF multipágina sobre la trazabilidad disponible en el prototipo.

    `records`: lista de diccionarios id, timestamp_utc, temperature_c.
    Se dibuja el gráfico con el total de lecturas: no se interpolan mediciones
    faltantes ni se afirma que el historial está completo.
    """
    rows = sorted(records, key=lambda r: (r['timestamp_utc'], str(r['id'])))
    if not rows:
        raise ValueError('No existen lecturas para el certificado')
    for r in rows:
        stamp = datetime.fromisoformat(str(r['timestamp_utc']).replace('Z', '+00:00'))
        if stamp.tzinfo is None or stamp.utcoffset() is None:
            raise ValueError('Cada lectura requiere una fecha con zona horaria.')
    average = average_temperature(r['temperature_c'] for r in rows)
    manifest = canonical_manifest(rows, route_id)
    data_hash = sha256(manifest).hexdigest()
    if signing_key is None:
        key_file = os.environ.get("FRIOTRACK_CERTIFICATE_SIGNING_KEY_FILE", "")
        if key_file:
            signing_key = load_private_key(key_file)
    signature = sign_manifest(rows, route_id, signing_key) if signing_key is not None else None
    output = BytesIO() if signature else path
    c = Canvas(str(output) if isinstance(output, (str, PathLike)) else output, pagesize=A4)
    W, H = A4
    c.setTitle(f"Certificado demostrativo de ruta {route_id}")
    c.setSubject(
        f"SHA-256={data_hash}; "
        + (
            f"ED25519-PUBLIC={signature['public_key']}; ED25519-SIGNATURE={signature['signature']}"
            if signature else "ED25519=UNSIGNED"
        )
    )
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
        c.drawString(margin, 1.0*cm, 'No es firma electronica avanzada ni validacion sanitaria.')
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
    c.drawString(margin, H - 6.55*cm, f'Promedio aritmetico de lecturas: {average:.2f} C')
    c.setFont('Helvetica-Bold', 8)
    c.drawString(margin, H - 6.80*cm, 'SHA-256 del historial completo:')
    c.setFont('Courier', 8.2)
    c.drawString(margin, H - 7.25*cm, data_hash)
    c.setFillColor(muted)
    c.setFont('Helvetica', 8)
    if signature:
        c.drawString(margin, H - 7.7*cm, f"Manifiesto firmado Ed25519; huella pública SHA-256: {signature['fingerprint']}")
    else:
        c.drawString(margin, H - 7.7*cm, "SIN FIRMA: configure FRIOTRACK_CERTIFICATE_SIGNING_KEY_FILE.")

    # Gráfico: eje X = orden de las lecturas registradas, no períodos interpolados.
    x0, x1 = margin + 1.6*cm, W - margin - .35*cm
    y0, y1 = H - 14.5*cm, H - 8.65*cm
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
    c.drawString(margin, H - 8.25*cm, 'Evolucion termica registrada (C)')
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
    if signature:
        c.showPage()
        header(page + 1)
        c.setFillColor(navy)
        c.setFont('Helvetica-Bold', 13)
        c.drawString(margin, H - 3.35*cm, 'Manifiesto de verificación criptográfica')
        c.setFont('Helvetica', 9)
        c.setFillColor(muted)
        c.drawString(margin, H - 4.0*cm, 'Algoritmo: Ed25519; firma sobre el manifiesto canónico de lecturas.')
        c.drawString(margin, H - 4.5*cm, f'Ruta: {str(route_id)[:54]}')
        c.drawString(margin, H - 5.0*cm, f'SHA-256: {data_hash}')
        c.drawString(margin, H - 5.5*cm, f'Huella SHA-256 de clave pública: {signature["fingerprint"]}')
        c.setFont('Helvetica-Bold', 9)
        c.setFillColor(navy)
        c.drawString(margin, H - 6.2*cm, 'Clave pública (base64url)')
        c.setFont('Courier', 8)
        c.drawString(margin, H - 6.65*cm, signature['public_key'])
        c.setFont('Helvetica-Bold', 9)
        c.drawString(margin, H - 7.2*cm, 'Firma (base64url)')
        c.setFont('Courier', 8)
        for index, line in enumerate(wrap(signature['signature'], 72)):
            c.drawString(margin, H - (7.65 + index * .42)*cm, line)
        c.setFont('Helvetica', 8)
        c.setFillColor(muted)
        c.drawString(margin, H - 9.0*cm, 'El PDF incorpora una firma de documento, además de la firma de las lecturas.')
        c.drawString(margin, H - 9.45*cm, 'La firma de este prototipo no acredita una firma electrónica avanzada.')
    c.showPage()
    c.save()
    if signature:
        signed_pdf = sign_pdf_bytes(output.getvalue(), signing_key)
        if isinstance(path, (str, PathLike)):
            Path(path).write_bytes(signed_pdf)
        else:
            path.write(signed_pdf)
    return data_hash
