#include "player.h"
#include <AnimatedGIF.h>
#include <LittleFS.h>
#include <algorithm>
#include <esp_task_wdt.h>
#include <time.h>
#include "config.h"
#include "display.h"
#include "settings.h"
#include "clockface.h"

// ---------------------------------------------------------------------------
//  Eigener FreeRTOS-Task fuer die Animation
//  Der C3 hat nur einen Kern. Laeuft die Animation in einem Task mit hoeherer
//  Prioritaet als loop() (Webserver), unterbricht sie laufende Uebertragungen
//  statt auf sie zu warten -> kein Ruckeln, wenn der Browser Daten laedt.
//  Alle oeffentlichen player*-Funktionen sind ueber einen rekursiven Mutex
//  abgesichert.
// ---------------------------------------------------------------------------
static SemaphoreHandle_t pmtx = nullptr;
struct PlayerGuard {
  PlayerGuard() { if (pmtx) xSemaphoreTakeRecursive(pmtx, portMAX_DELAY); }
  ~PlayerGuard() { if (pmtx) xSemaphoreGiveRecursive(pmtx); }
};
#define PLOCK PlayerGuard _pg
void playerLock() { if (pmtx) xSemaphoreTakeRecursive(pmtx, portMAX_DELAY); }
void playerUnlock() { if (pmtx) xSemaphoreGiveRecursive(pmtx); }

// ---------------------------------------------------------------------------
//  Puffer
// ---------------------------------------------------------------------------
static AnimatedGIF gif;
// Frame-Puffer fuer den "cooked"-Modus (8 bit Index pro Pixel + 3 Zeilen
// Arbeitsbereich). Statisch -> keine Heap-Fragmentierung.
static uint8_t frameBuf[DISPLAY_W * (DISPLAY_H + 3)];
static uint8_t* turboBuf = nullptr;

// Doppelter Streifenpuffer fuer DMA (16 Zeilen a 240 Pixel)
static constexpr int STRIP_PX = DISPLAY_W * 16;
static uint16_t strip[2][STRIP_PX];
static int stripCur = 0, stripX = 0, stripY = 0, stripW = 0, stripLines = 0;
static int offX = 0, offY = 0;      // Zentrierung kleinerer GIFs
static uint16_t dimScale = 256;     // Software-Helligkeit (256 = 100 %)
static uint16_t fade = 256;         // Ueberblenden (0 = schwarz, 256 = voll)

// Farbtabelle: Palette des GIFs, bereits abgedunkelt. Wird einmal berechnet
// statt fuer jeden der 57.600 Pixel - Dimmen kostet damit nichts mehr.
static uint16_t basePal[256];       // Originalpalette (RGB565, Big Endian)
static uint16_t lut[256];           // basePal * Helligkeit * Ueberblendung
static bool lutDirty = true;
static bool rawMode = false;        // GIF mit lokalen Farbpaletten
static bool firstFrame = false;     // naechstes Bild ist das erste dieses GIFs

// Sichtbarer Bereich des runden Displays je 16-Zeilen-Block: Was ausserhalb
// des Kreises liegt, wird gar nicht erst uebertragen (~17 % weniger Daten).
static uint8_t bandX0[DISPLAY_H / 16], bandX1[DISPLAY_H / 16];

// ---------------------------------------------------------------------------
//  Zustand
// ---------------------------------------------------------------------------
static File gifFile;
static bool isOpen = false;
static bool suspended = false;
static String curName;
static uint32_t nextFrameAt = 0;
static uint32_t shownSince = 0;     // seit wann laeuft die aktuelle Animation
static bool nightActive = false;
static bool nightOverride = false;  // Nutzer hat nachts manuell etwas gestartet
// Uhr
static bool clockActive = false;
static uint32_t clockUntil = 0;     // 0 = unbegrenzt (Uhr-Modus "immer")
static uint32_t returnClockAt = 0;  // Uhr-Modus "immer": Animation nur bis hierher
static bool displayAsleep = false;
static uint32_t holdUntil = 0;      // Meldung auf dem Display bis ...
static bool holding = false;
static uint32_t lastErrorShown = 0;
static volatile bool webBusy = false;
static String blockedGif;           // hat mehrfach zum Absturz gefuehrt
static uint32_t clockTick = 0;      // fuer den Kilometerzaehler der Uhr

// Datei, die gerade dekodiert wird (sonst leer). Ueberlebt einen Absturz im
// RTC-Speicher, damit main.cpp danach die schuldige Datei kennt. Stuerzt etwas
// anderes ab, z. B. das WLAN, ist der Eintrag leer und niemand wird beschuldigt.
RTC_NOINIT_ATTR char rtcLastGif[MAX_NAME_LEN + 1];

// Statistik
static uint32_t fpsFrames = 0, fpsT0 = 0, lastDecode = 0;
static float fps = 0;
static double odoPending = 0;
static uint32_t odoLastSave = 0;

// ---------------------------------------------------------------------------
//  Datei-Callbacks fuer AnimatedGIF
// ---------------------------------------------------------------------------
static void* cbOpen(const char* fname, int32_t* pSize) {
  gifFile = LittleFS.open(fname, "r");
  if (!gifFile) return nullptr;
  *pSize = gifFile.size();
  return (void*)&gifFile;
}
static void cbClose(void* h) {
  File* f = static_cast<File*>(h);
  if (f) f->close();
}
static int32_t cbRead(GIFFILE* pFile, uint8_t* pBuf, int32_t iLen) {
  File* f = static_cast<File*>(pFile->fHandle);
  int32_t n = iLen;
  if ((pFile->iSize - pFile->iPos) < iLen) n = pFile->iSize - pFile->iPos - 1;  // s. AnimatedGIF-Doku
  if (n <= 0) return 0;
  n = (int32_t)f->read(pBuf, n);
  pFile->iPos = f->position();
  return n;
}
static int32_t cbSeek(GIFFILE* pFile, int32_t pos) {
  File* f = static_cast<File*>(pFile->fHandle);
  f->seek(pos);
  pFile->iPos = (int32_t)f->position();
  return pFile->iPos;
}

// ---------------------------------------------------------------------------
//  Zeichnen: fertige RGB565-Zeilen sammeln und per DMA rausschieben
// ---------------------------------------------------------------------------
static void flushStrip() {
  if (!stripLines) return;
  tft.pushImageDMA(offX + stripX, offY + stripY, stripW, stripLines, (const lgfx::swap565_t*)strip[stripCur]);
  stripCur ^= 1;
  stripLines = 0;
}

static inline uint16_t dimPixel(uint16_t be) {
  uint16_t v = (uint16_t)((be >> 8) | (be << 8));
  uint32_t r = ((v >> 11) & 31) * dimScale >> 8;
  uint32_t g = ((v >> 5) & 63) * dimScale >> 8;
  uint32_t b = (v & 31) * dimScale >> 8;
  v = (uint16_t)((r << 11) | (g << 5) | b);
  return (uint16_t)((v >> 8) | (v << 8));
}

static void buildBands() {
  const float r = DISPLAY_W / 2.0f;
  for (int b = 0; b < DISPLAY_H / 16; b++) {
    // breiteste Zeile des Blocks (die, die der Mitte am naechsten liegt)
    float y0 = b * 16 - r, y1 = b * 16 + 15 - r;
    float dy = (y0 <= 0 && y1 >= 0) ? 0 : fminf(fabsf(y0), fabsf(y1));
    int half = (int)ceilf(sqrtf(r * r - dy * dy)) + 1;
    bandX0[b] = (uint8_t)max(0, (int)r - half);
    bandX1[b] = (uint8_t)min(DISPLAY_W, (int)r + half);  // exklusiv
  }
}

static void rebuildLut() {
  uint32_t scale = (uint32_t)dimScale * fade >> 8;
  if (scale >= 256) {
    memcpy(lut, basePal, sizeof(lut));
  } else {
    uint16_t keep = dimScale;
    dimScale = (uint16_t)scale;
    for (int i = 0; i < 256; i++) lut[i] = dimPixel(basePal[i]);
    dimScale = keep;
  }
  lutDirty = false;
}

// Eine Zeile aus dem 8-Bit-Framepuffer zum Display schicken (x, y, w im GIF)
static void pushRow(int y, int x, int w, int canvasW) {
  int sy = offY + y;
  if (sy < 0 || sy >= DISPLAY_H) return;
  int a = max(offX + x, (int)bandX0[sy >> 4]), b = min(offX + x + w, (int)bandX1[sy >> 4]);
  if (b <= a) return;
  x = a - offX;
  w = b - a;
  if (stripLines && (x != stripX || w != stripW || y != stripY + stripLines || (stripLines + 1) * w > STRIP_PX))
    flushStrip();
  if (!stripLines) {
    stripX = x;
    stripY = y;
    stripW = w;
  }
  const uint8_t* idx = frameBuf + y * canvasW + x;
  uint16_t* dst = strip[stripCur] + stripLines * w;
  for (int i = 0; i < w; i++) dst[i] = lut[idx[i]];
  stripLines++;
}

static void cbDraw(GIFDRAW* d) {
  if (lutDirty) {
    memcpy(basePal, d->pPalette, sizeof(basePal));
    rebuildLut();
  }
  // Hinweis: d->pPixels (die "cooked"-Zeile) ist in AnimatedGIF 2.2.0 an
  // transparenten Stellen fehlerhaft (wird nicht beschrieben). Darum lesen wir
  // die korrekt zusammengefuehrte Zeile direkt aus dem 8-Bit-Framepuffer.
  int y = d->iY + d->y, w = d->iWidth;
  if (y >= DISPLAY_H || d->iX >= d->iCanvasWidth) return;
  if (d->iX + w > d->iCanvasWidth) w = d->iCanvasWidth - d->iX;
  pushRow(y, d->iX, w, d->iCanvasWidth);
}

// Aktuelles Bild komplett neu ausgeben (nach Helligkeitswechsel, Ueberblenden)
static void repaint() {
  if (!isOpen || rawMode) return;
  rebuildLut();
  int cw = gif.getCanvasWidth(), ch = gif.getCanvasHeight();
  tft.startWrite();
  for (int y = 0; y < ch; y++) pushRow(y, 0, cw, cw);
  flushStrip();
  tft.waitDMA();
  tft.endWrite();
}

static void fadeSteps(int from, int to) {
  const int steps = 6;
  for (int i = 1; i <= steps; i++) {
    fade = (uint16_t)(from + (to - from) * i / steps);
    repaint();
  }
  lutDirty = false;
}

static void fadeOut() {
  if (isOpen && !rawMode && !firstFrame && !displayAsleep) fadeSteps(256, 0);
}

// Zweiter Pfad fuer GIFs mit lokalen Farbpaletten pro Frame: Diese lassen sich
// nicht im 8-Bit-Framepuffer zusammenfuehren. Hier werden nur die deckenden
// Pixel direkt aufs Display geschrieben - das Display selbst haelt das
// vorherige Bild (wie in v1.0).
static uint16_t rawLine[DISPLAY_W];

static void cbDrawRaw(GIFDRAW* d) {
  int y = d->iY + d->y;
  if (y >= DISPLAY_H) return;
  int w = d->iWidth;
  if (d->iX + w > DISPLAY_W) w = DISPLAY_W - d->iX;
  if (w <= 0) return;
  const uint8_t* s = d->pPixels;
  if (d->y == 0 || lutDirty) {  // jedes Bild kann eine eigene Palette haben
    memcpy(basePal, d->pPalette, sizeof(basePal));
    rebuildLut();
  }
  auto px = [](uint8_t c) -> uint16_t { return lut[c]; };
  if (!d->ucHasTransparency) {
    for (int i = 0; i < w; i++) rawLine[i] = px(s[i]);
    tft.pushImage(offX + d->iX, offY + y, w, 1, (const lgfx::swap565_t*)rawLine);
    return;
  }
  uint8_t tr = d->ucTransparent;
  bool restoreBg = d->ucDisposalMethod == 2;
  int x = 0;
  while (x < w) {
    int n = 0;
    while (x + n < w && (s[x + n] != tr || restoreBg)) {
      uint8_t c = s[x + n];
      rawLine[n] = (c == tr) ? px(d->ucBackground) : px(c);
      n++;
    }
    if (n) {
      tft.pushImage(offX + d->iX + x, offY + y, n, 1, (const lgfx::swap565_t*)rawLine);
      x += n;
    }
    while (x < w && s[x] == tr && !restoreBg) x++;
  }
}

// Geht die Dateistruktur durch: 0 = normal, 1 = Bilder mit eigener Farbpalette,
// -1 = defekt (Bild ragt ueber die Flaeche hinaus, wuerde fremden Speicher treffen)
static int gifCheck(const String& path) {
  File f = LittleFS.open(path, "r");
  if (!f) return -1;
  uint8_t h[13];
  int local = 0;
  if (f.read(h, 13) != 13) {
    f.close();
    return -1;
  }
  int cw = h[6] | h[7] << 8, ch = h[8] | h[9] << 8;
  if (h[10] & 0x80) f.seek(f.position() + 3 * (1 << ((h[10] & 7) + 1)));
  auto skipBlocks = [&]() {
    for (int guard = 0; guard < 100000; guard++) {
      int len = f.read();
      if (len <= 0) return;
      f.seek(f.position() + len);
    }
  };
  for (int guard = 0; guard < 5000; guard++) {
    int b = f.read();
    if (b == 0x21) {
      f.read();
      skipBlocks();
    } else if (b == 0x2C) {
      uint8_t desc[9];
      if (f.read(desc, 9) != 9) break;
      if ((desc[0] | desc[1] << 8) + (desc[4] | desc[5] << 8) > cw ||
          (desc[2] | desc[3] << 8) + (desc[6] | desc[7] << 8) > ch) {
        local = -1;
        break;
      }
      if (desc[8] & 0x80) {
        local = 1;
        f.seek(f.position() + 3 * (1 << ((desc[8] & 7) + 1)));
      }
      f.read();  // LZW-Mindestcodegroesse
      skipBlocks();
    } else {
      break;  // 0x3B (Ende) oder kaputt
    }
  }
  f.close();
  return local;
}

// ---------------------------------------------------------------------------
//  Hilfsfunktionen
// ---------------------------------------------------------------------------
static String pathOf(const String& name) { return String(GIF_DIR) + "/" + name; }

bool gifExists(const String& name) { return name.length() && LittleFS.exists(pathOf(name)); }

std::vector<GifFile> listGifs() {
  std::vector<GifFile> out;
  File dir = LittleFS.open(GIF_DIR);
  if (!dir || !dir.isDirectory()) return out;
  File f = dir.openNextFile();
  while (f) {
    if (!f.isDirectory()) {
      String n = f.name();
      int slash = n.lastIndexOf('/');
      if (slash >= 0) n = n.substring(slash + 1);
      String lower = n;
      lower.toLowerCase();
      if (lower.endsWith(".gif")) out.push_back({n, (size_t)f.size()});
    }
    f = dir.openNextFile();
  }
  std::sort(out.begin(), out.end(), [](const GifFile& a, const GifFile& b) { return a.name < b.name; });
  return out;
}

bool isRunningAnimation(const String& name) {
  String n = name;
  n.toLowerCase();
  static const char* still[] = {"schlaf", "sleep", "snack", "hallo", "hello", "idle", "putz", "gaehn",
                               "kaffee", "hantel", "halloween", "weihnacht", "silvester", "geburtstag"};
  for (auto s : still)
    if (n.indexOf(s) >= 0) return false;
  return true;
}

// Feiertags-Animationen erkennt man am Dateinamen. Ohne gueltige Uhrzeit
// werden sie uebersprungen; von Hand abspielen geht immer.
// from..to = Saison (laeuft in der Playlist mit), day1..day2 = die Festtage
// selbst (jede zweite Animation ist die besondere). Werte: Monat*100 + Tag
struct Season { const char* key; uint16_t from, to, day1, day2; };
static const Season seasons[] = {
    {"halloween", 1015, 1101, 1031, 1031},
    {"weihnacht", 1201, 1227, 1224, 1226}, {"xmas", 1201, 1227, 1224, 1226},
    {"silvester", 1230, 102, 1231, 101},   {"neujahr", 1230, 102, 1231, 101},
};

static bool inDays(uint16_t from, uint16_t to) {
  time_t now = time(nullptr);
  if (now < 1700000000) return false;
  struct tm t;
  localtime_r(&now, &t);
  uint16_t d = (t.tm_mon + 1) * 100 + t.tm_mday;
  return from <= to ? (d >= from && d <= to) : (d >= from || d <= to);
}

bool playerSeasonOk(const String& name) {
  if (!cfg.season) return true;
  for (auto& s : seasons)
    if (name.indexOf(s.key) >= 0) return inDays(s.from, s.to);
  return true;
}

// Ist heute der Festtag zu dieser Animation?
static bool isFestive(const String& name) {
  if (!cfg.season) return false;
  for (auto& s : seasons)
    if (name.indexOf(s.key) >= 0) return inDays(s.day1, s.day2);
  return false;
}

void playerBlockGif(const String& name) { blockedGif = name; }
String playerBlockedGif() { return blockedGif; }

// Nachts "Schlafen" oder "Display aus" -> keine Playlist, keine Uhr
static bool quietNight() { return nightActive && cfg.nightAction != NIGHT_DIM; }

static void applyBrightness() {
  uint8_t pct = cfg.brightness;
  if (nightActive && cfg.nightAction == NIGHT_DIM) pct = cfg.nightDim;
#if TFT_BL >= 0
  tft.setBrightness((uint8_t)(pct * 255 / 100));
  dimScale = 256;
#else
  // quadratische Kurve -> gleichmaessiger wahrgenommene Abstufung
  uint32_t s = (uint32_t)pct * pct * 256 / 10000;
  dimScale = s < 8 ? 8 : (s > 256 ? 256 : s);
#endif
  lutDirty = true;
}

void playerApplyDisplay() {
  PLOCK;
  tft.setSpiClock(cfg.spiMhz ? cfg.spiMhz * 1000000UL : TFT_SPI_HZ);
  tft.setRotation(cfg.rotation & 3);
  applyBrightness();
  tft.fillScreen(TFT_BLACK);
}

static void closeGif() {
  if (isOpen) {
    gif.close();
    isOpen = false;
  }
  if (clockActive) {
    clockFaceStop(gif);
    clockActive = false;
  }
}

// Uhr anzeigen (durationMs = 0: unbegrenzt). Nutzt den GIF-Framepuffer als Zeichenflaeche.
static bool enterClock(uint32_t durationMs) {
  fadeOut();
  closeGif();
  if (!clockFaceStart(gif, frameBuf, sizeof(frameBuf), dimScale)) {
    Serial.println("[Uhr] Start fehlgeschlagen");
    return false;
  }
  clockActive = true;
  clockUntil = durationMs ? millis() + durationMs : 0;
  if (clockUntil == 0 && durationMs) clockUntil = 1;
  curName = "";
  nextFrameAt = clockTick = millis();
  Serial.printf("[Uhr] an (%s)\n", durationMs ? "im Wechsel" : "dauerhaft");
  return true;
}

static void drawCentered(String s, int y, const lgfx::IFont* f, uint16_t col) {
  // die eingebauten Schriften kennen keine Umlaute
  static const char* uml[][2] = {{"\xC3\xA4", "ae"}, {"\xC3\xB6", "oe"}, {"\xC3\xBC", "ue"}, {"\xC3\x84", "Ae"},
                                 {"\xC3\x96", "Oe"}, {"\xC3\x9C", "Ue"}, {"\xC3\x9F", "ss"}};
  for (auto& u : uml) s.replace(u[0], u[1]);
  tft.setFont(f);
  tft.setTextColor(col);
  tft.setTextDatum(textdatum_t::middle_center);
  tft.drawString(s, DISPLAY_W / 2, y);
}

static void showNoGifs() {
  tft.fillScreen(TFT_BLACK);
  tft.fillCircle(120, 120, 119, 0x18C3);
  drawCentered("Keine Animation", 92, &fonts::FreeSansBold9pt7b, TFT_WHITE);
  drawCentered("GIFs ueber die", 124, &fonts::FreeSans9pt7b, 0xC618);
  drawCentered("Web-Oberflaeche", 146, &fonts::FreeSans9pt7b, 0xC618);
  drawCentered("hochladen", 168, &fonts::FreeSans9pt7b, 0xC618);
}

static bool openGif(const String& name) {
  if (!gifExists(name)) {
    closeGif();
    return false;
  }
  fadeOut();
  closeGif();
  strlcpy(rtcLastGif, name.c_str(), sizeof(rtcLastGif));
  struct Done { ~Done() { rtcLastGif[0] = 0; } } done;
  String p = pathOf(name);
  int kind = gifCheck(p);
  if (kind < 0) {
    Serial.printf("[GIF] %s ist defekt\n", name.c_str());
    return false;
  }
  bool raw = kind == 1;
  if (!gif.open(p.c_str(), cbOpen, cbClose, cbRead, cbSeek, raw ? cbDrawRaw : cbDraw)) {
    Serial.printf("[GIF] Kann %s nicht oeffnen (Fehler %d)\n", name.c_str(), gif.getLastError());
    return false;
  }
  int cw = gif.getCanvasWidth(), ch = gif.getCanvasHeight();
  if (cw > DISPLAY_W || ch > DISPLAY_H || cw <= 0 || ch <= 0) {
    Serial.printf("[GIF] %s ist %dx%d - maximal %dx%d erlaubt\n", name.c_str(), cw, ch, DISPLAY_W, DISPLAY_H);
    gif.close();
    return false;
  }
  if (raw) {
    gif.setFrameBuf(nullptr);
    gif.setTurboBuf(nullptr);
    gif.setDrawType(GIF_DRAW_RAW);
  } else {
    memset(frameBuf, 0, sizeof(frameBuf));
    gif.setFrameBuf(frameBuf);
    gif.setTurboBuf(turboBuf);
    gif.setDrawType(GIF_DRAW_COOKED);
  }
  offX = (DISPLAY_W - cw) / 2;
  offY = (DISPLAY_H - ch) / 2;
  if (cw < DISPLAY_W || ch < DISPLAY_H) tft.fillScreen(TFT_BLACK);
  rawMode = raw;
  firstFrame = true;
  fade = raw ? 256 : 0;  // erstes Bild schwarz zeichnen, dann einblenden
  lutDirty = true;
  stripLines = 0;
  isOpen = true;
  curName = name;
  nextFrameAt = millis();
  Serial.printf("[GIF] Spiele %s (%dx%d%s)\n", name.c_str(), cw, ch, raw ? ", lokale Paletten" : "");
  return true;
}

static String pickFrom(const std::vector<String>& pl, const String& after, bool random) {
  if (pl.empty()) return "";
  if (pl.size() == 1) return pl[0];
  if (random) {
    String n;
    for (int i = 0; i < 6; i++) {
      n = pl[esp_random() % pl.size()];
      if (n != after) break;
    }
    return n;
  }
  // naechster Name im Alphabet - klappt auch, wenn "after" selbst nicht (mehr)
  // in der Liste steht, z. B. weil es geloescht wurde
  for (auto& n : pl)
    if (n > after) return n;
  return pl[0];
}

// naechste spielbare Datei nach Playlist-Regeln
static String pickNext(const String& after, bool random) {
  // an Festtagen abwechselnd: normale Animation, besondere, normale, ...
  // Beide Reihen merken sich ihre Stelle, sonst finge die normale Reihe nach
  // jeder besonderen Animation wieder an derselben Stelle an.
  static String lastNormal, lastSpecial;
  auto files = listGifs();
  std::vector<String> normal, special;
  for (auto& f : files) {
    if (!cfg.inPlaylist(f.name) || !playerSeasonOk(f.name) || f.name == blockedGif) continue;
    (isFestive(f.name) ? special : normal).push_back(f.name);
  }
  if (normal.empty() && special.empty())
    for (auto& f : files)
      if (f.name != blockedGif) normal.push_back(f.name);  // Notfall: alles
  bool wasSpecial = isFestive(after);
  (wasSpecial ? lastSpecial : lastNormal) = after;
  if (!special.empty() && (normal.empty() || !wasSpecial)) return pickFrom(special, lastSpecial, random);
  return pickFrom(normal, lastNormal, random);
}

static void sleepDisplay() {
  closeGif();
  tft.fillScreen(TFT_BLACK);
#if TFT_BL >= 0
  tft.setBrightness(0);
#endif
  tft.sleep();
  displayAsleep = true;
}

static void wakeDisplay() {
  if (displayAsleep) {
    tft.wakeup();
    displayAsleep = false;
    playerApplyDisplay();
  }
}

static void startSomething() {
  if (nightActive) {
    if (cfg.nightAction == NIGHT_OFF) return sleepDisplay();
    if (cfg.nightAction == NIGHT_GIF && cfg.nightGif != blockedGif && openGif(cfg.nightGif)) return;
  }
  // Uhr-Modus "immer"
  if (cfg.clockMode == CLOCK_ALWAYS && enterClock(0)) return;
  // gewuenschte Datei, sonst Playlist
  if (cfg.current != blockedGif && openGif(cfg.current)) return;
  String n = pickNext(cfg.current, false);
  for (int tries = 0; tries < 8 && n.length(); tries++) {
    if (openGif(n)) return;
    n = pickNext(n, false);
  }
  if (millis() - lastErrorShown > 10000 || lastErrorShown == 0) {
    showNoGifs();
    lastErrorShown = millis();
  }
}

// ---------------------------------------------------------------------------
//  API
// ---------------------------------------------------------------------------
void playerBegin() {
  if (!pmtx) pmtx = xSemaphoreCreateRecursiveMutex();
  PLOCK;
  gif.begin(GIF_PALETTE_RGB565_BE);
  buildBands();
  playerApplyDisplay();
  shownSince = millis();
  startSomething();
}

void playerEnableTurbo() {
  PLOCK;
#ifndef HAMI_NO_TURBO
  // Turbo-Puffer (~82 KB) nur, wenn nach dem WLAN-Start genug RAM frei bleibt
  size_t need = 0x6100 + DISPLAY_W * DISPLAY_H;
  if (!turboBuf && ESP.getMaxAllocHeap() > need + 50000) turboBuf = (uint8_t*)malloc(need);
#endif
  Serial.printf("[GIF] Turbo-Modus: %s (freier Heap %u)\n", turboBuf ? "an" : "aus", ESP.getFreeHeap());
}

bool playerPlay(const String& name, bool remember) {
  PLOCK;
  if (!gifExists(name)) return false;
  holding = false;
  suspended = false;
  wakeDisplay();
  if (remember && cfg.current != name) {
    cfg.current = name;
    settingsSave();
  }
  shownSince = millis();
  if (name == blockedGif) blockedGif = "";  // Nutzer will es noch einmal versuchen
  if (quietNight() && remember) {
    // manuelle Auswahl hat Vorrang - bis zum naechsten Ende der Nachtruhe
    nightOverride = true;
    nightActive = false;
    applyBrightness();
  }
  // Uhr-Modus "immer": Animation nur eine Weile, dann zurueck zur Uhr
  returnClockAt = cfg.clockMode == CLOCK_ALWAYS ? millis() + (uint32_t)max<int>(cfg.clockSecs, 30) * 1000UL : 0;
  return openGif(name);
}

void playerShowClock() {
  PLOCK;
  holding = false;
  wakeDisplay();
  shownSince = millis();
  enterClock(cfg.clockMode == CLOCK_ALWAYS && !quietNight() ? 0 : (uint32_t)cfg.clockSecs * 1000UL);
}

void playerApplyClockMode() {
  PLOCK;
  if (holding || suspended || displayAsleep || nightActive) return;
  if (cfg.clockMode == CLOCK_ALWAYS && !clockActive) {
    returnClockAt = 0;
    enterClock(0);
  } else if (cfg.clockMode == CLOCK_OFF && clockActive) {
    closeGif();
    startSomething();
  } else if (cfg.clockMode == CLOCK_ROTATE && clockActive && clockUntil == 0) {
    clockUntil = millis() + (uint32_t)cfg.clockSecs * 1000UL;
  }
}

bool playerClockActive() { return clockActive; }

void playerApplyBrightness() {
  PLOCK;
  applyBrightness();
  if (displayAsleep || holding) return;
  if (isOpen && !rawMode) repaint();
  else playerRestart();
}

void playerWebBusy(bool busy) { webBusy = busy; }

void playerRestart() {
  PLOCK;
  if (isOpen && curName.length()) {
    String n = curName;
    closeGif();  // ohne Ausblenden
    openGif(n);
  } else if (clockActive) {  // Uhr mit neuer Helligkeit/Drehung neu zeichnen
    uint32_t rest = clockUntil ? max<int32_t>((int32_t)(clockUntil - millis()), 1000) : 0;
    enterClock(rest);
  }
}

void playerNext() {
  PLOCK;
  String n = pickNext(curName.length() ? curName : cfg.current, cfg.mode == MODE_SHUFFLE);
  if (n.length()) playerPlay(n, true);
}

void playerSuspend() {
  PLOCK;
  closeGif();
  suspended = true;
}

void playerResume(bool keepMessage) {
  PLOCK;
  suspended = false;
  if (!keepMessage) holding = false;
  if (!holding && !isOpen && !clockActive) startSomething();
}

void playerSetNight(bool active) {
  PLOCK;
  if (!active) nightOverride = false;
  if (active && nightOverride) return;
  if (active == nightActive) return;
  nightActive = active;
  Serial.printf("[Nacht] %s\n", active ? "Beginn" : "Ende");
  if (holding || suspended) {  // Meldung/Upload laeuft: danach entscheidet startSomething()
    applyBrightness();
    return;
  }
  if (active && cfg.nightAction == NIGHT_OFF) {
    fadeOut();
    sleepDisplay();
    return;
  }
  wakeDisplay();
  // Dimmen laesst die laufende Animation einfach weiterlaufen
  if (cfg.nightAction == NIGHT_DIM && (clockActive || (isOpen && curName != cfg.nightGif))) return playerApplyBrightness();
  applyBrightness();
  startSomething();
}

bool playerNightActive() { return nightActive; }

void playerShowMessage(const String& title, const String& l1, const String& l2, uint32_t ms, const String& qr) {
  PLOCK;
  wakeDisplay();
  closeGif();
  tft.setRotation(cfg.rotation & 3);
  tft.fillScreen(TFT_BLACK);
  tft.fillCircle(120, 120, 119, 0x2104);
  tft.drawCircle(120, 120, 118, 0xFD20);
  tft.drawCircle(120, 120, 117, 0xFD20);
  if (qr.length()) {
    drawCentered(title, 38, &fonts::FreeSansBold9pt7b, 0xFE60);
    tft.fillRoundRect(72, 54, 96, 96, 6, TFT_WHITE);
    tft.qrcode(qr.c_str(), 76, 58, 88, 3);
    drawCentered(l1, 168, &fonts::FreeSans9pt7b, TFT_WHITE);
    drawCentered(l2, 192, &fonts::Font2, 0xC618);
  } else {
    drawCentered(title, 84, &fonts::FreeSansBold12pt7b, 0xFE60);
    drawCentered(l1, 124, &fonts::FreeSans9pt7b, TFT_WHITE);
    drawCentered(l2, 154, &fonts::FreeSans9pt7b, 0xC618);
  }
  holding = true;
  holdUntil = millis() + ms;
}

void playerShowProgress(int pct) {
  PLOCK;
  if (!holding) return;
  static int last = -1;
  pct = constrain(pct, 0, 100);
  if (pct == last) return;
  int from = pct > last ? max(last, 0) : 0;
  last = pct;
  // Ring von oben im Uhrzeigersinn (LovyanGFX: 0 Grad = 3 Uhr)
  float a0 = from * 3.6f, a1 = pct * 3.6f;
  if (a0 < 90 && a1 > a0) tft.fillArc(120, 120, 118, 109, 270 + a0, 270 + min(a1, 90.0f), 0xFD20);
  if (a1 > 90) tft.fillArc(120, 120, 118, 109, max(a0, 90.0f) - 90, a1 - 90, 0xFD20);
  holdUntil = millis() + 30000;
}

String playerCurrent() {
  PLOCK;
  return isOpen ? curName : String("");
}
float playerFps() { return fps; }
bool playerTurbo() { return turboBuf != nullptr; }
uint32_t playerLastDecodeMs() { return lastDecode; }

// ein Hamster rennt im Rad etwa 0,8 m/s; beim Sprint doppelt so schnell
static void addOdometer(int frameDelayMs) {
  if (!isRunningAnimation(curName)) return;
  odoPending += (curName.indexOf("sprint") >= 0 ? 1.6 : 0.8) * frameDelayMs / 1000.0;
}

void playerFlushOdometer(bool force) {
  PLOCK;
  time_t now = time(nullptr);
  struct tm lt;
  localtime_r(&now, &lt);
  if (now > 1700000000 && lt.tm_yday != cfg.odoDay) {  // neuer Tag
    cfg.odoDay = lt.tm_yday;
    cfg.odoToday = 0;
  }
  cfg.odoTotal += odoPending;
  cfg.odoToday += odoPending;
  odoPending = 0;
  static double saved = -1;
  if (cfg.odoTotal == saved) return;
  if (force || millis() - odoLastSave > 10UL * 60 * 1000) {
    settingsSaveOdo();
    saved = cfg.odoTotal;
    odoLastSave = millis();
  }
}

void playerLoop() {
  PLOCK;
  uint32_t now = millis();

  if (holding) {
    if ((int32_t)(now - holdUntil) < 0) return;
    holding = false;
    if (!suspended) {
      tft.fillScreen(TFT_BLACK);
      startSomething();
    }
  }
  if (suspended || displayAsleep) return;

  if (clockActive) {
    if (clockUntil && (int32_t)(now - clockUntil) >= 0) {
      // Uhr-Zeit im Wechsel vorbei -> naechste Animation
      shownSince = now;
      if (quietNight()) {  // Uhr wurde nachts von Hand gezeigt
        startSomething();
        return;
      }
      String n = cfg.mode == MODE_SINGLE ? cfg.current : pickNext(cfg.current, cfg.mode == MODE_SHUFFLE);
      closeGif();
      if (n.length() && openGif(n)) {
        cfg.current = n;
      } else {
        startSomething();
      }
      return;
    }
    if ((int32_t)(now - nextFrameAt) < 0) return;
    uint32_t w = clockFaceStep(gif);
    nextFrameAt = millis() + w;
    odoPending += 0.8 * (now - clockTick) / 1000.0;  // auch in der Uhr wird gelaufen
    clockTick = now;
    static uint32_t lastFlush = 0;
    if (now - lastFlush > 5000) {
      lastFlush = now;
      playerFlushOdometer(false);
    }
    return;
  }

  if (!isOpen) {
    static uint32_t lastTry = 0;
    if (now - lastTry > 3000) {
      lastTry = now;
      startSomething();
    }
    return;
  }

  if ((int32_t)(now - nextFrameAt) < 0) return;

  int delayMs = 0;
  uint32_t t0 = millis();
  strlcpy(rtcLastGif, curName.c_str(), sizeof(rtcLastGif));
  tft.startWrite();
  int rc = gif.playFrame(false, &delayMs);
  rtcLastGif[0] = 0;
  flushStrip();
  tft.waitDMA();
  tft.endWrite();
  lastDecode = millis() - t0;
  if (firstFrame && rc >= 0) {
    firstFrame = false;
    if (!rawMode) fadeSteps(0, 256);
    fade = 256;
    t0 = millis();
  }

  if (rc < 0) {
    Serial.printf("[GIF] Dekodierfehler in %s (%d)\n", curName.c_str(), gif.getLastError());
    closeGif();
    nextFrameAt = millis() + 500;
    return;
  }
  if (delayMs < 20) delayMs = 100;  // wie Browser: 0/10 ms -> 100 ms
  addOdometer(delayMs);
  uint32_t d = (uint32_t)delayMs * 100 / cfg.speed;
  nextFrameAt = t0 + d;
  if ((int32_t)(millis() - nextFrameAt) > 0) nextFrameAt = millis();

  // FPS
  fpsFrames++;
  if (now - fpsT0 >= 2000) {
    fps = fpsFrames * 1000.0f / (now - fpsT0);
    fpsFrames = 0;
    fpsT0 = now;
    playerFlushOdometer(false);
  }

  // Ende eines Durchlaufs -> ggf. zur Uhr oder naechsten Animation wechseln
  if (rc == 0 && !quietNight() && cfg.clockMode == CLOCK_ALWAYS && returnClockAt &&
      (int32_t)(now - returnClockAt) >= 0) {
    returnClockAt = 0;
    enterClock(0);
    return;
  }
  if (rc == 0 && !quietNight() && (cfg.mode != MODE_SINGLE || cfg.clockMode == CLOCK_ROTATE) &&
      cfg.clockMode != CLOCK_ALWAYS) {
    if (now - shownSince >= (uint32_t)cfg.interval * 60000UL) {
      shownSince = now;
      if (cfg.clockMode == CLOCK_ROTATE) {
        enterClock((uint32_t)cfg.clockSecs * 1000UL);
        return;
      }
      String n = pickNext(curName, cfg.mode == MODE_SHUFFLE);
      if (n.length() && n != curName) {
        cfg.current = n;  // nicht speichern (Flash schonen)
        openGif(n);
      }
    }
  }
}

// Wie lange darf der Task schlafen, bis wieder etwas zu tun ist?
static uint32_t playerIdleMs() {
  PLOCK;
  uint32_t now = millis();
  int32_t w;
  if (holding) w = (int32_t)(holdUntil - now);
  else if (suspended || displayAsleep || (!isOpen && !clockActive)) w = 50;
  else w = (int32_t)(nextFrameAt - now);
  // Immer etwas abgeben, damit WLAN/Webserver drankommen. Laedt gerade jemand
  // die Web-Oberflaeche, bekommt der Webserver einen garantierten Anteil.
  int32_t least = webBusy ? constrain((int32_t)lastDecode / 2, 6, 20) : max<int32_t>(2, lastDecode / 10);
  if (w < least) w = least;
  if (w > 50) w = 50;
  return (uint32_t)w;
}

static void playerTask(void*) {
  // Haengt sich der Dekoder an einer kaputten Datei auf, startet der Watchdog neu
  esp_task_wdt_add(nullptr);
  for (;;) {
    esp_task_wdt_reset();
    playerLoop();
    vTaskDelay(pdMS_TO_TICKS(playerIdleMs()));
  }
}

void playerStartTask() {
  // Prioritaet 3 > loop() (1): die Animation hat Vorrang vor dem Webserver
  xTaskCreate(playerTask, "hami_gif", 8192, nullptr, 3, nullptr);
}
