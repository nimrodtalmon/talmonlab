# The live room: real phones

Stage 1 of Nahil, with a server in the middle. A member opens one page on a phone (or a
laptop); a model downloads once and runs inside the browser; the device joins the room and
does real model calls for the room's jobs. Built on 31 December 2026, not yet on the lab's
server (see "Putting it on the server").

## What a member does

1. Opens `phone` (on the lab's server: https://talmonlab.bgu.ac.il/nahil/phone) and signs in
   with the lab account (the same name and password as the lab's model page).
2. Picks a model and presses the one button. The small model (0.6 GB) is for a phone; the mid
   and the large ones (2.8 and 3 GB) are for a laptop. The download happens once per browser.
3. The page measures the device's speed and joins. From then on it takes work by itself. The
   page must stay open with the screen on; when it is closed or hidden for half a minute the
   room drops the device, and it joins again by itself when the page is back.
4. On the "ask" tab: a question, with or without a text to read in; or a ready sample (eight
   generated documents and a question whose right answer is shown afterwards).

## The rules of a live job

The ones the experiments recommend (RESULTS.md, "What a community should adopt"), fitted to
who is in the room:

1. Every passage is read by two devices, chosen by lot, each device getting the same number.
2. Devices with the mid model read when there are any; otherwise those with the small one do.
3. The strongest device writes the final answer, and when anybody else can read it does only
   that.
4. The lab's own machine, with the large model, takes part as one more member unless the
   asker switches it off. It sleeps when unused: the first question wakes it (a minute or two),
   and after five minutes without it the job runs without it and says so.
5. A device that goes quiet is dropped within half a minute, and its job starts again with
   the devices that are left (twice at most).

Not in the live room yet: the audit that sets a lazy device aside, the check of findings, the
second final answer. The work constitution is fixed; the tournament's other rules are for the
simulated swarm only.

## How it is built

1. `nahil/live.py`: `Room` (who is here, each device's queue of calls, signs of life) and
   `LiveModel`, a model backend for the engine that sends a call to the device that is to make
   it. A real device is a `Phone` whose model is `phone:<id>`. The engine is the same engine.
2. `nahil/engine.py`, `prefetch`: when work is dealt (not taken), all the dealt calls go out at
   once to a backend that offers `chat_many`, so devices work side by side in real time.
3. `server.py`: `/api/phone/join|next|done|beat|leave`, `/api/room`, `/api/room/ask`,
   `/api/room/sample`; a runner of its own for live jobs; the page `/phone`; the library under
   `/lib/` with the headers a browser needs to run a model on several threads.
4. `phone.html`: the whole member side. `lib/wllama/`: wllama 4.1.0, which is llama.cpp for
   the browser (WebGPU when the device has it), copied in so that the page needs nothing from
   outside but the model file, which the browser takes from Hugging Face.
5. Tests: `tests/test_live.py` and the live part of `tests/test_server.py` (fake devices in
   threads and over HTTP).

## What was tested, and what was not

1. Headless Chrome on a small Linux machine, one CPU thread per device, the small model: one
   device and two devices at once, sample jobs end to end. Slow (about 200 s a job), correct
   chain, the simulated clock within 3% of the real one.
2. Real Chrome on the studio desktop (20 cores, an RTX card), models from Hugging Face: the
   small model joined in about 80 s, the mid model (2.8 GB) loaded in under four minutes; three
   sample jobs read and answered by the mid model, all right, 5 s each.
3. Four real Chrome windows at once on the studio (three with the small model, one with the
   mid model). With all four: the mid one reads and writes, 4 to 5 s a job, two of two right.
   The three small ones alone: 16 readings side by side and one of them writing, 7 to 8 s a
   job, two of four right (a small model writing the answer). One closed two seconds into a
   job: it was dropped and the job finished with the two that were left, in 38 s. A device
   that had the model already joined in 10 to 15 s.
4. WebKit, the engine of Safari (a Linux build that reports Safari 27.2, with an iPhone's screen
   size, no WebGPU, two threads): the small model downloaded, was stored, loaded, and the
   device joined (19 tokens a second reading, 5 writing, on this slow machine). Alone in the
   room it read eight passages and wrote the answer of a sample job, right, in 170 s real
   against 172 s simulated. In a window with no storage (as a private window gives) the model
   cannot be kept; the page now says so before it downloads anything.
5. A phone with the small model reading and the lab's real strong model writing, which is
   what one member alone with the lab's machine gets (1 January; a local test server whose
   lab machine called the real model on the lab's server): four sample jobs of eight
   documents, four right. Real time 166 to 187 s on the slow test machine, within 7% of the
   simulated time.
6. Not tested: a real phone (memory, heat, speed, the screen switching off), a real iPhone
   (WebKit on a desktop is not iOS: the memory a tab may take is what is not known), and the
   waking of the lab's machine from inside a live job on the server itself. The sign-in is
   the same call as the experiments page's, which works on the server.

## Putting it on the server

Everything is on the branch `nahil-wip`. Main moves only when Nimrod says so (31 December:
"build locally; on Saturday I will try to run it").

1. Check that no tournament runs (https://talmonlab.bgu.ac.il/nahil/status): a push restarts
   every app of the repository.
2. Push the branch to main (a fast-forward). The server picks it up within five minutes.
3. Before anybody is told: the work session runs its own check against the real server (a
   script of the session, `after-push.sh`, rehearsed on 1 January against a local server). A
   headless Chrome in the session joins the real room with the small model, signed in with
   the Nahil agent key (it shows in the room as "Claude"), and two sample questions are asked
   with the lab's machine writing. This checks what cannot be checked before the push: the
   key on the real server, the page and its library behind the server's front, and the lab
   machine's waking inside a live job.
4. Open https://talmonlab.bgu.ac.il/nahil/phone on a phone and on a laptop.
5. To go back: the experiments page does not depend on the live room, and a fault of the live
   room does not touch it. If the whole app does not come up after the push (the status page
   of the server shows it), push a commit that returns `server/nahil` to the tree of
   commit 2b79610 (`git checkout 2b79610 -- server/nahil`, commit, push); no force-push.

## When something fails

1. "The model did not load": too little memory or a broken download. Try again; on a phone
   close other tabs and apps; on an iPhone update the system (an old Safari may not run it).
2. "Not enough free space": the browser needs the model's size free on the device.
   "The browser does not let the page keep the model": a private window; open an ordinary one.
3. A job stays on "the lab's machine is waking": it waits five minutes at most and then runs
   without it. Asking with the box unticked skips it.
4. The answer is wrong while only small models are in the room and the lab's machine is off:
   expected. The small model reads well enough and writes final answers badly; that is the
   experiments' main finding, and the reason for rule 3.
5. A page that sits on "no connection": the server restarted (a push does that). The page
   joins again by itself.
