# Anmeldung, Freunde, Chat und Mitspieler einschalten

Dafür braucht die Website einen Ort, der Konten und Nachrichten speichert. Das macht Firebase von Google. Du brauchst nur ein Google-Konto und keine Zahlungsdaten. Dauer: etwa 10 Minuten, nur einmal.

Die Knöpfe in Firebase heissen je nach Sprache etwas anders.

## 1. Projekt erstellen
1. Öffne https://console.firebase.google.com und logge dich ein.
2. Erstelle ein neues Projekt, zum Beispiel `steeze`. Google Analytics kannst du ausschalten.
3. Bleib beim Gratis-Plan **Spark**.

## 2. Anmeldung einschalten
1. Links auf **Security**, dann **Authentication** und **Get started**.
2. Im Tab **Sign-in method** auf **Email/Password** klicken.
3. Den ersten Schalter (**Enable**) einschalten und **Save** klicken. „Email link“ bleibt aus.

Deine Spieler brauchen trotzdem keine E-Mail, nur einen Namen und ein Passwort.

## 3. Datenbank erstellen
1. Links auf **Databases & Storage**, dann **Realtime Database**. Nicht Firestore nehmen!
2. Auf **Create database** klicken und als Ort **Belgium (europe-west1)** wählen.
3. **Locked mode** (gesperrter Modus) wählen und einschalten.

## 4. Regeln einfügen (wichtig für die Sicherheit)
1. In der Realtime Database oben auf den Tab **Rules** klicken.
2. Alles löschen, was dort steht.
3. Den ganzen Inhalt der Datei `firebase-regeln.json` einfügen und **Publish** klicken.

## 5. Verbindung kopieren
1. Oben links auf das Zahnrad und dann **Project settings** klicken.
2. Unten bei **Your apps** auf das Web-Symbol `</>` klicken. Name: `steeze`. „Firebase Hosting“ nicht ankreuzen.
3. Du siehst einen Block, der mit `const firebaseConfig = {` anfängt. Kopiere ihn bis zur schliessenden Klammer `};`.
4. Prüfe, dass eine Zeile mit `databaseURL` dabei ist. Wenn nicht, war Schritt 3 noch nicht fertig. Lade die Seite dann neu.

## 6. Auf der Website eintragen
1. Öffne auf GitHub die Datei `firebase.txt` und klicke auf den Stift.
2. Füge den Block ganz unten ein und klicke auf **Commit changes**.
3. Warte ein paar Minuten und lade das Spiel mit Strg + F5 neu. Jetzt kommt die Frage nach dem Namen.

## 7. Admin-Modus einrichten (Leute sperren)
1. Melde dich im Spiel mit deinem eigenen Konto an.
2. Firebase: **Realtime Database**, Tab **Data**.
3. Fahre mit der Maus über die oberste Zeile und klicke auf das **+**. Name: `secret`. Dann dort nochmal auf **+** und zwei Einträge anlegen:
   - `name`: dein Spielername, genau gleich geschrieben (grosse und kleine Buchstaben)
   - `pw`: dein Admin-Passwort
4. Im Spiel: Handy, **Konto**, **Admin-Modus**, Passwort eingeben.

Das Passwort steht nur in deiner Datenbank. Schreib es nie in eine Datei auf GitHub, die kann jeder lesen. Nach 2 falschen Versuchen ist der Admin-Modus gesperrt. Entsperren: in der Datenbank den Eintrag `adminTry` löschen.

## Gut zu wissen
- Der `apiKey` in der Datei ist kein Geheimnis. Er sagt nur, zu welchem Projekt die Seite gehört. Geschützt wird alles durch die Regeln aus Schritt 4. Falls GitHub dich vor einem „Google API Key“ warnt, ist das hier in Ordnung.
- Passwörter sieht niemand, auch du nicht. Wenn jemand seins vergisst, lösch das Konto in Firebase unter Authentication. Danach muss auch der Eintrag unter `names` und `users` in der Datenbank weg, sonst bleibt der Name besetzt.
- Meldungen von Spielern stehen in der Realtime Database unter `reports`.
- Du kannst als Besitzer alle Chats in der Datenbank lesen. Sag das deinen Mitspielern.
- Die Rangliste prüft nur, ob Werte möglich sind. Wer sich gut auskennt, kann trotzdem schummeln. Falsche Einträge löschst du unter `board` und `times`.
