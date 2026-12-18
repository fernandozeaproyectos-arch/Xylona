# Herramientas del piloto

Scripts con los que se generó `video/xylona_clip1_vertical.mp4`.

- `voces_orejas_largas.py` y `animar_orejas_largas.py`: el clip 8, «Orejas largas» (31 s). Usa las utilidades de `animar_piloto_estornudo.py` (importado como `pilot2`).
- `voces_estornudo.py` y `animar_piloto_estornudo.py`: el piloto actual, «El estornudo» (26 s).
- `voces.py`: genera las voces provisionales con Kokoro (voces `em_alex` y `em_santa`) y les da el tono de cada personaje.
- `animar_piloto.py`: piloto anterior, «Lo arruiné» (35 s, descartado). Arma el video plano por plano (cámara, bocas sincronizadas, subtítulos, sonido) y lo exporta a 1080×1920.

Las rutas apuntan a la carpeta de trabajo de la sesión donde se hicieron; para reusarlos hay que ajustarlas.
