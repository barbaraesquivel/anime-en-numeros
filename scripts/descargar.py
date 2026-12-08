"""
Descarga los datos del blog. Se corre una vez por día (automáticamente con GitHub Actions).

Fuente: AniList (https://anilist.co), una de las comunidades de anime más grandes.
Su API es gratuita y no necesita clave.

Uso:
    py scripts/descargar.py
"""

import json
import time
from datetime import date
from pathlib import Path

import pandas as pd
import requests

from traducciones import ETIQUETAS, GENEROS, GRUPOS

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "datos"
HISTORIAL = DATOS / "historial"
HOY = date.today()

ANILIST = "https://graphql.anilist.co"
PRIMER_ANIO = 2000
FORMATOS = ["TV", "TV_SHORT", "MOVIE", "ONA", "OVA"]

sesion = requests.Session()
sesion.headers["User-Agent"] = "anime-en-numeros (blog personal)"


def consultar(query, variables):
    """Pedido a AniList. Permite unos 30 pedidos por minuto, así que espero entre pedidos."""
    for intento in range(6):
        time.sleep(2.5)
        try:
            r = sesion.post(ANILIST, json={"query": query, "variables": variables}, timeout=60)
        except requests.exceptions.RequestException as e:
            espera = 10 * (intento + 1)
            print(f"  Error de conexión ({e.__class__.__name__}), reintento en {espera} segundos...")
            time.sleep(espera)
            continue
        if r.status_code == 429:
            espera = int(r.headers.get("Retry-After", 60)) + 1
            print(f"  Límite de pedidos, espero {espera} segundos...")
            time.sleep(espera)
            continue
        if r.status_code >= 500:
            time.sleep(15)
            continue
        r.raise_for_status()
        return r.json()["data"]
    raise RuntimeError("AniList no respondió. Revisá tu conexión a internet y probá de nuevo en un rato.")


CAMPOS = """
  id
  title { romaji english }
  coverImage { large medium }
  siteUrl
  format
  episodes
  status
  startDate { year month day }
  season
  seasonYear
  popularity
  averageScore
  favourites
  genres
  studios(isMain: true) { nodes { name } }
"""

TIPOS = {"TV": "TV", "TV_SHORT": "TV", "MOVIE": "Película", "ONA": "ONA", "OVA": "OVA", "SPECIAL": "Especial"}


def fila(m):
    """Me quedo con los campos que uso de cada anime."""
    inicio = m.get("startDate") or {}
    estreno = None
    if inicio.get("year") and inicio.get("month") and inicio.get("day"):
        estreno = f"{inicio['year']}-{inicio['month']:02d}-{inicio['day']:02d}"
    romaji, ingles = m["title"]["romaji"], m["title"]["english"]
    return {
        "id": m["id"],
        "titulo": romaji,
        "titulo_ingles": ingles if ingles != romaji else None,
        "imagen": (m.get("coverImage") or {}).get("large"),
        "imagen_chica": (m.get("coverImage") or {}).get("medium"),
        "url": m.get("siteUrl"),
        "tipo": TIPOS.get(m.get("format"), m.get("format")),
        "episodios": m.get("episodes"),
        "estado": m.get("status"),
        "estreno": estreno,
        "temporada": (m.get("season") or "").lower() or None,
        "anio": m.get("seasonYear"),
        "miembros": m.get("popularity"),
        # AniList puntúa de 0 a 100; lo paso a 0-10
        "puntaje": m["averageScore"] / 10 if m.get("averageScore") else None,
        "favoritos": m.get("favourites"),
        "generos": ", ".join(m.get("genres") or []),
        "estudios": ", ".join(s["name"] for s in (m.get("studios") or {}).get("nodes", [])),
    }


def temporada_de_hoy():
    # Temporadas de Japón: invierno = enero a marzo, primavera = abril a junio, etc.
    return ["WINTER", "SPRING", "SUMMER", "FALL"][(HOY.month - 1) // 3], HOY.year


# ---------------------------------------------------------------------------
# 1. Temporada actual: una "foto" por día para ver cómo crece cada anime.
#    En el mismo pedido traigo la temporada anterior de cada secuela.
# ---------------------------------------------------------------------------

CONSULTA_TEMPORADA = """
query ($pagina: Int, $temporada: MediaSeason, $anio: Int) {
  Page(page: $pagina, perPage: 50) {
    pageInfo { hasNextPage }
    media(type: ANIME, season: $temporada, seasonYear: $anio, isAdult: false, sort: POPULARITY_DESC) {
      %s
      relations {
        edges {
          relationType(version: 2)
          node { type format title { romaji } siteUrl coverImage { large } popularity averageScore }
        }
      }
    }
  }
}
""" % CAMPOS


def temporada_actual():
    temporada, anio = temporada_de_hoy()
    filas, secuelas, pagina = [], [], 1
    while True:
        print(f"Temporada actual ({temporada} {anio}), página {pagina}...")
        res = consultar(CONSULTA_TEMPORADA, {"pagina": pagina, "temporada": temporada, "anio": anio})["Page"]
        for m in res["media"]:
            filas.append(fila(m))
            previas = [
                e["node"] for e in m["relations"]["edges"]
                if e["relationType"] == "PREQUEL" and e["node"]["type"] == "ANIME"
                and e["node"]["format"] in ("TV", "TV_SHORT", "ONA")
            ]
            if previas:
                p = previas[0]
                secuelas.append({
                    "id": m["id"],
                    "previa_titulo": p["title"]["romaji"],
                    "previa_url": p["siteUrl"],
                    "previa_imagen": (p.get("coverImage") or {}).get("large"),
                    "previa_miembros": p["popularity"],
                    "previa_puntaje": p["averageScore"] / 10 if p.get("averageScore") else None,
                })
        if not res["pageInfo"]["hasNextPage"]:
            break
        pagina += 1

    df = pd.DataFrame(filas).drop_duplicates("id")
    df.insert(0, "fecha", HOY.isoformat())
    df.to_csv(HISTORIAL / f"temporada_{HOY.isoformat()}.csv", index=False)
    pd.DataFrame(secuelas, columns=["id", "previa_titulo", "previa_url", "previa_imagen",
                                    "previa_miembros", "previa_puntaje"]).to_csv(DATOS / "secuelas.csv", index=False)


# ---------------------------------------------------------------------------
# 2. Los más vistos de cada año
# ---------------------------------------------------------------------------

CONSULTA_ANIO = """
query ($anio: Int, $formatos: [MediaFormat]) {
  Page(page: 1, perPage: 25) {
    media(type: ANIME, seasonYear: $anio, format_in: $formatos, isAdult: false, sort: POPULARITY_DESC) {
      %s
    }
  }
}
""" % CAMPOS


def ranking_por_anio():
    filas = []
    for anio in range(PRIMER_ANIO, HOY.year + 1):
        print(f"Ranking {anio}...")
        res = consultar(CONSULTA_ANIO, {"anio": anio, "formatos": FORMATOS})["Page"]
        for puesto, m in enumerate(res["media"], start=1):
            filas.append({**fila(m), "anio_ranking": anio, "puesto": puesto})
    pd.DataFrame(filas).to_csv(DATOS / "ranking_anual.csv", index=False)


# ---------------------------------------------------------------------------
# 3. Catálogo para el recomendador y el buscador: los 3.000 animes más populares
# ---------------------------------------------------------------------------

CONSULTA_CATALOGO = """
query ($pagina: Int) {
  Page(page: $pagina, perPage: 50) {
    pageInfo { hasNextPage }
    media(type: ANIME, sort: POPULARITY_DESC, isAdult: false) {
      id
      title { romaji english }
      coverImage { large }
      genres
      averageScore
      popularity
      format
      seasonYear
      siteUrl
      tags { name rank category isMediaSpoiler isAdult }
      recommendations(perPage: 15, sort: RATING_DESC) {
        nodes { rating mediaRecommendation { id } }
      }
    }
  }
}
"""


def catalogo(paginas=60):
    animes, grupos = [], {}
    for pagina in range(1, paginas + 1):
        print(f"Catálogo para el recomendador, página {pagina} de {paginas}...")
        res = consultar(CONSULTA_CATALOGO, {"pagina": pagina})["Page"]
        for m in res["media"]:
            if m["format"] == "MUSIC":
                continue
            romaji, ingles = m["title"]["romaji"], m["title"]["english"]
            for t in m["tags"]:
                grupo = GRUPOS.get(t["category"].split("-")[0])
                if grupo:
                    grupos[ETIQUETAS.get(t["name"], t["name"])] = grupo
            animes.append({
                "id": m["id"],
                "titulo": romaji if not ingles or ingles == romaji else f"{romaji} / {ingles}",
                "imagen": m["coverImage"]["large"],
                "url": m["siteUrl"],
                "anio": m["seasonYear"],
                "puntaje": m["averageScore"],
                "popularidad": m["popularity"],
                "generos": [GENEROS.get(g, g) for g in m["genres"]],
                # Subgéneros: solo los que AniList considera importantes para ese anime (rank >= 60)
                "etiquetas": [
                    ETIQUETAS.get(t["name"], t["name"]) for t in m["tags"]
                    if t["rank"] >= 60 and not t["isMediaSpoiler"] and not t["isAdult"]
                    and t["category"].split("-")[0] in GRUPOS
                ],
                "recs": [
                    [n["mediaRecommendation"]["id"], n["rating"]]
                    for n in m["recommendations"]["nodes"]
                    if n["mediaRecommendation"] and n["rating"] > 0
                ],
            })
        if not res["pageInfo"]["hasNextPage"]:
            break

    # Solo dejo recomendaciones que apunten a animes del catálogo
    ids = {a["id"] for a in animes}
    for a in animes:
        a["recs"] = [r for r in a["recs"] if r[0] in ids]
    (DATOS / "catalogo.json").write_text(json.dumps(animes, ensure_ascii=False), encoding="utf-8")

    # Lista de géneros y subgéneros para los filtros, con cuántos animes tiene cada uno
    cuenta = {}
    for a in animes:
        for e in a["etiquetas"]:
            cuenta[e] = cuenta.get(e, 0) + 1
    filtros = {
        "generos": sorted({g for a in animes for g in a["generos"]}),
        "subgeneros": [
            {"nombre": e, "grupo": grupos[e], "cantidad": n}
            for e, n in sorted(cuenta.items(), key=lambda x: -x[1]) if n >= 10
        ],
    }
    (DATOS / "filtros.json").write_text(json.dumps(filtros, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    HISTORIAL.mkdir(parents=True, exist_ok=True)
    temporada_actual()
    ranking_por_anio()
    catalogo()
    (DATOS / "actualizado.txt").write_text(HOY.isoformat())
    print("Listo.")
