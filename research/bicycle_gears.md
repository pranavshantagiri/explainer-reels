# Bicycle gears: "One pedal turn. Three wheel turns."

Series: Why It Works. Target length: about 32 s. Narration: 82 words.

## 1. Mechanism in plain words

### Parts (model these)
| Part | Shape | Typical real values | Notes for the model |
|---|---|---|---|
| Chainring (front sprocket) | Toothed disc bolted to the cranks | Road "compact": **50/34 T** (Shimano 105 FC-R7100). Classic road: 53/39. Touring triple: 48-38-28. MTB 1×: one ring, about 30-34 T. | Use a single **34 T** ring to keep it simple |
| Cranks and pedals | Arms from the axle to the pedals | 160-175 mm long (Shimano FC-R7100 range) | Show one arm and its pedal, with a foot or force arrow |
| Cassette (rear cogs) | Stack of toothed discs on the rear hub. The **largest cog sits closest to the wheel.** | Road: **11-34 T** (Shimano 105). Classic close-range: 12-21. MTB 1×12: **10-50 T** (Wikipedia) | Simplify to 2-3 cogs: **11 T** and **34 T** (optionally 21 T) |
| Chain | Roller chain: rollers, pins, inner and outer plates | **Pitch ½ in (12.7 mm) on all modern bike chains** (Sheldon Brown). Derailleur roller width 3/32 in. | Links must mesh with the teeth one roller per tooth |
| Rear wheel | Rim, tyre, hub | 700c or 26 in | Add a tick mark or rotation counter on the tyre |
| Rear derailleur (optional) | Cage with two pulleys | - | Can be left out or ghosted. It only moves the chain sideways and takes up slack. |

**Sprocket sizes (pitch diameter = pitch / sin(180°/N), standard roller-chain formula, computed here):**
| Teeth | Pitch diameter |
|---|---|
| 11 T | 45.1 mm |
| 34 T | 137.6 mm |
| 50 T | 202.3 mm |

Radius is almost exactly proportional to the tooth count. A 34 T cog is the same size as a 34 T chainring.

### How it works (step by step)
1. **The chain carries the same teeth at both ends.** Every tooth the chainring pulls through, the cog also passes one tooth. So **wheel turns per pedal turn = chainring teeth ÷ cog teeth** (Wikipedia: speed ratio ωA/ωB = NB/NA).
   - 34 T ring with an 11 T cog: 34/11 ≈ **3.1 wheel turns per pedal turn**.
   - 34 T ring with a 34 T cog: **1 wheel turn per pedal turn**.
2. **Leverage.** Your foot on the crank pulls the chain with some force. On the cog, that same chain force acts at the cog's radius. **A bigger cog means a longer lever, so more twisting force (torque) on the wheel.** For a chain, torque out ÷ torque in = teeth out ÷ teeth in (Wikipedia, Mechanical advantage: TB/TA = NB/NA). With the 34 T cog the wheel gets about 3.1 times the torque it gets with the 11 T cog, for the same push on the pedal.
3. **The trade.** Energy is conserved (ignoring a few percent of friction loss). More torque at the wheel means fewer metres per pedal turn. A "low" gear (small chainring, big cog) needs **faster pedalling with less force** for the same speed (Wikipedia, Bicycle gearing; Sheldon Brown).

The chain's **top run** carries the tension. Viewed from the drive side (right side), with the bike facing right, the chainring, cog and wheel all turn **clockwise**, and the top run moves forward toward the chainring.

## 2. Sources
1. Wikipedia, "Bicycle gearing": https://en.wikipedia.org/wiki/Bicycle_gearing. Says the gear ratio depends on crankset teeth ÷ rear sprocket teeth, and a lower gear means "a faster cadence, but with less force". Gives typical tooth counts (39-53, 12-21, 28-38-48 / 12-28, 1×12 10-50) and drivetrain efficiency of 88-99%.
2. Wikipedia, "Mechanical advantage" (chain drives and bicycle example): https://en.wikipedia.org/wiki/Mechanical_advantage. Gives the chain speed ratio NB/NA and torque ratio TB/TA = NB/NA, and the note that "even in low gear the MA of a bicycle is less than 1".
3. Sheldon Brown, "Everything You Wanted to Know About Gears": https://www.sheldonbrown.com/gears.html. Says "small front, large rear give the lower gears", and lower or easier gears make the pedals easy to turn.
4. Sheldon Brown glossary (chain): https://www.sheldonbrown.com/gloss_ch.html. Pitch is "1/2" on all modern bicycle chain".
5. Exploratorium, Science of Cycling, gears: https://annex.exploratorium.edu/cycling/gears1.html. Explains counting teeth for the ratio (54/27 = 2:1), and that for steep hills riders pick a gear that turns the pedals many times to turn the wheel once.
6. Shimano 105 FC-R7100 crankset (50-34T, 160-175 mm): https://bike.shimano.com/en-US/product/component/shimano105-r7100-di2/FC-R7100.html, and Shimano's 105 12-speed news release (11-34T and 11-36T cassette): https://bike.shimano.com/en-US/information/news/shimano-delivers-premium-mechanical-road-shifting-with-new-12-sp.html.

## 3. Facts checked
| Script claim | Source |
|---|---|
| One pedal turn can give three wheel turns | 34/11 = 3.09, from the speed ratio in Wikipedia "Mechanical advantage". A 34 T ring and 11-34 cassette exist on Shimano 105. |
| A bigger back cog makes hills easier | Sheldon Brown (large rear = lower, easier gear); Exploratorium (steep hills: many pedal turns per wheel turn) |
| The chain moves the same number of teeth at front and back | Wikipedia "Mechanical advantage" (chain speed is the same on both sprockets, ratio set by teeth) |
| With 34 teeth up front, an 11-tooth cog spins the wheel about three times, a 34-tooth cog once | Gear ratio = front teeth ÷ rear teeth (Wikipedia "Bicycle gearing"; Exploratorium) |
| The big cog is a longer lever, so the same chain pull twists the wheel harder | Torque ratio TB/TA = NB/NA (Wikipedia "Mechanical advantage"); radius proportional to teeth |
| On a hill: more pedal turns, less force each | Wikipedia "Bicycle gearing" (lower gear: faster cadence, less force) |
| Same work, spread out | Power = torque × speed, equal on both sprockets for an ideal drive (Wikipedia "Mechanical advantage"). Real drives lose about 1-12% (Wikipedia "Bicycle gearing"), so "same work" is correct to first order. |

## 4. Accuracy traps
- **Bigger rear cog = LOWER gear.** The ratio front ÷ rear gets smaller. Never call it a "higher" or "bigger" gear on screen.
- **Front and rear work in opposite directions.** A smaller chainring is easier, but a bigger cog is easier. Don't let a graphic imply "bigger is always easier".
- **Gears do not create energy or "multiply your strength" overall.** Even in the lowest gear, the force pushing the bike forward at the tyre is *less* than your foot force, because the crank (about 17 cm) is shorter than the wheel radius (about 33 cm). Wikipedia: "even in low gear the MA of a bicycle is less than 1". So say "twists the wheel **harder than the small cog does**". It is a comparison, not "multiplies your force".
- **"Easier" means less force per turn, not less energy.** Climbing the same hill takes the same energy. You simply spread it over more pedal turns.
- **The top run of the chain is the taut one.** Don't animate the bottom run as if it pulls. All rotations go clockwise from the drive side.
- **The chain doesn't "jump" teeth.** It meshes one roller per tooth on both sprockets. If the visible link speed differs between the front and the back, that is a rendering error.
- **The largest cog sits closest to the wheel,** and the smallest is on the outside.
- Don't use "gear inches" or "gain ratio" in the narration. They are correct but jargon.

## 5. Hooks (pick one)
1. **"One pedal turn. Three wheel turns."** Wheel with a turn counter spinning 3.1 turns for one crank turn, then a cut to a 1:1 match. **CHOSEN.** It is a number you can see and check, something moves at frame 1, and it sets up the "but then why..." question.
2. "Your bike has a lever you can't see." Intriguing, but abstract for the first 2 s.
3. "Why do pros shift to the biggest cog on hills?" A question as the hook means nothing surprising moves, and "pros" adds nothing.

## 6. Script (82 words)
> **[Hook 0-2s]** One pedal turn. Three wheel turns.
> **[Question 2-6s]** So why does a bigger back cog make hills easier?
> **[Step 1 6-12s]** The chain moves the same number of teeth at the front and back.
> **[Step 2 12-19s]** With 34 teeth up front, an 11-tooth cog spins the wheel about three times. A 34-tooth cog: once.
> **[Step 3 19-25s]** But the big cog is a longer lever, so the same chain pull twists the wheel harder.
> **[Payoff 25-31s]** On a hill: more pedal turns, less force each. Same work, spread out.
> **[Loop 31-33s]** Small cog, fast. Big cog, strong.

Note for the voice: say "34" as "thirty-four" and "11-tooth" as "eleven-tooth". Put a short pause after "once."

## 7. Beat sheet / shot list
| # | Time | Narration line | On screen | What moves, how | Label | Cue word |
|---|---|---|---|---|---|---|
| 1 | 0.0-2.0 | One pedal turn. Three wheel turns. | Drive-side view: crank, 34 T ring, chain, 11 T cog, wheel. Counters for "Pedal" and "Wheel". | Crank turns 360 deg (clockwise). Wheel turns 3.1 times, and the counter ticks 1-2-3. | "1 pedal = 3 wheel" | frame 0 |
| 2 | 2.0-6.0 | So why does a bigger back cog make hills easier? | Cassette highlighted. Chain shifts to the 34 T cog. Background tilts to a hill. | Chain slides to the big cog (slide). Scene rotates about 8 deg to a slope. | "Big cog = easier?" | "bigger" |
| 3 | 6.0-12.0 | The chain moves the same number of teeth at the front and back. | Close-up of the top chain run between the sprockets. One tooth on each sprocket glows. | Slow rotation. A coloured link travels from the ring to the cog. The teeth count up together "1, 2, 3...". | "same teeth, both ends" | "same number" |
| 4 | 12.0-16.0 | With 34 teeth up front, an 11-tooth cog spins the wheel about three times. | Split screen, top half: ring + 11 T cog | Crank turns once and the cog turns 3.1 times | "34 ÷ 11 ≈ 3" | "eleven" |
| 5 | 16.0-19.0 | A 34-tooth cog: once. | Split screen, bottom half: ring + 34 T cog (same size as the ring) | Crank turns once and the cog turns once | "34 ÷ 34 = 1" | "once" |
| 6 | 19.0-25.0 | But the big cog is a longer lever, so the same chain pull twists the wheel harder. | Both cogs overlaid. Radius lines drawn from the axle to the chain on each. | Red chain-pull arrow (same length on both). The radius line on the big cog grows. A curved torque arrow on the big cog grows about 3 times. | "longer lever", then "more twist" | "lever" / "twists" |
| 7 | 25.0-31.0 | On a hill: more pedal turns, less force each. Same work, spread out. | Whole bike side view on the slope, big cog | Crank spins faster with a small foot-force arrow. Bike climbs. A small "pedal turns" counter runs fast. | "more turns, less force" | "hill" |
| 8 | 31.0-33.0 | Small cog, fast. Big cog, strong. | Return to the hook framing | Chain shifts back to the 11 T cog and the wheel speeds up (loop to frame 0) | "small = fast / big = strong" | "Small" |

## 8. Modelling notes
- **Minimum set:** a 34 T chainring with one crank and pedal, an 11 T cog and a 34 T cog (optionally 21 T), a chain path along the top and bottom runs, a rear wheel with a marker, and turn counters. The derailleur can be left out. If you show shifting, slide the chain between cogs with a simple ghosted cage.
- **Allowed exaggerations:** draw the chain as a simple link strip with no pin detail; hide the frame or make it see-through; use fewer cogs; space the cogs further apart sideways; use clear colours. The wheel can be smaller than true scale relative to the sprockets, but keep the sprocket sizes accurate.
- **Must stay true:**
  - Tooth counts must match the labels, and the **11 T and 34 T must be drawn at their true size ratio (45 : 138 mm)**.
  - Rotation rates must be exact: cog speed = crank speed × 34/N, and the wheel turns with the cog.
  - The chain moves at the same speed on both sprockets, one roller per tooth.
  - All rotations are clockwise from the drive side.
  - The largest cog sits closest to the wheel.
  - The torque arrow on the 34 T cog must be about 3 times the one on the 11 T cog, not just "bigger".
- **Chain length tip:** if the derailleur is left out and the chain shifts, use two separate chain loops (one per shot) instead of one loop that changes length.

## 9. Instagram caption
One turn of the pedals can spin the back wheel three times. So why does the BIG back cog make hills easier?
The chain moves the same number of teeth at both ends, and a bigger cog is a longer lever: more twist at the wheel, more pedal turns, less force per turn.
Sources: Wikipedia "Bicycle gearing" and "Mechanical advantage"; Sheldon Brown, sheldonbrown.com/gears.html; Exploratorium Science of Cycling.
#howitworks #cycling #physics #engineering #3danimation
