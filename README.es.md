> [!NOTE]
> **Declaración sobre el uso de IA:** este proyecto de recompilación se ha desarrollado íntegramente mediante IA.

<p align="center">
  <img src="assets/logo.webp" alt="Dynasty Warriors: Gundam 3" width="700">
</p>
<p align="center"><a href="README.md">English</a> · <a href="README.fr.md">Français</a> · <a href="README.de.md">Deutsch</a> · <a href="README.it.md">Italiano</a> · <strong>Español</strong></p>
<p align="center">Una recompilación de Dynasty Warriors: Gundam 3 para PC con Windows.</p>
<p align="center"><a href="https://github.com/Adeelshah001/DWG3Recomp/releases/latest"><strong>Descargar la última versión</strong></a></p>
<p align="center"><a href="https://ko-fi.com/adeelshah"><img src="kofi-banner.png" alt="Apóyame en Ko-fi" width="300"></a></p>

## Características

- **Recompilación nativa para PC Windows:** ejecuta de forma nativa la versión comercial de Xbox 360 de USA/Europa (*Dynasty Warriors: Gundam 3*) en Windows mediante DirectX 12, orientada a 60 FPS fluidos con omisión automática de los logotipos de inicio.
- **Menú Recomp en el juego (5 idiomas):** ábrelo en cualquier momento con **L2**, **LT**, el **panel táctil de PS5** o **F1** en inglés, francés, alemán, italiano o español, con **Pausar / Reanudar**, **Reiniciar**, **Salir del juego**, opciones de pantalla/rendimiento y reasignación completa de controles.
- **Audio dual integrado (cambio en vivo):** alterna entre voces en **inglés** y **japonés** directamente desde el Menú Recomp (sincronización bidireccional en vivo con el ajuste de Idioma de audio del juego) — cambio instantáneo sin reiniciar y sin necesitar una segunda imagen de disco.
- **5 idiomas de texto:** cambia el juego y el Menú Recomp entre **inglés, francés, alemán, italiano y español** con reinicio automático mediante `DWG3R.exe`.
- **Escalado HD y opciones de pantalla:** escalado en vivo **720p / 1440p / 4K**, **Pantalla completa** persistente (`F11` / `Alt+Enter`), **VSync** y **Contador de FPS** en la esquina superior derecha.
- **Campo de visión (FOV) ampliado:** deslizador **FOV ajustable desde Predeterminado (0 %) hasta +100 %** (en pasos del 5 %) con ajuste del plano cercano para evitar recortes del suelo con ángulos amplios.
- **Controles personalizados:** reasignación completa para perfiles de **Teclado, PlayStation y Xbox** con teclas principales y alternativas, además de zona muerta de sticks (`0–50 %`) por perfil.
- **Lanzador autónomo y actualizaciones automáticas:** `DWG3R.exe` gestiona la importación sin conexión de tu ISO y la preparación local (con caché incremental), la creación del acceso directo en el Escritorio, la conservación de partidas y ajustes locales tras actualizar y la comprobación automática de nuevas versiones en GitHub al iniciar.

## Requisitos

- Windows 10 u 11, de 64 bits.
- Una CPU x86-64-v3 (AVX2) y una GPU compatible con DirectX 12.
- Tu propia **imagen ISO original sin modificar de Xbox 360 de USA/Europa (*Dynasty Warriors: Gundam 3*)** (Title ID `4E4D0834`) o carpeta extraída, obtenida legalmente. No se admiten versiones japonesas (*Gundam Musou 3*), actualizaciones de título ni imágenes modificadas.
- Una carpeta local con permisos de escritura y espacio para los datos importados del juego y los archivos temporales de configuración.

No se incluye ningún archivo del juego. No es necesario instalar herramientas de desarrollo ni un SDK por separado.

## Inicio rápido

1. Descarga **DWG3Recomp.zip** desde la [última versión](https://github.com/Adeelshah001/DWG3Recomp/releases/latest).
2. Extrae el ZIP completo en una carpeta con permisos de escritura. Mantén juntos todos los archivos.
3. Opcionalmente, coloca tu ISO compatible de Xbox 360 (USA/Europa) en la carpeta **game** y ejecuta **DWG3R.exe**. Si no se encuentra ninguna ISO ahí, el asistente te pedirá elegir tu ISO o tu archivo `default.xex` extraído.
4. Espera a que terminen la importación y la preparación iniciales. Los siguientes inicios reutilizan el juego preparado.
5. Pulsa **L2**, **LT**, el **panel táctil de PS5** o **F1** para abrir el Menú Recomp (`F11` o `Alt+Enter` alterna pantalla completa).

Guarda la partida desde los menús del juego antes de salir o reiniciar. Las partidas guardadas (`user-data`) y los ajustes (`settings.ini`) permanecen en tu instalación local y se conservan al actualizar. `DWG3R.exe` busca automáticamente nuevas versiones en GitHub al iniciar.

## Licencia

El código fuente original de este proyecto (la capa anfitriona, el lanzador, los scripts y los parches del SDK) se distribuye bajo la **GNU General Public License v3.0**; consulta [LICENSE](LICENSE).

Creado con [ReXGlue](https://github.com/rexglue/rexglue-sdk), basado en [Xenia](https://github.com/xenia-project/xenia). Los componentes de terceros incluidos conservan sus propias licencias (BSD-3-Clause, MIT, LGPL y otras); consulta los [avisos de licencia](THIRD_PARTY_LICENSE.txt). Estos avisos son obligatorios y se aplican a cualquier compilación que distribuyas.

Este es un proyecto de aficionados no oficial. El juego original, el logotipo y las marcas pertenecen a sus respectivos titulares de derechos. Este proyecto no concede derechos sobre el contenido original del juego ni distribuye aquí código, recursos o ejecutables del juego.
