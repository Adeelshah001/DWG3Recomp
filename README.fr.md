> [!NOTE]
> **Transparence sur l'utilisation de l'IA :** ce projet de recompilation a été développé entièrement à l'aide de l'IA.

<p align="center">
  <img src="assets/logo.webp" alt="Dynasty Warriors: Gundam 3" width="700">
</p>
<p align="center"><a href="README.md">English</a> · <strong>Français</strong> · <a href="README.de.md">Deutsch</a> · <a href="README.it.md">Italiano</a> · <a href="README.es.md">Español</a></p>
<p align="center">Une recompilation de Dynasty Warriors: Gundam 3 pour PC Windows.</p>
<p align="center"><a href="https://github.com/Adeelshah001/DWG3Recomp/releases/latest"><strong>Télécharger la dernière version</strong></a></p>
<p align="center"><a href="https://ko-fi.com/adeelshah"><img src="kofi-banner.png" alt="Me soutenir sur Ko-fi" width="300"></a></p>

## Fonctionnalités

- **Recompilation native pour PC Windows :** exécute nativement la version Xbox 360 USA/Europe (*Dynasty Warriors: Gundam 3*) sous Windows via DirectX 12, visant un gameplay fluide à 60 FPS avec passage automatique des logos d'introduction.
- **Menu Recomp en jeu (5 langues) :** s'ouvre à tout moment avec **L2**, **LT**, le **pavé tactile PS5** ou **F1** en anglais, français, allemand, italien ou espagnol, avec **Pause / Reprendre**, **Redémarrer**, **Quitter le jeu**, les options d'affichage/performance et la configuration complète des commandes.
- **Double audio intégré (changement à chaud) :** basculez entre les voix **anglaises** et **japonaises** directement depuis le Menu Recomp (synchronisation bidirectionnelle en direct avec l'option Langue audio du jeu) — changement instantané sans redémarrage ni seconde image disque.
- **5 langues de texte :** changez la langue du jeu et du Menu Recomp entre **anglais, français, allemand, italien et espagnol** avec redémarrage automatique via `DWG3R.exe`.
- **Résolution HD et options d'affichage :** mise à l'échelle en direct **720p / 1440p / 4K**, **Plein écran** mémorisé (`F11` / `Alt+Entrée`), **VSync** et **Compteur FPS** en haut à droite.
- **Champ de vision (FOV) étendu :** curseur **FOV réglable de Défaut (0 %) à +100 %** (par paliers de 5 %) avec ajustement du plan proche pour un rendu propre aux angles élargis.
- **Commandes personnalisées :** réaffectation complète pour **Clavier, PlayStation et Xbox** avec touches principales et alternatives ainsi que réglage de zone morte (`0–50 %`) par profil.
- **Lanceur autonome et mises à jour automatiques :** `DWG3R.exe` gère l'importation hors ligne de votre ISO et la préparation locale (avec cache incrémental), la création du raccourci Bureau, la conservation des sauvegardes et paramètres locaux lors des mises à jour, et la vérification automatique des nouvelles versions sur GitHub au lancement.

## Configuration requise

- Windows 10 ou 11, 64 bits.
- Un processeur x86-64-v3 (AVX2) et un GPU compatible DirectX 12.
- Votre propre **image ISO originale non modifiée Xbox 360 USA/Europe (*Dynasty Warriors: Gundam 3*)** (Title ID `4E4D0834`) ou son dossier extrait, obtenue légalement. Les versions japonaises (*Gundam Musou 3*), les mises à jour de titre et les images modifiées ne sont pas prises en charge.
- Un dossier local accessible en écriture avec suffisamment d'espace pour les données importées et les fichiers temporaires de préparation.

Aucun fichier du jeu n'est inclus. Aucun outil de développement ni SDK séparé n'est requis.

## Démarrage rapide

1. Téléchargez **DWG3Recomp.zip** depuis la [dernière version](https://github.com/Adeelshah001/DWG3Recomp/releases/latest).
2. Extrayez l'intégralité du ZIP dans un dossier accessible en écriture. Conservez tous les fichiers ensemble.
3. Placez éventuellement votre ISO Xbox 360 USA/Europe compatible dans le dossier **game**, puis lancez **DWG3R.exe**. Si aucune ISO n'y est trouvée, l'assistant vous demandera de sélectionner votre ISO ou votre fichier `default.xex` extrait.
4. Attendez la fin de l'importation et de la préparation initiales. Les lancements suivants réutilisent le jeu préparé.
5. Appuyez sur **L2**, **LT**, le **pavé tactile PS5** ou **F1** pour ouvrir le Menu Recomp (`F11` ou `Alt+Entrée` bascule le plein écran).

Sauvegardez via les menus du jeu avant de quitter ou de redémarrer. Les sauvegardes (`user-data`) et paramètres (`settings.ini`) restent dans votre installation locale et sont préservés lors des mises à jour. `DWG3R.exe` vérifie automatiquement les mises à jour GitHub au lancement.

## Licence

Le code source propre à ce projet (couche hôte, lanceur, scripts et correctifs du SDK) est distribué sous la licence **GNU General Public License v3.0** ; voir [LICENSE](LICENSE).

Réalisé avec [ReXGlue](https://github.com/rexglue/rexglue-sdk), basé sur [Xenia](https://github.com/xenia-project/xenia). Les composants tiers fournis conservent leurs propres licences (BSD-3-Clause, MIT, LGPL et autres) ; voir les [mentions de licence](THIRD_PARTY_LICENSE.txt). Ces mentions sont obligatoires et s'appliquent à toute version que vous distribuez.

Il s'agit d'un projet de fans non officiel. Le jeu original, le logo et les marques appartiennent à leurs ayants droit respectifs. Ce projet n'accorde aucun droit sur le contenu original du jeu et ne distribue ici ni code, ni ressources, ni exécutables du jeu.
