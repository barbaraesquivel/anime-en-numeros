"""Funciones compartidas por las páginas del blog."""

import glob
from html import escape
from pathlib import Path

import pandas as pd

DATOS = Path("datos")

ESTACIONES = {"winter": "Invierno", "spring": "Primavera", "summer": "Verano", "fall": "Otoño"}
# Ojo: son las temporadas de Japón (hemisferio norte). "Invierno" = enero a marzo.


def num(x):
    """Número con punto de miles, como se escribe en Argentina."""
    if pd.isna(x):
        return "-"
    return f"{x:,.0f}".replace(",", ".")


def puntaje(x):
    return "-" if pd.isna(x) else f"{x:.2f}".replace(".", ",")


def nombre(fila, link=True):
    """Título en japonés y, si hay, en inglés debajo."""
    t = escape(str(fila["titulo"]))
    if link and isinstance(fila.get("url"), str):
        t = f'<a class="nombre" href="{escape(fila["url"])}" target="_blank" title="{t}">{t}</a>'
    ing = fila.get("titulo_ingles")
    if isinstance(ing, str) and ing and ing != fila["titulo"]:
        t += f"<br><small>{escape(ing)}</small>"
    return t


def portada(fila):
    """Miniatura para las tablas."""
    url = fila.get("imagen_chica")
    if not isinstance(url, str):
        url = fila.get("imagen")
    if not isinstance(url, str):
        return ""
    return f'<img src="{escape(url)}" alt="" loading="lazy">'


def etiqueta(texto, color):
    """Etiqueta de color: verde, amarillo, rojo o gris."""
    return f'<span class="etiqueta {color}">{texto}</span>'


def tarjetas(filas, meta, puesto=False):
    """Grilla de pósters. meta: función que recibe la fila y devuelve el texto de abajo."""
    html = ""
    for i, (_, r) in enumerate(filas.iterrows(), start=1):
        titulo = escape(str(r["titulo"]))
        html += f'''<a class="poster" href="{escape(str(r["url"]))}" target="_blank" title="{titulo}">
          <div class="imagen"><img src="{escape(str(r["imagen"]))}" alt="" loading="lazy">
          {f'<span class="puesto">#{i}</span>' if puesto else ""}</div>
          <div class="texto"><div class="titulo">{titulo}</div><div class="meta">{meta(r)}</div></div></a>'''
    return f'<div class="grilla">{html}</div>'


def tabla_html(filas, columnas):
    """Arma una tabla HTML. columnas: lista de (título, función que recibe la fila y devuelve HTML)."""
    cab = "".join(f"<th>{t}</th>" for t, _ in columnas)
    cuerpo = "".join(
        "<tr>" + "".join(f"<td>{f(r)}</td>" for _, f in columnas) + "</tr>"
        for _, r in filas.iterrows()
    )
    return f'<div class="tabla-scroll"><table class="tabla"><thead><tr>{cab}</tr></thead><tbody>{cuerpo}</tbody></table></div>'


def historial():
    """Todas las fotos diarias de la temporada, juntas."""
    archivos = sorted(glob.glob(str(DATOS / "historial" / "temporada_*.csv")))
    if not archivos:
        raise RuntimeError("Todavía no hay datos. Primero corré: py scripts/descargar.py")
    df = pd.concat((pd.read_csv(a) for a in archivos), ignore_index=True)
    df["fecha"] = pd.to_datetime(df["fecha"])
    return df


def actualizado():
    archivo = DATOS / "actualizado.txt"
    if not archivo.exists():
        return "todavía sin datos"
    return pd.to_datetime(archivo.read_text().strip()).strftime("%d/%m/%Y")
