# Channel-First Plan: Free 3D Explainer Reels, Then a Product

Companion to [scenecraft_suite_blueprint.md](scenecraft_suite_blueprint.md). "SceneCraft" is a placeholder: an existing research project uses the name.

## 1. The plan in brief

- **Now:** run an Instagram channel of 25-40 second 3D "how it works" Reels, made by your own pipeline with free tools.
- **Why this format:** it needs accuracy, readable labels and a consistent look. Prompt-to-video tools struggle with those, and your spec-and-blocks approach is built for them.
- **Later:** the channel becomes the demo reel, and the pipeline becomes the product.
- **Automation rule:** automate production, not judgement. You approve every script and every final video.

### Assumptions (change these if wrong)
- "Paid" means existing auto-content tools charge subscriptions, and you want to avoid that cost.
- You work alone, about 10-12 hours a week.
- English first. A second language comes only after the format works.

### Success at the end of 16 weeks
- 30 or more Reels published
- Under 2 hours of your time per Reel
- Rs 0 in required software or subscriptions
- At least one series that clearly beats your own average
- Five conversations with possible customers

## 2. Constraints

### Your computer

| Found | What it means |
|---|---|
| Ryzen 7 5800HS, 8 cores | Good enough for CPU work, voice and video assembly |
| Integrated AMD graphics, no dedicated GPU detected | **Rendering is the main bottleneck.** Local AI video generation is not realistic |
| 15.4 GB RAM | Small local language models only; don't run one while rendering |
| 45 GB free disk | Delete frames after each approved video; keep specs and finals |
| FFmpeg, Python, Node, Git, Ollama installed | Most of the toolchain is ready |
| Blender not found on PATH | Probably needs installing |

Blender's Cycles renderer probably can't use this graphics chip, so it would run on the CPU. Whether Blender's faster EEVEE renderer is usable is the first thing to test.

**Render budget for a 35-second Reel at 30 fps (1,050 frames)**

| Time per frame | Total render | Verdict |
|---|---|---|
| 1 s | 18 min | Excellent |
| 3 s | 53 min | Good |
| 10 s | 2 h 55 min | Overnight only |
| 30 s | 8 h 45 min | Too slow |

### Instagram
- Its API can publish Reels to professional (creator or business) accounts, from a public video URL or a resumable upload.
- Accounts that mostly post unoriginal content can lose recommendations to non-followers. Third-party reports say templated content posted at volume is also risky, so each video needs its own idea, model and script.
- Recent reports describe an AI-profile label for accounts showing an AI-generated *person*. Avoid AI presenters, and check Instagram's own help page before launch.
- Never use watermarked clips, reposts, or bought followers and engagement.

## 3. Channel concept

**Promise:** "See inside everyday things in 30 seconds."

| Series | Examples | Reusable blocks |
|---|---|---|
| **Inside It** (start here) | Pin-tumbler lock, click pen, zipper, stapler | Cutaway, spring, slider, label |
| **Why It Works** | Bicycle gears, differential, torque wrench | Gears, shafts, arrows |
| **What If** | What if a lock had one pin? What if gears had no teeth? | Same models, changed parameters |

### Format of every Reel

| Time | Beat |
|---|---|
| 0-2 s | Hook: the surprising part is already moving |
| 2-6 s | The question, in one sentence |
| 6-25 s | Open it up and show 3 steps, one idea each |
| 25-32 s | The payoff: everything working together |
| Last 2-3 s | A loop back to the opening, or one specific question |

### Quality bar (a Reel ships only if all are true)
- [ ] The mechanism is correct, checked against two independent sources
- [ ] It makes sense with the sound off
- [ ] All text is readable on a phone and clear of Instagram's buttons and caption
- [ ] Something meaningful moves in the first second
- [ ] Each part appears as it is named
- [ ] No clipping, flicker, floating parts or mispronounced words
- [ ] It teaches one thing a viewer could repeat to a friend

## 4. Free toolchain

| Job | Tool | Watch out for |
|---|---|---|
| 3D | Blender, or three.js if it fails the speed test | Pin one version |
| Scripts | Ollama, or a chat assistant you already have | Treat every fact as unverified |
| Voice | Kokoro (Apache 2.0 weights) | Its Hindi voices are rated lower; test before promising Hindi |
| Word timing | Whisper, small model | Technical words may need correcting |
| Assembly | FFmpeg | None |
| Assets | Your own models; Poly Haven (CC0) | Record a licence for every asset |
| Music and effects | CC0 or properly licensed audio | A trending song may not be cleared for business use |
| Publishing | Instagram app first, official API later | Never use tools that ask for your password |

Avoid edge-tts. It relies on an unofficial service and is a weak base for a future product.

---

## 5. Phases

### Phase 0: Decide and prove it renders (week 1)
**Goal:** choose the render engine from evidence.

**0.1 Set up**
- 0.1.1 Create the project repository
  - Folders: `specs/`, `blocks/`, `assets/`, `audio/`, `out/`, `research/`
  - Ignore frames, audio caches and secrets
- 0.1.2 Install Blender and record the exact version
- 0.1.3 Free disk space until at least 80 GB is available

**0.2 Speed test**
- 0.2.1 Build one test scene: two gears, one label, studio light, moving camera
- 0.2.2 Render 60 frames at 1080x1920 in EEVEE
- 0.2.3 Render the same at 720x1280 and upscale
- 0.2.4 Render an equivalent scene in three.js
- 0.2.5 Compare time per frame, look and errors on a real phone

**0.3 Choose a look**
- 0.3.1 Save 20 strong reference Reels and note why each works
- 0.3.2 Make 3 still frames in different styles
- 0.3.3 Ask 5 people which they would stop for
- 0.3.4 Fix the palette, font, lighting and label style

> **Gate 0:** use Blender if it averages 5 seconds per frame or less at acceptable quality. Otherwise use three.js. Don't maintain both.

### Phase 1: Three Reels, mostly by hand (weeks 2-4)
**Goal:** prove the quality before automating anything.

**1.1 Research and script**
- 1.1.1 Choose the pin-tumbler lock, click pen and bicycle gears
- 1.1.2 For each topic:
  - Collect two reliable sources and real reference photos
  - Write the one-sentence takeaway
  - Write 65-85 words of narration
  - Write 3 hooks and read them aloud
- 1.1.3 Ask someone unfamiliar with it to explain the script back to you

**1.2 Model and animate**
- 1.2.1 Block out each mechanism with simple shapes
- 1.2.2 Make a rough version with voice and no polish
- 1.2.3 Fix the story at this stage, while changes are cheap
- 1.2.4 Add materials, bevels, lighting and labels

**1.3 Finish**
- 1.3.1 Add voice, captions, effects and quiet music
- 1.3.2 Apply the quality bar
- 1.3.3 Log hours for research, modelling, animation, rendering and fixes

> **Gate 1:** show the Reels to 10 people. Continue if at least 7 can explain the mechanism afterwards. Otherwise fix the format before building the engine.

### Phase 2: The small engine (weeks 4-7)
**Goal:** turn a spec file into a finished Reel with one command.

**2.1 Spec v0.1**
- 2.1.1 Define scenes, narration, objects, camera and labels
- 2.1.2 Add the two things the blueprint's example lacks:
  - Spatial relations: `left_of`, `inside`, `attached_to`, `meshes_with`
  - Word cues: "highlight the spring when the voice says *spring*"
- 2.1.3 Validate with JSON Schema and clear error messages
- 2.1.4 Re-create one Phase 1 Reel as a spec

**2.2 First 12 blocks (only what those Reels needed)**
- 2.2.1 Parts: gear, spring, shaft, housing, pin/slider
- 2.2.2 Motion: rotate, slide, explode/assemble
- 2.2.3 Explanation: cutaway, highlight, label
- 2.2.4 Camera: one push/orbit block
- 2.2.5 Add one test image per block to catch breakage

**2.3 Audio-first timing**
- 2.3.1 Generate the narration for each scene
- 2.3.2 Extract word times
- 2.3.3 Fit the animation to the narration
- 2.3.4 Keep a pronunciation list

**2.4 Rendering and assembly**
- 2.4.1 Draft mode: low resolution, under 5 minutes
- 2.4.2 Final mode: 1080x1920, 30 fps, run overnight
- 2.4.3 Cache by scene, so one changed line re-renders one scene
- 2.4.4 Assemble captions, sound and video with FFmpeg

**2.5 Automatic checks**
- 2.5.1 Text stays inside the safe area and on screen long enough
- 2.5.2 Contrast is readable
- 2.5.3 The named part is visible when mentioned
- 2.5.4 No blank frames; audio and video lengths match

> **Gate 2:** the third spec-built Reel needs no more than 2 new blocks and 4 hours of your time. If not, narrow the topics.

### Phase 3: Prepare and launch (weeks 7-8)
**Goal:** launch with a buffer.

**3.1 Account**
- 3.1.1 Choose a name you could also use for the product
  - Check the Instagram handle, domain and existing trademarks
- 3.1.2 Create the account yourself, set it to professional, and turn on two-factor login
- 3.1.3 Write a one-line bio and make 3 cover templates
- 3.1.4 Check Instagram's current AI-label, music and originality rules

**3.2 Content buffer**
- 3.2.1 List 40 topics and score each 1-5 for curiosity, 3D value, block reuse and ease of checking
- 3.2.2 Finish 6 Reels before launching
- 3.2.3 Write captions with sources and a specific first line

**3.3 Launch**
- 3.3.1 Post 3 Reels in the first week, manually
- 3.3.2 Reply to real questions; save them as future topics
- 3.3.3 Pin the strongest Reel

### Phase 4: Find what works (weeks 9-12)
**Goal:** learn from 12 or more posts.

**4.1 Weekly routine (3 Reels, 10-12 hours)**

| Day | Work |
|---|---|
| Monday | Review results and choose 3 topics |
| Tuesday | Research and scripts |
| Wednesday | Specs, voice and rough versions |
| Thursday | Fixes; final renders overnight |
| Friday | Quality check, captions, scheduling |
| Weekend | One new block, or rest |

**4.2 Measure**
- 4.2.1 Record at 24 hours and 7 days: views, average watch time, shares, saves, follows
- 4.2.2 Calculate shares and saves per 1,000 views
- 4.2.3 Compare each Reel with your own median, not with large accounts

**4.3 Experiment**
- 4.3.1 Change one thing at a time, over at least 4 Reels
- 4.3.2 Test in this order: hook, topic type, length, voice
- 4.3.3 Post the same videos to YouTube Shorts as a second signal

> **Gate 3:** after 12-15 posts, double down on any series with at least twice your median shares or saves. If nothing stands out, change the hook and topics first, not the engine.

### Phase 5: Automate the repetitive work (weeks 12-16)
**Goal:** get to 2 hours of your time per Reel without lowering quality.

**5.1 AI assistance**
- 5.1.1 Generate topic ideas from comments and past winners
- 5.1.2 Draft a script and fact list with sources to check
- 5.1.3 Turn an approved script into a spec using existing blocks only
- 5.1.4 Send validation errors back for up to 3 retries, then stop for you

**5.2 Production queue**
- 5.2.1 Track: idea, researched, approved, rendered, checked, scheduled, posted
- 5.2.2 Render a batch overnight and resume after failures
- 5.2.3 Produce a contact sheet so review takes 5 minutes

**5.3 Publishing**
- 5.3.1 Connect the official Instagram API to your own account
- 5.3.2 Keep access tokens in the operating system's credential store, never in specs or Git
- 5.3.3 Publish only items you have marked approved
- 5.3.4 Prevent double posting; alert on failures
- 5.3.5 Collect results into one table automatically

**Two approvals always stay human:** the script facts and the final video.

### Phase 6: Turn attention into customers (weeks 14-20)
**Goal:** one paid job.

**6.1 Create demand**
- 6.1.1 Publish a short "made from one file" behind-the-scenes Reel
- 6.1.2 Add a portfolio page and contact link
- 6.1.3 Make one sample for each of the top 3 customer groups below

**6.2 Talk and sell**
- 6.2.1 Contact 10 prospects in each group
- 6.2.2 Ask what they make now, what it costs, how often it changes and who pays
- 6.2.3 Offer a fixed-scope paid pilot with one revision round
- 6.2.4 Track hours and new blocks per job

> **Gate 4:** build self-serve software only after 3 paid jobs from the same kind of customer use mostly the same blocks.

---

## 6. Possible customers

Scores are my judgement, not market data: 5 is best. "Fit" means overlap with what the channel builds.

| Customer | What they would buy | Fit | Can pay | Easy to reach | First test |
|---|---|---|---|---|---|
| **Machinery and equipment makers** | Assembly, service and sales videos | 5 | 5 | 3 | Explode one machine from their CAD |
| **Hardware startups and crowdfunding teams** | Launch video before the product exists | 5 | 3 | 4 | 20-second product reveal |
| **Coaching institutes and ed-tech** | Physics and engineering explainers in several languages | 5 | 4 | 4 | One hard topic in English and one local language |
| **Industrial training and safety firms** | Procedure and hazard videos | 4 | 5 | 3 | One lockout procedure |
| **Medical device companies** | How a device works, for sales and training | 4 | 5 | 2 | Later: accuracy and approval needs are high |
| **Technical creators and educators** | Custom 3D shots for their videos | 5 | 2 | 5 | One free shot in exchange for credit |
| **Online sellers of technical products** | Feature and installation clips | 4 | 3 | 4 | Three clips for one product |
| **Patent and engineering-litigation firms** | Clear animations of a mechanism | 4 | 5 | 2 | Animate a public patent |
| **Museums and science centres** | Looping exhibit explainers | 4 | 3 | 3 | One silent loop |
| **Marketing agencies** | White-label 3D production | 4 | 4 | 4 | Fixed-price trial job |
| **Real estate and architecture** | Walkthroughs | 2 | 4 | 4 | Skip: crowded and needs different blocks |

**Test first**
1. Coaching institutes and ed-tech: the channel itself is the sample.
2. Hardware startups: short decisions and a visible deadline.
3. Machinery makers: the strongest long-term case, but slower to sell to.

Technical creators may pay little, but they are the easiest way to get early credits and introductions.

## 7. Costs

| Item | Cost |
|---|---|
| Required software | Rs 0 |
| Electricity and your time | Real, so track the hours |
| Domain | Optional, only once the name is settled |
| Cloud GPU | Optional; consider only when a paid job covers it |

## 8. Risks

| Risk | Early sign | Response |
|---|---|---|
| Rendering is too slow | Over 5 s per frame | Simplify, use 720p with upscaling, or three.js |
| Every topic needs new models | More than 2 new blocks per Reel | Stay with mechanisms that share parts |
| A factual mistake spreads | Expert corrections in comments | Correct it publicly, replace the Reel, improve the check |
| Videos look templated | Falling watch time | Change the hook, camera and structure, not just the topic |
| You build tools instead of posting | A week without a finished Reel | Freeze engine work until one ships |
| Burnout | Buffer under 3 Reels | Drop to 2 a week |
| Instagram limits or removes the account | Sudden loss of reach | Keep masters and post to YouTube Shorts too |
| Blender licensing | Selling closed add-ons | Sell videos first; get advice before selling software |

## 9. Not now
Visual editor, marketplace, MCP server, Jupyter, style-pack store, second renderer, voice cloning, AI presenters, daily posting, and automated comments or DMs.

## 10. First seven days

| Day | Task | Done when |
|---|---|---|
| 1 | Repository, Blender, disk space | A default scene renders from the command line |
| 2 | Gear test scene | 60 frames are timed in EEVEE |
| 3 | three.js comparison | Both clips are on your phone |
| 4 | Choose the engine; collect references | Gate 0 is decided |
| 5 | Three style frames | Five people have voted |
| 6 | Research the pin-tumbler lock | Two sources and an 80-word script |
| 7 | Rough lock animation with voice | A friend can explain how it works |

## Sources
- [Instagram content publishing](https://developers.facebook.com/documentation/instagram-platform/content-publishing)
- [Instagram originality update, MediaPost](https://www.mediapost.com/publications/article/414773/instagram-algorithm-update-discourages-reposted-co.html)
- [Original-content rules and AI, Versely](https://www.versely.studio/blog/instagram-original-content-rules-are-not-an-ai-ban) (third-party)
- [Instagram AI content rules, Deeporax](https://deeporax.com/blog/instagram-ai-content-rules-2026) (third-party)
- [Blender system requirements, RenderAHouse](https://www.renderahouse.com/blog/blender-system-requirements) (third-party)
- [Kokoro-82M model card](https://huggingface.co/hexgrad/Kokoro-82M)
