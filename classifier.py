
from truth_table import get_variables, evaluate


def classify_formula(node):
    variables = sorted(get_variables(node))

    results = []

    from itertools import product

    for combination in product([False, True], repeat=len(variables)):
        values = dict(zip(variables, combination))

        results.append(evaluate(node, values))

    if all(results):
        return "HANG DUNG (TAUTOLOGY)"

    elif not any(results):
        return "HANG SAI (CONTRADICTION)"

    else:
        return "THOA DUOC (SATISFIABLE)"
