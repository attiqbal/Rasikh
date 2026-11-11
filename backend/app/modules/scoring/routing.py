"""Module 2 routing (pure). Examutor's own labelled policy; the real SAT cut is not public.

`routing-v1-fraction`: a student whose Module 1 raw score reaches the form's stored cut gets the
harder Module 2, otherwise the easier one. The cut is stored with the form and the inputs are
stored on the attempt, so a result can always be explained (invariant 3). A median-based cut
(`routing-v2-median`, see `estimate.routing_cut`) replaces the fraction once items are calibrated.
"""

import math

ROUTING_POLICY_VERSION = "routing-v1-fraction"
CUT_FRACTION = 0.60  # of scored Module 1 questions. Approved by Atif 2026-11-11 as the launch
# value; recalibrate (routing-v2-median) after about 200 real mocks.


def cut_for(scored_in_module1: int, fraction: float = CUT_FRACTION) -> int:
    return math.ceil(scored_in_module1 * fraction)


def route(raw_correct: int, cut_raw: int) -> str:
    """'harder' or 'easier'."""
    return "harder" if raw_correct >= cut_raw else "easier"
