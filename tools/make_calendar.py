#!/usr/bin/env python3
"""Writes data/calendar.json and CALENDAR.md: the 382-day content calendar for
Nature Frontiers SA, 2026-12-19 to 2028-01-04 (owner, 2026-12-18).

The calendar sets THEMES, not finished posts. The daily autopilot fills each day from
it with real, frame-checked clips from data/clips.json (AUTOPILOT.md): when no verified
clip fits a theme, it swaps in another theme from the same month and region and says
so. The weekly review may rewrite themes more than 16 days ahead to follow results and
trends. Seasons are well-established wildlife biology; no statistics are claimed here.
"""
import datetime as dt
import itertools
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
START, DAYS = dt.date(2026, 12, 19), 382
LOCKED_BEFORE = dt.date(2026, 12, 22)   # days already planned or built: calendar is reference only

# Monthly theme pools. R1 North America, R2 Australia or UK/Europe, R3 Africa.
# Each entry: "animal | angle | series" (series is a hint; Built to Survive if no contest clip).
M = {
 1: {"R1": ["bison | standing firm in deep snow | Standoff", "moose | shedding antlers in winter | Built to Survive",
            "bighorn sheep | late-rut head clashes | Wild Rivals", "wolf | pack rank in winter | Standoff",
            "red fox | hunting by sound under snow | Built to Survive", "bald eagle | winter gatherings and food fights | Wild Rivals",
            "snowshoe hare | white winter coat | Built to Survive", "mountain goat | holding cliff ledges | Standoff"],
     "R2": ["kangaroo | summer sparring | Wild Rivals", "koala | surviving summer heat | Built to Survive",
            "red deer | stags after the rut | Built to Survive", "kookaburra | territorial calls | Standoff",
            "grey seal | pups on winter beaches | Built to Survive", "emu | fathers guarding chicks | Standoff",
            "hedgehog | deep in hibernation | Built to Survive", "swan | defending water space | Standoff"],
     "R3": ["honey badger | fearless foraging | Honey Badger Files", "banded mongoose | troop defence | Mongoose Files",
            "impala | summer lambs and alarm snorts | Built to Survive", "hippo | wet-season grazing and gapes | Standoff",
            "zebra | stallions guarding foals | Wild Rivals", "elephant | mud wallows and rank | Standoff",
            "springbok | pronking on green plains | Built to Survive", "lion | roaring to hold territory | Standoff",
            "wildebeest | calving season on the Serengeti plains | Built to Survive", "warthog | backing into burrows | Built to Survive"]},
 2: {"R1": ["bald eagle | courtship and nest building | Built to Survive", "coyote | winter mating season calls | Standoff",
            "great horned owl | nesting in winter | Built to Survive", "bison | herd defence in snow | Standoff",
            "beaver | life under the ice | Built to Survive", "wolf | breeding-season rivalries | Wild Rivals",
            "river otter | play fights on ice | Wild Rivals", "raccoon | winter dens | Built to Survive"],
     "R2": ["kangaroo | boomers testing rank | Wild Rivals", "wombat | burrow defence | Built to Survive",
            "brown hare | boxing season begins | Wild Rivals", "fallow deer | winter herds | Built to Survive",
            "frill-necked lizard | threat display | Standoff", "red squirrel | caching food | Built to Survive",
            "goanna | standoffs over food | Standoff", "tawny owl | territorial calls | Standoff"],
     "R3": ["hippo | why hippos yawn | Standoff", "honey badger | raiding beehives | Honey Badger Files",
            "dwarf mongoose | sentries on watch | Mongoose Files", "giraffe | necking contests | Wild Rivals",
            "pangolin | armour against lions | Built to Survive", "buffalo | herd mobbing predators | Standoff",
            "wildebeest | calves running within minutes | Built to Survive", "cheetah | speed versus stamina | Built to Survive",
            "rhino | mock charges | Standoff", "baboon | troop rank displays | Standoff"]},
 3: {"R1": ["black bear | leaving the winter den | Built to Survive", "sandhill crane | dancing displays | Standoff",
            "bighorn sheep | spring lambs on cliffs | Built to Survive", "elk | bulls dropping antlers | Built to Survive",
            "prairie dog | alarm calls | Built to Survive", "Canada goose | defending nest sites | Standoff",
            "red fox | spring cubs | Built to Survive", "sage grouse | lek displays | Standoff"],
     "R2": ["brown hare | March boxing | Wild Rivals", "red deer | stags casting antlers | Built to Survive",
            "kangaroo | sparring young males | Wild Rivals", "mute swan | spring territory fights | Wild Rivals",
            "badger | spring cubs below ground | Built to Survive", "frog | spring breeding chorus | Built to Survive",
            "echidna | spines as armour | Built to Survive", "great crested grebe | courtship dance | Standoff"],
     "R3": ["impala | the coming rut | Wild Rivals", "honey badger | versus snakes | Honey Badger Files",
            "banded mongoose | mobbing a snake | Mongoose Files", "elephant | ear-spreading warnings | Standoff",
            "zebra | stripes and survival | Built to Survive", "lion | why males fight | Wild Rivals",
            "crocodile | waiting at the river | Built to Survive", "kudu | spiral horns locked | Wild Rivals",
            "meerkat | sentry duty | Built to Survive", "vulture | carcass hierarchy (no carcass shown) | Standoff"]},
 4: {"R1": ["grizzly bear | spring hunger | Built to Survive", "mountain goat | kids on cliffs | Built to Survive",
            "wild turkey | strutting toms | Standoff", "bison | spring calves | Built to Survive",
            "osprey | returning to nests | Built to Survive", "moose | calving season | Standoff",
            "rattlesnake | emerging in spring | Built to Survive", "bobcat | stalk and ambush | Built to Survive"],
     "R2": ["red deer | velvet antlers growing | Built to Survive", "kangaroo | autumn rank contests | Wild Rivals",
            "puffin | returning to cliffs | Built to Survive", "black grouse | lek battles | Wild Rivals",
            "koala | autumn calls | Standoff", "wild boar | piglets and protective sows | Standoff",
            "kookaburra | family territories | Standoff", "fox | spring cubs | Built to Survive"],
     "R3": ["impala | rut: rams roaring and chasing | Wild Rivals", "springbok | rams locking horns | Wild Rivals",
            "honey badger | digging for prey | Honey Badger Files", "slender mongoose | lone hunter | Mongoose Files",
            "hippo | territorial bulls | Standoff", "elephant | musth bulls | Standoff",
            "leopard | tree larder | Built to Survive", "wild dog | pack teamwork | Built to Survive",
            "ostrich | males displaying | Standoff", "giraffe | browsing thorns | Built to Survive"]},
 5: {"R1": ["black bear | cubs climbing to safety | Built to Survive", "elk | spring calves hidden in grass | Built to Survive",
            "bald eagle | eaglets in the nest | Built to Survive", "beaver | dam builders | Built to Survive",
            "red-winged blackbird | chasing hawks | Standoff", "pronghorn | fastest runner in America | Built to Survive",
            "bighorn sheep | ewes and lambs | Built to Survive", "Canada goose | goslings under guard | Standoff"],
     "R2": ["red deer | hinds with calves | Built to Survive", "badger | night foraging | Built to Survive",
            "kangaroo | joeys in the pouch | Built to Survive", "swan | cygnets and fierce parents | Standoff",
            "hedgehog | spring foraging | Built to Survive", "magpie | clever family groups | Built to Survive",
            "dolphin | play and bow-riding | Built to Survive", "otter | river hunters | Built to Survive"],
     "R3": ["impala | after the rut | Built to Survive", "honey badger | the fearless reputation | Honey Badger Files",
            "banded mongoose | group raids | Mongoose Files", "buffalo | bachelor bulls | Wild Rivals",
            "hyena | clan rank | Standoff", "zebra | dry-season gathering | Built to Survive",
            "lion | coalition brothers | Standoff", "rhino | dawn waterhole | Standoff",
            "cobra | hood display | Standoff", "warthog | tusks and sparring | Wild Rivals"]},
 6: {"R1": ["grizzly bear | spring fights over mates | Wild Rivals", "bison | rut begins | Standoff",
            "moose | calves and protective cows | Standoff", "pronghorn | fawns hiding | Built to Survive",
            "sea otter | tool users | Built to Survive", "mountain goat | summer heights | Built to Survive",
            "loon | defending the lake | Standoff", "coyote | pups at the den | Built to Survive"],
     "R2": ["puffin | burrow squabbles | Wild Rivals", "roe deer | summer rut starts | Wild Rivals",
            "kangaroo | winter mornings | Built to Survive", "humpback whale | east-coast migration | Built to Survive",
            "gannet | colony space fights | Wild Rivals", "fox | cubs play-fighting | Wild Rivals",
            "koala | winter warmth | Built to Survive", "stag beetle | jaw wrestling | Wild Rivals"],
     "R3": ["elephant | dry-season waterholes | Standoff", "honey badger | winter digging | Honey Badger Files",
            "dwarf mongoose | hornbill partners | Mongoose Files", "hippo | crowded pools | Standoff",
            "giraffe | bulls necking | Wild Rivals", "sardine run | dolphins and gannets | Built to Survive",
            "humpback whale | migration past South Africa | Built to Survive", "lion | dry-season hunts (no kill shown) | Built to Survive",
            "wild dog | denning season | Built to Survive", "sable antelope | horn clashes | Wild Rivals"]},
 7: {"R1": ["bison | the rut: bulls bellowing | Standoff", "brown bear | salmon run positions | Wild Rivals",
            "elk | velvet antlers | Built to Survive", "prairie dog | town defences | Built to Survive",
            "bighorn sheep | summer bachelor groups | Built to Survive", "black bear | summer berries | Built to Survive",
            "bald eagle | fishing rivals | Wild Rivals", "rattlesnake | heat-seeking | Built to Survive"],
     "R2": ["roe deer | rut chases | Wild Rivals", "grey seal | summer haul-outs | Standoff",
            "kangaroo | winter sparring | Wild Rivals", "red kite | aerial fights | Wild Rivals",
            "wild boar | summer wallows | Built to Survive", "dolphin | coastal hunts | Built to Survive",
            "echidna | winter love trains | Built to Survive", "adder | male combat dance | Wild Rivals"],
     "R3": ["wildebeest | Mara River crossings | Built to Survive", "zebra | migration and crocodiles (no kill) | Built to Survive",
            "honey badger | night patrols | Honey Badger Files", "banded mongoose | warrior troops | Mongoose Files",
            "elephant | bulls testing strength | Wild Rivals", "hippo | dry-season tempers | Standoff",
            "lion | pride versus nomads | Standoff", "buffalo | dust and defence | Standoff",
            "cheetah | open-plain sprints | Built to Survive", "leopard | night ambusher | Built to Survive"]},
 8: {"R1": ["bison | rut peak | Wild Rivals", "brown bear | fishing hierarchy | Standoff",
            "elk | antlers harden | Built to Survive", "mountain goat | billy standoffs | Standoff",
            "pronghorn | bucks holding territory | Standoff", "osprey | young learning to fish | Built to Survive",
            "beaver | building before winter | Built to Survive", "monarch butterfly | the long migration begins | Built to Survive"],
     "R2": ["red deer | stags clean velvet | Built to Survive", "kangaroo | late-winter boxing | Wild Rivals",
            "heather moorland grouse | territory calls | Standoff", "grey heron | fishing duels | Wild Rivals",
            "koala | spring breeding bellows | Standoff", "seal | grey seal pups soon | Built to Survive",
            "fox | young dispersing | Built to Survive", "wombat | night grazers | Built to Survive"],
     "R3": ["lion | why lions roar | Standoff", "elephant | ear-flap warnings | Standoff",
            "wildebeest | river crossings | Built to Survive", "honey badger | versus hyenas (real footage only) | Honey Badger Files",
            "dwarf mongoose | life in a termite mound | Mongoose Files", "hippo | low rivers, short tempers | Standoff",
            "giraffe | drinking danger | Built to Survive", "impala | herd alarm | Built to Survive",
            "crocodile | crossing ambush (no kill) | Built to Survive", "vulture | wings over the plains | Built to Survive"]},
 9: {"R1": ["elk | the bugle and the rut | Standoff", "moose | rut: bulls clash | Wild Rivals",
            "grizzly bear | fattening up | Built to Survive", "bighorn sheep | pre-rut tests | Wild Rivals",
            "white-tailed deer | bucks spar | Wild Rivals", "monarch butterfly | migration south | Built to Survive",
            "black bear | autumn feasting | Built to Survive", "Canada goose | migration V | Built to Survive"],
     "R2": ["red deer | the rut: roaring stags | Standoff", "fallow deer | groaning bucks | Standoff",
            "kangaroo | spring joeys | Built to Survive", "magpie | spring swooping | Standoff",
            "grey seal | autumn pupping | Built to Survive", "koala | spring fights | Wild Rivals",
            "red squirrel | autumn caching | Built to Survive", "salmon | leaping rivers | Built to Survive"],
     "R3": ["rhino | horns and hearts | Standoff", "honey badger | dry-season survival | Honey Badger Files",
            "banded mongoose | snake confrontations | Mongoose Files", "elephant | waterhole queues | Standoff",
            "hippo | night grazing | Built to Survive", "wild dog | high-speed teamwork | Built to Survive",
            "lion | males and territory | Wild Rivals", "zebra | rearing stallions | Wild Rivals",
            "gorilla | chest-beats | Standoff", "vulture | nature's cleaners | Built to Survive"]},
 10: {"R1": ["elk | rut peak | Wild Rivals", "moose | bull standoffs | Standoff",
             "white-tailed deer | the rut | Wild Rivals", "black bear | preparing to den | Built to Survive",
             "bison | herds in autumn | Built to Survive", "red fox | autumn hunting | Built to Survive",
             "beaver | winter food piles | Built to Survive", "bald eagle | salmon gatherings | Wild Rivals"],
      "R2": ["red deer | rut peak | Wild Rivals", "fallow deer | rut clashes | Wild Rivals",
             "grey seal | pups on the beach | Built to Survive", "kangaroo | spring rank fights | Wild Rivals",
             "hedgehog | fattening for winter | Built to Survive", "starling | murmurations | Built to Survive",
             "emu | fathers on the move | Built to Survive", "badger | autumn feeding | Built to Survive"],
      "R3": ["impala | first rains | Built to Survive", "honey badger | the end of the dry season | Honey Badger Files",
             "dwarf mongoose | family sentries | Mongoose Files", "hippo | crowded last pools | Standoff",
             "elephant | dust baths | Built to Survive", "buffalo | bulls clash | Wild Rivals",
             "lion | heat and stillness | Built to Survive", "wildebeest | heading south | Built to Survive",
             "cobra | spitting defence | Standoff", "springbok | dry-season grit | Built to Survive"]},
 11: {"R1": ["bighorn sheep | the rut: horn clashes | Wild Rivals", "mountain goat | rut on the cliffs | Wild Rivals",
             "white-tailed deer | late rut | Wild Rivals", "bison | first snows | Built to Survive",
             "black bear | into the den | Built to Survive", "snowy owl | arriving south | Built to Survive",
             "wolf | early-winter packs | Standoff", "sea otter | cold-water survival | Built to Survive"],
      "R2": ["grey seal | bulls guard beaches | Standoff", "red deer | after the rut | Built to Survive",
             "kangaroo | early summer | Built to Survive", "hedgehog | hibernation begins | Built to Survive",
             "platypus | strange survivor | Built to Survive", "koala | summer joeys | Built to Survive",
             "otter | winter rivers | Built to Survive", "frill-necked lizard | summer displays | Standoff"],
      "R3": ["impala | lambing season | Built to Survive", "honey badger | wet-season hunting | Honey Badger Files",
             "banded mongoose | pups and babysitters | Mongoose Files", "elephant | green-season calves | Built to Survive",
             "hippo | rains bring relief | Built to Survive", "zebra | foals and stallions | Standoff",
             "lion | cubs in the pride | Built to Survive", "wild dog | pups on the move | Built to Survive",
             "giraffe | calves and tall mothers | Built to Survive", "warthog | piglets | Built to Survive"]},
 12: {"R1": ["bighorn sheep | rut clashes | Wild Rivals", "mountain goat | winter rut | Wild Rivals",
             "bison | winter herds | Standoff", "moose | winter browsing | Built to Survive",
             "wolf | winter packs | Standoff", "red fox | snow pounce | Built to Survive",
             "snowshoe hare | white disguise | Built to Survive", "bald eagle | winter fishing | Wild Rivals"],
      "R2": ["red deer | winter herds | Built to Survive", "kangaroo | summer heat | Built to Survive",
             "robin | winter territory fights | Wild Rivals", "grey seal | winter pups | Built to Survive",
             "koala | summer survival | Built to Survive", "kookaburra | summer chorus | Standoff",
             "swan | winter flocks | Standoff", "emu | summer wandering | Built to Survive"],
      "R3": ["cheetah | built for speed | Built to Survive", "impala | lambs and alarm | Built to Survive",
             "honey badger | summer foraging | Honey Badger Files", "banded mongoose | summer troops | Mongoose Files",
             "hippo | wet-season gapes | Standoff", "elephant | rain and mud | Built to Survive",
             "zebra | stallion rivals | Wild Rivals", "lion | roars at dusk | Standoff",
             "wildebeest | gathering for calving | Built to Survive", "kudu | bulls in the rain | Wild Rivals"]},
}

# Face-off cards (I1): animals that truly meet in the wild. (left, right, headline idea)
FACEOFF = {
 "africa": [("Honey badger", "Lion", "Who really backs down?"), ("Hippo", "Crocodile", "Who rules the river?"),
            ("Banded mongoose", "Cobra", "How does a mongoose survive a cobra?"), ("Elephant", "Lion", "Who gives way at the waterhole?"),
            ("Buffalo", "Lion", "Why do lions fear buffalo?"), ("Wild dog", "Hyena", "Who wins the standoff?"),
            ("Leopard", "Baboon", "Who controls the trees?"), ("Giraffe", "Lion", "How does a giraffe defend itself?"),
            ("Rhino", "Elephant", "Who gives way?"), ("Cheetah", "Hyena", "Why do cheetahs give up meals?"),
            ("Honey badger", "Cobra", "How does a honey badger handle venom?"), ("Zebra", "Lion", "How do zebras fight back?"),
            ("Ostrich", "Cheetah", "Can an ostrich outlast a cheetah?"), ("Warthog", "Leopard", "How does a warthog escape?"),
            ("Meerkat", "Eagle", "How do sentries stop eagles?")],
 "north": [("Grizzly bear", "Wolf", "Who wins at a carcass?"), ("Bison", "Wolf", "How does a bison stand its ground?"),
           ("Moose", "Wolf", "Why do wolves avoid a healthy moose?"), ("Bald eagle", "Osprey", "Who steals whose fish?"),
           ("Bighorn ram", "Bighorn ram", "Whose horns win the clash?"), ("Elk", "Elk", "How do bulls decide without fighting?"),
           ("Coyote", "Badger", "Rivals or hunting partners?"), ("Red fox", "Snowshoe hare", "Who wins in the snow?")],
 "south_eu": [("Red deer stag", "Red deer stag", "Roar or fight?"), ("Kangaroo", "Kangaroo", "Why do kangaroos box?"),
              ("Swan", "Fox", "Who wins at the nest?"), ("Grey heron", "Otter", "Rivals on the river?"),
              ("Kookaburra", "Snake", "How does a kookaburra take on a snake?"), ("Badger", "Fox", "Who gets the den?"),
              ("Wombat", "Dingo", "How does a wombat use its rear end as armour?"), ("Magpie", "Hawk", "Why do small birds mob hawks?")],
}

# Awareness and seasonal days (fixed dates in this window). Owner reach: themes only.
SPECIAL = {
 "2027-02-15": "World Hippo Day", "2027-02-20": "World Pangolin Day", "2027-03-03": "World Wildlife Day",
 "2027-04-25": "World Penguin Day", "2027-05-03": "International Leopard Day", "2027-05-22": "International Day for Biological Diversity",
 "2027-06-08": "World Oceans Day", "2027-06-21": "World Giraffe Day", "2027-07-16": "World Snake Day",
 "2027-08-10": "World Lion Day", "2027-08-12": "World Elephant Day", "2027-09-04": "International Vulture Awareness Day",
 "2027-09-22": "World Rhino Day", "2027-09-24": "World Gorilla Day", "2027-10-04": "World Animal Day",
 "2027-12-04": "International Cheetah Day",
}

# The Reel that follows an awareness day (slot, animal, angle, series).
SPECIAL_THEME = {
 "2027-02-15": ("R3", "hippo", "World Hippo Day: why hippos yawn", "Standoff"),
 "2027-02-20": ("R3", "pangolin", "World Pangolin Day: armour against lions", "Built to Survive"),
 "2027-03-03": ("R3", "honey badger", "World Wildlife Day: the fearless survivor", "Honey Badger Files"),
 "2027-04-25": ("R3", "African penguin", "World Penguin Day: Cape coast survivors", "Built to Survive"),
 "2027-05-03": ("R3", "leopard", "International Leopard Day: the ambush specialist", "Built to Survive"),
 "2027-06-21": ("R3", "giraffe", "World Giraffe Day: necking contests", "Wild Rivals"),
 "2027-07-16": ("R3", "cobra", "World Snake Day: the hood warning", "Standoff"),
 "2027-08-10": ("R3", "lion", "World Lion Day: why lions roar", "Standoff"),
 "2027-08-12": ("R3", "elephant", "World Elephant Day: ear-flap warnings", "Standoff"),
 "2027-09-04": ("R3", "vulture", "Vulture Awareness Day: nature's cleaners", "Built to Survive"),
 "2027-09-22": ("R3", "rhino", "World Rhino Day: mock charges", "Standoff"),
 "2027-09-24": ("R3", "gorilla", "World Gorilla Day: the chest-beat", "Standoff"),
 "2027-10-04": ("R3", "banded mongoose", "World Animal Day: the mongoose gang", "Mongoose Files"),
 "2027-12-04": ("R3", "cheetah", "International Cheetah Day: built for speed", "Built to Survive"),
}

# Weekly 3-minute episodes, Sundays 21:50 (replacing that day's R3). Real footage only.
EPISODES = {   # Sunday date -> (title, angle). Seasons and awareness days matched to the date.
 "2026-12-27": ("Honey Badger: The Animal That Backs Down From Nothing", "how a small animal earns its fearless reputation: loose thick skin, claws, digging, and its real limits"),
 "2027-01-03": ("Bighorn Rams: Built to Collide", "the winter rut, how horns and skulls take the shock, and how most contests end"),
 "2027-01-10": ("Wildebeest Calving: The Race to Stand", "calves on their feet within minutes; safety in numbers on the southern Serengeti plains"),
 "2027-01-17": ("Mongoose vs Snake: Speed Against Venom", "dodging, group mobbing, and what science says about mongoose venom resistance (hedged)"),
 "2027-01-24": ("Kangaroo Boxing: Rank Without a Referee", "how males spar and why it rarely ends in serious injury"),
 "2027-01-31": ("Elephant Warnings: Reading the Ear Flap", "ear-spreading, mock charges and how elephants avoid real fights"),
 "2027-02-07": ("Wolves in Winter: Rank in the Pack", "body language, standoffs and cooperation in deep snow"),
 "2027-02-14": ("World Hippo Day: A Hippo's Day and Night", "river by day, grass by night, and why the gape is a warning"),
 "2027-02-21": ("Pangolin: Armour Against Lions", "World Pangolin Day: scales, rolling up, and why the species needs protecting (no trade imagery)"),
 "2027-02-28": ("World Wildlife Day: Five Survivors of the Savanna", "honey badger, mongoose, zebra, impala, elephant: one survival trick each"),
 "2027-03-07": ("Brown Hares: The March Boxing Mystery", "why the boxers are usually females fending off males"),
 "2027-03-14": ("Honey Badger Files: The Beehive Raid", "stings, thick skin and persistence; the honeyguide story told carefully (hedged)"),
 "2027-03-21": ("Black Bears Wake Up", "leaving the den hungry; cubs climbing to safety"),
 "2027-03-28": ("Buffalo: Why Lions Think Twice", "herd defence, mobbing, and bachelor bulls"),
 "2027-04-04": ("Impala Rut: Three Weeks of Noise", "roaring, chasing, herding, and why rams lose condition"),
 "2027-04-11": ("Springbok: Horns Locked on the Plains", "territorial rams, pronking and open-plain life"),
 "2027-04-18": ("Grizzly Spring: Hunger After Winter", "first foods, rivals at food, mothers with cubs"),
 "2027-04-25": ("World Penguin Day: Survivors of the Cape Coast", "African penguins: colonies, swimming, and why they need protecting"),
 "2027-05-02": ("International Leopard Day: The Ambush Specialist", "spots, tree larders and solitary territories (no kill shown)"),
 "2027-05-09": ("Zebra Stallions: Rearing and Biting", "how stallions guard foals and herds"),
 "2027-05-16": ("Swans: The Fiercest Parents on the River", "cygnets, territory chases and wing displays"),
 "2027-05-23": ("Wild Dogs: The Team That Never Quits", "pack teamwork, denning season, and why they are endangered"),
 "2027-05-30": ("Honey Badger Files: Diggers and Snake Hunters", "how they find food underground and handle snakes (hedged, non-graphic)"),
 "2027-06-06": ("World Oceans Day: The Sardine Run", "gannets, dolphins and sharks following the shoals along South Africa's coast"),
 "2027-06-13": ("Hippos in the Dry Season", "crowded pools, short tempers and territory when water shrinks"),
 "2027-06-20": ("World Giraffe Day: Necking, the Slow-Motion Duel", "how bulls swing their necks and settle rank"),
 "2027-06-27": ("Elephants at the Waterhole: Queue Rules", "who drinks first, and how families and bulls share water"),
 "2027-07-04": ("Bison Rut: Bellows on the Prairie", "wallowing, bellowing and the standoffs before contact"),
 "2027-07-11": ("World Snake Day: Cobras and Their Hoods", "the hood as a warning, spitting defence; respect not fear"),
 "2027-07-18": ("The Great Migration: Crossing the River", "why wildebeest cross, the timing, crocodiles waiting (no kill shown)"),
 "2027-07-25": ("Brown Bears and the Salmon Run", "who gets the best fishing spot and why"),
 "2027-08-01": ("Honey Badger vs the Dry Season", "digging, raiding and surviving with little water"),
 "2027-08-08": ("Why Lions Roar", "territory, pride bonds, coalitions; the roar as a contest without contact"),
 "2027-08-15": ("Family Rules", "matriarchs, calves, and how herds handle danger"),
 "2027-08-22": ("Dwarf Mongoose: Life in a Termite Mound", "sentries, hornbill partners and family life"),
 "2027-08-29": ("Kudu: The Spiral-Horned Rivals", "bull contests and the danger of locked horns"),
 "2027-09-05": ("Vultures: Nature's Clean-Up Crew", "International Vulture Awareness Day: soaring, pecking order, why they matter (no carcass shown)"),
 "2027-09-12": ("Elk Bugle: The Sound of the Rut", "bulls bugling, harems and antler contests"),
 "2027-09-19": ("Horn and Charge", "mock charges, sparring, conservation success (no poaching imagery)"),
 "2027-09-26": ("The Chest-Beat", "what silverbacks signal and how groups avoid fights"),
 "2027-10-03": ("World Animal Day: The Mongoose Gang", "banded mongoose troops: babysitters, warriors and group defence"),
 "2027-10-10": ("Red Deer Rut: Roar, Walk, Clash", "the stepwise contest studied on the Isle of Rum, without overstating"),
 "2027-10-17": ("Moose Rut: Giants Collide", "bull moose antler contests and cow calls"),
 "2027-10-24": ("Fallow Deer: The Groaning Bucks", "the lek, the groan and the clash"),
 "2027-10-31": ("Hippos Before the Rain", "the last pools and the first storms"),
 "2027-11-07": ("Grey Seal Pups: Survival on the Beach", "bulls guarding beaches, pups growing fast"),
 "2027-11-14": ("Impala Lambing: Born Into Danger", "why lambs arrive together and how herds protect them"),
 "2027-11-21": ("Bighorn Rut Returns: The Sound of Horns", "the clash season, a year on"),
 "2027-11-28": ("Mountain Goats: Fights on the Edge", "the rut on cliffs: sharp horns and careful contests"),
 "2027-12-05": ("Speed and Its Price", "sprinting, overheating and losing meals to hyenas"),
 "2027-12-12": ("Hedgehog Hibernation: The Long Sleep", "how a hedgehog's body slows for winter"),
 "2027-12-19": ("Honey Badger: Our Year With the Fearless One", "the year's best honey badger behaviour, told fresh with new footage"),
 "2027-12-26": ("Wild Rivals and Standoffs of the Year", "the year's best contests, retold with new footage and a new story"),
 "2028-01-02": ("Survivors: What a Year of Wildlife Taught Us", "five survival tricks from five continents"),
}


def region_for(code):
    return {"R1": "north", "R2": "south_eu", "R3": "africa"}[code]


def main():
    days, cycles = [], {}
    sundays = []
    last_animals = []
    fo_cycle = {k: itertools.cycle(v) for k, v in FACEOFF.items()}
    fo_order = itertools.cycle(["africa", "africa", "north", "africa", "south_eu", "africa", "north"])
    for n in range(DAYS):
        d = START + dt.timedelta(days=n)
        ds = d.isoformat()
        month = M[d.month]
        entry = {"date": ds}
        for code in ("R1", "R2", "R3"):
            key = (d.month, code)
            pool = month[code]
            cycles.setdefault(key, 0)
            # pick the next theme whose animal was not used in the last 3 days
            for k in range(len(pool)):
                cand = pool[(cycles[key] + k) % len(pool)]
                animal = cand.split("|")[0].strip()
                if animal not in last_animals[-12:]:
                    cycles[key] += k + 1
                    break
            animal, angle, series = [x.strip() for x in cand.split("|")]
            entry[code] = {"animal": animal, "angle": angle, "series": series}
            last_animals.append(animal)
        a, b, head = next(fo_cycle[next(fo_order)])
        entry["I1"] = {"left": a, "right": b, "headline_idea": head}
        entry["I2"] = {"topic": f"one surprising fact about {entry['R2']['animal']} or {entry['R1']['animal']}, matched to this month's season"}
        if ds in SPECIAL:
            entry["special"] = SPECIAL[ds]
            if ds in SPECIAL_THEME:                       # the day's main Reel follows the awareness day
                code, animal, angle, series = SPECIAL_THEME[ds]
                entry[code] = {"animal": animal, "angle": angle, "series": series}
        if d.weekday() == 6:
            sundays.append(ds)
        if d < LOCKED_BEFORE:
            entry["note"] = "already planned or built; calendar is reference only"
        days.append(entry)
    # weekly episodes from the first open Sunday
    open_sundays = [s for s in sundays if dt.date.fromisoformat(s) >= LOCKED_BEFORE]
    by_date = {e["date"]: e for e in days}
    assert open_sundays == sorted(EPISODES), "episode dates must match the Sundays"
    for i, s in enumerate(open_sundays):
        title, angle = EPISODES[s]
        by_date[s]["R3"] = {"episode": i + 1, "title": f"Frontier Sunday #{i + 1}: {title}", "angle": angle,
                            "length_seconds": 180, "series": "Frontier Sunday"}
    out = {"_about": "382-day content calendar (owner, 2026-12-18). Themes, not finished posts: see AUTOPILOT.md 'Calendar'. "
                     "R1 North America, R2 Australia or UK/Europe, R3 Africa; I1 face-off card; I2 fact image. "
                     "Sunday R3 is the weekly 3-minute 'Frontier Sunday' episode from 2026-12-27.",
           "start": START.isoformat(), "end": (START + dt.timedelta(days=DAYS - 1)).isoformat(), "days": days}
    (ROOT / "data" / "calendar.json").write_text(json.dumps(out, indent=1))

    # readable version, one section per month
    lines = ["# 382-day content calendar", "",
             f"{out['start']} to {out['end']}. Themes the autopilot follows; real, checked clips decide the final post.",
             "Every Sunday at 21:50 the Reel slot carries a strict 3-minute **Frontier Sunday** episode (from 27 Dec 2026).",
             "Data version: `data/calendar.json`. Generated by `tools/make_calendar.py`.", ""]
    cur = None
    for e in days:
        m = e["date"][:7]
        if m != cur:
            cur = m
            lines += ["", f"## {dt.date.fromisoformat(e['date']).strftime('%B %Y')}", "",
                      "| Date | R1 02:30 North America | I1 07:20 face-off | R2 12:10 Australia/UK/EU | I2 17:00 | R3 21:50 Africa / Sunday episode |",
                      "|---|---|---|---|---|---|"]
        dd = dt.date.fromisoformat(e["date"]).strftime("%a %d")
        r3 = e["R3"]
        r3s = f"**{r3['title']}** (3:00)" if "episode" in r3 else f"{r3['animal']}: {r3['angle']}"
        sp = f" *{e['special']}*" if "special" in e else ""
        lines.append(f"| {dd}{sp} | {e['R1']['animal']}: {e['R1']['angle']} | {e['I1']['left']} vs {e['I1']['right']} | "
                     f"{e['R2']['animal']}: {e['R2']['angle']} | fact | {r3s} |")
    (ROOT / "CALENDAR.md").write_text("\n".join(lines) + "\n")
    print(len(days), "days;", len(open_sundays), "episodes;", out["start"], "to", out["end"])


if __name__ == "__main__":
    main()
