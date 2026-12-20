"""Contraste aritmético de los modelos sintéticos del artículo IV, sección 4."""
from itertools import product
import json

KINDS = ("signature", "hierarchical", "extra_hierarchical", "inter_subject")
FACTS = ("concrete", "express", "reasoned", "noticed", "pact", "directive", "information", "requirement")
ERAS = ("before", "gap", "after", "unknown")
STAGES = ("direct", "pending", "withdrawn", "decided", "time_expired", "exhausted")
READINGS = ("literal", "optional", "unresolved")
THREE = (True, False, None)


def _full_routes(kind, bits):
    if kind == "signature":
        return (True, None, None, None)
    special = kind in KINDS[2:]
    take_up = all(bits[:4]) and (not special or bits[4])
    substitute = special and any(bits[5:8])
    return (None, False, take_up, substitute)


def _mask_oracle(kind, bits):
    if kind == "signature":
        return (True, None, None, None)
    mask = sum((1 << i) for i, value in enumerate(bits) if value)
    special = kind in KINDS[2:]
    required = 31 if special else 15
    return (None, False, (mask & required) == required,
            special and (mask & 224) != 0)


def _completion_value(kind, vector, evaluator):
    holes = [i for i, value in enumerate(vector) if value is None]
    outcomes = set()
    for fills in product((False, True), repeat=len(holes)):
        complete = list(vector)
        for index, value in zip(holes, fills):
            complete[index] = value
        outcomes.add(evaluator(kind, tuple(complete)))
    return tuple(next(iter(values)) if len(values) == 1 else None
                 for values in zip(*outcomes))


def delegacion():
    profiles = competence = avocation = substitution = both = union = 0
    complete_predicates = complete_mismatches = 0
    no_trigger_profiles = no_trigger_differences = 0
    no_notice_profiles = no_notice_avocation = no_notice_substitution = 0
    partial_profiles = partial_mismatches = 0
    for kind in KINDS:
        for bits in product((False, True), repeat=8):
            profiles += 1
            actual = _full_routes(kind, bits)
            # Independent mask-style arithmetic oracle.
            if kind == "signature":
                expected = (True, None, None, None)
            else:
                expected = _mask_oracle(kind, bits)
                competence += 1
                a, s = actual[2], actual[3]
                avocation += a
                substitution += s
                both += a and s
                union += a or s
                if not any(bits[5:]):
                    no_trigger_profiles += 1
                    no_trigger_differences += (a or s) != a
                if not bits[3]:
                    no_notice_profiles += 1
                    no_notice_avocation += a
                    no_notice_substitution += s
            complete_predicates += len(actual)
            complete_mismatches += sum(left != right for left, right in zip(actual, expected))
    for kind in KINDS:
        for unknown_index in range(8):
            for rest in product((False, True), repeat=7):
                vector = list(rest)
                vector.insert(unknown_index, None)
                observed = _completion_value(kind, vector, _full_routes)
                expected = _completion_value(kind, vector, _mask_oracle)
                partial_profiles += 1
                partial_mismatches += observed != expected
    return {
        "profiles": profiles, "competence_profiles": competence,
        "signature_profiles": profiles - competence,
        "avocation": avocation, "substitution_trigger": substitution,
        "both": both, "union": union, "difference_from_avocation_only": union - avocation,
        "complete_predicates": complete_predicates, "complete_mismatches": complete_mismatches,
        "one_unknown_profiles": partial_profiles, "one_unknown_mismatches": partial_mismatches,
        "no_trigger_profiles": no_trigger_profiles, "no_trigger_differences": no_trigger_differences,
        "no_notice_profiles": no_notice_profiles, "no_notice_avocation": no_notice_avocation,
        "no_notice_substitution": no_notice_substitution,
    }


def _support(era, stage, scope, reading):
    if scope is not True or era == "unknown":
        return None
    historical = stage == "exhausted"
    newer = stage != "pending"
    if era == "after" or reading == "optional":
        return newer
    if reading == "literal" or historical == newer:
        return historical
    return None


def _gate(route_support, other):
    if route_support is None:
        return None
    if route_support is False or other is False:
        return False
    return other


def _oracle(era, stage, scope, reading, other):
    rows = {
        "literal": (False, False, False, False, False, True),
        "optional": (True, False, True, True, True, True),
        "unresolved": (None, False, None, None, None, True),
    }
    selected = "optional" if era == "after" else reading
    support = rows[selected][STAGES.index(stage)]
    if scope is not True or era == "unknown":
        support = None
    pair = {(True, True): True, (True, False): False, (True, None): None,
            (False, True): False, (False, False): False, (False, None): False,
            (None, True): None, (None, False): None, (None, None): None}
    return support, pair[support, other]


def temporal():
    metrics = dict(profiles=0, oracle_mismatches=0, outside_or_unknown_profiles=0,
                   outside_or_unknown_leaks=0, vacatio_profiles=0, vacatio_differences=0,
                   post_profiles=0, post_differences=0, new_route_profiles=0,
                   other_gate_false=0, pending_post_profiles=0, pending_post_support=0,
                   pre_unresolved_profiles=0, pre_unresolved_abstentions=0)
    for era, stage, scope, reading, other in product(ERAS, STAGES, THREE, READINGS, THREE):
        actual = (_support(era, stage, scope, reading),
                  _gate(_support(era, stage, scope, reading), other))
        metrics["profiles"] += 1
        metrics["oracle_mismatches"] += actual != _oracle(era, stage, scope, reading, other)
        if scope is not True or era == "unknown":
            metrics["outside_or_unknown_profiles"] += 1
            metrics["outside_or_unknown_leaks"] += actual != (None, None)
        if era == "gap" and scope is True and reading == "literal" and other is True:
            metrics["vacatio_profiles"] += 1
            metrics["vacatio_differences"] += (stage != "pending") != actual[0]
        if era == "after" and scope is True and reading == "literal" and other is True:
            metrics["post_profiles"] += 1
            metrics["post_differences"] += (stage == "exhausted") != actual[0]
        if era == "after" and scope is True and reading == "literal" and actual[0] is True:
            metrics["new_route_profiles"] += 1
            metrics["other_gate_false"] += other is False
        if era == "after" and scope is True and stage == "pending":
            metrics["pending_post_profiles"] += 1
            metrics["pending_post_support"] += actual[0] is True
        if era in ("before", "gap") and scope is True and reading == "unresolved":
            metrics["pre_unresolved_profiles"] += 1
            metrics["pre_unresolved_abstentions"] += actual[0] is None
    return metrics


def report():
    return {
        "scope": "Independent finite reproduction of the two synthetic exercises in P4 section 4.",
        "delegation": delegacion(),
        "temporal": temporal(),
        "not_reproduced": {
            "w0_engine": {
                "reported_contrasts": 8960,
                "W0_commit": "37e1e045f575e19cbb460f601271e76129d9bc7a",
                "W0_machine_sha256": "10c33a00278e3951b9ef37dde5a5cc1ed1a8e2e9800cd7f29395cd4e5d1b0ad4",
                "status": "Reported in P4/P10; not run by these independent enumerators.",
                "reported_complete_profiles": 768,
                "reported_partial_profiles": 3072,
                "reported_divergences": 0,
            },
            "legal_applicability": "No legal conclusion; domain premises and readings are inputs to synthetic models.",
        },
    }


if __name__ == "__main__":
    print(json.dumps(report(), ensure_ascii=False, sort_keys=True, indent=2))
