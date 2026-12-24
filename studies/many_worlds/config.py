"""Every number set from outside. The same for every world; nothing in here is ever changed by the mind."""
from __future__ import annotations

import dataclasses
from dataclasses import dataclass


@dataclass
class Size:
    # how many live at once
    seats: int = 128            # bodies the present mind wears at the same moment, in each worker
    elders: int = 12            # seats of an earlier self, only in worlds with several players
    window: int = 16            # moments between two steps of the gradient rule
    # one sense
    piece: int = 192            # numbers in a piece of any sight: 8x8 pixels in 3 colours, 16 readings, 24 symbols
    read: int = 96
    col: int = 48               # the recurrent column that reads every piece
    bind: int = 128             # what is where, bound together over all pieces of a body
    sight: int = 192            # a whole sight as one vector
    # the core
    fast: int = 256
    slow: int = 64
    feel: int = 12
    # the law of learning
    pre: int = 32
    post: int = 32
    trace: int = 4              # own state of every plastic connection
    cell: int = 8               # inner width of the one cell all connections share
    # the live field
    slots: int = 256
    word: int = 48
    ears: int = 4
    mouths: int = 2
    hears: int = 6              # places that stand open to an ear, and to a mouth
    tells: int = 2
    # the hand
    code: int = 32              # what a button, a joint or a move has done so far, as a vector
    hand: int = 64
    dial: int = 7               # positions of a joint
    # thought
    thoughts: int = 5           # most inner steps at one moment
    options: int = 6            # first moves thought can try out
    think: float = 0.55         # share of all moments and inner steps after which thought goes on; which ones they are is up to the mind
    # goals and moves
    goal: int = 32
    quiver: int = 8             # moves a body carries among its buttons
    library: int = 256
    stack: int = 6              # room for moves within moves; grows when it is used up
    course: int = 12            # longest course that is swallowed in one piece (made of buttons or of moves, whatever they last)
    # several horizons at once
    gammas: tuple = (0.95, 0.99, 0.998)
    weights: tuple = (0.3, 0.5, 0.2)
    lam: float = 0.95
    # the one gradient rule
    lr: float = 0.006           # largest step of a weight, as a share of what weights of its kind measure at birth
    clip: float = 1.0
    entropy: float = 0.01
    wonder: float = 0.04        # weight of what can still be learned in the fixed steering function
    dreams: int = 96            # dreams at the end of every second window
    dream_long: int = 8
    # worlds
    pieces_most: int = 400      # a body with more pieces, buttons or joints than this finds no seat
    buttons_most: int = 5000
    dials_most: int = 80
    party: int = 6              # bodies that enter a world together
    crowd: int = 20             # most players at one table
    ahead: int = 4              # worlds that are opened before they are needed
    portrait: int = 200         # windows between two pictures of the present self, the opponents of later
    load: float = 150.0         # milliseconds of one core that all worlds of a worker together may take per moment, as `worlds.json` has it
    memory: float = 800.0       # megabytes that they may take, besides what the engines need for themselves
    eyes: int = 2               # threads that look at the worlds
    stay: int = 256             # a visit lasts at least this long
    half: str = "bfloat16"      # matrix products in half precision where the processor has them ("" = never)

    def save(self) -> dict:
        return dataclasses.asdict(self)


PRESETS = {
    "cpu": Size(),
    # the same mind on a graphics card, where it wears more bodies: a life can move between the two
    "gpu": Size(seats=512, elders=64, dreams=384, load=200.0, memory=3500.0, ahead=10, half=""),
    # the same program with everything narrow, for the tests
    "small": Size(seats=24, elders=8, window=6, read=24, col=12, bind=24, sight=24, fast=32, slow=16, pre=8, post=8, slots=16, word=8, ears=2, code=8, hand=16, thoughts=3, options=3, goal=8, quiver=3, library=12, course=5,
                  dreams=8, dream_long=3, party=3, crowd=8, ahead=3, portrait=4, load=60.0, stay=12),
}
