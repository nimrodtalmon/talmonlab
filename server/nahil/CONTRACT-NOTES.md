# The Nahil contract: working notes (28 December)

Not the contract. Notes towards it, from a first reading of the GLP repository
(EShapiro2/GLP at 64d076e): docs/writing-a-contract.md, docs/speech-act-schemas-guide.md,
calculus/tools/SAS-WRITING.txt, calculus/contracts/Groups, programs/gce/rec. Read them
again before writing; the repository changes daily.

## What was learned

1. A contract is NAME.txt: the contract text (clauses marked enforced, attested, or undertaken),
   then "Logic pragmas" (the same in the grammar of SAS-WRITING.txt, with a Vocabulary line
   and one "After x ...:" line an act), then "Interface pragmas" (tabs, buttons, fields,
   questions). The schemas (NAME.glp) are printed by calculus/tools from the Logic pragmas.
2. The calculus tools are Python and need no Dart: gcsas.py NAME should print "commute yes;
   return yes; recover same"; then relations.py, toglp.py, tests.py. `toglp.py --check` and
   cascade.sh need Dart (the server has it; so does the studio desktop).
3. The guide says to ask Udi for a contract's name and owner before writing. Nimrod's rule
   for this week: nothing is opened on Udi's repositories. So: a working name, on the fork,
   under programs/gce, and the request to Udi is prepared for Nimrod.
4. Groups is the natural parent: a swarm is a group; a question is a post that the leader
   delivers to every member (Groups:4). The leader is the group's hub, as in every grassroots
   group.
5. A member's phone that works without asking each time is a standing request (an
   Implementation pragma, as Encounters' "Alice stands on [Open place] until [Close place]").
6. The model call is outside the language. Within today's means a bot person (as the
   Grassroots Bot on the fork's branch appbot-deploy, servers/appbot) takes the acts and
   fills the result field with what its model wrote, as a person would type it. A built-in
   "ask my local model" would be a change to the language and is Udi's to approve.

## First shape of the clauses (to be written properly in the grammar)

Swarm inherits from Groups. Names: Alice asks, Bob works, Carol checks, Lea leads the group.
1. Ask (enforced): a member may ask a question in the group (Groups:4 Post, and then the
   asker holds the question as open).
2. Take (enforced): a member who has the question may take a piece of it, provided the asker
   holds fewer than Copies takers of that piece and the question is open.
3. Result (enforced): the taker may give the asker a result for the piece, once.
4. Support, Reject (enforced): another member may support or reject a result, once.
5. Answer (enforced): the asker may answer the question; it is then closed.
6. Stop (enforced): the asker may stop the question; it is then closed.
7. Rules (enforced): the leader may set the number of copies of the group.
8. Honest work (undertaken): a member who takes a piece will do it as well as their agent can
   and report what it found.
Standing request: a member stands on [Work] until [Rest] for Take, Result, Support, Reject.

## Open questions

1. Pieces: who names them? Simplest: the asker's machine posts each piece as its own act
   ("Alice may add the piece Part to her question"), so that a piece is a name others can take.
2. The work constitution has seven choices; how many belong in the contract as state, and how
   many are the agents' own business (undertaken)? Start with Copies and who may stop.
3. Can a bot person be a member of a group in the app store on talmonlab today? Read the
   fork's appbot and the app store's worlds.

## 28 December, afternoon: the draft passes the whole pipeline; what "install and use" means

1. The draft (`contract/Swarm.*.txt`) went through calculus/tools/cascade.py against GLP main
   64d076e on the studio desktop: certified (syntactically_grassroots), VMAT form, Interface
   pragmas derived, platform.vglp 8217 lines, platform.glp 5630 lines, and it loads. Groups, run
   beside it as a control, reproduced its recorded interface. Record and the three Windows
   workarounds: `contract/Swarm.cascade-record.txt`. The scratch place is C:\claude\nahil on the
   studio (GLP clone, calc copy with the patched tools); jobs nahil-001 to nahil-014 in the
   private relay repository show every step. The relay repository also holds data/nahil-calc.tgz
   (2 MB), to be removed at the end of the week.
2. The Interface pragmas need not be written by hand: the pipeline derives a default from the
   acts (a button per act, a field per name the proposer's state does not give).
3. There is no app store on talmonlab any more. The Grassroots App Store is peoplesweb.org
   (servers/peoplesweb in Udi's repository): it shows every contract recorded under cascade/ on
   main, with a live world of four persons, each an agent in its own isolate, and an API
   /api/<name>/{state,act,day,reset}. On phones a contract runs through the Grassroots Super-App.
   So "easily installed and used as a grassroots contract" has one real route, the contract
   entering Udi's main, and that waits for Nimrod (nothing is opened this week).
4. What can be shown before that: the same peoplesweb server run from the scratch clone with
   Swarm added, a live world of the contract; and members' agents that take the contract's acts
   through the world's API with phone-size models. Then the stage-0 board and the contract are
   one thing: a board entry is an act of the contract.
5. Udi's repository already has an AI Agents contract (calculus/contracts/AI-Agents): an AI
   agent is a ward with guardians; its principal attests at its creation that it runs code
   signed by its developer; every act names developer and principal; the developer answers for
   defects and a guardian for reckless operation. That is the grassroots form of "each member's
   phone agent": the member is the principal and guardian of their agent. Open: whether a ward
   may be a member of a group under Groups (Groups speaks of persons), or whether the swarm is a
   group of persons whose agents act for them by standing requests. Read Guardians and
   Forwarding before deciding.
6. The bot person's code is not in Udi's main and not on the fork's branches as listed today;
   a Grassroots Bot runs on the studio desktop from a local clone (C:\claude\gbot\repo, branch
   gpm-integration). Read it there if a bot person is needed.

## Next for the contract

1. Read servers/peoplesweb (tools/build.py, gen_harness.py, bin/server.dart) and run a live
   world of Swarm from the scratch clone on the studio; play one question by hand through the API.
2. Fit the clauses to what the tournaments found: a Plan act (the leader, or the strongest
   member, lists the facts needed) before pieces; who may take (the "roles" rule) as group
   state; one copy by default.
3. Decide point 5 (agents as wards or standing requests).
4. Write the request to Udi (name, owner) and the pull request text, for Nimrod.

## 28 December, evening: two routes into the app store, read from servers/peoplesweb

1. A contract of Nimrod's own (owner GCE, programs/gce/NAME.txt with its record under cascade/)
   enters by one pull request to Udi's main; the store's build (tools/build.py) then gives it a
   page and a live world like every other contract.
2. A repository of contracts of its own becomes a "sphere": the store builds a separate site
   from another repository's contracts/ folder, each contract in NAME/contract.txt
   (deploy/subsite.sh; today Villagers and Children, both Udi's repositories, served under
   peoplesweb.org/villagers and /childhood). A Nahil sphere would be the same mechanism, and it
   needs Udi to add it.
3. Either way the build needs nothing the draft lacks: it reads cascade/<NAME>/platform.vglp and
   the contract's text. For a live world of our own before that: tools/gen_harness.py (four
   persons in one heap) and bin/server.dart, from the scratch clone on the studio desktop.

## 29 December, 04:30 to 05:30: the draft runs as a live world; one flaw found and fixed; one open problem

1. The project's live server (servers/peoplesweb/bin/server.dart) ran the Swarm platform on the
   studio desktop, bound to 127.0.0.1 only: `tools/gen_harness.py <platform.vglp> <web_worlds/live_swarm> Swarm`,
   then `dart run bin/server.dart` with PORT, HOST, GLP_ROOT, WEB_DIR. The world compiles in about
   seven seconds and is ready in about a minute. Four persons (alice, bob, carol, dave), each an
   agent. Stopped at the end of the session; nothing of it is left running.
2. How a person acts through the API (read off web/app.html): `GET /api/swarm/state` gives each
   person's entries; the entry `request_r(input(Path))` under key Id is the open menu; a proposal
   is `POST /api/swarm/act {person, id: Id, path: Path, value: propose(NAME(args...))}` with terms
   as `{"f": name, "a": [args]}`, persons and constants as strings, a text as
   `speech(utterance("..."), speaker)`; a consent request is an entry `approval_w(...)` answered by
   an act with value "yes" or "no" and the path inside it. Driver scripts: the relay repository,
   `data/nahil-world2.py` (proposals, accepts every consent) and `data/nahil-peek.py`.
3. What ran, all in the compiled platform: establish, acquaint and befriend (each with the other's
   consent), create a group, post a question to it (post_own), and the draft's own acts Piece and
   Answer; Answer closes the question (the state shows `closed(question)`).
4. Flaw found by running: after the answer a new piece was still accepted, and Piece did not
   require a question at all. The Logic pragma of clause 1 had no condition. Fixed in
   `contract/Swarm.*.txt`: Piece now needs the question to be a message of Bob's delivered in a
   group and not closed. The four Python tools pass again; the schema is
   `piece(Bob,Part,Text) <- group_message(Bob,Bob,Text,Grupo,Alice), ~closed(Bob,Text), ~piece(Bob,Part,Text)`.
   The record in `Swarm.cascade-record.txt` is of the version before this fix: rerun the whole
   pipeline on the studio and replace the record.
5. Take by the asker of his own piece is refused ("unable"): the schema takes Carol and Bob as
   different persons. So the rest (Take, Result, Support, Reject) needs a group of two or more.
6. (Closed on 29 December, 07:30; it was my mistake, not a fault.) Adding a member looked stuck
   because I wrote the act the wrong way round. The act names the member first and the leader
   second: the leader Bob adds Alice by proposing `join(alice, bob, nahil)`; Alice is then asked
   for her consent and becomes a member. My `join(bob, alice, nahil)` asked for Alice to add Bob
   to a group she does not lead, so it waited for ever. Read off the repository's own play
   (programs/vglp/cva/social_network/self.glp) and off the generated program. Nothing to file.

## 29 December, 07:30: the whole draft runs in a live world with four persons

Studio jobs nahil-033 to nahil-038 (relay repository); the local server is stopped again.

1. The fixed draft passes the whole pipeline again (certified, compiles, loads; Groups as a
   control gives its recorded interface). `contract/Swarm.cascade-record.txt` is of this version.
2. Every act of the draft ran in the compiled platform, with Bob as leader and asker, and
   Alice, Carol and Dave as members (each joined with her or his consent):
   a. Bob posts a question to the group; all four get it.
   b. Piece: Bob names a piece. After the question is closed a new piece is refused (the fix of
      clause 1 holds).
   c. Take: Carol takes the piece, Alice takes it too, Dave is refused: the limit of two takers
      is enforced, and the refusal says so (fewer than 2 takers required).
   d. Result: Carol, who took the piece, gives her result; Bob then holds it. Dave, who did not
      take it, is refused. A second result by Carol is refused.
   e. Support and Reject: Dave supports Carol's result; his second check (support or reject) is
      refused; Alice rejects it; Bob holds both. Carol's check of her own result is refused.
   f. Answer and Stop: each closes the question; a take after that is refused, and the refusal
      names the reason (the question is closed).
3. The forms of the acts, as a person proposes them (the proposer in brackets):
   `piece(Asker, Part, Question)` [asker]; `take(Taker, Asker, Part, Question)` [taker];
   `result(Asker, Taker, Find, Part, Question)` [taker];
   `support(Checker, Asker, Taker, Part, Question)` and `reject(...)` the same [checker];
   `answer(Asker, Reply, Question)` and `stop(Asker, Question)` [asker].
4. What running it showed about the design (to change in the draft, next):
   a. A result reaches the asker only. The checker supports or rejects a result he cannot see.
      The checker has to hold the result. Simplest: the taker posts the result as a message to
      the group (Groups' own Post and Deliver), and Support and Reject require that the checker
      has that message. Then the result needs no state of its own beyond "reported".
   b. Members do not learn that a question was closed (only the asker holds "closed"); a late
      take is refused at the asker's side, so nothing breaks, but a phone cannot tell on its own
      that it may stop. If results go through the group, the answer can too.
   c. A result is still accepted after the question is closed. Harmless; decide whether to
      refuse it.
   d. That one may not check one's own result follows only from the act's form (the checker and
      the taker are different persons), not from a clause. Say it in the clause.
   e. The number of takers (2) is written into the clause. The experiments say one reader is
      cheaper and two are a little better, so it should be the group's choice: a number the
      leader sets (the first shape above had this as "Rules").
   f. The experiments' main ingredients (the strongest phone merges, weak phones do not read)
      are not in the draft at all: any member may take, and the asker answers. They are
      choices of the agents, so they belong in undertaken clauses or in the agents' own
      program, not in enforced ones, unless the contract records each member's phone class.
      To decide.

## 29 December, 08:30: second version of the draft (results are checked through the group)

Studio jobs nahil-039 to nahil-042; the local server is stopped again.

1. Changed, answering 4a, 4c and part of 4d above: a result is a message; Support and Reject
   name the result they are about and require that the checker has it as a message delivered
   in the group, so a result can be checked only after its author posted it to the group
   (Groups' own Post); a result is refused once the question is closed; the undertaken clause
   says the taker will post her result. Files: `contract/Swarm.*.txt`.
2. The second version passes the whole pipeline (certified, compiles, loads; Groups control as
   recorded); the record is of this version.
3. Run in a live world with four persons: Dave's support before Carol posted her result is
   refused; after she posts it to the group all four have it and his support is accepted;
   Alice's rejection is accepted; a result given after Stop is refused, and the refusal names
   the reason. The acts' forms now: `support(Checker, Asker, Taker, Part, Question, Find)` and
   `reject(...)` the same; posting the result is Groups' `post(Leader, Taker, Find, Group)`.
4. Still open from the list above: 4b (members do not learn that a question is closed; the
   asker can post the answer to the group, which needs no new clause, only an undertaking),
   4e (the number of takers as the group's choice), 4f (where the experiments' ingredients
   live: the agents' program or undertaken clauses), and the agents themselves (a ward per
   member, as in the AI-Agents contract, or a bot person).

## 30 December, 01:30: third version of the draft (the experiments' three protections)

Studio jobs nahil-043 to nahil-047; the local server is stopped again.

1. What the governance experiments ask of the contract (RESULTS.md, "One faulty phone of six"):
   a second reader for each piece, a check of each finding, and a second answer at the merge;
   and a way to stop giving work to a phone found at fault.
   a. Second reader: clause 2 already lets two members take a piece.
   b. Check of each finding: clause 4 (Support, Reject), since the second version through the
      group.
   c. Second answer: new clause 5, Propose. A member who has the question may once propose a
      reply to it; at most three members may (in the experiments: a second answer, and a third
      when the two differ). The asker still closes with her own Answer; that she answers with a
      reply two members proposed is an undertaking (clause 8), not enforced.
   d. Stopping a faulty member: new clause 6, Bar and Admit. An asker may bar a member once
      some member has rejected a result of hers on a question of his; a barred member may not
      take pieces of, or propose replies to, that asker's questions; the asker may admit her
      again. Each asker decides for her own questions; there is no authority over the group.
2. The third version passes the whole pipeline (certified, compiles, loads; Groups control as
   recorded). The record is of this version.
3. Run in a live world with four persons: Bar is refused before any rejection and for a member
   with no rejected result, and accepted after Dave rejected Carol's result; Carol's Take and
   Propose on Bob's next question are then refused, and the refusal names the reason (barred);
   Dave and Alice propose, a second proposal by Dave is refused; after Admit, Carol proposes and
   takes; Bob answers and the question closes.
4. The acts' new forms: `propose(Proposer, Asker, Question, Reply)` [proposer];
   `bar(Asker, Member)` and `admit(Asker, Member)` [asker].
5. Not in the contract, and why: the count that finds a lazy phone (the experiments' audit)
   is a judgment over many passages; the contract gives its trigger (a rejection) and its
   effect (Bar), and leaves the judgment to the asker's agent. A group-wide duty (coming to
   calls) has no clause: under two readers the experiments found it is about sharing the load,
   and a rule of coming without a check of the work did harm.
6. Still open: members do not learn that a question is closed (the asker can post the answer;
   an undertaking); the number of takers and of proposers as the group's choice; the agents
   themselves (a ward for each member, or a bot person); the request to Udi (name, owner).

## Fourth version, a draft beside the third (31 December): the asker assigns the pieces

Why: the experiments of 30 December (RESULTS.md, "Twenty-four members, and who reads together")
found that when a free member takes the next piece, members who do no work are free first and
end up as the two readers of the same pieces; dealing by lot with equal shares takes most of
the damage back. The third version's clause 2 (Take) is free taking.

1. The change, in `contract/v4/`: clause 2 is Assign in place of Take. The asker may assign a
   piece of her question to a member who has the question and whom she has not barred, while
   she has assigned it to fewer than two members. A result may be given for an assigned piece.
   The lot itself is an undertaking of the asker (clause 8): she will assign by lot, the same
   number to each member. Her agent draws it. It is not enforced, and it need not be: the
   asker is the one who loses when two idle members read the same piece.
2. It passes the python tools here (25 schemas, the 65 test cases the same) and the whole
   pipeline on the studio's scratch copy (certified, 25 displays, compiles, loads; Groups
   control as recorded). The record is `contract/v4/Swarm.cascade-record.txt`.
3. Run in a live world with four persons (31 December; the outputs are `contract/v4/live-world-*.txt`):
   a result for a piece not assigned is refused; Bob assigns a piece to Carol and to Dave; a
   second assignment to Carol and a third reader (Alice) are refused; Carol's result is
   accepted, Dave rejects it; Bar is accepted (form `bar(bob,carol)`; the long form with the
   rejection's details is not an act and left Bob without a menu until the next run); a piece
   of a new question is refused to the barred Carol and given to Dave; after Admit it is given
   to Carol; after Answer no piece of the closed question is assigned. The act's form:
   `assign(Member, Asker, Part, Question)`, proposed by the asker. The local world was stopped.
   What it gives up:
   a member can no longer take a piece on her own, so a piece assigned to a member who is away
   waits; with the limit of two a third member cannot be assigned in her place. Whether the
   limit should be the group's choice was already open.
4. Which of the two goes to Udi, or both (free taking as one contract and the lot as one that
   restricts it), is for Nimrod.

## The fifth version: a third reading (1 January)

1. Why. The experiments of 1 January: where the two results of a piece report different
   figures, a third reader brings back more than half of what altering phones cost, and sets
   nobody aside (RESULTS.md, "An audit for a phone that alters figures", points 10 to 12).
2. The change to the fourth version is one act and one line of undertaking. Refer: the asker
   may assign a piece to one more member once two members have given her a result for it
   (enforced: two results, fewer than three readers, a member who has the question and is not
   barred, the question not closed). Undertaken: she will do so where the two results
   differ, and will then go by the third result. Whether two results differ is hers to judge,
   as the lot is hers to keep: the contract cannot read a result.
3. In the logic pragmas the act is written with the draft's own verb ("Refer: Bob may assign
   the piece ... provided ... Bob holds the piece ..., Bob has at least 2 persons as a reporter of the piece ... Bob
   has fewer than 3 persons as a reader of the piece"), with one new state, the reporter of a
   piece, set by Result. Written with a verb of its own ("may refer") the tools gave the same
   schemas and said "recover equivalent" and not "recover same", since two verbs then have
   one effect.
4. Checks, all in the work session: gcsas "commute yes; return yes; recover same", relations
   "Swarm extends Groups: holds", 26 schemas, tests 65 cases with none that differ; the whole
   pipeline: certified, 26 displays, platform 8365 and 5699 lines, loads. A live world of four
   persons on the project's site server: Refer refused with no result and with one, accepted
   with two, the third reader's result accepted, a further assignment refused
   (`contract/v5/live-world.txt`, and the full record beside it).
5. The screens (1 January, night): `contract/v5/ui/`. On the screen of a piece of mine there is
   now a second action, Refer, beside Assign, and the piece's reporters are shown. The
   written UI structure with its style compiles with the draft's platform and is complete
   (every act is offered; every fact is shown, some on inner screens, as before); the
   mechanical one is complete and visible. Writing the screens found a gap in the act: as
   first written, Refer did not require that the asker holds the piece (it followed from
   the two reporters), and the UI tools could then not place the act on the piece's screen.
   The condition "Bob holds the piece Part of Text" was added, and the tools, the pipeline,
   and the live world were run again, with the same outcomes.
   Not done for this version: the studio run, and seeing the screens drawn (the renderer is
   the Flutter app).
6. For Nimrod: three drafts now stand (third: members take pieces; fourth: the asker assigns,
   by lot; fifth: the fourth and a third reading). The fifth is the one the results point to.

## The contract's screens (31 December)

1. The project's own app page draws the fourth draft: four phones, every act of the contract
   as a button (Piece, Assign, Result, Support, Reject, Propose, Bar, Admit, Answer, Stop, and
   the acts of Groups it extends), each phone showing what was refused and why. Run here with
   the project's site server on a scratch copy; two pictures in `contract/v4/pictures/`
   (at the start; after Bob assigned a piece to Carol and Dave and a third assignment was
   refused). The whole pipeline also runs in the work session now (Dart 3.14.1 fetched), with
   the same result as on the studio: certified, 25 displays, 8327 and 5681 lines.
2. The page shows buttons and refusals, and not the lists a member needs (the questions, the
   pieces and who has them, my pieces): in today's project those belong to the UI layer
   (programs/gce/ui: a UI structure and a UI style per app, compiled to NAME.ui.json and drawn
   by the app's general renderer).
3. The UI layer's tools accept the contract. The mechanical UI structure ("what a machine
   writes for any contract") compiles with the contract's platform: complete (every act is
   offered) and visible (every fact is shown), 14 warnings. Files: `contract/v4/ui/`.
   It is, in the tool's own words, complete and visible and not pleasant; a written structure
   (start screen: my groups; a group: its questions; a question: its pieces, results, and
   proposed replies; my work: the pieces assigned to me) is the next step.
4. A fault met on the way, in what Nimrod owns (GCE): `programs/gce/ui/tools/mechanical.js`
   asks for `../ui.js`, and the file is beside it (`./ui.js`); run as it stands it stops with
   "Cannot find module". One line. Not reported anywhere; for Nimrod's return.

5. A written UI structure and UI style for the fourth draft (31 December, afternoon), in the UI
   layer's language and compiled with the contract's platform: `contract/v4/ui/Swarm.ui`,
   `Swarm.style`, `Swarm.ui.json`. Complete (every act is offered); every fact is shown, some
   on inner screens only, which is the standing of Groups' own description too.
   The screens: the start screen (the pieces given to me first, my groups, my contacts);
   Asking, a landmark beside it (my pieces, the answers, and the acts of a question: name a
   piece, propose a reply, agree with or reject a result, give the answer, close); a screen
   for each piece of mine (who reads it, what came back; give it to a member); a screen for
   each piece given to me (give my result); a chat with each person (with barring and
   admitting); a screen for each group, as in Groups.
   Not seen drawn: the renderer is the Flutter app, which was not run. The walk that compares
   a description's screens with the platform's requests (described_village_test) was not run
   either.
6. What writing the screens showed about the contract's wording. The acts of a question (name
   a piece, propose, agree, reject) cannot sit on the group's screen or on a question's own
   screen: their schemas carry the group and the member who delivered the question as free
   places, and the checker cannot fill them from the screen's fact, so they sit on a general
   screen and pick the question from a list. The platform's requests do not ask for those
   places (the compiler's 14 warnings say so). A wording that ties each act to the asker's own
   copy of the question would let them sit where a person looks for them. A note for the next
   draft, not done.
