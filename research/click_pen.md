# Retractable click pen: "Every click, this little part spins"

Series: Inside It. Target length: about 33 s. Narration: 84 words.

## 1. Mechanism in plain words

The pen uses a **rotary indexing ratchet**. A part that can spin, the rotor (also called the rotating cam or rotary ratchet), turns a fixed step **in the same direction** on every click. The rotor's angled teeth then land in one of two places:
- **On the tips of fixed ribs** inside the barrel. The rotor is held forward, so the tip is out.
- **In the gaps between the ribs.** The rotor slides back, so the tip is in.

The positions alternate as the rotor turns. That is how one button does two jobs.

Terms differ between sources. The fixed part with the ribs or grooves is called the "cam body" (Kotobuki patent), the "first retainer" with ribs (Willtech patent), or loosely the "thrust tube" or "ratchet".

### Parts (model these)
| Part | Shape | Count | Movement |
|---|---|---|---|
| Barrel or fixed cam body | Tube. On its inner wall it has **axial ribs that end in tapered (pointed) tips**, facing toward the writing tip. | 1 tube, **3 ribs** at 120 deg (as in US8029205; US5413428 also has 3 grooves) | Never moves |
| Plunger (button, or "thrust tube" in some pens) | Tube or rod. The back end is the button. The front end is a crown of **pointed, slanted teeth**. Grooves on its side ride on the ribs, so **it slides but cannot rotate**. | 1 | Slides forward when pressed. The spring pushes it back through the rotor. |
| Rotor (rotating cam or rotary ratchet) | Short collar. It has **3 projections, each with 2 tapered teeth and a V-shaped dip (concavity) between them**, plus **3 channels** between the projections that are wide enough to let a rib slide in (US8029205). | 1 | Slides **and** rotates, always in the same direction |
| Refill (ink cartridge) | Long thin tube with a ball tip at the front and a collar or step near the front (the spring stop) | 1 | Slides with the rotor. The rotor pushes on its back end. |
| Spring | Coil spring around the front of the refill, between the nose cone and the refill's spring stop | 1 | Always pushes the refill and rotor **backward**, toward the button (US5413428: "to push refill 2 rearwardly") |
| Nose cone | Tapered front cap with a hole for the tip | 1 | Fixed |

### How it moves (step by step), 3-rib design
Start position: tip in. The ribs sit inside the rotor's channels, and the spring holds the rotor back.
1. **Press.** The plunger slides forward and pushes the rotor forward along the ribs. Once the rotor clears the rib tips, the plunger's slanted teeth press on the rotor's slanted teeth and **twist it a small amount** (half a step). The refill moves forward and the tip comes out further than its writing position. This is the "overtravel".
2. **Release.** The spring pushes the refill and rotor back. The rotor's slanted teeth now hit the **slanted rib tips** and twist **a second small amount, in the same direction**. Each rib tip lands in a V-shaped dip on a projection. The rotor is held forward, so **the tip stays out**. (US8029205: "a first small rotation" on pressing, "a second small rotation" on release.)
3. **Press again.** The plunger pushes the rotor off the rib tips and twists it half a step.
4. **Release again.** The rotor's teeth slide along the rib tips into the **channels** between the projections. The rotor slides back along the ribs, and the spring pulls the refill back, so **the tip goes in**.

Rotation per click (press and release together) is 60 deg in the 3-groove Kotobuki design (US5413428: "60 degrees in this embodiment"), so a full out-and-in cycle is 120 deg. Designs with 2 ribs turn more per click. **Do not state one angle for all pens.**

## 2. Sources
1. US Patent 5,413,428 (Kotobuki & Co., granted 1995), "Writing instrument": https://patents.google.com/patent/US5413428. Describes a fixed cam body with 3 grooves, 3 slits and oblique cam surfaces, a rotating cam, and a spring between the nose cone and the refill's spring stop "to push refill 2 rearwardly". The cam "rotates through... 60 degrees". The press extends the tip, the next press retracts it.
2. US Patent 8,029,205 (Willtech, granted 2011), "Retractable writing instrument": https://patents.google.com/patent/US8029205B2/en. Describes axial ribs ending in tapered tips, a plunger with pointed teeth and grooves that ride on the ribs (so it cannot rotate), and a rotary ratchet with 3 projections × 2 tapered teeth, a concavity that takes the rib tip, and channels that take the ribs. Pressing gives "a first small rotation", releasing "a second small rotation". It says this works "in the well-known manner".
3. Make: "How Does a Retractable Pen Work?" (summarising Bill Hammack, "engineerguy"): https://makezine.com/article/craft/retractable-pen-work/. Covers the cam body, tubular plunger and stop members, and the Parker retractable pen of 1954.
4. Wikipedia, "Retractable pen": https://en.wikipedia.org/wiki/Retractable_pen. Says the cams form "a bistable system" and the spring "provides the tension required to retract the ink cartridge". (Its history line is a trap. See section 4.)
5. Video for reference animation: engineerguy, "How a Retractable Pen Works": https://www.youtube.com/watch?v=MhVw-MHGv4s (linked by Hackaday, 2015).

## 3. Facts checked
| Script claim | Source |
|---|---|
| A part inside spins on every click | US5413428 (rotating cam turns 60 deg per press); US8029205 (small rotation on press and on release) |
| One button both pushes the tip out and pulls it back | US5413428; Wikipedia ("bistable system") |
| Pressing makes the slanted plunger teeth push the rotor forward and twist it | US8029205 (pointed plunger teeth; "first small rotation" on pressing) |
| The rotor is a part that can spin | US8029205 ("rotary ratchet"); US5413428 ("rotating cam") |
| On release, the spring pushes back | US5413428 (spring pushes the refill rearward); Wikipedia |
| The rotor teeth hit the slanted ribs, twist again, and catch on the rib tips, so the tip stays out | US8029205 (tapered rib tips; concavity takes the rib tip; "second small rotation" on release) |
| On the next click the teeth line up with the gaps, the rotor slides back, and the spring pulls the tip home | US8029205 (channels take the ribs); US5413428 (refill "retracted backwardly" by the spring) |
| Same direction, every click | Ratchet geometry in both patents: the rotation steps are all in the same direction (60 deg per press in US5413428) |

## 4. Accuracy traps (this mechanism is often explained wrongly)
- **The spring does not push the tip out.** Your thumb pushes it out. The spring always pushes it **back in**, and the ribs hold it out against the spring.
- **It is not a hook or latch.** Many explainers show a catch that hooks and unhooks. The real mechanism is a **turning** part that steps between rib tips and channels.
- **The rotor never rocks back and forth.** It always turns the same way. Make every rotation keyframe go in one direction.
- **The plunger does not rotate.** It is keyed to the ribs. Only the rotor turns.
- **Overtravel is real.** On each press the tip comes out further than the writing position, then settles back. Show it, because viewers can feel it.
- **The angle per click depends on the design.** It is 60 deg in the 3-groove patent, and Hackaday reader comments describe 180 deg per full cycle, so 90 deg per click, for 2-position-per-half-turn pens. That is informal. Do not say "it turns 180 degrees" or similar in the narration.
- **History trap:** Wikipedia says the retractable pen was "invented and patented in 1888 by John J. Loud". Loud's 1888 patent is usually cited as the first **ballpoint** patent, not a retractable one, so the sources conflict. **Do not use this history line.** "Parker, 1954" (Make, from engineerguy) is safer, but the script does not need any history.
- Not every click pen uses this design. Some use a side clip, a twist, or a heart-shaped push-push cam. Say "inside a click pen like this one", not "every pen".

## 5. Hooks (pick one)
1. **"Every click, this little part spins."** X-ray view: the rotor visibly turns at frame 1. **CHOSEN.** It surprises most people (nobody expects rotation inside a straight pen), it is true, and it is visual straight away.
2. "One button, two jobs. How does it remember?" A good line for the question beat, but nothing surprising moves.
3. "You've clicked this a thousand times. You've never seen this." This is generic clickbait and teaches nothing.

## 6. Script (84 words)
> **[Hook 0-2s]** Every click, this little part spins.
> **[Question 2-6s]** How does one button push the tip out, then pull it back?
> **[Step 1 6-12s]** Press: slanted plunger teeth push the rotor, a spinning collar, forward and twist it.
> **[Step 2 12-20s]** Release: the spring pushes back. The rotor's teeth hit the barrel's slanted ribs, twist again, and catch on the rib tips. The tip stays out.
> **[Step 3 20-26s]** Click again: two more twists line the teeth up with the gaps.
> **[Payoff 26-31s]** The rotor slides back, and the spring pulls the tip home.
> **[Loop 31-33s]** Same direction, every click.

Note: the timings give Step 2 extra time because it holds the key idea (catching on the rib tips). Steps 2 and 3 together still fit the 6-25 s window if the speech is brisk.

## 7. Beat sheet / shot list
| # | Time | Narration line | On screen | What moves, how | Label | Cue word |
|---|---|---|---|---|---|---|
| 1 | 0.0-2.0 | Every click, this little part spins. | Pen in a ghosted (see-through) barrel, vertical, button at top. The rotor is highlighted in a strong colour. | Button pressed and released at frame 0. Rotor turns 60 deg (30 + 30). | "this part spins" | frame 0 |
| 2 | 2.0-6.0 | How does one button push the tip out, then pull it back? | Full pen, tip end in view | Tip extends on "out", retracts on "back" (slide) | "Out? In?" | "out" / "back" |
| 3 | 6.0-12.0 | Press: slanted plunger teeth push the rotor, a spinning collar, forward and twist it. | Cutaway of the mechanism zone. Barrel cut in half, ribs visible. | Plunger slides down (it never rotates). Rotor slides past the rib tips and rotates the first half step. Highlight the plunger teeth on "slanted". | "PLUNGER", then "ROTOR" | "Press" / "rotor" |
| 4 | 12.0-15.0 | Release: the spring pushes back. | Camera pans to the tip end | Spring expands (compress or release block). Refill and rotor slide up. | "SPRING" | "spring" |
| 5 | 15.0-20.0 | The rotor's teeth hit the barrel's slanted ribs, twist again, and catch on the rib tips. The tip stays out. | Back to the mechanism, close-up. Unroll inset optional. | Rotor turns the second half step in the same direction. A rib tip seats in its V-dip with a small flash. Tip held out. | "RIBS", then "Tip OUT" | "ribs" / "catch" |
| 6 | 20.0-26.0 | Click again: two more twists line the teeth up with the gaps. | Same close-up | Plunger presses: rotor turns half a step. Release: rotor turns half a step and the channels line up with the ribs (the channels glow). | "2 more twists" | "Click" / "gaps" |
| 7 | 26.0-31.0 | The rotor slides back, and the spring pulls the tip home. | Pull out to the whole pen | Rotor slides back along the ribs. Refill retracts. Tip disappears into the nose cone. | "Tip IN" | "slides" / "home" |
| 8 | 31.0-33.0 | Same direction, every click. | Match the hook framing | Click: rotor turns again. A curved arrow shows the direction. End on a frame matching frame 0 for the loop. | "same direction" | "direction" |

Optional inset for beats 5-6 (strongly recommended): an "unrolled" flat 2D strip of the rib tips and rotor teeth, showing the sawtooth path. Most viewers understand that more easily than a 3D cylinder.

## 8. Modelling notes
- **Minimum set:** ghosted barrel tube; 3 fixed ribs with pointed (V) front ends; plunger with 6 pointed teeth and 3 grooves fitting the ribs; rotor with 3 projections (2 slanted teeth and a V-dip each) and 3 channels; refill with a spring stop; spring; nose cone.
- **Allowed exaggerations:** make the mechanism zone 3-4 times thicker than the real barrel; colour-code the plunger, rotor and ribs; slow the motion down; make the tooth angles steeper so the twist is obvious; shorten the refill; ghost the barrel.
- **Must stay true:**
  - The rotor turns only one way.
  - The plunger and ribs never rotate.
  - The spring always pushes the refill backward.
  - Each click is two half-steps: one on the press and one on the release.
  - Tip out = rotor held on the rib tips. Tip in = ribs inside the rotor channels.
  - Show overtravel on the press.
  - The 60 deg per click and 3-rib layout come from the patents. Keep the count of ribs, projections and channels equal.
- **Geometry check before rendering:** animate the full 2-click cycle and confirm that no surfaces pass through each other. All tooth slopes must have the same handedness. Copy the arrangement from US8029205's figures.

## 9. Instagram caption
There's a tiny spinning part inside every click of this pen.
A click pen like this one uses a rotating ratchet: each press twists it one step, and it either catches on fixed ribs (tip out) or drops between them (tip in).
Sources: US Patent 5,413,428; US Patent 8,029,205; engineerguy (Bill Hammack) via Make.
#howitworks #engineering #mechanism #3danimation #pen
