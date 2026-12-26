"""States of the automatic G-Code computation, shown in the launch block (controllers/auto_compute.py). Each one,
except NONE and QUESTION, has its text (i18n "launch.auto.<state>").
"""

NONE = ""                         # nothing to say: G-Code up to date, or not coming from the drawing
COMPUTING = "computing"           # computation in progress, which can be cancelled
CANCELLED = "cancelled"           # cancelled: restarts at the next change
BURNING = "burning"               # an engraving is in progress: the computation waits for its end
QUESTION = "question"             # a question awaits the user: asked in the block as a problem
EMPTY = "empty"                   # the drawing is empty
