# Porównanie: Flet vs PySide6 (QML / Qt Quick 3D) vs PyWebView (React + R3F)

Wszystkie trzy aplikacje korzystają z tych samych tokenów (`shared/design-tokens.json`), tych samych danych (`shared/mock-data/`), tego samego układu (1280 × 800, panel 264 px, wykres 176 px) i tych samych reguł maszyny stanów oraz czasów animacji. Każda scena 3D jest jednak zbudowana natywnymi środkami swojego stacku.

Zrzuty ekranu: `screenshots/<app>/01-idle.png`, `02-scanning.png`, `03-completed.png`, `04-light.png`. Wykonuje je `scripts/capture.sh`, który uruchamia prawdziwe okno pod Xvfb i klika w interfejs przez xdotool.

## Środowisko pomiarowe (ważne przy czytaniu liczb)

| | |
|---|---|
| System | Ubuntu 24.04 (kontener), Xvfb 1600×1000×24, **bez GPU** |
| Grafika | Mesa 25.2.8 **llvmpipe** (renderowanie programowe OpenGL 4.5 na CPU) |
| CPU | 4 vCPU, Intel Xeon @ 2.10 GHz |
| WebView | WebKitGTK 2.52.6 (backend GTK pywebview) |
| Qt | 6.12.0 (RHI OpenGL) |
| Flet | 1.1.4, klient desktopowy w wariancie „full” (Flutter, Impeller/OpenGLES) |

Wszystkie liczby poniżej pochodzą z tego środowiska. Ponieważ obraz rasteryzuje CPU, a nie GPU, nadają się wyłącznie do **porównania względnego**. Nie należy ich przenosić na komputer z kartą graficzną. Nie mierzyłem czasu startu, zużycia CPU ani zachowania na Windows i macOS, więc nie podaję tych wartości.

## Podsumowanie

| Kryterium | Flet | PySide6 / QML | PyWebView / React |
|---|---|---|---|
| Wygląd | Bardzo bliski pozostałym. Kontrolki shadcn wyglądają poprawnie, ale nie da się zmienić ich rozmiaru ani fontu | Bardzo bliski. Każdą kontrolkę napisałem sam, więc kontrola nad pikselem jest pełna | Wzorzec. shadcn/ui + Tailwind dają efekt najszybciej i najwierniej |
| Jakość komponentów | Dobra (Select, Input, Button, Tooltip z shadcn). Część elementów musiałem dopisać | Zależy od własnej pracy: Basic Controls trzeba przestylować od zera | Najwyższa: Radix (dostępność, klawiatura, focus) + shadcn |
| Animacje UI | Deklaratywne (`animate_*`), ale tylko dla wybranych właściwości. Liczby i kolory tekstu animuje Python | Najbogatsze natywnie (`Behavior`, `ColorAnimation`, przejścia `Popup`) | Motion + CSS: elastyczne i dokładne |
| Scena 3D | **Brak natywnego 3D.** Własny renderer programowy na `flet.canvas` | Qt Quick 3D: prawdziwe GPU, MSAA, własne shadery | three.js / R3F: prawdziwe GPU, największy ekosystem |
| Płynność 3D (zmierzona, llvmpipe) | ~48–54 aktualizacji sceny/s podczas skanu* | ~53–62 klatek/s podczas skanu | ~21–28 klatek/s podczas skanu, ~45–52 bez skanu |
| Pamięć RSS podczas skanu (zmierzona) | 475 MiB (Python + klient Flutter) | 350 MiB | 796 MiB (Python + procesy WebKit) |
| Kod UI (linie) | 1 774 Python | 453 Python + 1 776 QML/GLSL | 66 Python + 1 946 TS/TSX/CSS |
| Integracja z backendem Python | Najprostsza: UI *jest* Pythonem | Bardzo dobra: QObject, sygnały i sloty, QtSerialPort | Dobra: most `js_api` / `evaluate_js` (JSON) |

\* W Flet liczba oznacza, ile razy na sekundę Python wysłał nową scenę do klienta Flutter. To nie jest liczba klatek zrasteryzowanych przez Fluttera.

## Wygląd

Zrzuty po ustawieniu obok siebie są prawie nie do odróżnienia: ten sam układ, te same kolory, te same fonty (Geist / Geist Mono), te same ikony Lucide i ten sam kąt kamery. Różnice są drobne:

- **PyWebView**: typografia i odstępy dokładnie jak w shadcn. Najlepszy antyaliasing tekstu, bo robi go silnik przeglądarki. To punkt odniesienia dla pozostałych dwóch.
- **PySide6**: renderowanie tekstu Qt jest odrobinę cieńsze. Kontrolki (Select, TextField, Dialog, Segmented, przyciski) to własne komponenty QML na bazie `QtQuick.Controls.Basic`, więc nie mają domyślnego wyglądu Qt. Wymagało to jednak napisania każdej kontrolki od nowa.
- **Flet**: kontrolki z `flet-shadcn-ui` mają charakter shadcn, ale ich proporcje nie dają się zmienić. `Tabs` i `Dialog` są za duże na tak kompaktowy panel, a `Select` używa fontu bezszeryfowego. Przełącznik segmentowy zbudowałem więc z prymitywów Flet. Okna dialogowe to `AlertDialog` przestylowany tokenami, z kontrolkami shadcn w środku. Ikony przycisków shadcn są tylko konturowe, dlatego wszystkie trzy aplikacje używają konturowych Play/Pause/Stop.

## Jakość komponentów

- **React + shadcn/ui (Radix)**: obsługa klawiatury, pułapka fokusu w dialogach, Escape, role ARIA, portale dla popoverów. Komponenty shadcn napisałem ręcznie według źródeł shadcn (wariant new-york), bo rejestr `ui.shadcn.com` był niedostępny z sieci środowiska budowania. Przy dostępie do sieci CLI `shadcn add` zrobiłoby to samo.
- **QML**: `ComboBox`, `TextField` i `Popup` z Basic Controls dają poprawną logikę (klawiatura, fokus, zamykanie). Wygląd zależy wyłącznie od autora. Pułapki, na które trafiłem: `Popup` bez `focus: true` nie reaguje na Escape, a format etykiet osi w QtGraphs (`labelFormat: "%.0f°"`) psuje znak stopnia, więc potrzebny był `labelDelegate`.
- **Flet + shadcn**: `Select`, `Input`, `Button`, `IconButton`, `Tooltip` i `Progress` są dopracowane. Ograniczenia: brak kontroli nad rozmiarem fontu kontrolek, a `shad.Dialog` renderuje się w nakładce poza poddrzewem `shad.Theme`, więc dostaje domyślny, niebieskawy schemat Slate.

## Płynność animacji

Wszystkie wymagane animacje są zaimplementowane w każdej aplikacji z tymi samymi czasami z `motion`: obrót platformy, wyłanianie punktów, wykresy, przeliczanie liczb, wejście modelu, bounding boxa i wymiarów, przejścia kamery, dialogi, hover/pressed, zwijanie wykresu i zmiana motywu.

- **PySide6**: najbardziej naturalne środowisko do animacji. `Behavior on …` i `NumberAnimation` działają na każdej właściwości, także na kolorach materiałów 3D, więc zmiana motywu płynnie przechodzi również w scenie. Pułapka: `Behavior` na wartości zmienianej co klatkę restartuje się w nieskończoność i stoi w miejscu. Tak było z paskiem postępu i dlatego usunąłem tam animację szerokości.
- **PyWebView**: Motion (dialogi, `layoutId` w przełączniku, liczby przez `useMotionValue`, zwijanie panelu) i przejścia CSS (motyw). Scena 3D jest animowana w `useFrame` bez re-renderów Reacta. Kolory materiałów są interpolowane w pętli klatek.
- **Flet**: animacje deklaratywne (`animate`, `animate_position`, `animate_rotation`, `animate_opacity`) działają dla kontenerów. Tekst nie ma animacji koloru ani wartości, więc tweeny liczb i kolorów liczy Python w pętli 60 Hz i wysyła różnice. Scena 3D to w całości pętla w Pythonie.

## Wizualizacja 3D

| | Flet | Qt Quick 3D | three.js / R3F |
|---|---|---|---|
| Technika | Projekcja perspektywiczna w numpy, płaskie cieniowanie, algorytm malarza, kształty 2D wysyłane co klatkę | Graf sceny GPU, PrincipledMaterial, MSAA 4×, własna geometria w Pythonie (`QQuick3DGeometry`) | Graf sceny GPU, MeshStandardMaterial, MSAA, `ShaderMaterial` |
| Chmura punktów | Dwie partie `cv.Points` (świeże i stare), filtrowane w Pythonie | Jedna geometria z czworokątami i `CustomMaterial` (vertex shader rozwija je w okrągłe punkty o stałej wielkości w px i odkrywa je według kąta) | `THREE.Points` + shader (to samo podejście co w Qt) |
| Zasłanianie | Przybliżone: kolejność grup + sortowanie ścian. Przy niektórych kątach słupek ramy może narysować się nad obiektem | Bufor głębokości | Bufor głębokości |
| Etykiety wymiarów | Tekst na canvasie | Elementy 2D QML pozycjonowane przez `mapFrom3DScene` | Nakładka DOM z własną projekcją (drei `<Html>` gubił pierwszą z trzech etykiet) |
| Osie XYZ | Rysowane na canvasie z bazy kamery | `Shape` QML z bazy kamery | drei `GizmoHelper` + własne osie |
| Sterowanie kamerą | Lewy przycisk obraca, **Shift + lewy** lub przytrzymanie prawego przesuwa, kółko przybliża (GestureDetector nie obsługuje przeciągania prawym przyciskiem) | Własny kontroler: lewy obraca, prawy/środkowy przesuwa, kółko przybliża | camera-controls (drei): lewy obraca, prawy przesuwa, kółko przybliża |

Wizualnie wszystkie trzy sceny są porównywalne, bo celowo użyłem prostych, płaskich materiałów. Qt i three.js mają jednak prawdziwe oświetlenie, głębię i antyaliasing GPU, więc są gotowe na cienie, siatki STL i dziesiątki tysięcy punktów. Renderer Flet jest rozwiązaniem obejściowym: dla tej sceny (~100 wielokątów, ~1 700 punktów) działa dobrze, ale nie skaluje się do prawdziwych chmur punktów ani skomplikowanej geometrii.

## Wydajność (zmierzona)

Pomiar: `MEASURE_FPS=1` podczas przebiegu `scripts/capture.sh`, okna 2 s. RSS to suma procesów aplikacji zmierzona w trakcie skanowania.

| | Bez skanu | Skanowanie (10 s) | Po zakończeniu | RSS |
|---|---|---|---|---|
| PyWebView (klatki R3F) | 45–52 | 21–28 | 34–45 | 796 MiB |
| PySide6 (`frameSwapped`) | renderuje tylko przy zmianach | 53–62 | renderuje tylko przy zmianach | 350 MiB |
| Flet (aktualizacje sceny z Pythona) | 0 (scena się nie zmienia) | 48–54 | 18–38 w trakcie odsłaniania i zmiany motywu | 475 MiB |

Obserwacje (dotyczą tego środowiska bez GPU):

- **PySide6** był najpłynniejszy i najlżejszy. Qt Quick renderuje na osobnym wątku i nie rysuje klatek bez zmian.
- **PyWebView** traci płynność podczas skanu, kiedy w tym samym wątku JS jednocześnie re-renderuje się panel React (60 Hz) i Recharts (20 Hz, SVG). Sama scena WebGL bez tych aktualizacji osiąga ~50 kl./s na llvmpipe. Przy GPU i po ograniczeniu re-renderów (np. aktualizacja panelu przez refy, wykres na canvasie) ten wynik powinien się poprawić, ale tego nie zmierzyłem.
- **Flet** utrzymuje ~50 aktualizacji/s, ale kosztem CPU po stronie Pythona: projekcja, budowa ponad 100 kształtów i ich serializacja co klatkę. Rasteryzacja po stronie Fluttera nie była mierzona.

## Złożoność implementacji

| | Flet | PySide6 | PyWebView |
|---|---|---|---|
| Języki | Python | Python + QML/JS + GLSL | Python + TypeScript + CSS |
| Kod | 1 774 linii Pythona (z czego ~500 to renderer 3D) | 453 Python (geometria, ikony, dane) + 1 776 QML/GLSL | 66 Python (host) + 1 946 TS/TSX/CSS (w tym 274 linie komponentów shadcn) |
| Budowanie | Brak (pobranie klienta przy pierwszym starcie) | Brak | `pnpm install && pnpm build` (Vite, ~2 s); bundle JS 1,9 MB |
| Zależności | 4 pakiety PyPI + numpy | PySide6 + numpy | pywebview (+ PyGObject/WebKitGTK na Linuksie), ~15 pakietów npm |
| Debugowanie | Python, ale błędy układu bywają nieme (`TransformLayer is constructed with an invalid matrix`) | QML ma czytelne ostrzeżenia, ale błędy PySide (np. segfault przy złej kolejności inicjalizacji) są trudne | Najlepsze narzędzia (devtools, HMR, TypeScript) |

## Ograniczenia frameworków napotkane w praktyce

**Flet**
- Brak kontroli 3D, więc potrzebny był własny renderer programowy z przybliżonym zasłanianiem.
- Domyślny klient desktopowy na Linuksie („light”) nie zawiera rozszerzeń shadcn ani wykresów. Trzeba ustawić `desktop_flavor = "full"`.
- `GestureDetector` nie obsługuje przeciągania prawym ani środkowym przyciskiem. Przesuwanie działa przez Shift + przeciąganie lub przytrzymanie prawego przycisku.
- Brak animacji tekstu i liczb oraz brak animacji koloru `Text`.
- `shad.Dialog` poza `shad.Theme` dostaje schemat Slate. Rozmiar fontu `shad.Tabs` i `shad.Select` jest stały.
- `LineChart` nie ma opcji przycinania serii do obszaru wykresu, więc wartości spoza zakresu osi (błędne odczyty) przycinam w danych.
- Każda klatka sceny to pełny zestaw kształtów wysyłany przez protokół Flet.

**PySide6 / Qt Quick 3D**
- Linie mają zawsze 1 px (brak grubości linii w Qt Quick 3D).
- Wielkość punktów (`POINT_SIZE`) nie działa na D3D i Metal. Dlatego użyłem czworokątów rozwijanych w shaderze.
- Kolory w materiałach nieoświetlanych wychodzą jaśniej (podwójna korekcja gamma), więc trzeba je zlinearyzować w QML.
- `OrbitCameraController` przesuwa tylko z Ctrl i obraca bez ograniczeń. Napisałem własny kontroler z animowanymi widokami.
- `View3D.mapFrom3DScene` wymaga jawnie przypisanej kamery.
- `QQuick3D.idealSurfaceFormat()` wywołane przed `QGuiApplication` powoduje segfault.
- QtGraphs: wygładzanie siatki (`gridSmoothing`) w jasnym motywie rysowało ciemne krawędzie linii, więc je wyłączyłem. W jasnym motywie została cienka szara pionowa linia na 180° (artefakt GraphsView, którego nie udało się wyeliminować).

**PyWebView / React**
- Na Linuksie potrzebne są systemowe WebKitGTK i PyGObject. Na Windows i macOS silnik jest inny (WebView2 / WKWebView), więc wygląd i wydajność trzeba sprawdzić osobno.
- drei `<Html>` gubił jedną z trzech etykiet, więc zastąpiłem go własną projekcją do nakładki DOM.
- Dwa środowiska uruchomieniowe (Python i JS) oraz krok budowania. Wszystko, co przechodzi przez most, jest serializowane do JSON.
- Największe zużycie pamięci (osobne procesy WebKit).

## Integracja z backendem Python (ESP32, przetwarzanie danych)

- **Flet**: logika i UI to ten sam proces i język. Odczyt z portu szeregowego (np. `pyserial-asyncio`) może bezpośrednio aktualizować kontrolki w pętli asyncio, bez warstwy pośredniej. Słabością jest strumieniowanie dużych ilości danych do UI (każda aktualizacja idzie protokołem do klienta) i to, że 3D też liczy Python.
- **PySide6**: dojrzały model integracji: `QObject` z właściwościami i sygnałami, `QThread`, a także wbudowany `QtSerialPort`. Dane można wystawiać do QML jako modele (`QAbstractListModel`) albo bufory geometrii (`QQuick3DGeometry`, co już robię dla chmury punktów). Najlepiej nadaje się do strumienia 2 × 100 Hz i rosnącej chmury punktów.
- **PyWebView**: backend w Pythonie jest osobną warstwą. Już teraz dane przychodzą przez `window.pywebview.api.get_data()`, a FPS jest raportowany z powrotem do Pythona. Strumień na żywo wymagałby wypychania partii przez `window.evaluate_js` albo odpytywania API, z serializacją JSON. Dla 200 próbek/s jest to wykonalne, ale wymaga zaprojektowania batchowania. Zaletą jest wyraźny podział frontend/backend i możliwość uruchomienia UI w przeglądarce.

## Wnioski

- Jeśli priorytetem jest **wygląd i jakość komponentów**, najszybciej i najwierniej daje je **PyWebView + React**. To najbogatszy ekosystem, ale kosztem dwóch języków, kroku budowania i większej pamięci.
- Jeśli priorytetem jest **3D, płynność i integracja z Pythonem**, najlepiej wypada **PySide6 + Qt Quick 3D**. W tym środowisku był najpłynniejszy i najlżejszy, ale każdą kontrolkę trzeba wystylizować samemu.
- **Flet** pozwala zostać w całości w Pythonie i zaskakująco dobrze odtworzył interfejs. Brak natywnego 3D oznacza jednak renderer programowy, który dla prawdziwych chmur punktów nie wystarczy.
