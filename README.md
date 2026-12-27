# Figma a Flutter 1:1

[Instrucciones de la skill](skills/figma-flutter-parity/SKILL.md) · [Plantilla de captura](skills/figma-flutter-parity/assets/capture.dart) · [Comparador](skills/figma-flutter-parity/scripts/compare.py) · [Pruebas](tests/test_compare.py)

`$figma-flutter-parity` ayuda a Codex a implementar un diseño de Figma con widgets Flutter y a localizar diferencias entre una exportación de Figma y una captura de la app. Se puede usar en una pantalla nueva o para ajustar una que ya existe.

**Una coincidencia exacta significa cero píxeles RGBA distintos en el caso medido.** Un resultado en una prueba de widgets no garantiza el mismo renderizado en todos los dispositivos. El informe distingue entre una captura de prueba y una verificación en Android o iOS.

## Instalar en Codex

Necesitas acceso a este repositorio, al proyecto móvil y al archivo de Figma. Para que Codex lea el diseño, conecta el [MCP de Figma](https://developers.figma.com/docs/figma-mcp-server/remote-server-installation/). Para renderizar la app, usa la versión de Flutter que fija tu proyecto.

Pide a Codex que instale la carpeta de la skill con este mensaje.

```text
$skill-installer Instala la skill de https://github.com/felipilloff/figma-flutter-parity/tree/main/skills/figma-flutter-parity
```

También puedes clonar el repositorio y copiar la carpeta completa `skills/figma-flutter-parity` a `.agents/skills/` en la raíz del proyecto Flutter. Usa una sola instalación para evitar que aparezcan dos entradas con el mismo nombre.

### Preparar el comparador

Desde la raíz de este repositorio, crea un entorno virtual con Python 3.11 o posterior. Si solo instalaste la skill, instala Pillow en el entorno que vaya a usar Codex.

**Windows · PowerShell**

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

**macOS o Linux**

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m unittest discover -s tests -v
```

Las pruebas usan PNG sintéticos en carpetas temporales. Funcionan sin Figma, credenciales ni emulador. Verifican el comparador. Para probar la plantilla Dart hace falta una aplicación Flutter.

## Usar en una pantalla real

Selecciona el frame en Figma, copia el enlace a la selección y abre la aplicación Flutter en Codex. Sustituye los campos entre corchetes.

```text
$figma-flutter-parity Implementa [pantalla] a partir de [URL con node-id].
Usa el estado [estado] y conserva las rutas, los callbacks y el tema de la app.
Compara el resultado con la exportación de Figma a 2x, localiza las diferencias
y vuelve a medir tras cada ajuste. Prueba la acción principal y el ancho estrecho.
Distingue Android, iOS y las pruebas de widgets. Entrega las métricas y las
limitaciones de cada entorno. Deja los cambios locales para revisión.
```

Codex inspecciona el nodo y sus recursos, identifica los componentes reutilizables y adapta la [plantilla Dart](skills/figma-flutter-parity/assets/capture.dart) al proyecto. La plantilla necesita un widget raíz de prueba con las fuentes, el tema, las dependencias y los datos de la pantalla. No ejecuta una aplicación por sí sola.

## Comparar dos PNG manualmente

Para un frame de **390 × 844** unidades lógicas exportado a **2×**, ambos PNG deben medir **780 × 1688** píxeles. El dispositivo puede tener otra densidad. Verifica que las dos capturas incluyan el mismo contenido, la misma zona segura y el mismo estado de animación.

Coloca los PNG en `.parity/` y ejecuta el comando desde la raíz del repositorio con el entorno virtual activo. Usa una carpeta de salida nueva en cada intento.

```sh
python skills/figma-flutter-parity/scripts/compare.py .parity/figma.png .parity/flutter.png --size 780x1688 --out .parity/intento-01
```

| Salida | Resultado | Qué revisar |
| --- | --- | --- |
| 0 | `EXACT` | Los canales RGBA coinciden. Comprueba que las capturas sean independientes y correspondan al mismo caso. |
| 1 | `DIFFERENT` | Hay diferencias. Abre el mapa de píxeles y revisa las áreas con más cambios. |
| 2 | `SIZE_MISMATCH` o entrada inválida | Revisa las dimensiones, el formato, los archivos de origen y la carpeta de salida. |

Cuando las dimensiones coinciden, se generan dos archivos.

- **diff.png** marca en rosa cada píxel distinto sobre una versión atenuada de la captura Flutter.
- **report.json** registra las dimensiones, las huellas de los archivos, el número y porcentaje de píxeles distintos y las seis regiones de 64 × 64 con más cambios, como máximo.

Por ejemplo, si `bounds_xyxy_exclusive` vale `[720, 1440, 740, 1460]` a 2×, revisa el rectángulo lógico que empieza en (360, 720) y mide 10 × 10. El borde derecho y el inferior quedan excluidos del intervalo.

## Límites y privacidad

- Usa PNG estáticos en sRGB de hasta 8 bits por canal y 25 megapíxeles. Si no hay perfil declarado, confirma que los archivos se exportaron en sRGB.
- Las diferencias en fuentes, rasterización, barras del sistema y sombras pueden producir píxeles distintos incluso con dimensiones correctas. Conserva la referencia original.
- Guarda los diseños privados, las capturas y los informes dentro de `.parity/`, que está excluida del control de versiones. Evita compartir tokens, datos de usuarios o enlaces de descarga temporales.
- El comparador se ejecuta localmente. El acceso de Codex a Figma y GitHub depende de los permisos que hayas autorizado.

## Contribuir

Para proponer un cambio, indica cómo reproducirlo e incluye una prueba con datos sintéticos cuando afecte al comparador. Si modificas la captura, identifica el SDK de Flutter y la plataforma donde verificaste el resultado. Consulta el [formato de skills de Codex](https://developers.openai.com/codex/skills/) para cambios en la instalación.
