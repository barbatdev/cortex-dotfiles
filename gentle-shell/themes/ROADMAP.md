# RefactorIA Live: roadmap

RefactorIA Live es el theme oficial de RefactorIA para Gentle Shell. Este documento ordena lo que falta para publicarlo a la comunidad y hacia dónde crece después.

## Principios

Valen para todas las etapas. Una idea que rompe alguno no entra.

1. **Es una herramienta de trabajo.** Sutil, con el centro de la ventana libre. Nada parpadea ni compite con el texto.
2. **Cada elemento dice algo verdadero** de la sesión. No se suman adornos.
3. **Sigue el design system de RefactorIA:** violeta-negro y callado, cerca de 2% de ámbar, nada rebota ni gira, la luz lleva el feedback.
4. **Cuesta poco.** El rendimiento se cuida antes que el efecto: ver el presupuesto de abajo. Cada cambio a la escena se mide con el preview de la app y, antes de publicar, con `bench.sh`.

## Presupuesto de recursos

La app mide lo que tarda cada frame de la escena y baja los fps si se pasa: hasta 3 ms corre a 24 fps en modo Smooth, y hasta 8 ms a 60 fps en modo Fluid.

| Medida | Tope | Hoy |
|---|---|---|
| Costo por frame, grafo lleno (preview de la app) | 3 ms | 1,7 ms |
| Costo por frame, en calma | 3 ms | 1,0 ms |
| Formas por frame | 2.000 | unas 290 |

- El tope es 3 ms y no 8: la comunidad usa máquinas y modos distintos, y con 3 ms el theme va fluido también en Smooth.
- Hoy quedan 1,3 ms de margen con el grafo lleno. Toda función nueva tiene que entrar en ese margen, pagar su costo abaratando otra cosa, o ir en una variante aparte.
- El preview mide solo el cálculo de la escena. El costo en la app se mide con `bench.sh`, que corre una copia aislada de Gentle Shell por theme.

Primera medición (una corrida por theme, una sola máquina, sin ver la ventana; orientativa):

| Theme | Modo | CPU, de un núcleo |
|---|---|---|
| Studio (sin escena) | Fluid | 0,4 a 1,2% |
| RefactorIA Live | Fluid | 11,8% |
| RefactorIA Live (demo, ciclo completo) | Fluid | 11,5% |
| Aurora | Fluid | 10,2% |
| Koi Pond | Fluid | 8,8% |
| RefactorIA Live (demo, ciclo completo) | Smooth | 5,3% |

Falta medir GPU y batería, y repetirlo en una máquina modesta: ver etapa 1.
- Con la ventana inactiva o sin foco la app detiene la escena, así que el costo solo corre mientras se usa.

## Etapa 0: cerrar la base

Seguimiento en el issue #147.

- [x] Probar una compactación real (`/compact`) con el theme normal. Probado por el autor en la app: la secuencia completa se dispara.
- [ ] Subir la rama y abrir el PR.
- [ ] Revisar en uso diario la intensidad de la onda de luz, la inclinación de la barba y las motas.
- [ ] Decidir si el motto y el polvo se quedan después de una semana de uso.

## Etapa 1: publicarlo a la comunidad

- [ ] Medir el costo real en la app. Hecho: CPU en la máquina de desarrollo (`bench.sh`, ver presupuesto). Falta: GPU y batería, y una máquina modesta.
- [ ] Probar en los modos Smooth, Calm y Fluid, con ventana chica y con movimiento reducido.
- [ ] Empaquetar como `.gentletheme` y publicarlo con un link. Hecho: `package.sh` arma el archivo y una copia aislada de la app lo carga y lo dibuja. Falta: publicarlo (release de GitHub) una vez mergeado.
- [x] Dónde vive: en cortex-dotfiles, `gentle-shell/themes/`. Decidido por el autor.
- [ ] Definir la licencia de uso de la marca (la barba) dentro del theme.
- [x] Versionar el theme y llevar un registro de cambios: `CHANGELOG.md`.
- [x] Unificar los colores con el theme de terminal: `pi/themes/refactoria.json` es la fuente, `sync-colors.sh` los copia a `refactoria-live.json` y el CI falla si difieren. Los colores de la escena (`refactoria-live.js`) siguen escritos a mano.

## Etapa 2: ampliar el motor (PR a gentle-shell-gpui)

Requisito de las etapas 3 y 4.

- [ ] **Bug (Gentleman-Programming/gentle-shell-gpui#750):** un cambio en cualquier archivo de la carpeta de themes reinicia la escena activa. Comparar el código de la escena por contenido y no por puntero.
- [ ] **Bug (Gentleman-Programming/gentle-shell-gpui#751):** las formas translúcidas que se superponen muestran recuadros. Hoy obliga a dibujar la barba como una sola forma y las aristas como un solo trazo.
- [ ] **Accesibilidad (Gentleman-Programming/gentle-shell-gpui#749):** el texto de la cabecera de las tablas en la conversación es un gris fijo (`#525252`) en todos los themes oscuros, cerca de 2,4:1 sobre el fondo. No sale del theme ni pasa por la corrección de contraste de la app. Asignar `table_head_foreground` desde el color `muted` del theme en `apply_theme` (`crates/app/src/shared/ui.rs`).
- [ ] **Eventos de la sesión en `g.app`:** mensajes, tools en curso y terminadas, fallos, subagentes, con su peso en tokens.
- [ ] **Que el preview simule una conversación,** para revisar los estados sin la copia demo.

## Etapa 3: el grafo es la sesión real

Es la apuesta principal: pasa de ilustrar el contexto a ser un instrumento.

- [ ] Cada nodo es algo que pasó (un mensaje, una respuesta, una tool, un archivo leído) y nace cuando ocurre.
- [ ] El tamaño del nodo es su peso en tokens.
- [ ] Las ramas son temas: el árbol bifurca cuando la conversación cambia de asunto.
- [ ] Los subagentes son ramas propias que vuelven al tronco cuando entregan.
- [ ] La compactación funde los nodos en uno de resumen y deja un anillo en la raíz.
- [ ] Un nodo late mientras su tool corre y queda marcado si falló.

Costo: el grafo ya está dentro del presupuesto. Hay que poner un tope de nodos dibujados y agrupar los viejos, para que una sesión larga no lo rompa.

## Etapa 4: explorar, cada una con su medición

Ninguna entra al theme oficial sin pasar el presupuesto. Las que no pasen van a una variante aparte, que quien quiera elige.

- **Carácter de la barba.** Hecho: respira (ciclo de 5 s en reposo, 9 s y más hondo mientras el agente trabaja) y suelta un respiro largo después de una compactación. Pendiente: un estremecimiento corto cuando algo falla, que necesita que el motor avise de los errores (etapa 2).
- **Viento desde la música**, siguiendo el pulso de lo que suena en la app.
- **Viento desde el puntero:** el polvo se abre cuando pasa el mouse.
- **Cielo según la hora.**
- **Una línea de datos de la sesión** en lugar del motto.

## Lo que no se hace

- **Más objetos en escena:** constelaciones, más chispas, más colores. La fuerza del theme está en la contención.
- **Variante clara.** El theme es oscuro, como el design system: violeta-negro y callado.
- **Pelo simulado en la barba** (cientos de hebras con peso e inercia). Descartado por costo: el theme ya es el más caro de los cuatro medidos, y la referencia más cercana (la barba en 7.779 puntos sueltos) costó entre 4,4 y 5,8 ms por frame. La barba sigue siendo una sola forma movida por el viento.
