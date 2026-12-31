from collections.abc import Callable
from itertools import count, islice
from math import isfinite
from random import Random


def choose[T](rng: Random, make: Callable[[], T], flaw: Callable[[T], float], tries: int) -> T:
    """Makes a number of usable candidates and picks one of the better ones.

    Always taking the best would bring the same figures again and again.
    """
    made = (make() for _ in count())
    rated = ((flaw(candidate), candidate) for candidate in made)
    usable = islice((pair for pair in rated if isfinite(pair[0])), tries)
    best = sorted(usable, key=lambda pair: pair[0])[: max(1, tries // 3)]
    return rng.choice(best)[1]
