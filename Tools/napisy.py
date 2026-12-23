#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Cały tekst własny witryny — jedna tablica, jeden plik.

Reguła brzmi: **treść stron pochodzi z tego, co przeszło przegląd, i nie jest
pisana od nowa.** Miarą, czy reguła trzyma, jest długość tej tablicy: wszystko,
co nie przyszło z metadanych sklepowych ani z dokumentu prawnego, musi tu stać
i dać się policzyć wzrokiem.

**Dlaczego osobny plik, a nie stała w generatorze.** Od 09.09.2026 w te same
napisy sięga drugie narzędzie — `glowy_dokumentow.py`, które dopisuje stopkę
nawigacyjną do dokumentów prawnych. Przepisanie do niego dwóch etykiet byłoby
najkrótszą drogą do tego, żeby tekst własny zaczął żyć w dwóch miejscach
i cicho się rozjechał, a tablica przestała być miarą czegokolwiek.
"""

# Cały tekst własny generatora. Trzymany w jednym miejscu z rozmysłem: przy stronach
# najłatwiej zsunąć się w pisanie zdań o aplikacjach obok ich opisów, a wtedy strona
# zaczyna obiecywać rzeczy, których nikt nie przejrzał. Jak długa jest ta tablica,
# tak dużo tekstu na stronach nie pochodzi ze sklepu.
NAPISY = {
    "pl": {
        "html_lang": "pl",
        # Witryna 2.0 (makiety W01/W02, 26.10.2026). Dymki mówi Kinako —
        # `jp-grammar/docs/GLOS_KINAKO.md`: pierwsza osoba, „ty”, bez rodzaju ucznia.
        "nav_aplikacje": "Aplikacje",
        "przycisk_poziom": "Sprawdź swój poziom",
        "przycisk_aplikacje": "Zobacz aplikacje",
        "start_naglowek": "Nie wiesz, od czego zacząć?",
        "start_krok_1": "Sprawdź poziom w Shindanie",
        "start_krok_2": "Potem aplikacja na to, co Cię blokuje: {apki}",
        "start_krok_3": "Reszta, kiedy przyjdzie pora",
        "start_podstawy": "Aplikacje zakładają, że czytasz hiraganę i katakanę.",
        "start_cele": {"kaname": "gramatyka", "katsuyokei": "odmiana", "joshi": "partykuły", "kazoekata": "liczniki"},
        "start_przycisk": "Test poziomu",
        "wybor_opis": "Każda aplikacja uczy jednej rzeczy. Kolor mówi, której.",
        "nauka_mapa_opis": "Strony z regułami, tabelami i przykładami. Za darmo i bez aplikacji.",
        "kinako_apka": "Jestem Kinako. Prowadzę Cię po tej witrynie.",
        "kinako_autor": "A ja jestem Kinako. Pokazuję Ci drogę po tej witrynie.",
        "kinako_dalej": "Napisz, czego ci brakuje. Każdy mail trafia do Jakuba.",
        "kinako_nauka": "Wszystko tu jest za darmo. Bez aplikacji też się nauczysz.",
        "kinako_404": "Tej strony tu nie ma. Wszystko, co jest, stoi niżej.",
        "fakty_naglowek": "W każdej aplikacji",
        "fakty": ["Bez konta", "Bez reklam", "Bez śledzenia", "Nauka i powtórki offline"],
        "cta_cwicz": "Ćwicz to w aplikacji {apka}",
        "dalej_chce": "Chcę ją pierwszą",
        "nauka_z_apki": "z aplikacji {apka}",
        "nauka_bez_stron": "Jeszcze bez własnych stron: {apki}.",
        # [poz. 779] — wydawca. Link tylko do Aseity, nigdy do cwicz.to.
        "wydawca_przed": "Autor i sprzedawca: {autor}. Współprowadzę też firmę",
        "autor_naglowek_wydawca": "Kto sprzedaje te aplikacje",
        "autor_wydawca": ("Aplikacje piszę i sprzedaję ja – w App Store stoją pod moim nazwiskiem. "
                         "Współprowadzę też firmę Aseity; na jej stronie są inne projekty."),
        # **Bez liczby aplikacji w tytule.** Do 13.09.2026 stało tu „w dziesięciu
        # aplikacjach" — liczba prawdziwa w dniu pisania i fałszywa od dnia, w którym
        # rodzina urosła. Tytuł strony głównej jest najdroższym napisem witryny
        # (wchodzi w `<title>`, w okruszek i w `WebSite.name`), więc ma mówić, CZYM
        # ta rodzina jest, a nie ile jej jest.
        "tytul_mapy": "Japoński w osobnych aplikacjach",
        # **Bez spójnika zamykającego listę.** Do 13.09.2026 kończyło się to zdanie
        # słowami „i onomatopeje" — i to „i" było całą wadą: spójnik zamykający
        # deklaruje komplet, więc lista musi być pełna. Nie była. Wyliczenie miało
        # dziewięć dziedzin przy dziesięciu aplikacjach: **wypadł Shindan**, a z nim
        # fraza „test poziomu", po której trafia tu ktoś, kto nie wie, od czego zacząć.
        # Ten sam błąd komentarz nad `tytul_mapy` naprawił już raz, o dwie linijki
        # wyżej — liczba prawdziwa w dniu pisania i fałszywa nazajutrz.
        # Lista bez klamry niesie frazy i nie obiecuje kompletu, więc jedenasta
        # aplikacja jej nie unieważni. To pole idzie w `meta description`,
        # `og:description` i na ekran — najdroższy napis tej witryny.
        "opis_mapy": "Aplikacje do nauki japońskiego, każda o jednej rzeczy: "
                     "gramatyka, kanji, odmiana, partykuły, keigo, akcent. "
                     "Jest też test poziomu, od którego można zacząć.",
        "naglowek_wyboru": "Którą aplikację wybrać",
        "naglowek_kart": "Wszystkie aplikacje",
        "w_sklepie": "App Store",
        # Drugi sklep. Napis istnieje, zanim stanie w nim pierwsza aplikacja —
        # inaczej [poz. 307] dokładałaby model i napisy w dwóch osobnych turach,
        # a ta druga wypadłaby w dniu wydania, czyli w najgorszym możliwym momencie.
        "w_sklepie_google": "Google Play",
        # Nagłówki nad galeriami. Stoją nad kadrami tylko wtedy, gdy platform jest
        # więcej niż jedna — przy jednej byłyby szumem nad rzeczą oczywistą.
        "urzadzenie_ios": "iPhone",
        "wymagania_ios": "iPhone · iOS {ios}+",
        "urzadzenie_android": "Android",
        # Nazwa systemu dla CZYTNIKA EKRANU przy ikonce platformy. Osobna od
        # `urzadzenie_*`, bo tamto jest nagłówkiem nad galerią („iPhone i iPad"),
        # a tu ma paść nazwa systemu w jednym słowie, w toku odczytu karty:
        # „Kaname: Gramatyka japońska, 要, iOS, Powtórki JLPT…".
        "platforma_ios": "iOS",
        "platforma_android": "Android",
        # Nota licencyjna robota Androida. Znak jest na CC BY 3.0 i adnotacji
        # WYMAGA — stoi w stopce tylko tych stron, na których robot naprawdę
        # się pojawił, bo nota nad stroną bez znaku jest szumem prawnym.
        "android_cc_by": "Znak robota Androida pochodzi z pracy udostępnionej przez "
                         "Google i użytej na warunkach licencji Creative Commons "
                         "Attribution 3.0. Android jest znakiem towarowym Google LLC.",
        "wkrotce": "Wkrótce w App Store",
        "wkrotce_opis": "Aplikacja czeka na recenzję Apple. Strona opisuje wersję złożoną do sklepu.",
        "przed_premiera": "przed premierą",
        "darmowa": "Aplikacja darmowa, z zakupem w środku",
        "wiecej": "Czytaj dalej",
        "naglowek_zrzutow": "Jak to wygląda",
        "naglowek_faq": "Częste pytania",
        "pytanie_wyboru": "Którą z tych aplikacji do nauki japońskiego wybrać?",
        "odpowiedz_wyboru": "Każda uczy jednej rzeczy i mierzy ją osobno:",
        "zrzut": "zrzut ekranu",
        "opis_naglowek": "Opis ze sklepu",
        "opis_stopka": "Powyższy opis to tekst karty aplikacji w App Store dla wersji {wersja}.",
        "powieksz_zrzut": "Powiększ zrzut ekranu: {podpis}",
        "dokumenty": "Dokumenty",
        "polityka": "Polityka prywatności",
        "warunki": "Warunki korzystania",
        "wsparcie": "Wsparcie",
        "kontakt": "Kontakt",
        "rodzina": "Pozostałe aplikacje",
        "wroc": "Wszystkie aplikacje",
        "inny_jezyk": "English",
        "spis_tytul": "Dokumenty aplikacji",
        "spis_opis": "Polityki prywatności, warunki korzystania i strony wsparcia "
                     "wszystkich aplikacji.",
        "spis_link": "Spis dokumentów",
        "autor_link": "O autorze",
        "autor_tytul": "O autorze",
        "autor_opis": "Kto pisze te aplikacje i dlaczego jest ich tyle, a nie jedna.",
        "autor_kim": ("Nazywam się Jakub Dwojak i piszę te aplikacje: kod, treść i wszystko, "
                     "co widać na ekranie. W App Store sprzedaję je pod własnym nazwiskiem."),
        "autor_naglowek_dlaczego": "Dlaczego osobne aplikacje, a nie jedna",
        "autor_dlaczego_1": "Bo to, czego uczą, to osobne umiejętności, "
                            "a nie zakładki jednego programu. Gramatyka, odmiana, "
                            "partykuły, liczniki, czytanie w kontekście, mowa potoczna, keigo, "
                            "akcent i onomatopeje ćwiczą się inaczej, mierzą się inaczej "
                            "i przydają się w innym momencie nauki.",
        "autor_dlaczego_2": ("Dlatego każda z tych umiejętności ma własną aplikację, z własnym sposobem "
                            "ćwiczenia i pomiaru, zamiast jednego ekranu z wyborem na starcie. "
                            "Osobne aplikacje kosztują tyle kompletów wydań i dokumentów, ile "
                            "jest aplikacji – ale ten koszt płacę ja, nie Ty."),
        "autor_naglowek_jak": "Jak są zrobione",
        "autor_jak": "Wszystkie działają bez konta, bez reklam i bez śledzenia, a nauka "
                     "i powtórki nie potrzebują internetu. Nie jest to obietnica na tej "
                     "stronie – stoi to w polityce prywatności każdej z nich.",
        "autor_naglowek_kontakt": "Kontakt",
        # --- „Co dalej" — kanał zwrotny (poz. 295) --------------------------
        # Czternaście napisów na język, i to jest wzrost nazwany: do tej pory witryna
        # mówiła od siebie wyłącznie nawigacją i jednym akapitem o autorze. Ta strona
        # dokłada drugi wyjątek i ma tę samą podstawę co tamten: **mówi o tym, co Jakub
        # postanowił, a nie o tym, co dostanie produkt.** Obietnicy o aplikacji nadal
        # nie ma tu ani jednej.
        #
        # Czego w tych napisach nie ma i mieć nie może: daty, progu liczbowego
        # („1000 i robię" jest warunkiem wewnętrznym, nie zapowiedzią) oraz słowa
        # „wkrótce" — ono na tej witrynie znaczy „złożona, czeka na recenzję Apple".
        "dalej_link": "Co dalej",
        "dalej_tytul": "Co dalej",
        "dalej_opis": "Cztery rzeczy, nad którymi się zastanawiam – i sposób, żeby "
                      "powiedzieć, która z nich przyda się Tobie.",
        "dalej_lead": "Ta strona nie zapowiada terminów. Wymienia cztery rzeczy, nad którymi "
                      "się zastanawiam, i mówi, co o każdej z nich już wiem. Jeśli któraś "
                      "jest dla Ciebie ważna, napisz – to jedyny sposób, w jaki się o tym "
                      "dowiem.",
        "dalej_android_naglowek": "Wersja na Androida",
        # **Bez ani jednego słowa o tym, JAK to jest zrobione.** Stało tu „Kotlin i jeden
        # wspólny rdzeń" — prawda, i zupełnie nie do tego czytelnika: wchodzącego na tę
        # stronę obchodzi, czy dostanie aplikację na swój telefon, a nie w czym jest
        # napisana. Rozstrzygnięcia techniczne mieszkają w `ANDROID_KIERUNEK.md`.
        # Druga reguła, obok tej wyżej: **ta strona nie stawia warunków, których nie ma.**
        # Stało tu „nie ma daty i nie będzie, dopóki nie będę wiedział, ile osób jej
        # potrzebuje" — i to był próg wejścia, a nie zdanie o kolejności. Zainteresowanie
        # przesuwa PRIORYTET, nie odblokowuje istnienia, i tak ma brzmieć.
        "dalej_android": "Dziś te aplikacje są tylko na iPhone'a i iPada. Wersja na Androida "
                         "nie ma daty. Jeśli jest Ci potrzebna, napisz – zainteresowanie "
                         "przesuwa kolejność tego, co robię najpierw.",
        "dalej_jezyki_naglowek": "Języki interfejsu",
        "dalej_jezyki": "Aplikacje mówią po polsku i po angielsku. Niemiecki, hiszpański "
                        "i francuski są możliwe, ale każdy z nich to kilka tysięcy pól do "
                        "przetłumaczenia i sprawdzenia. Jeden mail z prośbą jest wart więcej "
                        "niż moje domysły o tym, czy ktoś tego chce.",
        "dalej_szostka_naglowek": "Która z zapowiedzianych pierwsza",
        "dalej_szostka": ("Sześć aplikacji ma już nazwę, znak i zakres – są w sekcji „Co dojdzie "
                         "do rodziny”. Kolejność, w jakiej powstaną, nie jest przesądzona. "
                         "Jeśli któraś jest Ci potrzebna wcześniej niż reszta, powiedz która."),
        "dalej_otwarte_naglowek": "Czego brakuje",
        "dalej_otwarte": "Pole otwarte na to, czego nie przewidziałem. Błąd w treści, "
                         "brakująca funkcja, coś, co przeszkadza codziennie – wszystko jedno.",
        "dalej_napisz": "Napisz",
        "dalej_bez_licznika": ("Ta witryna nie ma licznika odwiedzin, analityki, ciasteczek ani reklam. "
                              "Serwer, na którym stoi (GitHub Pages), prowadzi własne dzienniki "
                              "techniczne. Liczę maile, i tyle."),
        "autor_kontakt": ("Najszybciej mailem: {adres}. Sprawę jednej aplikacji najlepiej wyślij "
                         "na jej własny adres – znajdziesz go na jej stronie i w jej dokumentach."),
        "do_tresci": "Przejdź do treści",
        "nawigacja": "Witryna",

        # --- strony tematyczne ---------------------------------------------
        # Tytuł i jedno zdanie na temat, i nic ponadto: glosy, wyjaśnienia
        # i zdania przykładowe przychodzą z eksportów aplikacji, przejrzane
        # i z odciskiem. Jeżeli ten blok zacznie rosnąć poza tytuł i zdanie,
        # to znaczy, że strona tematyczna zaczęła mówić od siebie.
        # --- aplikacje zapowiedziane (poz. 112) ----------------------------
        # Do 13.09.2026 stał tu akapit „Czego rodzina jeszcze nie uczy" — cztery
        # dziedziny wymienione samym japońskim terminem, bez nazw i bez ikon, bo
        # aplikacje nie miały jeszcze tożsamości. Teraz ją mają, więc ta sama rzecz
        # jest kartami. **Sześć, nie cztery:** tamten akapit gubił pismo od zera
        # i kanji, a mówił 会話 tam, gdzie dziś stoi 発話.
        "dojdzie_naglowek": "Co dojdzie do rodziny",
        "dojdzie_opis": "Seria domyka się na szesnastu aplikacjach. Te sześć jest zaplanowanych i nie ma jeszcze terminów.",
        "dojdzie_obecne": "Aplikacje dostępne dziś",
        "w_przygotowaniu": "W przygotowaniu",
        "nauka_tytul": "Nauka japońskiego – partykuły, liczniki, formy, keigo",
        "nauka_opis": "Materiał wyjęty z darmowej części aplikacji rodziny: partykuły, "
                      "liczniki, formy czasownika, mowa potoczna i keigo.",
        "nauka_link": "Nauka japońskiego",
        "nauka_spis": "Na tej stronie",
        "nauka_przyklady": "Przykłady",
        "nauka_skad": "Skąd ten materiał",
        "nauka_powiazane": "Zobacz też",
        # Zdania mostów między tematami. Każde mówi, **czym jest strona po drugiej
        # stronie linku** – bo to jest cała robota tego bloku: powiedzieć wprost,
        # która z dwóch stron o partykułach jest tą pełną.
        "powiazane_partykuly": "pełny przewodnik po sześciu partykułach i ich rolach",
        "powiazane_formy": "tabela odmiany i reguły: jak te formy zbudować",
        "powiazane_n5_n5.g1.particles": "te same partykuły w kursie N5, po kolei "
                                        "z resztą gramatyki poziomu",
        "powiazane_n5_n5.g3.verb-forms": "co znaczą formy N5 i kiedy której użyć",
        "powiazane_potoczny_voicing": "udźwięcznienia w mowie potocznej – ten sam "
                                      "znak 濁点 w skrótach, nie w onomatopejach",
        "powiazane_onomatopeje_l2": "pary onomatopei – 濁点 zmieniający nie skrót, "
                                    "tylko stan rzeczy",
        "nauka_skad_opis": "Wszystko powyżej pochodzi z darmowej części aplikacji {apka} "
                           "i przeszło jej przegląd treści.",
        "temat_partykuly_tytul": "Partykuły japońskie: は, が, を, に, で, へ",
        "temat_partykuly_opis": "Partykuły, które niosą zwykłe japońskie zdanie, i role, "
                                "w jakich stoją – z przykładami i tłumaczeniem.",
        "temat_n5_tytul": "Gramatyka japońska N5 – wszystkie punkty z poziomu",
        "temat_n5_opis": "Siedem grup gramatyki N5, od szkieletu zdania po ton wypowiedzi "
                         "– każdy punkt ze znaczeniem, budową i przykładami.",
        "temat_n5_sufiks": "gramatyka japońska N5",
        "temat_potoczny_sufiks": "japoński potoczny",
        "nauka_opis_grupy": "{grupa} – {sufiks}. Znaczenie, wyjaśnienie "
                             "i zdania przykładowe z tłumaczeniem.",
        "nauka_podtytul_grupy": "Znaczenie, wyjaśnienie i zdania przykładowe "
                                "z tłumaczeniem.",
        # Rodzaje skrótu w mowie potocznej. Katalog niesie je jako klucze
        # techniczne (`contraction`, `fusion`), bez brzmień dla czytelnika.
        "temat_keigo_sufiks": "keigo",
        "temat_onomatopeje_tytul": "Onomatopeje japońskie – dźwięki z mangi i anime",
        "temat_onomatopeje_opis": "Słowa, które naśladują dźwięk i stan – co znaczą "
                                  "i co robi z nimi 濁点.",
        "temat_onomatopeje_sufiks": "onomatopeje japońskie",
        # Sześć sekcji onomatopei. Cztery pierwsze dzielą ciało wg doznania,
        # dwie ostatnie dzielą pary wg tego, czy słowo umie być też dźwiękiem.
        "grupa_onomatope_l1.bol": "Ból",
        "grupa_onomatope_l1.drzenie": "Drżenie, dreszcze i zawroty",
        "grupa_onomatope_l1.zmeczenie": "Zmęczenie i sen",
        "grupa_onomatope_l1": "Ciało i samopoczucie",
        "grupa_onomatope_l1.bol_opis": "Jak po japońsku powiedzieć, że boli: siedem "
                                       "słów, każde o innym bólu – od ずきずき przez "
                                       "きりきり po がんがん.",
        "grupa_onomatope_l1.drzenie_opis": "Dziewięć słów o trzęsieniu się i kręceniu "
                                           "w głowie: ぶるぶる, ぞくぞく, くらくら "
                                           "– z czego bierze się drżenie w każdym.",
        "grupa_onomatope_l1.zmeczenie_opis": "へとへと, くたくた, うとうと – sześć "
                                             "japońskich słów o zmęczeniu i zasypianiu, "
                                             "ze zdaniami przykładowymi.",
        "grupa_onomatope_l1_opis": "Ciepło, głód, mdłości i swędzenie – japońskie "
                                   "słowa o tym, co czuje ciało, z przykładami "
                                   "i tłumaczeniem.",
        "grupa_onomatope_l2": "Pary dźwięczne: き–し",
        "grupa_onomatope_l2.b": "Pary dźwięczne: た–ほ",
        "grupa_onomatope_l2.dzwiek": "Pary dźwiękonaśladowcze: wiersz か",
        "grupa_onomatope_l2.dzwiek.b": "Pary dźwiękonaśladowcze: こ–と",
        "grupa_onomatope_l2_opis": "さらさら i ざらざら, きらきら i ぎらぎら – pięć par od き do し, w których 濁点 zmienia stan rzeczy, nie dźwięk.",
        "grupa_onomatope_l2.b_opis": "とろとろ i どろどろ, はらはら i ばらばら – cztery pary od た do ほ, gdzie znak dźwięczności robi rzecz gęstszą i cięższą.",
        "grupa_onomatope_l2.dzwiek_opis": "からから, かちかち, かりかり – pary z wiersza か, które są jednocześnie odgłosem i stanem; 濁点 pogrubia sam dźwięk.",
        "grupa_onomatope_l2.dzwiek.b_opis": "ころころ i ごろごろ, とんとん i どんどん – pary od こ do と, w których słychać, co puka, toczy się albo szeleści.",
        "grupa_contraction_opis": "〜ている → 〜てる, 〜なければ → 〜なきゃ – piętnaście skrótów, które powstają przez wypadnięcie głoski ze środka formy.",
        "grupa_fusion_opis": "では → じゃ, という → って, のです → んです – dwanaście miejsc, w których dwie sylaby zlewają się w jedną.",
        "grupa_voicing_opis": "〜でいる → 〜でる, 〜ではいけない → 〜じゃいけない – cztery skróty po dźwięcznym 〜で: te same mechanizmy co po 〜て, tylko po 濁点.",
        "grupa_layered_opis": "なければならない → なきゃ, のではないか → んじゃないか – cztery konstrukcje, w których skraca się dwa miejsca naraz.",
        "grupa_omission_opis": "ないといけない → ないと – trzy formy, w których druga połowa zdania po prostu nie pada, a znaczenie zostaje.",
        "grupa_pattern_opis": "です/ます, お〜になる, 美化語 – jedenaście ram, które nakłada się na większość słów, każda ze zdaniem, w którym stoi.",
        "grupa_lexeme_opis": "いらっしゃる, 召し上がる, 伺う – dwadzieścia słów czczących i skromnych, każde z czasownikiem zwykłym obok i zdaniem, w którym stoi.",
        "grupa_n5.g1.particles_opis": "は, が, を, に, で, と, も, の, や, だけ – piętnaście ról partykuł, z których składa się zwykłe japońskie zdanie.",
        "grupa_n5.g2.time-place_opis": "に, から〜まで, ごろ, ぐらい, あります i います – osiem punktów o tym, kiedy, gdzie i czy coś w ogóle jest.",
        "grupa_n5.g3.verb-forms_opis": "Kiedy użyć 〜ます, 〜ています, 〜ない i 〜た? Jedenaście punktów N5 ze znaczeniem i przykładami, w tym czynność w toku a jej skutek.",
        "grupa_n5.g4.requests_opis": "〜てください, 〜てもいいです, 〜てはいけません – siedem sposobów na prośbę, pozwolenie i zakaz, od najgrzeczniejszego.",
        "grupa_n5.g5.adjectives_opis": "い形容詞 i な形容詞, 〜くないです, 〜より, いちばん – siedem punktów o odmianie przymiotnika i o porównywaniu.",
        "grupa_n5.g6.wishes_opis": "〜たい, 〜がほしい, 〜ませんか, 〜ましょう – sześć form, którymi mówi się, czego się chce i do czego się zaprasza.",
        "grupa_n5.g7.tone_opis": "から, あまり〜ない, ぜんぜん〜ない, ね, よ – pięć punktów o powodzie, natężeniu i o tym, co partykuła końcowa robi z tonem.",
        "grupa_pattern": "Wzorce grzecznościowe",
        # Strona zdjętego adresu (`PRZEKIEROWANIA`). Tytuł mówi, co się stało,
        # a nie „404" – bo adres nie zniknął, tylko treść przeniosła się wyżej.
        "przeniesione_tytul": "Ta strona się przeniosła",
        "przeniesione_opis": "Materiał spod tego adresu jest teraz częścią strony wyżej. Za chwilę przeniesiemy cię tam sami.",
        "grupa_lexeme": "Słowa czczące i skromne",
        "grupa_contraction": "Ściągnięcia",
        "grupa_fusion": "Zlania",
        "grupa_voicing": "Udźwięcznienia",
        "grupa_layered": "Skróty złożone",
        "grupa_omission": "Opuszczenia",
        "nauka_budowa": "Jak się to buduje",
        # Nazwy klas odmiany — etykiety terminologiczne, nie zdania o japońskim.
        # Brzmienia polskie przepisane z `RULE_GROUP_NAMES` w narzędziu przeglądu
        # Katsuyokei, żeby strona i aplikacja nazywały to samo tak samo.
        "klasa_godan": "czasownik godan",
        "klasa_ichidan": "czasownik ichidan",
        "klasa_suru": "czasownik złożony z する",
        "klasa_kuru": "来る",
        "klasa_iadj": "przymiotnik na い",
        "klasa_naadj": "przymiotnik na な",
        "klasa_shared": "wszystkie klasy naraz",
        "klasa_exception": "pojedyncze hasło nieregularne",
        "nauka_sekcje": "Sekcje",
        "nauka_wstecz": "Poprzednia sekcja",
        "nauka_dalej": "Następna sekcja",
        "temat_pary_tytul": "Mylące pary w japońskim: は czy が, もう czy まだ",
        "temat_pary_opis": "Pary, które wyglądają wymiennie i nie są – przy każdym zdaniu "
                           "sytuacja i powód, dla którego druga forma nie pasuje.",
        "temat_liczniki_tytul": "Liczniki japońskie: tabele 1–10, odczyty i przykłady",
        "temat_liczniki_opis": "Jak przeczytać 3本, 4人 czy 8匹: tabele 1–10 dla つ, 人, 本, 枚, 匹 "
                               "i 冊, wzory zmian dźwiękowych, 22 liczniki ze zdaniami i ćwiczenia.",
        "temat_formy_tytul": "Odmiana czasownika japońskiego: tabela form ます, て, た, ない",
        "temat_formy_opis": "Tabela odmiany 書く, 食べる, する i 来る, reguły grup godan "
                            "i ichidan, każda forma z przykładem i ćwiczenia z odpowiedziami.",
        # [poz. 691] Poradnik: co da się wypróbować za darmo — brzmienie wzięte
        # z sekcji „co za darmo" tekstu sklepowego przy `sklep/<v>`; darmowa treść,
        # zakup i AI rozdzielone tak samo jak tam. Liczbę pilnuje bramka 24.
        "darmowe_kaname": "Za darmo: cały poziom JLPT N5, bez limitu sesji i bez reklam. "
                          "Wyższe poziomy w zakupie; analiza AI: kilka wywołań miesięcznie gratis.",
        "darmowe_katsuyokei": "Za darmo: poziomy 1 i 2 w całości, aż do formy te. "
                              "Kolejne poziomy jednym zakupem.",
        "darmowe_kazoekata": "Za darmo: poziomy 1 i 2 w całości, 22 liczniki. "
                             "Pozostałe poziomy jednym zakupem.",
        "darmowe_keigo": "Za darmo: poziomy 1 i 2 w całości. Poziomy 3–5 jednym zakupem; "
                         "sprawdzanie zdań przez AI: kilka miesięcznie gratis, więcej w subskrypcji.",
        "zaproszenie_formy": "Tabela to początek. W aplikacji {apka} odmieniasz czasowniki sam, "
                             "a ona sprawdza każdą odpowiedź.",
        "zaproszenie_liczniki": "W aplikacji {apka} ćwiczysz te odczyty sam, z powtórkami "
                                "i śledzeniem postępu.",
        "zaproszenie_keigo": "W aplikacji {apka} ćwiczysz te formy sam: rozpoznajesz je, wiesz, "
                             "kogo podnoszą albo zniżają, i budujesz je z ram.",
        "nauka_skad_opis_poradnik_keigo": "Hasła i tabela porównawcza pochodzą z przejrzanego katalogu "
                                          "darmowej części aplikacji {apka}, a wstęp przeszedł ten sam "
                                          "przegląd treści co aplikacja.",
        "nauka_skad_opis_poradnik": "Hasła na tej stronie pochodzą z darmowej części aplikacji {apka}, "
                                    "formy japońskie w tabelach i odpowiedziach liczy jej silnik, "
                                    "a objaśnienia i zdania przeszły ten sam przegląd treści co aplikacja.",
        "temat_keigo_tytul_poradnik": "Keigo: czym jest i jak go używać – tabela teineigo, sonkeigo, kenjougo",
        "temat_keigo_opis_poradnik": "Trzy rodzaje japońskiej grzeczności w jednej tabeli: いらっしゃる, 伺う, まいる – "
                                     "kiedy którego użyć, jedna czynność w czterech sytuacjach i 31 haseł z przykładami.",
        "tabela_grupy_tytul": "W skrócie",
        "tabela_klasa_godan": "godan (grupa 1)",
        "tabela_klasa_ichidan": "ichidan (grupa 2)",
        "tabela_klasa_suru": "nieregularny",
        "tabela_klasa_kuru": "nieregularny",
        "tabela_grupy_kolumny": ["Wyrażenie", "Znaczenie", "Przykład"],
        "temat_potoczny_tytul": "Japoński potoczny – skróty z anime i rozmowy",
        "temat_potoczny_opis": "Skróty, które słychać na co dzień, każdy obok pełnej formy, "
                               "z której powstał.",
        "temat_keigo_tytul": "Keigo – japońska grzeczność w praktyce",
        "temat_keigo_opis": "Formy czczące i skromne oraz wzorce, które nakłada się na większość "
                            "słów – co powiedzieć i dlaczego akurat to.",
        # SEO 23.12: pytania, skróty i kontekstowe wyjścia do sklepu.
        "skroty_tytul": "Szukasz konkretnej formy?",
        "skrot_masu": "forma ます (masu)",
        "skrot_ta": "forma て i czas przeszły た",
        "skrot_nai": "forma ない i przeczenia",
        "skrot_tai": "forma たい (tai): chcę coś zrobić",
        "skrot_przyszly": "ます o przyszłości (kurs N5)",
        "temat_formy_pytanie": "Jak odmienia się japoński czasownik?",
        "temat_liczniki_pytanie": "Czym są japońskie liczniki?",
        "cta_formy": "Przećwicz odmianę w aplikacji {apka}",
        "cta_liczniki": "Przećwicz liczniki w aplikacji {apka}",
        "cta_onomatopeje": "Ćwicz onomatopeje w aplikacji {apka}",
        "cta_n5": "Przećwicz N5 w aplikacji {apka}",
        "zaproszenie_onomatopeje": "Te słowa są w darmowej części aplikacji {apka}.",
        "zaproszenie_n5": "Te formy są w darmowym poziomie N5 aplikacji {apka}.",
        "darmowe_onomatope": "Za darmo: dwa pierwsze poziomy w całości. Pozostałe jednym zakupem; wyjaśnienia AI: bezpłatna pula, większa w subskrypcji.",
        "temat_onomatopeje_opis_strony": "Japońskie onomatopeje to słowa, które naśladują dźwięk i stan: ból (ずきずき), zmęczenie (へとへと), pary z 濁点 – ze znaczeniem i przykładami.",
        "grupa_onomatope_l1.bol_tytul": "Ból po japońsku: ずきずき, ちくちく i inne onomatopeje",
        "grupa_onomatope_l1.zmeczenie_tytul": "Zmęczenie i sen po japońsku: へとへと, くたくた, うとうと",
        "grupa_n5.g3.verb-forms_tytul": "Formy czasownika na N5: 〜ます, 〜て, 〜ない, 〜た – co znaczą",
    },
    "en": {
        "html_lang": "en",
        "nav_aplikacje": "Apps",
        "przycisk_poziom": "Check your level",
        "przycisk_aplikacje": "See the apps",
        "start_naglowek": "Not sure where to start?",
        "start_krok_1": "Check your level in Shindan",
        "start_krok_2": "Then the app for what holds you back: {apki}",
        "start_krok_3": "The rest, when you get there",
        "start_podstawy": "The apps assume you can read hiragana and katakana.",
        "start_cele": {"kaname": "grammar", "katsuyokei": "conjugation", "joshi": "particles", "kazoekata": "counters"},
        "start_przycisk": "Level test",
        "wybor_opis": "Each app teaches one thing. The colour tells you which.",
        "nauka_mapa_opis": "Pages with rules, charts and examples. Free, no app needed.",
        "kinako_apka": "I'm Kinako. I'll show you around this site.",
        "kinako_autor": "And I'm Kinako. I show you around this site.",
        "kinako_dalej": "Tell us what you're missing. Every email reaches Jakub.",
        "kinako_nauka": "Everything here is free. You can learn without an app, too.",
        "kinako_404": "This page isn't here. Everything that is, is below.",
        "fakty_naglowek": "In every app",
        "fakty": ["No account", "No ads", "No tracking", "Learning and reviews offline"],
        "cta_cwicz": "Practise this in {apka}",
        "dalej_chce": "I want this one first",
        "nauka_z_apki": "from {apka}",
        "nauka_bez_stron": "No pages of their own yet: {apki}.",
        "wydawca_przed": "Author and seller: {autor}. I also co-run",
        "autor_naglowek_wydawca": "Who sells these apps",
        "autor_wydawca": ("I write and sell the apps myself – they are listed under my name in the App Store. "
                         "I also co-run Aseity; its site shows its other work."),
        "tytul_mapy": "Japanese in separate apps",
        # Patrz komentarz przy polskim `opis_mapy`: lista bez spójnika zamykającego.
        "opis_mapy": "Apps for learning Japanese, each about one thing: "
                     "grammar, kanji, conjugation, particles, keigo, pitch. "
                     "There is a level test to start from as well.",
        "naglowek_wyboru": "Which app do you need",
        "naglowek_kart": "All apps",
        "w_sklepie": "App Store",
        "w_sklepie_google": "Google Play",
        "urzadzenie_ios": "iPhone",
        "wymagania_ios": "iPhone · iOS {ios}+",
        "urzadzenie_android": "Android",
        "platforma_ios": "iOS",
        "platforma_android": "Android",
        "android_cc_by": "The Android robot is reproduced from work created and "
                         "shared by Google and used according to terms described in "
                         "the Creative Commons 3.0 Attribution License. Android is a "
                         "trademark of Google LLC.",
        "wkrotce": "Coming to the App Store",
        "wkrotce_opis": "Waiting for Apple review. This page describes the version submitted.",
        "przed_premiera": "not yet released",
        "darmowa": "Free app with an in-app purchase",
        "wiecej": "Read on",
        "naglowek_zrzutow": "What it looks like",
        "naglowek_faq": "Common questions",
        "pytanie_wyboru": "Which of these Japanese learning apps should I use?",
        "odpowiedz_wyboru": "Each one teaches a single thing and measures it separately:",
        "zrzut": "screenshot",
        "opis_naglowek": "Description from the store",
        "opis_stopka": "The description above is the App Store product page text for version {wersja}.",
        "powieksz_zrzut": "Enlarge screenshot: {podpis}",
        "dokumenty": "Documents",
        "polityka": "Privacy Policy",
        "warunki": "Terms of Use",
        "wsparcie": "Support",
        "kontakt": "Contact",
        "rodzina": "The other apps",
        "wroc": "All apps",
        "inny_jezyk": "Polski",
        "spis_tytul": "App documents",
        "spis_opis": "Privacy policies, terms of use and support pages for every app.",
        "spis_link": "Document index",
        "autor_link": "About",
        "autor_tytul": "About the author",
        "autor_opis": "Who writes these apps, and why there are several rather than one.",
        "autor_kim": ("I am Jakub Dwojak and I write these apps: the code, the content and "
                     "everything you see on screen. I sell them in the App Store under my own name."),
        "autor_naglowek_dlaczego": "Why separate apps rather than one",
        "autor_dlaczego_1": "Because what they teach is separate skills, not tabs of "
                            "one program. Grammar, conjugation, particles, counters, reading "
                            "in context, casual speech, keigo, pitch accent and mimetics are "
                            "drilled differently, measured differently, and each becomes "
                            "useful at a different point.",
        "autor_dlaczego_2": ("So each of these skills gets its own app, with its own way of practising "
                            "and measuring, instead of one menu at the start. Separate apps cost "
                            "one set of releases and documents per app – but that cost is mine, "
                            "not yours."),
        "autor_naglowek_jak": "How they are built",
        "autor_jak": "All of them work without an account, without ads and without tracking, "
                     "and studying works offline. That is not a promise made on this page – "
                     "it is written in each app's privacy policy.",
        "autor_naglowek_kontakt": "Contact",
        # --- „Co dalej" — kanał zwrotny (poz. 295) --------------------------
        "dalej_link": "What is next",
        "dalej_tytul": "What is next",
        "dalej_opis": "Four things I am weighing up – and a way to tell me which of them "
                      "would help you.",
        "dalej_lead": "This page announces no dates. It lists four things I am weighing up "
                      "and says what I already know about each. If one of them matters to "
                      "you, write – that is the only way I will find out.",
        "dalej_android_naglowek": "An Android version",
        "dalej_android": "Today these apps are on iPhone and iPad only. An Android version has "
                         "no date. If you need one, write – interest moves the order of what "
                         "I work on first.",
        "dalej_jezyki_naglowek": "Interface languages",
        "dalej_jezyki": "The apps speak Polish and English. German, Spanish and French are "
                        "possible, but each of them is a few thousand fields to translate and "
                        "check. One email asking for it is worth more than my guesses about "
                        "whether anyone wants it.",
        "dalej_szostka_naglowek": "Which of the announced apps first",
        "dalej_szostka": ("Six apps already have a name, a character and a scope – they are in the "
                         "“What is coming to the family” section. The order in which they "
                         "appear is not settled. If you need one of them earlier than the "
                         "rest, say which."),
        "dalej_otwarte_naglowek": "What is missing",
        "dalej_otwarte": "An open field for what I did not think of. A mistake in the content, "
                         "a missing feature, something that gets in the way every day – "
                         "anything.",
        "dalej_napisz": "Write",
        "dalej_bez_licznika": ("This site has no visitor counter, analytics, cookies or ads. The server "
                              "it runs on (GitHub Pages) keeps its own technical logs. I count "
                              "emails, and that is all."),
        "autor_kontakt": ("Email is fastest: {adres}. For something about one app, its own address "
                         "is best – you will find it on its page and in its documents."),
        # --- strony tematyczne ---------------------------------------------
        # --- dziedziny jeszcze bez aplikacji (poz. 112) --------------------
        "dojdzie_naglowek": "What is coming to the family",
        "dojdzie_opis": "The series closes at sixteen apps. These six are planned and have no dates yet.",
        "dojdzie_obecne": "Apps available today",
        "w_przygotowaniu": "In the works",
        "nauka_tytul": "Learning Japanese – particles, counters, forms, keigo",
        "nauka_opis": "Material taken from the free part of the family's apps: particles, "
                      "counters, verb forms, casual speech and keigo.",
        "nauka_link": "Learning Japanese",
        "nauka_spis": "On this page",
        "nauka_przyklady": "Examples",
        "nauka_skad": "Where this comes from",
        "nauka_powiazane": "See also",
        "powiazane_partykuly": "the full guide to six particles and the roles they take",
        "powiazane_formy": "the conjugation chart and rules: how to build these forms",
        "powiazane_n5_n5.g1.particles": "the same particles inside the N5 course, "
                                        "in order with the rest of the level",
        "powiazane_n5_n5.g3.verb-forms": "what the N5 forms mean and when to use each",
        "powiazane_potoczny_voicing": "voicing in casual speech – the same 濁点, "
                                      "in contractions rather than in mimetics",
        "powiazane_onomatopeje_l2": "mimetic pairs – 濁点 changing not a contraction "
                                    "but the state of things",
        "nauka_skad_opis": "Everything above comes from the free part of the {apka} app "
                           "and has passed its content review.",
        "temat_partykuly_tytul": "Japanese particles: は, が, を, に, で, へ",
        "temat_partykuly_opis": "The particles that carry an ordinary Japanese sentence, "
                                "and the roles they stand in – with examples and translations.",
        "temat_n5_tytul": "Japanese N5 grammar – every point on the level",
        "temat_n5_opis": "Seven groups of N5 grammar, from the sentence skeleton to tone "
                         "– each point with its meaning, formation and examples.",
        "temat_n5_sufiks": "Japanese N5 grammar",
        "temat_potoczny_sufiks": "casual Japanese",
        "nauka_opis_grupy": "{grupa} – {sufiks}. Meaning, explanation and example "
                             "sentences with translations.",
        "nauka_podtytul_grupy": "Meaning, explanation and example sentences "
                                "with translations.",
        "temat_keigo_sufiks": "keigo",
        "temat_onomatopeje_tytul": "Japanese mimetics – the sounds in manga and anime",
        "temat_onomatopeje_opis": "Words that imitate sound and state – what they mean "
                                  "and what 濁点 does to them.",
        "temat_onomatopeje_sufiks": "Japanese mimetics",
        "grupa_onomatope_l1.bol": "Pain",
        "grupa_onomatope_l1.drzenie": "Shivering, trembling and dizziness",
        "grupa_onomatope_l1.zmeczenie": "Tiredness and sleep",
        "grupa_onomatope_l1": "Body and feeling",
        "grupa_onomatope_l1.bol_opis": "How to say it hurts in Japanese: seven "
                                       "words, each for a different kind of pain – "
                                       "from ずきずき through きりきり to がんがん.",
        "grupa_onomatope_l1.drzenie_opis": "Nine words for shaking and for the room "
                                           "spinning: ぶるぶる, ぞくぞく, くらくら – "
                                           "and what makes each one tremble.",
        "grupa_onomatope_l1.zmeczenie_opis": "へとへと, くたくた, うとうと – six "
                                             "Japanese words for being worn out and "
                                             "for dozing off, with example sentences.",
        "grupa_onomatope_l1_opis": "Warmth, hunger, nausea and itching – Japanese "
                                   "words for what the body feels, with examples "
                                   "and translations.",
        "grupa_onomatope_l2": "Voicing pairs: き–し",
        "grupa_onomatope_l2.b": "Voicing pairs: た–ほ",
        "grupa_onomatope_l2.dzwiek": "Sound pairs: the か row",
        "grupa_onomatope_l2.dzwiek.b": "Sound pairs: こ–と",
        "grupa_onomatope_l2_opis": "さらさら and ざらざら, きらきら and ぎらぎら – five pairs from き to し where 濁点 changes the state of things, not the sound.",
        "grupa_onomatope_l2.b_opis": "とろとろ and どろどろ, はらはら and ばらばら – four pairs from た to ほ, where the voicing mark makes things thicker and heavier.",
        "grupa_onomatope_l2.dzwiek_opis": "からから, かちかち, かりかり – pairs from the か row that are a noise and a state at once; 濁点 thickens the sound itself.",
        "grupa_onomatope_l2.dzwiek.b_opis": "ころころ and ごろごろ, とんとん and どんどん – pairs from こ to と where you hear what knocks, rolls or rustles.",
        "grupa_contraction_opis": "〜ている → 〜てる, 〜なければ → 〜なきゃ – fifteen contractions made by dropping a sound from the middle of a form.",
        "grupa_fusion_opis": "では → じゃ, という → って, のです → んです – twelve places where two syllables melt into one.",
        "grupa_voicing_opis": "〜でいる → 〜でる, 〜ではいけない → 〜じゃいけない – four contractions after a voiced 〜で: the same mechanisms as after 〜て, only past the 濁点.",
        "grupa_layered_opis": "なければならない → なきゃ, のではないか → んじゃないか – four constructions where two places shorten at once.",
        "grupa_omission_opis": "ないといけない → ないと – three forms where the second half of the sentence is simply never said, and the meaning stays.",
        "grupa_pattern_opis": "です/ます, お〜になる, 美化語 – eleven frames you lay over most words, each inside the sentence where it stands.",
        "grupa_lexeme_opis": "いらっしゃる, 召し上がる, 伺う – twenty honorific and humble words, each beside its plain verb and inside a sentence.",
        "grupa_n5.g1.particles_opis": "は, が, を, に, で, と, も, の, や, だけ – fifteen particle roles that an ordinary Japanese sentence is built from.",
        "grupa_n5.g2.time-place_opis": "に, から〜まで, ごろ, ぐらい, あります and います – eight points about when, where, and whether something is there at all.",
        "grupa_n5.g3.verb-forms_opis": "When to use 〜ます, 〜ています, 〜ない and 〜た: eleven N5 points with meanings and examples, including action in progress versus its result.",
        "grupa_n5.g4.requests_opis": "〜てください, 〜てもいいです, 〜てはいけません – seven ways to ask, to permit and to forbid, from the most polite down.",
        "grupa_n5.g5.adjectives_opis": "い and な adjectives, 〜くないです, 〜より, いちばん – seven points on adjective inflection and on comparing things.",
        "grupa_n5.g6.wishes_opis": "〜たい, 〜がほしい, 〜ませんか, 〜ましょう – six forms for saying what you want and for inviting someone along.",
        "grupa_n5.g7.tone_opis": "から, あまり〜ない, ぜんぜん〜ない, ね, よ – five points on reason, degree, and what a final particle does to the tone.",
        "grupa_pattern": "Polite patterns",
        "przeniesione_tytul": "This page has moved",
        "przeniesione_opis": "The material from this address is now part of the page above it. We are taking you there.",
        "grupa_lexeme": "Honorific and humble words",
        "grupa_contraction": "Contractions",
        "grupa_fusion": "Fusions",
        "grupa_voicing": "Voicing",
        "grupa_layered": "Layered contractions",
        "grupa_omission": "Omissions",
        "nauka_budowa": "How it is formed",
        "klasa_godan": "godan verb",
        "klasa_ichidan": "ichidan verb",
        "klasa_suru": "する compound verb",
        "klasa_kuru": "来る",
        "klasa_iadj": "い-adjective",
        "klasa_naadj": "な-adjective",
        "klasa_shared": "every class alike",
        "klasa_exception": "a single irregular word",
        "nauka_sekcje": "Sections",
        "nauka_wstecz": "Previous section",
        "nauka_dalej": "Next section",
        "temat_pary_tytul": "Confusing pairs in Japanese: は or が, もう or まだ",
        "temat_pary_opis": "Pairs that look interchangeable and are not – each sentence "
                           "comes with the situation and the reason the other form fails.",
        "temat_liczniki_tytul": "Japanese Counters: 1–10 Charts, Readings and Examples",
        "temat_liczniki_opis": "How to read 3本, 4人 or 8匹: 1–10 charts for つ, 人, 本, 枚, 匹 "
                               "and 冊, the sound-change patterns, 22 counters with sentences and practice.",
        "temat_formy_tytul": "Japanese Verb Conjugation Chart: Masu, Te, Ta & Nai Forms",
        "temat_formy_opis": "How to conjugate Japanese verbs: 書く, 食べる, する, 来る – masu, te, past (ta) and negative (nai) forms, godan and ichidan rules, practice.",
        "darmowe_kaname": "Free: all of JLPT N5, no session limit, no ads. "
                          "Higher levels are a purchase; a few AI analyses a month are free.",
        "darmowe_katsuyokei": "Free: levels 1 and 2 in full, up to the te-form. "
                              "Later levels with one purchase.",
        "darmowe_kazoekata": "Free: levels 1 and 2 in full, 22 counters. "
                             "The other levels with one purchase.",
        "darmowe_keigo": "Free: levels 1 and 2 in full. Levels 3–5 with one purchase; "
                         "AI sentence checks: a few a month free, more with a subscription.",
        "zaproszenie_formy": "The chart is just the start. In {apka} you conjugate verbs yourself "
                             "and every answer is checked.",
        "zaproszenie_liczniki": "In {apka} you practise these readings yourself, with reviews "
                                "and progress tracking.",
        "zaproszenie_keigo": "In {apka} you practise these forms yourself: you recognise them, "
                             "know whom they raise or lower, and build them from frames.",
        "nauka_skad_opis_poradnik_keigo": "The entries and the comparison chart come from the reviewed "
                                          "catalogue of the free part of the {apka} app, and the introduction "
                                          "passed the same content review as the app.",
        "nauka_skad_opis_poradnik": "The entries on this page come from the free part of the {apka} app, "
                                    "the Japanese forms in the charts and answers are computed by its engine, "
                                    "and the explanations and sentences passed the same content review as the app.",
        "temat_keigo_tytul_poradnik": "Keigo Explained: Teineigo, Sonkeigo and Kenjougo with Chart",
        "temat_keigo_opis_poradnik": "The three kinds of Japanese honorifics in one chart – いらっしゃる, 伺う, まいる, "
                                     "when to use which, one action in four situations and 31 entries with examples.",
        "tabela_grupy_tytul": "At a glance",
        "tabela_klasa_godan": "godan (group 1)",
        "tabela_klasa_ichidan": "ichidan (group 2)",
        "tabela_klasa_suru": "irregular",
        "tabela_klasa_kuru": "irregular",
        "tabela_grupy_kolumny": ["Expression", "Meaning", "Example"],
        "temat_potoczny_tytul": "Casual Japanese – the contractions in anime and conversation",
        "temat_potoczny_opis": "The contractions you hear every day, each next to the full "
                               "form it came from.",
        "temat_keigo_tytul": "Keigo – Japanese politeness in practice",
        "temat_keigo_opis": "Honorific and humble forms and the frames you lay over most words "
                            "– what to say and why that one.",
        "do_tresci": "Skip to content",
        "nawigacja": "Site",
        # SEO 23.12: pytania, skróty i kontekstowe wyjścia do sklepu.
        "skroty_tytul": "Looking for one form?",
        "skrot_masu": "masu form (ます)",
        "skrot_ta": "te form and past tense (た)",
        "skrot_nai": "nai form and negatives",
        "skrot_tai": "tai form (たい): want to",
        "skrot_przyszly": "masu for the future (N5)",
        "temat_formy_pytanie": "How do Japanese verbs conjugate?",
        "temat_liczniki_pytanie": "What are Japanese counters?",
        "cta_formy": "Practise conjugation in {apka}",
        "cta_liczniki": "Practise counters in {apka}",
        "cta_onomatopeje": "Practise mimetic words in {apka}",
        "cta_n5": "Practise N5 in {apka}",
        "zaproszenie_onomatopeje": "These words are in the free part of the {apka} app.",
        "zaproszenie_n5": "These forms are in the free N5 level of the {apka} app.",
        "darmowe_onomatope": "Free: the first two levels in full. The rest with one purchase; AI explanations: a free allowance, a larger one with a subscription.",
        "temat_onomatopeje_opis_strony": "Japanese mimetic words imitate sounds and states: pain (ずきずき), tiredness (へとへと), 濁点 pairs – with meanings and example sentences.",
        "grupa_onomatope_l1.bol_tytul": "Pain in Japanese: ずきずき, ちくちく and other mimetic words",
        "grupa_onomatope_l1.zmeczenie_tytul": "Tired and sleepy in Japanese: へとへと, くたくた, うとうと",
        "grupa_n5.g3.verb-forms_tytul": "N5 verb forms: 〜ます, 〜て, 〜ない, 〜た – meaning and examples",
    },
}
