# SkyCut D24 protocol notes

These notes describe what this project sends to a D24 over raw TCP. They
are based on experiments and on the command strings found in the
vendor's Windows software; they are not an official specification.

## Transport

- Raw TCP, default port **8080** (some tools use 9100).
- No framing, no length prefix, no acknowledgement.
- The job is ASCII, commands end with `;`.
- `sendall()` returning successfully only means the bytes left the host;
  it does not mean the cutter finished.

## Units and coordinates

- 1 plotter unit = **0.025 mm** = 40 units/mm.
- Integer coordinates.
- The machine frame used here has X along the page height and Y along
  the page width (the converter swaps them); origin is the bottom-right
  of the page for a job without marks.

## Job skeleton

```
IN;
PA;
FSIZE<H>,<W>;
CMD:32,<H>,<W>,<X>,<Y>;
CMD:18,1;
CMD:35,1,2,0;
[TB25,<markH>,<markW>;CT1;]
P0;
FS<force>;
VS<speed>;
U<x>,<y>;
D<x>,<y>;
...
P1;
...
U0,0;
@;@;
```

- `P0` selects the crease tool, `P1` the cut tool.
- `FS` is force, `VS` speed.
- `U` is a pen-up move, `D` a pen-down move.
- The final `@;@;` ends the job.

## Marks: `TB25` and `CMD:32`

`TB25,<height>,<width>;CT1;` declares the registration rectangle and
starts the mark scan (the machine finds the four marks inside it).

With marks, coordinates are **relative to the mark box**, not the page:

```
CMD:32,<pageH>,<pageW>,<markMinX>,<markMinY>;
TB25,<markH>,<markW>;CT1;
```

and each point is:

```
X = (markH - (y - markMinY)) * 40
Y = (markW - (x - markMinX)) * 40
```

Without `CMD:32` mark origin and mark-relative coordinates, the machine
can scan the marks but cut at the wrong place.

## Layer and colour rules in this project

- `Cut` layer only; `Print` is ignored for cutting.
- Black (`#000000`, `black`, `rgb(0,0,0)`, near-black, `cmyk(...,K)`) -> P0, emitted first.
- Any other stroke/fill colour -> P1.
- **All colours except black are P1**.
- **Red** (`#ff0000`, `red`, `rgb(255,0,0)`, near-red such as `#ed1b24`,
  `cmyk(0,M,Y,0)`) -> P1, emitted **last**.
- Green, blue and every other P1 colour are ordinary: inner-first, before red.
- `Mark` layer supplies the `TB25` box; the direction triangle (`TMark`)
  is excluded from the box.
- Closed P1 outlines get the overcut tail; open P1 paths are not closed.

## Known unknowns

- `TB25` vs `TB26` and the exact ARMS mode for every firmware version.
- `CMD:103,0/5` (by-colour mode) is not sent by this project.
- Force/speed units and whether `FS`/`VS` are honoured by every D24
  firmware.
- There is no status channel; a physical test is the only confirmation.
