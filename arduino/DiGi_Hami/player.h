// GIF-Wiedergabe auf dem GC9A01
#pragma once
#include <Arduino.h>
#include <vector>

struct GifFile {
  String name;
  size_t size;
};

void playerBegin();
void playerLoop();
void playerStartTask();                // Animation in eigenem Task (empfohlen)
void playerLock();                     // fuer Zugriffe auf cfg aus anderen Tasks
void playerUnlock();
void playerEnableTurbo();              // nach dem WLAN-Start aufrufen
bool playerPlay(const String& name, bool remember = true);  // sofort abspielen
void playerNext();
void playerRestart();                  // aktuelle Animation neu zeichnen
void playerSuspend();                  // Datei schliessen (z. B. fuer Upload)
void playerResume(bool keepMessage = false);  // nach Suspend weiter
void playerApplyDisplay();             // Rotation/Helligkeit/Takt neu setzen (loescht das Bild)
void playerApplyBrightness();          // nur Helligkeit, ohne Neustart der Animation
void playerSetNight(bool active);      // Nachtruhe an/aus
bool playerNightActive();
void playerShowClock();                // Uhr jetzt anzeigen
void playerApplyClockMode();           // nach Aenderung von cfg.clockMode
bool playerClockActive();
void playerShowMessage(const String& title, const String& l1, const String& l2,
                       uint32_t ms, const String& qr = "");
void playerShowProgress(int pct);      // Fortschrittsring um die aktuelle Meldung
void playerWebBusy(bool busy);         // Webserver arbeitet -> Animation gibt mehr Rechenzeit ab
void playerBlockGif(const String& name);  // Datei nach Abstuerzen nicht automatisch spielen
String playerBlockedGif();
bool playerSeasonOk(const String& name);  // passt die Animation zur Jahreszeit?
String playerCurrent();
float playerFps();
bool playerTurbo();
uint32_t playerLastDecodeMs();
void playerFlushOdometer(bool force);  // km-Zaehler sichern
std::vector<GifFile> listGifs();
bool gifExists(const String& name);
bool isRunningAnimation(const String& name);
