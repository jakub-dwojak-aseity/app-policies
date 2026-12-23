#!/usr/bin/env python3
"""Generator stron produktowych rodziny — mapa rodziny i dziesięć podstron.

    python3 Tools/generuj-strony.py                # zapisuje strony
    python3 Tools/generuj-strony.py --sprawdz      # nic nie zapisuje, tylko bramki
    python3 Tools/generuj-strony.py --powtarzalnie # generuje dwa razy i porównuje bajt w bajt
    python3 Tools/generuj-strony.py --sprawdz-sklep  # porównuje manifest z App Store (sieć)

**Dlaczego generator, a nie jedenaście plików.** Jedyna istniejąca strona produktowa
(`kuzushi/index.html`, pisana ręcznie) mówiła „sixth of six" przy dziesięciu
aplikacjach i nie linkowała do App Store. README tego repozytorium opisywał siedem
aplikacji przy dzisiejszych dziesięciu. Tekst pisany ręcznie starzeje się dokładnie
tak — a tekst wyliczony z metadanych sklepowych starzeje się razem ze sklepem.

**Treść pochodzi wyłącznie z `docs/app-store/` aplikacji.** Opisy w App Store są
przejrzane i zatwierdzone; strona, która mówi coś innego, jest nową obietnicą,
której nikt nie sprawdził. Generator nie pisze zdań o aplikacjach — przepisuje je.
Jedyny tekst własny to nawigacja (nagłówki sekcji, etykiety linków), zebrany
w `NAPISY` i policzalny w jednym miejscu.

**Czego generator świadomie nie robi:**

- **nie pokazuje słów kluczowych.** Są polem sklepowym, a na stronie byłyby listą
  słów bez zdania — czyli dokładnie tym, za co wyszukiwarki karzą;
- **nie podaje cen zakupów liczbą.** Cena zależy od sklepu krajowego, więc jedna
  liczba na stronie jest fałszywa dla większości czytelników. Model płatności stoi
  w opisie każdej aplikacji, przepisany razem z resztą;
- **nie dotyka dokumentów prawnych.** Do nich tylko linkuje — i sprawdza, że plik
  istnieje.
"""

import argparse
import base64
import hashlib
import html
import json
import os
import re
import subprocess
import unicodedata
import sys
import urllib.parse
import urllib.request
from pathlib import Path

KORZEN = Path(__file__).resolve().parent.parent
NARZEDZIA = KORZEN / "Tools"
sys.path.insert(0, str(NARZEDZIA))
import glowy_dokumentow  # noqa: E402
import metadane  # noqa: E402
import wyglad  # noqa: E402

#: Korzeń drzew rodziny. **Na Macu rozwija się dokładnie w to, co stało tu wpisane
#: na sztywno** (`/Users/jakub/aseity`), więc zmiana jest bezobjawowa po tamtej stronie.
#:
#: Powód: od 16.09.2026 papiery rodziny są edytowane z dwóch maszyn (§5
#: `jp-grammar/docs/ANDROID_KIERUNEK.md`), a absolut macowy czyni ten generator
#: **nieuruchamialnym** na drugiej — zatrzymywał się na pierwszej aplikacji
#: komunikatem „brak drzewa \\Users\\jakub\\aseity\\...". To samo rozwiązanie stoi
#: już w `japanese-tools/lib/rodzina.py`, które liczy korzeń jako `Path.home()/"aseity"`.
ZRODLA = Path(os.environ.get("ASEITY_ROOT") or Path.home() / "aseity")
JEZYKI = ("pl", "en")

#: Adres, pod który idzie kanał zwrotny z „Co dalej" ([poz. 295]).
#:
#: `support@` istnieje od 09.09.2026 w catch-allu na własnej domenie i jest **ogólny,
#: nieprzypisany do żadnej aplikacji** ([poz. 84]) — w odróżnieniu od `kaname@`, `joshi@`
#: i reszty, które odbierają zgłoszenia z konkretnej apki. [poz. 295] zostawia otwarte,
#: czy zamiast niego założyć własny `pomysly@`: liczyłby się trywialnie, ale mnożyłby
#: skrzynki. Decyzja Jakuba, zmiana jednej stałej.
ADRES_ZWROTNY = "support@jd-japanese.pl"

#: Temat maila per oś pytania. **Osobny dla każdej**, żeby filtr w skrzynce liczył bez
#: czytania treści — to jest jedyny licznik, jaki ta witryna ma mieć ([poz. 295]:
#: „kanał TAK, publiczny licznik NIE").
TEMATY_MAILA = {
    "pl": {"android": "Co dalej: Android",
           "jezyki": "Co dalej: języki",
           "szostka": "Co dalej: zapowiedziane",
           "otwarte": "Co dalej: czego brakuje"},
    "en": {"android": "What is next: Android",
           "jezyki": "What is next: languages",
           "szostka": "What is next: announced apps",
           "otwarte": "What is next: what is missing"},
}

from napisy import NAPISY  # noqa: E402

STYL = wyglad.css_neutralne() + """\
/* Witryna 2.0 — język z makiet W01/W02 (`jp-grammar/.planning/witryna/`).
   Neutralne i kolory apek przychodzą z `wyglad.json`; tu stoi tylko układ.
   Element w kolorze apki niesie cztery zmienne w `style`, a para jasna/ciemna
   wybiera się niżej, jednym selektorem dla całej rodziny. */
[style*="--cl:"], :root { --c: var(--cl); --ca: var(--cal); }
@media (prefers-color-scheme: dark) {
  [style*="--cl:"], :root { --c: var(--cd); --ca: var(--cad); }
}
:root { --font-display: ui-rounded, "SF Pro Rounded", "Hiragino Maru Gothic ProN", system-ui, sans-serif;
        --font-body: -apple-system, BlinkMacSystemFont, "SF Pro Text", "Segoe UI", Roboto, system-ui, sans-serif;
        --font-jp: "Hiragino Maru Gothic ProN", "Hiragino Sans", "Noto Sans JP", "Yu Gothic", sans-serif; }
* { box-sizing: border-box; }
html, body { margin: 0; }
body { font: 1rem/1.6 var(--font-body); color: var(--text); background: var(--bg);
       overflow-wrap: break-word; }
[lang="ja"] { font-family: var(--font-jp); }
a { color: var(--ca); }
img { max-width: 100%; }
.symbole { position: absolute; width: 0; height: 0; overflow: hidden; }
.kinako { display: block; flex: none; image-rendering: pixelated; shape-rendering: crispEdges; }
.in { max-width: 1040px; margin: 0 auto; padding: 0 28px; }
@media (max-width: 600px) { .in { padding: 0 16px; } }
.waska { max-width: 46rem; }
.do-tresci { position: absolute; left: -9999px; }
.do-tresci:focus { position: static; display: inline-block; margin: .5rem 1rem; }
:focus-visible { outline: 2px solid var(--ca); outline-offset: 2px; border-radius: 4px; }
.czytnik { position: absolute; left: -9999px; }
h1, h2, h3 { font-family: var(--font-display); text-wrap: balance; }
h1 { font-size: clamp(1.9rem, 4.6vw, 3.1rem); line-height: 1.1; margin: 0; letter-spacing: -.01em; }
h2 { font-size: 1.6rem; line-height: 1.2; margin: 2.75rem 0 .4rem; }
h3 { font-size: 1.15rem; margin: 1.75rem 0 .4rem; }
p { margin: .75rem 0; }
.lead { font-size: 1.15rem; line-height: 1.55; color: var(--text-muted); max-width: 46ch; margin: .9rem 0 0; }
.podtytul { color: var(--text-muted); margin: .4rem 0 1rem; }
.pod-naglowkiem { color: var(--text-muted); margin: 0 0 1.1rem; }
.jp { color: var(--text-muted); font-weight: 400; font-size: .7em; margin-left: .4em; }

/* pasek witryny */
.gora { display: flex; align-items: center; flex-wrap: wrap; gap: .4rem 1.1rem; padding: 16px 0;
        font-size: .92rem; }
.gora a { color: var(--text-muted); text-decoration: none; }
.gora a:hover { color: var(--text); }
.gora .logo { display: inline-flex; align-items: center; gap: .5rem; margin-right: auto;
              font: 700 1.05rem/1 var(--font-display); color: var(--text); }
.gora .logo img { width: 32px; height: 32px; border-radius: 8px; display: block; image-rendering: pixelated; }
.gora .tu { color: var(--text); font-weight: 600; }
.gora .powrot { flex-basis: 100%; order: 9; color: var(--ca); font-size: .9rem; }
.instagram { display: inline-flex; align-items: center; justify-content: center;
             gap: .5rem; min-width: 44px; min-height: 44px; vertical-align: middle; }
.instagram svg { width: 20px; height: 20px; flex: none; }
@media (max-width: 600px) { .gora .zbedne { display: none; } }
.pas { background: var(--c); color: #fff; }
.pas .gora a, .pas .gora .logo { color: #fff; }
.pas .gora .powrot { color: #fff; }
.pas a { color: #fff; }
.cienki { border-top: 6px solid var(--c); }

/* przyciski */
.przyciski { display: flex; gap: 10px; flex-wrap: wrap; align-items: center; margin-top: 1.4rem; }
.btn, .przycisk { display: inline-flex; align-items: center; gap: .5rem; border-radius: 999px;
                  padding: 13px 20px; font: 600 1rem/1 var(--font-display); text-decoration: none;
                  background: var(--c); color: #fff; }
.btn.drugi { background: var(--surface-2); color: var(--text); }
.pas .przycisk, .cta .przycisk { background: #fff; color: var(--ca); }
@media (prefers-color-scheme: dark) { .pas .przycisk, .cta .przycisk { color: var(--cl); } }
.znacznik { display: inline-flex; align-items: center; font-size: .8rem; font-weight: 600;
            padding: .3rem .65rem; border-radius: 999px; color: var(--ca);
            background: color-mix(in srgb, var(--c) 12%, var(--surface)); }
/* Tło znacznika na paśmie: pasmo przyciemnione, nie biel .18 — ta rozjaśniała tło pod białym
   tekstem do 3,4–3,5:1 (audyt 26.10.2026, WEB-03). Pilnuje bramka 26. */
.pas .znacznik { color: #fff; background: color-mix(in srgb, var(--c) 80%, #000); }
.sklep { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; margin: 1.4rem 0 0; }
.darmowe { flex-basis: 100%; color: var(--text-muted); font-size: .9rem; }
.wymagania { font-size: .85rem; font-weight: 600; }
.pas .darmowe { color: #fff; }
.platformy { display: inline-flex; gap: .3em; vertical-align: .02em; color: var(--text-muted); }
.pas .platformy { color: #fff; }
.platforma { display: inline-flex; }
.platformy svg { width: .95em; height: .95em; display: block; }

/* strona główna */
.hero { display: grid; grid-template-columns: 1.2fr .8fr; gap: 28px; align-items: center; padding: 26px 0 30px; }
.scena { position: relative; height: 230px; }
.scena .grunt { position: absolute; left: 6%; right: 6%; bottom: 18px; height: 3px; border-radius: 2px; background: var(--line); }
.scena .kropki { position: absolute; left: 12%; right: 30%; bottom: 40px; display: flex; justify-content: space-between; }
.scena .kropki i { width: 9px; height: 9px; border-radius: 50%; background: var(--line); }
.scena .kropki i.byla { background: var(--c); }
.scena .torii { position: absolute; right: 12%; bottom: 18px; }
.scena .kinako { position: absolute; left: 18%; bottom: 20px; }
@media (max-width: 700px) {
  .hero { grid-template-columns: 1fr; padding-top: 6px; gap: 8px; }
  .scena { order: -1; height: 160px; }
  .scena .kinako { width: 96px; height: 96px; }
}
.start { display: flex; gap: 14px; align-items: center; flex-wrap: wrap; background: var(--surface);
         border: 1px solid var(--line); border-radius: 18px; padding: 14px 16px; }
.start > div { flex: 1 1 280px; }
.start b { display: block; font: 700 1rem/1.2 var(--font-display); margin-bottom: 3px; }
.start ol { margin: 0; padding: 0; list-style: none; display: flex; flex-wrap: wrap; gap: 2px 10px;
            color: var(--text-muted); font-size: .92rem; }
.start ol li::before { content: counter(list-item) " · "; }
.start ol li + li::before { content: "→ " counter(list-item) " · "; }
.start .btn { padding: 10px 16px; font-size: .92rem; }
.start-podstawy { margin: 4px 0 0; font-size: .85rem; color: var(--text-muted); }
.siatka { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; padding: 0; margin: 0; list-style: none; }
@media (max-width: 900px) { .siatka { grid-template-columns: repeat(2, 1fr); } }
@media (max-width: 600px) { .siatka { grid-template-columns: 1fr; } }
.apka { position: relative; border-radius: 20px; overflow: hidden; background: var(--surface);
        border: 1px solid var(--line); display: flex; flex-direction: column; transition: transform .15s; }
.apka:hover { transform: translateY(-2px); }
@media (prefers-reduced-motion: reduce) { .apka { transition: none; } .apka:hover { transform: none; } }
.apka .gorna { background: var(--c); color: #fff; padding: 16px 16px 14px; overflow: hidden;
               display: flex; gap: 12px; align-items: center; min-height: 86px; }
/* Znak wodny liczony od KARTY, nie od pasma: pasmo nie może być pozycjonowane, bo łapałoby
   warstwę linku nazwy (niżej) — do 27.10.2026 klikał się tylko blok tytułu, ~221×66 px
   z ~319×271 (audyt WEB-01). Wysokość z `overflow: hidden` przycina znak tak jak dawniej
   pasmo: 16 + 70 = 86 px, czyli `min-height` pasma. */
.apka .znak-wodny { position: absolute; right: -6px; top: 16px; height: 70px; overflow: hidden;
                    font: 700 92px/92px var(--font-jp); opacity: .14; pointer-events: none; }
.apka .gorna img { width: 52px; height: 52px; border-radius: 14px; flex: none; position: relative;
                   box-shadow: 0 0 0 2px rgb(255 255 255 / .35); }
.apka .gorna > div { min-width: 0; }
.apka .nazwa { display: block; color: #fff; text-decoration: none; font: 700 1.15rem/1.15 var(--font-display); }
.apka .co { display: block; font-size: .85rem; margin-top: 2px; }
.apka .gorna .platformy, .apka .gorna .znacznik { color: #fff; }
.apka .gorna .znacznik { background: color-mix(in srgb, var(--c) 80%, #000); margin-top: 6px; }
.apka .dol { padding: 14px 16px 16px; display: grid; gap: 10px; flex: 1; }
.apka .dol .znacznik { justify-self: start; }
.apka .dol p { margin: 0; font-size: .93rem; line-height: 1.5; color: var(--text-muted); }
.apka .stopka-karty { margin-top: auto; display: flex; justify-content: space-between; gap: 8px;
                      font-size: .85rem; font-weight: 600; color: var(--ca); }
/* Cała karta jest celem dotknięcia, ale linkiem pozostaje sama nazwa: warstwa
   rozciągnięta na kafelek daje duży cel, a czytnik ekranu słyszy samą nazwę.
   Tylko tam, gdzie nazwa jest linkiem (§15 konwencji: co wygląda na dotykalne,
   musi być dotykalne — i odwrotnie). */
a.nazwa::after { content: ""; position: absolute; inset: 0; border-radius: inherit; }
.apka:has(a.nazwa:focus-visible) { outline: 3px solid var(--ca); outline-offset: 2px; }
.apka a.nazwa:focus-visible { outline: none; }
.zapowiedz { border-style: dashed; border-width: 2px; }
.zapowiedz:hover { transform: none; }
.zapowiedz .gorna { background: repeating-linear-gradient(135deg, var(--c) 0 14px, color-mix(in srgb, var(--c) 86%, #000) 14px 28px); }
.zapowiedz .nazwa { cursor: default; }
.zapowiedz a.chce { position: relative; z-index: 1; color: var(--ca); font-weight: 600; font-size: .9rem; text-decoration: none; }

/* tematy: karta-hub (strona główna, rozdroże nauki) */
.huby { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; padding: 0; margin: 0; list-style: none; }
@media (max-width: 700px) { .huby { grid-template-columns: 1fr; } }
.hub { background: var(--surface); border: 1px solid var(--line); border-top: 5px solid var(--c);
       border-radius: 18px; padding: 16px; display: grid; gap: 8px; align-content: start; }
.hub h3 { margin: 0; font-size: 1.1rem; line-height: 1.3; }
.hub h3 a { color: var(--text); text-decoration: none; }
.hub p { margin: 0; color: var(--text-muted); font-size: .93rem; line-height: 1.5; }
.hub details { border: 0; padding: 0; }
.hub summary { font-size: .82rem; color: var(--ca); font-weight: 600; }
.pigulki { display: flex; flex-wrap: wrap; gap: 6px; padding: 0; margin: 8px 0 0; list-style: none; }
.pigulki a { display: inline-block; text-decoration: none; font-size: .85rem; color: var(--text);
             background: color-mix(in srgb, var(--c) 10%, var(--surface)); border-radius: 999px; padding: 5px 10px; }
.skoki { display: flex; flex-wrap: wrap; gap: 8px; padding: 0; margin: 1.2rem 0 0; list-style: none; }
.skoki a { text-decoration: none; color: var(--text); background: var(--surface); border: 1px solid var(--line);
           border-radius: 999px; padding: 6px 12px 6px 6px; font-size: .9rem; display: inline-flex; gap: 8px; align-items: center; }
.skoki img { width: 24px; height: 24px; border-radius: 7px; }
.grupa-apki { margin-top: 2.2rem; }
.grupa-apki > header { display: flex; gap: 12px; align-items: center; margin-bottom: 12px; }
.grupa-apki > header img { width: 44px; height: 44px; border-radius: 12px; flex: none; }
.grupa-apki > header h2 { margin: 0; font-size: 1.35rem; }
.grupa-apki > header small { display: block; color: var(--text-muted); font: 400 .85rem/1.4 var(--font-body); }
.grupa-apki > header a { margin-left: auto; font-size: .9rem; font-weight: 600; color: var(--ca); text-decoration: none; white-space: nowrap; }
@media (max-width: 600px) { .grupa-apki > header a { display: none; } }
.cicho { margin-top: 2rem; border: 2px dashed var(--line); border-radius: 18px; padding: 14px 16px;
         color: var(--text-muted); font-size: .95rem; display: flex; gap: 12px; align-items: center; }
.cicho p { margin: 0; }

/* mini-karty apek */
.mini { display: grid; grid-template-columns: repeat(auto-fill, minmax(230px, 1fr)); gap: 10px; padding: 0; margin: 0; list-style: none; }
.mini li { position: relative; display: flex; gap: 12px; align-items: center; background: var(--surface);
           border: 1px solid var(--line); border-left: 6px solid var(--c); border-radius: 16px; padding: 10px 12px; }
.mini img { width: 44px; height: 44px; border-radius: 12px; flex: none; }
.mini .nazwa { display: block; color: var(--text); text-decoration: none; font: 600 .98rem/1.2 var(--font-display); }
.mini .co { display: block; color: var(--text-muted); font-size: .8rem; margin-top: 2px; }

/* strona apki */
.pas-apki { position: relative; overflow: hidden; }
.pas-apki .znak-wodny { position: absolute; right: 2%; bottom: -60px; font: 700 300px/1 var(--font-jp);
                        opacity: .1; pointer-events: none; }
.szyld-apki { display: grid; grid-template-columns: 1fr auto; gap: 24px; align-items: end; padding: 14px 0 36px; position: relative; }
@media (max-width: 700px) { .szyld-apki { grid-template-columns: 1fr; } .szyld-apki .mowi { justify-self: end; } }
.szyld-apki .ikona { width: 84px; height: 84px; border-radius: 22px; display: block; margin-bottom: 16px;
                     box-shadow: 0 0 0 3px rgb(255 255 255 / .3); }
.szyld-apki .jp { color: #fff; }
.szyld-apki .podtytul { color: #fff; font-size: 1.1rem; margin: .5rem 0 0; }
.pas .lead { color: #fff; }
.mowi { display: flex; gap: 10px; align-items: flex-end; }
.dymek { background: var(--surface); color: var(--text); border: 1px solid var(--line);
         border-radius: 16px 16px 16px 4px; padding: 10px 12px; font-size: .9rem; line-height: 1.4;
         max-width: 220px; margin: 0 0 60px; }
.pas .dymek { border-color: transparent; background: #fff; color: #2A2022; }
.zrzuty { display: flex; gap: 14px; overflow-x: auto; margin: 1rem 0 0; padding: 4px 2px 12px; scroll-snap-type: x mandatory; }
.zrzuty figure { margin: 0; flex: 0 0 210px; scroll-snap-align: start; border-radius: 22px; padding: 12px 12px 10px;
                 background: linear-gradient(180deg, var(--c), color-mix(in srgb, var(--c) 60%, #000)); color: #fff; }
.zrzuty img { width: 186px; height: auto; border-radius: 14px; display: block; }
.zrzuty a { color: #fff; }
.zrzuty figcaption { font-size: .82rem; margin-top: .55rem; line-height: 1.4; }
.zrzuty figcaption strong { font-family: var(--font-display); }
.opis h3 { font-size: 1.05rem; text-transform: none; letter-spacing: .01em; }
.spis-sekcji ul, .spis-tematu ul { display: flex; flex-wrap: wrap; gap: 8px; padding: 0; margin: .6rem 0 1.4rem; list-style: none; }
.spis-sekcji a, .spis-tematu a { display: inline-block; text-decoration: none; color: var(--text); font-size: .9rem;
                                 background: color-mix(in srgb, var(--c) 10%, var(--surface)); border-radius: 999px; padding: 7px 12px; }
details { border-bottom: 1px solid var(--line); padding: .55rem 0; }
details summary { cursor: pointer; font-weight: 600; list-style: none; padding-right: 1.5rem; position: relative; }
details summary::-webkit-details-marker { display: none; }
details summary::after { content: "+"; position: absolute; right: .25rem; color: var(--text-muted); font-weight: 400; }
details[open] summary::after { content: "–"; }
details p { margin: .6rem 0 .3rem; }
.pytania details { background: var(--surface); border: 1px solid var(--line); border-radius: 14px; padding: 14px 16px; margin-bottom: 8px; }
.pytania summary { font: 600 1rem/1.3 var(--font-display); }
.pytania details p { color: var(--text-muted); line-height: 1.55; }
.dokumenty-apki { display: flex; flex-wrap: wrap; gap: 6px; padding: 0; margin: .5rem 0 0; list-style: none; }
.dokumenty-apki a, .dl a { display: inline-block; text-decoration: none; color: var(--text); font-size: .9rem;
                           border: 1px solid var(--line); border-radius: 999px; padding: 6px 12px; background: var(--surface); }
ul.zwykla { padding-left: 1.15rem; }
ul.zwykla li { margin: .3rem 0; }

/* strony tematyczne */
.szyld-tematu { display: grid; grid-template-columns: auto 1fr; gap: 18px; align-items: center; padding: 10px 0 4px; }
.szyld-tematu img { width: 64px; height: 64px; border-radius: 18px; display: block; }
.szyld-tematu h1 { font-size: clamp(1.6rem, 3.6vw, 2.5rem); }
@media (max-width: 600px) { .szyld-tematu { grid-template-columns: 1fr; gap: 10px; } .szyld-tematu img { width: 52px; height: 52px; } }
.haslo { background: var(--surface); border: 1px solid var(--line); border-radius: 22px; padding: 4px 22px 14px; margin-top: 16px; }
.haslo h2, .haslo h3 { margin-top: 1.1rem; color: var(--ca); }
.haslo h2 { font-size: 1.5rem; }
.haslo .lead { font-size: 1rem; color: var(--text); font-weight: 600; display: inline-block; max-width: none;
               background: color-mix(in srgb, var(--c) 12%, var(--surface)); border-radius: 10px; padding: 6px 12px; margin: .3rem 0 .4rem; }
.haslo .znacznik { margin-left: .4rem; vertical-align: .2em; }
.przyklady { padding-left: 0; list-style: none; margin: .4rem 0 .5rem; }
.przyklady li { border-top: 1px solid var(--line); padding: .55rem 0; margin: 0; }
.przyklady [lang="ja"] { font-size: 1.15rem; line-height: 1.9; }
.przyklady .pelna { color: var(--text-muted); }
.przyklady .tlum { display: block; color: var(--text-muted); font-size: .93rem; }
ruby rt { font-size: .5em; color: var(--text-muted); }
.tabela { overflow-x: auto; margin: .75rem 0 1.25rem; -webkit-overflow-scrolling: touch;
          background: var(--surface); border: 1px solid var(--line); border-radius: 16px; }
.tabela table { border-collapse: collapse; min-width: 100%; font-size: .95rem; }
.tabela th, .tabela td { border-bottom: 1px solid var(--line); padding: .5rem .7rem;
                          text-align: left; vertical-align: top; white-space: nowrap; }
.tabela tr:last-child th, .tabela tr:last-child td { border-bottom: 0; }
.tabela td.tekst { white-space: normal; min-width: 9rem; }
@media (max-width: 30rem) {
  .tabela th, .tabela td { padding: .4rem .35rem; }
  .tabela td.tekst { min-width: 7rem; }
}
.tabela thead th { color: var(--text-muted); font-weight: 600; font-size: .85rem; background: var(--surface-2); }
.tabela tbody th { color: var(--text-muted); font-weight: 400; font-size: .85rem; }
.tabela tbody th[lang="ja"] { color: var(--text); font-size: 1rem; }
.tabela .podpis { display: block; color: var(--text-muted); font-size: .78rem; font-weight: 400;
                  white-space: normal; min-width: 5.5rem; max-width: 8rem; line-height: 1.3; }
.odmiana { font-size: 1.05rem; background: var(--surface-2); border-radius: 12px; padding: 10px 14px; }
.odmiana .strz { color: var(--text-muted); }
.zaproszenie { border: 1px solid var(--line); border-radius: 16px; background: var(--surface);
               padding: .9rem 1rem; margin: 1.5rem 0; }
.zaproszenie p { margin: .3rem 0; }
.cwiczenia summary { font-weight: 400; }
.cta { margin-top: 2.2rem; background: var(--c); color: #fff; border-radius: 22px; padding: 20px;
       display: flex; gap: 16px; align-items: center; flex-wrap: wrap; }
.cta > div { flex: 1 1 260px; }
.cta + .mini { margin-top: 14px; }
.szyld-tematu + .lead { margin-bottom: 1.4rem; }
.cta h2 { margin: 0 0 4px; font-size: 1.2rem; }
.cta p { margin: 0; }
.cta .sklep { margin: 0; }
.cta .znacznik { color: #fff; background: color-mix(in srgb, var(--c) 80%, #000); }
.cta .darmowe { color: #fff; }

/* strony pozostałe (W02) */
.glowa { display: grid; grid-template-columns: 1fr auto; gap: 24px; align-items: end; padding: 18px 0 8px; }
@media (max-width: 700px) { .glowa { grid-template-columns: 1fr; } .glowa .mowi { justify-self: end; } }
.glowa .dymek { margin-bottom: 44px; }
.proza { max-width: 66ch; font-size: 1.06rem; line-height: 1.65; }
.proza h2 { font-size: 1.4rem; margin: 2rem 0 .5rem; }
.pytania-dalej { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; margin-top: 1.6rem; }
@media (max-width: 700px) { .pytania-dalej { grid-template-columns: 1fr; } }
.pytanie { background: var(--surface); border: 1px solid var(--line); border-radius: 20px; padding: 18px 18px 16px;
           display: grid; gap: 8px; align-content: start; }
.pytanie h2 { font-size: 1.2rem; margin: 0; }
.pytanie p { margin: 0; color: var(--text-muted); font-size: .97rem; line-height: 1.55; }
.pytanie .idz { justify-self: start; margin-top: 4px; font-weight: 600; color: var(--ca); text-decoration: none;
                background: var(--surface-2); border-radius: 999px; padding: 8px 14px; font-size: .9rem; }
.o-autorze { display: grid; grid-template-columns: minmax(0, 1fr) 280px; gap: 36px; align-items: start; }
@media (max-width: 820px) { .o-autorze { grid-template-columns: 1fr; gap: 10px; } }
.fakty { background: var(--surface); border: 1px solid var(--line); border-radius: 20px; padding: 18px; margin-top: 2rem; }
.fakty h2 { font-size: 1rem; margin: 0 0 10px; }
.fakty ul { list-style: none; padding: 0; margin: 0; display: grid; gap: 8px; }
.fakty li { display: flex; gap: 10px; align-items: center; font-size: .95rem; }
.fakty li::before { content: "✓"; width: 26px; height: 26px; border-radius: 8px; display: grid; place-items: center; flex: none;
                    font-weight: 700; color: #2E7A4C; background: #E3F1E8; }
@media (prefers-color-scheme: dark) { .fakty li::before { color: #63BE88; background: #1E3328; } }
.spis { display: grid; gap: 10px; max-width: 860px; margin-top: 1.4rem; }
.wiersz-dok { display: grid; grid-template-columns: auto minmax(0, 1fr); gap: 10px 14px; align-items: center;
              background: var(--surface); border: 1px solid var(--line); border-left: 6px solid var(--c); border-radius: 14px; padding: 12px 14px; }
.wiersz-dok img { width: 42px; height: 42px; border-radius: 12px; display: block; }
.wiersz-dok h2 { margin: 0; font-size: 1.05rem; }
.wiersz-dok h2 small { display: block; font: 400 .82rem/1.4 var(--font-jp); color: var(--text-muted); margin-top: 2px; }
.wiersz-dok .dl { grid-column: 2; display: flex; flex-wrap: wrap; gap: 6px; padding: 0; margin: 0; list-style: none; }
@media (max-width: 700px) { .wiersz-dok .dl { grid-column: 1 / -1; } }
.dl a span { color: var(--text-muted); font-size: .78rem; margin-left: 4px; }

/* stopka */
footer { margin-top: 56px; border-top: 1px solid var(--line); padding: 26px 0 40px; display: flex; flex-wrap: wrap;
         gap: 10px 22px; font-size: .88rem; color: var(--text-muted); align-items: center; }
footer a { color: inherit; }
footer .wydawca { flex-basis: 100%; display: flex; align-items: center; justify-content: space-between; gap: 12px; }
footer .wydawca p { margin: 0; }
footer .wydawca a { color: var(--ca); font-weight: 600; }
.nota { font-size: .8rem; margin-top: 2rem; }
code { font-size: .9em; }
"""


# ---------------------------------------------------------------- dane

def wczytaj_manifest():
    return json.loads((NARZEDZIA / "apps.json").read_text(encoding="utf-8"))


def data_zrodla(repo: Path, plik: Path, ref: str = "HEAD") -> str:
    """Data ostatniej zmiany pliku metadanych **na nazwanym stanie**.

    `lastmod` w mapie witryny ma mówić, kiedy zmieniła się TREŚĆ, a nie kiedy
    ktoś uruchomił generator. Data z zegara psułaby jedno i drugie: nie niosłaby
    informacji i odbierała wynikowi powtarzalność bit w bit.

    **Domyślne `HEAD` było wadą i kosztowało cofniętą datę na żywo.** 16.09.2026
    ta sama komenda dała 12.09 na Macu (gałąź wydaniowa) i 09.09 na maszynie
    windowsowej (`main`) — czyli dane strukturalne ogłosiły, że strona jest
    starsza, niż była dzień wcześniej. Stan podaje wołający, ze znacznika
    `sklep/<wersja>`.
    """
    wynik = subprocess.run(["git", "-C", str(repo), "log", "-1", "--format=%cs", ref,
                            "--", str(plik)], capture_output=True, text=True)
    return (wynik.stdout or "").strip() or "2026-09-08"


def stan_sklepowy(repo: Path, wpis: dict) -> str:
    """Znacznik `sklep/<wersja>` — jedyne źródło treści karty produktu.

    **Witryna mówi to, co kupujący naprawdę zobaczy w App Store**, czyli wersję
    `READY_FOR_SALE` — nie tę, która czeka w recenzji, i nie tę, nad którą ktoś
    właśnie pracuje. Rozstrzygnięcie Jakuba 16.09.2026, po dniu, w którym
    przeliczenie z drugiej maszyny cofnęło treść na żywo: generator czytał
    „cokolwiek jest wymeldowane", więc to samo polecenie dawało inny wynik
    na Macu i na Windowsie, a oba wyglądały poprawnie.

    **Brak znacznika jest awarią, nie cichym powrotem do dysku.** Milczący odwrót
    przywróciłby dokładnie tę wadę — tylko rzadziej i trudniej do złapania.
    Znacznik zakłada droga wydania, w chwili gdy wersja wchodzi do sklepu.
    """
    wersja = wpis.get("wersja")
    if not wersja:
        raise SystemExit(f"{wpis['slug']}: manifest nie podaje wersji sklepowej "
                         f"(pole `wersja` w Tools/apps.json)")
    ref = f"sklep/{wersja}"
    if not znacznik_istnieje(repo, ref):
        # Katsuyokei 1.5.0: build zbudowano z numerem nadpisanym przy archiwizacji, więc
        # commitu buildu nie da się wskazać — ale opis karty jest dowiedziony równością
        # tekstu (`sklep-opis/<wersja>`), i to on jest nazwanym stanem dla treści.
        if znacznik_istnieje(repo, f"sklep-opis/{wersja}"):
            return f"sklep-opis/{wersja}"
        raise SystemExit(
            f"{wpis['slug']}: brak znacznika {ref} w {repo.name}.\n"
            f"  Strona produktowa bierze treść ze stanu wersji stojącej w sklepie.\n"
            f"  Znacznik zakłada się na commicie podbicia numeru:\n"
            f"    git -C {repo} tag -a {ref} <commit> -m 'Wersja {wersja} w sklepie'\n"
            f"  Numer w manifeście sprawdzisz: python3 Tools/generuj-strony.py --sprawdz-sklep")
    return ref


def znacznik_istnieje(repo: Path, ref: str) -> bool:
    return subprocess.run(["git", "-C", str(repo), "rev-parse", "-q", "--verify",
                           f"refs/tags/{ref}"], capture_output=True).returncode == 0


def stan_opisu(repo: Path, wpis: dict) -> str:
    """Znacznik, z którego czytamy TEKSTY karty: `sklep-opis/<wersja>`, a bez niego `sklep/<wersja>`.

    Opis wydanej wersji poprawiano w ASC po commicie buildu (Bunmyaku 1.6.0, Joshi 1.5.1),
    więc znacznik buildu niósł starszy tekst niż karta w App Store. `sklep-opis/<wersja>`
    zakłada `jp-grammar/Tools/synchronizuj-sklep.py` na commicie, którego metadane są
    RÓWNE opisowi z publicznego lookup — dowodem jest tekst, nie data (audyt 26.10, OFR-01).
    Kadry i pbxproj zostają na stanie buildu.
    """
    ref = f"sklep-opis/{wpis['wersja']}"
    return ref if znacznik_istnieje(repo, ref) else stan_sklepowy(repo, wpis)


def zbierz(manifest):
    """Metadane wszystkich aplikacji w obu językach, ze stanu wersji ze sklepu."""
    apki = []
    for wpis in sorted(manifest["aplikacje"], key=lambda a: a["kolejnosc"]):
        repo = ZRODLA / wpis["repo"]
        if not repo.exists():
            raise SystemExit(f"{wpis['slug']}: brak drzewa {repo}")
        ref = stan_sklepowy(repo, wpis)
        ref_opisu = stan_opisu(repo, wpis)
        teksty = {}
        for jezyk in JEZYKI:
            teksty[jezyk] = metadane.teksty(repo, wpis, jezyk, ref_opisu)
            plik = (Path("docs/app-store/version-texts.json") if wpis["zrodlo"] == "kaname"
                    else Path(f"docs/app-store/APP_STORE_METADATA_{jezyk.upper()}.md"))
        repo_zrzutow = ZRODLA / wpis.get("repoZrzuty", wpis["repo"])
        ref_zrzutow = ref if repo_zrzutow == repo else stan_sklepowy(repo_zrzutow, wpis)
        podpisy = {j: podpisy_kadrow(repo_zrzutow, j, ref_zrzutow) for j in JEZYKI}
        faq = faq_rekordy().get(wpis["slug"])
        if faq is None:
            raise SystemExit(f"{wpis['slug']}: brak rekordu FAQ w Tools/faq.json")
        apki.append({**wpis, "teksty": teksty, "repoSciezka": repo, "podpisy": podpisy,
                     "faq": faq, "wymagania": wymagania_systemu(repo, ref),
                     "stanSklepowy": ref, "stanOpisu": ref_opisu,
                     # Strona zmienia się z opisem ALBO z FAQ — data jest późniejszą z dwóch.
                     "data": max(filter(None, (data_zrodla(repo, plik, ref_opisu),
                                               data_faq(wpis["slug"]))))})
    return apki


def zbierz_zapowiedziane(manifest):
    """Aplikacje, których jeszcze nie ma — nazwa i podtytuł, i nic więcej.

    **Trzeci stan, nie odmiana `wSklepie: false`.** Tamta flaga znaczy „złożona,
    czeka na recenzję Apple": buduje pełną stronę produktową i wymaga kompletu
    metadanych oraz dokumentów prawnych. Aplikacja bez produktu nie ma czym tego
    wypełnić — a wymyślenie opisu byłoby wymyśleniem treści.

    Zapowiedziana dostaje **wyłącznie kartę** w sekcji „Co dojdzie do rodziny" na
    mapie rodziny. Brak sekcji w manifeście nie jest błędem: rodzina bez planów
    po prostu nie ma czego zapowiadać.
    """
    wpisy = manifest.get("zapowiedziane") or []
    out = []
    for wpis in sorted(wpisy, key=lambda a: a["kolejnosc"]):
        repo = ZRODLA / wpis["repo"]
        if not repo.exists():
            raise SystemExit(f"{wpis['slug']}: brak drzewa {repo}")
        teksty = {j: metadane.zapowiedz(repo, j) for j in JEZYKI}
        out.append({**wpis, "teksty": teksty, "repoSciezka": repo})
    return out


# ---------------------------------------------------------------- HTML

def e(tekst: str) -> str:
    return html.escape(tekst, quote=False)


def wzgledny(z_glebokosci: int, cel: str) -> str:
    """Odsyłacz wewnętrzny — w tej samej postaci, co `canonical` i mapa witryny.

    **Postać katalogowa, nie `…/index.html`**, i to jest naprawa z pomiaru
    16.09.2026: **1013 odsyłaczy wewnętrznych kończyło się na `index.html`,
    zero miało postać katalogową** — a `canonical`, `hreflang` i `sitemap.xml`
    mówiły wyłącznie katalogiem. Obie postacie oddają 200 (GitHub Pages nie
    przekierowuje), więc nic nie ginęło z indeksu, ale całe przechodzenie robota
    wewnątrz witryny biegło po adresach, które strona sama nazywa niekanonicznymi.

    `publiczny()` stało tu obok od początku, z tym samym uzasadnieniem — tylko
    używane było na zewnątrz, a nie w odsyłaczach.

    Pusty wynik znaczy „ta sama strona, korzeń": `index.html` z głębokości zero.
    Musi zostać `./`, bo `href=""` przeglądarka czyta jako adres bieżący RAZEM
    z zapytaniem i kotwicą — czyli coś innego niż korzeń witryny.
    """
    return (("../" * z_glebokosci) + publiczny(cel)) or "./"


def akapit_html(akapit: str) -> str:
    """Jeden akapit opisu sklepowego → HTML.

    Opisy rodziny mają stały kształt, wypracowany przy dziesięciu kartach:
    akapit pisany wersalikami jest nagłówkiem sekcji, akapit złożony z linii
    zaczynających się od „•" albo „1." jest listą, reszta jest prozą. Nic tu nie
    jest przepisywane — zmienia się wyłącznie znacznik.
    """
    linie = [l.strip() for l in akapit.split("\n") if l.strip()]
    litery = [z for z in akapit if z.isalpha()]
    if len(linie) == 1 and litery and all(z.isupper() for z in litery) and len(akapit) < 80:
        return f"<h3>{e(akapit)}</h3>"
    if len(linie) > 1 and all(re.match(r"^([•–-]|\d+\.)\s", l) for l in linie):
        pozycje = "".join(f"<li>{e(re.sub(r'^([•–-]|\d+\.)\s+', '', l))}</li>" for l in linie)
        znacznik = "ol" if re.match(r"^\d+\.", linie[0]) else "ul"
        klasa = "" if znacznik == "ol" else ' class="zwykla"'
        return f"<{znacznik}{klasa}>{pozycje}</{znacznik}>"
    return "<p>" + "<br>".join(z_linkami(l) for l in linie) + "</p>"


ADRES_W_TEKSCIE = re.compile(r"https?://[^\s<>\"]+[^\s<>\".,;:!?)]")


def z_linkami(linia: str) -> str:
    """Tekst z adresami zamienionymi na `<a>` (audyt WEB-05: EULA i polityka jako goły tekst).

    Tylko pełne adresy `http(s)://` — opis sklepowy zawsze je tak pisze, a zgadywanie
    adresu z samej domeny zamieniałoby w link przypadkowe słowa. Reszta jest escapowana.
    """
    wynik, ostatni = [], 0
    for m in ADRES_W_TEKSCIE.finditer(linia):
        wynik.append(e(linia[ostatni:m.start()]))
        wynik.append(f'<a href="{e(m.group(0))}">{e(m.group(0))}</a>')
        ostatni = m.end()
    wynik.append(e(linia[ostatni:]))
    return "".join(wynik)


def kotwica(tekst: str, zajete: set) -> str:
    """Adres kotwicy z nagłówka sekcji — bez znaków, które trzeba by kodować.

    Nagłówki są po polsku i po angielsku, więc ogonki idą przez rozkład Unicode
    do liter podstawowych. Adres z `%C4%85` w środku działa, ale nie da się go
    komuś podyktować ani wkleić do rozmowy bez tłumaczenia się z niego.
    """
    # `ł` i `Ł` **nie są literą z ogonkiem** — to osobne znaki i rozkład Unicode ich
    # nie rusza. Bez tej podmiany „WYŁAWIANIE ZDAŃ" dawało kotwicę `wy-awianie-zdan`.
    tekst = tekst.lower().replace("ł", "l")
    goly = unicodedata.normalize("NFKD", tekst)
    slug = re.sub(r"[^a-z0-9]+", "-", "".join(z for z in goly if not unicodedata.combining(z)))
    slug = slug.strip("-") or "sekcja"
    kandydat, licznik = slug, 2
    while kandydat in zajete:
        kandydat, licznik = f"{slug}-{licznik}", licznik + 1
    zajete.add(kandydat)
    return kandydat


def opis_html(opis: str) -> tuple:
    """Opis sklepowy jako HTML **i lista jego nagłówków**.

    Nagłówki dostają kotwice z dwóch powodów naraz: żeby dało się zbudować nad
    opisem spis treści (2200–4100 znaków jednym ciągiem to osiem do dziesięciu
    przewinięć na telefonie, bez żadnego punktu zaczepienia) i żeby dało się
    podesłać komuś adres prosto do sekcji, a nie do całej strony.
    """
    zajete, naglowki, kawalki = set(), [], []
    for akapit in metadane.akapity(opis):
        znacznik = akapit_html(akapit)
        if znacznik.startswith("<h3>"):
            tekst = znacznik[len("<h3>"):-len("</h3>")]
            adres = kotwica(akapit, zajete)
            naglowki.append((adres, tekst))
            znacznik = f'<h3 id="{adres}">{tekst}</h3>'
        kawalki.append(znacznik)
    return "\n".join(kawalki), naglowki


def meta_opis(teksty: dict) -> str:
    """Treść `<meta name="description">` — podtytuł plus pierwsze zdanie opisu.

    Oba pola są przejrzane i oba mówią o aplikacji zdaniem, a nie listą słów.
    Limit 155 znaków jest po to, żeby wyszukiwarka nie ucinała w połowie myśli.
    """
    zdania = metadane.zdania(teksty["opis"])
    # Samo pierwsze zdanie bywa za krótkie na zajawkę w wynikach: „Shindan nie uczy."
    # to prawda i zdanie ze sklepu, ale jako cała zajawka odstrasza. Dobieramy
    # kolejne zdania tego samego akapitu, dopóki mieszczą się w limicie.
    tresc = teksty["podtytul"].rstrip(".") + "."
    for zdanie in zdania:
        kandydat = f"{tresc} {zdanie}"
        if len(kandydat) > 155:
            break
        tresc = kandydat
    if tresc.rstrip(".") == teksty["podtytul"].rstrip("."):
        pierwsze = zdania[0] if zdania else ""
        return pierwsze[:152].rstrip(" ,;–-") + "…" if len(pierwsze) > 155 else \
            (f"{tresc} {pierwsze}"[:152].rstrip(" ,;–-") + "…")
    return tresc


def publiczny(adres: str) -> str:
    """Adres w postaci, w jakiej ma stać w linku kanonicznym i w mapie witryny.

    GitHub Pages oddaje tę samą stronę pod `…/apps/kaname/` i `…/apps/kaname/index.html`.
    Dwa adresy na jedną stronę to dokładnie ta sytuacja, dla której wymyślono link
    kanoniczny — więc wszędzie na zewnątrz mówimy katalogiem, a nie plikiem.
    """
    return adres[:-len("index.html")] if adres.endswith("index.html") else adres


def strona(*, jezyk, tytul, opis, kanoniczny, alternatywny, tresc, glebokosc,
           manifest, jsonld=None, dodatkowa_glowa="", nawigacja="", stopka_html="",
           kolor=None, pas=False):
    """Szkielet strony. `kolor` to slug apki, w której barwach stoi strona (zmienne
    na `<body>`), a `pas=True` stawia pasek witryny na kolorowym tle — tak zaczyna
    się strona apki, bo pas w kolorze apki to jej szyld (makieta W01)."""
    n = NAPISY[jezyk]
    baza = manifest["bazaAdresu"]
    kanoniczny, alternatywny = publiczny(kanoniczny), publiczny(alternatywny)
    inny = "en" if jezyk == "pl" else "pl"
    czesci = [
        "<!doctype html>",
        f'<html lang="{n["html_lang"]}">',
        "<head>",
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<title>{e(tytul)}</title>",
        f'<meta name="description" content="{html.escape(opis, quote=True)}">',
        f'<link rel="canonical" href="{baza}/{kanoniczny}">',
        f'<link rel="alternate" hreflang="{jezyk}" href="{baza}/{kanoniczny}">',
        f'<link rel="alternate" hreflang="{inny}" href="{baza}/{alternatywny}">',
        f'<link rel="alternate" hreflang="x-default" href="{baza}/{alternatywny if jezyk == "pl" else kanoniczny}">',
        f'<meta property="og:title" content="{html.escape(tytul, quote=True)}">',
        f'<meta property="og:description" content="{html.escape(opis, quote=True)}">',
        f'<meta property="og:url" content="{baza}/{kanoniczny}">',
        '<meta property="og:type" content="website">',
        f'<meta property="og:site_name" content="{html.escape(n["tytul_mapy"], quote=True)}">',
        f'<meta property="og:locale" content="{"pl_PL" if jezyk == "pl" else "en_US"}">',
        f'<meta property="og:locale:alternate" content="{"en_US" if jezyk == "pl" else "pl_PL"}">',
        # Kolor paska przeglądarki = tło strony, jasne i ciemne. Do 2.0 stała tu
        # czerwień Kaname na każdej stronie, także na stronie Joshiego.
        f'<meta name="theme-color" media="(prefers-color-scheme: light)" '
        f'content="{wyglad.DANE["neutralne"]["background"]["light"]}">',
        f'<meta name="theme-color" media="(prefers-color-scheme: dark)" '
        f'content="{wyglad.DANE["neutralne"]["background"]["dark"]}">',
        # Ikona witryny. Google pokazuje ją obok wyniku na telefonie i **wymaga
        # co najmniej 48 px**; kafelek 180 px obsługuje iOS i podwójną gęstość.
        #
        # **Adresem bezwzględnym, nie względnym, i to jest naprawa z pomiaru.**
        # Zgłoszenie Jakuba 09.09.2026: ikona widoczna na mapie rodziny, na
        # podstronie aplikacji nie. Znacznik był na obu, ale mapa leży w korzeniu
        # (`assets/…`), a podstrona dwa katalogi niżej (`../../assets/…`) — i to
        # jedyne, czym się różniły. Adres bezwzględny zdejmuje głębokość z równania
        # i zgadza się z tym, co dostają dokumenty prawne.
        f'<link rel="icon" type="image/png" sizes="48x48" '
        f'href="{baza}/assets/znak-48.png">',
        f'<link rel="apple-touch-icon" href="{baza}/assets/znak-180.png">',
        dodatkowa_glowa,
        f"<style>\n{STYL}</style>",
    ]
    if jsonld:
        czesci.append('<script type="application/ld+json">\n'
                      + json.dumps(jsonld, ensure_ascii=False, indent=2) + "\n</script>")
    # Jeden `<main>` na stronę: czytnik ekranu daje wtedy skok do treści z pominięciem
    # nawigacji. Pasek języka i powrotu stoi **poza** nim, bo jest nawigacją, a stopka
    # poza nim, bo jest stopką — gdyby siedziały w środku, „przejdź do treści"
    # prowadziłoby do linków, czyli dokładnie tam, skąd czytnik miał uciec.
    # Że ta linia naprawdę wstawia landmark, sprawdza bramka 9 — na wytworze.
    # Skip-link. Położenie `<main>` było w tym pliku uzasadniane właśnie tym
    # mechanizmem — „przejdź do treści" ma omijać nawigację — a samego linku
    # nie było na żadnej stronie. Widoczny dopiero po dojściu do niego klawiszem.
    do_tresci = f'<a class="do-tresci" href="#tresc">{e(n["do_tresci"])}</a>'
    # Nota licencyjna znaku Androida — **tylko na stronach, na których ten znak
    # naprawdę stanął**. CC BY 3.0 adnotacji wymaga, a nota nad stroną bez znaku
    # jest szumem prawnym: mówi o rzeczy, której czytelnik tam nie widzi.
    #
    # Liczona z WYTWORU (`tresc`), nie z zamiaru — bo o tym, czy znak padł,
    # rozstrzyga `sklepy()` per aplikacja, a nie ustawienie strony. Dziś ta linia
    # nie zapala się nigdzie: żadna apka nie stoi na Play. Zapali się w dniu portu,
    # sama, bez pamiętania o niej.
    nota = ""
    if ZNAKI_PLATFORM == "logo" and 'data-platforma="android"' in tresc:
        nota = f'<p class="podtytul nota">{e(n["android_cc_by"])}</p>'
    if nawigacja:
        if pas == "cienki":
            nawigacja = f'<div class="cienki"><div class="in">{nawigacja}</div></div>'
        elif pas:
            nawigacja = f'<div class="pas"><div class="in">{nawigacja}</div></div>'
        else:
            nawigacja = f'<div class="in">{nawigacja}</div>'
    if nota:
        nota = f'<div class="in">{nota}</div>'
    if stopka_html:
        stopka_html = f'<div class="in">{stopka_html}</div>'
    # Pozy Kinako liczone z WYTWORU, nie deklarowane przez wołającego: definicja,
    # której nikt nie używa, to kilobajty na stronie, a użycie bez definicji to
    # pusty kwadrat — oba błędy znikają, gdy listę składa to, co naprawdę stoi w HTML.
    cialo = do_tresci + nawigacja + tresc + nota + stopka_html
    czesci += ["</head>", f"<body{wyglad.kolor(kolor) if kolor else ''}>",
               wyglad.symbole(wyglad.uzyte_pozy(cialo)), do_tresci, nawigacja,
               f'<main id="tresc">{tresc}</main>', nota, stopka_html,
               "</body>", "</html>", ""]
    return "\n".join(cz for cz in czesci if cz)


def gora(jezyk, glebokosc, alternatywny, manifest, mapa=True, powrot=None, tu=None):
    """Pasek witryny: znak z nazwą, trzy wejścia, Instagram i przełącznik języka.

    Znak jest linkiem do mapy rodziny na podstronach, a na samej mapie zwykłym
    obrazkiem — link prowadzący do strony, na której się stoi, jest dla czytnika
    ekranu szumem. `tu` podświetla wejście bieżącej części witryny i z tego samego
    powodu zdejmuje z niego link.

    **Powrót prowadzi do rodzica, a nie zawsze do mapy aplikacji.** Strona grupy N5
    leży dwa piętra pod `/nauka/` — wyprowadzanie jej na mapę dziesiątki kazałoby
    wracać przez korzeń. Stoi w osobnym wierszu pod paskiem, jak okruszek w makiecie.
    """
    n = NAPISY[jezyk]
    dom = wzgledny(glebokosc, "index.html" if jezyk == "pl" else "en/index.html")
    autor = "o-autorze/index.html" if jezyk == "pl" else "en/about/index.html"
    # Opis znaku jest **pusty**, gdy obok stoi nazwa witryny tekstem: czytnik
    # przeczytałby inaczej dwa razy pod rząd to samo.
    obrazek = (f'<img src="{wzgledny(glebokosc, "assets/znak-180.png")}" '
               f'alt="" width="32" height="32">')
    nazwa = f'{obrazek}<span>{e(manifest["nazwaWitryny"])}</span>'
    logo = (f'<a class="logo" href="{dom}">{nazwa}</a>' if mapa
            else f'<span class="logo">{nazwa}</span>')

    def wejscie(klucz, cel, etykieta):
        if tu == klucz:
            return f'<span class="tu zbedne" aria-current="page">{e(etykieta)}</span>'
        return f'<a class="zbedne" href="{wzgledny(glebokosc, cel)}">{e(etykieta)}</a>'

    wejscia = (wejscie("aplikacje", "index.html" if jezyk == "pl" else "en/index.html",
                       n["nav_aplikacje"])
               + wejscie("nauka", ROZDROZE[jezyk], n["nauka_link"])
               + wejscie("autor", autor, n["autor_link"]))
    if powrot:
        cel_powrotu, etykieta_powrotu = powrot
        powrot = f'<a class="powrot" href="{cel_powrotu}">← {e(etykieta_powrotu)}</a>'
    else:
        powrot = f'<a class="powrot" href="{dom}">← {e(n["wroc"])}</a>' if mapa and not tu else ""
    jezyk_html = (f'<a href="{manifest["bazaAdresu"]}/{publiczny(alternatywny)}" '
                  f'lang="{"en" if jezyk == "pl" else "pl"}">{e(n["inny_jezyk"])}</a>')
    return (f'<nav class="gora" aria-label="{e(n["nawigacja"])}">'
            f'{logo}{wejscia}{link_instagram()}{jezyk_html}{powrot}</nav>')


def link_instagram(z_tekstem=False):
    """Znak społecznościowy; bez zewnętrznych fontów, skryptów i trackerów."""
    znak = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            'stroke-width="1.8" aria-hidden="true" focusable="false">'
            '<rect x="3" y="3" width="18" height="18" rx="5"/>'
            '<circle cx="12" cy="12" r="4"/>'
            '<circle cx="17.5" cy="6.5" r="1" fill="currentColor" stroke="none"/>'
            '</svg>')
    tekst = '<span>@jd_japanese</span>' if z_tekstem else ''
    return ('<a class="instagram" href="https://www.instagram.com/jd_japanese/" '
            'aria-label="Instagram @jd_japanese">' + znak + tekst + '</a>')


def stopka(jezyk, glebokosc, manifest, kontakt=None, spis_dokumentow=False,
           nauka=True, co_dalej=True):
    """Stopka. `spis_dokumentow=True` na stronie spisu — żeby nie linkowała sama
    do siebie, tak jak `gora()` nie linkuje do mapy, stojąc na mapie.

    `nauka=False` z tego samego powodu na rozdrożu stron tematycznych. Wyjście
    na to rozdroże stoi w stopce **każdej** strony z rozmysłu: strona bez
    wejścia jest stroną, której nie ma, a 09.09.2026 sześćdziesiąt dziewięć
    dokumentów prawnych stało dokładnie w takim stanie.

    `co_dalej=False` na samej stronie „Co dalej", z tego samego powodu co dwa wyżej.
    Poza nią link stoi wszędzie i to jest **jedyne** wejście na tę stronę ([poz. 295]):
    mapa rodziny mówi o dziesięciu rzeczach, które są, i nie zaczyna mówić o czymś,
    czego nie ma, tuż obok nich.
    """
    n = NAPISY[jezyk]
    spis = "dokumenty.html" if jezyk == "pl" else "en/documents.html"
    autor = "o-autorze/index.html" if jezyk == "pl" else "en/about/index.html"
    dalej = "co-dalej/index.html" if jezyk == "pl" else "en/whats-next/index.html"
    linki = ([] if spis_dokumentow
             else [f'<a href="{wzgledny(glebokosc, spis)}">{e(n["spis_link"])}</a>'])
    if nauka:
        linki.insert(0, f'<a href="{wzgledny(glebokosc, ROZDROZE[jezyk])}">'
                        f'{e(n["nauka_link"])}</a>')
    if co_dalej:
        linki.insert(0, f'<a href="{wzgledny(glebokosc, dalej)}">{e(n["dalej_link"])}</a>')
    linki.insert(0, f'<a href="{wzgledny(glebokosc, autor)}">{e(n["autor_link"])}</a>')
    if kontakt:
        linki.append(f'<a href="mailto:{kontakt}">{e(kontakt)}</a>')
    linki.append(link_instagram(z_tekstem=True))
    czlony = [f"<span>{e(manifest['autor'])} · {e(manifest['nazwaWitryny'])}.pl</span>"] + linki
    return (f"<footer>{''.join(czlony)}<div class=\"wydawca\">{wydawca_html(jezyk, manifest)}"
            f"{wyglad.kinako('spiacy', 28)}</div></footer>")


def wydawca_html(jezyk, manifest):
    """Kto wydaje aplikacje — [poz. 779]. Link idzie do Aseity i **tylko do Aseity**:
    rodzina JP nie linkuje do cwicz.to i cwicz.to nie linkuje do niej (decyzja
    Jakuba, 26.10.2026); bramka 25 pilnuje obu kierunków na wytworze witryny."""
    n = NAPISY[jezyk]
    w = manifest["wydawca"]
    # Role od 27.10.2026 (audyt TRUST-01, decyzja Jakuba): autorem i sprzedawcą jest
    # Jakub — tak, jak pokazuje karta App Store (Provider: osoba). Aseity zostaje
    # z linkiem jako firma, którą współprowadzi, a nie jako wydawca aplikacji.
    return (f'<p>{e(n["wydawca_przed"].format(autor=manifest["autor"]))} '
            f'<a href="{w["url"][jezyk]}">{e(w["nazwa"])}</a>.</p>')


# ---------------------------------------------------------------- strony

def sciezki(slug, jezyk):
    if jezyk == "pl":
        return f"apps/{slug}/index.html", 2
    return f"en/apps/{slug}/index.html", 3


#: Kolejność platform na stronie. **Stała, nie z manifestu** — kolejność przycisków ma
#: być ta sama na każdej podstronie, a wynik generatora powtarzalny bit w bit.
PLATFORMY = ("ios", "android")

#: Klucz w `NAPISY` z nazwą sklepu danej platformy.
NAZWA_SKLEPU = {"ios": "w_sklepie", "android": "w_sklepie_google"}

#: Nazwa systemu w danych strukturalnych `SoftwareApplication`.
SYSTEM = {"ios": "iOS", "android": "Android"}

#: Klucz w `NAPISY` z nazwą urządzenia nad galerią kadrów.
URZADZENIE = {"ios": "urzadzenie_ios", "android": "urzadzenie_android"}

#: Adres w sklepie, per platforma. Apple identyfikuje aplikację **liczbą**, Google
#: **identyfikatorem pakietu** — to nie jest ten sam rodzaj wartości i dlatego nie stoją
#: w jednym polu.
ADRES_SKLEPU = {
    "ios": lambda i: f"https://apps.apple.com/app/id{i}",
    "android": lambda i: f"https://play.google.com/store/apps/details?id={i}",
}

#: Klucz w `NAPISY` z nazwą systemu dla czytnika ekranu przy ikonce platformy.
PLATFORMA_NAZWA = {"ios": "platforma_ios", "android": "platforma_android"}

#: **Którym znakiem oznaczamy platformę.** Rozstrzygnięcie Jakuba 16.09.2026: logo
#: systemów. Stała istnieje, bo ten wybór ma cenę, którą trzeba dało się cofnąć bez
#: przerabiania układu — wszystkie warianty oddają ten sam `<span class="platformy">`
#: o tym samym pudełku, różni się wyłącznie zawartość `<svg>`.
#:
#: **Cena wariantu „logo", nazwana, a nie obejdzona:** znak Apple nie jest udostępniony
#: jako znacznik zgodności (Apple przewiduje do tego plakietkę „Download on the App
#: Store"), a jego wytyczne zabraniają przebarwiania — podczas gdy cała ta konstrukcja
#: stoi na `currentColor`, czyli na przebarwianiu, bo inaczej znak znika w trybie
#: ciemnym. Robot Androida jest na CC BY 3.0 i adnotacji wymaga; tę generator dokłada
#: sam, na stronach, na których robot faktycznie stanął.
#:
#: `"glif"` to ta sama informacja bez cudzych znaków: własny rysunek urządzenia.
ZNAKI_PLATFORM = "logo"          # "logo" | "glif"

#: Znaki platform. Rysowane w kodzie, nie plikiem w `assets/`, i to jest decyzja
#: z trzech pomiarów: `<img src=".svg">` **nie dziedziczy `currentColor`**, więc w trybie
#: ciemnym znak znika i trzeba by dwóch plików plus `<picture>`; plik wchodzi pod bramkę
#: odsyłaczy i pod maszynerię skrótów, bo `rsvg-convert` nie daje powtarzalnego bajtu;
#: a dziesięć osadzeń po ~200 bajtów jest tańsze niż dziesięć żądań HTTP na stronie,
#: która nie ma dziś ANI JEDNEGO zewnętrznego zasobu.
#:
#: Bez `width`/`height` w znaczniku — rozmiar idzie z CSS w `em`, żeby znak skalował się
#: razem z tytułem karty.
GLIFY = {
    "logo": {
        "ios": '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true" '
               'focusable="false"><path d="M16.3 12.8c0-2.2 1.8-3.3 1.9-3.3-1-1.5-2.7-1.7-3.3-1.7'
               '-1.4-.1-2.7.8-3.4.8-.7 0-1.8-.8-3-.8-1.5 0-2.9.9-3.7 2.3-1.6 2.7-.4 6.8 1.1 9'
               '.8 1.1 2.1 1.6 2.3 2.6 2.3s1.3-.6 2.6-.6 1.6.6 2.7.6 1.8-1 2.5-2c.8-1.2 1.1-2.3'
               ' 1.1-2.4 0 0-2.1-.8-2.1-3.2zM14.1 6.3c.6-.7 1-1.7.9-2.7-.8 0-1.9.6-2.5 1.3-.5.6'
               '-1 1.6-.9 2.6.9.1 1.8-.5 2.5-1.2z"/></svg>',
        "android": '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true" '
                   'focusable="false"><path d="M17.5 9.3c-.5 0-.9.4-.9.9v4.4c0 .5.4.9.9.9s.9-.4'
                   '.9-.9V10.2c0-.5-.4-.9-.9-.9zM6.5 9.3c-.5 0-.9.4-.9.9v4.4c0 .5.4.9.9.9s.9-.4'
                   '.9-.9V10.2c0-.5-.4-.9-.9-.9zM7.4 15.6c0 .5.4.9.9.9h.7v2.2c0 .5.4.9.9.9s.9-.4'
                   '.9-.9v-2.2h1.4v2.2c0 .5.4.9.9.9s.9-.4.9-.9v-2.2h.7c.5 0 .9-.4.9-.9V9.7H7.4v5.9z'
                   'M14.6 6.3l.8-1.3c.1-.1 0-.3-.1-.3-.1-.1-.3 0-.3.1l-.8 1.3c-.7-.3-1.4-.4-2.2-.4'
                   's-1.5.1-2.2.4l-.8-1.3c-.1-.1-.2-.2-.3-.1-.1.1-.2.2-.1.3l.8 1.3C7.9 7 6.9 8.3 6.8 9.8'
                   'h10.4c-.1-1.5-1.1-2.8-2.6-3.5zM9.7 8.4c-.2 0-.4-.2-.4-.4s.2-.4.4-.4.4.2.4.4-.2.4-.4.4z'
                   'm4.6 0c-.2 0-.4-.2-.4-.4s.2-.4.4-.4.4.2.4.4-.2.4-.4.4z"/></svg>',
    },
    "glif": {
        "ios": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
               'aria-hidden="true" focusable="false"><rect x="6.5" y="2.5" width="11" height="19" '
               'rx="3"/><path d="M10 5.2h4"/></svg>',
        "android": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
                   'aria-hidden="true" focusable="false"><rect x="6.5" y="2.5" width="11" '
                   'height="19" rx="1.5"/><path d="M10 18.6h4"/></svg>',
    },
}


def znaczki_platform(a, jezyk):
    """Ikonki platform, na których aplikacja STOI — jeden `<span>` na kartę.

    **Jeden wrapper z dwoma glifami, nie dwa wrappery**, żeby bramka mogła liczyć
    jedno i drugie osobno i złapać różnicę.

    Źródłem prawdy jest `sklepy()` — ta funkcja nie dokłada własnej wiedzy o sklepach
    i nie czyta manifestu. Dzięki temu w dniu portu wystarczy blok `sklepy` w jednym
    wpisie: karta dostaje drugi znak sama, bramka sama przelicza oczekiwanie.

    **Nazwa systemu dla czytnika ekranu stoi obok znaku**, tekstem poza ekranem —
    tym samym idiomem, co skip-link (`.do-tresci`). Ikona bez tekstu jest dla czytnika
    niewidzialna, a `aria-label` na `<svg>` bywa przez czytniki pomijany; tekst jest.
    """
    gdzie = [p for p in PLATFORMY if w_sklepie(a, p)]
    if not gdzie:
        return ""
    znaki = "".join(
        f'<span class="platforma" data-platforma="{p}">{GLIFY[ZNAKI_PLATFORM][p]}'
        f'<span class="czytnik">{e(NAPISY[jezyk][PLATFORMA_NAZWA[p]])}</span></span>'
        for p in gdzie)
    return f'<span class="platformy">{znaki}</span>'


def platformy_na_stronie(apki):
    """Ile znaków której platformy ma paść na mapie — oczekiwanie dla bramki 23."""
    return {p: sum(1 for a in apki if w_sklepie(a, p)) for p in PLATFORMY}


#: **Token dostawcy App Store (`pt`) do linków kampanii — [poz. 691].** Bez niego
#: linki zostają gołe, bo kampania bez tokenu nie jest liczona przez App Analytics,
#: a samo `ct=` byłoby obietnicą pomiaru, którego nie ma. Token widać w ASC →
#: App Analytics → Campaigns (Generate a Link); nie wychodzi z API ASC.
#: Witryna niczego nie śledzi: kampanię liczy Apple, po swojej stronie, i tylko
#: u osób, które zgodziły się dzielić danymi z twórcami aplikacji.
TOKEN_DOSTAWCY = "129317804"  # Jakub 08.10.2026, z linku wygenerowanego w ASC


def link_sklepu(a, platforma="ios", kampania=None):
    identyfikator = sklepy(a)[platforma]["id"]
    if platforma == "ios" and kampania and TOKEN_DOSTAWCY:
        # Kształt co do znaku jak link z ASC → App Analytics → Campaigns.
        return (f"https://apps.apple.com/app/apple-store/id{identyfikator}"
                f"?pt={TOKEN_DOSTAWCY}&ct={kampania}&mt=8")
    return ADRES_SKLEPU[platforma](identyfikator)


def sklepy(a):
    """Sklepy, w których aplikacja stoi albo ma stanąć — **jedyne miejsce, które o tym wie**.

    Dziś manifest opisuje jeden sklep dwoma polami: `appId` (liczba ASC) i `wSklepie`
    (bool). [poz. 307] mówi, czemu to nie wystarcza: **bool nie opisuje trzech stanów**
    („nie ma", „złożona, czeka na recenzję", „stoi"), a jedno `appId` nie ma miejsca na
    `applicationId` z Play.

    **Pola nie zmieniają kształtu i to jest decyzja, nie odkładanie.** Czyta je
    `japanese-tools/lib/rodzina.py` (obie), `jp-grammar/Tools/stan-rodziny.py` (`appId`)
    i `asc-marketing-url.py` (`appId`) — narzędzia, których z maszyny windowsowej nie da
    się uruchomić, więc zmiana kształtu byłaby zmianą niesprawdzoną w trzech miejscach naraz.

    Zamiast tego: **widok iOS wyprowadza się z dzisiejszych pól**, a blok `sklepy` pojawia
    się w manifeście dopiero wtedy, gdy aplikacja faktycznie wchodzi do drugiego sklepu.
    Dzięki temu dziś nie ma ani jednej wartości zapisanej dwa razy — a w dniu, w którym
    jakaś aplikacja stanie na Play, dwie prawdy o iOS zaczną istnieć obok siebie i **wtedy
    dopiero** bramka zaczyna pilnować ich zgody.

        "sklepy": {
          "ios":     {"id": "6802813564", "stan": "w-sklepie"},
          "android": {"id": "pl.jdjapanese.katsuyokei", "stan": "zlozona"}
        }

    Stany: `brak` · `zlozona` (czeka na recenzję) · `w-sklepie`.
    """
    jawne = a.get("sklepy")
    if jawne:
        return {p: jawne[p] for p in PLATFORMY if p in jawne}
    return {"ios": {"id": a["appId"],
                    "stan": "w-sklepie" if a.get("wSklepie") else "zlozona"}}


def w_sklepie(a, platforma=None):
    """Czy aplikacja stoi w sklepie — w tym konkretnym albo w którymkolwiek."""
    s = sklepy(a)
    if platforma:
        return s.get(platforma, {}).get("stan") == "w-sklepie"
    return any(w.get("stan") == "w-sklepie" for w in s.values())


def przyciski_sklepow(a, n, kampania=None):
    """Przyciski sklepów, po jednym na platformę, w stałej kolejności `PLATFORMY`.

    **Przy jednym sklepie wynik jest znak w znak taki jak przed [poz. 307]** — i to jest
    bramka tej zmiany, nie jej efekt uboczny: dziesięć dzisiejszych stron nie ma prawa
    drgnąć, bo model nauczył się drugiej platformy.
    """
    return "".join(
        f'<a class="przycisk" href="{e(link_sklepu(a, p, kampania))}">{e(n[NAZWA_SKLEPU[p]])} →</a>'
        for p in PLATFORMY if w_sklepie(a, p))


def wyjscie_do_sklepu(a, n, kampania=None):
    """Przycisk sklepu z tym, co w aplikacji jest za darmo — [poz. 691].

    `darmowe_<slug>` mówi konkretnie, co da się wypróbować, i rozdziela darmową
    treść, zakup i AI tak, jak robi to tekst sklepowy przy `sklep/<v>`. Apka bez
    takiego napisu dostaje dawną plakietkę — nic nie jest zgadywane.
    """
    if not a["wSklepie"]:
        return f'<p class="sklep"><span class="znacznik">{e(n["wkrotce"])}</span></p>'
    darmowe = n.get("darmowe_%s" % a["slug"])
    if darmowe:
        return (f'<p class="sklep">{przyciski_sklepow(a, n, kampania)}'
                f'<span class="darmowe">{e(darmowe)}</span></p>')
    return (f'<p class="sklep">{przyciski_sklepow(a, n, kampania)}'
            f'<span class="znacznik">{e(n["darmowa"])}</span></p>')


#: Drugi krok paska „Od czego zacząć” — fundament z makiety W01 (wariant B, przystanek 2).
FUNDAMENT = ("kaname", "joshi", "katsuyokei", "kazoekata")

#: Pikselowa brama z makiety (scenka torii, 015). Kolor z `--c`, czyli z apki strony.
TORII = ('<svg class="torii" width="96" height="84" viewBox="0 0 24 21" aria-hidden="true" '
         'focusable="false" shape-rendering="crispEdges"><g style="fill:var(--c)">'
         '<rect x="0" y="0" width="24" height="2"/><rect x="2" y="2" width="20" height="1"/>'
         '<rect x="2" y="5" width="20" height="2"/><rect x="4" y="3" width="2" height="18"/>'
         '<rect x="18" y="3" width="2" height="18"/><rect x="11" y="3" width="2" height="2"/>'
         '</g></svg>')


def scena_startu():
    """Kinako na drodze do bramy: trzy kropki za nim, trzy przed nim. Sama ozdoba."""
    kropki = "".join(f'<i class="{"byla" if i < 3 else ""}"></i>' for i in range(6))
    return (f'<div class="scena" aria-hidden="true"><div class="grunt"></div>'
            f'<div class="kropki">{kropki}</div>{TORII}{wyglad.kinako("standard", 120)}</div>')


def znak_wodny(a):
    """Pierwszy znak japońskiej nazwy — tło karty i pasa apki (ozdoba, `aria-hidden`)."""
    return f'<span class="znak-wodny" aria-hidden="true" lang="ja">{e(a["japonska"][:1])}</span>'


def karta_apki(a, jezyk, glebokosc):
    """Karta apki na mapie rodziny: kolorowa góra jak zakładka w apce (makieta W01).

    Znacznik na karcie niesie DWIE różne rzeczy i kolejność jest tu istotna:
    „Wkrótce w App Store" mówi o stanie w sklepie i **wygrywa**, bo aplikacji, której
    jeszcze nie ma, nie opisuje się listą platform. Ikonki platform stoją przy nazwie
    od 16.09.2026 (rozstrzygnięcie Jakuba): znak ~14 px czyta się jak atrybut, nie
    jak zdanie, a po porcie „nie u ciebie" jest prawdą, którą czytelnik chce znać
    PRZED kliknięciem.
    """
    n = NAPISY[jezyk]
    t = a["teksty"][jezyk]
    cel = wzgledny(glebokosc, sciezki(a["slug"], jezyk)[0])
    ikona = wzgledny(glebokosc, f"assets/ikony/{a['slug']}.webp")
    znacznik = (f'<span class="znacznik">{e(n["wkrotce"])}</span>' if not a["wSklepie"]
                else znaczki_platform(a, jezyk))
    return (f'<li class="apka"{wyglad.kolor(a["slug"])}><div class="gorna">{znak_wodny(a)}'
            f'<img src="{ikona}" alt="" width="52" height="52" loading="lazy">'
            f'<div><a class="nazwa" href="{cel}">{e(t["nazwa"])}</a>'
            f'<span class="co"><span lang="ja">{e(a["japonska"])}</span> {znacznik}</span></div></div>'
            f'<div class="dol"><p>{e(t["promo"])}</p>'
            f'<span class="stopka-karty"><span>{e(t["podtytul"])}</span><span aria-hidden="true">›</span></span>'
            f"</div></li>")


def karta_zapowiedzi(z, jezyk, glebokosc, z_prosba=False):
    """Karta aplikacji zapowiedzianej: paski i przerywana ramka (makieta W02).

    Nazwa jest w `<span>`, nie w linku — kafelek bez dokąd pójścia nie dostaje celu
    dotknięcia (§15). Na „Co dalej” karta niesie prośbę mailową „Chcę ją pierwszą”,
    jedyny czynny element, z tematem osi „zapowiedziane”.
    """
    n = NAPISY[jezyk]
    t = z["teksty"][jezyk]
    ikona = wzgledny(glebokosc, f"assets/ikony/{z['slug']}.webp")
    prosba = ""
    if z_prosba:
        temat = f'{TEMATY_MAILA[jezyk]["szostka"]}: {t["nazwa"].split(":")[0].strip()}'
        prosba = (f'<a class="chce" href="mailto:{ADRES_ZWROTNY}?subject='
                  f'{urllib.parse.quote(temat)}">{e(n["dalej_chce"])} ›</a>')
    return (f'<li class="apka zapowiedz"{wyglad.kolor(z["slug"])}><div class="gorna">{znak_wodny(z)}'
            f'<img src="{ikona}" alt="" width="52" height="52" loading="lazy">'
            f'<div><span class="nazwa">{e(t["nazwa"])}</span>'
            f'<span class="co"><span lang="ja">{e(z["japonska"])}</span></span></div></div>'
            f'<div class="dol"><span class="znacznik">{e(n["w_przygotowaniu"])}</span>'
            f'<p>{e(t["podtytul"])}</p>{prosba}</div></li>')


def mini_karta(a, jezyk, glebokosc):
    """Mała karta apki — „Pozostałe aplikacje”, O autorze, wyjście ze strony tematu."""
    t = a["teksty"][jezyk]
    cel = wzgledny(glebokosc, sciezki(a["slug"], jezyk)[0])
    ikona = wzgledny(glebokosc, f"assets/ikony/{a['slug']}.webp")
    return (f'<li{wyglad.kolor(a["slug"])}><img src="{ikona}" alt="" width="44" height="44" loading="lazy">'
            f'<span><a class="nazwa" href="{cel}">{e(t["nazwa"].split(":")[0].strip())}</a>'
            f'<span class="co">{e(t["podtytul"])}</span></span></li>')


def hub_tematu(temat, a, eksport, jezyk, glebokosc, z_opisem=True):
    """Karta tematu w kolorze apki, z sekcjami jako pigułkami pod `<details>`."""
    n = NAPISY[jezyk]
    cel = wzgledny(glebokosc, sciezki_tematu(temat, jezyk)[0])
    grupy = grupy_zywe(temat, eksport)
    sekcje = ""
    if grupy:
        pigulki = "".join(
            f'<li><a href="{wzgledny(glebokosc, sciezki_tematu(temat, jezyk, g)[0])}">'
            f'{e(nazwa_grupy(eksport, g, jezyk))}</a></li>' for g in grupy)
        sekcje = (f'<details><summary>{e(n["nauka_sekcje"])} ({len(grupy)})</summary>'
                  f'<ul class="pigulki">{pigulki}</ul></details>')
    opis = f'<p>{e(n["temat_%s_opis" % temat["klucz"]])}</p>' if z_opisem else ""
    return (f'<li class="hub"{wyglad.kolor(a["slug"])}><h3><a href="{cel}">'
            f'{e(n["temat_%s_tytul" % temat["klucz"]])}</a></h3>{opis}{sekcje}</li>')


def mapa_rodziny(apki, jezyk, manifest, zywe=(), zapowiedziane=()):
    n = NAPISY[jezyk]
    kanoniczny = "index.html" if jezyk == "pl" else "en/index.html"
    alternatywny = "en/index.html" if jezyk == "pl" else "index.html"
    glebokosc = 0 if jezyk == "pl" else 1

    # **Jedna sekcja, nie dwie.** Do 09.09.2026 ta strona pokazywała tę samą dziesiątkę
    # dwa razy: najpierw tabelę „problem → aplikacja" (dziesięć akapitów prozy, klikalna
    # tylko nazwa), a pod nią karty z ikonami. Na telefonie było to około dwudziestu
    # przewinięć przez to samo. Karta niesie teraz oba wkłady: ikonę, po której apkę
    # się rozpoznaje, i zdanie o problemie, po którym się ją wybiera.
    karty = [karta_apki(a, jezyk, glebokosc) for a in apki]

    # **Co dojdzie do rodziny — osobna sekcja pod dziesiątką, nie karty wmieszane w nią.**
    # Poz. 112 backlogu notuje ryzyko wprost: sześć „wkrótce" wmieszanych między dziesięć
    # gotowych czyta się jak rodzina niedokończona, a nie rosnąca. **Plakietka mówi
    # „w przygotowaniu", nie „wkrótce w App Store"** — ta druga znaczy w tej witrynie
    # „złożona, czeka na recenzję" i byłaby obietnicą terminu.
    dojdzie_html = ""
    if zapowiedziane:
        dojdzie_html = (f'<h2 id="zapowiedziane">{e(n["dojdzie_naglowek"])}</h2>'
                        f'<p class="pod-naglowkiem">{e(n["dojdzie_opis"])}</p>'
                        f'<ul class="siatka">'
                        + "".join(karta_zapowiedzi(z, jezyk, glebokosc) for z in zapowiedziane)
                        + "</ul>")

    # **Sekcje tematu stoją tutaj, a nie tylko na stronie tematu** — i to jest
    # naprawa z pomiaru 16.09.2026, nie ozdoba. Search Console zgłosił wtedy
    # 44 strony poza indeksem i były to **co do sztuki** wszystkie strony grup,
    # czyli wszystko, co leżało dwa kliknięcia od korzenia. Kontrpróba trzyma wiek
    # na stałe: strony tematów i strony grup powstały tego samego dnia, 13.09,
    # w tych samych commitach — 18 stron na głębokości 1 weszło do indeksu,
    # 44 na głębokości 2 nie weszły.
    #
    # Rozdroże ani spis treści tego nie załatwią: **same leżą na głębokości 1**,
    # więc to, co linkują, ląduje na 2. Odsyłacz musi wyjść z korzenia i innego
    # miejsca nie ma. `<details>` zamiast gołej listy, bo 62 pozycje rozbiłyby
    # mapę rodziny na czytanie, a robot czyta treść zwiniętą tak samo jak otwartą.
    # W 2.0 temat jest kartą w kolorze apki (makieta W01, „pigułki” tematów).
    nauka_html = ""
    if zywe:
        nauka_html = (f'<h2>{e(n["nauka_link"])}</h2>'
                      f'<p class="pod-naglowkiem">{e(n["nauka_mapa_opis"])}</p>'
                      f'<ul class="huby">'
                      + "".join(hub_tematu(temat, a_, eksport, jezyk, glebokosc)
                                for temat, a_, eksport in zywe)
                      + "</ul>")

    shindan = next((a for a in apki if a["slug"] == "shindan"), None)
    cel_poziomu = wzgledny(glebokosc, sciezki("shindan", jezyk)[0]) if shindan else "#aplikacje"
    # Cel → aplikacja, z linkiem (audyt WEB-07): po teście poziomu czytelnik szuka JEDNEJ
    # aplikacji na to, co go blokuje, a nie czterech nazw bez adresu.
    fundament = ", ".join(
        f'<a href="{wzgledny(glebokosc, sciezki(a["slug"], jezyk)[0])}">'
        f'{e(a["teksty"][jezyk]["nazwa"].split(":")[0].strip())}</a> – {e(n["start_cele"][a["slug"]])}'
        for slug in FUNDAMENT for a in apki if a["slug"] == slug)
    kolor_poziomu = wyglad.kolor("shindan")
    tresc = (
        '<div class="in">'
        '<section class="hero"><div>'
        f"<h1>{e(n['tytul_mapy'])}</h1>"
        f'<p class="lead">{e(n["opis_mapy"])}</p>'
        f'<p class="przyciski"><a class="btn"{kolor_poziomu} href="{cel_poziomu}">'
        f'{e(n["przycisk_poziom"])}</a>'
        f'<a class="btn drugi" href="#aplikacje">{e(n["przycisk_aplikacje"])} ↓</a></p></div>'
        + scena_startu()
        + "</section>"
        # Pasek „Od czego zacząć” z wariantu B makiety — Jakub 22.10: „jedziemy
        # z rekomendacją”. Trzy kroki bez obietnicy: kolejność jest radą, nie wymogiem.
        + f'<div class="start">{wyglad.kinako("standard", 40)}<div>'
        f'<b>{e(n["start_naglowek"])}</b><ol>'
        f'<li>{e(n["start_krok_1"])}</li>'
        f'<li>{e(n["start_krok_2"]).format(apki=fundament)}</li>'
        f'<li>{e(n["start_krok_3"])}</li></ol>'
        f'<p class="start-podstawy">{e(n["start_podstawy"])}</p></div>'
        f'<a class="btn"{kolor_poziomu} href="{cel_poziomu}">{e(n["start_przycisk"])}</a></div>'
        + f'<h2 id="aplikacje">{e(n["naglowek_wyboru"])}</h2>'
        + f'<p class="pod-naglowkiem">{e(n["wybor_opis"])}</p>'
        + '<ul class="siatka">' + "".join(karty) + "</ul>"
        + dojdzie_html
        + nauka_html
        + "</div>")

    # Pytanie, które model dostaje o rodzinę aplikacji, brzmi „którą wybrać" — i tabela
    # wyżej jest na nie odpowiedzią, tylko zapisaną znacznikami tabeli. Tu ta sama treść
    # stoi jako pytanie i odpowiedź, czyli w kształcie, który modele cytują. Odpowiedź
    # skleja się z nazw i podtytułów, więc dalej nie ma tu ani jednego nowego zdania.
    wybor = "; ".join(f'{a["teksty"][jezyk]["nazwa"]} – {a["teksty"][jezyk]["podtytul"]}'
                      for a in apki)
    faq = {"@type": "FAQPage", "mainEntity": [{
        "@type": "Question",
        "name": n["pytanie_wyboru"],
        "acceptedAnswer": {"@type": "Answer", "text": n["odpowiedz_wyboru"] + " " + wybor},
    }]}

    jsonld = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": n["tytul_mapy"],
        "description": n["opis_mapy"],
        "numberOfItems": len(apki),
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1,
             "url": f"{manifest['bazaAdresu']}/{publiczny(sciezki(a['slug'], jezyk)[0])}",
             "name": a["teksty"][jezyk]["nazwa"]}
            for i, a in enumerate(apki)],
    }
    # `WebSite` mówi wyszukiwarce, jak nazywa się witryna jako całość — bez niego
    # nazwa w wynikach bierze się ze zgadywania z tytułu i domeny. Nazwa i opis są
    # te same, co w `tytul_mapy` i `opis_mapy`, więc tekstu własnego nie przybywa.
    witryna = {"@type": "WebSite",
               "name": n["tytul_mapy"],
               "description": n["opis_mapy"],
               "url": f"{manifest['bazaAdresu']}/{publiczny(kanoniczny)}",
               "inLanguage": jezyk,
               "author": {"@type": "Person", "name": manifest["autor"]},
               "publisher": {"@type": "Person", "name": manifest["autor"]}}
    jsonld = {"@context": "https://schema.org",
              "@graph": [witryna,
                         {k: v for k, v in jsonld.items() if k != "@context"}, faq]}
    obrazek = f'{manifest["bazaAdresu"]}/assets/karty/rodzina-{jezyk}.png'
    witryna["image"] = obrazek
    return kanoniczny, strona(jezyk=jezyk, tytul=n["tytul_mapy"], opis=n["opis_mapy"],
                              kanoniczny=kanoniczny, alternatywny=alternatywny,
                              tresc=tresc, glebokosc=glebokosc, manifest=manifest,
                              jsonld=jsonld,
                              dodatkowa_glowa=(f'<meta property="og:image" content="{obrazek}">'
                                               '<meta property="og:image:width" content="1200">'
                                               '<meta property="og:image:height" content="630">'
                                               '<meta name="twitter:card" content="summary_large_image">'),
                              nawigacja=gora(jezyk, glebokosc, alternatywny, manifest, mapa=False,
                                             tu="aplikacje"),
                              stopka_html=stopka(jezyk, glebokosc, manifest))


def podstrona(a, jezyk, manifest, apki, *, kanoniczny=None, sciezka=None,
              glebokosc=None, tematy=()):
    n = NAPISY[jezyk]
    wlasny, wlasna_glebokosc = sciezki(a["slug"], jezyk)
    sciezka = sciezka or wlasny
    glebokosc = wlasna_glebokosc if glebokosc is None else glebokosc
    kanoniczny = kanoniczny or wlasny
    alternatywny = sciezki(a["slug"], "en" if jezyk == "pl" else "pl")[0]
    t = a["teksty"][jezyk]
    pary = pytania_apki(a, jezyk)
    katalog = a["dokumenty"][jezyk]
    ikona = wzgledny(glebokosc, f"assets/ikony/{a['slug']}.webp")

    if a["wSklepie"]:
        # Ikonka platformy stoi MIĘDZY przyciskiem a ceną, bo w tej kolejności pada
        # pytanie: gdzie to kupić, na czym to działa, ile kosztuje. Na stronę produktową
        # trafia się wprost z wyszukiwarki, z pominięciem mapy rodziny — a do 16.09.2026
        # nie padało tu ani razu słowo „iOS", „iPhone" ani „Android" (zmierzone: zero
        # trafień w wytworze). Jedynym sygnałem był napis na przycisku.
        sklep = (f'<p class="sklep">{przyciski_sklepow(a, n, "web-app-%s" % a["slug"])}'
                 f'{znaczki_platform(a, jezyk)}'
                 f'<span class="wymagania">{e(n["wymagania_ios"].format(**a["wymagania"]))}</span>'
                 f'<span class="znacznik">{e(n["darmowa"])}</span></p>')
    else:
        sklep = (f'<p class="sklep"><span class="znacznik">{e(n["wkrotce"])}</span></p>'
                 f'<p class="podtytul">{e(n["wkrotce_opis"])}</p>')

    dokumenty = "".join(
        f'<li><a href="{wzgledny(glebokosc, katalog)}/{plik}">{e(n[klucz])}</a></li>'
        for plik, klucz in (("privacy.html", "polityka"), ("terms.html", "warunki"),
                            ("support.html", "wsparcie")))

    rodzenstwo = "".join(mini_karta(inna, jezyk, glebokosc)
                         for inna in apki if inna["slug"] != a["slug"])

    # Wyjście na stronę tematyczną tej aplikacji — tylko wtedy, gdy taka strona
    # istnieje. Stoi obok opisu, a nie wyłącznie w stopce, bo czytelnik podstrony
    # jest dokładnie tym, kto chce przeczytać o samym materiale.
    nauka_html = ""
    if tematy:
        nauka_html = (f"<h2>{e(n['nauka_link'])}</h2><ul class=\"huby\">"
                      + "".join(hub_tematu(temat, a, eksport, jezyk, glebokosc)
                                for temat, eksport in tematy)
                      + "</ul>")

    opis, naglowki = opis_html(t["opis"])
    # Spis sekcji tylko wtedy, gdy jest co spisywać: przy trzech nagłówkach byłby
    # dłuższy niż droga, którą skraca. Próg wzięty z pomiaru — opisy rodziny mają
    # od czterech do trzynastu sekcji.
    spis_sekcji = ""
    if len(naglowki) >= 4:
        pozycje = "".join(f'<li><a href="#{adres}">{tekst}</a></li>'
                          for adres, tekst in naglowki)
        spis_sekcji = (f'<nav class="spis-sekcji" aria-label="{e(n["opis_naglowek"])}">'
                       f"<ul>{pozycje}</ul></nav>")

    # Pas w kolorze apki to szyld strony (makieta W01): ikona, nazwa, podtytuł,
    # zdanie promocyjne i blok sklepu na kolorze, a obok Kinako z jednym zdaniem.
    tresc = (
        f'<div class="pas pas-apki">{znak_wodny(a)}<div class="in"><section class="szyld-apki"><div>'
        + f'<img class="ikona" src="{ikona}" alt="" width="84" height="84">'
        + f'<h1>{e(t["nazwa"])}<span class="jp" lang="ja">{e(a["japonska"])}</span></h1>'
        + f'<p class="podtytul">{e(t["podtytul"])}</p>'
        + f'<p class="lead">{e(t["promo"])}</p>'
        + sklep
        + f'</div><div class="mowi"><p class="dymek">{e(n["kinako_apka"])}</p>'
        + f'{wyglad.kinako("standard", 110)}</div></section></div></div>'
        + '<div class="in">'
        + galerie(a, jezyk, glebokosc)
        + '<section class="opis waska">'
        + f"<h2>{e(n['opis_naglowek'])}</h2>"
        + spis_sekcji
        + opis
        + f'<p class="podtytul">{e(n["opis_stopka"].format(wersja=a["wersja"]))}</p>'
        # Powtórzone wyjście do sklepu. Opis ma 2200–4100 znaków, więc czytelnik,
        # który doszedł tu do końca, miał dotąd jedyny przycisk App Store dziesięć
        # przewinięć wyżej — i musiał po niego wrócić na samą górę.
        + sklep
        + "</section>"
        + (f'<section class="pytania waska">{faq_html(pary, jezyk)}</section>' if pary else "")
        + nauka_html
        + f"<h2>{e(n['dokumenty'])}</h2><ul class=\"dokumenty-apki\">{dokumenty}</ul>"
        + f'<h2>{e(n["rodzina"])}</h2><ul class="mini">{rodzenstwo}</ul>'
        + "</div>")

    jsonld = {
        "@context": "https://schema.org",
        "@type": "SoftwareApplication",
        "name": t["nazwa"],
        "alternateName": a["japonska"],
        "applicationCategory": "EducationalApplication",
        # Z listy sklepów, nie z literału. Przy jednym sklepie wychodzi "iOS",
        # czyli dokładnie to, co stało tu wpisane ([poz. 307]).
        "operatingSystem": ", ".join(SYSTEM[p] for p in PLATFORMY
                                     if w_sklepie(a, p)),
        "url": f"{manifest['bazaAdresu']}/{publiczny(kanoniczny)}",
        "description": metadane.pierwsze_zdanie(t["opis"]),
        "inLanguage": ["pl", "en"],
        "author": {"@type": "Person", "name": manifest["autor"]},
        "publisher": {"@type": "Person", "name": manifest["autor"]},
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "PLN"},
    }
    if a["wSklepie"]:
        adresy = [link_sklepu(a, p) for p in PLATFORMY if w_sklepie(a, p)]
        # Tablica nawet przy jednym adresie? Nie: schema.org przyjmuje oba
        # kształty, a skalar przy jednym sklepie zostawia dzisiejszy wytwór
        # nietknięty. Tablica pojawia się dopiero, gdy jest co wyliczać.
        jsonld["sameAs"] = adresy[0] if len(adresy) == 1 else adresy
        jsonld["installUrl"] = jsonld["sameAs"]

    # Kadry sklepowe w danych strukturalnych. Leżą na dysku od 09.09.2026, a nie
    # deklarowaliśmy ani jednego — to najmocniejsze z pól, których tu brakowało.
    kadry = zrzuty_apki(a["slug"], jezyk)
    if kadry:
        jsonld["screenshot"] = [
            f"{manifest['bazaAdresu']}/assets/zrzuty/{a['slug']}/{jezyk}/{plik}"
            for plik in kadry]
    # Data ostatniej zmiany metadanych — ta sama, którą niesie mapa witryny.
    # `datePublished` świadomie pominięte: daty premiery w repozytorium nie ma,
    # a zmyślona data w danych strukturalnych jest gorsza niż jej brak.
    if a.get("data"):
        jsonld["dateModified"] = a["data"]

    tytul = f'{t["nazwa"]} – {t["podtytul"]}'
    obrazek = f'{manifest["bazaAdresu"]}/assets/karty/{a["slug"]}-{jezyk}.png'

    # `image` opisuje aplikację, więc musi stać na węźle `SoftwareApplication`.
    # Przypisanie po owinięciu w `@graph` sadzało je w korzeniu, obok `@context`,
    # gdzie nie opisuje niczego — zmierzone 09.09.2026 na wygenerowanym HTML-u.
    jsonld["image"] = obrazek

    # Okruszek: `Rodzina → Aplikacja`. Google pokazuje go w wynikach zamiast adresu,
    # a wizualnym odpowiednikiem jest „← Wszystkie aplikacje" w pasku — drugiego
    # okruszka na stronie nie stawiamy, bo mówiłby dokładnie to samo.
    baza = manifest["bazaAdresu"]
    dom = f"{baza}/" if jezyk == "pl" else f"{baza}/en/"
    okruszek = {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": n["tytul_mapy"], "item": dom},
        {"@type": "ListItem", "position": 2, "name": t["nazwa"],
         "item": f"{baza}/{publiczny(kanoniczny)}"}]}
    wezly = [{k: v for k, v in jsonld.items() if k != "@context"}, okruszek]
    if pary:
        wezly.append(faq_jsonld(pary))
    jsonld = {"@context": "https://schema.org", "@graph": wezly}
    return sciezka, strona(jezyk=jezyk, tytul=tytul, opis=meta_opis(t),
                           kanoniczny=kanoniczny, alternatywny=alternatywny,
                           tresc=tresc, glebokosc=glebokosc, manifest=manifest,
                           jsonld=jsonld,
                           nawigacja=gora(jezyk, glebokosc, alternatywny, manifest),
                           stopka_html=stopka(jezyk, glebokosc, manifest, a["kontakt"]),
                           kolor=a["slug"], pas=True,
                           dodatkowa_glowa=(f'<meta property="og:image" content="{obrazek}">'
                                            '<meta property="og:image:width" content="1200">'
                                            '<meta property="og:image:height" content="630">'
                                            '<meta name="twitter:card" content="summary_large_image">'))


def galerie(a, jezyk, glebokosc):
    """Galeria na platformę — i **nagłówek tylko wtedy, gdy platform jest więcej niż jedna**.

    To jest cała odpowiedź na „wersje będą się różnić, więc i kadry będą inne".
    Przy jednej platformie wynik jest znak w znak dzisiejszy: żadnego `<h3>`, żadnej
    zmiany w dziesięciu stojących stronach. Przy dwóch czytelnik widzi, na co patrzy,
    zamiast zgadywać, czy zrzut z iPhone'a opisuje jego telefon.
    """
    maja = [p for p in PLATFORMY if zrzuty_apki(a["slug"], jezyk, p)]
    if not maja:
        return ""
    if len(maja) == 1:
        return galeria(a, jezyk, glebokosc, maja[0])
    n = NAPISY[jezyk]
    return "".join(f"<h3>{e(n[URZADZENIE[p]])}</h3>" + galeria(a, jezyk, glebokosc, p)
                   for p in maja)


def galeria(a, jezyk, glebokosc, platforma="ios"):
    """Kadry sklepowe na stronie — te same, które widać w App Store.

    Podstrona była do 09.09.2026 ścianą tekstu: opis ze sklepu i nic więcej.
    Kadry są już zrobione, przejrzane i wgrane do App Store, więc **jedyne, co
    tu przybywa, to znacznik `<img>`** — nie nowa treść.

    Pusta, gdy zrzutów nie zaimportowano: aplikacja bez galerii ma wyglądać jak
    strona bez galerii, a nie jak strona z dziurą.
    """
    pliki = zrzuty_apki(a["slug"], jezyk, platforma)
    if not pliki:
        return ""
    n = NAPISY[jezyk]
    podpisy = a["podpisy"][jezyk]
    kadry = []
    for plik in pliki:
        naglowek, podtytul = podpisy.get(Path(plik).stem,
                                         (f'{a["teksty"][jezyk]["nazwa"]} – {n["zrzut"]}', ""))
        pod = jezyk if platforma == "ios" else f"{platforma}/{jezyk}"
        sciezka = wzgledny(glebokosc, f"assets/zrzuty/{a['slug']}/{pod}/{plik}")
        podpis = f"<strong>{e(naglowek)}</strong>"
        if podtytul:
            podpis += f"<br>{e(podtytul)}"
        # `alt` jest **pusty**, bo podpis pod kadrem niesie dokładnie ten sam tekst
        # i stoi obok, widoczny. Do 09.09.2026 były to dwie kopie tego samego zdania
        # i czytnik ekranu czytał każdy kadr dwa razy.
        #
        # Kadr jest **linkiem do pełnego pliku**: na stronie ma 210 px, więc tekstu
        # na zrzucie telefonu nie da się przeczytać, a powiększenia nie było żadnego.
        # Link ma własną nazwę: z pustym `alt` czytnik ekranu podawał adres pliku WebP
        # (audyt WEB-02). Nazwa mówi, co link robi, i niesie nagłówek kadru.
        kadry.append(f'<figure><a href="{sciezka}" '
                     f'aria-label="{e(n["powieksz_zrzut"].format(podpis=naglowek))}">'
                     f'<img src="{sciezka}" alt="" width="420" height="912" loading="lazy">'
                     f"</a><figcaption>{podpis}</figcaption></figure>")
    # `tabindex` na karuzeli: bez niego pas z kadrami przewija się wyłącznie
    # myszą i gestem, a klawiaturą nie da się go ruszyć wcale.
    return (f"<h2>{e(n['naglowek_zrzutow'])}</h2>"
            f'<div class="zrzuty" tabindex="0" role="group" '
            f'aria-label="{e(n["naglowek_zrzutow"])}">{"".join(kadry)}</div>')


def spis_dokumentow(apki, jezyk, manifest):
    n = NAPISY[jezyk]
    kanoniczny = "dokumenty.html" if jezyk == "pl" else "en/documents.html"
    alternatywny = "en/documents.html" if jezyk == "pl" else "dokumenty.html"
    glebokosc = 0 if jezyk == "pl" else 1
    sekcje = []
    for a in apki:
        t = a["teksty"][jezyk]
        pozycje = []
        for plik, klucz in (("privacy.html", "polityka"), ("terms.html", "warunki"),
                            ("support.html", "wsparcie")):
            for j in JEZYKI:
                pozycje.append(f'<li><a href="{wzgledny(glebokosc, a["dokumenty"][j])}/{plik}" '
                               f'hreflang="{j}">{e(NAPISY[j][klucz])}'
                               f'<span>{j.upper()}</span></a></li>')
        ikona = wzgledny(glebokosc, f"assets/ikony/{a['slug']}.webp")
        sekcje.append(f'<section class="wiersz-dok"{wyglad.kolor(a["slug"])}>'
                      f'<img src="{ikona}" alt="" width="42" height="42" loading="lazy">'
                      f'<h2>{e(t["nazwa"])}<small lang="ja">{e(a["japonska"])}</small></h2>'
                      f'<ul class="dl">{"".join(pozycje)}</ul></section>')

    # Aplikacje spoza rodziny (`pozostale`, dziś SpoolCalc) **nie stoją w spisie** —
    # Jakub 26.10.2026: „usuń spool calc stamtąd, nie wiem co tam robi”. Ich dokumenty
    # zostają pod swoimi adresami, bo wskazuje na nie App Store Connect tamtej
    # aplikacji; znika tylko wejście z witryny rodziny japońskiej.

    tresc = ('<div class="in">'
             + f"<section class=\"glowa\"><div><h1>{e(n['spis_tytul'])}</h1>"
             + f'<p class="lead">{e(n["spis_opis"])}</p></div></section>'
             + f'<div class="spis">{"".join(sekcje)}</div>'
             + "</div>")
    return kanoniczny, strona(jezyk=jezyk, tytul=n["spis_tytul"], opis=n["spis_opis"],
                              kanoniczny=kanoniczny, alternatywny=alternatywny,
                              tresc=tresc, glebokosc=glebokosc, manifest=manifest,
                              nawigacja=gora(jezyk, glebokosc, alternatywny, manifest),
                              stopka_html=stopka(jezyk, glebokosc, manifest,
                                                 spis_dokumentow=True))


ZNACZNIK_OD = "<!-- ADRESY: sekcja poniżej jest generowana przez Tools/generuj-strony.py, nie edytować ręcznie -->"
ZNACZNIK_DO = "<!-- /ADRESY -->"


def readme(apki, manifest, poprzedni):
    """Sekcja „Adresy" w README — wyliczona, a nie przepisana.

    README tego repozytorium opisywał **siedem aplikacji przy dzisiejszych
    dziesięciu**: nie dlatego, że ktoś się pomylił, tylko dlatego, że lista
    aplikacji w prozie starzeje się przy każdym wydaniu, a nikt jej nie pilnuje.
    Lista wyliczona z manifestu starzeje się razem z manifestem.
    """
    baza = manifest["bazaAdresu"]
    wiersze = ["", "## Adresy", "",
               "| Aplikacja | Strona produktowa | Dokumenty |", "|---|---|---|"]
    for a in apki:
        strony = (f'[pl]({baza}/{publiczny(sciezki(a["slug"], "pl")[0])}) · '
                  f'[en]({baza}/{publiczny(sciezki(a["slug"], "en")[0])})')
        dokumenty = " · ".join(f'[{j}]({baza}/{a["dokumenty"][j]}/privacy.html)' for j in JEZYKI)
        stan = "" if a["wSklepie"] else " *(przed wydaniem)*"
        wiersze.append(f'| {a["teksty"]["pl"]["nazwa"]} {a["japonska"]}{stan} '
                       f"| {strony} | {dokumenty} |")
    for inna in manifest.get("pozostale", []):
        dokumenty = " · ".join(f'[{j}]({baza}/{k}/privacy.html)'
                               for j, k in inna["dokumenty"].items())
        wiersze.append(f'| {inna["nazwa"]["pl"]} | – | {dokumenty} |')
    wiersze += ["",
                f"Mapa rodziny: [pl]({baza}/) · [en]({baza}/en/). "
                f"Spis dokumentów: [pl]({baza}/dokumenty.html) · "
                f"[en]({baza}/en/documents.html).", ""]

    przed, _, reszta = poprzedni.partition(ZNACZNIK_OD)
    _, _, po = reszta.partition(ZNACZNIK_DO)
    return przed + ZNACZNIK_OD + "\n".join(wiersze) + ZNACZNIK_DO + po


# Roboty, które zbierają teksty dla modeli językowych. Wymienione z nazwy, a nie
# zostawione pod `User-agent: *`, bo **`Google-Extended` i `Applebot-Extended` nie są
# robotami indeksującymi** — to osobne tokeny zgody na użycie treści przez model.
# Ogólne `Allow: /` nie mówi o nich nic; wpis z nazwą mówi wprost.
ROBOTY_AI = ("GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-User",
             "PerplexityBot", "Google-Extended", "Applebot-Extended", "CCBot",
             "Bingbot", "Amazonbot", "meta-externalagent")


# ---------------------------------------------------------------- strony tematyczne

# Pięć tematów, po jednym na aplikację, która ma eksport przejrzanej treści.
#
# **Adres jest tym, co ktoś wpisuje w wyszukiwarkę**, a nie nazwą aplikacji:
# nikt nie szuka „Kazoekaty", szuka „jaki licznik do butelek". Slug polski
# i angielski są różne z tego samego powodu i nie muszą być swoimi tłumaczeniami.
#
# Kolejność jest kolejnością nauki, nie alfabetem: partykuły niosą zdanie,
# formy je odmieniają, liczniki wchodzą wszędzie, a mowa potoczna i keigo są
# dwoma końcami tej samej skali rejestru.
TEMATY = (
    # `powiazane` — **wyjście na stronę o tej samej rzeczy widzianej z innej
    # strony**. Wypisane z ręki, tak jak adresy, i z tego samego powodu: para
    # „partykuły" i „szkielet zdania N5" to dwie strony pełne は・が・を, a bez
    # powiedzianej hierarchii wyszukiwarka sama zgaduje, która jest tą właściwą
    # na „japanese particles". Zmierzone 13.09: wszystkie 32 strony sekcji miały
    # zero linków do innego tematu.
    {"apka": "joshi", "klucz": "partykuly",
     "sciezka": {"pl": "nauka/partykuly-japonskie", "en": "en/learn/japanese-particles"},
     "powiazane": ({"klucz": "n5", "grupa": "n5.g1.particles"},)},
    # `tylko: ""` — z eksportu Kaname na tę stronę idą wyłącznie hasła bez sekcji,
    # czyli pary kontrastowe. Punkty N5 z tego samego pliku mają sekcje i trafiają
    # na strony grup niżej.
    {"apka": "kaname", "klucz": "pary", "tylko": "",
     "sciezka": {"pl": "nauka/mylace-pary", "en": "en/learn/confusing-pairs"}},
    {"apka": "katsuyokei", "klucz": "formy",
     "sciezka": {"pl": "nauka/formy-czasownika", "en": "en/learn/verb-forms"},
     # `cta` — kontekstowy nagłówek wyjścia do sklepu zamiast „Skąd ten materiał”.
     # `skroty` — (klucz napisu, cel, kotwica): odsyłacze nazwane tak, jak pyta
     # czytelnik; cel `None` to ta sama strona (GSC 23.12: „masu/nai/tai form”).
     "cta": True,
     "skroty": (
         ("skrot_masu", None, "p-masu"),
         ("skrot_ta", None, "p-te-koncowki"),
         ("skrot_nai", None, "p-nai"),
         ("skrot_tai", {"klucz": "n5", "grupa": "n5.g6.wishes"}, "n5-wish-tai"),
         ("skrot_przyszly", {"klucz": "n5", "grupa": "n5.g3.verb-forms"}, "n5-verb-masu"),
     ),
     "powiazane": ({"klucz": "n5", "grupa": "n5.g3.verb-forms"},)},
    {"apka": "kazoekata", "klucz": "liczniki", "cta": True,
     "sciezka": {"pl": "nauka/liczniki-japonskie", "en": "en/learn/japanese-counters"}},
    {"apka": "kuzushi", "klucz": "potoczny",
     "sciezka": {"pl": "nauka/mowa-potoczna", "en": "en/learn/casual-japanese"},
     "grupy": (
         {"grupa": "contraction",
          "sciezka": {"pl": "sciagniecia", "en": "contractions"}},
         {"grupa": "fusion", "sciezka": {"pl": "zlania", "en": "fusions"}},
         {"grupa": "voicing",
          "sciezka": {"pl": "udzwiecznienia", "en": "voicing"},
          "powiazane": ({"klucz": "onomatopeje", "grupa": "l2"},)},
         {"grupa": "layered", "sciezka": {"pl": "zlozone", "en": "layered"}},
         {"grupa": "omission",
          "sciezka": {"pl": "opuszczenia", "en": "omissions"}},
     )},
    # Sekcja `relation` (sytuacje) ZESZŁA 19.09.2026 z [poz. 376]: przebudowa
    # drabiny [poz. 372] przeniosła wszystkie 27 scenek na poziom piąty, czyli
    # płatny, a na stronę idzie wyłącznie materiał darmowy. W jej miejsce weszły
    # wzorce, które ta sama tura uczyniła darmowymi. Oba stare adresy nie znikają
    # — stoją dalej jako przekierowania, patrz `PRZEKIEROWANIA`.
    #
    # Kolejność kart jest kolejnością nauki: najpierw dwadzieścia słów do
    # zapamiętania (poziom 1), potem ramy, które nakłada się na dowolne słowo.
    {"apka": "keigo", "klucz": "keigo",
     "sciezka": {"pl": "nauka/keigo", "en": "en/learn/keigo"},
     "grupy": (
         {"grupa": "lexeme", "sciezka": {"pl": "slowa", "en": "words"}},
         {"grupa": "pattern", "sciezka": {"pl": "wzorce", "en": "patterns"}},
     )},
    # Sześć sekcji, nie dwie — i **oba stare adresy zostają**. Podział zapadł
    # 13.09, bo `pary-dzwieczne` i `cialo-i-samopoczucie` były najcięższymi
    # plikami witryny (86 i 60 KB przy 33 KB największej pozostałej). Oś wybiera
    # siostra w `review-content.py`, tutaj stoją tylko adresy; kubełki `l1` i `l2`
    # zachowały dawny klucz właśnie po to, żeby te dwa adresy nie zginęły —
    # poszły do Search Console 13.09.
    {"apka": "onomatope", "klucz": "onomatopeje", "cta": True,
     "sciezka": {"pl": "nauka/onomatopeje", "en": "en/learn/japanese-mimetics"},
     "grupy": (
         {"grupa": "l1.bol", "sciezka": {"pl": "bol", "en": "pain"}, "tabela": True, "cta": True},
         {"grupa": "l1.drzenie", "sciezka": {"pl": "drzenie", "en": "shivering"}},
         {"grupa": "l1.zmeczenie", "sciezka": {"pl": "zmeczenie", "en": "tiredness"},
          "tabela": True, "cta": True},
         {"grupa": "l1",
          "sciezka": {"pl": "cialo-i-samopoczucie", "en": "body-and-feeling"}},
         # Obie sekcje par pocięte 13.09 na pół w kolejności gojūon — decyzja
         # Jakuba, bo znaczeniowej osi trzeciej katalog nie unosi. **Pierwsze
         # połówki zachowują dawne adresy**, drugie dostają zakres kana w slugu,
         # żeby adres mówił, gdzie się jest, a nie „część druga".
         {"grupa": "l2", "sciezka": {"pl": "pary-dzwieczne", "en": "voicing-pairs"},
          "powiazane": ({"klucz": "potoczny", "grupa": "voicing"},)},
         {"grupa": "l2.b",
          "sciezka": {"pl": "pary-dzwieczne-ta-ho", "en": "voicing-pairs-ta-ho"},
          "powiazane": ({"klucz": "potoczny", "grupa": "voicing"},)},
         {"grupa": "l2.dzwiek",
          "sciezka": {"pl": "pary-dzwiekowe", "en": "sound-pairs"},
          "powiazane": ({"klucz": "potoczny", "grupa": "voicing"},)},
         {"grupa": "l2.dzwiek.b",
          "sciezka": {"pl": "pary-dzwiekowe-ko-to", "en": "sound-pairs-ko-to"},
          "powiazane": ({"klucz": "potoczny", "grupa": "voicing"},)},
     )},
    # Temat z `grupy` nie jest stroną, tylko **rozdrożem drugiego poziomu**:
    # pod jego adresem stoją karty grup, a treść mieszka piętro niżej. Podział
    # wzięty z katalogu (`base_n5.json` ma siedem grup), nie wymyślony tutaj —
    # ale **adresy są wypisane z ręki i to jest decyzja**: slug wyliczony
    # z tytułu grupy zmieniałby się razem z tytułem, a adres jest obietnicą.
    {"apka": "kaname", "klucz": "n5",
     "sciezka": {"pl": "nauka/gramatyka-n5", "en": "en/learn/japanese-n5-grammar"},
     "grupy": (
         {"grupa": "n5.g1.particles",
          "sciezka": {"pl": "szkielet-zdania", "en": "sentence-skeleton"},
          "powiazane": ({"klucz": "partykuly"},)},
         {"grupa": "n5.g2.time-place",
          "sciezka": {"pl": "czas-i-miejsce", "en": "time-and-place"}},
         {"grupa": "n5.g3.verb-forms",
          "sciezka": {"pl": "formy-czasownika", "en": "verb-forms"},
          "tabela": True, "cta": True,
          "powiazane": ({"klucz": "formy"},)},
         {"grupa": "n5.g4.requests",
          "sciezka": {"pl": "prosby-i-zakazy", "en": "requests-and-prohibitions"}},
         {"grupa": "n5.g5.adjectives",
          "sciezka": {"pl": "przymiotniki", "en": "adjectives"}},
         {"grupa": "n5.g6.wishes",
          "sciezka": {"pl": "checi-i-zaproszenia", "en": "wishes-and-invitations"}},
         {"grupa": "n5.g7.tone",
          "sciezka": {"pl": "powod-i-ton", "en": "reason-and-tone"}},
     )},
)

# Adresy ZDJĘTE, które mają dalej odpowiadać. Wypisane z ręki, tak jak adresy
# tematów, i z tego samego powodu: adres jest obietnicą, a te dwa stoją
# w `sitemap.xml` i w Search Console od 13.09.2026.
#
# **GitHub Pages nie umie 301** i to jest cały powód, dla którego ten mechanizm
# wygląda tak, a nie inaczej. Repertuar jest dwuelementowy: `canonical` na cudzy
# adres albo `noindex`. Bierzemy `canonical` plus odświeżenie META, bo `noindex`
# kazałby wyszukiwarce **zapomnieć** stronę, a nam zależy na czymś odwrotnym —
# żeby to, co ten adres uzbierał, przeszło na adres docelowy. Obu tych kształtów
# bramka indeksowania nie zaczepia (`indeks-witryny.py`, `spr_mapa_vs_linki`),
# więc wpisu w `Tools/indeks-wyjatki.json` dopisywać **nie wolno**: `spr_wyjatki`
# zgłosiłby go jako powód, który do niczego nie pasuje.
PRZEKIEROWANIA = (
    {"z": {"pl": "nauka/keigo/sytuacje", "en": "en/learn/keigo/situations"},
     "do": "keigo",
     "powod": "[poz. 376] — wszystkie 27 sytuacji przeszło przy [poz. 372] "
              "na poziom piąty, czyli płatny, a na stronę idzie tylko materiał darmowy"},
)

EKSPORT_SCHEMA = 1
EKSPORT_PLIK = Path("docs") / "www" / "eksport.json"

ROZDROZE = {"pl": "nauka/index.html", "en": "en/learn/index.html"}


def sciezki_tematu(temat, jezyk, grupa=None):
    """Adres tematu, a przy `grupa` — adres strony grupy pod nim."""
    czlony = [temat["sciezka"][jezyk]]
    if grupa:
        czlony.append(grupa["sciezka"][jezyk])
    sciezka = "/".join(czlony) + "/index.html"
    return sciezka, sciezka.count("/")


def jednostki_tematu(eksport, temat=None, grupa=None):
    """Hasła należące do tej strony. **Wybór jest jawny, nie domyślany.**

    Pole `grupa` w eksporcie znaczy „do jakiej sekcji katalogu należy to hasło"
    i **nie znaczy** „na jaką stronę ma iść". Joshi wpisuje tam partykułę (は, が),
    choć strona jest jedna; Kaname wpisuje grupę N5, a pary kontrastowe zostawia
    puste. Reguła „strona płaska bierze to, co grupy nie ma" wyglądała więc na
    ogólną i **wycięła stronę o partykułach z budowy** — złapane przy pierwszym
    przebiegu po zmianie, bo mapa witryny zgłosiła brakujący klucz.

    Stąd trzy przypadki, wszystkie deklarowane w `TEMATY`:

    * `grupa` podana — hasła tej grupy (strona grupy pod rozdrożem);
    * temat z `tylko` — hasła dokładnie tej sekcji (Kaname: pary, czyli `""`);
    * ani jedno, ani drugie — **wszystkie** hasła eksportu.
    """
    if grupa:
        return [j for j in eksport["jednostki"] if j.get("grupa") == grupa["grupa"]]
    if temat is not None and "tylko" in temat:
        return [j for j in eksport["jednostki"]
                if (j.get("grupa") or "") == temat["tylko"]]
    return list(eksport["jednostki"])


def nazwa_grupy(eksport, grupa, jezyk):
    """Nazwa sekcji: **z katalogu, jeśli ją ma; z `NAPISY`, jeśli nie ma**.

    Grupy N5 niosą tytuł w katalogu i są przejrzane razem z punktami, więc nazwa
    przyjeżdża w eksporcie. Rodzaje skrótu w Kuzushim to klucze techniczne
    (`contraction`, `fusion`) bez brzmienia dla czytelnika — tam nazwa jest
    tekstem własnym witryny i stoi tam, gdzie stoi cały taki tekst.
    """
    for wpis in eksport.get("grupy", ()):
        if wpis["slug"] == grupa["grupa"] and (wpis.get("nazwa") or {}).get(jezyk):
            return wpis["nazwa"][jezyk]
    # Klucz z nazwą aplikacji ma pierwszeństwo: `l1` w Onomatope znaczy co innego
    # niż `l1` gdziekolwiek indziej, a klucz ogólny podpisałby obie sekcje tak samo
    # i zrobiłby to po cichu.
    n = NAPISY[jezyk]
    return (n.get("grupa_%s_%s" % (eksport.get("apka", ""), grupa["grupa"]))
            or n.get("grupa_%s" % grupa["grupa"], grupa["grupa"]))


def opis_grupy(eksport, temat, grupa, jezyk, nazwa_g, sufiks):
    """Opis sekcji do głowy strony: **własny, jeśli ktoś go napisał**.

    Domyślnie każda sekcja dostaje ten sam ogon („Znaczenie, wyjaśnienie i zdania
    przykładowe z tłumaczeniem"), co przy dwudziestu sekcjach w dwóch językach
    daje czterdzieści stron z jednym opisem — a opis jest tym, co wyszukiwarka
    pokazuje pod tytułem. Klucz jest **opcjonalny z rozmysłu**: zdania pisze się
    po jednym, a nie hurtem, więc brak klucza nie może wstrzymywać przeliczenia.
    Które sekcje jeszcze stoją na ogonie, wypisuje bramka 19.
    """
    n = NAPISY[jezyk]
    # Ten sam odwrót co w `nazwa_grupy`: klucz z nazwą aplikacji ma pierwszeństwo,
    # bo `l2` w Onomatope znaczy co innego niż `l2` gdziekolwiek indziej; klucz ogólny
    # wystarcza tam, gdzie nazwa grupy jest sama w sobie jednoznaczna (`contraction`,
    # `relation`, `n5.g1.particles`). Brak tego odwrotu kosztował czternaście sekcji,
    # które **miały napisane opisy i dalej stały na wspólnym ogonie** — bramka 19
    # świeciła na nie, choć tekst istniał.
    wlasny = (n.get("grupa_%s_%s_opis" % (eksport.get("apka", ""), grupa["grupa"]))
              or n.get("grupa_%s_opis" % grupa["grupa"]))
    if wlasny:
        return wlasny
    return n["nauka_opis_grupy"].format(grupa=nazwa_g, sufiks=sufiks)


def grupy_zywe(temat, eksport):
    """Grupy tematu, które mają czym stanąć — w kolejności z `TEMATY`."""
    return [g for g in temat.get("grupy", ())
            if jednostki_tematu(eksport, temat, g)]


def wczytaj_eksporty(apki):
    """Eksporty przejrzanej treści z repozytoriów aplikacji — slug → zawartość.

    **Witryna nie liczy odcisków i nie umie ich policzyć.** Odcisk powstaje
    z jednostki złożonej z bazy i nakładki, a narzędzia przeglądu ośmiu sióstr
    to osiem różnych programów o różnym kształcie jednostki. Czytnik odtwarzający
    tutaj ich sposób hashowania rozjechałby się przy pierwszej zmianie u siostry
    i zrobił to **cicho**: strona nie zniknęłaby, tylko przestała odpadać przy
    rozjeździe, czyli bramka zamieniłaby się w ozdobę.

    Dlatego każda siostra ma u siebie `review-content.py --eksport-www`, który
    wypuszcza wyłącznie jednostki darmowe, zielone we wszystkich soczewkach
    i z aktualnym odciskiem. Tu czyta się gotowy plik i sprawdza jego kształt.

    Brak pliku **nie jest błędem**: aplikacja, która eksportu jeszcze nie ma,
    po prostu nie dostaje strony tematycznej. Bramka 12 to nazywa.
    """
    eksporty = {}
    for a in apki:
        plik = a["repoSciezka"] / EKSPORT_PLIK
        if not plik.is_file():
            continue
        eksporty[a["slug"]] = json.loads(plik.read_text(encoding="utf-8"))
    return eksporty


def tematy_zywe(apki, eksporty):
    """Tematy, które mają czym stanąć: (temat, aplikacja, eksport)."""
    po_slugu = {a["slug"]: a for a in apki}
    zywe = []
    for temat in TEMATY:
        eksport = eksporty.get(temat["apka"])
        apka = po_slugu.get(temat["apka"])
        if not eksport or not apka:
            continue
        if temat.get("grupy"):
            if not grupy_zywe(temat, eksport):
                continue
        elif not jednostki_tematu(eksport, temat):
            continue
        zywe.append((temat, apka, eksport))
    return zywe


# Notacja czytań rodziny: `見[み]る`. Podstawą jest **ciąg znaków chińskich tuż
# przed nawiasem** — 家族[かぞく] daje 家族, a お名前[なまえ] zostawia お poza
# rubinem, bo お kanji nie jest. Znak 々 (powtórzenie) wchodzi do podstawy.
CZYTANIE = re.compile(r"([一-鿿々]+)\[([^\]]+)\]")


WYROZNIENIE = re.compile(r"\*\*([^*]+)\*\*")


def tekst_prosty(tekst: str) -> str:
    """Notacja katalogu → czysty tekst, dla pól, które nie unoszą znaczników.

    `ruby_html` jest dla HTML-a; to jest dla JSON-LD, `<meta>` i wszystkiego,
    co trafia do wyszukiwarki jako **goły tekst**. Dopisane 19.09.2026, bo
    schema.org dostawał notację zamiast treści: `行[い]きます` i `**tak**`.

    **Czytania zostają — zmieniają tylko zapis na taki, jakiego używa się poza
    tym repozytorium.** Rozstrzygnięcie Jakuba: *„furigana to furigana i powinna
    byc normalnie"*. W polu bez znaczników normalnym zapisem są **nawiasy**
    (`行（い）きます`), pełnej szerokości, bo tekst wokół jest japoński. Zdjęcie
    czytań byłoby tu stratą treści, nie sprzątaniem: przy pytaniu „jak się to
    czyta" czytanie JEST odpowiedzią, a to pole jako jedyne czyta model językowy.

    Wyróżnienia schodzą bez śladu — w gołym tekście nie znaczą nic.
    """
    return CZYTANIE.sub("\\1（\\2）", WYROZNIENIE.sub(r"\1", tekst))


def ruby_html(tekst: str) -> str:
    """Notacja katalogu → HTML: czytania na `<ruby>`, wyróżnienia na `<strong>`.

    Escape idzie **przed** podmianą, nie po: inaczej znaczniki, które ta funkcja
    dokłada, same zostałyby zescape'owane. Ani nawiasy kwadratowe, ani gwiazdki
    nie są dla HTML-a znakami szczególnymi, więc kolejność jest bezpieczna.

    **Wyróżnienia dopisane 19.09.2026, na wytworze, nie z zamiaru.** Katalogi
    sióstr niosą w prozie `**tak**`, a aplikacja to renderuje — `JapaneseProse`
    ma `run.isBold` i składa te fragmenty półgrubą. Witryna drukowała gwiazdki
    dosłownie: *„nie mówi nic o tym, ..kto wykonuje czynność.."* — z gwiazdkami
    zamiast półgrubej.

    **Zasięg zmierzony na `<main>` opublikowanych stron: 33 miejsca na pięciu,
    wszystkie Keigo** — bo tylko jego katalog używa dziś wyróżnień. Dwie z tych
    stron powstały w tej samej turze ([poz. 376]), dwie stały tak wcześniej.
    Reszta rodziny nie drgnie: bez gwiazdek ta podmiana jest tożsamością.

    Zagnieżdżeń nie obsługujemy i nie ma po co — `[^*]+` odmawia wtedy dopasowania,
    więc tekst zostaje dosłowny, czyli tak jak dziś. Lepsze to niż `<strong>`
    wstawiony w połowie wyrażenia, którego nikt nie zamierzał wyróżniać.
    """
    return WYROZNIENIE.sub(r"<strong>\1</strong>",
                           CZYTANIE.sub(r"<ruby>\1<rt>\2</rt></ruby>", e(tekst)))


def przyklad_jp(p):
    """Zdanie przykładowe z odczytem nad wyrażeniem liczbowym, gdy eksport go niesie.

    Kazoekata podaje „3本" i „さんぼん" osobno, bo notacja `漢字[かな]` wiąże się
    tylko z ciągiem kanji — cyfry by z niej wypadły. Rubin kładzie się więc tutaj,
    nad pierwszym wystąpieniem wyrażenia, po eskejpowaniu reszty zdania.
    """
    html = ruby_html(p["jp"])
    if p.get("wyrazenie") and p.get("odczyt") and e(p["wyrazenie"]) in html:
        html = html.replace(e(p["wyrazenie"]),
                            f'<ruby>{e(p["wyrazenie"])}<rt>{e(p["odczyt"])}</rt></ruby>', 1)
    return html


def haslo_html(jednostka, jezyk, n, zajete, powtorzone=frozenset(), poziom=2):
    """Jedno hasło strony tematycznej. Zwraca `(kotwica, etykieta, html)`.

    Kotwica bierze się z **identyfikatora jednostki**, nie z nagłówka: nagłówki
    są po japońsku, a `kotwica()` sprowadza tekst do liter łacińskich i z 本
    zrobiłaby „sekcja", z 冊 „sekcja-2" i tak dalej. Identyfikatory katalogów są
    ASCII i mówią, co to jest (`c.hon`, `p.teiru.teru`, `l2.lex.ossharu`).
    """
    termin = jednostka.get("termin") or ""
    nazwa = jednostka["nazwa"][jezyk]
    kot = kotwica(jednostka["id"], zajete)

    # **Nagłówek zawsze w jednym kształcie: termin, czytanie, nazwa w jednej
    # linii** — rozstrzygnięcie Jakuba z 13.09, wzorem strony o partykułach.
    #
    # Pierwsza wersja miała dwa kształty: sam znak, a nazwa pod nim w osobnym
    # podpisie, i tylko przy terminie powtórzonym nazwa wchodziła do nagłówka.
    # Powód tamtego wyjątku był realny (が niesie pięć ról, więc pięć sekcji
    # miało identyczny nagłówek i spis „は が が が が を に に に に に で で へ",
    # po którym nie da się nawigować) — ale lekarstwo rozjeżdżało wygląd między
    # stronami. Jeden kształt załatwia oba: nazwa stoi w nagłówku zawsze, więc
    # żaden nagłówek nie powtarza sąsiada, a spis czyta się tak samo wszędzie.
    #
    # Czytanie tylko wtedy, gdy mówi coś ponad sam termin: licznik つ ma czytanie
    # „つ" i plakietka powtarzałaby to, co stoi tuż obok.
    czytanie = jednostka.get("czytanie")
    czlony = []
    if termin:
        czlony.append(f'<span lang="ja">{ruby_html(termin)}</span>')
        if czytanie and czytanie != termin:
            czlony.append(f'<span class="znacznik" lang="ja">{e(czytanie)}</span>')
    if nazwa:
        # `ruby_html`, nie `e` — bo spis tuż niżej renderuje tę samą etykietę
        # przez `ruby_html(etykieta)`, więc nagłówek eskejpujący ją na płasko
        # pokazywał notację zamiast czytania. Wyszło 19.09.2026 przy wzorcach
        # Keigo: `お茶[ちゃ]` stało w `<h2>` z nawiasami, a w spisie nad nim
        # poprawnie. Zasięg zmierzony na wytworze: **dwa nagłówki na całej
        # witrynie** — dotąd żadna `nazwa` nie niosła czytań, bo tytuły sytuacji
        # i glosy leksemów są prozą. Bez notacji `ruby_html` zwraca to samo,
        # co `e`, więc pozostałe 88 stron nie drgnie.
        czlony.append(("· " if termin else "") + ruby_html(nazwa))
    naglowek = " ".join(czlony)
    etykieta = " · ".join(c for c in (termin, nazwa) if c)

    czesci = [f'<h{poziom} id="{kot}">{naglowek}</h{poziom}>']

    if jednostka["glosa"][jezyk]:
        czesci.append(f'<p class="lead">{ruby_html(jednostka["glosa"][jezyk])}</p>')

    # Linia odmiany z silnika siostry: „書く → 書けば". Konkretny japoński wynik przy
    # każdej formie — sama nazwa formy i opis nie mówią, jak ona wygląda [poz. 691].
    if jednostka.get("odmiana"):
        pary = " · ".join(f'{ruby_html(o["z"])} <span class="strz">→</span> {ruby_html(o["na"])}'
                          for o in jednostka["odmiana"])
        czesci.append(f'<p class="odmiana" lang="ja">{pary}</p>')

    for akapit in jednostka["wyjasnienie"][jezyk].split("\n\n"):
        if akapit.strip():
            czesci.append(f"<p>{ruby_html(akapit.strip())}</p>")

    # Budowa formy — po jednej regule na klasę odmiany. Etykieta klasy stoi nad
    # regułą tą samą szarą linią co sytuacja nad zdaniem: reguła „Odpada る,
    # dochodzi końcówka grzecznościowa" bez niej nie mówi, czego dotyczy.
    if jednostka.get("reguly"):
        czesci.append(f'<p class="podtytul">{e(n["nauka_budowa"])}</p>')
        wiersze_r = []
        for regula in jednostka["reguly"]:
            etykieta_k = n.get("klasa_%s" % regula["klasa"], regula["klasa"])
            wiersze_r.append(
                f'<li><span class="tlum">{e(etykieta_k)}</span>'
                f'{ruby_html(regula["tekst"][jezyk])}</li>')
        czesci.append(f'<ul class="przyklady">{"".join(wiersze_r)}</ul>')

    if jednostka["przyklady"]:
        czesci.append(f'<p class="podtytul">{e(n["nauka_przyklady"])}</p>')
        wiersze = []
        for p in jednostka["przyklady"]:
            wiersz = ""
            # Sytuacja **nad** zdaniem, nie pod: u Kaname zdanie kontrastowe bez niej
            # nie ma czego rozstrzygać — „あまり czy ぜんぜん" zależy od tego, ile się
            # naprawdę rozumie. Kolejność na ekranie jest kolejnością czytania.
            if (p.get("kontekst") or {}).get(jezyk):
                wiersz += f'<span class="tlum">{e(p["kontekst"][jezyk])}</span>'
            # Pełna forma przed skrótem — tylko Kuzushi ją niesie, bo tylko tam
            # nauka polega na złożeniu jednego z drugim. Strzałkę wyjaśnia zdanie
            # wprowadzające strony, więc nie dokładamy do niej etykiety.
            if p.get("jpPelne"):
                wiersz += (f'<span class="pelna" lang="ja">{ruby_html(p["jpPelne"])}'
                           f"</span> → ")
            wiersz += f'<span lang="ja">{przyklad_jp(p)}</span>'
            # Tłumaczenie zdania. Osobne pole od `uwaga` z rozmysłu: czytelnik bierze
            # polską linijkę pod japońskim zdaniem za tłumaczenie, więc wpisanie tam
            # uzasadnienia byłoby drobnym kłamstwem na każdej pozycji.
            if p.get(jezyk):
                wiersz += f'<span class="tlum">{e(p[jezyk])}</span>'
            if (p.get("uwaga") or {}).get(jezyk):
                wiersz += f'<span class="tlum">{e(p["uwaga"][jezyk])}</span>'
            wiersze.append(f"<li>{wiersz}</li>")
        czesci.append(f'<ul class="przyklady">{"".join(wiersze)}</ul>')

    return kot, etykieta, '<section class="haslo">%s</section>' % "".join(czesci)


def akapity(tekst):
    return "".join(f"<p>{ruby_html(a.strip())}</p>" for a in tekst.split("\n\n") if a.strip())


def komorka(c, jezyk):
    """Komórka tabeli prostej: napis wspólny albo `{pl, en}`."""
    return c[jezyk] if isinstance(c, dict) else c


def odczyt_komorki(odczyt):
    """„ななにん・しちにん" → wzorcowy, a pod nim drobniej drugi — tabela nie puchnie."""
    pierwszy, *inne = odczyt.split("・")
    return e(pierwszy) + (f'<span class="podpis">{e("・".join(inne))}</span>' if inne else "")


def poradnik_html(poradnik, eksport, jezyk, n, a, temat, hasla_po_id, kotwice, karty_html=""):
    """Poradnik siostry na stronie tematu — [poz. 691]. Zwraca `(html, spis)`.

    Treść pisze i przegląda siostra (`docs/www/poradnik.json`, jednostki `www`
    w jej `review-content.py`); japoński w tabelach i odpowiedziach liczy jej
    silnik. Witryna dokłada wyłącznie układ: nagłówki z kotwicami, tabele jako
    tekst (nie obraz), ćwiczenia w `<details>` i miejsce na drugie wyjście do
    sklepu. Blok bez zielonego werdyktu nie dociera tu w ogóle — odpada w eksporcie.
    """
    czesci, spis = [], []
    przypisane = {h for s_ in poradnik.get("sekcje", []) for h in s_["hasla"]}

    def naglowek(blok_id, tekst):
        kot = kotwica("p-" + blok_id, kotwice)
        spis.append(f'<li><a href="#{kot}">{ruby_html(tekst)}</a></li>')
        return f'<h2 id="{kot}">{ruby_html(tekst)}</h2>'

    for blok in poradnik["bloki"]:
        typ = blok["typ"]
        if blok.get("naglowek"):
            czesci.append(naglowek(blok["id"], blok["naglowek"][jezyk]))
        if typ == "tekst":
            czesci.append(akapity(blok["tresc"][jezyk]))
        elif typ == "tabela" and blok.get("wiersze"):
            # Odmiana: wiersz = czasownik, kolumna = forma, komórki z silnika.
            kol = blok["kolumny"][jezyk]
            glowa = "".join(f'<th scope="col">{e(k)}</th>' for k in kol)
            wiersze = "".join(
                f'<tr><th scope="row">{e(n.get("tabela_klasa_" + w["klasa"], n.get("klasa_" + w["klasa"], w["klasa"])))}</th>'
                + "".join(f'<td lang="ja">{ruby_html(c)}</td>' for c in w["komorki"])
                + "</tr>" for w in blok["wiersze"])
            czesci.append(f'<div class="tabela"><table><thead><tr>{glowa}</tr></thead>'
                          f'<tbody>{wiersze}</tbody></table></div>')
            if blok.get("tresc"):
                czesci.append(akapity(blok["tresc"][jezyk]))
        elif typ == "tabela" and blok.get("liczniki"):
            # Liczniki: wiersz = liczba 1–10, kolumna = licznik, odczyty z silnika.
            kol = blok["kolumny"][jezyk]
            glowa = f'<th scope="col">{e(kol[0])}</th>' + "".join(
                f'<th scope="col"><span lang="ja">{e(l["kanji"])}</span>'
                f'<span class="podpis">{e(l["nazwa"][jezyk])}</span></th>'
                for l in blok["liczniki"])
            wiersze = "".join(
                f'<tr><th scope="row">{i + 1}</th>'
                + "".join(f'<td lang="ja">{odczyt_komorki(l["odczyty"][i])}</td>'
                          for l in blok["liczniki"])
                + "</tr>" for i in range(10))
            wiersze += (f'<tr><th scope="row">{e(kol[1])}</th>'
                        + "".join(f'<td lang="ja">{e(l["pytajna"])}</td>' for l in blok["liczniki"])
                        + "</tr>")
            czesci.append(f'<div class="tabela"><table><thead><tr>{glowa}</tr></thead>'
                          f'<tbody>{wiersze}</tbody></table></div>')
            if blok.get("tresc"):
                czesci.append(akapity(blok["tresc"][jezyk]))
        elif typ == "tabela_prosta":
            glowa = "".join(f'<th scope="col">{e(k)}</th>' for k in blok["kolumny"][jezyk])
            wiersze = "".join(
                "<tr>" + "".join(
                    (f'<th scope="row" lang="ja">{ruby_html(komorka(c, jezyk))}</th>' if i == 0
                     else f'<td lang="ja">{ruby_html(komorka(c, jezyk))}</td>')
                    for i, c in enumerate(w)) + "</tr>"
                for w in blok["wiersze"])
            czesci.append(f'<div class="tabela"><table><thead><tr>{glowa}</tr></thead>'
                          f'<tbody>{wiersze}</tbody></table></div>')
            if blok.get("tresc"):
                czesci.append(akapity(blok["tresc"][jezyk]))
        elif typ == "zaproszenie":
            nazwa = a["teksty"][jezyk]["nazwa"].split(":")[0].strip()
            tekst = n.get("zaproszenie_%s" % temat["klucz"], "").format(apka=nazwa)
            czesci.append(f'<aside class="zaproszenie"><p>{e(tekst)}</p>'
                          + wyjscie_do_sklepu(a, n, kampania="web-%s-srodek" % temat["klucz"])
                          + "</aside>")
        elif typ == "hasla":
            # Na rozdrożu w miejscu haseł stoją karty sekcji tematu.
            if karty_html:
                czesci.append(karty_html)
            for sekcja in poradnik.get("sekcje", []):
                czesci.append(naglowek("s-" + sekcja["id"], sekcja["naglowek"][jezyk]))
                if sekcja.get("tresc"):
                    czesci.append(akapity(sekcja["tresc"][jezyk]))
                czesci.extend(hasla_po_id[h][1] for h in sekcja["hasla"] if h in hasla_po_id)
            for hid, (etykieta, html_h, kot) in hasla_po_id.items():
                if hid not in przypisane:
                    if not poradnik.get("sekcje"):
                        spis.append(f'<li><a href="#{kot}">{ruby_html(etykieta)}</a></li>')
                    czesci.append(html_h)
        elif typ == "cwiczenia":
            if blok.get("tresc"):
                czesci.append(akapity(blok["tresc"][jezyk]))
            pytania = []
            for p_ in blok.get("pytania", []):
                forma = (f' <span class="strz">→</span> {e(p_["forma"][jezyk])}'
                         if p_.get("forma") else "")
                pytania.append(f'<details><summary><span lang="ja">{ruby_html(p_["z"])}</span>'
                               f'{forma}</summary><p lang="ja">{ruby_html(p_["odpowiedz"])}</p>'
                               f"</details>")
            czesci.append(f'<div class="cwiczenia">{"".join(pytania)}</div>')
    return "".join(czesci), spis


def tabela_grupy(moje, jezyk, n):
    """Tabela „w skrócie" na górze strony grupy: wyrażenie, znaczenie, przykład.

    Zbudowana **wyłącznie z pól eksportu, które i tak stoją na stronie** — termin,
    nazwa i pierwsze zdanie przykładowe — więc niczego nie dopowiada od siebie.
    Włącza ją flaga `tabela` przy grupie w `TEMATY` [poz. 691].
    """
    kol = n["tabela_grupy_kolumny"]
    wiersze = []
    for j in moje:
        p_ = (j.get("przyklady") or [None])[0]
        przyklad = ""
        if p_:
            przyklad = (f'<span lang="ja">{przyklad_jp(p_)}</span>'
                        + (f'<span class="podpis">{e(p_[jezyk])}</span>' if p_.get(jezyk) else ""))
        # Termin z dopiskiem („〜ています（結果の状態）”) pod `nowrap` tabeli zabierał
        # na telefonie całą szerokość i kolumna przykładu znikała za krawędzią —
        # wolno mu się złamać, ale tylko przed nawiasem.
        termin = ruby_html(j.get("termin") or "")
        lamie = ""
        if "（" in termin:
            termin = termin.replace("（", "<wbr>（")
            lamie = ' style="white-space:normal;word-break:keep-all"'
        wiersze.append(f'<tr><th scope="row" lang="ja"{lamie}>{termin}</th>'
                       f'<td class="tekst">{ruby_html(j["nazwa"][jezyk])}</td>'
                       f'<td class="tekst">{przyklad}</td></tr>')
    glowa = "".join(f'<th scope="col">{e(k)}</th>' for k in kol)
    return (f'<h2 id="w-skrocie">{e(n["tabela_grupy_tytul"])}</h2>'
            f'<div class="tabela"><table><thead><tr>{glowa}</tr></thead>'
            f'<tbody>{"".join(wiersze)}</tbody></table></div>')


def szyld_tematu(ikona, tytul, podtytul):
    """Szyld strony tematycznej: ikona apki obok tytułu, podtytuł pod spodem."""
    return (f'<div class="szyld-tematu"><img src="{ikona}" alt="" width="64" height="64">'
            f'<h1>{e(tytul)}</h1></div><p class="lead">{e(podtytul)}</p>')


def strona_tematu(temat, a, eksport, jezyk, manifest, apki, zywe=(), grupa=None):
    """Strona tematyczna: hasła z eksportu plus wyjście do aplikacji, z której są.

    Układ jest **układem strony produktowej**, celowo co do kolejności: szyld
    z ikoną, zdanie wprowadzające, spis sekcji z kotwicami, treść, wyjście do
    sklepu, stopka. Czytelnik, który przyszedł z podstrony aplikacji, ma nie
    poznać, że to inny typ strony.

    `grupa` robi z tego **stronę grupy** pod rozdrożem tematu: tytuł bierze się
    wtedy z katalogu (nazwa grupy), a nie z `NAPISY`, i dochodzi przejście do
    grupy poprzedniej i następnej — bo kolejność grup jest kolejnością nauki.
    """
    n = NAPISY[jezyk]
    inny = "en" if jezyk == "pl" else "pl"
    sciezka, glebokosc = sciezki_tematu(temat, jezyk, grupa)
    alternatywny = sciezki_tematu(temat, inny, grupa)[0]
    t = a["teksty"][jezyk]
    if grupa:
        nazwa_g = nazwa_grupy(eksport, grupa, jezyk)
        sufiks = n.get("temat_%s_sufiks" % temat["klucz"],
                       n["temat_%s_tytul" % temat["klucz"]])
        tytul = (n.get("grupa_%s_%s_tytul" % (eksport.get("apka", ""), grupa["grupa"]))
                 or n.get("grupa_%s_tytul" % grupa["grupa"])
                 or "%s – %s" % (nazwa_g, sufiks))
        opis = opis_grupy(eksport, temat, grupa, jezyk, nazwa_g, sufiks)
        # **Podtytuł na stronie mówi co innego niż `<title>` — dopóki opis jest
        # wspólnym ogonem.** Ogon powtarza nazwę sekcji, a pod nagłówkiem, który tę
        # nazwę właśnie niesie, czytało się to jak zacięcie płyty. Sekcja z własnym
        # opisem tej wady nie ma: własne zdanie mówi, o czym ta sekcja jest, więc
        # stoi i w głowie, i pod nagłówkiem — jedno zdanie zamiast dwóch do pisania.
        wlasny = (n.get("grupa_%s_%s_opis" % (eksport.get("apka", ""), grupa["grupa"]))
                  or n.get("grupa_%s_opis" % grupa["grupa"]))
        podtytul = wlasny or n["nauka_podtytul_grupy"]
    else:
        tytul = n["temat_%s_tytul" % temat["klucz"]]
        opis = n["temat_%s_opis" % temat["klucz"]]
        podtytul = opis
    ikona = wzgledny(glebokosc, f"assets/ikony/{a['slug']}.webp")

    # Które terminy powtarzają się na tej stronie — liczone przed składaniem haseł,
    # bo o kształcie nagłówka decyduje to, co stoi obok niego, a nie samo hasło.
    moje = jednostki_tematu(eksport, temat, grupa)
    liczba = {}
    for jednostka in moje:
        t_j = jednostka.get("termin") or ""
        if t_j:
            liczba[t_j] = liczba.get(t_j, 0) + 1
    powtorzone = frozenset(t_j for t_j, ile in liczba.items() if ile > 1)

    poradnik = None if grupa else eksport.get("poradnik")
    w_sekcjach = {h for s_ in (poradnik or {}).get("sekcje", []) for h in s_["hasla"]}
    zajete, spis, hasla, etykiety = set(), [], [], []
    hasla_po_id = {}
    for jednostka in moje:
        kot, etykieta, html_hasla = haslo_html(
            jednostka, jezyk, n, zajete, powtorzone,
            poziom=3 if jednostka["id"] in w_sekcjach else 2)
        spis.append(f'<li><a href="#{kot}">{ruby_html(etykieta)}</a></li>')
        etykiety.append(etykieta)
        hasla.append(html_hasla)
        hasla_po_id[jednostka["id"]] = (etykieta, html_hasla, kot)

    apka = t["nazwa"].split(":")[0].strip()
    z_cta = bool((grupa or temat).get("cta"))
    if poradnik:
        tresc_poradnika, spis = poradnik_html(poradnik, eksport, jezyk, n, a, temat,
                                              hasla_po_id, zajete)
        hasla = [tresc_poradnika]
        # Pytanie nad wstępem poradnika: odpowiada na nie przejrzany tekst siostry,
        # witryna dokłada tylko nagłówek.
        pytanie = n.get("temat_%s_pytanie" % temat["klucz"])
        if pytanie:
            spis.insert(0, f'<li><a href="#pytanie">{e(pytanie)}</a></li>')
            hasla.insert(0, f'<h2 id="pytanie">{e(pytanie)}</h2>')
    elif grupa and grupa.get("tabela"):
        wstep = [tabela_grupy(moje, jezyk, n)]
        if z_cta:
            wstep.append(
                f'<aside class="zaproszenie"><p>'
                f'{e(n["zaproszenie_%s" % temat["klucz"]].format(apka=apka))}</p>'
                + wyjscie_do_sklepu(a, n, kampania="web-%s-%s-srodek"
                                    % (temat["klucz"], grupa["grupa"]))
                + "</aside>")
        hasla = wstep + hasla

    # Skróty pod nazwami, których czytelnik szuka. Cel nieżywy pomija się po cichu,
    # jak przy `powiazane`; zerwaną kotwicę łapie bramka 2.
    skroty = []
    for klucz, cel, kotwica_celu in (() if grupa else temat.get("skroty", ())):
        adres_celu = ""
        if cel:
            wpis = next((z for z in zywe if z[0]["klucz"] == cel["klucz"]), None)
            inna_g = wpis and next((g for g in grupy_zywe(wpis[0], wpis[2])
                                    if g["grupa"] == cel["grupa"]), None)
            if not inna_g:
                continue
            adres_celu = wzgledny(glebokosc, sciezki_tematu(wpis[0], jezyk, inna_g)[0])
        skroty.append(f'<li><a href="{adres_celu}#{kotwica_celu}">{e(n[klucz])}</a></li>')
    skroty_html = (f'<nav class="spis-tematu" aria-label="{e(n["skroty_tytul"])}">'
                   f'<p class="podtytul">{e(n["skroty_tytul"])}</p>'
                   f'<ul>{"".join(skroty)}</ul></nav>') if skroty else ""

    # **Spis sekcji zawsze pionowy, jeden odnośnik pod drugim** — rozstrzygnięcie
    # Jakuba z 13.09, wzorem strony o partykułach. Pierwsza wersja przełączała
    # kształt długością etykiet: krótkie hasła (本, 〜ている) szły w wiersz, długie
    # w kolumnę. Wyglądało to na oszczędność miejsca, a dawało dwie różne
    # nawigacje na jednej witrynie i kazało czytelnikowi uczyć się ich osobno —
    # przy dwudziestu dwóch licznikach wiersz i tak zawija się w akapit, tylko
    # bez możliwości wodzenia okiem w dół.
    # **2.0 (makieta W01, zatwierdzona 22.10): pigułki w kolorze apki.** Pion z 13.09
    # stał po to, żeby witryna miała JEDNĄ nawigację po sekcjach — i ma ją dalej, bo
    # pigułki stoją teraz także na stronie apki i na rozdrożu. Spór między tamtym
    # rozstrzygnięciem a makietą idzie do Jakuba na liście domysłów.
    spis_sekcji = (f'<nav class="spis-tematu" aria-label="{e(n["nauka_spis"])}">'
                   f'<ul>{"".join(spis)}</ul></nav>')

    sklep = wyjscie_do_sklepu(
        a, n, kampania="web-%s" % (temat["klucz"] + ("-" + grupa["grupa"] if grupa else "")))

    # Wyjście do aplikacji, z której ten materiał pochodzi. Ta sama karta, co na
    # mapie rodziny — bo to jest ta sama rzecz, a druga jej postać byłaby drugim
    # językiem wizualnym na tej samej witrynie.
    karta = f'<ul class="mini">{mini_karta(a, jezyk, glebokosc)}</ul>'

    # Wyjście na pozostałe tematy. Czytelnik, który przyszedł tu po liczniki, jest
    # najbardziej prawdopodobnym czytelnikiem strony o partykułach — a bez tych
    # linków jedyną drogą dalej jest stopka. Ta sama lista co na mapie rodziny.
    # **Poprzednia i następna grupa.** Kolejność grup w katalogu jest kolejnością
    # nauki, więc czytelnik, który skończył „szkielet zdania", ma jedno kliknięcie
    # do „czasu i miejsca" — a nie drogę przez rozdroże. Na stronie płaskiej tego
    # nie ma, bo tematy nie stoją wobec siebie w żadnej kolejności.
    sasiedzi_html = ""
    if grupa:
        wszystkie = grupy_zywe(temat, eksport)
        gdzie = wszystkie.index(grupa)
        kroki = []
        if gdzie > 0:
            poprz = wszystkie[gdzie - 1]
            kroki.append(
                f'<li><a href="{wzgledny(glebokosc, sciezki_tematu(temat, jezyk, poprz)[0])}">'
                f'← {e(n["nauka_wstecz"])}: {e(nazwa_grupy(eksport, poprz, jezyk))}</a></li>')
        if gdzie + 1 < len(wszystkie):
            nast = wszystkie[gdzie + 1]
            kroki.append(
                f'<li><a href="{wzgledny(glebokosc, sciezki_tematu(temat, jezyk, nast)[0])}">'
                f'{e(n["nauka_dalej"])}: {e(nazwa_grupy(eksport, nast, jezyk))} →</a></li>')
        kroki.append(
            f'<li><a href="{wzgledny(glebokosc, sciezki_tematu(temat, jezyk)[0])}">'
            f'{e(n["temat_%s_tytul" % temat["klucz"]])}</a></li>')
        sasiedzi_html = (f'<h2>{e(n["nauka_link"])}</h2>'
                         f'<ul class="zwykla">{"".join(kroki)}</ul>')

    # **Wyjście na stronę o tej samej rzeczy, widzianej z innej strony.** Nie to
    # samo co sąsiedzi: sąsiad jest krokiem w tym samym temacie, a to jest most
    # między tematami. Powiązania są **zadeklarowane w `TEMATY`, nie domyślane** —
    # podobieństwo treści wyliczone tutaj byłoby zgadywaniem, a chodzi o zdanie,
    # które mówi czytelnikowi (i wyszukiwarce), która z dwóch stron o partykułach
    # jest tą pełną. Cel nieżywy pomija się w ciszy na stronie i głośno w bramce 18:
    # eksport siostry może zniknąć w środku jej własnej roboty i nie jest to powód,
    # żeby witryna przestała się przeliczać.
    powiazane_html = ""
    cele = (grupa or temat).get("powiazane", ())
    if cele:
        pozycje_p = []
        for cel in cele:
            wpis = next((z for z in zywe if z[0]["klucz"] == cel["klucz"]), None)
            if wpis is None:
                continue
            inny_t, _, inny_e = wpis
            inna_g = None
            if cel.get("grupa"):
                inna_g = next((g for g in grupy_zywe(inny_t, inny_e)
                               if g["grupa"] == cel["grupa"]), None)
                if inna_g is None:
                    continue
            sufiks_i = n.get("temat_%s_sufiks" % inny_t["klucz"],
                             n["temat_%s_tytul" % inny_t["klucz"]])
            if inna_g:
                napis = "%s – %s" % (nazwa_grupy(inny_e, inna_g, jezyk), sufiks_i)
                powod = n.get("powiazane_%s_%s" % (cel["klucz"], cel["grupa"]), "")
            else:
                napis = n["temat_%s_tytul" % inny_t["klucz"]]
                powod = n.get("powiazane_%s" % cel["klucz"], "")
            cel_p = wzgledny(glebokosc, sciezki_tematu(inny_t, jezyk, inna_g)[0])
            pozycje_p.append(f'<li><a href="{cel_p}">{e(napis)}</a>'
                             + (f" – {e(powod)}" if powod else "") + "</li>")
        if pozycje_p:
            powiazane_html = (f'<h2>{e(n["nauka_powiazane"])}</h2>'
                              f'<ul class="zwykla">{"".join(pozycje_p)}</ul>')

    pozostale = [] if grupa else [t for t in zywe if t[0]["klucz"] != temat["klucz"]]
    pozostale_html = ""
    if pozostale:
        pozycje_t = []
        for inny, _, _ in pozostale:
            cel_t = wzgledny(glebokosc, sciezki_tematu(inny, jezyk)[0])
            pozycje_t.append(
                f'<li><a href="{cel_t}">'
                f'{e(n["temat_%s_tytul" % inny["klucz"]])}</a> – '
                f'{e(n["temat_%s_opis" % inny["klucz"]])}</li>')
        pozostale_html = (f'<h2>{e(n["nauka_link"])}</h2>'
                          f'<ul class="zwykla">{"".join(pozycje_t)}</ul>')

    naglowek_cta = (n["cta_%s" % temat["klucz"]].format(apka=apka) if z_cta
                    else n["nauka_skad"])
    tresc = (
        '<div class="in"><div class="waska">'
        + szyld_tematu(ikona, tytul, podtytul)
        + skroty_html
        + spis_sekcji
        + "".join(hasla)
        # Wyjście do aplikacji jako jedno wezwanie z Kinako (makieta W01): nagłówek
        # „Skąd ten materiał”, zdanie o pochodzeniu i blok sklepu — ten sam tekst,
        # co dotąd, w jednej karcie w kolorze apki zamiast trzech luźnych akapitów.
        + f'<section class="cta">{wyglad.kinako("radosny", 64)}<div>'
        + f"<h2>{e(naglowek_cta)}</h2>"
        # Sama nazwa własna, bez podtytułu ze sklepu: „z darmowej części aplikacji
        # Kazoekata: Liczniki japońskie i przeszło jej przegląd" rozpada się na
        # dwukropku. Nazwa przed dwukropkiem jest tą, której aplikacja używa o sobie.
        + f'<p>{e(n["nauka_skad_opis_poradnik" if poradnik else "nauka_skad_opis"].format(apka=apka))}</p>'
        + sklep
        + "</div></section>"
        + karta
        + powiazane_html
        + sasiedzi_html
        + pozostale_html
        + "</div></div>")

    baza = manifest["bazaAdresu"]
    dom = "index.html" if jezyk == "pl" else "en/index.html"
    jsonld = {
        "@context": "https://schema.org",
        "@graph": [
            # `DefinedTermSet`, a nie `Article`. To nie jest artykuł, tylko zestaw
            # haseł wyjętych z katalogu aplikacji — typ ma mówić prawdę o treści,
            # bo dokładnie po to stoi w danych strukturalnych.
            {
                "@type": "DefinedTermSet",
                "name": tytul,
                "description": opis,
                "url": f"{manifest['bazaAdresu']}/{publiczny(sciezka)}",
                "inLanguage": jezyk,
                "hasDefinedTerm": [
                    {
                        "@type": "DefinedTerm",
                        # `tekst_prosty`, nie surowe pole: to jedzie do
                        # wyszukiwarki jako goły tekst, a notacja katalogu
                        # nie jest treścią — patrz [poz. 384].
                        "name": tekst_prosty(j.get("termin") or j["nazwa"][jezyk]),
                        "description": tekst_prosty(j["glosa"][jezyk]
                                       or j["wyjasnienie"][jezyk].split("\n\n")[0]),
                    }
                    for j in moje
                ],
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": n["tytul_mapy"],
                     "item": f"{baza}/{publiczny(dom)}"},
                    {"@type": "ListItem", "position": 2, "name": n["nauka_link"],
                     "item": f"{baza}/{publiczny(ROZDROZE[jezyk])}"},
                    *([{"@type": "ListItem", "position": 3,
                        "name": n["temat_%s_tytul" % temat["klucz"]],
                        "item": f"{baza}/{publiczny(sciezki_tematu(temat, jezyk)[0])}"}]
                      if grupa else []),
                    {"@type": "ListItem", "position": 4 if grupa else 3,
                     "name": tytul,
                     "item": f"{baza}/{publiczny(sciezka)}"},
                ],
            },
        ],
    }

    karta_og = f"assets/karty/{a['slug']}-{jezyk}.png"
    dodatkowa = (f'<meta property="og:image" content="{baza}/{karta_og}">'
                 '<meta property="og:image:width" content="1200">'
                 '<meta property="og:image:height" content="630">'
                 '<meta name="twitter:card" content="summary_large_image">')

    return sciezka, strona(
        jezyk=jezyk, tytul=tytul, opis=opis, kanoniczny=sciezka,
        alternatywny=alternatywny, tresc=tresc, glebokosc=glebokosc,
        manifest=manifest, jsonld=jsonld, dodatkowa_glowa=dodatkowa,
        nawigacja=gora(jezyk, glebokosc, alternatywny, manifest,
                       powrot=(wzgledny(glebokosc, sciezki_tematu(temat, jezyk)[0]),
                               n.get("temat_%s_sufiks" % temat["klucz"],
                                     n["temat_%s_tytul" % temat["klucz"]])) if grupa
                       else (wzgledny(glebokosc, ROZDROZE[jezyk]), n["nauka_link"])),
        stopka_html=stopka(jezyk, glebokosc, manifest, kontakt=a["kontakt"]),
        kolor=a["slug"], pas="cienki")


def rozdroze_tematu(temat, a, eksport, jezyk, manifest):
    """Rozdroże drugiego poziomu: karty grup jednego tematu.

    Istnieje, bo siedem grup N5 dołożonych wprost do `/nauka/` zrobiłoby z niego
    listę trzynastu pozycji, w której sześć tematów i siedem grup jednego tematu
    stoi obok siebie jako równe — a nie są równe. Rozdroże trzyma poziomy osobno:
    `/nauka/` mówi „o czym", a to piętro „w jakiej kolejności".
    """
    n = NAPISY[jezyk]
    inny = "en" if jezyk == "pl" else "pl"
    sciezka, glebokosc = sciezki_tematu(temat, jezyk)
    alternatywny = sciezki_tematu(temat, inny)[0]
    t = a["teksty"][jezyk]
    # Tytuł i opis „z poradnikiem” wchodzą razem z poradnikiem, nie wcześniej:
    # strona nie obiecuje tabeli, której eksport jeszcze nie niesie [poz. 691].
    z_poradnikiem = "_poradnik" if eksport.get("poradnik") else ""
    tytul = n.get("temat_%s_tytul%s" % (temat["klucz"], z_poradnikiem),
                  n["temat_%s_tytul" % temat["klucz"]])
    opis = n.get("temat_%s_opis_strony" % temat["klucz"]) or n.get(
        "temat_%s_opis%s" % (temat["klucz"], z_poradnikiem),
        n["temat_%s_opis" % temat["klucz"]])
    ikona = wzgledny(glebokosc, f"assets/ikony/{a['slug']}.webp")
    baza = manifest["bazaAdresu"]
    dom = "index.html" if jezyk == "pl" else "en/index.html"

    karty = []
    for grupa in grupy_zywe(temat, eksport):
        cel = wzgledny(glebokosc, sciezki_tematu(temat, jezyk, grupa)[0])
        nazwa = nazwa_grupy(eksport, grupa, jezyk)
        # Podpis karty to **terminy z grupy**, nie zdanie o niej: „は, が, を, に…"
        # mówi czytelnikowi więcej niż każda proza, którą moglibyśmy tu dopisać,
        # i nie jest ani jednym nowym słowem — stoi w katalogu.
        terminy = [j["termin"] for j in jednostki_tematu(eksport, temat, grupa)
                   if j.get("termin")]
        podpis = ", ".join(terminy[:8]) + ("…" if len(terminy) > 8 else "")
        karty.append(
            f'<li class="hub"><h3><a href="{cel}">{e(nazwa)}</a></h3>'
            # `ruby_html`, nie `e` — to jedyne miejsce rozdroża, gdzie stoi
            # tekst Z KATALOGU, więc jedyne, które może nieść czytania.
            # Zgłoszenie Jakuba 19.09.2026: na karcie „Słowa" stało
            # `ご覧[らん]になる` z nawiasami kwadratowymi.
            f'<p lang="ja">{ruby_html(podpis)}</p></li>')

    szyld = szyld_tematu(ikona, tytul, opis)
    karty_html = f'<ul class="huby">{"".join(karty)}</ul>'
    apka = t["nazwa"].split(":")[0].strip()
    poradnik = eksport.get("poradnik")
    if poradnik:
        # Wstęp z siostry [poz. 691]: proza, tabela i karty sekcji w miejscu
        # bloku `hasla`, a na końcu wyjście do sklepu — rozdroże bez niego było
        # jedyną stroną tematu, z której nie dało się przejść do aplikacji.
        tresc_p, spis = poradnik_html(poradnik, eksport, jezyk, n, a, temat, {}, set(),
                                      karty_html=karty_html)
        tresc = (szyld
                 + f'<nav class="spis-tematu" aria-label="{e(n["nauka_spis"])}"><ul>{"".join(spis)}</ul></nav>'
                 + tresc_p
                 + f'<section class="cta">{wyglad.kinako("radosny", 64)}<div>'
                 + f"<h2>{e(n['nauka_skad'])}</h2>"
                 + f'<p>{e(n.get("nauka_skad_opis_poradnik_%s" % temat["klucz"], n["nauka_skad_opis_poradnik"]).format(apka=apka))}</p>'
                 + wyjscie_do_sklepu(a, n, kampania="web-%s" % temat["klucz"])
                 + "</div></section>")
    else:
        z_cta = temat.get("cta")
        naglowek_cta = (n["cta_%s" % temat["klucz"]].format(apka=apka) if z_cta
                        else n["nauka_skad"])
        tresc = (szyld + karty_html
                 + f'<section class="cta">{wyglad.kinako("radosny", 64)}<div>'
                 + f"<h2>{e(naglowek_cta)}</h2>"
                 + f'<p>{e(n["nauka_skad_opis"].format(apka=apka))}</p>'
                 + (wyjscie_do_sklepu(a, n, kampania="web-%s" % temat["klucz"]) if z_cta else "")
                 + "</div></section>")
    tresc = f'<div class="in"><div class="waska">{tresc}</div></div>'

    jsonld = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "ItemList", "itemListElement": [
                {"@type": "ListItem", "position": i,
                 "name": nazwa_grupy(eksport, grupa, jezyk),
                 "url": f"{baza}/{publiczny(sciezki_tematu(temat, jezyk, grupa)[0])}"}
                for i, grupa in enumerate(grupy_zywe(temat, eksport), start=1)]},
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": n["tytul_mapy"],
                 "item": f"{baza}/{publiczny(dom)}"},
                {"@type": "ListItem", "position": 2, "name": n["nauka_link"],
                 "item": f"{baza}/{publiczny(ROZDROZE[jezyk])}"},
                {"@type": "ListItem", "position": 3, "name": tytul,
                 "item": f"{baza}/{publiczny(sciezka)}"}]},
        ],
    }
    dodatkowa = (f'<meta property="og:image" content="{baza}/assets/karty/'
                 f'{a["slug"]}-{jezyk}.png">'
                 '<meta property="og:image:width" content="1200">'
                 '<meta property="og:image:height" content="630">'
                 '<meta name="twitter:card" content="summary_large_image">')

    return sciezka, strona(
        jezyk=jezyk, tytul=tytul, opis=opis, kanoniczny=sciezka,
        alternatywny=alternatywny, tresc=tresc, glebokosc=glebokosc,
        manifest=manifest, jsonld=jsonld, dodatkowa_glowa=dodatkowa,
        nawigacja=gora(jezyk, glebokosc, alternatywny, manifest,
                       powrot=(wzgledny(glebokosc, ROZDROZE[jezyk]), n["nauka_link"])),
        stopka_html=stopka(jezyk, glebokosc, manifest, kontakt=a["kontakt"]),
        kolor=a["slug"], pas="cienki")


def glowa(tytul, lead, dymek, poza="standard"):
    """Nagłówek stron W02: tytuł i zdanie wprowadzające, obok Kinako z dymkiem."""
    return (f'<section class="glowa"><div><h1>{e(tytul)}</h1><p class="lead">{e(lead)}</p></div>'
            f'<div class="mowi"><p class="dymek">{e(dymek)}</p>{wyglad.kinako(poza, 96)}</div></section>')


def rozdroze_nauki(zywe, jezyk, manifest, apki=()):
    """Rozdroże `/nauka/`: pięć kart, po jednej na temat.

    Istnieje po to, żeby strony tematyczne nie były sierotami. Lekcja z 09.09:
    69 dokumentów prawnych stało bez jednego wyjścia na witrynę, a wchodził tam
    kupujący z App Store. Strona bez wejścia jest stroną, której nie ma.
    """
    n = NAPISY[jezyk]
    sciezka = ROZDROZE[jezyk]
    alternatywny = ROZDROZE["en" if jezyk == "pl" else "pl"]
    glebokosc = sciezka.count("/")

    # W 2.0 tematy stoją pogrupowane po apce, z której pochodzą (makieta W02):
    # pigułki skoku na górze, pod nimi apka po apce, a każdy temat z sekcjami.
    # Kolejność apek = kolejność pierwszego tematu w `zywe`, więc stała.
    po_apce = {}
    for temat, a, eksport in zywe:
        po_apce.setdefault(a["slug"], (a, []))[1].append((temat, eksport))
    skoki, grupy_html = [], []
    for slug, (a, tematy) in po_apce.items():
        t = a["teksty"][jezyk]
        krotka = t["nazwa"].split(":")[0].strip()
        ikona = wzgledny(glebokosc, f"assets/ikony/{slug}.webp")
        skoki.append(f'<li><a href="#n-{slug}"><img src="{ikona}" alt="" width="24" height="24" '
                     f'loading="lazy">{e(t["podtytul"])}</a></li>')
        grupy_html.append(
            f'<section class="grupa-apki" id="n-{slug}"{wyglad.kolor(slug)}><header>'
            f'<img src="{ikona}" alt="" width="44" height="44" loading="lazy">'
            f'<h2>{e(t["podtytul"])}<small>{e(n["nauka_z_apki"].format(apka=krotka))}</small></h2>'
            f'<a href="{wzgledny(glebokosc, sciezki(slug, jezyk)[0])}">{e(krotka)} ›</a></header>'
            f'<ul class="huby">'
            + "".join(hub_tematu(temat, a, eksport, jezyk, glebokosc) for temat, eksport in tematy)
            + "</ul></section>")
    bez_stron = [a["teksty"][jezyk]["nazwa"].split(":")[0].strip()
                 for a in apki if a["slug"] not in po_apce]
    cicho = (f'<div class="cicho">{wyglad.kinako("spiacy", 40)}'
             f'<p>{e(n["nauka_bez_stron"].format(apki=", ".join(bez_stron)))}</p></div>'
             if bez_stron else "")

    tresc = ('<div class="in">'
             + glowa(n["nauka_tytul"], n["nauka_opis"], n["kinako_nauka"], "radosny")
             + f'<ul class="skoki">{"".join(skoki)}</ul>'
             + "".join(grupy_html)
             + cicho
             + "</div>")

    baza = manifest["bazaAdresu"]
    dom = "index.html" if jezyk == "pl" else "en/index.html"
    jsonld = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "ItemList", "itemListElement": [
                {"@type": "ListItem", "position": i,
                 "name": n["temat_%s_tytul" % temat["klucz"]],
                 "url": f"{baza}/{publiczny(sciezki_tematu(temat, jezyk)[0])}"}
                for i, (temat, _, _) in enumerate(zywe, start=1)]},
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": n["tytul_mapy"],
                 "item": f"{baza}/{publiczny(dom)}"},
                {"@type": "ListItem", "position": 2, "name": n["nauka_link"],
                 "item": f"{baza}/{publiczny(sciezka)}"}]},
        ],
    }

    # Karta podglądu: znak rodziny, nie żadnej z pięciu aplikacji. Rozdroże nie jest
    # o jednej z nich, a karta z cudzą ikoną obiecywałaby przy udostępnieniu co innego,
    # niż stoi pod adresem.
    karta_og = f"{baza}/assets/karty/rodzina-{jezyk}.png"
    dodatkowa = (f'<meta property="og:image" content="{karta_og}">'
                 '<meta property="og:image:width" content="1200">'
                 '<meta property="og:image:height" content="630">'
                 '<meta name="twitter:card" content="summary_large_image">')

    return sciezka, strona(
        jezyk=jezyk, tytul=n["nauka_tytul"], opis=n["nauka_opis"],
        kanoniczny=sciezka, alternatywny=alternatywny, tresc=tresc,
        glebokosc=glebokosc, manifest=manifest, jsonld=jsonld,
        dodatkowa_glowa=dodatkowa,
        nawigacja=gora(jezyk, glebokosc, alternatywny, manifest, tu="nauka"),
        stopka_html=stopka(jezyk, glebokosc, manifest, nauka=False))


def strona_przekierowania(wpis, jezyk, manifest):
    """Zdjęty adres, który dalej odpowiada i mówi, dokąd poszła treść.

    Trzy rzeczy naraz, bo każda łapie kogo innego: `canonical` mówi wyszukiwarce,
    który adres jest dziś tym właściwym, odświeżenie META przenosi przeglądarkę,
    a widoczne zdanie z odsyłaczem ratuje kogoś, komu odświeżenie nie zadziała
    (czytnik ekranu, robot, przeglądarka z wyłączonym przenoszeniem).

    **Zdania nie ma jak pominąć i to jest celowe.** Strona bez treści, która tylko
    przerzuca dalej, wygląda w oczach wyszukiwarki jak pusta — a ta ma przekazać
    dalej to, co adres uzbierał, nie zostać skasowana.
    """
    n = NAPISY[jezyk]
    temat = next(t for t in TEMATY if t["klucz"] == wpis["do"])
    cel, _ = sciezki_tematu(temat, jezyk)
    skad = wpis["z"][jezyk] + "/index.html"
    glebokosc = skad.count("/")
    inny = "en" if jezyk == "pl" else "pl"
    baza = manifest["bazaAdresu"]
    tytul_celu = n[f"temat_{temat['klucz']}_tytul"]

    tresc = (f'<div class="in"><section class="glowa"><div><h1>{e(n["przeniesione_tytul"])}</h1>'
             f'<p class="lead">{e(n["przeniesione_opis"])}</p>'
             f'<p><a href="{"../" * glebokosc}{publiczny(cel)}">{e(tytul_celu)} →</a></p></div></section></div>')

    return skad, strona(
        jezyk=jezyk, tytul=n["przeniesione_tytul"],
        opis=n["przeniesione_opis"],
        # Kanonicznym jest CEL, nie ten adres — o to w tym całym pliku chodzi.
        kanoniczny=cel,
        alternatywny=wpis["z"][inny] + "/index.html",
        tresc=tresc, glebokosc=glebokosc, manifest=manifest,
        nawigacja=gora(jezyk, glebokosc, wpis["z"][inny] + "/index.html", manifest),
        stopka_html=stopka(jezyk, glebokosc, manifest),
        dodatkowa_glowa=f'<meta http-equiv="refresh" content="0; url={baza}/{publiczny(cel)}">')


def poza_mapa(apki):
    """Strony, które powstają, ale do mapy witryny nie należą.

    Dwa powody, oba inne. **Adres historyczny** (`kuzushi/index.html`) jest kopią
    podstrony pod starym adresem i ma w mapie stać jego wersja kanoniczna, nie obie.
    **`404.html`** ma ratować gościa, który trafił pod nieistniejący adres, a nie
    wchodzić do indeksu — dlatego niesie też `noindex`.

    Lista stoi w jednym miejscu, bo pierwsza wersja miała dwie i rozjechały się przy
    pierwszym dopisanym pliku: mapa pomijała `404.html`, a bramka pilnująca zgodności
    mapy ze stronami już nie.
    """
    return ({a["adresHistoryczny"] for a in apki if a.get("adresHistoryczny")}
            | {"404.html"}
            | {w["z"][j] + "/index.html" for w in PRZEKIEROWANIA for j in JEZYKI})


def robots(manifest):
    wiersze = ["# Roboty wyszukiwarek i modeli językowych są tu mile widziane.",
               "",
               "User-agent: *",
               "Allow: /",
               "",
               "# Zbieranie treści na potrzeby modeli językowych: zgoda wyrażona wprost.",
               "# Tokeny takie jak Google-Extended i Applebot-Extended nie sterują",
               "# indeksowaniem, tylko użyciem treści — i milczenie znaczy tam co innego",
               "# niż zgoda."]
    for bot in ROBOTY_AI:
        wiersze += ["", f"User-agent: {bot}", "Allow: /"]
    wiersze += ["", f"Sitemap: {manifest['bazaAdresu']}/sitemap.xml", ""]
    return "\n".join(wiersze)


def llms_txt(apki, manifest, zywe=(), zapowiedziane=()):
    """`llms.txt` — indeks strony w markdownie, pisany pod modele językowe.

    Model, który dostaje HTML, musi z niego wyłuskać treść; `llms.txt` podaje mu to
    samo bez parsowania. **Nie jest to inna treść, tylko ta sama krócej**: nazwa,
    podtytuł i tekst promocyjny każdej aplikacji, czyli dokładnie to, co stoi w mapie
    rodziny — a mapa rodziny jest tym fragmentem, który model cytuje w całości.

    Konwencja jest młoda i nikt nie zmierzył, ile daje. Kosztuje jeden plik
    wyliczany z manifestu, więc stoi tu na tej samej zasadzie co `sitemap.xml`:
    tanio i zgodnie z tym, jak te systemy szukają treści.
    """
    n = NAPISY["pl"]
    baza = manifest["bazaAdresu"]
    wiersze = [f"# {n['tytul_mapy']}", "",
               f"> {n['opis_mapy']}", "",
               "Autor i sprzedawca: " + manifest["autor"] + ". Aplikacje na iPhone'a, po polsku "
               "i po angielsku. Każdy opis niżej to tekst karty aplikacji w App Store "
               "dla wersji wydanej.", "",
               # [poz. 779], [819] — Aseity jako firma współprowadzona przez autora, nie wydawca.
               f"Autor współprowadzi firmę {manifest['wydawca']['nazwa']} ({manifest['wydawca']['url']['pl']}).", "",
               "## Aplikacje", ""]
    for a in apki:
        t = a["teksty"]["pl"]
        stan = "" if a["wSklepie"] else f" ({NAPISY['pl']['przed_premiera']})"
        wiersze.append(f"- [{t['nazwa']}]({baza}/apps/{a['slug']}/){stan}: "
                       f"{t['podtytul']}. {t['promo']}")
    wiersze += ["", "## Wersja angielska", ""]
    for a in apki:
        t = a["teksty"]["en"]
        # Sekcja angielska do 09.09.2026 gubiła ten dopisek: cztery aplikacje czekające
        # na recenzję wyglądały po angielsku na dostępne w sklepie. Bramka 6 pilnuje
        # symetrii pytań między językami, tego nie pilnowało nic.
        stan = "" if a["wSklepie"] else f" ({NAPISY['en']['przed_premiera']})"
        wiersze.append(f"- [{t['nazwa']}]({baza}/en/apps/{a['slug']}/){stan}: "
                       f"{t['podtytul']}. {t['promo']}")
    # Strony tematyczne. Dla modelu językowego są tu najcenniejszą częścią indeksu:
    # to jedyne miejsce na witrynie, które mówi o **japońskim**, a nie o aplikacjach,
    # i jedyne, które odpowiada na pytanie zadane wprost („は czy が").
    if zywe:
        wiersze += ["", "## Nauka japońskiego", ""]
        for jezyk in JEZYKI:
            n_j = NAPISY[jezyk]
            for temat, a, eksport in zywe:
                tytul = n_j["temat_%s_tytul" % temat["klucz"]]
                opis_t = n_j["temat_%s_opis" % temat["klucz"]]
                adres = publiczny(sciezki_tematu(temat, jezyk)[0])
                wiersze.append(f"- [{tytul}]({baza}/{adres}): {opis_t}")

    # Sekcja bez adresów, bo zapowiedziane nie mają dokąd prowadzić — a jednak stoi
    # tu z nazwy. Model pytany „ile jest tych aplikacji" ma wiedzieć, że rodzina rośnie
    # do szesnastu, i nie ma skąd tego wyczytać z dziesięciu kart.
    if zapowiedziane:
        wiersze += ["", "## " + NAPISY["pl"]["dojdzie_naglowek"], "",
                    NAPISY["pl"]["dojdzie_opis"], ""]
        for z in zapowiedziane:
            t = z["teksty"]["pl"]
            wiersze.append(f"- {t['nazwa']} ({z['japonska']}): {t['podtytul']} — "
                           f"{NAPISY['pl']['w_przygotowaniu'].lower()}, bez daty")

    wiersze += ["", "## Pozostałe strony", "",
                f"- [Rozdroże stron tematycznych]({baza}/nauka/)",
                f"- [Learning Japanese, English]({baza}/en/learn/)",
                f"- [Mapa rodziny: tabela problem → aplikacja]({baza}/)",
                f"- [Family map, English]({baza}/en/)",
                f"- [Dokumenty prawne wszystkich aplikacji]({baza}/dokumenty.html)",
                f"- [Legal documents, English]({baza}/en/documents.html)",
                # Kanał zwrotny [poz. 295]. Wiersz mówi wprost „bez daty", bo czytnik
                # maszynowy dostaje tu samą nazwę strony i nie widzi jej treści —
                # a nazwa „Co dalej" bez tego ogona czyta się jak zapowiedź terminu.
                f"- [Co dalej: cztery pytania, bez daty]({baza}/co-dalej/)",
                f"- [What is next, English]({baza}/en/whats-next/)", ""]
    return "\n".join(wiersze)


def strona_autora(apki, jezyk, manifest):
    """Jedyna strona witryny pisana od siebie — i jedyny wyjątek od reguły `NAPISY`.

    **Wyjątek dotyczy autora, a nie aplikacji, i tak ma zostać.** O aplikacjach ta
    witryna nadal nie mówi ani jednego własnego zdania: obietnicy o produkcie nikt
    nie sprawdził, więc obowiązuje metadana ze sklepu. Zdanie o sobie Jakub
    potwierdza sam — i to jest cała różnica.

    Po co w ogóle: `SoftwareApplication` deklarował `author` typu `Person` bez
    żadnego adresu, a w stopce stało „Jakub Dwojak" bez linku. Przy treści
    edukacyjnej wyszukiwarka pyta, kto za nią stoi, i dotąd nie miała gdzie
    sprawdzić. Stąd też `sameAs` na profil, pod którym stoi to repozytorium.
    """
    n = NAPISY[jezyk]
    kanoniczny = "o-autorze/index.html" if jezyk == "pl" else "en/about/index.html"
    alternatywny = "en/about/index.html" if jezyk == "pl" else "o-autorze/index.html"
    glebokosc = 1 if jezyk == "pl" else 2
    baza = manifest["bazaAdresu"]

    apki_lista = "".join(mini_karta(a, jezyk, glebokosc) for a in apki)
    w = manifest["wydawca"]
    # Ramka „W każdej aplikacji” powtarza zdanie z `autor_jak` w punktach — nie
    # dokłada obietnicy, której ta strona już nie składa.
    fakty = "".join(f"<li>{e(f)}</li>" for f in n["fakty"])

    tresc = ('<div class="in">'
             + glowa(n["autor_tytul"], n["autor_kim"], n["kinako_autor"])
             + '<div class="o-autorze"><div class="proza">'
             + f"<h2>{e(n['autor_naglowek_dlaczego'])}</h2>"
             + f"<p>{e(n['autor_dlaczego_1'])}</p><p>{e(n['autor_dlaczego_2'])}</p>"
             + f"<h2>{e(n['autor_naglowek_jak'])}</h2><p>{e(n['autor_jak'])}</p>"
             # [poz. 779]: kto wydaje. Jedyne miejsce witryny, które mówi o spółce
             # zdaniem, a nie samym linkiem w stopce.
             + f"<h2>{e(n['autor_naglowek_wydawca'])}</h2><p>{e(n['autor_wydawca'])}</p>"
             + f'<p><a href="{w["url"][jezyk]}">{e(w["url"][jezyk].split("//")[1].rstrip("/").split("/")[0])} →</a></p>'
             + f"<h2>{e(n['autor_naglowek_kontakt'])}</h2><p>"
             + e(n['autor_kontakt']).replace(
                 "{adres}", f'<a href="mailto:{e(manifest["kontaktOgolny"])}">{e(manifest["kontaktOgolny"])}</a>')
             + "</p>"
             + f'</div><aside class="fakty"><h2>{e(n["fakty_naglowek"])}</h2><ul>{fakty}</ul></aside></div>'
             + f"<h2>{e(n['naglowek_kart'])}</h2>"
             + f'<ul class="mini">{apki_lista}</ul>'
             + "</div>")

    osoba = {"@context": "https://schema.org", "@type": "Person",
             "name": manifest["autor"],
             "url": f"{baza}/{publiczny(kanoniczny)}",
             "sameAs": [manifest["profil"]],
             "description": n["autor_opis"],
             "worksFor": wydawca_ld(manifest, jezyk)}
    return kanoniczny, strona(jezyk=jezyk, tytul=n["autor_tytul"], opis=n["autor_opis"],
                              kanoniczny=kanoniczny, alternatywny=alternatywny,
                              tresc=tresc, glebokosc=glebokosc, manifest=manifest,
                              jsonld=osoba,
                              nawigacja=gora(jezyk, glebokosc, alternatywny, manifest, tu="autor"),
                              stopka_html=stopka(jezyk, glebokosc, manifest))


def wydawca_ld(manifest, jezyk):
    """Wydawca w danych strukturalnych — [poz. 779]. `Organization`, bo Aseity jest
    spółką; `url` prowadzi na stronę spółki w języku strony. Pełnej firmy (sp.j.)
    nie podajemy — Jakub 26.10: „wystarczy samo Aseity”."""
    w = manifest["wydawca"]
    return {"@type": "Organization", "name": w["nazwa"], "url": w["url"][jezyk]}


def strona_co_dalej(jezyk, manifest, zapowiedziane=()):
    """Kanał zwrotny — [poz. 295]. Drugi i ostatni wyjątek od reguły `NAPISY`.

    **Ta strona mówi o tym, co Jakub postanowił, a nie o tym, co dostanie produkt** —
    i to jest dokładnie ta sama furtka, którą wchodzi strona o autorze. Obietnicy
    o aplikacji nie ma tu ani jednej: jest kierunek, jest brak daty i jest prośba
    o zdanie.

    Czego tu nie ma i mieć nie może, wszystko z [poz. 295]:

    - **licznika** — witryna nie ma czym zapisać (GitHub Pages), własny backend
      wymagałby CORS-u, którego brak w `japanese-be` **jest decyzją bezpieczeństwa**,
      a usługa trzecia wciągnęłaby obcy JS i podmiot przetwarzający na stronę bez
      własnej polityki prywatności;
    - **progu liczbowego** — „tysiąc i robię" jest warunkiem wewnętrznym; wypisany
      publicznie staje się obietnicą i stoi w poprzek sąsiedniej sekcji, która
      świadomie mówi „bez dat";
    - **słowa „wkrótce"** — na tej witrynie znaczy ono „złożona, czeka na recenzję
      Apple", więc użyte tutaj rozmyłoby jedyny stan, który dziś coś znaczy.

    Kanał to `mailto:` i nic więcej. **Każda oś ma własny temat**, żeby filtr
    w skrzynce liczył bez czytania treści.
    """
    n = NAPISY[jezyk]
    kanoniczny = "co-dalej/index.html" if jezyk == "pl" else "en/whats-next/index.html"
    alternatywny = "en/whats-next/index.html" if jezyk == "pl" else "co-dalej/index.html"
    glebokosc = 1 if jezyk == "pl" else 2

    adres_zwrotny = manifest["kontaktOgolny"]

    def blok(klucz, temat):
        adres = f"mailto:{adres_zwrotny}?subject={urllib.parse.quote(temat)}"
        return (f'<section class="pytanie"><h2>{e(n[klucz + "_naglowek"])}</h2>'
                f"<p>{e(n[klucz])}</p>"
                f'<a class="idz" href="{adres}">{e(n["dalej_napisz"])} →</a></section>')

    # Zapowiedziane stoją tu drugi raz (pierwszy: mapa rodziny), bo oś „która
    # pierwsza” pyta właśnie o nie — z prośbą mailową na każdej karcie. Temat maila
    # zaczyna się od tematu osi, więc filtr w skrzynce liczy je razem z resztą.
    szostka = ""
    if zapowiedziane:
        szostka = (f'<h2 id="zapowiedziane">{e(n["dojdzie_naglowek"])}</h2>'
                   f'<p class="pod-naglowkiem">{e(n["dojdzie_opis"])} '
                   f'<a href="{wzgledny(glebokosc, "index.html" if jezyk == "pl" else "en/index.html")}#aplikacje">'
                   f'{e(n["dojdzie_obecne"])}</a></p><ul class="siatka">'
                   + "".join(karta_zapowiedzi(z, jezyk, glebokosc, z_prosba=True)
                             for z in zapowiedziane)
                   + "</ul>")

    tresc = ('<div class="in">'
             + glowa(n["dalej_tytul"], n["dalej_lead"], n["kinako_dalej"])
             + '<div class="pytania-dalej">'
             + blok("dalej_android", TEMATY_MAILA[jezyk]["android"])
             + blok("dalej_jezyki", TEMATY_MAILA[jezyk]["jezyki"])
             + blok("dalej_szostka", TEMATY_MAILA[jezyk]["szostka"])
             + blok("dalej_otwarte", TEMATY_MAILA[jezyk]["otwarte"])
             + "</div>"
             + szostka
             + f'<div class="cicho">{wyglad.kinako("spiacy", 36)}<p>{e(n["dalej_bez_licznika"])}</p></div>'
             + "</div>")

    # Głowa tej strony wypadła z wzorca, bo powstała jako KOPIA strony o autorze —
    # git widzi ją jako `C071`. Kopia wzięła układ i zgubiła dwie rzeczy, które
    # wzorzec ma; zmierzone 16.09.2026, dzień po postawieniu strony.
    #
    # `og:image`: wzorzec (`o-autorze`) go NIE ma i mimo to tutaj wchodzi — bo to
    # jedyna strona witryny pisana DO PODANIA DALEJ. Bez karty jest w każdym
    # komunikatorze szarym prostokątem, czyli traci dokładnie to, po co powstała.
    # Bierze kartę rodziny, a nie własną: mówi o całej rodzinie, nie o aplikacji.
    obrazek = f'{manifest["bazaAdresu"]}/assets/karty/rodzina-{jezyk}.png'
    # Tytuł z marką po myślniku. Frazy dokładać nie ma po co — nikt nie wpisuje
    # „co dalej" w wyszukiwarkę i ta strona nie ma tam czego szukać. Marka kosztuje
    # zero znaków uwagi i odróżnia zakładkę od dziesięciu innych „Co dalej".
    tytul = f'{n["dalej_tytul"]} — {n["tytul_mapy"]}'
    strona_ld = {"@context": "https://schema.org", "@type": "WebPage",
                 "name": n["dalej_tytul"],
                 "url": f'{manifest["bazaAdresu"]}/{publiczny(kanoniczny)}',
                 "description": n["dalej_opis"],
                 "inLanguage": "pl-PL" if jezyk == "pl" else "en-US",
                 "isPartOf": {"@type": "WebSite",
                              "name": n["tytul_mapy"],
                              "url": manifest["bazaAdresu"]},
                 "author": {"@type": "Person", "name": manifest["autor"],
                            "url": f'{manifest["bazaAdresu"]}/'
                                   f'{publiczny("o-autorze/index.html" if jezyk == "pl" else "en/about/index.html")}'}}
    return kanoniczny, strona(jezyk=jezyk, tytul=tytul, opis=n["dalej_opis"],
                              kanoniczny=kanoniczny, alternatywny=alternatywny,
                              tresc=tresc, glebokosc=glebokosc, manifest=manifest,
                              jsonld=strona_ld,
                              dodatkowa_glowa=(f'<meta property="og:image" content="{obrazek}">'
                                               '<meta property="og:image:width" content="1200">'
                                               '<meta property="og:image:height" content="630">'
                                               '<meta name="twitter:card" content="summary_large_image">'),
                              nawigacja=gora(jezyk, glebokosc, alternatywny, manifest),
                              stopka_html=stopka(jezyk, glebokosc, manifest,
                                                 co_dalej=False))


def strona_404(apki, manifest, zywe=()):
    """Strona 404 — po przenosinach domeny jest realnie potrzebna.

    W obiegu krąży dwadzieścia starych adresów z App Store Connect i nieznana liczba
    linków do plików, które przez lata zmieniały ścieżki (dokumenty dostały wersję
    w adresie, §6b). Domyślna strona GitHuba nie ma **ani jednego linku** do rodziny,
    więc każdy taki gość i każdy crawler kończy w ślepym zaułku.

    `noindex` jest tu celowo: strona ma ratować gościa, a nie wchodzić do indeksu.
    """
    n = NAPISY["pl"]
    baza = manifest["bazaAdresu"]
    pozycje = "".join(
        f'<li><a href="{baza}/apps/{a["slug"]}/">{e(a["teksty"]["pl"]["nazwa"])}</a> — '
        f'{e(a["teksty"]["pl"]["podtytul"])}</li>' for a in apki)
    # Ta strona obiecuje „poniżej wszystko, co tu jest" i obietnica ma zostać
    # prawdziwa: od 13.09.2026 witryna ma też strony tematyczne, więc pominięcie
    # ich zamieniłoby zdanie wyżej w nieprawdę.
    tematy_html = ""
    if zywe:
        pozycje_t = "".join(
            f'<li><a href="{baza}/{publiczny(sciezki_tematu(temat, "pl")[0])}">'
            f'{e(n["temat_%s_tytul" % temat["klucz"]])}</a></li>'
            for temat, _, _ in zywe)
        tematy_html = (f'<h2>{e(n["nauka_link"])}</h2>'
                       f'<ul class="zwykla">{pozycje_t}</ul>')

    tresc = ('<div class="in">'
             + glowa("Nie ma takiej strony",
                     "Adres mógł się zmienić — dokumenty prawne dostały numer wersji "
                     "w adresie, a cała witryna przeniosła się na tę domenę. Poniżej "
                     "wszystko, co tu jest.", n["kinako_404"], "smutny")
             + f'<h2>{e(n["naglowek_kart"])}</h2><ul class="zwykla">{pozycje}</ul>'
             + f'{tematy_html}'
             + f'<h2>{e(n["dokumenty"])}</h2><ul class="zwykla">'
             + f'<li><a href="{baza}/dokumenty.html">{e(n["spis_tytul"])}</a></li>'
             + f'<li><a href="{baza}/">{e(n["tytul_mapy"])}</a></li></ul></div>')
    return strona(jezyk="pl", tytul="Nie ma takiej strony",
                  opis="Adres nie istnieje. Spis wszystkich aplikacji i dokumentów rodziny.",
                  kanoniczny="404.html", alternatywny="en/index.html",
                  tresc=tresc, glebokosc=0, manifest=manifest,
                  # Do 09.09.2026 pasek na 404 miał pusty lewy `<span>`: jako
                  # jedyna strona witryny nie niosła znaku ani powrotu — czyli
                  # dokładnie tam, gdzie gość jest zgubiony, brakowało wyjścia.
                  nawigacja=gora("pl", 0, "en/index.html", manifest),
                  stopka_html=stopka("pl", 0, manifest),
                  dodatkowa_glowa='<meta name="robots" content="noindex">')


def sitemap(strony, manifest):
    wpisy = []
    for adres, data in strony:
        wpisy.append("  <url>\n"
                     f"    <loc>{manifest['bazaAdresu']}/{publiczny(adres)}</loc>\n"
                     f"    <lastmod>{data}</lastmod>\n"
                     "  </url>")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + "\n".join(wpisy) + "\n</urlset>\n")


# ---------------------------------------------------------------- ikony

def ikony(apki, zapisuj):
    """Ikona 180×180 na aplikację, przeskalowana z zasobu 1024×1024.

    Skalowanie idzie przez `sips`, a wynik nie musi być bajt w bajt ten sam przy
    każdym wywołaniu — dlatego plik powstaje **tylko wtedy, gdy zmienił się skrót
    źródła**, zapisany obok w `zrodla.json`. Bez tego `--powtarzalnie` mierzyłby
    determinizm `sips`, a nie generatora.
    """
    katalog = KORZEN / "assets" / "ikony"
    rejestr = katalog / "zrodla.json"
    stare = json.loads(rejestr.read_text(encoding="utf-8")) if rejestr.exists() else {}
    nowe, zrobione = dict(stare), []
    for a in apki:
        zrodlo = a["repoSciezka"] / a["ikona"]
        if not zrodlo.exists():
            raise SystemExit(f"{a['slug']}: brak ikony {zrodlo}")
        skrot = hashlib.sha256(zrodlo.read_bytes()).hexdigest()[:16]
        cel = katalog / f"{a['slug']}.webp"
        nowe[a["slug"]] = skrot
        if cel.exists() and stare.get(a["slug"]) == skrot:
            continue
        if not zapisuj:
            zrobione.append(a["slug"])
            continue
        katalog.mkdir(parents=True, exist_ok=True)
        do_webp(zrodlo, cel, dluzszy_bok=180)
        zrobione.append(a["slug"])
    if zapisuj and nowe != stare:
        katalog.mkdir(parents=True, exist_ok=True)
        rejestr.write_text(json.dumps(nowe, ensure_ascii=False, indent=2,
                                      sort_keys=True) + "\n", encoding="utf-8")
    return zrobione


# ---------------------------------------------------------------- pytania i odpowiedzi

# **Pytania piszemy my, odpowiedzi nigdy.** To jest cała granica tej sekcji i jedyny
# powód, dla którego wolno ją było dopisać obok reguły „treść pochodzi z metadanych".
# Modele odpowiadające na pytania cytują tekst zbudowany jako pytanie i odpowiedź.
# Do 27.10.2026 odpowiedzi WYCINAŁO się z opisu sklepowego: pytanie wskazywało sekcję po
# słowie z nagłówka, a odpowiedzią były jej dwa pierwsze akapity. Audyt witryny z 26.10
# pokazał, ile to kosztuje: zdanie traciło sens bez nagłówka („Cały N5…” bez „ZA DARMO”),
# do odpowiedzi o koszcie wpadały reklamy sióstr, PL i EN odpowiadały innym zakresem,
# a pytanie „Czego uczy Shindan?” stało nad aplikacją, która nie uczy.
#
# Teraz odpowiedzi są PISANE, per apka i per język, w `Tools/faq.json` — i stamtąd idą
# jednym rekordem do HTML i do FAQPage JSON-LD. Tematy wymagane od każdej apki stoją niżej;
# brzmienie i liczba pytań mogą się różnić (Shindan pyta o diagnozę, nie o naukę).
FAQ = KORZEN / "Tools" / "faq.json"
FAQ_TEMATY = ("cel", "dostep", "offline", "telefon", "jezyki", "urzadzenia")
FAQ_TEMATY_AI = ("ai",)


def faq_rekordy():
    return json.loads(FAQ.read_text(encoding="utf-8"))


def wymagania_systemu(repo: Path, ref: str) -> dict:
    """Minimalny iOS i rodzina urządzeń z `project.pbxproj` wydanego stanu — liczone, nie wpisane.

    Cel docelowy siedzi na poziomie projektu (blok bez identyfikatora pakietu), a rodzina
    urządzeń na poziomie celu aplikacji (blok z ikoną). Cel testów UI Kaname ma 26.5 —
    dlatego nie bierzemy minimum ze wszystkich bloków na ślepo.
    """
    pliki = [x for x in subprocess.run(["git", "-C", str(repo), "ls-tree", "-r", "--name-only", ref],
                                       capture_output=True, text=True).stdout.split()
             if x.endswith("project.pbxproj") and "Pods" not in x]
    if len(pliki) != 1:
        raise SystemExit(f"{repo.name}: na {ref} nie ma jednego project.pbxproj ({pliki})")
    tresc = subprocess.run(["git", "-C", str(repo), "show", f"{ref}:{pliki[0]}"],
                           capture_output=True, text=True).stdout
    apka, projekt, rodziny = [], [], set()
    for blok in re.findall(r"buildSettings = \{(.*?)\n\t\t\t\};", tresc, re.S):
        cele = re.findall(r"IPHONEOS_DEPLOYMENT_TARGET = ([\d.]+);", blok)
        if "ASSETCATALOG_COMPILER_APPICON_NAME" in blok:
            apka += cele
            rodziny.update(re.findall(r'TARGETED_DEVICE_FAMILY = "?([\d,]+)"?;', blok))
        elif "PRODUCT_BUNDLE_IDENTIFIER" not in blok:
            projekt += cele
    cele = apka or projekt
    if not cele or not rodziny:
        raise SystemExit(f"{repo.name}: nie odczytałem celu iOS ani rodziny urządzeń z {pliki[0]} na {ref}")
    klucz = lambda w: tuple(int(x) for x in w.split("."))
    ios = max(cele, key=klucz)
    ios = ios[:-2] if ios.endswith(".0") else ios
    return {"ios": ios, "ipad": any("2" in r.split(",") for r in rodziny)}


def data_faq(slug: str) -> str | None:
    """Dzień, w którym rekord FAQ tej apki przybrał dzisiejsze brzmienie — z historii gita.

    `lastmod` strony produktowej szedł do 27.10.2026 wyłącznie z daty tekstów sklepowych,
    więc przepisane tego dnia FAQ dwudziestu stron nie dawało wyszukiwarce żadnego sygnału.
    Liczymy PER APKA (porównanie treści rekordu, nie samego pliku), żeby zmiana FAQ jednej
    apki nie podbijała daty dziewięciu pozostałym. Rekord jeszcze niezacommitowany dostaje
    dzisiejszą datę — to jedyny przypadek, w którym wynik zależy od dnia, i znika po commicie.
    """
    import datetime
    biezacy = faq_rekordy().get(slug)
    sciezka = FAQ.relative_to(KORZEN).as_posix()
    w_head = subprocess.run(["git", "-C", str(KORZEN), "show", f"HEAD:{sciezka}"],
                            capture_output=True, text=True)
    if w_head.returncode != 0 or json.loads(w_head.stdout).get(slug) != biezacy:
        return datetime.date.today().isoformat()
    data = None
    for wiersz in subprocess.run(["git", "-C", str(KORZEN), "log", "--format=%H %cs", "--", sciezka],
                                 capture_output=True, text=True).stdout.splitlines():
        h, dzien = wiersz.split()
        tresc = subprocess.run(["git", "-C", str(KORZEN), "show", f"{h}:{sciezka}"],
                               capture_output=True, text=True).stdout
        if json.loads(tresc).get(slug) != biezacy:
            break
        data = dzien
    return data


def pytania_apki(a, jezyk):
    """Pary pytanie–odpowiedź jednej aplikacji, z jej rekordu w `Tools/faq.json`."""
    nazwa = a["teksty"][jezyk]["nazwa"].split(":")[0].split(" —")[0].strip()
    pola = {"nazwa": nazwa, "ios": a["wymagania"]["ios"]}
    return [(r["pytanie"].format(**pola), [ak.format(**pola) for ak in r["akapity"]])
            for r in a["faq"][jezyk]]


def faq_html(pary, jezyk):
    if not pary:
        return ""
    pozycje = []
    for pytanie, akapity in pary:
        odpowiedz = "".join(akapit_html(a) for a in akapity)
        pozycje.append(f"<details><summary>{e(pytanie)}</summary>{odpowiedz}</details>")
    return f"<h2>{e(NAPISY[jezyk]['naglowek_faq'])}</h2>" + "".join(pozycje)


def faq_jsonld(pary):
    return {
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": pytanie,
             "acceptedAnswer": {"@type": "Answer", "text": "\n\n".join(akapity)}}
            for pytanie, akapity in pary],
    }


# ---------------------------------------------------------------- zrzuty

ZRZUTOW_NA_STRONE = 5
KATALOGI_JEZYKA = {"pl": "pl", "en": "en-US"}


def do_webp(zrodlo: Path, cel: Path, dluzszy_bok: int):
    """Skaluje `sips`-em i zapisuje jako WebP przez `cwebp`.

    **Format, nie wymiary, był tu całym kosztem.** Kadr sklepowy ma tło z gradientem
    i zrzut telefonu — jako PNG waży 168 kB przy 912 px dłuższego boku, jako WebP
    przy tej samej wielkości **16 kB**. Trzy kadry na stronie to było pół megabajta
    obrazków na stronę tekstową; teraz jest 48 kB. Ikona: 20 kB → 4 kB.

    Wymiary zostają: strona pokazuje kadr na 210 px, więc na ekranie o podwójnej
    gęstości potrzeba 420 px szerokości, czyli 912 px wysokości przy proporcji kadru
    sklepowego. Zmniejszanie poniżej tego dałoby rozmyty obrazek na telefonie —
    a to jest urządzenie, na którym te strony się ogląda.

    **Karty `og:image` zostają PNG-iem** i to jest świadome: czytniki podglądu
    w komunikatorach obsługują WebP nierówno, a karta ma się pokazać wszędzie.
    """
    posrednie = cel.with_suffix(".posrednie.png")
    subprocess.run(["sips", "-Z", str(dluzszy_bok), str(zrodlo), "--out", str(posrednie)],
                   check=True, capture_output=True)
    subprocess.run(["cwebp", "-q", "80", "-quiet", str(posrednie), "-o", str(cel)],
                   check=True, capture_output=True)
    posrednie.unlink()


def kadry_z_manifestu(repo: Path) -> list[str] | None:
    """Identyfikatory kadrów **w kolejności z `screenshots.json`** albo `None`.

    **Źródłem listy kadrów jest manifest, nie listing katalogu** — i to jest cała
    ta funkcja. `podpisy_kadrow` tuż wyżej mówi o tym wprost („klucz to identyfikator
    kadru, a nie jego pozycja na liście"), ale galeria brała `sorted(glob("*.png"))`,
    więc **plik, którego w manifeście nie ma, i tak wchodził na stronę**.

    Zmierzone 21.09.2026 na Kifuku: tura 1.4.0 wstawiła kadr `03-grupa`
    i przenumerowała siedem następnych, a stare PNG **zostały w katalogu obok nowych**
    (17 plików przy 10 w manifeście, w obu językach). `sorted()` wybierał wtedy
    `03-karta` przed `04-karta`, czyli **sierotę zamiast kadru**, a bramka podpisów
    czerwieniła się na plik, którego manifest nie zna — i **blokowała cały generator**,
    bo błędy zatrzymują zapis.

    Pętla sprzątająca niżej ([poz. 279], Keigo 16.09.2026) usuwała sieroty **po stronie
    celu**, czyli gotowe `.webp`. Źródła nie tykała i tykać nie może: to cudze repo.
    Jedyne miejsce, w którym da się to rozstrzygnąć bez kasowania cudzych plików, jest
    tutaj — **pytamy manifest, co jest kadrem**.
    """
    plik = repo / "docs" / "app-store" / "screenshots.json"
    if not plik.exists():
        return None
    try:
        shots = json.loads(plik.read_text(encoding="utf-8")).get("shots", [])
    except (json.JSONDecodeError, OSError):
        return None
    ident = [s.get("id") for s in shots if s.get("id")]
    return ident or None


def podpisy_kadrow(repo: Path, jezyk: str, ref: str | None = None) -> dict:
    """Podpisy kadrów z `docs/app-store/screenshots.json` — po identyfikatorze kadru.

    **To jest źródło, a nie kopia.** Ten sam plik składa kadry (`screenshots.sh`),
    rysuje na nich nagłówek (`make-store-frame.swift`) i jest pilnowany bramką
    treści (`check-store-frames.swift`) — czyli tekst, który widać na obrazku
    w App Store, bierze się dokładnie stąd.

    Pierwsza wersja tej funkcji czytała sekcję `Screenshot copy` z pliku markdown
    i na tej podstawie ogłosiłem, że **siedem aplikacji nie ma podpisów**. Nieprawda:
    sekcja w markdownie jest ręczną kopią i ma ją troje z dziesięciu, a `copy`
    w `screenshots.json` mają **wszystkie dziesięć, w obu językach, co do kadru**.
    Czytanie kopii zamiast źródła dało fałszywy brak — i fałszywą zaległość.

    Klucz to identyfikator kadru (`01-dzis`), a nie jego pozycja na liście:
    kolejność kadrów w sklepie już raz się przesunęła (Joshi, „kadry 2–6 to dawne
    1–5"), a identyfikator to przetrwał.
    """
    if ref is None:
        plik = repo / "docs" / "app-store" / "screenshots.json"
        if not plik.exists():
            return {}
        tresc = plik.read_text(encoding="utf-8")
    else:
        wynik = subprocess.run(["git", "-C", str(repo), "show",
                                "%s:docs/app-store/screenshots.json" % ref],
                               capture_output=True, text=True)
        if wynik.returncode != 0:
            return {}
        tresc = wynik.stdout
    lokalizacja = {"pl": "pl", "en": "en-US"}[jezyk]
    manifest = json.loads(tresc)
    # Kadr startowy panoramy 2.0 (`screen: null`, bez `copy`) składa `make-store-frame.swift`
    # z klucza `panorama.start` — nazwa i podtytuł, które widać na obrazku, są jego podpisem.
    start = (manifest.get("panorama") or {}).get("start") or {}
    podpisy = {}
    for kadr in manifest.get("shots", []):
        tresc = (kadr.get("copy") or {}).get(lokalizacja) or {}
        naglowek = (tresc.get("headline") or "").strip()
        podtytul = (tresc.get("subtitle") or "").strip()
        if not naglowek and kadr.get("screen") is None and not kadr.get("copy") and start:
            naglowek = (start.get("title") or "").strip()
            podtytul = " ".join(((start.get("subtitle") or {}).get(lokalizacja) or "").split())
        if naglowek:
            podpisy[kadr["id"]] = (naglowek, podtytul)
    return podpisy


def zrzuty_apki(slug: str, jezyk: str, platforma: str = "ios") -> list:
    """Zrzuty już zaimportowane do repozytorium stron, po kolei.

    **iOS zostaje pod dzisiejszą ścieżką bez poziomu platformy** i to jest decyzja, nie
    niedokończenie: przeniesienie stu kilkudziesięciu plików po to, żeby ścieżka wyglądała
    symetrycznie, zmieniłoby wytwór dziesięciu stron i zamazało jedyną bramkę tej zmiany
    — że wytwór nie drgnął. Android dostaje własny poziom od razu, bo tam nie ma czego
    przenosić.
    """
    katalog = (KORZEN / "assets" / "zrzuty" / slug / jezyk if platforma == "ios"
               else KORZEN / "assets" / "zrzuty" / slug / platforma / jezyk)
    if not katalog.exists():
        return []
    return sorted(p.name for p in katalog.glob("*.webp"))


def importuj_zrzuty(apki, manifest, zapisuj):
    """Wciąga kadry sklepowe z repozytoriów aplikacji i skaluje je na stronę.

    **Osobne polecenie, nie część zwykłego przebiegu**, i to jest cała ostrożność
    tej funkcji: w większości repozytoriów `docs/app-store/screenshots/` jest
    **ignorowany przez gita** — kadry są artefaktem odtwarzanym z App Store Connect.
    Gdyby galeria powstawała z tego, co akurat leży w drzewie obok, przebieg na
    maszynie bez kadrów wyczyściłby ją po cichu. Strony rysują więc galerię z tego,
    co już zostało zaimportowane do `assets/zrzuty/`.
    """
    katalog = KORZEN / "assets" / "zrzuty"
    rejestr = katalog / "zrodla.json"
    stare = json.loads(rejestr.read_text(encoding="utf-8")) if rejestr.exists() else {}
    nowe, zrobione, brakujace, usuniete = dict(stare), [], [], []
    for a in apki:
        repo = ZRODLA / a.get("repoZrzuty", a["repo"])
        for jezyk, katalog_jezyka in KATALOGI_JEZYKA.items():
            zrodlo = repo / "docs" / "app-store" / "screenshots" / katalog_jezyka
            if not zrodlo.exists():
                brakujace.append(f"{a['slug']} {jezyk}")
                continue
            # Lista kadrów pochodzi z MANIFESTU, nie z listingu katalogu — patrz
            # `kadry_z_manifestu`. Bez manifestu wracamy do dawnego zachowania,
            # żeby repo bez `screenshots.json` nie przestało nagle generować stron.
            ident = kadry_z_manifestu(repo)
            if ident is None:
                kadry = sorted(zrodlo.glob("*.png"))[:ZRZUTOW_NA_STRONE]
            else:
                kadry = [zrodlo / f"{i}.png" for i in ident]
                kadry = [k for k in kadry if k.exists()][:ZRZUTOW_NA_STRONE]
            cel_katalog = katalog / a["slug"] / jezyk
            # Sprzątanie po ZMIANIE NUMERACJI, a nie po zmianie pliku — i to jest
            # cała ta pętla. Kadry mają w nazwie pozycję (`03-dlaczego`), więc
            # dołożenie jednego przesuwa wszystkie następne; import dokładał wtedy
            # nowe nazwy i ZOSTAWIAŁ stare obok. Galeria brała je razem (`sorted`
            # po nazwie), a bramka podpisów czerwieniła się na plik, którego
            # w źródle już nie ma — i tym samym BLOKOWAŁA CAŁY GENERATOR, bo
            # `bledy` zatrzymują zapis. Zmierzone 16.09.2026 na Keigo: trzy pliki
            # z 09.09 przeżyły dołożenie kadru `03-dlaczego` ([poz. 279]).
            oczekiwane = {kadr.stem + ".webp" for kadr in kadry}
            for zbedny in sorted(cel_katalog.glob("*.webp")) if cel_katalog.exists() else []:
                if zbedny.name in oczekiwane:
                    continue
                usuniete.append(f"{a['slug']}/{jezyk}/{zbedny.stem}")
                nowe.pop(f"{a['slug']}/{jezyk}/{zbedny.stem}", None)
                if zapisuj:
                    zbedny.unlink()
            for kadr in kadry:
                klucz = f"{a['slug']}/{jezyk}/{kadr.stem}"
                skrot = hashlib.sha256(kadr.read_bytes()).hexdigest()[:16]
                cel = cel_katalog / f"{kadr.stem}.webp"
                nowe[klucz] = skrot
                if cel.exists() and stare.get(klucz) == skrot:
                    continue
                zrobione.append(klucz)
                if not zapisuj:
                    continue
                cel_katalog.mkdir(parents=True, exist_ok=True)
                do_webp(kadr, cel, dluzszy_bok=912)
    if zapisuj and nowe != stare:
        katalog.mkdir(parents=True, exist_ok=True)
        rejestr.write_text(json.dumps(nowe, ensure_ascii=False, indent=2,
                                      sort_keys=True) + "\n", encoding="utf-8")
    return zrobione, brakujace, usuniete


# ---------------------------------------------------------------- karty do podglądu

KARTA_SVG = """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"
     width="1200" height="630" viewBox="0 0 1200 630">
  <rect width="1200" height="630" fill="#faf9f9"/>
  <rect x="0" y="0" width="1200" height="10" fill="#a34f5a"/>
  <clipPath id="rog"><rect x="90" y="175" width="280" height="280" rx="62" ry="62"/></clipPath>
  <image x="90" y="175" width="280" height="280" clip-path="url(#rog)"
         xlink:href="data:image/png;base64,{ikona}"/>
  <text x="440" y="285" font-family="Helvetica Neue, Helvetica, Arial, sans-serif"
        font-size="{stopien}" font-weight="600" fill="#1c1c1e">{nazwa}</text>
  <text x="440" y="345" font-family="Helvetica Neue, Helvetica, Arial, sans-serif"
        font-size="36" fill="#6b6b70">{podtytul}</text>
  <text x="440" y="430" font-family="Helvetica Neue, Helvetica, Arial, sans-serif"
        font-size="28" fill="#a34f5a">jd-japanese.pl</text>
</svg>
"""


#: Znak witryny od 26.10.2026: awatar Kinako (decyzja Jakuba — „logo oraz favicon”;
#: ikony aplikacji bez zmian). Do tej pory litery `jd` na tym samym tle `#a34f5a`.
ZNAK_SVG = wyglad.znak_svg("#a34f5a")

ZNAK_ROZMIARY = (48, 180)


def znak(zapisuj):
    """Znak witryny: kafelek w pasku nawigacji i ikona karty przeglądarki.

    **Czego tu wcześniej nie było w ogóle: favicony.** Google pokazuje ikonę witryny
    obok wyniku na telefonie, a karta przeglądarki stała pusta. Nie jest to nowa
    tożsamość wizualna — litery `jd` i barwa `#a34f5a` stoją już na kartach `og:image`
    razem z napisem `jd-japanese.pl`, a zaokrąglony kwadrat powtarza kształt ikon
    aplikacji na stronie. Znak zbiera to, co już jest, w jedno miejsce.

    Dwa rozmiary: **48 px, bo tyle Google wymaga jako minimum** i lubi wielokrotności
    48, oraz 180 px na kafelek iOS i na pasek przy podwójnej gęstości.

    Jak przy kartach: plik powstaje **tylko przy zmianie skrótu wejścia**, bo
    `rsvg-convert` nie gwarantuje powtarzalnego bajtu, a `--powtarzalnie` mierzy
    determinizm generatora, nie konwertera.
    """
    katalog = KORZEN / "assets"
    rejestr = katalog / "znak.json"
    skrot = hashlib.sha256(ZNAK_SVG.encode()).hexdigest()[:16]
    stare = json.loads(rejestr.read_text(encoding="utf-8")) if rejestr.exists() else {}
    zrobione = []
    for bok in ZNAK_ROZMIARY:
        cel = katalog / f"znak-{bok}.png"
        klucz = f"znak-{bok}"
        if cel.exists() and stare.get(klucz) == skrot:
            continue
        zrobione.append(klucz)
        if not zapisuj:
            continue
        katalog.mkdir(parents=True, exist_ok=True)
        zrodlo = katalog / ".znak.svg"
        zrodlo.write_text(ZNAK_SVG, encoding="utf-8")
        subprocess.run(["rsvg-convert", "-w", str(bok), "-h", str(bok),
                        "-o", str(cel), str(zrodlo)], check=True, capture_output=True)
        zrodlo.unlink()
    # `/favicon.ico` w korzeniu — bo przeglądarka sięga po ten adres **sama**, nawet
    # gdy nie zrozumiała znacznika w głowie, i to jest jedyna droga do ikony, która
    # nie zależy od niczego w HTML-u. `sips` robi z PNG-a poprawny zasób ikony
    # Windows, co potwierdza `file`; `rsvg-convert` tego formatu nie umie.
    ico = KORZEN / "favicon.ico"
    if not ico.exists() or stare.get("favicon") != skrot:
        zrobione.append("favicon.ico")
        if zapisuj:
            subprocess.run(["sips", "-s", "format", "ico", str(katalog / "znak-48.png"),
                            "--out", str(ico)], check=True, capture_output=True)
    if zapisuj and zrobione:
        rejestr.write_text(json.dumps({**{f"znak-{b}": skrot for b in ZNAK_ROZMIARY},
                                       "favicon": skrot},
                                      ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                           encoding="utf-8")
    return zrobione


KARTA_RODZINY_SVG = """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"
     width="1200" height="630" viewBox="0 0 1200 630">
  <rect width="1200" height="630" fill="#faf9f9"/>
  <rect x="0" y="0" width="1200" height="10" fill="#a34f5a"/>
  <clipPath id="rog"><rect x="90" y="175" width="280" height="280" rx="62" ry="62"/></clipPath>
  <image x="90" y="175" width="280" height="280" clip-path="url(#rog)"
         xlink:href="data:image/png;base64,{znak}"/>
  <text x="440" y="290" font-family="Helvetica Neue, Helvetica, Arial, sans-serif"
        font-size="56" font-weight="600" fill="#1c1c1e">{tytul}</text>
  <text x="440" y="430" font-family="Helvetica Neue, Helvetica, Arial, sans-serif"
        font-size="28" fill="#a34f5a">jd-japanese.pl</text>
</svg>
"""


def karta_rodziny(zapisuj):
    """Karta podglądu mapy rodziny — jedyna strona, która jej nie miała.

    Udostępniony link do `jd-japanese.pl` dawał dotąd goły tekst, bo `og:image`
    stało wyłącznie na dwudziestu podstronach aplikacji. Karta powstaje tą samą
    drogą co tamte i z tych samych składników: znak witryny zamiast ikony
    aplikacji, nazwa mapy zamiast nazwy apki. Ani jednego nowego napisu.
    """
    katalog = KORZEN / "assets" / "karty"
    rejestr = katalog / "zrodla.json"
    stare = json.loads(rejestr.read_text(encoding="utf-8")) if rejestr.exists() else {}
    nowe, zrobione = dict(stare), []
    piksele = base64.b64encode((KORZEN / "assets" / "znak-180.png").read_bytes()).decode()
    for jezyk in JEZYKI:
        svg = KARTA_RODZINY_SVG.format(znak=piksele,
                                       tytul=html.escape(NAPISY[jezyk]["tytul_mapy"]))
        klucz = f"rodzina-{jezyk}"
        skrot = hashlib.sha256(svg.encode()).hexdigest()[:16]
        cel = katalog / f"{klucz}.png"
        nowe[klucz] = skrot
        if cel.exists() and stare.get(klucz) == skrot:
            continue
        zrobione.append(klucz)
        if not zapisuj:
            continue
        katalog.mkdir(parents=True, exist_ok=True)
        zrodlo = katalog / f".{klucz}.svg"
        zrodlo.write_text(svg, encoding="utf-8")
        subprocess.run(["rsvg-convert", "-w", "1200", "-h", "630",
                        "-o", str(cel), str(zrodlo)], check=True, capture_output=True)
        zrodlo.unlink()
    if zapisuj and nowe != stare:
        rejestr.write_text(json.dumps(nowe, ensure_ascii=False, indent=2,
                                      sort_keys=True) + "\n", encoding="utf-8")
    return zrobione


def karty_og(apki, zapisuj):
    """Karty 1200×630 do podglądu w komunikatorach i w wynikach wyszukiwania.

    Do 09.09.2026 w `og:image` stała **ikona 180×180**. Serwisy społecznościowe mają
    dolny próg na obrazek karty (zwykle 200–300 px) i przy mniejszym albo pokazują
    mikro-miniaturę obok tekstu, albo nie pokazują nic — czyli link do strony
    produktowej wyglądał jak goły adres.

    Karta powstaje jako SVG i idzie przez `rsvg-convert`, bo `sips` nie umie tekstu,
    a rysowanie liter przez CoreGraphics wymagałoby własnego programu. Nazwa
    i podtytuł pochodzą — jak wszystko tutaj — z metadanych sklepowych.

    Jak przy ikonach: plik powstaje **tylko przy zmianie skrótu wejścia**, bo
    `rsvg-convert` nie gwarantuje powtarzalnego bajtu, a `--powtarzalnie` ma mierzyć
    determinizm generatora, nie konwertera.
    """
    katalog = KORZEN / "assets" / "karty"
    rejestr = katalog / "zrodla.json"
    stare = json.loads(rejestr.read_text(encoding="utf-8")) if rejestr.exists() else {}
    nowe, zrobione = dict(stare), []
    for a in apki:
        piksele = base64.b64encode((a["repoSciezka"] / a["ikona"]).read_bytes()).decode()
        for jezyk in JEZYKI:
            teksty = a["teksty"][jezyk]
            # Nazwa ma 13–29 znaków i przy 64 px najdłuższa wychodziła poza krawędź:
            # na tekst zostaje 700 px, a „Kifuku: Japanese Pitch Accent" potrzebuje
            # przy tym stopniu około 950. Stopień dobiera się długością, zamiast
            # łamać nazwę aplikacji na dwie linie.
            stopien = 64 if len(teksty["nazwa"]) <= 22 else 56 if len(teksty["nazwa"]) <= 26 else 48
            svg = KARTA_SVG.format(ikona=piksele, stopien=stopien,
                                   nazwa=html.escape(teksty["nazwa"]),
                                   podtytul=html.escape(teksty["podtytul"]))
            klucz = f"{a['slug']}-{jezyk}"
            skrot = hashlib.sha256(svg.encode()).hexdigest()[:16]
            cel = katalog / f"{klucz}.png"
            nowe[klucz] = skrot
            if cel.exists() and stare.get(klucz) == skrot:
                continue
            zrobione.append(klucz)
            if not zapisuj:
                continue
            katalog.mkdir(parents=True, exist_ok=True)
            zrodlo = KORZEN / "assets" / "karty" / f".{klucz}.svg"
            zrodlo.write_text(svg, encoding="utf-8")
            subprocess.run(["rsvg-convert", "-w", "1200", "-h", "630",
                            "-o", str(cel), str(zrodlo)], check=True, capture_output=True)
            zrodlo.unlink()
    if zapisuj and nowe != stare:
        katalog.mkdir(parents=True, exist_ok=True)
        rejestr.write_text(json.dumps(nowe, ensure_ascii=False, indent=2,
                                      sort_keys=True) + "\n", encoding="utf-8")
    return zrobione


# ---------------------------------------------------------------- bramki

DOKUMENTY = ("privacy.html", "terms.html", "support.html")


def landmark(tresc):
    """Czy strona ma dokładnie jeden `<main>` i we właściwym miejscu.

    Audyt dostępności („One main landmark helps screen reader users navigate a web
    page") pyta o jeden landmark treści; czytnik ekranu daje wtedy skok do treści
    z pominięciem nawigacji i stopki.

    Liczy **oba** znaczniki osobno, bo samo `grep -c '<main'` przepuszcza landmark
    niezamknięty — a niezamknięty jest gorszy niż żaden: obejmuje wtedy także stopkę.
    Sprawdza też, że `<h1>` stoi w środku: nagłówek strony poza landmarkiem znaczy,
    że skok do treści mija tytuł, czyli robi dokładnie to, czemu miał zapobiec.
    """
    skargi = []
    otwarc, zamkniec = tresc.count("<main"), tresc.count("</main>")
    if (otwarc, zamkniec) != (1, 1):
        return [f"<main ×{otwarc}, </main> ×{zamkniec} zamiast po jednym"]
    otwarcie, zamkniecie = tresc.index("<main"), tresc.index("</main>")
    body = re.search(r"<body\b[^>]*>", tresc)
    stopka = re.search(r"<footer\b[^>]*>", tresc)
    if not body or otwarcie < body.end():
        skargi.append("<main> nie stoi za <body>")
    if stopka and zamkniecie > stopka.start():
        skargi.append("</main> nie stoi przed <footer>")
    if any(not otwarcie < h.start() < zamkniecie for h in re.finditer(r"<h1\b", tresc)):
        skargi.append("<h1> poza <main>")
    return skargi


def jezyk_pliku(sciezka: Path):
    """Język dokumentu wzięty z `<html lang>`, a nie z tego, w jakim leży katalogu.

    Katalogi bywają nazwane różnie w każdym repozytorium (`en/`, `1.0/en/`, a Kuzushi
    trzyma angielski w korzeniu i polski w `pl/`); atrybut `lang` jest w każdym pliku
    i mówi to samo. Wyciągnięcie języka z **treści** jest jedynym parowaniem, które
    przeżyje przeprowadzkę katalogu.
    """
    trafienie = re.search(r'<html lang="([a-z]{2})"',
                          sciezka.read_text(encoding="utf-8", errors="replace"))
    return trafienie.group(1) if trafienie else None


def bez_glowy_witryny(tresc: str) -> str:
    """Treść dokumentu bez linii, które dokłada sama witryna.

    Bramka 10 pyta, czy **tekst** dokumentu rozjechał się z kopią w repozytorium
    aplikacji. `canonical` i `robots` nie są tekstem dokumentu — są adresem, pod
    którym ta witryna go serwuje, i w repozytorium aplikacji nie mają czego szukać
    (ten sam plik stoi tam pod żadnym adresem).

    Bez tego przesiewu bramka po wstawieniu głów 09.09.2026 zgłosiła **60 rozjazdów
    zamiast 5** — czyli utopiła własny sygnał w zmianie, która treści nie dotknęła.
    **Powtórzyło się 13.09.2026 przy `hreflang`**, dokładnie tak samo: 5 → 60. Ta lista
    jest więc rejestrem, nie jednorazową łatką — każdy nowy znacznik, który witryna
    dokłada do cudzego pliku, trzeba tu dopisać, inaczej bramka przestaje mierzyć treść.
    """
    bez_linii = "\n".join(
        w for w in tresc.split("\n")
        if 'rel="canonical"' not in w and 'name="robots"' not in w
        and 'rel="icon"' not in w and 'rel="apple-touch-icon"' not in w
        and 'name="description"' not in w and 'property="og:' not in w
        and 'name="twitter:card"' not in w and 'rel="alternate"' not in w
        and 'data-witryna=' not in w)
    # Wyjście na witrynę dopisujemy **wewnątrz** istniejącej stopki, więc przy stopce
    # jednolinijkowej siedzi w tej samej linii co `</footer>` i wycinanie po liniach
    # zabrałoby razem z nim koniec stopki. Stąd wzorzec, a nie filtr linii.
    return re.sub(r'<br><a href="https://[^"]*/apps/[^"]*">.*?</a> · '
                  r'<a href="https://[^"]*">.*?</a>', "", bez_linii)


def skrot_dokumentu(sciezka: Path) -> str:
    return hashlib.sha256(
        bez_glowy_witryny(sciezka.read_text(encoding="utf-8")).encode("utf-8")).hexdigest()


def kopie_zrodlowe(a):
    """Skróty i ścieżki dokumentów prawnych w repozytorium aplikacji.

    Zwraca (skróty → ścieżka, katalog). Pusty słownik przy braku drzewa — o czym
    bramka 10 mówi wprost, zamiast przemilczeć.
    """
    katalog = ZRODLA / a["repo"] / "docs" / "app-store"
    if not katalog.is_dir():
        return {}, katalog
    return ({skrot_dokumentu(p): p
             for p in sorted(katalog.rglob("*.html"))}, katalog)


def wyglad_swiezosc():
    """Czy `Tools/wyglad.json` odpowiada HEAD-owi `japanese-ui`. Pusty napis albo
    `None` (nie sprawdziłem: brak repo) nie podnoszą uwagi; brak drzewa pakietu na
    maszynie windowsowej nie jest wadą witryny."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("wyglad_z_ui", NARZEDZIA / "wyglad-z-ui.py")
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul.swiezosc()


_PL = ("jeden dwa trzy cztery pięć sześć siedem osiem dziewięć dziesięć jedenaście dwanaście "
       "trzynaście czternaście piętnaście szesnaście siedemnaście osiemnaście dziewiętnaście "
       "dwadzieścia").split()
_EN = ("one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
       "fifteen sixteen seventeen eighteen nineteen twenty").split()
#: Liczebniki do bramki 27: słowo → liczba, 1–29 (dwadzieścia jeden … dwadzieścia dziewięć).
LICZEBNIKI = {
    "pl": {**{w: i + 1 for i, w in enumerate(_PL)}, **{f"dwadzieścia {w}": 21 + i for i, w in enumerate(_PL[:9])}},
    "en": {**{w: i + 1 for i, w in enumerate(_EN)}, **{f"twenty-{w}": 21 + i for i, w in enumerate(_EN[:9])}},
}


def _luminancja(kolor: str) -> float:
    kanaly = [int(kolor.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    kanaly = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in kanaly]
    return 0.2126 * kanaly[0] + 0.7152 * kanaly[1] + 0.0722 * kanaly[2]


def kontrast_wcag(a: str, b: str) -> float:
    jasny, ciemny = sorted((_luminancja(a), _luminancja(b)), reverse=True)
    return (jasny + 0.05) / (ciemny + 0.05)


def przyciemnij(kolor: str, udzial: float) -> str:
    """To samo, co `color-mix(in srgb, kolor udzial, #000)` w CSS."""
    return "#%02x%02x%02x" % tuple(round(int(kolor.lstrip("#")[i:i + 2], 16) * udzial) for i in (0, 2, 4))


def bramki(apki, pliki, manifest, zapowiedziane=()):
    """Wszystko, co musi być prawdą, zanim strony pojadą na serwer.

    Bramka mierzy **wytwór**, a nie zamiar: patrzy w wygenerowany HTML i w pliki
    na dysku, a nie w to, co generator zamierzał zapisać.

    Zwraca dwie listy: `bledy` **zatrzymują zapis**, `uwagi` są nazwane i wypisane,
    ale przepuszczają. Rozdział jest z pomiaru, nie z wygody: bramka 10 (rozjazd
    z kopiami w repozytoriach aplikacji) świeci na czerwono od dnia narodzin, bo
    kopie są w cudzych repozytoriach i naprawia je kto inny. Bramka blokująca,
    której nie da się dziś zazielenić, kończy tak, że ktoś ją wyłącza.
    """
    bledy, uwagi = [], []

    # 1. Każdy dokument prawny, do którego strona linkuje, musi istnieć,
    # 9. i mieć landmark `<main>` — dokumenty prawne pisze się ręcznie, więc
    #    znacznika nie pilnuje szablon. Doczepione do tej samej pętli, bo ona już
    #    wylicza dokładnie te ścieżki.
    for a in apki:
        for jezyk in JEZYKI:
            for plik in DOKUMENTY:
                sciezka = KORZEN / a["dokumenty"][jezyk] / plik
                if not sciezka.exists():
                    bledy.append(f"{a['slug']} {jezyk}: brak dokumentu {sciezka.relative_to(KORZEN)}")
                    continue
                for skarga in landmark(sciezka.read_text(encoding="utf-8")):
                    bledy.append(f"{a['slug']} {jezyk} {plik}: {skarga}")

    # 1b. Katalog dokumentów to ten, który podaje adres polityki w opisie sklepowym.
    #     Do 27.10.2026 sześć apek linkowało z bloku „Dokumenty” wersje starsze niż te,
    #     które wskazywała karta App Store (audyt DOC-01) — a opis na tej samej stronie
    #     cytował nowszy adres. Rozjazd był widoczny tylko dla kogoś, kto czytał oba.
    for a in apki:
        for jezyk in JEZYKI:
            adresy = re.findall(r"jd-japanese\.pl/([\w./-]+)/privacy\.html", a["teksty"][jezyk]["opis"])
            if adresy and adresy[-1] != a["dokumenty"][jezyk]:
                bledy.append(f"{a['slug']} {jezyk}: opis sklepowy wskazuje {adresy[-1]}/privacy.html, "
                             f"a blok „Dokumenty” {a['dokumenty'][jezyk]}/ — popraw `dokumenty` w apps.json "
                             "(odczyt z ASC: privacyPolicyUrl)")

    for inna in manifest.get("pozostale", []):
        for katalog in inna["dokumenty"].values():
            for plik in DOKUMENTY:
                sciezka = KORZEN / katalog / plik
                if not sciezka.exists():
                    bledy.append(f"{inna['slug']}: brak dokumentu {katalog}/{plik}")
                    continue
                for skarga in landmark(sciezka.read_text(encoding="utf-8")):
                    bledy.append(f"{inna['slug']} {katalog}/{plik}: {skarga}")

    # 2. Każdy link wewnętrzny musi prowadzić do pliku, który powstanie albo już jest.
    powstana = set(pliki) | {p.relative_to(KORZEN).as_posix()
                             for p in KORZEN.rglob("*.html") if ".git" not in p.parts}
    powstana |= {f"assets/ikony/{a['slug']}.webp" for a in apki}
    powstana |= {f"assets/karty/{a['slug']}-{j}.png" for a in apki for j in JEZYKI}
    powstana |= {f"assets/znak-{bok}.png" for bok in ZNAK_ROZMIARY}
    powstana |= {f"assets/karty/rodzina-{j}.png" for j in JEZYKI}
    # Kadry per platforma. iOS stoi bez poziomu platformy (patrz `zrzuty_apki`),
    # więc ścieżkę składa się tak samo jak tam — z jednego miejsca, nie z dwóch.
    powstana |= {f"assets/zrzuty/{a['slug']}/{j if pl == 'ios' else pl + '/' + j}/{p}"
                 for a in apki for j in JEZYKI for pl in PLATFORMY
                 for p in zrzuty_apki(a["slug"], j, pl)}
    for adres, tresc in pliki.items():
        if not adres.endswith(".html"):
            continue
        katalog = Path(adres).parent
        for link in re.findall(r'href="([^"#:]+)"', tresc):
            cel = (katalog / link).as_posix()
            cel = str(Path(cel).resolve().relative_to(Path(KORZEN).resolve())) \
                if Path(cel).is_absolute() else Path(cel)
            cel = Path(cel)
            czesci = []
            for czesc in cel.parts:
                if czesc == "..":
                    if czesci:
                        czesci.pop()
                elif czesc != ".":
                    czesci.append(czesc)
            docelowy = "/".join(czesci)
            # Odsyłacze mają od 16.09.2026 postać KATALOGOWĄ (`apps/kaname/`),
            # zgodną z `canonical` i mapą witryny — a ta bramka pyta o PLIK.
            # Rozwijamy więc katalog na jego `index.html`; pusty odsyłacz `./`
            # znaczy korzeń. Bez tego bramka czerwieniła się 1013 razy nad
            # stanem poprawnym, czyli dokładnie tyle, ile witryna ma odsyłaczy.
            if docelowy == "" or link.endswith("/"):
                docelowy = (docelowy + "/index.html").lstrip("/")
            if docelowy not in powstana:
                bledy.append(f"{adres}: link do nieistniejącego {docelowy}")
        # Kotwice: wzorzec wyżej pomija każdy link z `#`, a skróty na stronie
        # form celują w identyfikatory, które nadaje eksport siostry.
        for link, kotw in re.findall(r'href="([^"#:]*)#([^"]+)"', tresc):
            docelowy = os.path.normpath(os.path.join(katalog.as_posix(), link)) if link else adres
            if link.endswith("/"):
                docelowy = os.path.normpath(os.path.join(docelowy, "index.html"))
            if docelowy in pliki and f'id="{kotw}"' not in pliki[docelowy]:
                bledy.append(f"{adres}: brak kotwicy #{kotw} w {docelowy}")

    # 3. Każda strona ma tytuł, opis, język i adres kanoniczny; opis mieści się w 160.
    for adres, tresc in pliki.items():
        if not adres.endswith(".html"):
            continue
        opis = re.search(r'<meta name="description" content="([^"]*)"', tresc)
        if not opis:
            bledy.append(f"{adres}: brak <meta name=description>")
        elif len(opis.group(1)) > 160:
            bledy.append(f"{adres}: opis ma {len(opis.group(1))} znaków (limit 160)")
        for czego, wzorzec in (("<title>", r"<title>[^<]+</title>"),
                               ("lang", r'<html lang="[a-z]{2}">'),
                               ("canonical", r'<link rel="canonical"')):
            if not re.search(wzorzec, tresc):
                bledy.append(f"{adres}: brak {czego}")

    # 4. Pauzy w tekście własnym generatora (§21.Z: półpauza, nie pauza).
    #    Tekstu ze sklepu bramka nie dotyczy — tam pauzy pilnują narzędzia ASC.
    for jezyk, napisy in NAPISY.items():
        for klucz, wartosc in napisy.items():
            if "—" in str(wartosc):
                bledy.append(f"NAPISY[{jezyk}][{klucz}]: pauza — zamiast półpauzy –")

    # 5. Nazwy i podtytuły nie mogą być puste ani się dublować między aplikacjami.
    for jezyk in JEZYKI:
        nazwy = {}
        for a in apki:
            nazwa = a["teksty"][jezyk]["nazwa"]
            if nazwa in nazwy:
                bledy.append(f"{jezyk}: nazwa „{nazwa}” w dwóch aplikacjach "
                             f"({nazwy[nazwa]}, {a['slug']})")
            nazwy[nazwa] = a["slug"]

    # 6. FAQ: rekord pisany per apka i język (`Tools/faq.json`), a nie wycinek opisu.
    #    Bramka pilnuje tego, czego wycinek nie gwarantował (audyt 26.10.2026): komplet
    #    tematów, te same tematy w obu językach, temat AI tam i tylko tam, gdzie apka ma
    #    AI, odpowiedź bez reklamy siostry, a HTML i FAQPage JSON-LD mówią to samo —
    #    to drugie sprawdzane w WYTWORZE, nie w rekordzie.
    nazwy_apek = {a["teksty"]["pl"]["nazwa"].split(":")[0].split(" —")[0].strip(): a["slug"]
                  for a in apki}
    for a in apki:
        tematy = {j: [r["temat"] for r in a["faq"].get(j, [])] for j in JEZYKI}
        if tematy["pl"] != tematy["en"]:
            bledy.append(f"{a['slug']}: FAQ ma inne tematy w PL {tematy['pl']} i EN {tematy['en']}")
        wymagane = set(FAQ_TEMATY) | (set(FAQ_TEMATY_AI) if a.get("ai") else set())
        if brak := wymagane - set(tematy["pl"]):
            bledy.append(f"{a['slug']}: FAQ bez tematów {sorted(brak)} (Tools/faq.json)")
        if not a.get("ai") and "ai" in tematy["pl"]:
            bledy.append(f"{a['slug']}: FAQ ma temat `ai`, a apka nie ma AI (apps.json `ai`)")
        for jezyk in JEZYKI:
            for pytanie, akapity in pytania_apki(a, jezyk):
                obce = [n for n, slug in nazwy_apek.items()
                        if slug != a["slug"] and re.search(rf"\b{re.escape(n)}\b", " ".join(akapity))]
                if obce:
                    bledy.append(f"{a['slug']} {jezyk}: odpowiedź na „{pytanie}” wymienia {obce} — "
                                 "polecenia sióstr stoją w bloku „Pozostałe aplikacje”, nie w FAQ")
            adres, _ = sciezki(a["slug"], jezyk)
            blok_faq = re.search(r'<section class="pytania waska">(.*?)</section>',
                                 pliki.get(adres, ""), re.S)
            strona = blok_faq.group(1) if blok_faq else ""
            widoczne = [(html.unescape(re.sub(r"<[^>]+>", "", q)),
                         [html.unescape(re.sub(r"<[^>]+>", "", x))
                          for x in re.findall(r"<p>(.*?)</p>", odp, re.S)])
                        for q, odp in re.findall(r"<details><summary>(.*?)</summary>(.*?)</details>",
                                                 strona, re.S)]
            ld = []
            for blok in re.findall(r'<script type="application/ld\+json">(.*?)</script>',
                                   pliki.get(adres, ""), re.S):
                dane = json.loads(blok)
                for wezel in (dane.get("@graph", [dane]) if isinstance(dane, dict) else dane):
                    if isinstance(wezel, dict) and wezel.get("@type") == "FAQPage":
                        ld = [(q["name"], q["acceptedAnswer"]["text"].split("\n\n"))
                              for q in wezel["mainEntity"]]
            if [q for q, _ in widoczne] != [q for q, _ in ld] or \
                    [" ".join(x).replace("\n", " ") for _, x in widoczne] != \
                    [" ".join(x).replace("\n", " ") for _, x in ld]:
                bledy.append(f"{adres}: FAQ w HTML i w FAQPage JSON-LD się różnią")

    # 7. Każdy kadr na stronie ma podpis w obu językach. Tekst alternatywny czyta
    #    czytnik ekranu i indeksuje wyszukiwarka, a zastępnik „zrzut ekranu" nie niesie
    #    nic — ma być widoczny jako błąd, a nie jako cichy domyślny wybór.
    for a in apki:
        for jezyk in JEZYKI:
            for plik in zrzuty_apki(a["slug"], jezyk):
                if Path(plik).stem not in a["podpisy"][jezyk]:
                    bledy.append(f"{a['slug']} {jezyk}: kadr {plik} bez podpisu "
                                 "w screenshots.json")

    # 8. Mapa witryny wymienia dokładnie te strony, które generator zapisuje.
    mapa = pliki.get("sitemap.xml", "")
    baza = manifest["bazaAdresu"] + "/"
    w_mapie = {a[len(baza):] for a in re.findall(r"<loc>([^<]*)</loc>", mapa)}
    html_pliki = {publiczny(a) for a in pliki if a.endswith(".html")}
    historyczne = {publiczny(a) for a in poza_mapa(apki)}
    if w_mapie != html_pliki - historyczne:
        bledy.append(f"sitemap.xml rozjeżdża się ze stronami: "
                     f"nadmiar {sorted(w_mapie - html_pliki)}, "
                     f"brak {sorted(html_pliki - historyczne - w_mapie)}")

    # 9 (lustro). Landmark na stronach generowanych. Dziś trzyma go **jedna linia
    #    szablonu i żaden test** — nowy szablon bez `<main>` przeszedłby bez słowa,
    #    a to jest dokładnie ta zmiana, której nikt nie zauważy przy przeglądzie.
    for adres, tresc in pliki.items():
        if adres.endswith(".html"):
            for skarga in landmark(tresc):
                bledy.append(f"{adres}: {skarga}")

    # 9 (dosprzątanie). Strony, których generator nie tworzy i których nie wymienia
    #    manifest — dziś sześć adresów nieuwersjonowanych (`kaname/privacy.html`,
    #    `bunmyaku/…`) żyjących równolegle z wersjonowanymi. Manifest ich nie zna, bo
    #    ASC wskazuje na wersjonowane; crawler i czytnik ekranu widzą je tak samo.
    #    Bez tego przebiegu zostałyby jedynymi stronami bez bramki.
    sprawdzone = set(pliki) | {(KORZEN / a["dokumenty"][j] / p).relative_to(KORZEN).as_posix()
                               for a in apki for j in JEZYKI for p in DOKUMENTY}
    sprawdzone |= {f"{k}/{p}" for inna in manifest.get("pozostale", [])
                   for k in inna["dokumenty"].values() for p in DOKUMENTY}
    for plik in sorted(KORZEN.rglob("*.html")):
        adres = plik.relative_to(KORZEN).as_posix()
        if ".git" in plik.parts or adres in sprawdzone:
            continue
        for skarga in landmark(plik.read_text(encoding="utf-8")):
            bledy.append(f"{adres}: {skarga}")

    # 10. Rozjazd z kopiami źródłowymi. Te same dokumenty prawne leżą w repozytoriach
    #     aplikacji (`<repo>/docs/app-store/**`) i to stamtąd trafiły tutaj. Dwie kopie
    #     jednego tekstu rozjeżdżają się zawsze — pytanie tylko, czy ktoś to zobaczy.
    #
    #     **Parowanie idzie po sumie kontrolnej treści, nie po mapie ścieżek.** Mapa
    #     ścieżek rozjeżdża się przy pierwszej przeprowadzce katalogu (Kaname ma dziś
    #     dwa drzewa robocze, Bunmyaku też) i wtedy bramka zaczyna kłamać o czymś
    #     zupełnie innym, niż mierzy. Dopiero gdy bliźniaka o tej samej treści nie ma,
    #     szukamy kopii po nazwie pliku i języku — po to wyłącznie, żeby **nazwać**
    #     rozjazd konkretnym plikiem zamiast napisać „coś się nie zgadza".
    for a in apki:
        skroty, katalog = kopie_zrodlowe(a)
        if not skroty:
            uwagi.append(f"{a['slug']}: brak kopii źródłowych obok — {katalog} "
                         f"{'jest puste' if katalog.is_dir() else 'nie istnieje'}")
            continue
        for jezyk in JEZYKI:
            for plik in DOKUMENTY:
                sciezka = KORZEN / a["dokumenty"][jezyk] / plik
                if not sciezka.exists():
                    continue
                if skrot_dokumentu(sciezka) in skroty:
                    continue
                kandydaci = [p for p in skroty.values()
                             if p.name == plik and jezyk_pliku(p) == jezyk]
                gdzie = ", ".join(str(p.relative_to(ZRODLA)) for p in kandydaci)
                uwagi.append(
                    f"{a['slug']} {jezyk} {plik}: kopia w repo {a['repo']} "
                    + (f"rozjechała się ({gdzie})" if kandydaci
                       else f"nie istnieje — {katalog.relative_to(ZRODLA)} nie ma "
                            f"pliku {plik} w języku {jezyk}"))

    # 11. Głowa dokumentu prawnego: `canonical` na własny adres, a przy dokumencie
    #     przestarzałym dodatkowo `noindex`. Zmierzone 09.09.2026: siedemdziesiąt
    #     dokumentów miało w `<head>` sam `<title>`, więc pierwszy obchód robota
    #     szedł w nie zamiast w dwadzieścia stron produktowych. Bramka 3 tego nie
    #     widziała, bo mierzy wyłącznie pliki, które generator wytwarza — a te są
    #     pisane ręcznie i generator ich nie dotyka.
    #
    #     Wstawia je `Tools/glowy_dokumentow.py`; tutaj tylko pomiar wytworu.
    aktualne = glowy_dokumentow.biezace(manifest)
    ctx = glowy_dokumentow.kontekst(manifest)
    baza = manifest["bazaAdresu"].rstrip("/")
    pary = glowy_dokumentow.pary_jezykowe(manifest, baza)
    for wzgledna in glowy_dokumentow.dokumenty_na_dysku():
        tresc = (KORZEN / wzgledna).read_text(encoding="utf-8")
        adres = f"{baza}/{wzgledna}"
        if f'rel="canonical" href="{adres}"' not in tresc:
            bledy.append(f"{wzgledna}: brak canonical na własny adres "
                         f"(uruchom Tools/glowy_dokumentow.py)")
        przestarzaly = wzgledna not in aktualne
        if przestarzaly and "noindex" not in tresc:
            bledy.append(f"{wzgledna}: dokument przestarzały bez noindex")
        if not przestarzaly and "noindex" in tresc:
            bledy.append(f"{wzgledna}: dokument bieżący ma noindex")
        if 'rel="icon"' not in tresc:
            bledy.append(f"{wzgledna}: brak ikony witryny "
                         f"(uruchom Tools/glowy_dokumentow.py)")
        if 'name="description"' not in tresc:
            bledy.append(f"{wzgledna}: brak opisu (uruchom Tools/glowy_dokumentow.py)")
        # Para językowa. Mierzymy **oba adresy osobno**, nie samą obecność słowa
        # `hreflang`: dokument, który wskazuje siebie jako obie wersje albo wskazuje
        # nie tego brata, przechodzi każdą bramkę pytającą „czy jest hreflang".
        # Kuzushi trzyma angielski w korzeniu, a polski w `pl/` — dokładnie tam
        # wzorzec „`/en/` znaczy angielski" robi parę na opak.
        para = pary.get(wzgledna)
        if para:
            for jezyk, adres_pary in para.items():
                if f'hreflang="{jezyk}" href="{adres_pary}"' not in tresc:
                    bledy.append(f"{wzgledna}: brak hreflang {jezyk} → {adres_pary} "
                                 f"(uruchom Tools/glowy_dokumentow.py)")
        elif "hreflang" in tresc:
            bledy.append(f"{wzgledna}: ma hreflang, a nie ma pary językowej w manifeście")
        # Wyjście na witrynę. Dokument prawny bez niego jest ślepym zaułkiem dla
        # człowieka, który przyszedł tu z App Store — a to jest ruch od kogoś,
        # kto już kupił jedną aplikację i nie widzi pozostałych dziewięciu.
        if wzgledna in ctx["apka"] and f"{baza}/" not in tresc.split("<footer")[-1]:
            bledy.append(f"{wzgledna}: stopka bez wyjścia na witrynę "
                         f"(uruchom Tools/glowy_dokumentow.py)")

    # 12. Eksport przejrzanej treści: schemat, komplet obu języków, poręczenie.
    #
    #     Witryna nie liczy odcisków — liczy je siostra, u siebie, bo tam mieszka
    #     ich definicja. Zostaje więc pomiar tego, czy plik, który dostała,
    #     w ogóle da się postawić na stronie: czy zna schemat, czy każde hasło ma
    #     nazwę w OBU językach, czy ma czym być wyjaśnione i czy niesie choć jeden
    #     odcisk. Hasło bez odcisku jest hasłem, za które nikt nie ręczy.
    #
    #     Brak eksportu **nie jest błędem** — to stan roboczy: eksport dopisuje
    #     agent biorący repozytorium swojej apki, tak samo jak przy wydaniach.
    #     Dlatego uwaga, nie błąd; ale wypisana z nazwy, bo cicha nieobecność
    #     strony tematycznej wygląda dokładnie jak jej brak w planie.
    eksporty = wczytaj_eksporty(apki)
    po_slugu = {a["slug"]: a for a in apki}
    for temat in TEMATY:
        eksport = eksporty.get(temat["apka"])
        if eksport is None:
            uwagi.append(f"{temat['apka']}: brak {EKSPORT_PLIK} — strona tematyczna "
                         f"nie powstaje (uruchom Tools/review-content.py --eksport-www)")
            continue
        if eksport.get("schemaVersion") != EKSPORT_SCHEMA:
            bledy.append(f"{temat['apka']}: eksport ma schemat "
                         f"{eksport.get('schemaVersion')}, witryna zna {EKSPORT_SCHEMA}")
            continue
        if not eksport.get("jednostki"):
            uwagi.append(f"{temat['apka']}: eksport jest pusty — strona tematyczna "
                         f"nie powstaje")
            continue
        for j in eksport["jednostki"]:
            gdzie = f"{temat['apka']}/{j.get('id', '?')}"
            if not j.get("odciski"):
                bledy.append(f"{gdzie}: hasło bez odcisku — nikt za nie nie ręczy")
            # Nagłówkiem hasła jest termin **albo** nazwa. Para kontrastowa Kaname
            # („あまり〜ない / ぜんぜん〜ない") krótkiej nazwy nie ma i mieć nie może:
            # nazwą pary jest samo zestawienie. Termin jest jeden dla obu języków,
            # więc wystarcza sam; nazwa musi być w obu, bo jest tekstem.
            if not j.get("termin") and not all(
                    (j.get("nazwa") or {}).get(jezyk) for jezyk in JEZYKI):
                bledy.append(f"{gdzie}: hasło bez nagłówka — ani terminu, "
                             f"ani nazwy w obu językach")
            for jezyk in JEZYKI:
                tresci = [(j.get("glosa") or {}).get(jezyk),
                          (j.get("wyjasnienie") or {}).get(jezyk)]
                if not any(t and t.strip() for t in tresci):
                    bledy.append(f"{gdzie}: nie ma czym wyjaśnić hasła "
                                 f"w języku {jezyk}")

    # 13. Czy eksport nie zwietrzał wobec katalogu, z którego powstał.
    #
    #     To jest bramka na klasę błędu zmierzoną 09.09.2026: **strona wyliczana
    #     psuje się w ŹRÓDLE, a nie w wytworze.** Metadane zmieniły się o 14:15,
    #     strony stały przeliczone o 10:35, dziesięć stron z dwudziestu czterech
    #     niosło stare tytuły przez pół dnia — i nie sygnalizowało tego nic, bo
    #     wszystkie bramki mierzyły wytwór i wytwór był poprawny.
    #
    #     Uwaga, nie błąd, z tego samego powodu co przy bramce 10: katalog leży
    #     w cudzym repozytorium, a agent tej apki może być w środku zmiany treści.
    #     Rozjazd ma być **widoczny i nazwany**, a nie blokować przeliczenie stron.
    for temat in TEMATY:
        eksport = eksporty.get(temat["apka"])
        a = po_slugu.get(temat["apka"])
        if not eksport or not a:
            continue
        zrodlo = eksport.get("zrodlo") or {}
        if not zrodlo.get("sciezka") or not zrodlo.get("commit"):
            uwagi.append(f"{temat['apka']}: eksport nie mówi, z jakiego commitu "
                         f"katalogu powstał — świeżości nie da się zmierzyć")
            continue
        wynik = subprocess.run(
            ["git", "-C", str(a["repoSciezka"]), "log", "-1", "--format=%H",
             "--", zrodlo["sciezka"]],
            capture_output=True, text=True)
        biezacy = (wynik.stdout or "").strip()
        if biezacy and biezacy != zrodlo["commit"]:
            uwagi.append(
                f"{temat['apka']}: eksport powstał z {zrodlo['commit'][:12]}, "
                f"a {zrodlo['sciezka']} stoi dziś na {biezacy[:12]} — przelicz "
                f"eksport (Tools/review-content.py --eksport-www)")

    # 14. Żadnej cudzej treści na stronie tematycznej.
    #
    #     Kifuku niesie `Vendor/tofugu` na CC BY-SA 4.0 i `Vendor/unidic` jako
    #     jedyna z dziesięciu. Użycie w aplikacji to co innego niż publikacja na
    #     stronie: share-alike przenosi warunki na to, co się z tego wyprowadzi.
    #     Dziś żaden temat z Kifuku nie korzysta i ta bramka jest bezczynna —
    #     stoi po to, żeby rozszerzenie listy tematów o repozytorium z `Vendor/`
    #     zatrzymało się tutaj, a nie na stronie, która już wyszła.
    for temat in TEMATY:
        a = po_slugu.get(temat["apka"])
        if a and (a["repoSciezka"] / "Vendor").exists():
            bledy.append(
                f"{temat['apka']}: repozytorium ma Vendor/ (cudza treść, możliwe "
                f"share-alike) — proweniencja wymaga sprawdzenia pozycja po pozycji, "
                f"zanim cokolwiek stąd trafi na stronę")

    # 15. Przeciek języka w eksporcie: polska nakładka wpisana w pole angielskie.
    #
    #     Bramka 12 widzi pole PUSTE, a nie pole wypełnione nie tym językiem — a to
    #     drugie jest właśnie tym, co robi katalog z niedokończoną nakładką: nakłada
    #     polski tekst jako zapasowy i **nie mówi ani słowa**. Rodzina ma tę bliznę
    #     opisaną: liczenie pokrycia po katalogu daje fałszywą zieleń.
    #
    #     Miarą są polskie znaki diakrytyczne, bo to jedyna cecha, która odróżnia
    #     oba języki maszynowo i nie da się jej pomylić z japońskim. Mierzone na
    #     eksporcie, nie na wytworze, żeby komunikat wskazywał hasło i repozytorium,
    #     a nie stronę, na której skutek widać dopiero okiem.
    POLSKIE = set("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ")
    for temat in TEMATY:
        eksport = eksporty.get(temat["apka"])
        if not eksport or eksport.get("schemaVersion") != EKSPORT_SCHEMA:
            continue
        for j in eksport.get("jednostki", []):
            teksty = [(j.get("nazwa") or {}).get("en", ""),
                      (j.get("glosa") or {}).get("en", ""),
                      (j.get("wyjasnienie") or {}).get("en", "")]
            teksty += [p.get("en", "") for p in j.get("przyklady") or []]
            for tekst in teksty:
                if POLSKIE & set(tekst or ""):
                    bledy.append(
                        f"{temat['apka']}/{j.get('id', '?')}: polski tekst w polu "
                        f"angielskim — nakładka jest niedokończona, a nie pusta")
                    break

    # 16. Manifest wskazuje wersję STOJĄCĄ W SKLEPIE — nie najświeższą, jaką ma repo.
    #
    #     **Ta bramka została odwrócona 16.09.2026 i to jest rozstrzygnięcie, nie
    #     złagodzenie.** Do tego dnia pilnowała reguły „manifest ma wskazywać
    #     NAJŚWIEŻSZY blok" i czerwieniła się, gdy repo miało nowszy. Reguła jest
    #     dziś inna: witryna mówi to, co kupujący naprawdę zobaczy w App Store,
    #     czyli wersję `READY_FOR_SALE`. Nowszy blok w repo to **stan normalny**
    #     przez cały czas, gdy wydanie czeka w recenzji — czerwień nad nim byłaby
    #     czerwienią nad stanem poprawnym, a taka bramka uczy pomijania siebie.
    #
    #     Co ZOSTAJE błędem: numer, którego w pliku nie ma wcale, i numer, który
    #     nie jest `x.y.z`. Jedno i drugie znaczy, że strona nie ma z czego powstać.
    #
    #     Czego ta bramka **nie umie** i trzeba o tym wiedzieć: nie widzi sieci,
    #     więc nie powie, czy numer w manifeście naprawdę stoi w sklepie. Od tego
    #     jest `--sprawdz-sklep` i znacznik `sklep/<wersja>`, bez którego przebieg
    #     odmawia startu.
    #
    #     Liczą się wyłącznie bloki z polami INDEKSOWANYMI. Wersje niosące samo
    #     `whatsNew` nowszym blokiem nie są.
    POLA_SKLEPOWE = ("subtitle", "description", "keywords", "promotionalText")

    def _wersja_klucz(tekst):
        czlony = tekst.split(".")
        if len(czlony) != 3 or not all(c.isdigit() for c in czlony):
            return None
        return tuple(int(c) for c in czlony)

    for a in apki:
        if a.get("zrodlo") != "kaname" or not a.get("wersja"):
            continue
        plik = a["repoSciezka"] / "docs" / "app-store" / "version-texts.json"
        if not plik.is_file():
            continue
        dane = json.loads(plik.read_text(encoding="utf-8"))
        wskazana = _wersja_klucz(a["wersja"])
        if wskazana is None:
            bledy.append(f"{a['slug']}: `wersja` w apps.json nie jest numerem x.y.z")
            continue
        nowsze = sorted(
            k for k, blok in dane.items()
            if isinstance(blok, dict)
            and any(blok.get(pole) for pole in POLA_SKLEPOWE)
            and (_wersja_klucz(k) or (0, 0, 0)) > wskazana)
        if wskazana not in {_wersja_klucz(k) for k in dane if _wersja_klucz(k)}:
            bledy.append(
                f"{a['slug']}: apps.json wskazuje wersję {a['wersja']}, a {plik.name} "
                f"nie ma takiego bloku — strona nie ma z czego powstać")
        elif nowsze:
            uwagi.append(
                f"{a['slug']}: w repo czekają nowsze teksty ({', '.join(nowsze)}) niż wersja "
                f"sklepowa {a['wersja']} — i tak ma być, dopóki tamta wersja nie wejdzie do "
                f"sklepu. Wtedy odśwież `wersja` w apps.json i załóż znacznik sklep/<wersja>")

    # 17. Każdy klucz grupy z eksportu musi być zadeklarowany w `TEMATY`.
    #
    #     Bramka na cichą utratę treści. `jednostki_tematu()` wybiera hasła po
    #     **dokładnym** kluczu grupy, więc siostra, która przemianuje albo rozbije
    #     swoją grupę, wypycha jej hasła ze strony **bez jednego komunikatu**:
    #     strona nie znika, tylko chudnie, a wszystkie pozostałe bramki świecą
    #     zielono, bo wytwór jest poprawny. Zmierzone przy podziale Onomatope
    #     13.09: gdyby eksport oddał `l1.bol`, a ten plik o tym kluczu nie wiedział,
    #     siedem haseł zeszłoby z witryny po cichu.
    #
    #     Błąd, nie uwaga — w odróżnieniu od bramek 12 i 13 nie chodzi o cudze
    #     repozytorium w środku roboty, tylko o to, że wytwór **już** jest niepełny.
    #     Klucze zbiera się **per aplikacja, nie per temat**: Kaname stoi w `TEMATY`
    #     dwa razy (pary kontrastowe i kurs N5) i dzieli jeden eksport na dwa
    #     tematy, więc liczone per temat każdy z nich uznałby grupy drugiego za
    #     nieznane. Złapane własną bramką przy pierwszym przebiegu.
    braki = {}
    for temat in TEMATY:
        eksport = eksporty.get(temat["apka"])
        if not eksport or eksport.get("schemaVersion") != EKSPORT_SCHEMA:
            continue
        znane, wszystko = braki.setdefault(temat["apka"], (set(), False))
        if temat.get("grupy"):
            znane |= {g["grupa"] for g in temat["grupy"]}
        elif "tylko" in temat:
            znane.add(temat["tylko"])
        else:
            # Temat bez grup i bez `tylko` bierze **wszystkie** hasła eksportu,
            # więc żaden klucz nie może z niego wypaść.
            wszystko = True
        braki[temat["apka"]] = (znane, wszystko)
    for apka, (znane, wszystko) in braki.items():
        if wszystko:
            continue
        jednostki = eksporty[apka].get("jednostki", [])
        widziane = {(j.get("grupa") or "") for j in jednostki}
        for klucz in sorted(widziane - znane):
            ile = sum(1 for j in jednostki if (j.get("grupa") or "") == klucz)
            bledy.append(
                f"{apka}: eksport ma grupę {klucz!r} ({ile} haseł), "
                f"której TEMATY nie zna — te hasła nie stanęłyby na żadnej stronie")

    # 18. Powiązanie między tematami musi mieć dokąd prowadzić.
    #
    #     `powiazane` wypisuje się z ręki, więc literówka w kluczu nie ma jak
    #     wyjść inaczej: strona po prostu nie pokazuje mostu i wygląda dokładnie
    #     tak, jak wyglądała przedtem. Uwaga, nie błąd — cel przestaje być żywy
    #     także wtedy, gdy siostra chwilowo nie ma eksportu, a to stan roboczy.
    zywe_b = tematy_zywe(apki, eksporty)
    klucze_zywe = {t["klucz"]: (t, e_) for t, _, e_ in zywe_b}
    for temat in TEMATY:
        zrodla = [(temat["klucz"], temat)]
        zrodla += [("%s/%s" % (temat["klucz"], g["grupa"]), g)
                   for g in temat.get("grupy", ())]
        for skad, wpis in zrodla:
            for cel in wpis.get("powiazane", ()):
                para = klucze_zywe.get(cel["klucz"])
                if para is None:
                    uwagi.append(f"{skad}: powiązanie wskazuje temat "
                                 f"{cel['klucz']!r}, którego nie ma wśród żywych")
                    continue
                if cel.get("grupa") and not any(
                        g["grupa"] == cel["grupa"]
                        for g in grupy_zywe(para[0], para[1])):
                    uwagi.append(f"{skad}: powiązanie wskazuje grupę "
                                 f"{cel['grupa']!r} tematu {cel['klucz']!r}, "
                                 f"której nie ma wśród żywych")

    # 19. Które sekcje stoją jeszcze na wspólnym ogonie opisu.
    #
    #     Opis jest tym, co wyszukiwarka pokazuje pod tytułem, a domyślny ogon jest
    #     jeden dla wszystkich sekcji witryny. To nie jest wada wytworu, więc nie
    #     błąd — ale dług policzony, a nie pamiętany, bo pamiętany nie wraca.
    bez_opisu = []
    for temat in TEMATY:
        eksport = eksporty.get(temat["apka"])
        if not eksport or eksport.get("schemaVersion") != EKSPORT_SCHEMA:
            continue
        for g in temat.get("grupy", ()):
            if not jednostki_tematu(eksport, temat, g):
                continue
            klucze = ("grupa_%s_%s_opis" % (eksport.get("apka", ""), g["grupa"]),
                      "grupa_%s_opis" % g["grupa"])
            if not all(any(NAPISY[jezyk].get(k) for k in klucze) for jezyk in JEZYKI):
                bez_opisu.append("%s/%s" % (temat["klucz"], g["grupa"]))
    if bez_opisu:
        uwagi.append("sekcje bez własnego opisu w głowie (%d z %d): %s"
                     % (len(bez_opisu),
                        sum(len(grupy_zywe(t, e_)) for t, _, e_ in zywe_b),
                        ", ".join(bez_opisu)))

    # 20. Aplikacja zapowiedziana ma być kartą, a nie stroną.
    #
    #     Bramka na obie strony tej granicy. **W dół:** zapowiedziana nie może mieć
    #     strony produktowej ani wpisu w mapie witryny — sześć stron po jednym zdaniu
    #     to cienka treść, a nie obecność w wyszukiwarce, i dokładnie ten ruch odrzucono
    #     świadomie przy stronach long-tail. **W górę:** musi mieć nazwę i podtytuł
    #     w obu językach oraz ikonę, bo karta bez nich byłaby pustym miejscem.
    #
    #     Nazwa i podtytuł muszą być **unikalne wobec dziesiątki** z tego samego powodu
    #     co w bramce 5: dwie karty o tym samym napisie na jednej stronie są wadą, a nie
    #     dwiema aplikacjami.
    adresy_stron = set(pliki)
    for z in zapowiedziane:
        for jezyk in JEZYKI:
            strona_z = f"apps/{z['slug']}/index.html" if jezyk == "pl" \
                else f"en/apps/{z['slug']}/index.html"
            if strona_z in adresy_stron:
                bledy.append(f"{z['slug']}: zapowiedziana aplikacja ma stronę produktową "
                             f"{strona_z} — zapowiedź jest kartą, nie stroną")
            t = z["teksty"].get(jezyk) or {}
            for pole in ("nazwa", "podtytul"):
                if not (t.get(pole) or "").strip():
                    bledy.append(f"{z['slug']} {jezyk}: zapowiedź bez pola {pole}")
        zrodlo_ikony = z["repoSciezka"] / z["ikona"]
        if not zrodlo_ikony.exists():
            bledy.append(f"{z['slug']}: brak ikony {zrodlo_ikony}")

    wszystkie_napisy = {}
    for a_ in list(apki) + list(zapowiedziane):
        for jezyk in JEZYKI:
            t = a_["teksty"][jezyk]
            for pole in ("nazwa", "podtytul"):
                klucz = (jezyk, pole, (t.get(pole) or "").strip().lower())
                if not klucz[2]:
                    continue
                if klucz in wszystkie_napisy:
                    bledy.append(f"{a_['slug']} {jezyk}: {pole} „{t[pole]}” powtarza "
                                 f"{wszystkie_napisy[klucz]}")
                wszystkie_napisy[klucz] = a_["slug"]

    # 21. „Co dalej" pyta, a nie obiecuje — i mówi to w obu językach.
    #
    #     Bramka na trzy rzeczy naraz, bo każda z nich osobno wygląda niewinnie:
    #
    #     **Strona istnieje w obu językach i ma wejście.** Strona bez wejścia jest
    #     stroną, której nie ma — 09.09.2026 stało tak sześćdziesiąt dziewięć dokumentów
    #     prawnych naraz.
    #
    #     **Adres zwrotny zgadza się ze stałą.** Literówka w `mailto:` daje stronę, która
    #     wygląda poprawnie i **cicho gubi każdą odpowiedź** — a odpowiedzi są tu jedynym
    #     licznikiem, jaki ta witryna ma ([poz. 295]: „kanał TAK, publiczny licznik NIE").
    #
    #     **Treść nie niesie daty, progu ani słowa „wkrótce".** Próg „tysiąc i robię" jest
    #     warunkiem wewnętrznym z §6 `ANDROID_KIERUNEK.md`; wypisany publicznie staje się
    #     obietnicą. „Wkrótce" znaczy na tej witrynie „złożona, czeka na recenzję Apple",
    #     więc użyte tutaj rozmyłoby jedyny stan, który dziś coś znaczy.
    zakazane = re.compile(r"wkrótce|\bsoon\b|\b(19|20)\d\d\b|\b\d{3,}\b", re.IGNORECASE)
    for jezyk in JEZYKI:
        adres = "co-dalej/index.html" if jezyk == "pl" else "en/whats-next/index.html"
        tresc_strony = pliki.get(adres)
        if not tresc_strony:
            bledy.append(f"„Co dalej” {jezyk}: brak strony {adres}")
            continue
        klucze = ["dalej_tytul", "dalej_lead", "dalej_napisz", "dalej_bez_licznika"]
        for os_ in ("android", "jezyki", "szostka", "otwarte"):
            klucze += [f"dalej_{os_}", f"dalej_{os_}_naglowek"]
        for klucz in klucze:
            if not (NAPISY[jezyk].get(klucz) or "").strip():
                bledy.append(f"„Co dalej” {jezyk}: pusty napis {klucz}")
        # Adres bierze się z MANIFESTU, a `ADRES_ZWROTNY` jest drugą, niezależną prawdą.
        # Porównanie strony ze stałą, z której ta strona powstała, mierzyłoby własne
        # wejście i nie zapaliłoby się nigdy — zmierzone mutacją 16.09.2026.
        if manifest["kontaktOgolny"] != ADRES_ZWROTNY:
            bledy.append(f"adres zwrotny rozjechał się: manifest ma "
                         f"„{manifest['kontaktOgolny']}”, generator „{ADRES_ZWROTNY}”")
        for temat in TEMATY_MAILA[jezyk].values():
            oczekiwany = f"mailto:{ADRES_ZWROTNY}?subject={urllib.parse.quote(temat)}"
            if oczekiwany not in tresc_strony:
                bledy.append(f"„Co dalej” {jezyk}: brak odnośnika o temacie „{temat}”")
        # Mierzy się **treść**, a nie cały plik: `<style>` jest wpisany w stronę i niesie
        # dziesiątki liczb, więc sito puszczone na całości łapie CSS zamiast obietnicy.
        # Zmierzone przy pierwszym przebiegu tej bramki — zapaliła się na „131315”.
        srodek = re.search(r"<main\b[^>]*>(.*?)</main>", tresc_strony, re.S)
        widoczny = re.sub(r"<[^>]+>", " ", srodek.group(1) if srodek else "")
        trafienie = zakazane.search(widoczny)
        if trafienie:
            bledy.append(f"„Co dalej” {jezyk}: treść niesie „{trafienie.group(0)}” — "
                         f"ta strona nie podaje dat, progów ani terminów")
        # Wejście z każdej innej strony. Liczone na WYTWORZE, nie na wywołaniu `stopka()`:
        # parametr można ustawić i nie użyć, a link albo w HTML-u stoi, albo nie.
        cel = "co-dalej/" if jezyk == "pl" else "en/whats-next/"
        bez_wejscia = [a for a, t in pliki.items()
                       if a.endswith(".html") and a not in (adres, "404.html")
                       and f'<html lang="{NAPISY[jezyk]["html_lang"]}">' in t
                       and cel not in t]
        if bez_wejscia:
            bledy.append(f"„Co dalej” {jezyk}: {len(bez_wejscia)} stron bez wejścia "
                         f"w stopce, m.in. {bez_wejscia[0]}")

    # 25. Wydawca i granice linkowania — [poz. 779], plus czystość nowego wyglądu.
    #
    #     Liczone na WYTWORZE: każda strona HTML witryny (poza przekierowaniami, które
    #     nie mają stopki z rozmysłu — mają przenieść, nie zatrzymać) niesie link do
    #     Aseity, a **żadna** nie niesie cwicz.to — decyzja Jakuba z 26.10.2026,
    #     linkowanie w jedną stronę. Do tego wygląd 2.0 nie wciąga niczego z zewnątrz:
    #     makiety ładowały Google Fonts i skrypty, a ta witryna ma zero obcych zasobów.
    wydawca_url = manifest["wydawca"]["url"]
    for adres_, tresc in pliki.items():
        if not adres_.endswith(".html"):
            continue
        if "cwicz.to" in tresc:
            bledy.append(f"{adres_}: link do cwicz.to — rodzina JP linkuje tylko do Aseity")
        if re.search(r'<script\b[^>]*\bsrc=|fonts\.googleapis|fonts\.gstatic|<link[^>]+rel="stylesheet"', tresc):
            bledy.append(f"{adres_}: zewnętrzny zasób (skrypt, font albo arkusz)")
        if 'http-equiv="refresh"' in tresc:
            continue
        if not any(f'href="{u}"' in tresc for u in wydawca_url.values()):
            bledy.append(f"{adres_}: brak linku do wydawcy ({wydawca_url['pl']})")
    # 26. Kontrast białego tekstu na paśmie apki (audyt 26.10.2026, WEB-03). Biel
    #     z alfą .88–.92 i znacznik na tle bieli .18 schodziły do 3,4–4,3:1 w dziewięciu
    #     paletach z dziesięciu. Liczymy WCAG z `wyglad.json` (jasny i ciemny motyw każdej
    #     palety, także zapowiedzianych) i pilnujemy, żeby biel z alfą nie wróciła do CSS.
    for slug, paleta in json.loads((KORZEN / "Tools" / "wyglad.json").read_text(encoding="utf-8"))["apki"].items():
        for tryb, pasmo in paleta["band"].items():
            for nazwa, tlo in (("pasmo", pasmo), ("znacznik na paśmie", przyciemnij(pasmo, .8))):
                if (k := kontrast_wcag("#ffffff", tlo)) < 4.5:
                    bledy.append(f"wygląd {slug} {tryb}: biel na tle „{nazwa}” {tlo} ma {k:.2f}:1 (< 4,5:1)")
    if biel_z_alfa := re.findall(r"(?<!background: )(?<!shadow: )color: rgb\(255 255 255 / \.\d+\)", STYL):
        bledy.append(f"CSS: tekst biały z przezroczystością ({len(biel_z_alfa)}×) — na paśmie daje < 4,5:1")

    # 27. Liczebnik we wstępie grupy = liczba haseł, które ta grupa pokazuje (audyt
    #     26.10.2026, JPN-14: „piętnaście ról” nad czternastoma, „osiem słów” nad
    #     dziewięcioma). Liczebnik zostaje pisany ręcznie, bo niesie odmianę rzeczownika
    #     („dwa skróty”, „pięć skrótów”); bramka porównuje go z eksportem. „pary/pairs”
    #     liczą się podwójnie.
    eksporty_ = wczytaj_eksporty(apki)
    for temat in TEMATY:
        eksport = eksporty_.get(temat.get("apka"))
        if not eksport:
            continue
        for grupa in grupy_zywe(temat, eksport):
            ile = len(jednostki_tematu(eksport, temat, grupa))
            for jezyk in JEZYKI:
                n_ = NAPISY[jezyk]
                opis = (n_.get("grupa_%s_%s_opis" % (eksport.get("apka", ""), grupa["grupa"]))
                        or n_.get("grupa_%s_opis" % grupa["grupa"]))
                if not opis:
                    continue
                trafienie = re.search(r"(?<![\w-])(%s)\s+(\w+)" % "|".join(
                    sorted(LICZEBNIKI[jezyk], key=len, reverse=True)), opis, re.I)
                if not trafienie:
                    continue
                liczba = LICZEBNIKI[jezyk][trafienie.group(1).lower()]
                if trafienie.group(2).lower() in ("pary", "par", "pairs", "pair"):
                    liczba *= 2
                if liczba != ile:
                    bledy.append(f"{temat['klucz']}/{grupa['grupa']} {jezyk}: wstęp mówi "
                                 f"„{trafienie.group(0)}”, a grupa ma {ile} haseł")

    stan_wygladu = wyglad_swiezosc()
    if stan_wygladu:
        uwagi.append(f"wygląd: kopia z japanese-ui nieaktualna ({stan_wygladu}) — "
                     f"python3 Tools/wyglad-z-ui.py --wykonaj")

    # 22. Jawny blok `sklepy` nie rozjeżdża się z polami, które czyta reszta rodziny.
    #
    #     Dopóki aplikacja stoi w jednym sklepie, `sklepy` wyprowadza się z `appId`
    #     i `wSklepie` i **żadna wartość nie jest zapisana dwa razy** — bramka nie ma
    #     wtedy czego pilnować i słusznie milczy.
    #
    #     Blok jawny pojawia się dopiero przy drugim sklepie i **od tego momentu dwie
    #     prawdy o iOS istnieją obok siebie**. `appId` czyta jeszcze `stan-rodziny.py`
    #     i `asc-marketing-url.py`, a `wSklepie` — `japanese-tools/lib/rodzina.py`;
    #     rozjazd między manifestem a blokiem byłby wadą widoczną dopiero po stronie
    #     Apple, czyli najpóźniej jak się da.
    for a_ in apki:
        jawne = a_.get("sklepy")
        if not jawne or "ios" not in jawne:
            continue
        if jawne["ios"].get("id") != a_.get("appId"):
            bledy.append(f"{a_['slug']}: sklepy.ios.id „{jawne['ios'].get('id')}” "
                         f"rozjeżdża się z appId „{a_.get('appId')}”")
        if (jawne["ios"].get("stan") == "w-sklepie") != bool(a_.get("wSklepie")):
            bledy.append(f"{a_['slug']}: sklepy.ios.stan „{jawne['ios'].get('stan')}” "
                         f"rozjeżdża się z wSklepie={a_.get('wSklepie')}")
        for platforma, wpis in jawne.items():
            if platforma not in PLATFORMY:
                bledy.append(f"{a_['slug']}: nieznana platforma „{platforma}” w sklepy")
            elif wpis.get("stan") not in ("brak", "zlozona", "w-sklepie"):
                bledy.append(f"{a_['slug']} {platforma}: nieznany stan „{wpis.get('stan')}”")

    # 23. Ikonka platformy stoi dokładnie tam, gdzie ma, i tyle razy, ile ma.
    #
    #     Liczona na WYTWORZE i porównywana z `sklepy()` — jedynym miejscem, które wie
    #     o sklepach. Bramka, która liczyłaby manifest na własną rękę, byłaby drugą
    #     prawdą o tym samym i rozjechałaby się z pierwszą w dniu portu.
    #
    #     Niezmiennik strony produktowej jest **liczbowy, nie wpisany**: blok sklepu
    #     stoi na niej DWA razy (nad opisem i pod nim, bo opis ma 2200–4100 znaków),
    #     więc „ma być jedna ikonka" byłoby nieprawdą. Prawdą jest:
    #     `liczba opakowań × liczba platform == liczba przycisków sklepu`.
    #     Ten kształt przeżyje zarówno trzeci blok sklepu, jak i drugą platformę.
    oczekiwane = platformy_na_stronie(apki)
    mapy = {"index.html", "en/index.html"}
    for adres_, tresc in pliki.items():
        if not adres_.endswith(".html"):
            continue
        opakowan = tresc.count('class="platformy"')
        czytnikow = tresc.count('class="czytnik"')
        per_platforma = {p: tresc.count(f'data-platforma="{p}"') for p in PLATFORMY}
        if adres_ in mapy:
            for p, ile in oczekiwane.items():
                if per_platforma[p] != ile:
                    bledy.append(f"{adres_}: ikonek platformy „{p}” jest {per_platforma[p]}, "
                                 f"a aplikacji stojących w tym sklepie {ile}")
            if opakowan != sum(1 for a_ in apki if w_sklepie(a_)):
                bledy.append(f"{adres_}: opakowań ikonek {opakowan}, a aplikacji w sklepie "
                             f"{sum(1 for a_ in apki if w_sklepie(a_))} — po jednym na kartę")
        elif re.search(r'rel="canonical" href="[^"]*/(en/)?apps/[^"]+"', tresc):
            # Rozpoznanie po ADRESIE KANONICZNYM, nie po ścieżce i nie po kształcie.
            #
            # Po ścieżce — bo `kuzushi/index.html` to stara strona produktowa leżąca
            # w korzeniu; dopasowanie do `apps/` wzięłoby ją za wyciek.
            #
            # Po kształcie („ma przycisk sklepu") — bo **strona tematyczna ma dokładnie
            # ten sam kształt**: też niesie blok sklepu z przyciskiem. Pierwsza wersja
            # tej bramki rozpoznawała właśnie tak i kontrpróba B (ikonka wstawiona na
            # stronę tematyczną) przeszła przez nią NA ZIELONO. Złapane przebiegiem,
            # nie czytaniem — i to jest cały powód, dla którego kontrpróby idą przed
            # commitem, a nie po nim.
            # Porównanie WEWNĄTRZ każdego bloku sklepu, nie sumami na stronie.
            #
            # Suma przepuszczała stan „zero ikonek": warunek zaczynał się od
            # `if opakowan`, więc strona bez ani jednej ikonki przechodziła cicho —
            # złapane kontrpróbą E (ikonka tylko po polsku), nie czytaniem kodu.
            # Blok sklepu stoi na stronie produktowej dwa razy i **każdy** ma nieść
            # tyle znaków, ile ma przycisków.
            for blok in re.findall(r'<p class="sklep">.*?</p>', tresc, re.S):
                przyciskow = blok.count('class="przycisk"')
                znakow = sum(blok.count(f'data-platforma="{p}"') for p in PLATFORMY)
                if przyciskow != znakow:
                    bledy.append(f"{adres_}: blok sklepu ma {przyciskow} przycisków "
                                 f"i {znakow} ikonek platformy — po jednej na przycisk")
        elif opakowan:
            # Wyciek. Ikonka ma stać na mapie rodziny i na stronie produktowej —
            # nigdzie indziej. Strona tematyczna ma kartę apki świadomie uboższą,
            # a karta zapowiedzianej aplikacji nie ma platformy, bo nie ma aplikacji.
            bledy.append(f"{adres_}: ikonka platformy poza mapą rodziny i stroną "
                         f"produktową ({opakowan})")
        if czytnikow != sum(per_platforma.values()):
            bledy.append(f"{adres_}: ikonek platformy {sum(per_platforma.values())}, "
                         f"a nazw dla czytnika ekranu {czytnikow} — ikona bez tekstu "
                         f"jest dla czytnika niewidzialna")

    # Nota licencyjna robota Androida: wymagana przez CC BY 3.0 i tylko tam, gdzie
    # robot faktycznie stanął. Dziś żadna apka nie stoi na Play, więc ta bramka jest
    # bezczynna — stoi po to, żeby dzień portu nie wypuścił znaku bez adnotacji.
    if ZNAKI_PLATFORM == "logo":
        for adres_, tresc in pliki.items():
            if adres_.endswith(".html") and tresc.count('data-platforma="android"'):
                jezyk_ = "pl" if '<html lang="pl">' in tresc else "en"
                if NAPISY[jezyk_]["android_cc_by"][:40] not in tresc:
                    bledy.append(f"{adres_}: stoi znak Androida bez noty CC BY — "
                                 f"licencja znaku jej WYMAGA")

    # 24. Wyjście do sklepu mówi prawdę o darmowym zakresie i o kampanii [poz. 691].
    #
    #     (a) Liczba w `darmowe_<slug>` („22 liczniki") jest twierdzeniem o materiale,
    #     więc musi się zgadzać z liczbą haseł eksportu tej apki — eksport to
    #     dokładnie darmowe i przejrzane hasła. Napis bez liczby nie ma czego pilnować.
    #     (b) Gdy `TOKEN_DOSTAWCY` jest ustawiony, każdy klikalny link do App Store
    #     (strony tematyczne i produktowe) niesie `ct=` — kampania liczona w połowie
    #     stron byłaby liczbą o czymś innym, niż się wydaje. JSON-LD zostaje czysty.
    for jezyk_ in JEZYKI:
        for klucz, napis in NAPISY[jezyk_].items():
            if not klucz.startswith("darmowe_") or not isinstance(napis, str):
                continue
            slug = klucz[len("darmowe_"):]
            ile = re.findall(r"\b(\d{2,})\b", napis)
            eksport = eksporty.get(slug)
            if ile and eksport and int(ile[0]) != len(eksport.get("jednostki", [])):
                bledy.append(f"NAPISY[{jezyk_}][{klucz}]: obiecuje {ile[0]}, a eksport "
                             f"{slug} ma {len(eksport['jednostki'])} haseł")
    if TOKEN_DOSTAWCY:
        for adres_, tresc in pliki.items():
            if adres_.endswith(".html"):
                for link in re.findall(r'href="(https://apps\.apple\.com/[^"]+)"', tresc):
                    if "ct=" not in link:
                        bledy.append(f"{adres_}: link do sklepu bez ct= mimo tokenu kampanii")

    return bledy, uwagi


SKLEPY = ("pl", "us", "gb", "de", "jp")


def _numer_wersji(tekst):
    """`1.2.0` → `(1, 2, 0)`. Porównanie napisami dałoby `1.10.0 < 1.2.0`."""
    czlony = []
    for czlon in str(tekst).split("."):
        try:
            czlony.append(int(czlon))
        except ValueError:
            czlony.append(0)
    return tuple(czlony)


def sprawdz_sklep(apki):
    """Porównuje manifest z tym, co App Store oddaje publicznie. Wymaga sieci.

    **Pyta pięć witryn sklepu, nie jedną, i to jest naprawa z pomiaru.** 09.09.2026
    Kifuku po wydaniu wracało z `pl` jako `resultCount: 0`, a z `us`, `gb`, `de`
    i `jp` jako `1.0.0` wydane o 10:05 UTC — przy czym `apps.apple.com/pl/app/id…`
    oddawało `200`. Czyli aplikacja **była** dostępna w Polsce, a spóźniał się indeks
    wyszukiwania jednej witryny. Pytanie o samo `pl` kazałoby wtedy trzymać na stronie
    „wkrótce w App Store" nad aplikacją, którą dało się kupić.

    Obecna w którejkolwiek witrynie znaczy obecna. Nazwę bierzemy z pierwszej, która
    odpowiedziała — jest ta sama we wszystkich, bo to jedno pole w App Store Connect.
    """
    rozjazdy = []
    for a in apki:
        dane = {"resultCount": 0}
        # **Wersje zbieramy ze WSZYSTKICH witryn, nie z pierwszej — [poz. 356].**
        # Pętla niżej przerywa na pierwszej odpowiadającej i to jest poprawne dla
        # pytania „czy aplikacja jest": obecna w którejkolwiek znaczy obecna.
        # Dla pytania „która wersja" ten sam skrót daje FAŁSZ, i to zmierzony:
        # 18.09.2026 Shindan oddawał `1.1.2` z `pl` i `1.2.0` z `us`, `gb`, `de`
        # i `jp` — indeks polskiej witryny spóźniał się o dobę. Porównanie z samym
        # `pl` zapaliłoby czerwień nad poprawnym manifestem albo zieleń nad złym,
        # zależnie od tego, w którą stronę akurat kłamie indeks.
        wersje = {}
        for kraj in SKLEPY:
            adres = f"https://itunes.apple.com/lookup?id={a['appId']}&country={kraj}"
            try:
                with urllib.request.urlopen(adres, timeout=20) as odpowiedz:
                    odczyt = json.loads(odpowiedz.read().decode())
            except (urllib.error.URLError, json.JSONDecodeError):
                continue
            if odczyt["resultCount"] > 0:
                if dane["resultCount"] == 0:
                    dane = odczyt
                wersja_sklepu = odczyt["results"][0].get("version")
                if wersja_sklepu:
                    wersje[kraj] = wersja_sklepu
        zywa = dane["resultCount"] > 0
        if zywa != a["wSklepie"]:
            rozjazdy.append(f"{a['slug']}: manifest mówi wSklepie={a['wSklepie']}, "
                            f"App Store mówi {zywa}")
        if zywa:
            nazwa = dane["results"][0]["trackName"]
            if nazwa != a["teksty"]["en"]["nazwa"] and nazwa != a["teksty"]["pl"]["nazwa"]:
                rozjazdy.append(f"{a['slug']}: w sklepie „{nazwa}”, w repo "
                                f"„{a['teksty']['pl']['nazwa']}” / „{a['teksty']['en']['nazwa']}”")
            # **Numer wersji — dołożone 18.09.2026, [poz. 356].**
            #
            # Do tego dnia ta bramka porównywała OBECNOŚĆ i NAZWĘ, i nic więcej.
            # Zdanie „App Store: 0 rozjazdów na 10 aplikacji" czytało się jak
            # „manifest zgadza się ze sklepem", a pole `wersja` — to, po którym
            # strona wybiera znacznik `sklep/<wersja>` i którego dotyczy cała
            # [poz. 324] — nie było porównywane z niczym. Zmierzone tego dnia:
            # Shindan stał w manifeście na 1.1.2 przy 1.2.0 w czterech witrynach,
            # a bramka świeciła zielono.
            #
            # **Czerwień zapala się tylko wtedy, gdy manifest jest STARSZY** od
            # najnowszej wersji widzianej w którejkolwiek witrynie. Kierunek jest
            # tu treścią: manifest starszy znaczy, że strona reklamuje wydanie,
            # którego już nie ma; manifest nowszy zdarza się w trakcie rozjazdu
            # indeksów i mija sam, więc jest uwagą, nie błędem.
            najnowsza = max(wersje.values(), key=_numer_wersji, default=None)
            if najnowsza and a.get("wersja"):
                moja, ich = _numer_wersji(a["wersja"]), _numer_wersji(najnowsza)
                gdzie = ", ".join(f"{k}={w}" for k, w in sorted(wersje.items()))
                if moja < ich:
                    rozjazdy.append(
                        f"{a['slug']}: manifest mówi wersja={a['wersja']}, a w sklepie "
                        f"stoi {najnowsza} — strona reklamuje wydanie, którego już nie ma "
                        f"({gdzie})")
            # **Opis — dołożone 27.10.2026 (audyt witryny, OFR-01).** Strona pisze pod
            # opisem „tekst karty App Store dla wersji X”; do tego dnia pisała „ten sam
            # plik”, a cztery karty mówiły już co innego. Porównanie po zdjęciu białych
            # znaków, w sklepie właściwym dla języka.
            for jezyk, (kraj, lang) in (("pl", ("pl", "pl_pl")), ("en", ("us", "en_us"))):
                adres = f"https://itunes.apple.com/lookup?id={a['appId']}&country={kraj}&lang={lang}"
                try:
                    with urllib.request.urlopen(adres, timeout=20) as odpowiedz:
                        wynik_ = json.loads(odpowiedz.read().decode())["results"]
                except (urllib.error.URLError, json.JSONDecodeError, KeyError):
                    rozjazdy.append(f"{a['slug']} {jezyk}: opisu NIE SPRAWDZIŁEM (lookup {kraj}/{lang})")
                    continue
                sklepowy = re.sub(r"\s+", "", (wynik_[0].get("description") if wynik_ else "") or "")
                if sklepowy != re.sub(r"\s+", "", a["teksty"][jezyk]["opis"]):
                    rozjazdy.append(f"{a['slug']} {jezyk}: opis na stronie ({a['stanOpisu']}) ≠ karta "
                                    f"App Store — jp-grammar/Tools/synchronizuj-sklep.py zakłada sklep-opis/<wersja>")
                elif moja > ich:
                    print(f"  uwaga  {a['slug']}: manifest {a['wersja']} wyprzedza sklep "
                          f"({gdzie}) — jeśli wydanie właśnie wychodzi, mija samo")
    return rozjazdy


# ---------------------------------------------------------------- przebieg

def zbuduj(apki, manifest, zapowiedziane=()):
    pliki = {}
    daty = {}
    # Liczone raz i przed pętlą, bo potrzebuje tego i strona tematyczna, i podstrona
    # produktowa — ta druga po to, żeby wyjście na temat stało obok opisu aplikacji,
    # a nie tylko w stopce.
    zywe = tematy_zywe(apki, wczytaj_eksporty(apki))
    # Wszystkie tematy apki, nie ostatni: Joshi ma dwa (partykuły i mylące pary),
    # a słownik `apka → temat` zostawiał na jego stronie tylko drugi.
    tematy_apki = {}
    for temat, _, eksport in zywe:
        tematy_apki.setdefault(temat["apka"], []).append((temat, eksport))
    for jezyk in JEZYKI:
        adres, tresc = mapa_rodziny(apki, jezyk, manifest, zywe, zapowiedziane)
        pliki[adres] = tresc
        daty[adres] = max(a["data"] for a in apki)
        adres, tresc = spis_dokumentow(apki, jezyk, manifest)
        pliki[adres] = tresc
        daty[adres] = max(a["data"] for a in apki)
        adres, tresc = strona_autora(apki, jezyk, manifest)
        pliki[adres] = tresc
        daty[adres] = max(a["data"] for a in apki)
        adres, tresc = strona_co_dalej(jezyk, manifest, zapowiedziane)
        pliki[adres] = tresc
        daty[adres] = max(a["data"] for a in apki)
        for a in apki:
            adres, tresc = podstrona(a, jezyk, manifest, apki,
                                     tematy=tematy_apki.get(a["slug"], ()))
            pliki[adres] = tresc
            daty[adres] = a["data"]

    # Strony tematyczne. Powstają tylko dla aplikacji, które mają eksport przejrzanej
    # treści — reszta po prostu nie dostaje strony i **to nie jest błąd**, tylko stan
    # roboczy: eksport dopisuje agent biorący repozytorium swojej apki, tak jak przy
    # wydaniach. `daty` muszą dostać wpis razem z plikiem, bo mapa witryny czyta je
    # słownikiem i przy braku wywala `KeyError`, a nie ostrzeżenie.
    for jezyk in JEZYKI:
        for temat, a, eksport in zywe:
            data_eksportu = data_zrodla(a["repoSciezka"], EKSPORT_PLIK)
            if temat.get("grupy"):
                adres, tresc = rozdroze_tematu(temat, a, eksport, jezyk, manifest)
                pliki[adres] = tresc
                daty[adres] = data_eksportu
                for grupa in grupy_zywe(temat, eksport):
                    adres, tresc = strona_tematu(temat, a, eksport, jezyk, manifest,
                                                 apki, zywe, grupa)
                    pliki[adres] = tresc
                    daty[adres] = data_eksportu
                continue
            adres, tresc = strona_tematu(temat, a, eksport, jezyk, manifest,
                                         apki, zywe)
            pliki[adres] = tresc
            daty[adres] = data_eksportu
        if zywe:
            adres, tresc = rozdroze_nauki(zywe, jezyk, manifest, apki)
            pliki[adres] = tresc
            daty[adres] = max(daty[sciezki_tematu(t, jezyk)[0]] for t, _, _ in zywe)

    # Adres historyczny: `kuzushi/index.html` jest wpisany w App Store Connect jako
    # Marketing URL i był jedyną stroną produktową w tym repozytorium. Zostaje żywy,
    # po angielsku (bo `primaryLocale` Kuzushi to `en-US`) i wskazuje kanonicznie na
    # nową podstronę — przekierowania GitHub Pages nie umie, a zmiana pola w ASC jest
    # decyzją do podjęcia przy najbliższym wydaniu, nie przy generowaniu stron.
    for a in apki:
        if not a.get("adresHistoryczny"):
            continue
        adres, tresc = podstrona(a, "en", manifest, apki,
                                 kanoniczny=sciezki(a["slug"], "en")[0],
                                 sciezka=a["adresHistoryczny"], glebokosc=1)
        pliki[adres] = tresc

    # Zdjęte adresy tematów — **po stronach tematycznych**, bo czytają ich adresy.
    for jezyk in JEZYKI:
        for wpis in PRZEKIEROWANIA:
            adres, tresc = strona_przekierowania(wpis, jezyk, manifest)
            pliki[adres] = tresc

    pliki["robots.txt"] = robots(manifest)
    pliki["llms.txt"] = llms_txt(apki, manifest, zywe, zapowiedziane)
    pliki["404.html"] = strona_404(apki, manifest, zywe)
    pliki["README.md"] = readme(apki, manifest,
                                (KORZEN / "README.md").read_text(encoding="utf-8"))
    pliki["sitemap.xml"] = sitemap(
        sorted((a, daty[a]) for a in pliki
               if a.endswith(".html") and a not in poza_mapa(apki)),
        manifest)
    return pliki


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--sprawdz", action="store_true", help="tylko bramki, bez zapisu")
    parser.add_argument("--powtarzalnie", action="store_true",
                        help="generuje dwa razy i porównuje wynik bajt w bajt")
    parser.add_argument("--zrzuty", action="store_true",
                        help="wciąga kadry sklepowe z repozytoriów aplikacji do assets/zrzuty/")
    parser.add_argument("--apka", action="append", metavar="SLUG",
                        help="z --zrzuty: tylko te apki (drzewa sióstr niosą kadry NIEWYDANYCH "
                             "wersji, więc import całej rodziny wciągnąłby cudze przyszłe ekrany)")
    parser.add_argument("--sprawdz-sklep", action="store_true",
                        help="porównuje manifest z App Store (wymaga sieci)")
    args = parser.parse_args()

    manifest = wczytaj_manifest()
    apki = zbierz(manifest)
    zapowiedziane = zbierz_zapowiedziane(manifest)

    if args.sprawdz_sklep:
        rozjazdy = sprawdz_sklep(apki)
        for r in rozjazdy:
            print("  ⚠", r)
        print(f"App Store: {len(rozjazdy)} rozjazdów na {len(apki)} aplikacji")
        return 1 if rozjazdy else 0

    if args.zrzuty:
        # `--zrzuty --sprawdz` to przebieg próbny: kasowanie plików jest
        # nieodwracalne, a §21.T mówi, że takie narzędzie ma mieć tryb próbny.
        wybrane = [x for x in apki if not args.apka or x["slug"] in args.apka]
        if args.apka and len(wybrane) != len(set(args.apka)):
            raise SystemExit(f"--apka: nie znam {sorted(set(args.apka) - {x['slug'] for x in apki})}")
        zrobione, brakujace, usuniete = importuj_zrzuty(wybrane, manifest,
                                                        zapisuj=not args.sprawdz)
        czasownik = "do przeskalowania" if args.sprawdz else "przeskalowanych"
        print(f"zrzuty: {len(zrobione)} {czasownik}")
        for u in usuniete:
            print(f"  − {'do usunięcia' if args.sprawdz else 'usunięty'} (nie ma go w źródle): {u}")
        for b in brakujace:
            print(f"  ⚠ brak kadrów: {b}")
        if args.sprawdz:
            print("to był przebieg próbny — nic nie zapisano ani nie skasowano")
        else:
            print("teraz puść generator bez flagi, żeby galerie weszły na strony")
        return 0

    pliki = zbuduj(apki, manifest, zapowiedziane)

    if args.powtarzalnie:
        drugie = zbuduj(zbierz(manifest), manifest, zbierz_zapowiedziane(manifest))
        rozne = [a for a in pliki if pliki[a] != drugie.get(a)]
        print("powtarzalność:", "ten sam wynik bit w bit" if not rozne else f"ROZJAZD {rozne}")
        return 1 if rozne else 0

    bledy, uwagi = bramki(apki, pliki, manifest, zapowiedziane)
    for uwaga in uwagi:
        print("  ⚠", uwaga)
    if uwagi:
        print(f"rozjazd z kopiami źródłowymi: {len(uwagi)} — nazwane, nie blokujące")
    for blad in bledy:
        print("  ✗", blad)
    if bledy:
        print(f"bramki: {len(bledy)} błędów — nic nie zapisano")
        return 1

    zrobione_ikony = (ikony(list(apki) + list(zapowiedziane), zapisuj=not args.sprawdz)
                      + karty_og(apki, zapisuj=not args.sprawdz)
                      + karta_rodziny(zapisuj=not args.sprawdz)
                      + znak(zapisuj=not args.sprawdz))
    if args.sprawdz:
        print(f"bramki: zielone ({len(pliki)} plików, {len(apki)} aplikacji"
              + (f" + {len(zapowiedziane)} zapowiedzianych)" if zapowiedziane else ")"))
        if zrobione_ikony:
            print(f"  ikony do przeskalowania: {', '.join(zrobione_ikony)}")
        return 0

    zmienione = 0
    for adres, tresc in sorted(pliki.items()):
        cel = KORZEN / adres
        cel.parent.mkdir(parents=True, exist_ok=True)
        if cel.exists() and cel.read_text(encoding="utf-8") == tresc:
            continue
        cel.write_text(tresc, encoding="utf-8")
        zmienione += 1
    print(f"zapisane: {zmienione} z {len(pliki)} plików"
          + (f", ikony: {', '.join(zrobione_ikony)}" if zrobione_ikony else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
