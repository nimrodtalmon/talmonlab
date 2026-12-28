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
