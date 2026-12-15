# STEEZE Freeski

3D-Freestyle-Skispiel für den Browser.

## Auf GitHub Pages stellen

1. Auf github.com einloggen, oben rechts **+** und **New repository** wählen.
2. Einen Namen eingeben, zum Beispiel `steeze`. **Public** auswählen und auf **Create repository** klicken.
3. Auf der neuen Seite auf den Link **uploading an existing file** klicken.
4. Die ZIP zuerst entpacken. Dann den **Inhalt** des Ordners hineinziehen (nicht die ZIP und nicht den Ordner selbst). `index.html` muss ganz oben liegen.
5. Warten, bis alles hochgeladen ist, dann **Commit changes** klicken.
6. Auf **Settings**, dann links auf **Pages** gehen. Bei *Branch* `main` und `/ (root)` wählen und **Save** klicken.
7. Ein paar Minuten warten. Die Adresse ist dann `https://DEIN-NAME.github.io/steeze/`.

## Update machen

1. Im Repository auf **Add file** und **Upload files** klicken.
2. Die geänderten Dateien hineinziehen. Gleicher Name und gleicher Ordner ersetzt die alte Datei.
3. **Commit changes** klicken, kurz warten und die Seite mit Strg + F5 neu laden.

Alte Versionen findest du unter **Commits**.

## Update-Fenster ändern

`neuigkeiten.txt` öffnen, auf den Stift klicken, **Version** erhöhen und den Text ändern, dann **Commit changes**. Das Fenster erscheint bei jedem Spieler einmal pro Version.

## Was ist wo

| Datei | Inhalt |
| --- | --- |
| `index.html` | Seite, Menüs und Aussehen |
| `neuigkeiten.txt` | Text im Update-Fenster |
| `firebase.txt` | Verbindung zu deinem Firebase-Projekt. Bei Updates nie überschreiben |
| `online.js` | Anmeldung, Freunde, Chat, Rangliste |
| `game.js` | das fertige Spiel (wird aus `quellcode` gebaut, nicht von Hand ändern) |
| `skier.json` | Fahrer und Animationen |
| `maps/` | Gelände und Bilder der Maps |
| `quellcode/` | Code zum Weiterbauen, für die Website selbst nicht nötig |

Zum Bauen mit Node.js: im Ordner `quellcode` erst `npm install`, dann `npm run build`.

Ein Doppelklick auf `index.html` am eigenen PC funktioniert nicht. Das Spiel muss auf einer Website liegen.

Anmeldung, Freunde, Chat, Mitspieler und die gemeinsame Rangliste laufen erst, wenn `firebase.txt` ausgefüllt ist. Die Anleitung steht in `ONLINE-EINRICHTEN.md`.
