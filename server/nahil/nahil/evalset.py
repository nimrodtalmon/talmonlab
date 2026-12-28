"""Generated test sets with known answers.

generate_read(n, seed)     piles of short documents from an invented community, each with a
                           question whose answer is one planted fact ("needle"), needs facts
                           from several documents ("multi"), or is not in the pile ("absent").
generate_opinion(n, seed)  questions with no documents and one exact answer.

Every person, place and organisation is invented. Every gold answer is computed from the
planted data, and verify(task) recomputes and checks it.

How a pile is made: a "world" of facts is drawn first (budgets, elections, events, a
timetable, inventories). Each fact has one home document. A question is chosen, then the
documents are written. Every sentence that states a fact is recorded in the pile's ledger
(task.meta["ledger"]), and the gold answer is computed from the ledger alone.
"""
import ast
import datetime
import itertools
import random
from dataclasses import dataclass, field
from fractions import Fraction

from .score import normalise
from .types import Doc, Job

MIN_WORDS = 150
MAX_WORDS = 350
MIN_DOCS = 8
MAX_DOCS = 24
NOT_FOUND = "NOT FOUND"
# Nothing is appended to a question any more (28 December 2026): the engine's own merge prompt
# already says to answer NOT FOUND when the findings do not answer, and the sentence that used
# to be appended here pushed small models to judge every passage "nothing".
IF_ABSENT = ""


@dataclass
class Task:
    id: str
    job: Job                    # job.owner is filled in later by the tournament
    gold: str
    accept: list                # acceptable answers, normalised by score.normalise
    kind: str                   # "read" | "opinion"
    note: str                   # one line saying where the answer is, for debugging
    sub: str = ""               # read: needle | multi | absent; opinion: arithmetic | dates | ordering | rates | chance
    reject: list = field(default_factory=list)   # wrong candidates; an answer naming one is wrong
    meta: dict = field(default_factory=dict)     # what verify() needs to recompute the gold


class _Retry(Exception):
    """The random draw did not give a usable task; draw again."""


def _need(condition):
    if not condition:
        raise _Retry()


def _rng(seed, stream, index, attempt):
    return random.Random(((seed * 1000003 + stream) * 1000003 + index) * 1009 + attempt)


# ---------------------------------------------------------------------------
# Words
# ---------------------------------------------------------------------------

_DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
_MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
           "September", "October", "November", "December"]
_ORDINALS = ["first", "second", "third", "fourth", "fifth"]
_CURRENCIES = ["crowns", "euros", "pounds", "dollars", "francs"]
_TIMES = ["10:00", "10:30", "11:00", "14:00", "14:30", "15:00", "16:30", "17:30", "18:00",
          "18:30", "19:00", "19:30"]

_FIRST = [
    "Dalia", "Tomas", "Ines", "Corin", "Mirela", "Yusef", "Anouk", "Bram", "Selma", "Idris",
    "Noor", "Levin", "Petra", "Oskar", "Runa", "Emeric", "Zofia", "Kaito", "Maren", "Teodor",
    "Ilse", "Farid", "Greta", "Hollis", "Jorun", "Kemal", "Liesel", "Matteo", "Nadia", "Orla",
    "Pavel", "Rafi", "Signe", "Tariq", "Ulla", "Viktor", "Wilma", "Xenia", "Yara", "Zeno",
]
_SUR_A = ["Bran", "Kel", "Mor", "Tav", "Wen", "Hal", "Ost", "Rin", "Sar", "Vel", "Dor", "Fen",
          "Gar", "Lun", "Pem", "Quil", "Tesh", "Ul", "Yar", "Zim", "Ark", "Bel", "Cor", "Dun"]
_SUR_B = ["avel", "orin", "ucket", "imber", "oskar", "endry", "ilow", "athe", "umbra",
          "essly", "ovan", "ettick", "ingard", "olme"]
_PLACE_A = ["Quill", "Tether", "Marlo", "Oskin", "Fennic", "Wyther", "Caldo", "Brindle",
            "Mossen", "Pellow", "Sedgen", "Umber", "Vanter", "Yarrow", "Zell", "Grindle",
            "Hask", "Jessa", "Kettle", "Lumm", "Arrow", "Dapple", "Ember", "Gossa", "Hollin",
            "Ivel", "Nettle", "Rudder", "Skerry", "Tansy"]
_PLACE_B = ["mere", "stead", "wick", "holt", "combe", "thwaite", "garth", "beck", "ness",
            "hythe", "toft", "wath"]

_DEEDS = [
    "baked for every occasion this season",
    "repaired the noticeboard without being asked",
    "gave up several weekends to help",
    "kept the kettle going at every gathering",
    "drove the van whenever it was needed",
    "sorted out the store cupboard",
]

# One entry per kind of community. Within a list no phrase is part of another.
_KINDS = [
    {
        "key": "village", "name": "{place} Village Association", "the": "the association",
        "members": "residents", "elected": "elected", "agm": "annual general meeting",
        "size": (60, 240), "fee": "annual subscription",
        "fee_cats": ["adults", "families", "pensioners"],
        "venues": ["the village hall", "the old schoolhouse", "the green", "the chapel room",
                   "the cricket pavilion", "the orchard field"],
        "stores": ["the hall store", "the shed behind the pavilion", "the schoolhouse cellar",
                   "the loft above the stage"],
        "roles": ["chair", "treasurer", "secretary", "hall bookings officer",
                  "newsletter editor", "footpaths warden"],
        "budget": ["hall heating", "roof repairs", "grass cutting", "newsletter printing",
                   "public liability insurance", "playground upkeep", "street lamp repairs",
                   "hedge trimming", "noticeboard replacement"],
        "events": ["summer fete", "harvest supper", "spring clean-up day", "lantern walk",
                   "quiz night", "plant swap", "open gardens weekend"],
        "activities": ["coffee morning", "walking group", "craft circle", "youth club",
                       "short mat bowls", "history society", "toddler group"],
        "equipment": ["folding tables", "stacking chairs", "tea urns", "litter pickers",
                      "high-visibility vests", "extension leads", "trestle benches", "gazebos",
                      "table cloths", "traffic cones"],
        "proposals": ["to resurface the hall car park", "to plant a hedge along the green",
                      "to open the hall on Sunday afternoons",
                      "to install a defibrillator at the pavilion",
                      "to move the noticeboard to the bus shelter",
                      "to apply for a wildflower verge grant"],
        "matters": ["the state of the hall car park", "dog fouling on the green",
                    "the overgrown footpath by the stream", "parking on fete day",
                    "the broken bench by the bus shelter",
                    "speeding on the lane past the school"],
    },
    {
        "key": "lab", "name": "{place} {field} Lab", "the": "the lab",
        "fields": ["Soil Ecology", "Speech Acoustics", "River Hydrology", "Polymer Chemistry",
                   "Bee Behaviour", "Coastal Geology"],
        "members": "lab members", "elected": "appointed", "agm": "annual planning meeting",
        "size": (14, 45), "fee": "yearly contribution to the tea fund",
        "fee_cats": ["students", "postdocs", "staff"],
        "venues": ["the seminar room", "the teaching lab", "the glasshouse",
                   "the library annexe", "the common room", "the field station"],
        "stores": ["the cold room", "the basement store", "the cupboard by the autoclave",
                   "the field station shed"],
        "roles": ["lab manager", "safety officer", "seminar organiser",
                  "purchasing coordinator", "student representative", "data steward"],
        "budget": ["consumables", "conference travel", "microscope servicing",
                   "software licences", "open-access fees", "freezer maintenance",
                   "field sampling trips", "safety training", "printing and posters"],
        "events": ["open day", "summer retreat", "poster afternoon", "alumni evening",
                   "methods workshop", "schools visit day", "winter symposium"],
        "activities": ["group meeting", "journal club", "writing hour", "methods clinic",
                       "statistics surgery", "coding club", "safety walk-round"],
        "equipment": ["pipette sets", "bench centrifuges", "field laptops", "lab coats",
                      "safety goggles", "hot plates", "precision balances", "sample coolers",
                      "label printers", "data loggers"],
        "proposals": ["to label all shared reagents with an expiry date",
                      "to share the freezer with the neighbouring group",
                      "to adopt a common notebook template",
                      "to appoint a second first-aider",
                      "to book the glasshouse through a shared calendar",
                      "to archive raw data every month"],
        "matters": ["the queue for the autoclave", "unlabelled samples in the cold room",
                    "noise from the building works", "the slow shared drive",
                    "missing door keys", "the booking system for the microscope"],
    },
    {
        "key": "coop", "name": "{place} Housing Cooperative", "the": "the cooperative",
        "members": "members", "elected": "elected", "agm": "general assembly",
        "size": (30, 120), "fee": "monthly service charge",
        "fee_cats": ["one-room flats", "two-room flats", "family flats"],
        "venues": ["the common room", "the courtyard", "the roof terrace", "the laundry room",
                   "the bike cellar", "the ground-floor workshop"],
        "stores": ["the cupboard under the stairs", "the attic", "the boiler room",
                   "the cellar cage"],
        "roles": ["chair", "treasurer", "secretary", "maintenance coordinator",
                  "new members officer", "garden steward"],
        "budget": ["lift maintenance", "staircase cleaning", "boiler servicing",
                   "courtyard planting", "building insurance", "gutter clearing",
                   "bike shed repairs", "window repainting", "pest control"],
        "events": ["courtyard party", "spring work day", "winter soup evening", "flea market",
                   "staircase painting weekend", "film night", "neighbours' breakfast"],
        "activities": ["repair café", "gardening hour", "children's play afternoon",
                       "house choir", "yoga session", "tool library opening", "homework club"],
        "equipment": ["step ladders", "snow shovels", "garden hoses", "folding chairs",
                      "paint rollers", "cordless drills", "handcarts", "recycling bins",
                      "extension cables", "wheelbarrows"],
        "proposals": ["to fit a ramp at the back entrance",
                      "to switch to a green electricity tariff",
                      "to let the guest room to visitors",
                      "to repaint the stairwell in a lighter colour",
                      "to set up a shared freezer in the cellar",
                      "to lock the courtyard gate at night"],
        "matters": ["bicycles left in the stairwell", "noise after midnight",
                    "the damp patch in the cellar", "rubbish left beside the bins",
                    "the stiff front door", "the lift breaking down again"],
    },
    {
        "key": "sports", "name": "{place} {field} Club", "the": "the club",
        "fields": ["Table Tennis", "Rowing", "Athletics", "Cycling", "Badminton", "Hockey"],
        "members": "members", "elected": "elected", "agm": "annual general meeting",
        "size": (40, 200), "fee": "annual membership fee",
        "fee_cats": ["adults", "juniors", "families"],
        "venues": ["the clubhouse", "the sports hall", "the training ground", "the gym room",
                   "the riverside field", "the school hall"],
        "stores": ["the kit room", "the clubhouse loft", "the container by the car park",
                   "the cupboard in the sports hall"],
        "roles": ["chair", "treasurer", "secretary", "head coach", "kit manager",
                  "welfare officer"],
        "budget": ["hall hire", "team kit", "coaching fees", "league registration",
                   "first-aid supplies", "floodlight repairs", "trophies and medals",
                   "minibus hire", "referee expenses"],
        "events": ["club championship", "open day", "junior tournament", "awards evening",
                   "charity relay", "friendly derby", "season opener"],
        "activities": ["junior training", "senior training", "fitness circuit",
                       "beginners' course", "veterans' session", "coaching clinic",
                       "stretching class"],
        "equipment": ["training bibs", "marker cones", "first-aid kits", "stopwatches",
                      "kit bags", "water carriers", "agility ladders", "medicine balls",
                      "whistles", "floor mats"],
        "proposals": ["to enter a second team in the league",
                      "to cap squad sizes for the youngest age group",
                      "to hire a part-time physiotherapist",
                      "to name the clubhouse after its founder",
                      "to introduce a volunteer rota for match days",
                      "to share the minibus with the scouts"],
        "matters": ["muddy boots in the clubhouse", "late payment of match fees",
                    "the cold showers", "a shortage of referees", "litter after home fixtures",
                    "the cracked window in the kit room"],
    },
    {
        "key": "garden", "name": "{place} Allotment Society", "the": "the society",
        "members": "plot holders", "elected": "elected", "agm": "annual general meeting",
        "size": (40, 160), "fee": "annual plot rent",
        "fee_cats": ["full plots", "half plots", "raised beds"],
        "venues": ["the trading hut", "the communal plot", "the orchard corner",
                   "the polytunnel", "the site pavilion", "the wildlife pond"],
        "stores": ["the tool shed", "the trading hut loft", "the container by the gate",
                   "the lean-to behind the polytunnel"],
        "roles": ["chair", "treasurer", "secretary", "site steward", "seed-order coordinator",
                  "waiting-list officer"],
        "budget": ["water charges", "fence repairs", "skip hire", "seed-order deposit",
                   "site insurance", "compost delivery", "path resurfacing", "tool sharpening",
                   "polytunnel cover"],
        "events": ["seed swap", "open day", "pumpkin weigh-in", "apple pressing day",
                   "plant sale", "midsummer barbecue", "scarecrow competition"],
        "activities": ["pruning workshop", "children's gardening club", "compost crew",
                       "beekeeping circle", "site tidy-up", "seedling nursery shift",
                       "wildlife survey"],
        "equipment": ["wheelbarrows", "garden forks", "watering cans", "hand trowels",
                      "hose reels", "water butts", "loppers", "rakes", "strimmers",
                      "seed trays"],
        "proposals": ["to ban bonfires in the summer months",
                      "to install a composting toilet",
                      "to keep one plot for a local school",
                      "to fit a combination lock on the main gate",
                      "to plant a native hedge along the lane",
                      "to collect rainwater from the pavilion roof"],
        "matters": ["untended plots near the gate", "hoses left running",
                    "rats near the compost bays", "the muddy main path", "thefts of produce",
                    "the leaning boundary fence"],
    },
    {
        "key": "choir", "name": "{place} Community Choir", "the": "the choir",
        "members": "singers", "elected": "elected", "agm": "annual general meeting",
        "size": (30, 110), "fee": "termly subscription",
        "fee_cats": ["full members", "students", "friends of the choir"],
        "venues": ["the rehearsal hall", "the parish room", "the library foyer",
                   "the bandstand", "the school music room", "the old cinema"],
        "stores": ["the music cupboard", "the vestry store", "the under-stage store",
                   "the cabinet in the foyer"],
        "roles": ["chair", "treasurer", "secretary", "music librarian", "concert manager",
                  "membership officer"],
        "budget": ["rehearsal hall hire", "sheet music", "conductor's fee",
                   "accompanist's fee", "concert programmes", "piano tuning",
                   "performing rights licence", "staging hire", "folder replacement"],
        "events": ["spring concert", "carol evening", "come-and-sing day", "summer serenade",
                   "charity cabaret", "massed choirs festival", "autumn recital"],
        "activities": ["soprano sectional", "alto sectional", "tenor and bass sectional",
                       "full rehearsal", "sight-reading class", "chamber group",
                       "voice coaching"],
        "equipment": ["music stands", "choir folders", "staging blocks", "stage lamps",
                      "keyboard stools", "microphone stands", "rain capes", "hymn books",
                      "tambourines", "collection buckets"],
        "proposals": ["to perform one concert a year without scores",
                      "to commission a new piece from a local composer",
                      "to rehearse through the summer break",
                      "to record the spring programme",
                      "to hold auditions for solo parts only",
                      "to twin with a choir abroad"],
        "matters": ["latecomers at rehearsals", "missing copies of the scores",
                    "the cold rehearsal hall", "the out-of-tune piano",
                    "seating for the altos", "the length of the interval"],
    },
    {
        "key": "workshop", "name": "{place} Repair Workshop", "the": "the workshop",
        "members": "members", "elected": "elected", "agm": "annual general meeting",
        "size": (30, 130), "fee": "monthly membership fee",
        "fee_cats": ["regular members", "students", "households"],
        "venues": ["the main workshop", "the wood room", "the electronics bench",
                   "the sewing corner", "the yard", "the front room"],
        "stores": ["the tool wall", "the metal cabinet", "the mezzanine", "the locked cage"],
        "roles": ["chair", "treasurer", "secretary", "workshop steward", "safety trainer",
                  "donations coordinator"],
        "budget": ["rent", "electricity", "blade and bit replacement",
                   "dust extraction servicing", "insurance", "solder and consumables",
                   "first-aid restocking", "tool calibration", "website hosting"],
        "events": ["repair café", "open evening", "bike fix-up day", "toy hospital",
                   "soldering marathon", "swap shop", "makers' fair"],
        "activities": ["woodwork induction", "sewing circle", "electronics clinic",
                       "bike maintenance hour", "printing lab", "laser cutter training",
                       "tool sharpening session"],
        "equipment": ["soldering irons", "bench vices", "cordless drills", "sewing machines",
                      "safety glasses", "hand planes", "multimeters", "glue guns",
                      "sash clamps", "work lamps"],
        "proposals": ["to open on weekday mornings",
                      "to charge a small fee for materials",
                      "to accept donated power tools only after testing",
                      "to let a food stall use the yard on fair days",
                      "to require an induction before using the lathe",
                      "to buy a second-hand band saw"],
        "matters": ["tools not returned to the wall", "sawdust in the electronics area",
                    "the queue for the band saw", "unlabelled projects on the shelves",
                    "the stiff roller door", "the overflowing scrap bin"],
    },
    {
        "key": "library", "name": "Friends of {place} Library", "the": "the Friends",
        "members": "members", "elected": "elected", "agm": "annual general meeting",
        "size": (40, 180), "fee": "annual membership fee",
        "fee_cats": ["individuals", "households", "concessions"],
        "venues": ["the reading room", "the children's corner", "the local history room",
                   "the library garden", "the meeting room upstairs", "the entrance hall"],
        "stores": ["the stack room", "the cupboard behind the desk", "the garden shed",
                   "the upstairs store"],
        "roles": ["chair", "treasurer", "secretary", "book sale organiser",
                  "volunteer rota keeper", "schools liaison"],
        "budget": ["children's books", "large-print books", "author visit fees",
                   "garden upkeep", "display boards", "summer reading prizes",
                   "bookbinding repairs", "newspaper subscriptions", "volunteer expenses"],
        "events": ["second-hand book sale", "author evening", "summer reading party",
                   "poetry night", "local history talk", "storytelling afternoon",
                   "midwinter read-aloud"],
        "activities": ["story time", "reading group", "homework help",
                       "family history drop-in", "knit and natter", "chess corner",
                       "language café"],
        "equipment": ["folding bookcases", "book trolleys", "reading lamps", "bean bags",
                      "display easels", "storage crates", "laminators", "magnifying sheets",
                      "tablet stands", "puzzle boxes"],
        "proposals": ["to open the reading room on Sunday mornings",
                      "to fund a monthly film afternoon",
                      "to sell withdrawn books online",
                      "to sponsor a young writers' prize",
                      "to replace the garden benches",
                      "to lend out board games"],
        "matters": ["the draughty entrance hall", "noise during quiet study hours",
                    "overdue returns of the board games",
                    "a shortage of volunteers on Saturdays",
                    "the worn carpet by the front desk", "damp in the upstairs store"],
    },
]

# Filler sentences. They hold no digits, no names and no facts. "{matter}" is filled from
# the community's own list.
_FILL = {
    "minutes": [
        "Apologies were received from several people who could not attend.",
        "The minutes of the previous meeting were read and approved without amendment.",
        "Under matters arising, the question of {matter} came up again; it was agreed to return to it at the next meeting.",
        "A short discussion followed on {matter}, with no decision taken.",
        "Thanks were recorded to everyone who had helped over the past months.",
        "It was noted that correspondence had been light since the last meeting.",
        "Those present were reminded that items for the agenda should be sent in a week ahead.",
        "A complaint about {matter} was passed on for a written reply.",
        "The meeting closed with thanks to those who had prepared the room.",
        "Several people asked for the papers to be circulated earlier in future.",
        "There was general agreement that the meeting had run more smoothly than last time.",
        "One person asked that {matter} be put on the agenda for a future meeting.",
        "Any decision about {matter} was deferred because the people concerned were not present.",
        "Copies of the papers were available at the door for those who had not received them.",
        "It was agreed that the notes of this meeting would be posted within a fortnight.",
        "Any other business was brief and no further decisions were recorded.",
        "The meeting paused for refreshments before the remaining items.",
        "A small working group was asked to look into {matter} and report back.",
        "Nobody wished to add anything to the written reports, which were accepted as circulated.",
        "Everyone was asked to keep contributions short so that the meeting could end on time.",
        "A request to record future meetings was noted and will be considered.",
        "It was pointed out that {matter} had been discussed before without any result.",
        "The room was booked for the next meeting before everyone left.",
        "A reminder was given that decisions take effect only once the minutes are approved.",
        "Late arrivals were asked to sign the sheet on their way out.",
        "The agenda was taken in a slightly different order to let some people leave early.",
    ],
    "notice": [
        "Everyone is welcome, and newcomers especially so.",
        "Volunteers are needed to help set up beforehand and to clear away afterwards.",
        "Please bring a cup or a plate if you can, to cut down on waste.",
        "If you can lend a hand on the day, add your name to the list by the door.",
        "Children are welcome but must be accompanied.",
        "In case of a change of plan, look out for an update on the noticeboard.",
        "Donations of cakes and raffle prizes will be gratefully received.",
        "Please do not park across the neighbours' driveways.",
        "There is step-free access, and help is available for anyone who needs it.",
        "Last time the tea ran out early, so this time there will be plenty.",
        "Offers of lifts for those without transport would be much appreciated.",
        "Any money left over after costs goes straight back into our funds.",
        "Do tell your neighbours, who may not have seen this notice.",
        "Photographs may be taken; say if you would rather not appear.",
        "Please arrive in good time, as we would like to begin promptly.",
        "A sign-up sheet for helpers is going round, and no experience is needed.",
        "Lost property from the last occasion is still waiting to be claimed.",
        "Suggestions for next time are always welcome and can be left in the box.",
        "We are grateful to everyone who gives their time to make this possible.",
        "Further details will follow nearer the time.",
        "Wear something warm, as the heating can be unreliable.",
        "Coats and bags can be left by the entrance at your own risk.",
        "If you need a quiet corner at any point, just ask one of the helpers.",
        "Please take your rubbish home with you.",
        "Latecomers are asked to come in quietly by the side door.",
        "We hope to see many familiar faces and some new ones.",
        "Spare chairs will be put out, but do say if you need a seat kept.",
        "Thank you in advance to those who have already offered to help.",
    ],
    "news": [
        "It has been a busy few months, and thanks are due to everyone who pitched in.",
        "As ever, contributions to these pages are welcome, however short.",
        "A reminder that {matter} remains a concern; please do your bit.",
        "We were sorry to say goodbye to some long-standing friends who have moved away.",
        "The noticeboard has been tidied, and out-of-date posters have been taken down.",
        "If you have a skill to share, we would love to hear from you.",
        "Several readers wrote in about {matter}, and their letters have been passed on.",
        "Thank you to those who delivered the last issue door to door.",
        "Old photographs are being collected for a display later on.",
        "Look out for the suggestion box, which has moved to a more visible spot.",
        "The kettle has finally been replaced, to general relief.",
        "Back issues can be borrowed from the folder on the shelf.",
        "We are always short of people to help with the washing-up.",
        "A warm welcome to everyone who has joined us recently; do say hello.",
        "Please check the lost property box before it is cleared.",
        "Apologies for the late arrival of this issue.",
        "There is still room for more helpers on the rota.",
        "Cuttings from the local paper about us are pinned up by the door.",
        "On {matter}, there is little to report, but it has not been forgotten.",
        "Our thanks to the anonymous donor who left a tin of biscuits.",
        "Feedback on the new layout of these pages has been mostly kind.",
        "Do keep an eye on the calendar, as more is planned.",
        "Someone has asked whether these pages could carry a puzzle; offers are welcome.",
        "Corrections to anything printed here should be sent in before the next issue.",
    ],
    "budget": [
        "The figures were prepared by the finance group and checked by two others.",
        "Any overspend on a single line must be agreed in advance.",
        "Quotations were obtained wherever a single purchase was expected to be large.",
        "Unspent money on one line may not be moved to another without approval.",
        "The figures assume that prices will rise roughly as they did last time.",
        "Receipts must be handed in within a month of any purchase.",
        "A small contingency is held back and is not shown as a separate line.",
        "Income from fundraising is uncertain and has been estimated cautiously.",
        "The full accounts may be inspected on request.",
        "This budget replaces the draft circulated earlier.",
        "The lines are listed in no particular order.",
        "Questions about any line should be put in writing.",
        "Bank charges are too small to list separately.",
        "Where a grant has been applied for, it is not counted until confirmed.",
        "The position will be reviewed at the half-way point.",
        "Larger items will be paid by bank transfer rather than in cash.",
        "Nothing in this budget commits anyone to a purchase that proves unnecessary.",
        "Smaller running costs are met from petty cash and are not itemised.",
    ],
    "timetable": [
        "All sessions run weekly unless a notice says otherwise.",
        "Please leave the room as you found it and switch off the lights.",
        "Sessions do not run on public holidays.",
        "Newcomers are welcome to try any session once before joining.",
        "If a leader is unwell, a message will be pinned to the door.",
        "Keys must be returned to the hook straight after each session.",
        "Please do not arrive early, as the room may still be in use.",
        "Changes to this timetable will be announced in good time.",
        "Leaders are asked to keep a simple register of who attends.",
        "Rooms should be booked through the usual channel for anything extra.",
        "Hot drinks are available at most sessions for a small donation.",
        "Anyone wishing to start a new session should say so.",
        "Please take your belongings home, as storage space is limited.",
        "This timetable replaces all earlier versions.",
        "Sessions start promptly, so please be ready a few minutes beforehand.",
        "If a room is double-booked by mistake, the regular session has priority.",
        "Windows should be closed and heaters turned off at the end.",
        "Leaders may cancel a session if too few people turn up.",
    ],
    "inventory": [
        "Items on loan at the time of the check are counted as present.",
        "Anything borrowed must be signed out in the book and returned clean.",
        "Damaged items should be reported rather than quietly put back.",
        "Small everyday supplies are not listed here.",
        "Items marked for repair should not be used until they have been seen to.",
        "The store is kept locked; ask for the key.",
        "Please stack things as you found them, with the heaviest at the bottom.",
        "A few unlabelled boxes were found and will be sorted at the next check.",
        "Items belonging to other groups are stored separately and are not counted.",
        "This list replaces the previous one, which should be discarded.",
        "Suggestions for items worth replacing are welcome.",
        "Nothing may be lent to outsiders without permission.",
        "The count was done by hand and checked twice.",
        "Labels have been renewed where they had worn off.",
        "Anything not on this list should be treated as private property.",
        "Shelves have been marked so that each kind of item has its own place.",
        "Please report any item that goes missing as soon as you notice.",
        "Worn-out items are disposed of only after the committee has agreed.",
    ],
}
_FILL_OF = {"budget": "budget", "agm": "minutes", "yearend": "minutes", "midyear": "minutes",
            "notice": "notice", "news": "news", "timetable": "timetable",
            "inventory": "inventory"}


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------

def _money(amount, currency):
    return "{:,} {}".format(amount, currency)


def _date_short(d):
    return "%d %s %d" % (d.day, _MONTHS[d.month - 1], d.year)


def _date_long(d):
    return "%s %s" % (_DAYS[d.weekday()], _date_short(d))


def _day_month(d):
    return "%d %s" % (d.day, _MONTHS[d.month - 1])


def _cap(text):
    return text[0].upper() + text[1:]


def _fresh(rng, used, lo, hi, step):
    """A number in [lo, hi] on the step grid that this world has not used yet."""
    for _ in range(2000):
        value = rng.randrange(lo, hi + 1, step)
        if value not in used:
            used.add(value)
            return value
    raise _Retry()


def _near(rng, used, value, low, high, step):
    """A fresh number close to `value` (between low*value and high*value), not equal to it."""
    for _ in range(2000):
        other = int(round(value * rng.uniform(low, high) / step)) * step
        if other > 0 and other != value and other not in used:
            used.add(other)
            return other
    raise _Retry()


def _minus_minutes(clock, minutes):
    h, m = clock.split(":")
    total = int(h) * 60 + int(m) - minutes
    return "%02d:%02d" % (total // 60, total % 60)


# Events are held from February to November (the December newsletter reports the autumn).
_SEASONS = [(("midsummer", "summer"), [6, 7, 8]), (("spring",), [3, 4, 5]),
            (("autumn", "harvest", "pumpkin", "apple", "lantern"), [9, 10, 11]),
            (("winter", "carol"), [2, 11])]


def _event_months(name):
    """The months in which an event with this name may fall."""
    for words, months in _SEASONS:
        if any(word in name for word in words):
            return months
    return list(range(2, 12))


def _join_and(parts):
    if len(parts) == 1:
        return parts[0]
    return ", ".join(parts[:-1]) + " and " + parts[-1]


# ---------------------------------------------------------------------------
# The world: all the facts of one community, before any document is written
# ---------------------------------------------------------------------------

def _make_world(rng):
    kind = rng.choice(_KINDS)
    used = set()                      # amounts already given out, so that each is unique
    place = rng.choice(_PLACE_A) + rng.choice(_PLACE_B)
    y1 = rng.randint(2009, 2032)
    y0 = y1 - 1
    w = {
        "kind": kind, "place": place, "years": [y0, y1],
        "name": kind["name"].format(place=place, field=rng.choice(kind.get("fields", [""]))),
        "currency": rng.choice(_CURRENCIES),
    }
    venues = kind["venues"]

    firsts = rng.sample(_FIRST, 26)
    surnames = []
    while len(surnames) < 26:
        s = rng.choice(_SUR_A) + rng.choice(_SUR_B)
        if s not in surnames:
            surnames.append(s)
    people = [f + " " + s for f, s in zip(firsts, surnames)]
    w["people"] = people

    # Roles: a different holder of each role in the two years.
    roles = sorted(rng.sample(kind["roles"], 5), key=kind["roles"].index)
    first_holders = rng.sample(people, 5)
    while True:
        pool = first_holders + rng.sample([p for p in people if p not in first_holders], 4)
        second_holders = rng.sample(pool, 5)
        if all(a != b for a, b in zip(first_holders, second_holders)):
            break
    w["roles"] = roles
    w["holder"] = {}
    for r, a, b in zip(roles, first_holders, second_holders):
        w["holder"][(r, y0)] = a
        w["holder"][(r, y1)] = b
    officers = {y0: first_holders, y1: second_holders}

    # Budget lines: six in both years, one only in the first, one only in the second.
    items = rng.sample(kind["budget"], 8)
    w["budget"] = {}
    for item in items[:7]:
        w["budget"][(item, y0)] = _fresh(rng, used, 120, 4800, 10)
    for item in items[:6]:
        w["budget"][(item, y1)] = _near(rng, used, w["budget"][(item, y0)], 0.8, 1.3, 10)
    w["budget"][(items[7], y1)] = _fresh(rng, used, 120, 4800, 10)
    w["budget_common"] = items[:6]
    w["budget_only"] = {y0: items[6], y1: items[7]}
    w["reserve"] = {y: _fresh(rng, used, 300, 6000, 10) for y in (y0, y1)}

    # Actual spending, reported for four lines a year.
    w["spend"] = {}
    for y in (y0, y1):
        lines = [i for i in items if (i, y) in w["budget"]]
        for item in rng.sample(lines, 4):
            w["spend"][(item, y)] = _near(rng, used, w["budget"][(item, y)], 0.75, 1.25, 5)

    # Fees: six different amounts.
    cats = kind["fee_cats"]
    while True:
        base = rng.sample(range(10, 125, 5), 3)
        later = [b + rng.choice([0, 5, 10, 15]) for b in base]
        if len(set(base + later)) == 6:
            break
    w["fee"] = {}
    for c, a, b in zip(cats, base, later):
        w["fee"][(c, y0)] = a
        w["fee"][(c, y1)] = b

    # Meetings and votes.
    lo, hi = kind["size"]
    m0 = rng.randint(lo, hi)
    w["membership"] = {y0: m0, y1: m0 + rng.randint(3, 28)}
    proposals = rng.sample(kind["proposals"], 6)
    w["meeting"] = {}
    w["votes"] = {}

    def vote(proposal, present):
        while True:
            total = rng.randint(max(3, present // 2), present)
            yes = rng.randint(1, total - 1)
            if yes != total - yes:
                return {"proposal": proposal, "for": yes, "against": total - yes}

    def meeting_place():
        return venues[0] if rng.random() < 0.6 else rng.choice(venues)

    for n, y in enumerate((y0, y1)):
        present = rng.randint(max(8, m0 // 4), max(10, min(m0 - 3, 80)))
        w["meeting"][("agm", y)] = {
            "date": datetime.date(y, rng.randint(1, 3), rng.randint(1, 28)),
            "place": meeting_place(), "present": present}
        w["votes"][("agm", y)] = [vote(proposals[3 * n], present)]
        present = rng.randint(5, 9)
        w["meeting"][("midyear", y)] = {
            "date": datetime.date(y, rng.randint(5, 9), rng.randint(1, 28)),
            "place": meeting_place(), "present": present}
        w["votes"][("midyear", y)] = [vote(proposals[3 * n + 1], present),
                                      vote(proposals[3 * n + 2], present)]
        w["meeting"][("yearend", y)] = {
            "date": datetime.date(y, rng.randint(11, 12), rng.randint(1, 20)),
            "place": meeting_place(), "present": rng.randint(5, 9)}
        w["votes"][("yearend", y)] = []

    # Events: three annual ones (both years) and three held once.
    names = rng.sample(kind["events"], 6)
    instances = [(n, y) for n in names[:3] for y in (y0, y1)]
    instances += [(names[3], y0), (names[4], y1), (names[5], rng.choice((y0, y1)))]
    w["annual"] = names[:3]
    w["event_names"] = names
    w["event"] = {}
    days_taken = []
    for name, y in instances:
        months = _event_months(name)
        if (name, y0) in w["event"] and y == y1:
            # An annual event stays near last year's month.
            last = w["event"][(name, y0)]["date"].month
            months = [m for m in months if abs(m - last) <= 1]
        while True:
            d = datetime.date(y, rng.choice(months), rng.randint(1, 28))
            if (d.month, d.day) not in days_taken:
                days_taken.append((d.month, d.day))
                break
        people_came = rng.randint(25, 320)
        start = rng.choice(_TIMES)
        w["event"][(name, y)] = {
            "date": d, "place": rng.choice(venues), "time": start,
            "doors": _minus_minutes(start, 30),
            "price": rng.choice([0, 0, 2, 3, 4, 5, 6, 8, 10, 12, 15]),
            "attendance": people_came,
            "capacity": (people_came // 10) * 10 + rng.choice([10, 20, 30, 50]),
            "raised": _fresh(rng, used, 80, 2400, 5),
            "reply_by": d - datetime.timedelta(days=rng.randint(5, 20)),
            "issue": ("June" if d.month <= 5 else "December", y),
        }
    for y in (y0, y1):
        mine = [k for k in instances if k[1] == y]
        # An annual event often keeps its place; at least two events of a year share one.
        for name in names[:3]:
            if y == y1 and rng.random() < 0.5:
                w["event"][(name, y1)]["place"] = w["event"][(name, y0)]["place"]
        if len({w["event"][k]["place"] for k in mine}) == len(mine):
            a, b = rng.sample(mine, 2)
            w["event"][b]["place"] = w["event"][a]["place"]
        # One officer of the year organises exactly one event; nobody organises two.
        others = rng.sample([p for p in people if p not in officers[y]], len(mine) - 1)
        organisers = [rng.choice(officers[y])] + others
        rng.shuffle(organisers)
        for k, who in zip(mine, organisers):
            w["event"][k]["organiser"] = who
            w["event"][k]["contact"] = rng.choice([p for p in people if p != who])
    w["instances"] = instances

    # Newsletters: two a year; each event is reported in the issue after it.
    w["issues"] = [(m, y) for y in (y0, y1) for m in ("June", "December")]
    w["news"] = {i: {"new_members": rng.randint(2, 14), "thanks": rng.choice(people),
                     "deed": rng.choice(_DEEDS)} for i in w["issues"]}

    # Two timetables in the later year. Four activities are in both; exactly one of them
    # changes its day, and each of the other three changes something else.
    acts = rng.sample(kind["activities"], 6)
    common = acts[:4]
    w["seasons"] = ["spring", "autumn"]
    w["sched_year"] = y1
    w["activities"] = acts
    w["sched"] = {}
    free = [p for p in people if p not in officers[y1]]
    rng.shuffle(free)
    leaders = [rng.choice(officers[y1])] + free[:4]
    rng.shuffle(leaders)
    for act, who in zip(common + [acts[4]], leaders):
        w["sched"][(act, "spring")] = {
            "weekday": rng.choice(_DAYS[:6]), "time": rng.choice(_TIMES),
            "room": rng.choice(venues), "leader": who}
    changes = ["weekday", "time", "room", "leader"]
    rng.shuffle(changes)
    for act, change in zip(common, changes):
        new = dict(w["sched"][(act, "spring")])
        if change == "weekday":
            new["weekday"] = rng.choice([d for d in _DAYS[:6] if d != new["weekday"]])
            w["moved"] = act
        elif change == "time":
            new["time"] = rng.choice([t for t in _TIMES if t != new["time"]])
        elif change == "room":
            new["room"] = rng.choice([v for v in venues if v != new["room"]])
        else:
            new["leader"] = free[4]
        w["sched"][(act, "autumn")] = new
    w["sched"][(acts[5], "autumn")] = {
        "weekday": rng.choice(_DAYS[:6]), "time": rng.choice(_TIMES),
        "room": rng.choice(venues), "leader": free[5]}
    w["sched_common"] = common
    w["sched_only"] = {"spring": acts[4], "autumn": acts[5]}

    # Two inventories, one a year: six items in both, one only in each.
    gear = rng.sample(kind["equipment"], 8)
    w["inv"] = {}
    w["inv_meta"] = {}
    stores = {g: rng.choice(kind["stores"]) for g in gear}
    for n, y in enumerate((y0, y1)):
        month = rng.randint(1, 6)
        w["inv_meta"][y] = {"month": _MONTHS[month - 1], "checker": rng.choice(people),
                            "date": datetime.date(y, month, rng.randint(1, 28))}
    for g in gear[:7]:
        count = rng.randint(3, 40)
        w["inv"][(g, y0)] = {"count": count, "store": stores[g],
                             "faulty": rng.choice([0, 0, 1, 2])}
    for g in gear[:6] + [gear[7]]:
        if g == gear[7]:
            count = rng.randint(3, 40)
        else:
            old = w["inv"][(g, y0)]["count"]
            count = max(2, old + rng.choice([-3, -2, -1, 1, 2, 3, 4, 5, 6, 8]))
            _need(count != old)
        w["inv"][(g, y1)] = {"count": count, "store": stores[g],
                             "faulty": rng.choice([0, 0, 1, 2])}
    w["inv_common"] = gear[:6]
    w["inv_only"] = {y0: gear[6], y1: gear[7]}

    # Every document that could be written about this world.
    homes = []
    for y in (y0, y1):
        homes += [("budget", y), ("agm", y), ("yearend", y), ("midyear", y), ("inventory", y)]
    homes += [("notice", n, y) for n, y in instances]
    homes += [("news", m, y) for m, y in w["issues"]]
    homes += [("timetable", s) for s in w["seasons"]]
    w["homes"] = homes
    return w


# ---------------------------------------------------------------------------
# Writing the documents
# ---------------------------------------------------------------------------

class _Page:
    """One document being written. Every sentence that states a fact goes through fact()."""

    def __init__(self, home, title):
        self.home = tuple(home)
        self.title = title
        self.blocks = []            # ["prose", [sentences]] or ["list", [lines]]
        self.facts = []
        self.fact(title)

    def fact(self, text, *facts):
        """Record `text` as stating the facts (type, key, attr, value); returns the text."""
        if not facts:
            facts = (("header", self.home, "text", ""),)
        for typ, key, attr, value in facts:
            self.facts.append({"type": typ, "key": list(key), "attr": attr, "value": value,
                               "text": text})
        return text

    def prose(self, *sentences):
        self.blocks.append(["prose", [s for s in sentences if s]])

    def listing(self, lines):
        self.blocks.append(["list", list(lines)])

    def text(self):
        parts = [self.title]
        for kind, items in self.blocks:
            if items:
                parts.append((" " if kind == "prose" else "\n").join(items))
        return "\n\n".join(parts)

    def words(self):
        return len(self.text().split())


def _vote_sentences(page, w, mkey, rng):
    out = []
    for v in w["votes"][mkey]:
        result = "carried" if v["for"] > v["against"] else "rejected"
        if rng.random() < 0.5:
            text = "The proposal %s was put to a vote: %d in favour and %d against, so it was %s." % (
                v["proposal"], v["for"], v["against"], result)
        else:
            text = "On the proposal %s, %d voted in favour and %d against; the proposal was %s." % (
                v["proposal"], v["for"], v["against"], result)
        out.append(page.fact(
            text,
            ("vote", [v["proposal"]], "for", v["for"]),
            ("vote", [v["proposal"]], "against", v["against"])))
    return out


def _write_budget(w, home, withheld, rng):
    y = home[1]
    cur = w["currency"]
    page = _Page(home, "%s: budget for %d" % (w["name"], y))
    page.prose(page.fact(rng.choice([
        "This is the budget for %d as approved by the committee.",
        "The committee has approved the following budget for %d.",
        "Below is the agreed budget for %d."]) % y))
    lines = [(i, a) for (i, yy), a in w["budget"].items()
             if yy == y and ("budget", i, y) not in withheld]
    rng.shuffle(lines)
    style = rng.randrange(3)
    out = []
    for item, amount in lines:
        if style == 0:
            text = "- %s: %s" % (_cap(item), _money(amount, cur))
        elif style == 1:
            text = "- %s, %s" % (_cap(item), _money(amount, cur))
        else:
            text = "- %s for %s" % (_money(amount, cur), item)
        out.append(page.fact(text, ("budget", [item, y], "amount", amount)))
    page.listing(out)
    total = sum(a for _, a in lines)
    page.prose(
        page.fact("Total planned spending for %d: %s." % (y, _money(total, cur)),
                  ("total", [y], "amount", total)),
        page.fact("The reserve carried into %d stands at %s." % (y, _money(w["reserve"][y], cur)),
                  ("reserve", [y], "amount", w["reserve"][y])))
    return page


def _write_agm(w, home, withheld, rng):
    y = home[1]
    kind = w["kind"]
    cur = w["currency"]
    m = w["meeting"][("agm", y)]
    page = _Page(home, "%s: minutes of the %s, %s" % (w["name"], kind["agm"], _date_short(m["date"])))
    key = ["agm", y]
    page.prose(
        page.fact("The %s for %d was held on %s at %s." % (
            kind["agm"], y, _date_long(m["date"]), m["place"]),
            ("meeting", key, "date", m["date"].isoformat()),
            ("meeting", key, "place", m["place"])),
        page.fact("%d %s were present." % (m["present"], kind["members"]),
                  ("meeting", key, "present", m["present"])))
    out = []
    for role in w["roles"]:
        if ("role", role, y) in withheld:
            continue
        who = w["holder"][(role, y)]
        text = rng.choice([
            "%(who)s was %(verb)s %(role)s for %(y)d.",
            "The post of %(role)s for %(y)d went to %(who)s.",
            "%(who)s will serve as %(role)s for %(y)d."]) % {
                "who": who, "verb": kind["elected"], "role": role, "y": y}
        out.append(page.fact(text, ("role", [role, y], "person", who)))
    rng.shuffle(out)
    page.prose(*out)
    fees = [(c, w["fee"][(c, y)]) for c in kind["fee_cats"] if ("fee", c, y) not in withheld]
    if fees:
        text = "The %s for %d was set at %s." % (
            kind["fee"], y, _join_and(["%s for %s" % (_money(a, cur), c) for c, a in fees]))
        page.prose(page.fact(text, *[("fee", [c, y], "amount", a) for c, a in fees]))
    page.prose(*_vote_sentences(page, w, ("agm", y), rng))
    return page


def _write_committee(w, home, withheld, rng):
    """The mid-year and the end-of-year committee meetings."""
    mtype, y = home
    cur = w["currency"]
    m = w["meeting"][(mtype, y)]
    page = _Page(home, "%s: minutes of the committee meeting, %s" % (w["name"], _date_short(m["date"])))
    key = [mtype, y]
    page.prose(page.fact(
        "The committee met on %s at %s, with %d committee members present." % (
            _date_long(m["date"]), m["place"], m["present"]),
        ("meeting", key, "date", m["date"].isoformat()),
        ("meeting", key, "place", m["place"]),
        ("meeting", key, "present", m["present"])))
    if mtype == "yearend":
        out = [page.fact("The end-of-year accounts for %d were presented." % y)]
        spends = [(i, a) for (i, yy), a in w["spend"].items() if yy == y]
        rng.shuffle(spends)
        for item, amount in spends:
            text = rng.choice([
                "Spending on %(item)s in %(y)d came to %(amount)s.",
                "Actual spending on %(item)s in %(y)d was %(amount)s.",
                "%(amount)s was spent on %(item)s in %(y)d."]) % {
                    "item": item, "y": y, "amount": _money(amount, cur)}
            out.append(page.fact(text, ("spend", [item, y], "amount", amount)))
        page.prose(*out)
        page.prose(page.fact(
            "At the end of %d %s had %d members." % (y, w["kind"]["the"], w["membership"][y]),
            ("membership", [y], "count", w["membership"][y])))
    page.prose(*_vote_sentences(page, w, (mtype, y), rng))
    return page


def _write_notice(w, home, withheld, rng):
    _, name, y = home
    e = w["event"][(name, y)]
    cur = w["currency"]
    key = [name, y]
    page = _Page(home, "%s: notice of the %d %s" % (w["name"], y, name))
    page.prose(
        page.fact("The %d %s will take place on %s at %s." % (
            y, name, _date_long(e["date"]), e["place"]),
            ("event", key, "date", e["date"].isoformat()),
            ("event", key, "place", e["place"])),
        page.fact("It starts at %s; doors open at %s." % (e["time"], e["doors"]),
                  ("event", key, "time", e["time"]),
                  ("event", key, "doors", e["doors"])))
    page.prose(
        page.fact(rng.choice(["%s is organising it this year.",
                              "This year's organiser is %s."]) % e["organiser"],
                  ("event", key, "organiser", e["organiser"])),
        page.fact("Offers of help should go to %s." % e["contact"],
                  ("event", key, "contact", e["contact"])))
    if e["price"]:
        price = page.fact("Tickets cost %s each." % _money(e["price"], cur),
                          ("event", key, "price", e["price"]))
    else:
        price = page.fact("Entry is free.", ("event", key, "price", 0))
    page.prose(
        price,
        page.fact("Places are limited to %d." % e["capacity"],
                  ("event", key, "capacity", e["capacity"])),
        page.fact("Please reply by %s." % _date_short(e["reply_by"]),
                  ("event", key, "reply_by", e["reply_by"].isoformat())))
    return page


def _write_news(w, home, withheld, rng):
    _, month, y = home
    cur = w["currency"]
    page = _Page(home, "%s: newsletter, %s %d" % (w["name"], month, y))
    reports = [k for k in w["instances"]
               if w["event"][k]["issue"] == (month, y) and ("report", k[0], k[1]) not in withheld]
    reports.sort(key=lambda k: w["event"][k]["date"])
    out = []
    for name, yy in reports:
        e = w["event"][(name, yy)]
        text = rng.choice([
            "The %(y)d %(name)s drew %(n)d people and raised %(amount)s.",
            "%(n)d people came to the %(y)d %(name)s, which raised %(amount)s.",
            "The %(y)d %(name)s raised %(amount)s; %(n)d people came."]) % {
                "y": yy, "name": name, "n": e["attendance"], "amount": _money(e["raised"], cur)}
        out.append(page.fact(text,
                             ("event", [name, yy], "attendance", e["attendance"]),
                             ("event", [name, yy], "raised", e["raised"])))
    if out:
        page.prose(*out)
    n = w["news"][(month, y)]
    page.prose(
        page.fact("%d new members have joined since the last issue." % n["new_members"],
                  ("news", [month, y], "new_members", n["new_members"])),
        page.fact("Special thanks go to %s, who %s." % (n["thanks"], n["deed"]),
                  ("news", [month, y], "thanks", n["thanks"])))
    return page


def _write_timetable(w, home, withheld, rng):
    season = home[1]
    y = w["sched_year"]
    page = _Page(home, "%s: weekly timetable, %s %d" % (w["name"], season, y))
    page.prose(page.fact("This is the weekly timetable for %s %d." % (season, y)))
    rows = [(a, s) for (a, ss), s in w["sched"].items()
            if ss == season and ("sched", a, season) not in withheld]
    rng.shuffle(rows)
    style = rng.randrange(2)
    out = []
    for act, s in rows:
        if style == 0:
            text = "- %s: %ss, %s, %s, led by %s" % (
                _cap(act), s["weekday"], s["time"], s["room"], s["leader"])
        else:
            text = "- %s %s: %s (%s), leader %s" % (
                s["weekday"], s["time"], act, s["room"], s["leader"])
        key = [act, season]
        out.append(page.fact(text,
                             ("sched", key, "weekday", s["weekday"]),
                             ("sched", key, "time", s["time"]),
                             ("sched", key, "room", s["room"]),
                             ("sched", key, "leader", s["leader"])))
    page.listing(out)
    return page


def _write_inventory(w, home, withheld, rng):
    y = home[1]
    meta = w["inv_meta"][y]
    page = _Page(home, "%s: equipment inventory, %s %d" % (w["name"], meta["month"], y))
    page.prose(page.fact(
        "This inventory was checked on %s by %s." % (_date_short(meta["date"]), meta["checker"]),
        ("invmeta", [y], "date", meta["date"].isoformat()),
        ("invmeta", [y], "checker", meta["checker"])))
    rows = [(g, v) for (g, yy), v in w["inv"].items()
            if yy == y and ("inv", g, y) not in withheld]
    rng.shuffle(rows)
    style = rng.randrange(2)
    out = []
    for item, v in rows:
        if style == 0:
            repair = " (%d in need of repair)" % v["faulty"] if v["faulty"] else ""
            text = "- %s: %d%s, kept in %s" % (_cap(item), v["count"], repair, v["store"])
        else:
            repair = "; %d of them need repair" % v["faulty"] if v["faulty"] else ""
            text = "- %d %s in %s%s" % (v["count"], item, v["store"], repair)
        facts = [("inv", [item, y], "count", v["count"]), ("inv", [item, y], "store", v["store"])]
        if v["faulty"]:
            facts.append(("inv", [item, y], "faulty", v["faulty"]))
        out.append(page.fact(text, *facts))
    page.listing(out)
    return page


_WRITERS = {"budget": _write_budget, "agm": _write_agm, "yearend": _write_committee,
            "midyear": _write_committee, "notice": _write_notice, "news": _write_news,
            "timetable": _write_timetable, "inventory": _write_inventory}


# How long a document of each sort usually is (words, before the 150 to 350 limits).
_LENGTH = {"notice": (155, 200), "timetable": (155, 215), "inventory": (160, 230),
           "budget": (160, 230), "minutes": (170, 300), "news": (170, 300)}


def _pad(page, w, rng, used_in_pile):
    """Add filler sentences, in short paragraphs, until the page has a natural length."""
    sort = _FILL_OF[page.home[0]]
    pool = list(_FILL[sort])
    rng.shuffle(pool)
    # Sentences not yet used in this pile come first; none is used twice in one document.
    pool.sort(key=lambda s: s in used_in_pile)
    matters = list(w["kind"]["matters"])
    rng.shuffle(matters)
    target = rng.randint(*_LENGTH[sort])
    own = [b for b in page.blocks if b[0] == "prose"]
    current = None                  # the filler paragraph being written
    for template in pool:
        if page.words() >= target:
            break
        if "{matter}" in template:
            if not matters:
                continue
            sentence = template.format(matter=matters.pop())
        else:
            sentence = template
        if page.words() + len(sentence.split()) > MAX_WORDS:
            continue
        used_in_pile.add(template)
        if own and rng.random() < 0.15:
            rng.choice(own)[1].append(sentence)
            continue
        if current is None or len(current[1]) >= rng.choice([2, 3, 3]):
            current = ["prose", []]
            page.blocks.insert(rng.randint(1, len(page.blocks)), current)
        current[1].append(sentence)
    _need(MIN_WORDS <= page.words() <= MAX_WORDS)


# ---------------------------------------------------------------------------
# Computing answers from the ledger
# ---------------------------------------------------------------------------

def _ref(typ, key, attr):
    return {"type": typ, "key": list(key), "attr": attr}


def _find(ledger, ref):
    return [e for e in ledger
            if e["type"] == ref["type"] and e["key"] == ref["key"] and e["attr"] == ref["attr"]]


def _one(ledger, ref):
    found = _find(ledger, ref)
    _need(len(found) == 1)
    return found[0]


def _clock_forms(clock):
    """Ways of writing a 24-hour time such as 19:30."""
    h, m = [int(x) for x in clock.split(":")]
    forms = ["%02d:%02d" % (h, m), "%d:%02d" % (h, m)]
    h12 = h % 12 or 12
    half = "am" if h < 12 else "pm"
    forms += ["%d:%02d %s" % (h12, m, half), "%d:%02d%s" % (h12, m, half)]
    if m:                           # "19.30"; a bare "19" would be too loose for 19:00
        forms += ["%02d.%02d" % (h, m), "%d.%02d" % (h, m)]
    return forms


def _date_forms(d):
    """Ways of writing a day and a month."""
    month = _MONTHS[d.month - 1]
    forms = ["%d %s" % (d.day, month), "%s %d" % (month, d.day),
             "%d of %s" % (d.day, month), "%d %s" % (d.day, month[:3]),
             "%s %d" % (month[:3], d.day), d.isoformat()]
    for sep in "/.":
        forms += ["%d%s%d" % (d.day, sep, d.month), "%02d%s%02d" % (d.day, sep, d.month),
                  "%d%s%d%s%d" % (d.day, sep, d.month, sep, d.year),
                  "%02d%s%02d%s%d" % (d.day, sep, d.month, sep, d.year)]
    return forms


def _answer(form, value, lists):
    """(gold, accept, reject) for a value of the given form."""
    if form in ("number", "money"):
        return str(value), [], []
    if form == "date":
        d = datetime.date.fromisoformat(value)
        return _day_month(d), _date_forms(d), []
    if form == "time":
        return value, _clock_forms(value), []
    if form == "weekday":
        wrong = [d for d in _DAYS if d != value]
        return value, [value, value + "s", value[:3]], wrong + [d + "s" for d in wrong]
    group = {"name": "people", "place": "venues", "event": "events",
             "activity": "activities"}[form]
    return value, [value], [x for x in lists.get(group, []) if x != value]


def _c_lookup(ledger, args, lists):
    e = _one(ledger, args["ref"])
    gold, accept, reject = _answer(args["form"], e["value"], lists)
    return {"gold": gold, "accept": accept, "reject": reject, "used": [e]}


def _c_absent(ledger, args, lists):
    _need(not _find(ledger, args["ref"]))
    near = []
    for ref in args["near"]:
        near += _find(ledger, ref)
    _need(near)
    return {"gold": NOT_FOUND, "accept": [], "reject": [], "used": near}


def _c_sum(ledger, args, lists):
    used = [_one(ledger, r) for r in args["refs"]]
    return {"gold": str(sum(e["value"] for e in used)), "accept": [], "reject": [], "used": used}


def _c_diff(ledger, args, lists):
    a, b = [_one(ledger, r) for r in args["refs"]]
    _need(a["value"] != b["value"])
    return {"gold": str(abs(a["value"] - b["value"])), "accept": [], "reject": [], "used": [a, b]}


def _c_earlier(ledger, args, lists):
    a, b = [_one(ledger, r) for r in args["refs"]]
    _need(a["value"] != b["value"])
    first = a if a["value"] < b["value"] else b           # ISO dates sort as text
    gold, accept, reject = _answer("event", first["key"][0], lists)
    return {"gold": gold, "accept": accept, "reject": reject, "used": [a, b]}


def _c_count_place(ledger, args, lists):
    notices = [e for e in ledger if e["type"] == "event" and e["attr"] == "place"
               and e["key"][1] == args["year"]]
    used = [e for e in notices if e["value"] == args["place"]]
    _need(len(used) >= 2 and len(notices) > len(used))
    return {"gold": str(len(used)), "accept": [], "reject": [], "used": used}


def _c_role_event(ledger, args, lists):
    role = _one(ledger, args["role"])
    year = role["key"][1]
    events = [e for e in ledger if e["type"] == "event" and e["attr"] == "organiser"
              and e["key"][1] == year and e["value"] == role["value"]]
    _need(len(events) == 1)
    gold, accept, reject = _answer("event", events[0]["key"][0], lists)
    return {"gold": gold, "accept": accept, "reject": reject, "used": [role, events[0]]}


def _c_role_weekday(ledger, args, lists):
    role = _one(ledger, args["role"])
    led = [e for e in ledger if e["type"] == "sched" and e["attr"] == "leader"
           and e["key"][1] == args["season"] and e["value"] == role["value"]]
    _need(len(led) == 1)
    day = _one(ledger, _ref("sched", led[0]["key"], "weekday"))
    gold, accept, reject = _answer("weekday", day["value"], lists)
    return {"gold": gold, "accept": accept, "reject": reject, "used": [role, day]}


def _c_moved(ledger, args, lists):
    days = {}
    for e in ledger:
        if e["type"] == "sched" and e["attr"] == "weekday":
            days.setdefault(e["key"][0], {})[e["key"][1]] = e
    moved = [a for a in sorted(days) if len(days[a]) == 2
             and days[a][args["s0"]]["value"] != days[a][args["s1"]]["value"]]
    _need(len(moved) == 1)
    gold, accept, reject = _answer("activity", moved[0], lists)
    return {"gold": gold, "accept": accept, "reject": reject,
            "used": [days[moved[0]][args["s0"]], days[moved[0]][args["s1"]]]}


_COMPUTE = {"lookup": _c_lookup, "absent": _c_absent, "sum": _c_sum, "diff": _c_diff,
            "earlier": _c_earlier, "count_place": _c_count_place, "role_event": _c_role_event,
            "role_weekday": _c_role_weekday, "moved": _c_moved}


# ---------------------------------------------------------------------------
# Question recipes. Each returns a spec, or None when this world does not fit:
#   compute, args  how the gold answer is computed from the ledger
#   question       the text (without the closing "If the documents do not say ...")
#   need           documents that must be in the pile
#   want           documents with near misses, put in when there is room
#   forbid         documents that must not be in the pile
#   withhold       facts that the documents must leave out
# ---------------------------------------------------------------------------

_HINT = {
    "number": "Answer with a number.",
    "name": "Answer with a full name.",
    "place": "Answer with the name of the place.",
    "weekday": "Answer with the name of the day.",
    "event": "Answer with the name of the event.",
    "activity": "Answer with the name of the activity.",
}


def _hint(form, w, avoid=None):
    if form == "money":
        return "Answer with a number, the amount in %s." % w["currency"]
    if form == "date":
        return "Answer with the day and the month, for example '%s'." % (
            "21 October" if avoid == "9 April" else "9 April")
    if form == "time":
        return "Answer in 24-hour form, for example %s." % ("08:15" if avoid == "18:45" else "18:45")
    return _HINT[form]


def _spec(compute, args, question, need, want=(), forbid=(), withhold=()):
    return {"compute": compute, "args": args, "question": question, "need": list(need),
            "want": list(want), "forbid": list(forbid), "withhold": list(withhold)}


def _lookup(w, ref, form, question, need, want=(), avoid=None):
    return _spec("lookup", {"ref": ref, "form": form},
                 question + " " + _hint(form, w, avoid), need, want)


def _absent(w, ref, form, question, need, near, homes, term, want=(), forbid=(), withhold=()):
    """An absent question: `homes` are the documents that would hold the answer, and
    `term` is a phrase that must not appear in any of them."""
    args = {"ref": ref, "form": form, "near": near, "homes": [list(h) for h in homes],
            "term": term}
    return _spec("absent", args, question + " " + _hint(form, w), need, want, forbid, withhold)


def _other(w, y):
    return w["years"][0] if y == w["years"][1] else w["years"][1]


def _q_budget(w, item, y):
    return "How much was budgeted for %s in %d?" % (item, y)


def _q_spend(w, item, y):
    return "According to the end-of-year accounts, how much was actually spent on %s in %d?" % (item, y)


def _q_role(w, role, y):
    return "Who was %s %s for %d?" % (w["kind"]["elected"], role, y)


def _q_event(w, attr, name, y):
    return {
        "date": "What is the date of the %d %s?",
        "place": "Where does the %d %s take place?",
        "organiser": "Who is the organiser of the %d %s?",
        "time": "At what time does the %d %s start?",
        "attendance": "How many people came to the %d %s?",
        "raised": "How much money did the %d %s raise?",
    }[attr] % (y, name)


def _q_sched(w, attr, act, season):
    y = w["sched_year"]
    return {
        "weekday": "On which day of the week does the %s take place in the %s %d timetable?",
        "time": "At what time does the %s start in the %s %d timetable?",
        "room": "Where is the %s held according to the %s %d timetable?",
        "leader": "Who leads the %s in the %s %d timetable?",
    }[attr] % (act, season, y)


def _q_inv(w, item, y):
    return "How many %s are listed in the %s %d equipment inventory?" % (
        item, w["inv_meta"][y]["month"], y)


def _q_fee(w, cat, y):
    return "What %s was set for %s for %d?" % (w["kind"]["fee"], cat, y)


_EVENT_FORM = {"date": "date", "place": "place", "organiser": "name", "time": "time",
               "attendance": "number", "raised": "money"}
_SCHED_FORM = {"weekday": "weekday", "time": "time", "room": "place", "leader": "name"}


def _issue_home(w, key):
    return ("news",) + w["event"][key]["issue"]


# Needle: one fact in one document.

def _n_budget(w, rng):
    item, y = rng.choice(w["budget_common"]), rng.choice(w["years"])
    return _lookup(w, _ref("budget", [item, y], "amount"), "money", _q_budget(w, item, y),
                   [("budget", y)], [("budget", _other(w, y)), ("yearend", y)])


def _n_spend(w, rng):
    item, y = rng.choice(sorted(w["spend"]))
    return _lookup(w, _ref("spend", [item, y], "amount"), "money", _q_spend(w, item, y),
                   [("yearend", y)], [("budget", y), ("yearend", _other(w, y))])


def _n_role(w, rng):
    role, y = rng.choice(w["roles"]), rng.choice(w["years"])
    return _lookup(w, _ref("role", [role, y], "person"), "name", _q_role(w, role, y),
                   [("agm", y)], [("agm", _other(w, y))])


def _n_event(w, rng):
    name, y = rng.choice(w["instances"])
    attr = rng.choice(["date", "place", "organiser", "time", "attendance", "raised"])
    e = w["event"][(name, y)]
    notice, issue = ("notice", name, y), _issue_home(w, (name, y))
    want = [notice, issue]
    if name in w["annual"]:
        o = _other(w, y)
        want += [("notice", name, o), _issue_home(w, (name, o))]
    need = [issue] if attr in ("attendance", "raised") else [notice]
    avoid = _day_month(e["date"]) if attr == "date" else e["time"]
    return _lookup(w, _ref("event", [name, y], attr), _EVENT_FORM[attr],
                   _q_event(w, attr, name, y), need, want, avoid)


def _n_sched(w, rng):
    act, season = rng.choice(w["sched_common"]), rng.choice(w["seasons"])
    attr = rng.choice(["weekday", "time", "room", "leader"])
    other = [s for s in w["seasons"] if s != season][0]
    return _lookup(w, _ref("sched", [act, season], attr), _SCHED_FORM[attr],
                   _q_sched(w, attr, act, season), [("timetable", season)],
                   [("timetable", other)], w["sched"][(act, season)]["time"])


def _n_inv(w, rng):
    item, y = rng.choice(w["inv_common"]), rng.choice(w["years"])
    v = w["inv"][(item, y)]
    want = [("inventory", _other(w, y))]
    if v["faulty"] and rng.random() < 0.4:
        question = "How many of the %s are marked as needing repair in the %s %d equipment inventory?" % (
            item, w["inv_meta"][y]["month"], y)
        return _lookup(w, _ref("inv", [item, y], "faulty"), "number", question,
                       [("inventory", y)], want)
    return _lookup(w, _ref("inv", [item, y], "count"), "number", _q_inv(w, item, y),
                   [("inventory", y)], want)


def _n_present(w, rng):
    y = rng.choice(w["years"])
    question = "How many %s were present at the %s held in %d?" % (
        w["kind"]["members"], w["kind"]["agm"], y)
    return _lookup(w, _ref("meeting", ["agm", y], "present"), "number", question,
                   [("agm", y)], [("agm", _other(w, y)), ("yearend", y), ("midyear", y)])


def _n_fee(w, rng):
    cat, y = rng.choice(w["kind"]["fee_cats"]), rng.choice(w["years"])
    return _lookup(w, _ref("fee", [cat, y], "amount"), "money", _q_fee(w, cat, y),
                   [("agm", y)], [("agm", _other(w, y))])


def _n_vote(w, rng):
    mkey = rng.choice([k for k in sorted(w["votes"]) if w["votes"][k]])
    v = rng.choice(w["votes"][mkey])
    side = rng.choice(["for", "against"])
    question = "How many votes were cast %s the proposal %s?" % (
        "in favour of" if side == "for" else "against", v["proposal"])
    others = [k for k in sorted(w["votes"]) if w["votes"][k] and k != mkey]
    return _lookup(w, _ref("vote", [v["proposal"]], side), "number", question, [mkey], others)


def _n_membership(w, rng):
    y = rng.choice(w["years"])
    question = "How many members did %s have at the end of %d?" % (w["kind"]["the"], y)
    return _lookup(w, _ref("membership", [y], "count"), "number", question,
                   [("yearend", y)], [("yearend", _other(w, y)), ("agm", y)])


# Multi: facts from two or three documents.

def _m_budget_sum(w, rng):
    item = rng.choice(w["budget_common"])
    y0, y1 = w["years"]
    question = "How much was budgeted for %s in %d and %d together? %s" % (
        item, y0, y1, _hint("money", w))
    refs = [_ref("budget", [item, y], "amount") for y in (y0, y1)]
    return _spec("sum", {"refs": refs}, question, [("budget", y0), ("budget", y1)],
                 [("yearend", y0), ("yearend", y1)])


def _m_budget_spend(w, rng):
    item, y = rng.choice(sorted(w["spend"]))
    question = ("What is the difference between the amount budgeted for %s in %d and the "
                "amount actually spent on it in %d? %s" % (item, y, y, _hint("money", w)))
    refs = [_ref("budget", [item, y], "amount"), _ref("spend", [item, y], "amount")]
    return _spec("diff", {"refs": refs}, question, [("budget", y), ("yearend", y)],
                 [("budget", _other(w, y)), ("yearend", _other(w, y))])


def _m_earlier(w, rng):
    y = rng.choice(w["years"])
    a, b = rng.sample([k for k in w["instances"] if k[1] == y], 2)
    question = "Which comes earlier in %d: the %s or the %s? %s" % (
        y, a[0], b[0], _hint("event", w))
    refs = [_ref("event", list(a), "date"), _ref("event", list(b), "date")]
    return _spec("earlier", {"refs": refs}, question,
                 [("notice",) + a, ("notice",) + b])


def _m_attendance(w, rng):
    name = rng.choice(w["annual"])
    y0, y1 = w["years"]
    more, less = (y1, y0)
    if w["event"][(name, y0)]["attendance"] > w["event"][(name, y1)]["attendance"]:
        more, less = y0, y1
    question = "How many more people came to the %d %s than to the %d %s? %s" % (
        more, name, less, name, _hint("number", w))
    refs = [_ref("event", [name, y], "attendance") for y in (y0, y1)]
    return _spec("diff", {"refs": refs}, question,
                 [_issue_home(w, (name, y0)), _issue_home(w, (name, y1))],
                 [("notice", name, y0), ("notice", name, y1)])


def _m_raised(w, rng):
    name = rng.choice(w["annual"])
    y0, y1 = w["years"]
    question = "How much money did the %d %s and the %d %s raise together? %s" % (
        y0, name, y1, name, _hint("money", w))
    refs = [_ref("event", [name, y], "raised") for y in (y0, y1)]
    return _spec("sum", {"refs": refs}, question,
                 [_issue_home(w, (name, y0)), _issue_home(w, (name, y1))])


def _m_inventory(w, rng):
    item = rng.choice(w["inv_common"])
    y0, y1 = w["years"]
    a, b = w["inv"][(item, y0)]["count"], w["inv"][(item, y1)]["count"]
    labels = ["%s %d" % (w["inv_meta"][y]["month"], y) for y in (y0, y1)]
    question = "How many %s %s are listed in the %s equipment inventory than in the %s one? %s" % (
        "more" if b > a else "fewer", item, labels[1], labels[0], _hint("number", w))
    refs = [_ref("inv", [item, y], "count") for y in (y0, y1)]
    return _spec("diff", {"refs": refs}, question, [("inventory", y0), ("inventory", y1)])


def _m_membership(w, rng):
    y0, y1 = w["years"]
    question = "By how many members did %s grow between the end of %d and the end of %d? %s" % (
        w["kind"]["the"], y0, y1, _hint("number", w))
    refs = [_ref("membership", [y], "count") for y in (y0, y1)]
    return _spec("diff", {"refs": refs}, question, [("yearend", y0), ("yearend", y1)],
                 [("agm", y0), ("agm", y1)])


def _m_place_count(w, rng):
    options = []
    for y in w["years"]:
        mine = [k for k in w["instances"] if k[1] == y]
        for place in w["kind"]["venues"]:
            here = [k for k in mine if w["event"][k]["place"] == place]
            if len(here) >= 2 and len(here) < len(mine):
                options.append((y, place, here, [k for k in mine if k not in here]))
    if not options:
        return None
    y, place, here, elsewhere = rng.choice(options)
    question = ("The pile holds notices of events. How many of the %d events with a notice "
                "take place at %s? %s" % (y, place, _hint("number", w)))
    want = [("notice",) + k for k in elsewhere[1:]]
    want += [("notice",) + k for k in w["instances"] if k[1] != y]
    return _spec("count_place", {"year": y, "place": place}, question,
                 [("notice",) + k for k in here] + [("notice",) + elsewhere[0]], want)


def _m_role_event(w, rng):
    options = []
    for role in w["roles"]:
        for y in w["years"]:
            who = w["holder"][(role, y)]
            events = [k for k in w["instances"] if k[1] == y and w["event"][k]["organiser"] == who]
            if len(events) == 1:
                options.append((role, y, events[0]))
    if not options:
        return None
    role, y, event = rng.choice(options)
    question = "Which %d event is organised by the person who was %s %s for %d? %s" % (
        y, w["kind"]["elected"], role, y, _hint("event", w))
    others = [("notice",) + k for k in w["instances"] if k[1] == y and k != event]
    return _spec("role_event", {"role": _ref("role", [role, y], "person")}, question,
                 [("agm", y), ("notice",) + event], others + [("agm", _other(w, y))])


def _m_role_weekday(w, rng):
    y = w["sched_year"]
    options = []
    for role in w["roles"]:
        who = w["holder"][(role, y)]
        for season in w["seasons"]:
            led = [k for k, s in w["sched"].items() if k[1] == season and s["leader"] == who]
            if len(led) == 1:
                options.append((role, season))
    if not options:
        return None
    role, season = rng.choice(options)
    question = ("On which day of the week does the person who was %s %s for %d lead an "
                "activity in the %s %d timetable? %s" % (
                    w["kind"]["elected"], role, y, season, y, _hint("weekday", w)))
    other = [s for s in w["seasons"] if s != season][0]
    return _spec("role_weekday", {"role": _ref("role", [role, y], "person"), "season": season},
                 question, [("agm", y), ("timetable", season)],
                 [("timetable", other), ("agm", _other(w, y))])


def _m_moved(w, rng):
    y = w["sched_year"]
    s0, s1 = w["seasons"]
    question = ("Which activity takes place on a different day of the week in the %s %d "
                "timetable than in the %s %d timetable? %s" % (s1, y, s0, y, _hint("activity", w)))
    return _spec("moved", {"s0": s0, "s1": s1}, question,
                 [("timetable", s0), ("timetable", s1)])


# Absent: the pile holds near misses but not the answer.

def _a_budget(w, rng):
    y = rng.choice(w["years"])
    o = _other(w, y)
    if rng.random() < 0.5:
        item, withhold = w["budget_only"][o], []        # a line of the other year only
    else:
        item = rng.choice(w["budget_common"])           # a line left out of this year
        withhold = [("budget", item, y)]
    return _absent(w, _ref("budget", [item, y], "amount"), "money", _q_budget(w, item, y),
                   [("budget", y), ("budget", o)], [_ref("budget", [item, o], "amount")],
                   [("budget", y)], item, withhold=withhold)


def _a_spend(w, rng):
    options = [k for k in sorted(w["budget"]) if k not in w["spend"]]
    if not options:
        return None
    item, y = rng.choice(options)
    near = [_ref("budget", [item, y], "amount"), _ref("spend", [item, _other(w, y)], "amount")]
    return _absent(w, _ref("spend", [item, y], "amount"), "money", _q_spend(w, item, y),
                   [("yearend", y), ("budget", y)], near, [("yearend", y)], item,
                   want=[("yearend", _other(w, y))])


def _a_role(w, rng):
    role, y = rng.choice(w["roles"]), rng.choice(w["years"])
    o = _other(w, y)
    return _absent(w, _ref("role", [role, y], "person"), "name", _q_role(w, role, y),
                   [("agm", y), ("agm", o)], [_ref("role", [role, o], "person")],
                   [("agm", y)], role, withhold=[("role", role, y)])


def _a_role_year(w, rng):
    role = rng.choice(w["roles"])
    y = rng.choice([w["years"][0] - 1, w["years"][1] + 1])     # a year with no documents
    near = [_ref("role", [role, yy], "person") for yy in w["years"]]
    return _absent(w, _ref("role", [role, y], "person"), "name", _q_role(w, role, y),
                   [("agm", w["years"][0]), ("agm", w["years"][1])], near, [("agm", y)], role)


def _a_attendance(w, rng):
    name, y = rng.choice(w["annual"]), rng.choice(w["years"])
    o = _other(w, y)
    attr = rng.choice(["attendance", "raised"])
    near = [_ref("event", [name, o], attr), _ref("event", [name, y], "capacity")]
    return _absent(w, _ref("event", [name, y], attr), _EVENT_FORM[attr],
                   _q_event(w, attr, name, y),
                   [_issue_home(w, (name, y)), ("notice", name, y), _issue_home(w, (name, o))],
                   near, [_issue_home(w, (name, y))], "%d %s" % (y, name),
                   withhold=[("report", name, y)])


def _a_event_notice(w, rng):
    name, y = rng.choice(w["annual"]), rng.choice(w["years"])
    o = _other(w, y)
    attr = rng.choice(["date", "place", "organiser", "time"])
    near = [_ref("event", [name, o], attr), _ref("event", [name, y], "attendance")]
    return _absent(w, _ref("event", [name, y], attr), _EVENT_FORM[attr],
                   _q_event(w, attr, name, y),
                   [_issue_home(w, (name, y)), ("notice", name, o)], near,
                   [("notice", name, y)], "%d %s" % (y, name), forbid=[("notice", name, y)])


def _a_sched(w, rng):
    season = rng.choice(w["seasons"])
    other = [s for s in w["seasons"] if s != season][0]
    attr = rng.choice(["weekday", "time", "room", "leader"])
    if rng.random() < 0.5:
        act, withhold = w["sched_only"][other], []
    else:
        act = rng.choice(w["sched_common"])
        withhold = [("sched", act, season)]
    return _absent(w, _ref("sched", [act, season], attr), _SCHED_FORM[attr],
                   _q_sched(w, attr, act, season),
                   [("timetable", season), ("timetable", other)],
                   [_ref("sched", [act, other], attr)], [("timetable", season)], act,
                   withhold=withhold)


def _a_inv(w, rng):
    y = rng.choice(w["years"])
    o = _other(w, y)
    if rng.random() < 0.5:
        item, withhold = w["inv_only"][o], []
    else:
        item = rng.choice(w["inv_common"])
        withhold = [("inv", item, y)]
    return _absent(w, _ref("inv", [item, y], "count"), "number", _q_inv(w, item, y),
                   [("inventory", y), ("inventory", o)], [_ref("inv", [item, o], "count")],
                   [("inventory", y)], item, withhold=withhold)


def _a_fee(w, rng):
    cat, y = rng.choice(w["kind"]["fee_cats"]), rng.choice(w["years"])
    o = _other(w, y)
    return _absent(w, _ref("fee", [cat, y], "amount"), "money", _q_fee(w, cat, y),
                   [("agm", y), ("agm", o)], [_ref("fee", [cat, o], "amount")],
                   [("agm", y)], cat, withhold=[("fee", cat, y)])


_RECIPES = {
    "needle": [_n_budget, _n_spend, _n_role, _n_event, _n_sched, _n_inv, _n_present, _n_fee,
               _n_vote, _n_membership, _n_event, _n_sched],
    "multi": [_m_budget_sum, _m_budget_spend, _m_earlier, _m_attendance, _m_raised,
              _m_inventory, _m_membership, _m_place_count, _m_role_event, _m_role_weekday,
              _m_moved],
    "absent": [_a_budget, _a_spend, _a_role, _a_role_year, _a_attendance, _a_event_notice,
               _a_sched, _a_inv, _a_fee],
}


# ---------------------------------------------------------------------------
# Building one read task
# ---------------------------------------------------------------------------

def _build_read(rng, sub, recipe, docs_per_pile, task_id, taken=()):
    w = _make_world(rng)
    _need(w["name"] not in taken)           # no two piles of a set share a community
    spec = recipe(w, rng)
    _need(spec is not None)

    # Which documents are in the pile.
    forbid = [tuple(h) for h in spec["forbid"]]
    chosen = []
    for h in spec["need"] + spec["want"]:
        h = tuple(h)
        if h not in chosen and h not in forbid and (h in spec["need"] or len(chosen) < docs_per_pile):
            chosen.append(h)
    _need(len(chosen) <= docs_per_pile and all(tuple(h) in w["homes"] for h in chosen))
    rest = [h for h in w["homes"] if h not in chosen and h not in forbid]
    rng.shuffle(rest)
    chosen += rest[:docs_per_pile - len(chosen)]
    _need(len(chosen) == docs_per_pile)
    rng.shuffle(chosen)

    withheld = set(tuple(x) for x in spec["withhold"])
    used_fill = set()
    docs, ledger, homes = [], [], {}
    for n, home in enumerate(chosen):
        page = _WRITERS[home[0]](w, home, withheld, rng)
        _pad(page, w, rng, used_fill)
        doc_id = "d%02d" % (n + 1)
        docs.append(Doc(id=doc_id, title=page.title, text=page.text()))
        homes[doc_id] = list(home)
        for f in page.facts:
            entry = dict(f)
            entry["doc"] = doc_id
            ledger.append(entry)

    lists = {"people": list(w["people"]), "venues": list(w["kind"]["venues"]),
             "events": list(w["event_names"]), "activities": list(w["activities"])}
    result = _COMPUTE[spec["compute"]](ledger, spec["args"], lists)
    used_docs = sorted({e["doc"] for e in result["used"]})
    if sub == "needle":
        _need(len(result["used"]) == 1)
    elif sub == "multi":
        _need(len(used_docs) >= 2)
    places = "; ".join("%s: %s" % (e["doc"], e["text"].lstrip("- ")) for e in result["used"])
    if sub == "absent":
        note = "absent (%s). Near misses: %s" % (recipe.__name__, places)
    else:
        note = "%s (%s). %s" % (sub, recipe.__name__, places)

    # The facts the answer rests on, for the tournament's stand-in owner:
    # [value, the sentence that states it, key words...].
    support = []
    if sub != "absent":
        for e in result["used"]:
            value = e["value"]
            if e["attr"] in ("date", "reply_by"):
                value = _day_month(datetime.date.fromisoformat(value))
            support.append([str(value), e["text"]] + [str(k) for k in e["key"]])

    job = Job(id=task_id, owner="", kind="read", question=spec["question"] + IF_ABSENT, docs=docs)
    task = Task(
        id=task_id, job=job, gold=result["gold"],
        accept=[normalise(a) for a in result["accept"]], kind="read", note=note, sub=sub,
        reject=result["reject"],
        meta={"recipe": recipe.__name__, "compute": spec["compute"], "args": spec["args"],
              "ledger": ledger, "homes": homes, "lists": lists, "community": w["name"],
              "used_docs": used_docs, "support": support})
    _need(not verify(task))
    return task


def generate_read(n, seed, docs_per_pile=16):
    """n tasks of kind "read": about 40% needle, 40% multi and 20% absent."""
    if not MIN_DOCS <= docs_per_pile <= MAX_DOCS:
        raise ValueError("docs_per_pile must be between %d and %d" % (MIN_DOCS, MAX_DOCS))
    n_absent = int(round(0.2 * n))
    n_multi = int(round(0.4 * n))
    subs = ["absent"] * n_absent + ["multi"] * n_multi + ["needle"] * (n - n_absent - n_multi)
    order = random.Random(seed * 1000003 + 11)
    order.shuffle(subs)
    recipes = {}
    for sub in sorted(_RECIPES):
        recipes[sub] = list(_RECIPES[sub])
        order.shuffle(recipes[sub])
    seen = {"needle": 0, "multi": 0, "absent": 0}
    tasks = []
    for i, sub in enumerate(subs):
        task_id = "read-%d-%03d" % (seed, i)
        for attempt in range(200):
            recipe = recipes[sub][(seen[sub] + attempt) % len(recipes[sub])]
            try:
                tasks.append(_build_read(_rng(seed, 1, i, attempt), sub, recipe,
                                         docs_per_pile, task_id,
                                         [t.meta["community"] for t in tasks]))
                break
            except _Retry:
                continue
        else:
            raise RuntimeError("could not build task %s" % task_id)
        seen[sub] += 1
    return tasks


MAX_COMMUNITIES = 8


def generate_read_archive(n, seed, communities=2, docs_per_pile=16):
    """n reading tasks over a shared archive of several communities.

    Each task is one of generate_read(n, seed, docs_per_pile) with the documents of
    communities - 1 other communities mixed into its pile, and its question says which
    community it is about ("About the Grindletoft Allotment Society: ..."). The gold answer
    and the ledger are those of the task's own community. The other documents are whole
    piles made the same way from another seed, so they hold the same kinds of facts (budgets,
    officers, timetables) about other places: a reader has to mind the community's name.
    Their ids start with "x" and are listed in meta["distractors"]. communities=1 gives the
    plain tasks with the community named.
    """
    if not 1 <= communities <= MAX_COMMUNITIES:
        raise ValueError("communities must be between 1 and %d" % MAX_COMMUNITIES)
    tasks = generate_read(n, seed, docs_per_pile)
    extra = communities - 1
    pool = generate_read(max(n, extra + 2), seed * 7919 + 104729, docs_per_pile) if extra else []
    out = []
    for i, task in enumerate(tasks):
        own = task.meta["community"]
        people = set(task.meta["lists"]["people"])
        others, j = [], 0
        while len(others) < extra:
            if j >= len(pool):
                raise RuntimeError("could not find %d other communities for %s" % (extra, task.id))
            cand = pool[(i * extra + j) % len(pool)]
            j += 1
            name = cand.meta["community"]
            if name == own or name in [o.meta["community"] for o in others]:
                continue
            if people & set(cand.meta["lists"]["people"]):
                continue                # nobody belongs to two communities of one archive
            others.append(cand)
        docs = list(task.job.docs)
        distractors = []
        for k, other in enumerate(others):
            for d in other.job.docs:
                doc_id = "x%d%s" % (k + 1, d.id)
                docs.append(Doc(id=doc_id, title=d.title, text=d.text))
                distractors.append(doc_id)
        _rng(seed, 3, i, 0).shuffle(docs)
        question = "About the %s: %s" % (own, task.job.question)
        job = Job(id=task.job.id, owner="", kind="read", question=question, docs=docs)
        meta = dict(task.meta)
        meta["distractors"] = distractors
        meta["communities"] = [own] + [o.meta["community"] for o in others]
        new = Task(id=task.id, job=job, gold=task.gold, accept=list(task.accept), kind="read",
                   note=task.note, sub=task.sub, reject=list(task.reject), meta=meta)
        problems = verify(new)
        if problems:
            raise RuntimeError("%s: %s" % (task.id, "; ".join(problems)))
        out.append(new)
    return out


# ---------------------------------------------------------------------------
# Opinion tasks
# ---------------------------------------------------------------------------

def calc(expr):
    """The exact value of an arithmetic expression (+ - * / // % and brackets)."""
    def walk(node):
        if isinstance(node, ast.Expression):
            return walk(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, int):
            return Fraction(node.value)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return -walk(node.operand)
        if isinstance(node, ast.BinOp):
            a, b = walk(node.left), walk(node.right)
            if isinstance(node.op, ast.Add):
                return a + b
            if isinstance(node.op, ast.Sub):
                return a - b
            if isinstance(node.op, ast.Mult):
                return a * b
            if isinstance(node.op, ast.Div):
                return a / b
            if isinstance(node.op, ast.FloorDiv):
                return Fraction(a // b)
            if isinstance(node.op, ast.Mod):
                return a % b
        raise ValueError("not plain arithmetic: %r" % expr)
    return walk(ast.parse(expr, mode="eval"))


def _plain(value):
    """A Fraction as "12" or "22.1"; it must have at most two decimals."""
    value = Fraction(value)
    if value.denominator == 1:
        return str(value.numerator)
    _need((value * 100).denominator == 1)
    return ("%.2f" % float(value)).rstrip("0")


def _op_arithmetic(rng, level):
    cur = rng.choice(_CURRENCIES)
    a_name, b_name, c_name = rng.sample(_FIRST, 3)
    r = rng.randint
    number = "Answer with a number."
    money = "Answer with a number, the amount in %s." % cur
    if level == 1:
        pick = rng.randrange(3)
        if pick == 0:
            p, a = r(3, 18), r(3, 9)
            m = [x for x in (50, 100, 200) if x > a * p][0]
            q = "A notebook costs %d %s. %s buys %d notebooks and pays with %d %s. How much change does %s get? %s" % (
                p, cur, a_name, a, m, cur, a_name, money)
            expr = "%d - %d*%d" % (m, a, p)
        elif pick == 1:
            rows, seats = r(8, 24), r(6, 18)
            taken = r(10, rows * seats - 10)
            q = "A hall has %d rows of %d seats. %d of the seats are taken. How many seats are free? %s" % (
                rows, seats, taken, number)
            expr = "%d*%d - %d" % (rows, seats, taken)
        else:
            a, b, t = r(20, 60), r(20, 60), r(4, 9)
            _need((a + b) % t != 0)
            q = ("%d children from one school and %d children from another are put together and "
                 "divided into teams of %d. As many full teams as possible are formed. How many "
                 "children are left over? %s" % (a, b, t, number))
            expr = "(%d + %d) %% %d" % (a, b, t)
    elif level == 2:
        pick = rng.randrange(5)
        if pick == 0:
            a, p, b, q2 = r(6, 30), r(12, 45), r(2, 8), r(60, 180)
            q = "A club buys %d chairs at %d %s each and %d tables at %d %s each. How much does it pay in total? %s" % (
                a, p, cur, b, q2, cur, money)
            expr = "%d*%d + %d*%d" % (a, p, b, q2)
        elif pick == 1:
            a, p, h, b = r(40, 160), r(4, 12), r(80, 200), r(60, 150)
            _need(a * p - h - b > 0)
            q = ("A club sells %d tickets at %d %s each. From this money it pays %d %s for the "
                 "hall and %d %s for the band. How much money is left? %s" % (
                     a, p, cur, h, cur, b, cur, money))
            expr = "%d*%d - %d - %d" % (a, p, h, b)
        elif pick == 2:
            s, wk, k = r(40, 200), r(8, 25), r(6, 15)
            x = r(60, s + wk * k - 5)
            q = ("%s has %d %s and saves another %d %s every week. After %d weeks %s buys a "
                 "bicycle for %d %s. How much money does %s have left? %s" % (
                     a_name, s, cur, wk, cur, k, a_name, x, cur, a_name, money))
            expr = "%d + %d*%d - %d" % (s, wk, k, x)
        elif pick == 3:
            a, b, d = r(4, 12), r(12, 30), r(4, 8)
            c = r(5, 40)
            _need((a * b - c) > 0 and (a * b - c) % d == 0)
            q = ("A baker bakes %d trays of %d rolls. %d rolls are set aside, and the rest are "
                 "packed in bags of %d. How many bags are filled? %s" % (a, b, c, d, number))
            expr = "(%d*%d - %d) // %d" % (a, b, c, d)
        else:
            a, b, c = r(80, 400), r(80, 400), r(80, 400)
            _need((a + b + c) % 3 == 0)
            q = ("A stall takes %d %s on Friday, %d %s on Saturday and %d %s on Sunday. What is "
                 "the average amount taken per day? %s" % (a, cur, b, cur, c, cur, money))
            expr = "(%d + %d + %d) // 3" % (a, b, c)
    else:
        pick = rng.randrange(4)
        if pick == 0:
            x, k = r(12, 60), r(2, 5)
            d = r(3, k * x - 1)
            q = ("%s has %d stamps. %s has %d times as many stamps as %s. %s has %d fewer stamps "
                 "than %s. How many stamps do the three have together? %s" % (
                     a_name, x, b_name, k, a_name, c_name, d, b_name, number))
            expr = "%d + %d*%d + (%d*%d - %d)" % (x, k, x, k, x, d)
        elif pick == 1:
            p, c, s = rng.choice([8, 12, 16, 20]), r(12, 90) * 10, rng.choice([100, 250, 500])
            q = ("A newsletter has %d pages, and %d copies are printed. One sheet of paper holds "
                 "4 pages. Paper is sold in packs of %d sheets, and only whole packs can be "
                 "bought. How many packs are needed? %s" % (p, c, s, number))
            expr = "(%d*%d//4 + %d - 1) // %d" % (c, p, s, s)
        elif pick == 2:
            a, c, p, q2 = r(20, 90), r(10, 60), r(8, 15), r(3, 7)
            h = r(100, a * p)
            q = ("%d adults and %d children come to a show. An adult ticket costs %d %s and a "
                 "child ticket costs %d %s. From the ticket money the organisers pay %d %s for "
                 "the hall. How much is left? %s" % (a, c, p, cur, q2, cur, h, cur, money))
            expr = "%d*%d + %d*%d - %d" % (a, p, c, q2, h)
        else:
            h, d, rate = r(4, 8), r(3, 12), r(9, 25)
            t, f = r(10, 60), r(15, 90)
            q = ("%s works %d hours a day for %d days and is paid %d %s an hour. Out of this pay "
                 "%s spends %d %s on travel and %d %s on tools. How much is left? %s" % (
                     a_name, h, d, rate, cur, a_name, t, cur, f, cur, money))
            expr = "%d*%d*%d - %d - %d" % (h, d, rate, t, f)
    value = calc(expr)
    _need(value > 0)
    return {"question": q, "gold": _plain(value), "meta": {"expr": expr}, "note": expr}


def _th(n):
    if 10 <= n % 100 <= 20:
        return "%dth" % n
    return "%d%s" % (n, {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th"))


def _op_dates(rng, level):
    r = rng.randint
    year = r(2001, 2040)
    day_hint = "Answer with the name of the day."
    if level == 1:
        if rng.random() < 0.5:
            d1 = datetime.date(year, r(1, 12), r(1, 9))
            d2 = d1 + datetime.timedelta(days=r(8, 19))
            q = ("In a certain month, the %s falls on a %s. On which day of the week does the %s "
                 "of the same month fall? %s" % (_th(d1.day), _DAYS[d1.weekday()], _th(d2.day), day_hint))
            return _date_task(q, "weekday", d1, d2)
        start, lasts = r(7, 18) * 60 + r(0, 11) * 5, r(9, 40) * 5
        _need(lasts % 60 != 0)
        return _clock_task(
            "A meeting starts at %s and lasts %d minutes. At what time does it end?",
            "end", start, lasts)
    if level == 2:
        pick = rng.randrange(3)
        d1 = datetime.date(year, r(1, 10), r(1, 28))
        if pick == 0:
            d2 = d1 + datetime.timedelta(days=r(20, 75))
            q = "What is the date %d days after %s?" % ((d2 - d1).days, _date_short(d1))
            return _date_task(q, "date", d1, d2)
        if pick == 1:
            d2 = d1 + datetime.timedelta(days=r(30, 75))
            q = ("How many days are there from %s to %s, counting the last day but not the "
                 "first? Answer with a number." % (_date_short(d1), _date_short(d2)))
            return _date_task(q, "days", d1, d2)
        start, end = r(20, 23) * 60 + r(0, 11) * 5, r(4, 8) * 60 + r(0, 11) * 5
        return _clock_task(
            "A night shift starts at %s and ends at %s the next morning. How many minutes long "
            "is the shift? Answer with a number.", "span", start, end)
    pick = rng.randrange(3)
    if pick == 0:
        d1 = datetime.date(year, r(1, 6), r(1, 28))
        d2 = d1 + datetime.timedelta(days=r(60, 180))
        q = "%s is a %s. On which day of the week does %s fall? %s" % (
            _date_short(d1), _DAYS[d1.weekday()], _date_short(d2), day_hint)
        return _date_task(q, "weekday", d1, d2)
    if pick == 1:
        d1 = datetime.date(year, r(3, 12), r(1, 28))
        d2 = d1 - datetime.timedelta(days=r(30, 90))
        q = "What was the date %d days before %s?" % ((d1 - d2).days, _date_short(d1))
        return _date_task(q, "date", d1, d2)
    d1 = datetime.date(year, r(1, 10), r(1, 28))
    sessions = r(6, 14)
    d2 = d1 + datetime.timedelta(days=7 * (sessions - 1))
    q = ("A course meets once a week on the same day, with no breaks. The first session is on "
         "%s and there are %d sessions in all. What is the date of the last session?" % (
             _date_long(d1), sessions))
    return _date_task(q, "date", d1, d2, sessions=sessions)


def _date_task(question, want, d1, d2, sessions=None):
    """A date question. `want` is what is asked about d2: its weekday, its date, or the days from d1."""
    meta = {"want": want, "d1": d1.isoformat(), "d2": d2.isoformat()}
    if sessions:
        meta["sessions"] = sessions
    out = {"meta": meta, "note": "%s -> %s (%s)" % (d1.isoformat(), d2.isoformat(), want)}
    if want == "weekday":
        gold, accept, reject = _answer("weekday", _DAYS[d2.weekday()], {})
        out.update(question=question, gold=gold, accept=accept, reject=reject)
    elif want == "date":
        example = "21 October" if _day_month(d2) == "9 April" else "9 April"
        out.update(question="%s Answer with the day and the month, for example '%s'." % (question, example),
                   gold=_day_month(d2), accept=_date_forms(d2))
    else:
        out.update(question=question, gold=str((d2 - d1).days))
    return out


def _hhmm(minutes):
    return "%02d:%02d" % (minutes // 60 % 24, minutes % 60)


def _clock_task(template, want, start, other):
    """`end`: start plus a length in minutes; `span`: minutes from start to a time next morning."""
    meta = {"want": want, "start": start, "other": other}
    if want == "end":
        end = start + other
        _need(end < 24 * 60)
        gold = _hhmm(end)
        example = "08:15" if gold == "18:45" else "18:45"
        question = (template % (_hhmm(start), other)) + " Answer in 24-hour form, for example %s." % example
        return {"question": question, "gold": gold, "accept": _clock_forms(gold), "meta": meta,
                "note": "%s + %d min" % (_hhmm(start), other)}
    gold = str(24 * 60 - start + other)
    return {"question": template % (_hhmm(start), _hhmm(other)), "gold": gold, "meta": meta,
            "note": "%s to %s next day" % (_hhmm(start), _hhmm(other))}


_ORDER_THEMES = [
    {"intro": "%s ran a race. There were no ties.",
     "before": "%s finished somewhere ahead of %s.",
     "next": "%s finished directly ahead of %s.",
     "notfirst": "%s did not finish first.", "notlast": "%s did not finish last.",
     "apart": "Exactly one runner finished between %s and %s.",
     "ask": "Who finished %s?"},
    {"intro": "%s stand in a single queue at a counter.",
     "before": "%s stands somewhere in front of %s.",
     "next": "%s stands directly in front of %s.",
     "notfirst": "%s is not at the front of the queue.",
     "notlast": "%s is not at the back of the queue.",
     "apart": "Exactly one person stands between %s and %s.",
     "ask": "Who is %s in the queue, counting from the front?"},
    {"intro": "%s each give one talk at a meeting, one after another.",
     "before": "%s speaks some time before %s.",
     "next": "%s speaks directly before %s.",
     "notfirst": "%s does not speak first.", "notlast": "%s does not speak last.",
     "apart": "Exactly one talk comes between the talks of %s and %s.",
     "ask": "Who gives the %s talk?"},
]


def order_fits(order, clues):
    """True if the order (first to last) satisfies every clue."""
    pos = {name: i for i, name in enumerate(order)}
    for clue in clues:
        kind = clue[0]
        if kind == "before" and not pos[clue[1]] < pos[clue[2]]:
            return False
        if kind == "next" and pos[clue[2]] - pos[clue[1]] != 1:
            return False
        if kind == "notfirst" and pos[clue[1]] == 0:
            return False
        if kind == "notlast" and pos[clue[1]] == len(order) - 1:
            return False
        if kind == "apart" and abs(pos[clue[1]] - pos[clue[2]]) != 2:
            return False
    return True


def order_solutions(items, clues):
    """Every order of the items that satisfies the clues (brute force)."""
    return [list(p) for p in itertools.permutations(items) if order_fits(p, clues)]


def _op_ordering(rng, level):
    n = level + 2
    names = sorted(rng.sample(_FIRST, n))
    order = list(names)
    rng.shuffle(order)
    _need(order != names)
    # Every true clue; "next" clues give a lot away, so at most one is offered.
    clues = []
    for i in range(n):
        for j in range(i + 1, n):
            if j - i >= 2 or rng.random() < 0.5:
                clues.append(["before", order[i], order[j]])
            if j - i == 2:
                pair = [order[i], order[j]]
                rng.shuffle(pair)
                clues.append(["apart"] + pair)
    for i in range(1, n):
        clues.append(["notfirst", order[i]])
    for i in range(n - 1):
        clues.append(["notlast", order[i]])
    rng.shuffle(clues)
    i = rng.randrange(n - 1)
    clues.insert(rng.randrange(len(clues)), ["next", order[i], order[i + 1]])
    # Add clues until one order is left, then drop every clue that is not needed.
    chosen = []
    for clue in clues:
        if len(order_solutions(names, chosen)) == 1:
            break
        if len(order_solutions(names, chosen + [clue])) < len(order_solutions(names, chosen)):
            chosen.append(clue)
    for clue in list(chosen):
        rest = [c for c in chosen if c is not clue]
        if len(order_solutions(names, rest)) == 1:
            chosen = rest
    _need(order_solutions(names, chosen) == [order])
    _need(len(chosen) >= n - 1)
    theme_index = rng.randrange(len(_ORDER_THEMES))
    theme = _ORDER_THEMES[theme_index]
    ask = rng.randrange(n)
    sentences = [theme[c[0]] % tuple(c[1:]) for c in chosen]
    count = ["Three", "Four", "Five"][n - 3]
    intro = theme["intro"] % ("%s people, %s," % (count, _join_and(names)))
    question = "%s %s %s Answer with a name." % (
        intro, " ".join(sentences), theme["ask"] % _ORDINALS[ask])
    return {"question": question, "gold": order[ask], "accept": [order[ask]],
            "reject": [x for x in names if x != order[ask]],
            "meta": {"items": names, "clues": chosen, "order": order, "ask": ask,
                     "theme": theme_index},
            "note": "order: %s" % ", ".join(order)}


def _op_rates(rng, level):
    r = rng.randint
    number = "Answer with a number."
    if level == 1:
        pick = rng.randrange(3)
        if pick == 0:
            rate, t, t2 = r(6, 40), r(3, 9), r(10, 30)
            q = "A printer prints %d pages in %d minutes at a steady rate. How many pages does it print in %d minutes? %s" % (
                rate * t, t, t2, number)
            expr = "%d * %d / %d" % (rate * t, t2, t)
        elif pick == 1:
            p, g = rng.choice([4, 6, 8]), rng.choice([50, 60, 75, 80, 125])
            people = rng.choice([x for x in (3, 5, 9, 10, 12, 14) if x != p])
            q = "A recipe for %d people uses %d g of flour. How many grams of flour are needed for %d people? %s" % (
                p, g * p, people, number)
            expr = "%d * %d / %d" % (g * p, people, p)
        else:
            v, m = r(12, 30), rng.choice([20, 30, 40, 45, 50, 80, 90, 100])
            _need(v * m % 60 == 0)
            q = "A cyclist rides %d km in %d minutes at a steady speed. What is the speed in km per hour? %s" % (
                v * m // 60, m, number)
            expr = "%d * 60 / %d" % (v * m // 60, m)
    elif level == 2:
        pick = rng.randrange(4)
        if pick == 0:
            a, h, b = r(2, 6), r(3, 12), r(2, 9)
            _need(a != b and a * h % b == 0)
            q = ("%d pumps fill a tank in %d hours. All pumps work at the same rate. How many "
                 "hours would %d such pumps need to fill the same tank? %s" % (a, h, b, number))
            expr = "%d * %d / %d" % (a, h, b)
        elif pick == 1:
            c10, d = rng.choice([45, 50, 60, 65, 75, 80]), r(6, 30) * 20
            q = ("A van uses %s litres of fuel for every 100 km. How many litres does it use for "
                 "%d km? Answer with a number of litres." % (_plain(Fraction(c10, 10)), d))
            expr = "%d / 10 * %d / 100" % (c10, d)
        elif pick == 2:
            x10, s = rng.choice([12, 15, 20, 24, 30, 36, 45]), rng.choice([50, 100, 150, 200, 300])
            _need(x10 * 100 % s == 0)
            q = ("A path is %s km long. A marker stands at the start, another at the end, and "
                 "one every %d metres in between. How many markers are there in all? %s" % (
                     _plain(Fraction(x10, 10)), s, number))
            expr = "%d / 10 * 1000 / %d + 1" % (x10, s)
        else:
            b, halves = rng.choice([12, 20, 30, 40, 50]), rng.choice([3, 4, 5, 6, 8, 9, 12])
            bottles = b * 30 * halves
            q = ("A machine fills %d bottles a minute. How many hours does it need to fill %d "
                 "bottles? Answer with a number of hours, for example %s." % (
                     b, bottles, "3.5" if halves == 5 else "2.5"))
            expr = "%d / %d / 60" % (bottles, b)
    else:
        pick = rng.randrange(3)
        if pick == 0:
            v1, v2 = rng.sample([3, 4, 5, 6], 2)
            d1, d2 = r(2, 12), r(2, 12)
            _need(60 * d1 % v1 == 0 and 60 * d2 % v2 == 0)
            q = ("A walker covers the first %d km at %d km per hour and the remaining %d km at "
                 "%d km per hour. How many minutes does the whole walk take? %s" % (
                     d1, v1, d2, v2, number))
            expr = "%d * 60 / %d + %d * 60 / %d" % (d1, v1, d2, v2)
        elif pick == 1:
            a, b = rng.choice([(10, 15), (12, 24), (20, 30), (15, 30), (12, 36), (20, 60),
                               (30, 45), (24, 40), (10, 40), (18, 36)])
            q = ("One tap alone fills a tank in %d minutes. A second tap alone fills it in %d "
                 "minutes. How many minutes do the two taps need together? %s" % (a, b, number))
            expr = "1 / (1 / %d + 1 / %d)" % (a, b)
        else:
            v, s = rng.choice([36, 54, 72, 90, 108]), rng.choice([5, 10, 20, 30, 45])
            q = "A car travels at a steady %d km per hour. How many metres does it travel in %d seconds? %s" % (
                v, s, number)
            expr = "%d * 1000 / 3600 * %d" % (v, s)
    value = calc(expr)
    _need(value > 0)
    return {"question": q, "gold": _plain(value), "meta": {"expr": expr}, "note": expr}


def chance(spec):
    """The exact answer of a chance or counting question, by listing every case."""
    t = spec["type"]
    if t == "bag1":
        balls = ["r"] * spec["red"] + ["b"] * spec["blue"]
        return Fraction(sum(1 for x in balls if x == "r"), len(balls))
    if t == "bag2":
        balls = ["r"] * spec["red"] + ["b"] * spec["blue"]
        draws = list(itertools.permutations(range(len(balls)), 2))
        return Fraction(sum(1 for i, j in draws if balls[i] == "r" and balls[j] == "r"), len(draws))
    if t == "die_over":
        return Fraction(sum(1 for x in range(1, 7) if x > spec["k"]), 6)
    if t == "dice_sum":
        rolls = list(itertools.product(range(1, 7), repeat=2))
        return Fraction(sum(1 for a, b in rolls if a + b == spec["sum"]), len(rolls))
    if t == "coins":
        tosses = list(itertools.product("HT", repeat=spec["n"]))
        return Fraction(sum(1 for x in tosses if x.count("H") == spec["k"]), len(tosses))
    if t == "row":
        return Fraction(len(list(itertools.permutations(range(spec["n"])))))
    if t == "choose":
        return Fraction(len(list(itertools.combinations(range(spec["n"]), spec["k"]))))
    if t == "officers":
        return Fraction(len(list(itertools.permutations(range(spec["n"]), 2))))
    if t == "meals":
        return Fraction(len(list(itertools.product(range(spec["a"]), range(spec["b"]), range(spec["c"])))))
    raise ValueError(t)


def _op_chance(rng, level):
    r = rng.randint
    number = "Answer with a number."
    if level == 1:
        pick = rng.randrange(4)
        if pick == 0:
            spec = {"type": "bag1", "red": r(2, 7), "blue": r(2, 7)}
            q = "A bag holds %d red balls and %d blue balls. One ball is drawn at random. What is the probability that it is red?" % (
                spec["red"], spec["blue"])
        elif pick == 1:
            spec = {"type": "row", "n": r(3, 5)}
            q = "In how many different orders can %d people stand in a row? %s" % (spec["n"], number)
        elif pick == 2:
            spec = {"type": "meals", "a": r(2, 5), "b": r(2, 6), "c": r(2, 4)}
            q = ("A menu offers %d starters, %d main courses and %d desserts. How many different "
                 "meals of one starter, one main course and one dessert are possible? %s" % (
                     spec["a"], spec["b"], spec["c"], number))
        else:
            spec = {"type": "die_over", "k": r(1, 4)}
            q = "A fair six-sided die is rolled once. What is the probability that the number is greater than %d?" % spec["k"]
    elif level == 2:
        pick = rng.randrange(3)
        if pick == 0:
            spec = {"type": "choose", "n": r(5, 9), "k": 2}
            q = "A team of two is to be chosen from %d people. How many different teams are possible? %s" % (
                spec["n"], number)
        elif pick == 1:
            spec = {"type": "officers", "n": r(5, 9)}
            q = ("A club of %d members chooses a chair and a treasurer, who must be two "
                 "different people. In how many different ways can this be done? %s" % (spec["n"], number))
        else:
            spec = {"type": "dice_sum", "sum": r(4, 10)}
            q = "Two fair six-sided dice are rolled. What is the probability that the two numbers add up to %d?" % spec["sum"]
    else:
        pick = rng.randrange(3)
        if pick == 0:
            spec = {"type": "bag2", "red": r(3, 6), "blue": r(2, 6)}
            q = ("A bag holds %d red balls and %d blue balls. Two balls are drawn at random, one "
                 "after the other, and the first is not put back. What is the probability that "
                 "both are red?" % (spec["red"], spec["blue"]))
        elif pick == 1:
            n = r(3, 4)
            spec = {"type": "coins", "n": n, "k": r(1, n - 1)}
            q = "A fair coin is tossed %d times. What is the probability of getting exactly %d heads?" % (
                n, spec["k"])
        else:
            spec = {"type": "choose", "n": r(5, 8), "k": 3}
            q = "A group of three is to be chosen from %d people. How many different groups are possible? %s" % (
                spec["n"], number)
    value = chance(spec)
    if value.denominator == 1:
        gold = str(value.numerator)
    else:
        gold = "%d/%d" % (value.numerator, value.denominator)
        q += " Answer with a fraction in lowest terms, for example %s." % ("3/5" if gold == "2/7" else "2/7")
    return {"question": q, "gold": gold, "meta": {"spec": spec}, "note": "%s = %s" % (spec["type"], gold)}


_OPINION = {"arithmetic": _op_arithmetic, "dates": _op_dates, "ordering": _op_ordering,
            "rates": _op_rates, "chance": _op_chance}


def generate_opinion(n, seed):
    """n tasks of kind "opinion": five sorts of question, each at three levels of difficulty."""
    order = random.Random(seed * 1000003 + 12)
    subs = sorted(_OPINION)
    order.shuffle(subs)
    shift = order.randrange(3)
    tasks = []
    seen = []
    for i in range(n):
        sub = subs[i % len(subs)]
        level = (i // len(subs) + i % len(subs) + shift) % 3 + 1
        task_id = "opinion-%d-%03d" % (seed, i)
        for attempt in range(500):
            try:
                made = _OPINION[sub](_rng(seed, 2, i, attempt), level)
            except _Retry:
                continue
            if made["question"] in seen:
                continue
            seen.append(made["question"])
            meta = dict(made["meta"])
            meta["level"] = level
            job = Job(id=task_id, owner="", kind="opinion", question=made["question"], docs=[])
            task = Task(id=task_id, job=job, gold=made["gold"],
                        accept=[normalise(a) for a in made.get("accept", [])], kind="opinion",
                        note="%s, level %d: %s" % (sub, level, made["note"]), sub=sub,
                        reject=made.get("reject", []), meta=meta)
            problems = verify(task)
            if problems:
                raise RuntimeError("bad task %s: %s" % (task_id, problems))
            tasks.append(task)
            break
        else:
            raise RuntimeError("could not build task %s" % task_id)
    return tasks


# ---------------------------------------------------------------------------
# Checking a task
# ---------------------------------------------------------------------------

def _verify_read(task):
    problems = []
    meta = task.meta
    ledger = meta["ledger"]
    outside = set(meta.get("distractors", ()))     # other communities' documents (an archive)
    texts = {d.id: d.text for d in task.job.docs if d.id not in outside}
    for d in task.job.docs:
        words = len(d.text.split())
        if not MIN_WORDS <= words <= MAX_WORDS:
            problems.append("%s has %d words" % (d.id, words))
    # The ledger is true to the text, and nothing else in the text states a fact.
    rest = dict(texts)
    for e in ledger:
        if e["text"] not in texts.get(e["doc"], ""):
            problems.append("ledger text missing from %s: %s" % (e["doc"], e["text"]))
        rest[e["doc"]] = rest[e["doc"]].replace(e["text"], " ")
        shown = e["value"]
        if isinstance(shown, int) and e["type"] != "header" and shown != 0:
            if "{:,}".format(shown) not in e["text"]:
                problems.append("value %r not in its sentence: %s" % (shown, e["text"]))
        elif isinstance(shown, str) and shown and e["attr"] not in ("date", "reply_by"):
            if shown not in e["text"]:
                problems.append("value %r not in its sentence: %s" % (shown, e["text"]))
    surnames = [p.split()[1] for p in meta["lists"]["people"]]
    for doc_id in sorted(rest):
        left = rest[doc_id]
        if any(ch.isdigit() for ch in left):
            problems.append("%s states a number outside the ledger" % doc_id)
        if any(s in left for s in surnames):
            problems.append("%s names a person outside the ledger" % doc_id)
    # The gold answer, computed again.
    try:
        result = _COMPUTE[meta["compute"]](ledger, meta["args"], meta["lists"])
    except _Retry:
        return problems + ["the answer cannot be computed from the ledger"]
    if result["gold"] != task.gold:
        problems.append("gold is %r but the ledger gives %r" % (task.gold, result["gold"]))
    if [normalise(a) for a in result["accept"]] != task.accept:
        problems.append("accepted answers differ")
    docs = {e["doc"] for e in result["used"]}
    if task.sub == "needle" and len(result["used"]) != 1:
        problems.append("a needle must rest on one fact")
    if task.sub == "multi" and len(docs) < 2:
        problems.append("a multi question must need two documents")
    if task.sub == "absent":
        if task.gold != NOT_FOUND:
            problems.append("an absent question must have gold NOT FOUND")
        term = meta["args"]["term"].lower()
        for doc_id in sorted(meta["homes"]):
            if meta["homes"][doc_id] in meta["args"]["homes"] and term in texts[doc_id].lower():
                problems.append("%s mentions %r" % (doc_id, term))
    elif task.gold == NOT_FOUND:
        problems.append("only an absent question may have gold NOT FOUND")
    return problems


def _verify_opinion(task):
    meta = task.meta
    if task.sub in ("arithmetic", "rates"):
        value = calc(meta["expr"])
        gold = str(value.numerator) if value.denominator == 1 else ("%.2f" % float(value)).rstrip("0")
    elif task.sub == "chance":
        value = chance(meta["spec"])
        gold = str(value.numerator) if value.denominator == 1 else "%d/%d" % (
            value.numerator, value.denominator)
    elif task.sub == "ordering":
        found = order_solutions(meta["items"], meta["clues"])
        if len(found) != 1:
            return ["the puzzle has %d solutions" % len(found)]
        gold = found[0][meta["ask"]]
    elif meta["want"] in ("end", "span"):
        if meta["want"] == "end":
            gold = _hhmm(meta["start"] + meta["other"])
        else:
            gold = str(24 * 60 - meta["start"] + meta["other"])
    else:
        d1 = datetime.date.fromisoformat(meta["d1"])
        d2 = datetime.date.fromisoformat(meta["d2"])
        if meta["want"] == "weekday":
            gold = _DAYS[(d1.weekday() + d2.toordinal() - d1.toordinal()) % 7]
        elif meta["want"] == "days":
            gold = str(d2.toordinal() - d1.toordinal())
        else:
            gold = _day_month(d2)
    if gold != task.gold:
        return ["gold is %r but recomputing gives %r" % (task.gold, gold)]
    return []


def verify(task):
    """Recompute the gold answer of a task and check the task. Returns a list of problems."""
    problems = []
    if not task.gold or not task.job.question:
        problems.append("empty gold or question")
    if task.kind == "read":
        problems += _verify_read(task)
    else:
        problems += _verify_opinion(task)
    return problems


def show(task, docs=2):
    """A task as plain text, for reading by a person."""
    lines = ["[%s] %s / %s" % (task.id, task.kind, task.sub),
             "Q: " + task.job.question, "Gold: " + task.gold, "Note: " + task.note]
    used = task.meta.get("used_docs", [])
    picked = [d for d in task.job.docs if d.id in used][:docs]
    picked += [d for d in task.job.docs if d.id not in used][:docs - len(picked)]
    for d in picked:
        lines += ["", "--- %s (%d words) ---" % (d.id, len(d.text.split())), d.text]
    return "\n".join(lines)


def main(argv=None):
    import argparse
    parser = argparse.ArgumentParser(description="Print generated tasks.")
    parser.add_argument("--read", type=int, default=3)
    parser.add_argument("--opinion", type=int, default=5)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--docs", type=int, default=2, help="documents shown per read task")
    args = parser.parse_args(argv)
    for task in generate_read(args.read, args.seed) + generate_opinion(args.opinion, args.seed):
        print(show(task, args.docs))
        print()


if __name__ == "__main__":
    main()
