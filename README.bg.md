# CameraCut D24 — чиста инсталация

Linux пакет за **SkyCut D24** (WiFi, TCP порт 8080) с **TraceDraw**.
Конверторът е **standalone Python** — **не е нужен Inkscape**.

## Какво има в папката

```
cameracut-d24/
├── install.sh                 инсталатор за текущия потребител
├── README.md                  този файл
└── files/
    ├── frmCameraCut.gms       готов VBA проект (най-лесен за зареждане)
    ├── CameraCutMacros.bas    VBA модул (резервен вариант)
    ├── frmCameraCut.frm       VBA форма (резервен вариант)
    ├── d24_watch.py           watcher: queue -> WiFi
    ├── d24_watch_loop.sh      watcher с автоматичен рестарт
    ├── d24_svg.py             standalone SVG -> D24 HPGL
    ├── vendor/svgelements/    pure-Python SVG parser (вграден)
    └── watch.json             настройки по подразбиране
```

## Изисквания

- Linux
- **TraceDraw 0.53+**
- Python 3
- D24 и компютърът в една WiFi мрежа

**Inkscape не е нужен.**

## Инсталация

1. Копирай папката на новия компютър.
2. Отвори терминал в нея и пусни:

```bash
chmod +x install.sh
./install.sh
```

Инсталаторът създава:

- `~/.config/cameracut/d24_watch.py`
- `~/.config/cameracut/d24_svg.py`
- `~/.config/cameracut/vendor/svgelements/`
- `~/.config/cameracut/d24_watch_loop.sh`
- `~/.config/cameracut/watch.json`
- `~/.cut-out/queue`, `~/.cut-out/sent`, `~/.cut-out/failed`
- `~/.config/autostart/cameracut-watch.desktop`
- `~/Desktop/Start CameraCut Watcher.desktop`
- `~/.config/cameracut/vba/` с VBA файловете

Watcher-ът се стартира веднага. При следващ login ще тръгва сам.

## Зареждане на макроса в TraceDraw

Инсталаторът копира `frmCameraCut.gms` в `~/.config/tracedraw/macros/`,
затова TraceDraw го зарежда при старт.

1. Стартирай TraceDraw.
2. **Tools > Macros > Run Macro...** → `ShowCameraCut`

Ако не се появи, зареди ръчно от
`~/.config/cameracut/vba/frmCameraCut.gms`.

Ако `.gms` не се зареди, зареди двата файла заедно:

- `CameraCutMacros.bas`
- `frmCameraCut.frm`

Формата е **modeless** — може да работиш по чертежа, докато е отворена.

## Работа

Формата има:

- Knife offset
- Overcut
- Mark distance (по подразбиране **1 mm**)
- L arm (10 mm)
- Line thickness (1 mm)
- Triangle (по подразбиране **3 mm**)
- D24 IP / Port
- **Save settings**
- **Add marks**
- **Remove marks**
- **Send D24**
- **Close**

### Слоеве

- **Mark** — най-отгоре; маркери, печата се, не се реже.
- **Cut** — под Mark; реже се. Може да съдържа:
  - черно = **P0** (crease, първо)
  - **всички останали цветове = P1** (cut)
  - **червено = P1, но винаги последно**
  - разпознават се и CMYK (`cmyk(...)`) и близки черни/червени нюанси
  - зеленото, синьото и т.н. са обикновени P1 — нямат специален ред
- **Print** — най-отдолу; печата се, **не** се реже.

`Add marks` създава липсващите слоеве и L-марките. `Send D24` изнася само
`Cut` + `TB25` от `Mark`; `Print` не влиза в job-а.

### Send D24

1. Настрой стойностите.
2. **Save settings** — записва всички настройки в `~/.config/cameracut/form.ini`. В заглавието на формата пише `P0 black P1 other red last`.
3. **Add marks**, ако ти трябват маркери.
4. **Send D24** — временно прави `Cut` printable, експортва SVG в
   `~/.cut-out/queue` и после връща `Cut` non-printable.
5. Watcher-ът го конвертира и го праща на D24 по WiFi.

## Натиск и скорост

По подразбиране новият конфиг е с `"use_machine_fs": true` — не се пращат
`FS`/`VS` и D24 ползва настройките от панела си. Ако искаш стойностите от
конфига, сложи `false`.

## Add marks при празен Cut

**Add marks** първо проверява дали слоят `Cut` съществува и има обекти.
Ако няма, показва `No objects in Cut. Select paths and press Move to Cut
first.` и **не създава** Mark/Print/Cut слоеве. Слоевете се създават само
когато реално могат да се добавят маркери.

Във формата има и кратък ред:
`1) Select paths and press Move to Cut   2) Add marks   3) Send D24`.

Бутонът **Create layers** създава `Mark`, `Cut` и `Print` в този ред
(Mark отгоре, Cut по средата, Print отдолу), без да добавя маркери. Не
трие съществуващи обекти.

## Move to Cut

В главната CameraCut форма има бутон **Move to Cut**. Селектирай пътищата
в TraceDraw и натисни бутона — всички селектирани обекти се местят в слоя
`Cut`. Ако слоят не съществува, се създава; ако няма селекция, показва
съобщение. Бутонът само мести обектите, не създава contour.

## Настройки в TraceDraw

В главната CameraCut форма има двете чекбокс отметки:

- **Use per-colour settings**;
- **Use machine force/speed**.

Те са взаимно изключващи се. Включването на per-colour маха machine
force/speed и активира бутона **Settings**. Включването на machine
force/speed изключва per-colour и деактивира бутона **Settings** (старият
single-pressure режим).

Бутонът **Settings** отваря VBA формата за цветовете. Тя съдържа tool
(`P0`/`P1`), force, speed и order за black/green/yellow/red/other. Tool и
Order са dropdown-и (Order може и да се въведе ръчно).

Order по подразбиране е `none` за всеки цвят. **Цвят с Order = `none` не
се реже.** Задай номер само на цветовете, които искаш да се режат
(например yellow = 1, red = 2). Числата трябва да са уникални: при избор
на заета стойност двата цвята си разменят реда; Save отказва дубликати.
Няколко цвята могат да останат `none`.

**Save** записва `~/.config/cameracut/color_rules.ini`. Конверторът го чете
и той има приоритет пред съответните полета в `watch.json`. Няма профили
по медии и няма отделна desktop програма. Knife/overcut/marks/host остават
в CameraCut формата.

`use_colors: true` включва per-color режим (примерно kiss-cut).

- `tool` е `P0` или `P1`;
- `force` и `speed` са FS/VS за този цвят;
- `seq` е редът на рязане (по-високо = по-късно);
- `black`, `green`, `yellow`, `red` и fallback `other`;
- може и точен цвят като `"#ff8800"`;
- при `use_machine_fs: true` FS/VS не се пращат и тези стойности нямат ефект;
- `use_colors: false` пази старото поведение (black P0, other P1, red last);
- Ако не ползваш VBA Settings формата, редактирай тези стойности в
  `watch.json` и не оставяй `color_rules.ini`.

Пример: натискът за `green` е 20, а за `red` — 60; `green` се реже преди
`red`. Това е kiss-cut/различен натиск по цвят.

## Watcher и конвертор

- Следи `~/.cut-out/queue`.
- `.svg` -> `d24_svg.py` -> `.d24` -> TCP 8080.
- VBA експортва първо като `.tmp.svg` и после го преименува; watcher-ът
  игнорира `.tmp.` файловете.
- `.d24` -> праща директно.
- Успешните отиват в `~/.cut-out/sent/`.
- Грешките отиват в `~/.cut-out/failed/`.
- Лог: `~/.cut-out/watch.log`.
- Статус: `~/.cut-out/status.json`.
- При успех/грешка има desktop notification (ако `notify-send` е наличен).
- При неуспешно свързване прави до 3 опита; частично изпратен job не се
  повтаря, за да не се изреже два пъти.

Конверторът е pure Python (`svgelements` е вграден) и **не вика Inkscape**.

Ако watcher-ът не работи:

- двоен клик на **Start CameraCut Watcher** на Desktop, или
- излез/влез в сесията (autostart).

## Настройки

`~/.config/cameracut/watch.json` (пълният конфиг):

```json
{
  "host": "192.168.0.233",
  "port": 8080,
  "knife": 0.30,
  "knife_mode": "pivot",
  "corner_angle": 30,
  "overcut": 1.00,
  "compensation": "miter",
  "crease_force": 40,
  "crease_speed": 7,
  "cut_force": 55,
  "cut_speed": 7
}
```

`knife` е реалното разстояние от върха на острието до оста на въртене
(blade offset, mm). `knife_mode: "pivot"` пуска точния модел: контурът остава
номинален, а оста описва дъга около върха на ъглите. Други стойности:
`"offset"` (стар пълен офсет), `"ear"` (евристика), `"none"`.
`corner_angle` е минималният ъгъл за дъга.

Отворените P1 цепки (прави линии) получават **lead-in/out** с `knife` в двата
края, без overcut. Дължината им остава номинална — 20 mm цепка си остава
20 mm.

Може да се редактира ръчно.

VBA формата пише всичките си настройки в `~/.config/cameracut/form.ini`.
Watcher-ът чете `watch.json`, после стария `form.json` (ако го има), после
`form.ini`; така `queue`, `compensation` и силите **не се губят**, а стойностите
от формата имат приоритет.

## Големи job-ове

Големите файлове се пращат на 64-байтови парчета с малка пауза
(`chunk_size`, `chunk_delay`), за да не препълнят буфера на D24.
Ако машината пак спира, намали `chunk_size` или увеличи `chunk_delay`.

## Проблеми

**Нищо не тръгва след Send D24**
- Watcher-ът не работи: пусни **Start CameraCut Watcher**.
- Виж `~/.cut-out/watch.log`.
- Виж `~/.cut-out/queue` — ако файлът е там, watcher-ът не го обработва.

**Файлът отива в failed**
- Няма слой `Cut` или е празен.
- Конверторът не намира пътища в `Cut`.
- Виж последния ред в `~/.cut-out/watch.log`.

**D24 не мърда**
- Провери IP/порт: `192.168.0.233:8080`.
- Провери, че D24 е в същата мрежа и е в режим за WiFi/HPGL.
- TCP тест:
  ```bash
  python3 -c "import socket; s=socket.create_connection(('192.168.0.233',8080),5); print('OK'); s.close()"
  ```

**Формата блокира TraceDraw**
- Трябва да е `Show 0` (modeless); ако ползваш стар `.gms`, зареди новия.

**Маркерите са огромни**
- VBA работи в мм след `ActiveDocument.Unit = cdrMillimeter`.
- Ако ползваш стар проект, зареди новия `.gms`.

## Деинсталация

От папката на инсталатора:

```bash
./uninstall.sh
```

Скриптът:

- спира watcher-а;
- маха `~/.config/cameracut`, `~/.cut-out`;
- маха autostart и Desktop launcher;
- маха макроса от `~/.config/tracedraw/macros`;
- маха `~/.config/cameracut/vba`;
- маха стария `d24-send`;
- **не пипа** Inkscape плъгините (`cameracut_d24`, `skycut_v5_*`);
- чисти само CameraCut записите от TraceDraw `settings.json`
  (прави backup на файла).

**Не** изтрива папката на инсталатора и ZIP-а.

След това рестартирай TraceDraw.

## Забележки

- `.gms` проектът е готов за зареждане; `.bas` + `.frm` са резервен вариант.
- VBA използва `Environ("HOME")`, така че работи при различен потребител.
- `Send D24` не изисква терминал, Export диалог или Inkscape.

## Лиценз

GPL-3.0 — виж [LICENSE](LICENSE). Вграденият `svgelements` е MIT; виж
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
