> [!NOTE]
> **Dichiarazione sull'uso dell'IA:** questo progetto di ricompilazione è stato sviluppato interamente utilizzando l'IA.

<p align="center">
  <img src="assets/logo.webp" alt="Dynasty Warriors: Gundam 3" width="700">
</p>
<p align="center"><a href="README.md">English</a> · <a href="README.fr.md">Français</a> · <a href="README.de.md">Deutsch</a> · <strong>Italiano</strong> · <a href="README.es.md">Español</a></p>
<p align="center">Una ricompilazione di Dynasty Warriors: Gundam 3 per PC Windows.</p>
<p align="center"><a href="https://github.com/Adeelshah001/DWG3Recomp/releases/latest"><strong>Scarica l'ultima versione</strong></a></p>
<p align="center"><a href="https://ko-fi.com/adeelshah"><img src="kofi-banner.png" alt="Sostienimi su Ko-fi" width="300"></a></p>

## Funzionalità

- **Ricompilazione nativa per PC Windows:** esegue nativamente la versione Xbox 360 USA/Europa (*Dynasty Warriors: Gundam 3*) su Windows tramite DirectX 12, puntando a 60 FPS fluidi con salto automatico dei loghi iniziali.
- **Menu Recomp in gioco (5 lingue):** si apre in qualsiasi momento con **L2**, **LT**, il **touchpad PS5** o **F1** in inglese, francese, tedesco, italiano o spagnolo, con **Pausa / Riprendi**, **Riavvia**, **Esci dal gioco**, opzioni video/prestazioni e rimappatura completa dei comandi.
- **Doppio audio integrato (cambio in tempo reale):** passa tra voci **inglesi** e **giapponesi** direttamente dal Menu Recomp (sincronizzazione bidirezionale live con l'opzione Lingua audio del gioco) — cambio istantaneo senza riavvio e senza una seconda immagine disco.
- **5 lingue di testo:** cambia la lingua del gioco e del Menu Recomp tra **inglese, francese, tedesco, italiano e spagnolo** con riavvio automatico tramite `DWG3R.exe`.
- **Scalatura HD e opzioni schermo:** scalatura live **720p / 1440p / 4K**, **Schermo intero** memorizzato (`F11` / `Alt+Invio`), **VSync** e **Contatore FPS** in alto a destra.
- **Campo visivo (FOV) ampliato:** cursore **FOV regolabile da Predefinito (0%) a +100%** (a scatti del 5%) con regolazione del piano vicino per evitare tagli al terreno con inquadrature ampie.
- **Comandi personalizzati:** rimappatura completa per profili **Tastiera, PlayStation e Xbox** con tasti primari e alternativi più zona morta degli stick (`0–50%`) per profilo.
- **Launcher autonomo e aggiornamenti automatici:** `DWG3R.exe` gestisce l'importazione offline dell'ISO e la preparazione locale (con cache incrementale), la creazione del collegamento sul Desktop, la conservazione di salvataggi e impostazioni locali durante gli aggiornamenti e il controllo automatico delle release su GitHub all'avvio.

## Requisiti

- Windows 10 o 11, a 64 bit.
- Una CPU x86-64-v3 (AVX2) e una GPU compatibile con DirectX 12.
- La tua **immagine ISO originale non modificata Xbox 360 USA/Europa (*Dynasty Warriors: Gundam 3*)** (Title ID `4E4D0834`) o cartella estratta, ottenuta legalmente. Le versioni giapponesi (*Gundam Musou 3*), gli aggiornamenti titolo e le immagini modificate non sono supportati.
- Una cartella locale con permessi di scrittura e spazio sufficiente per i dati importati e i file temporanei di configurazione.

Non è incluso alcun file del gioco. Non è necessario installare separatamente strumenti di sviluppo o un SDK.

## Avvio rapido

1. Scarica **DWG3Recomp.zip** dall'[ultima versione](https://github.com/Adeelshah001/DWG3Recomp/releases/latest).
2. Estrai l'intero ZIP in una cartella con permessi di scrittura. Mantieni tutti i file insieme.
3. Se vuoi, inserisci la tua ISO Xbox 360 USA/Europa compatibile nella cartella **game**, quindi avvia **DWG3R.exe**. Se non viene trovata alcuna ISO, la procedura guidata ti chiederà di selezionare l'ISO o il file `default.xex` estratto.
4. Attendi il completamento dell'importazione e della preparazione iniziali. Gli avvii successivi riutilizzano il gioco già preparato.
5. Premi **L2**, **LT**, il **touchpad PS5** o **F1** per aprire il Menu Recomp (`F11` o `Alt+Invio` attiva/disattiva lo schermo intero).

Salva tramite i menu del gioco prima di uscire o riavviare. I salvataggi (`user-data`) e le impostazioni (`settings.ini`) rimangono nell'installazione locale e vengono preservati durante gli aggiornamenti. `DWG3R.exe` controlla automaticamente su GitHub eventuali nuove release all'avvio.

## Licenza

Il codice sorgente originale di questo progetto (livello host, launcher, script e patch dell'SDK) è distribuito con licenza **GNU General Public License v3.0**; consulta [LICENSE](LICENSE).

Realizzato con [ReXGlue](https://github.com/rexglue/rexglue-sdk), basato su [Xenia](https://github.com/xenia-project/xenia). I componenti di terze parti inclusi mantengono le proprie licenze (BSD-3-Clause, MIT, LGPL e altre); consulta le [note di licenza](THIRD_PARTY_LICENSE.txt). Queste note sono obbligatorie e si applicano a qualsiasi build distribuita.

Questo è un progetto amatoriale non ufficiale. Il gioco originale, il logo e i marchi appartengono ai rispettivi titolari dei diritti. Questo progetto non concede alcun diritto sui contenuti originali del gioco e non distribuisce qui codice, risorse o eseguibili del gioco.
