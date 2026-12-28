# Ordering the boards from PCBWay

You place and pay for every order yourself. This page only gets everything ready.

## What to upload
| Board | File | Size | Layers |
|---|---|---|---|
| Keypad | `hardware/pcb/keypad_gerbers.zip` | 80.1 x 26.1 mm | 2 |
| Main | `hardware/pcb/main_gerbers.zip` | 92.1 x 43.7 mm | 2 |

Each zip holds the copper, solder mask, silkscreen and outline layers plus the drill files (made by KiCad from
`make_boards.py`). The two boards are two separate designs, so they are two items in the cart.

## Settings (all the cheap defaults work)
| Setting | Pick | Why |
|---|---|---|
| Board type | Single pieces | |
| Quantity | 5 | the smallest amount; spares for mistakes or a second speaker |
| Layers | 2 | |
| Material / thickness | FR-4, 1.6 mm | standard |
| Min track/spacing | 6/6 mil or bigger | the boards use 0.25 mm tracks and 0.2 mm gaps (about 10/8 mil) |
| Min hole size | 0.3 mm or bigger | smallest hole is the 0.4 mm via |
| Solder mask | Green (cheapest and fastest), or White to match the case | the boards are hidden inside anyway |
| Silkscreen | White (Black if the mask is white) | |
| Surface finish | HASL lead free | easy to solder |
| Copper | 1 oz | |
| Assembly / stencil | No | you solder them; the 10 small parts are the big 1206 size. Want PCBWay to solder them? See `ORDER_ASSEMBLY.md` |

## Steps
1. Open pcbway.com > PCB Instant Quote. Fill in the size and quantity of the first board, press Calculate.
2. Pick the shipping method to Thailand and check the total.
3. Add to cart, then upload that board's Gerber zip when asked.
4. Repeat for the second board.
5. PCBWay's engineers check the files (usually within a few hours) before you pay. If they ask a question by email,
   it comes to your Gmail.
6. Pay, then wait for the boards (a few days to make, plus shipping).

Note: PCBWay's student sponsorship (Future Innovators) is once per applicant, and it is planned for the watch
project, so this page assumes a normal paid order.

## Printing the case
You print the case yourself (about 241 g of PLA, ฿110-145 of filament). PCBWay also prints parts if you ever want
resin or nylon versions: upload the STL files from `case/stl/` on their 3D printing quote page.

## Quote
See the bottom of this page (filled in once the quote is read from PCBWay's own pages).
