> [!NOTE]
> **Offenlegung der KI-Nutzung:** Dieses Rekompilierungsprojekt wurde vollständig mithilfe von KI entwickelt.

<p align="center">
  <img src="assets/logo.webp" alt="Dynasty Warriors: Gundam 3" width="700">
</p>
<p align="center"><a href="README.md">English</a> · <a href="README.fr.md">Français</a> · <strong>Deutsch</strong> · <a href="README.it.md">Italiano</a> · <a href="README.es.md">Español</a></p>
<p align="center">Eine Rekompilierung von Dynasty Warriors: Gundam 3 für Windows-PCs.</p>
<p align="center"><a href="https://github.com/Adeelshah001/DWG3Recomp/releases/latest"><strong>Neueste Version herunterladen</strong></a></p>
<p align="center"><a href="https://ko-fi.com/adeelshah"><img src="kofi-banner.png" alt="Unterstütze mich auf Ko-fi" width="300"></a></p>

## Funktionen

- **Native Windows-PC-Rekompilierung:** Führt die originale USA/Europa-Xbox-360-Version (*Dynasty Warriors: Gundam 3*) nativ unter Windows über DirectX 12 aus, ausgelegt auf flüssige 60 FPS mit automatischem Überspringen der Startlogos.
- **In-Game-Recomp-Menü (5 Sprachen):** Jederzeit über **L2**, **LT**, das **PS5-Touchpad** oder **F1** auf Englisch, Französisch, Deutsch, Italienisch oder Spanisch öffnen – mit **Pause / Fortsetzen**, **Neustart**, **Spiel beenden**, Anzeige-/Leistungsoptionen und vollständiger Steuerungskonfiguration.
- **Integriertes Dual-Audio (Live-Umschaltung):** Wechsle direkt im Recomp-Menü zwischen **englischer** und **japanischer** Sprachausgabe (bidirektionale Live-Synchronisierung mit der Audio-Sprachoption im Spiel) – sofortiger Wechsel ohne Neustart und ohne zweites Disc-Image.
- **5 Textsprachen:** Schalte Spiel und Recomp-Menü zwischen **Englisch, Französisch, Deutsch, Italienisch und Spanisch** um, mit automatischem Neustart über `DWG3R.exe`.
- **HD-Auflösungsskalierung & Anzeigeoptionen:** Live-Skalierung auf **720p / 1440p / 4K**, gespeicherter **Vollbildmodus** (`F11` / `Alt+Enter`), **VSync** und **FPS-Zähler** oben rechts.
- **Erweitertes Sichtfeld (FOV):** Anpassbarer **FOV-Regler von Standard (0 %) bis +100 %** (in 5-%-Schritten) mit angepasster Nahclipping-Ebene für saubere Darstellung bei weitem Blickwinkel.
- **Eigene Steuerung:** Vollständige Belegung für **Tastatur-, PlayStation- und Xbox-Profile** mit Haupt- und Alternativtasten sowie Deadzone-Einstellung (`0–50 %`) pro Profil.
- **Eigenständiger Launcher & automatische Updates:** `DWG3R.exe` übernimmt den Offline-ISO-Import und die lokale Vorbereitung (mit inkrementellem Cache), erstellt eine Desktop-Verknüpfung, erhält lokale Spielstände und Einstellungen bei Updates und prüft beim Start automatisch auf neue GitHub-Releases.

## Systemanforderungen

- Windows 10 oder 11, 64 Bit.
- Eine x86-64-v3-CPU (AVX2) und eine DirectX-12-fähige GPU.
- Deine eigene, legal erworbene, originale und unmodifizierte **USA/Europa-Xbox-360-ISO von *Dynasty Warriors: Gundam 3*** (Title ID `4E4D0834`) oder der entpackte Ordner. Japanische (*Gundam Musou 3*), Titel-Update- und modifizierte Abbilder werden nicht unterstützt.
- Ein beschreibbarer lokaler Ordner mit Platz für importierte Spieldaten und temporäre Installationsdateien.

Es sind keine Spieldateien enthalten. Separate Entwicklerwerkzeuge oder eine SDK-Installation sind nicht erforderlich.

## Schnellstart

1. Lade **DWG3Recomp.zip** von der [neuesten Version](https://github.com/Adeelshah001/DWG3Recomp/releases/latest) herunter.
2. Entpacke die gesamte ZIP-Datei in einen beschreibbaren Ordner. Belasse alle enthaltenen Dateien zusammen.
3. Lege optional deine unterstützte USA/Europa-Xbox-360-ISO in den Ordner **game** und starte **DWG3R.exe**. Wird dort keine unterstützte ISO gefunden, fordert dich die Einrichtung zur Auswahl deiner ISO oder entpackten `default.xex` auf.
4. Warte, bis der erstmalige Import und die Vorbereitung abgeschlossen sind. Bei späteren Starts wird das vorbereitete Spiel wiederverwendet.
5. Drücke **L2**, **LT**, das **PS5-Touchpad** oder **F1**, um das Recomp-Menü zu öffnen (`F11` oder `Alt+Enter` schaltet Vollbild um).

Speichere über die Spielmenüs, bevor du das Spiel beendest oder neu startest. Spielstände (`user-data`) und Einstellungen (`settings.ini`) bleiben in deiner lokalen Installation und werden bei Updates behalten. `DWG3R.exe` prüft beim Start automatisch auf GitHub nach neuen Versionen.

## Lizenz

Der eigene Quellcode dieses Projekts (Host-Schicht, Launcher, Skripte und SDK-Patches) steht unter der **GNU General Public License v3.0**; siehe [LICENSE](LICENSE).

Erstellt mit [ReXGlue](https://github.com/rexglue/rexglue-sdk), das auf [Xenia](https://github.com/xenia-project/xenia) basiert. Mitgelieferte Drittanbieterkomponenten behalten ihre eigenen Lizenzen (BSD-3-Clause, MIT, LGPL und weitere); siehe [Lizenzhinweise](THIRD_PARTY_LICENSE.txt). Diese Hinweise sind verpflichtend und gelten für jede von dir verbreitete Version.

Dies ist ein inoffizielles Fanprojekt. Das Originalspiel, das Logo und die Marken gehören ihren jeweiligen Rechteinhabern. Dieses Projekt gewährt keine Rechte an den Originalspielinhalten und verbreitet hier weder Spielcode noch Spielressourcen oder ausführbare Spieldateien.
