# Anime en números

Blog que se actualiza solo todos los días con datos de AniList:

- **Esta temporada:** los estrenos con un semáforo de éxito según sus miembros, y los que más crecen cada semana.
- **Secuelas:** si a la nueva temporada le va mejor o peor que a la anterior.
- **Los más vistos por año:** el top 10 de cada año desde 2000.
- **Géneros:** buscador con filtros para incluir o excluir géneros y subgéneros.
- **Recomendador:** elegís los animes que te gustaron y te recomienda otros.

## Cómo funciona

Todos los días, una GitHub Action corre `scripts/descargar.py`, que baja los datos nuevos y guarda una foto de la temporada en `datos/historial/`. Después genera el sitio con Quarto y lo publica en GitHub Pages.

## Correrlo en tu compu

```
py -m pip install -r requirements.txt
py scripts/descargar.py
quarto preview
```

La primera descarga tarda unos minutos, porque baja el ranking de todos los años desde 2000.

## Datos

- [AniList](https://anilist.co)

Hecho por [Barbara Esquivel](https://github.com/barbaraesquivel)
