# Anime en números

Un blog de datos sobre anime que se actualiza solo todos los días. Muestra cuáles son los animes más vistos de cada año, a qué estreno le está yendo bien y a cuál no, si una secuela está gustando más o menos que la temporada anterior, y te recomienda qué ver según lo que te gustó.

### 👉 [Entrar al blog](https://barbaraesquivel.github.io/anime-en-numeros)

**https://barbaraesquivel.github.io/anime-en-numeros**

Funciona en la compu y en el celular, no hace falta cuenta ni instalar nada. Desde GitHub también podés entrar con el link que está arriba a la derecha de esta página, en la sección *About*.

![Página de inicio](capturas/inicio.png)

## Qué tiene

**Temporada.** Todos los estrenos de la temporada con un semáforo (Éxito, Normal o Flojo) según cuánta gente los sigue comparados con el resto, y cuáles crecieron más en la última semana.

**Secuelas.** Para cada segunda o tercera temporada, si le va mejor o peor que a la anterior: compara el puntaje y cuánto del público original volvió.

**Ranking por año.** El top 10 de cada año desde 2000.

![Ranking por año](capturas/ranking.png)

**Géneros.** Un buscador con casillas para elegir lo que querés ver y lo que no. Por ejemplo: que sea drama pero que no sea escolar. Tiene géneros y más de cien subgéneros (isekai, shounen, ambientación histórica, etc.).

**Recomendador.** Agregás los animes que te gustaron y te recomienda otros, usando las recomendaciones de la comunidad de AniList y los géneros que más se repiten en tu lista. La lista queda guardada en tu navegador.

![Recomendador](capturas/recomendador.png)

## Cómo funciona

Todos los días a la mañana una GitHub Action:

1. Corre `scripts/descargar.py`, que le pide los datos a la API de [AniList](https://anilist.co) y los guarda en `datos/`. De la temporada actual guarda una foto por día en `datos/historial/`, y comparando esas fotos se ve cuánto crece cada anime.
2. Genera el sitio con [Quarto](https://quarto.org): cada página tiene código Python que lee los datos, hace las cuentas y arma las tablas.
3. Sube el resultado a la carpeta `docs/`, que se publica con GitHub Pages.

El buscador por género y el recomendador corren directamente en el navegador (Observable JS), por eso responden al instante.

**Sobre la "audiencia":** las plataformas de streaming no publican cuánta gente ve cada anime, así que uso los miembros de AniList (personas que agregaron el anime a su lista) como medida de popularidad.

## Tecnologías

Python (pandas, requests, matplotlib) · Quarto · Observable JS · GitHub Actions · GitHub Pages · API GraphQL de AniList

## Correrlo en tu compu

Necesitás Python y [Quarto](https://quarto.org/docs/get-started/).

```
py -m pip install -r requirements.txt
py scripts/descargar.py
quarto preview
```

La primera descarga tarda unos minutos.

---

Hecho por [Barbara Esquivel](https://github.com/barbaraesquivel)
