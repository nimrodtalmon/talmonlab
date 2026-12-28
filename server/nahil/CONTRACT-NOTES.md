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
