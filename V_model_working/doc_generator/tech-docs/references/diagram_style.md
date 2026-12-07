# Diagram style

The house style (`assets/plantuml_style.iuml`) is applied to every PlantUML diagram automatically:
Roboto 11 pt (licensed brand font, Chỉ thị 7507/CT-CNVTQĐ), 200 DPI, accent #1F3A68, no shadows. Do not set colours, fonts or `skinparam` in a
diagram — per-diagram styling is what makes documents look inconsistent. The engine places figures
at natural size, so diagram text is 11 pt in every figure (close to the 12 pt table text; body text
is 14 pt). A diagram that has to shrink to fit is too big — re-lay it out or split it.

## Size budget
- Width: 16 cm of text ≈ **1260 px at 200 DPI** (natural PNG width). Height: ≤ 20 cm ≈ 1570 px.
- Check `file build/techdocs/diagrams/<name>-*.png` for the natural size, or read the build's
  `WARN … shrunk to NN%` line.
- Keep labels short (≤ 25 characters per line; break with `\n`), use short participant aliases.
- Component diagrams: top-to-bottom is the default; put elements of one layer on one row with
  horizontal arrows (`A -right-> B`) or `together { }` instead of `left to right direction`, which
  turns every chain sideways and usually overflows.
- Sequences: ≤ 5 participants for portrait; put long text in notes (`note right`) only when needed.
- Activities: prefer `switch`/`if` with short branch labels; long branches make the figure wide.

## Alignment (straight, lined-up arrows)
The house style draws right-angled connectors (`linetype ortho`) with generous spacing. What still
makes a figure look messy is placement and labels, so:
- Keep boxes of one layer on one row and connected boxes in one column: declare them in reading order,
  use `-right->`/`-down->` for the intended direction, and `A -[hidden]down- B` or `together { }` to
  pin alignment when the layout engine drifts.
- One arrow per relationship; merge parallel arrows into one with a combined label.
- Labels: ≤ 2 short lines, on the longer (usually vertical) segments; never a 2-line label on a short
  horizontal arrow between neighbouring boxes — it collides with the boxes. Move long explanations to
  the text or a `note`.
- No arrow characters (→, ->) inside labels: write "IRQ_FORCE đến host", not "IRQ_FORCE → host".
- After every change look at the rendered figure at 110 DPI: no label touching a line, box or another
  label; arrows meet boxes at right angles.
- Measured limits under right-angled routing (pass 2, 2026-10-11):
  - A horizontal arrow between two neighbouring boxes gets about 146 px, so its label fits only
    ~8 characters on one line ("message", "op", "raise IRQ"); put longer text on vertical segments,
    inside the boxes, or in the document text.
  - Column alignment is most reliable with equal box widths in a column; hidden links and
    `together {}` can pull a column off centre.
  - A line into a `frame`/`node` container can cross its centred title: use a plain box, a two-line
    title, or move the container so the line enters from the side.
  - State diagrams: no self-loops (write the event inside the state), merge parallel transitions
    with a composite state, keep transition labels to one or two words.
  - Activity diagrams: prefer `if`/`elseif` over `switch` (case labels touch the lines); loops without
    back-edge labels.
  - Sequences: guards ≤ 3 words (`[invalid]`), labels ≤ 2 lines, so nothing crosses a lifeline.

## Which diagram answers which question

| Question the reader has | Diagram | Tool |
|---|---|---|
| What is inside / outside the system, who talks to it? | Context (component or deployment) | PlantUML `component`/`node` |
| What are the parts and how do they connect? | Component | PlantUML `component`, `interface` |
| Where does each part run (CPU, NPU harts, host PC)? | Deployment | PlantUML `node` |
| In what order do messages happen (boot, load, job, error)? | Sequence | PlantUML sequence |
| What states can it be in and what moves it between them? | State machine | PlantUML `state` |
| How does an algorithm or procedure flow? | Activity | PlantUML activity (`start`, `:step;`, `if`) |
| How is memory laid out? | Memory map | Table first; optional Graphviz `record` stack |
| How do items trace to each other? | Allocation table (`allocation` block) | — |

## Conventions

- One diagram per file in `paths.diagrams`, named `<doc>_<what>.puml` (`sad_job_sequence.puml`).
- Element names = the names used in the text and in the code (component names, SD IDs, function
  names). Put the design ID in the label when it exists: `component "Executor\n(NPU_SD_0006)" as EXE`.
- Labels use English technical terms (same policy as the prose); captions may be Vietnamese.
- Keep ≤ 12 boxes or ≤ 15 messages per diagram; split by phase (boot / load / job / error) instead of
  one diagram for everything.
- The page is portrait (16 cm of text width). Component/deployment diagrams lay out top-to-bottom by
  default — keep that; `left to right direction` only for chains of ≤ 4 boxes. The build prints
  `WARN … shrunk to NN%` when a figure had to be scaled below 80 %: treat it as a defect and re-lay
  out or split the diagram.
- Sequence diagrams: `hide footbox`, `autonumber` when the text refers to steps, group phases with
  `== Phase ==`, show timeouts and error branches with `alt`/`else`.
- State machines: every state reachable, every transition labelled with its trigger (and guard).
- Do not draw what a table says better (register fields, memory regions with addresses).
- Always give the figure a caption and refer to it from the text with `[[fig:id]]`.

## Examples

Sequence:
```
@startuml
hide footbox
autonumber
participant "Host driver" as H
participant "NPU FW hart 0" as F0
participant "NPU FW hart 1" as F1
== Submit ==
H -> H : poison outputs (0x6F)
H -> F0 : cmd ring slot + producer index, CTRL.GO
F0 -> F0 : invalidate inputs, validate job
F0 -> F1 : epoch++ (start stream 1)
== Execute ==
par
  F0 -> F0 : run stream 0
else
  F1 -> F1 : run stream 1
end
F1 --> F0 : done_epoch1 = epoch
F0 -> F0 : flush outputs
F0 --> H : JOB_DONE in rsp ring, IRQ_FORCE
@enduml
```

State machine:
```
@startuml
[*] --> BOOT
BOOT --> READY : BIB valid
BOOT --> BOOT_FAIL : BIB/HW signature invalid
READY --> BUSY : SUBMIT_JOB
BUSY --> READY : JOB_DONE
READY --> READY : RESET (unload models)
BUSY --> FAULT : trap
FAULT --> READY : warm restart
@enduml
```

Component:
```
@startuml
left to right direction
node "VtCPU (host)" {
  component "Test apps" as APP
  component "Driver core\n(NPU_SD_0009)" as DRV
}
node "NPU 2C2G" {
  component "IPC\n(NPU_SD_0002)" as IPC
  component "Executor\n(NPU_SD_0006)" as EXE
}
database "Shared DRAM" as MEM
APP --> DRV
DRV --> MEM : rings, buffers
DRV --> IPC : CTRL.GO
IPC --> EXE
@enduml
```
