// ============================================================================
//  DiGi Hami v2 - Arduino-IDE-Version
//  (automatisch erzeugt aus src/main.cpp - Anleitung: ANLEITUNG.md)
//
//  Werkzeuge-Menue:
//    Board ............... ESP32C3 Dev Module
//    USB CDC On Boot ..... Enabled
//    Partition Scheme .... Custom  (nutzt partitions.csv aus diesem Ordner)
//  Bibliotheken (Bibliotheksverwalter):
//    LovyanGFX, AnimatedGIF, ArduinoJson
//  Einstellungen (Pins, Helligkeit, SPI-Takt ...): config.h
// ============================================================================
// ============================================================================
//  DiGi Hami v2 - digitaler Schreibtisch-Hamster
//  ESP32-C3 Super Mini + GC9A01 1,28" Rund-Display (240x240)
//
//  * fluessige GIF-Wiedergabe (LovyanGFX + DMA, AnimatedGIF "cooked"-Modus)
//  * Web-Oberflaeche: GIFs hochladen/verwalten, Playlist, Helligkeit,
//    Geschwindigkeit, Drehung, Nachtruhe, WLAN, Firmware-Update (OTA)
//  * Einrichtung per Access Point + Captive Portal (QR-Code auf dem Display)
//  * BOOT-Taste: kurz = naechste Animation, doppelt = Uhr, 2 s = Info,
//    10 s = WLAN-Daten und Web-Passwort loeschen
// ============================================================================
#include <Arduino.h>
#include <LittleFS.h>
#include <esp_ota_ops.h>
#include <esp_system.h>
#include "config.h"
#include "display.h"
#include "net.h"
#include "player.h"
#include "settings.h"

LGFX tft;

// Kennung im Firmware-Image: Die Web-Oberflaeche sucht beim Update nach diesem
// Text, um DiGi-Hami-Firmware und ihre Version zu erkennen.
extern "C" __attribute__((used)) const char HAMI_FW_TAG[] = "DIGIHAMI_FW:" HAMI_VERSION ";";

// ---------------------------------------------------------------------------
//  Selbstschutz
//  1. Neue Firmware muss sich erst bewaehren: Startet sie nicht sauber durch,
//     kehrt der Bootloader beim naechsten Start zur vorherigen Version zurueck.
//  2. Fuehrt eine Animation wiederholt zum Absturz, wird sie uebersprungen.
// ---------------------------------------------------------------------------
extern "C" bool verifyRollbackLater() { return true; }

extern char rtcLastGif[];  // player.cpp
RTC_NOINIT_ATTR static uint32_t crashMagic, crashCount;

static void checkCrashes() {
  esp_reset_reason_t r = esp_reset_reason();
  bool crashed = r == ESP_RST_PANIC || r == ESP_RST_INT_WDT || r == ESP_RST_TASK_WDT || r == ESP_RST_WDT;
  if (crashMagic != 0x48414D49 || !crashed) {
    crashMagic = 0x48414D49;
    crashCount = 0;
    rtcLastGif[0] = 0;
    if (!crashed) return;
  }
  rtcLastGif[MAX_NAME_LEN] = 0;
  if (!rtcLastGif[0]) {  // Absturz hatte nichts mit einer Animation zu tun
    Serial.println("[Sys] Neustart nach Absturz");
    return;
  }
  crashCount++;
  Serial.printf("[Sys] Absturz Nr. %u bei Animation %s\n", (unsigned)crashCount, rtcLastGif);
  if (crashCount >= 2) playerBlockGif(rtcLastGif);
  rtcLastGif[0] = 0;
}

static void healthLoop() {
  static bool confirmed = false;
  uint32_t now = millis();
  if (!confirmed && now > 20000 && netState() != NET_CONNECTING) {
    confirmed = true;
    esp_ota_mark_app_valid_cancel_rollback();
  }
  if (crashCount && now > 120000) crashCount = 0;
}

// ---------------------------------------------------------------------------
//  BOOT-Taste
// ---------------------------------------------------------------------------
static void buttonLoop() {
  static bool last = true;
  static uint32_t downAt = 0;
  static bool infoShown = false, resetShown = false;
  static uint32_t clickAt = 0;
  bool up = digitalRead(BTN_PIN);
  uint32_t now = millis();
  if (!up && last) {
    downAt = now;
    infoShown = resetShown = false;
  }
  if (!up) {
    uint32_t held = now - downAt;
    if (held > 10000 && !resetShown) {
      resetShown = true;
      playerShowMessage("Reset", "WLAN + Passwort", "geloescht", 3000);
      cfg.wifiSsid = "";
      cfg.wifiPass = "";
      settingsSaveWifi();
      cfg.adminPass = "";
      settingsSaveAdmin();
      delay(1500);
      ESP.restart();
    } else if (held > 2000 && !infoShown) {
      infoShown = true;
      netShowInfo();
    }
  }
  if (up && !last) {
    uint32_t held = now - downAt;
    if (held > 40 && held < 1000) {
      if (clickAt) {  // zweiter Druck innerhalb von 350 ms
        clickAt = 0;
        playerShowClock();
      } else {
        clickAt = now ? now : 1;
      }
    }
  }
  if (clickAt && up && now - clickAt > 350) {
    clickAt = 0;
    playerNext();
  }
  last = up;
}

// ---------------------------------------------------------------------------
void setup() {
#if ARDUINO_USB_CDC_ON_BOOT && ARDUINO_USB_MODE
  // Haengt der Hamster am PC, ohne dass jemand mitliest, wuerde sonst jede
  // Ausgabe bis zu 100 ms warten - und die Animation mit ihr.
  Serial.setTxBufferSize(1024);
  Serial.setTxTimeoutMs(1);
#endif
  Serial.begin(115200);
  delay(200);
  Serial.printf("\n\n=== DiGi Hami v%s ===  (%s)\n", HAMI_VERSION, HAMI_FW_TAG);

  pinMode(BTN_PIN, INPUT_PULLUP);

  if (!LittleFS.begin(true)) Serial.println("[FS] LittleFS konnte nicht gestartet werden!");
  if (!LittleFS.exists(GIF_DIR)) LittleFS.mkdir(GIF_DIR);
  Serial.printf("[FS] %u / %u KB belegt\n", (unsigned)(LittleFS.usedBytes() / 1024),
                (unsigned)(LittleFS.totalBytes() / 1024));

  settingsLoad();
  checkCrashes();

  tft.init();
  tft.setColorDepth(16);
  tft.fillScreen(TFT_BLACK);
  Serial.println("[TFT] GC9A01 initialisiert");

  playerBegin();
  netBegin();
  playerEnableTurbo();
  playerStartTask();   // Animation laeuft ab jetzt in eigenem Task
  Serial.printf("[Sys] Freier Heap: %u Bytes\n", ESP.getFreeHeap());
}

void loop() {
  netLoop();
  buttonLoop();
  healthLoop();

  static uint32_t lastNight = 0;
  if (millis() - lastNight > 5000) {
    lastNight = millis();
    netEvaluateNight();
  }
  delay(1);
}
