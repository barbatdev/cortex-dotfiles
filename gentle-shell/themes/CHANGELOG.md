# RefactorIA Live: registro de cambios

Las versiones siguen SemVer: cambia el primer número si cambia lo que la escena significa, el segundo si suma algo que se ve, el tercero si es un arreglo o una mejora de costo.

## 1.0.0 (2026-12-08)

Primera versión.

- Barba vectorial de la marca, en una sola forma, movida por un único viento.
- Respiración: ciclo de 5 s en reposo, 9 s y más hondo mientras el agente trabaja, y un respiro largo después de una compactación.
- Grafo del contexto: crece con los tokens, se enreda pasado el 50% de la ventana, tiembla y se vuelve ámbar pasado el 80%.
- Compactación: el grafo se pliega en su raíz, una onda de luz va hasta la barba y el árbol vuelve a crecer capa por capa.
- Polvo, motas de luz, chispa ámbar y motto tipeado una vez.
- Colores de UI tomados de `pi/themes/refactoria.json`.
- `install.sh` (con `--demo`), `bench.sh` y `sync-colors.sh`.
- Costo: 1,0 ms por frame en calma y 1,6 ms con el grafo lleno (preview de la app); cerca de 12% de un núcleo en Fluid y 5% en Smooth (una corrida, una máquina).
