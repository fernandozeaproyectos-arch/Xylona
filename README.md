# Xylona

Se pronuncia **«Shilona»**.

Aventura narrativa de apuntar y hacer clic, con fondos pintados a mano y personajes animales.
El jugador recorre un pueblo, un bar, una escuela y un bosque, habla con sus maestros y su familia,
reúne preguntas y llega hasta un árbol sabio.

El proyecto incluye además el plan de una serie de clips (vertical y horizontal), una sección de
mundo con los personajes y sus relaciones, y un catálogo visual de todos los recursos.

## Cómo jugar

Abre `index.html` en el navegador, o sirve la carpeta con `python3 -m http.server 8000`
y entra a http://localhost:8000.

## Estructura

| Carpeta | Contenido |
|---|---|
| `index.html` | El juego, el mundo, la serie de clips y el catálogo |
| `assets/bg/` | Fondos de cada escena |
| `assets/char/` | Personajes de cuerpo entero |
| `assets/face/` | Expresiones de cada personaje |
| `assets/sheets/` | Hojas originales de los personajes |
| `assets/chars.json` | Medidas de cada personaje y sus caras |
| `assets/logo.png` | Logo de Xylona |
| `video/` | Pósters y kit del clip piloto "Lo arruiné" |

## Piezas para animar (`assets/rig/`)

Cada personaje armado por partes tiene su carpeta en `assets/rig/<personaje>/`:

- Una imagen por capa (`cuerpo.png`, `cabeza.png`, `brazo_izq.png`, `brazo_der.png` y, si hace falta, `relleno.png`), todas del mismo tamaño que la imagen del juego, ya colocadas en su sitio y con el mismo contorno negro fino.
- `rig.json` dice el orden de las capas (de atrás hacia adelante) y el punto de giro de cada una (hombro o cuello), en píxeles.
- `relleno.png` va siempre al fondo: tapa las uniones de los hombros, botones y ojos para que no se vea el fondo al mover los brazos.

`brazo_izq` y `brazo_der` son el brazo que se ve a la izquierda y a la derecha de la pantalla.

## Historia

La historia oficial de la serie está en [`docs/biblia_temporada1.md`](docs/biblia_temporada1.md): la columna de la temporada, la moneda de tiempo, los personajes y los doce clips. Los guiones de los doce clips, con tiempos y encuadre vertical y horizontal, están en [`docs/guiones_temporada1.md`](docs/guiones_temporada1.md). El tono, las fuentes de inspiración y la fórmula para escribir capítulos están en [`docs/tono_y_referencias.md`](docs/tono_y_referencias.md).
