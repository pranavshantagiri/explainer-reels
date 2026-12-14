# Pin-tumbler lock: "Your key is a tiny staircase"

Series: Inside It. Target length: about 32 s. Narration: 82 words.

## 1. Mechanism in plain words

### Parts (model these)
| Part | Shape | Count | Notes for the model |
|---|---|---|---|
| Housing (also called the shell, hull or cylinder body) | Block or cylinder with a round bore for the plug and a row of vertical holes above it | 1 | Stays still. The pin holes run from the bore up into the housing. |
| Plug | Solid cylinder that fits the bore. It has the keyway slot along its length, and a row of holes that line up with the housing holes | 1 | The part that turns. A cam or tailpiece sits on the back end. |
| Pin stacks | One hole each, in a straight line from front to back | Typically 5 or 6 (Wikipedia). Model 5. | Pin 1 is the one nearest the front of the lock (MIT Guide). |
| Key pins (bottom pins) | Short round rods. The bottom end is rounded or pointed so the key slides under it. | 1 per stack | **Different lengths.** The length matches the cut depth on the key. |
| Driver pins (top pins) | Flat-ended round rods | 1 per stack | In basic locks they are often all one length. Some designs use 2 driver lengths to make up for a long key pin (mechanical-engineering.com). Using one length keeps the model honest. |
| Springs | Coil springs | 1 per stack | They sit above the driver pins and push the stack **down**, toward the keyway. |
| Key | Flat blade whose top edge has cuts of different depths, one cut per pin position | 1 | The cut depth sets how high that pin stack is lifted. |
| Cam or tailpiece | A lever or bar on the back of the plug | 1 | It turns with the plug and works the bolt mechanism. |
| Shear line | Not a part. It is the seam between the plug and the housing. | - | Draw it as a thin glowing line or plane. |

### Suggested modelling proportions
These are modelling choices for clarity, not claims for the script. A common real pin diameter is about 0.115 in (2.9 mm). That figure comes from a LAB pin catalogue listing found by search, so it is not a strong source.
- Plug diameter: about 4.5 pin diameters. Housing: about twice the plug's height.
- Key pins: lengths of 1.5 to 3 pin diameters, with a visible difference between them.
- Driver pins: all the same length, about 2 pin diameters.
- Springs: about 2.5 pin diameters long at rest.
- Pin spacing: about 1.4 pin diameters, measured centre to centre.

### How it moves (step by step)
1. **No key.** The springs push each stack down until the key pin rests at the bottom of its hole in the plug. Each driver pin is then partly in the housing and partly in the plug, so it sits **across the shear line**. The plug cannot turn. (Wikipedia; US5697239)
2. **Key goes in.** The pins ride up and down over the cuts, and the springs compress and relax.
3. **Correct key fully in.** Each cut lifts its stack to the exact height where the **gap between the key pin and the driver pin sits on the shear line**. The key pins are then entirely in the plug and the driver pins entirely in the housing. (MIT Guide; Wikipedia)
4. **Turn.** Nothing crosses the shear line, so the plug turns. The cam or tailpiece on its back end works the bolt. (Wikipedia)
5. **Wrong key.** If a cut is too shallow, the key pin rises too far and crosses the line. If a cut is too deep, the driver pin stays across the line. Either way the plug is blocked. (MIT Guide: "An incorrect key will leave some of the pins protruding between the hull and the plug.")

## 2. Sources
1. Wikipedia, "Pin tumbler lock": https://en.wikipedia.org/wiki/Pin_tumbler_lock. Covers the plug, keyway, "typically five or six" holes, key pins of various lengths, spring-loaded driver pins, the shear point, the cam or lever that retracts the bolt, and Linus Yale Sr. in 1848.
2. MIT Guide to Lock Picking (Ted the Tool, 1991), Chapter 2: https://www.lysator.liu.se/mit-guide/chapter2.html. Covers the plug and hull, the gap between key pin and driver pin reaching the sheer line, and how a wrong key leaves pins protruding.
3. US Patent 5,697,239, "Pin tumbler cylinder lock..." (Google Patents): https://patents.google.com/patent/US5697239A/en. Covers driver pins pushed by springs against the key, and pins made in selected lengths.
4. Mechanical-Engineering.com, "Lock Design Masterclass Part 2": https://mechanical-engineering.com/lock-design-part-2/. Covers a 5-chamber design, ten pin lengths with two driver lengths, and the spring parameters (0.06 N/mm, about 3 mm stroke).

## 3. Facts checked
| Script claim | Source |
|---|---|
| The plug is the cylinder that turns | Wikipedia; MIT Guide ("The plug is a cylinder which can rotate...") |
| Springs push the pin stacks down | Wikipedia ("pins are pushed down into the plug by the springs"); US5697239 |
| A lock has five pin stacks (we show 5) | Wikipedia: "typically five or six". The script says "five" for the lock on screen, which is true for the model shown. |
| Each stack has a key pin below and a driver pin on top | Wikipedia; MIT Guide |
| The key's cuts lift each stack until its gap meets the shear line | MIT Guide; Wikipedia ("align exactly at the shear point") |
| The shear line is the seam around the plug | Wikipedia ("the point where the plug and cylinder meet") |
| Once no pin crosses the seam, the plug turns | Wikipedia; MIT Guide |
| The cam moves the bolt | Wikipedia ("cam or lever, which activates a mechanism to retract a locking bolt") |
| One wrong step and nothing moves | MIT Guide (a wrong key leaves pins protruding) |

## 4. Accuracy traps (do not show these)
- **Springs push down, toward the key.** They do not push up. Animate the key **lifting** the pins against the springs.
- **Correct key does not mean all pins are pushed to the top.** The gap between the two pins must stop at the shear line. Lifting a pin too far also blocks the lock. Showing a wrong key lifting a pin too high is a good extra.
- **The pins are not all the same.** The key pins must have visibly different lengths, or the key's "staircase" makes no sense. Keep the driver pins uniform.
- **The key does not turn the bolt directly.** The plug turns, and the cam or tailpiece on its back does the work.
- **Holes line up only in one plug position.** After the plug turns, the driver pins rest on the outside of the plug. Do not let them drop into the keyway while it is turned.
- **The shear line is not a part.** Show it as a seam or line and label it, but do not give it thickness.
- Avoid claiming the lock is "unpickable" or giving security advice.

## 5. Hooks (pick one)
1. **"Your key is a tiny staircase."** On screen, the key slides in and the pins climb its cuts. **CHOSEN.** It is concrete, slightly odd, it sets up the question, and the motion starts at frame 1.
2. "Five tiny pins guard your front door." This is plain, and it leans toward fear and security claims.
3. "Why does only one key fit?" A question as the hook is weaker, and nothing surprising moves.

## 6. Script (82 words)
> **[Hook 0-2s]** Your key is a tiny staircase.
> **[Question 2-6s]** How does a staircase open a door?
> **[Step 1 6-12s]** Inside, a cylinder called the plug must turn. Springs push five pin stacks down across it.
> **[Step 2 12-18s]** Each stack has a key pin below and a driver pin on top.
> **[Step 3 18-25s]** The key's cuts lift each stack until its gap meets the shear line, the seam around the plug.
> **[Payoff 25-31s]** Now no pin crosses the seam. The plug turns, and its cam draws back the bolt.
> **[Loop 31-33s]** One wrong step, and nothing moves.

## 7. Beat sheet / shot list
| # | Time | Narration line | On screen | What moves, how | Label (on screen) | Cue word |
|---|---|---|---|---|---|---|
| 1 | 0.0-2.0 | Your key is a tiny staircase. | Close, low angle on the key blade entering a semi-transparent lock. Pins are visible. | Key slides in (slide +X, 1.5 s, ease-out). Pins bob up and down over the cuts. | "a tiny staircase" | frame 0 (motion already running) |
| 2 | 2.0-6.0 | How does a staircase open a door? | Pull back to the whole lock on a door edge, with the key removed | Camera dolly out. Key slides back out. | "How?" | "open" |
| 3 | 6.0-9.0 | Inside, a cylinder called the plug must turn. | Cutaway: front half of the housing hidden. Plug highlighted. | Plug tries to rotate 5 deg and stops (rotate and bounce). | "PLUG" with leader line | "plug" |
| 4 | 9.0-12.0 | Springs push five pin stacks down across it. | Side cutaway of all 5 chambers | Springs extend and the stacks settle down (compress then release). The driver pins sit across the seam. | "5 pin stacks" | "Springs" |
| 5 | 12.0-18.0 | Each stack has a key pin below and a driver pin on top. | Zoom to one stack | Key pin highlights (warm colour) on "key pin", then driver pin highlights (cool colour) on "driver pin" | "KEY PIN", then "DRIVER PIN" | "key pin", then "driver" |
| 6 | 18.0-22.0 | The key's cuts lift each stack until its gap meets | Side cutaway, all 5 stacks | Key slides in. Each stack lifts to a different height, in order from front to back. | none | "lift" |
| 7 | 22.0-25.0 | the shear line, the seam around the plug. | Same view. A thin line glows along the plug edge. | The 5 pin gaps flash as they sit on the line | "SHEAR LINE" | "shear" |
| 8 | 25.0-28.0 | Now no pin crosses the seam. | Front three-quarter view | All gaps sit on the line, with a tick flash on each | "All gaps aligned" | "no pin" |
| 9 | 28.0-31.0 | The plug turns, and its cam draws back the bolt. | Wider view with the bolt visible | Plug rotates 90 deg. Cam on the back rotates. Bolt slides in. | "CAM", "BOLT" | "turns" / "bolt" |
| 10 | 31.0-33.0 | One wrong step, and nothing moves. | Return to the hook framing with a wrong key, one cut too shallow | Wrong key slides in. One key pin rises across the seam (highlighted red). Plug jiggles but does not turn. Hold frame matches frame 0 for the loop. | "1 wrong step" | "wrong" |

## 8. Modelling notes
- **Minimum set:** housing (cutaway), plug with keyway slot, 5 key pins (5 different lengths), 5 driver pins (all one length), 5 springs, key with 5 cuts, cam or tailpiece, and a bolt (a simple box is fine). Add one wrong key for the loop.
- **Allowed exaggerations:** pins 2-3 times larger relative to the plug, wider pin spacing, see-through or ghosted housing, springs drawn as simple helices, and a large difference in cut depth. A straight-edged key with flat-bottomed V cuts is fine. Leave out the keyway's warding grooves.
- **Must stay true:**
  - Every cut height must lift its stack so that the key pin top lands exactly on the shear line. Compute each key pin length as (shear line height minus key cut height at that position).
  - Springs push down.
  - Pins stay in line with their holes. No sideways motion until the plug turns.
  - Driver pins stay fully in the housing while the plug turns.
  - The plug turns about its own axis, and the housing never moves.
- **Leave out:** security pins (spools), master wedges, and the retaining clip.

## 9. Instagram caption
Your key is a staircase, and every step has to be exactly right.
Inside a pin-tumbler lock, springs push pin stacks across the seam of a turning plug. The right key lifts every gap to that seam at once.
Sources: Wikipedia "Pin tumbler lock"; MIT Guide to Lock Picking, ch. 2; US Patent 5,697,239.
#howitworks #engineering #locks #mechanism #3danimation
