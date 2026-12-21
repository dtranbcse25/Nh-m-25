
from itertools import product


def get_variables(node):
    """
    Tim tat ca bien trong cay cu phap.
    """
    if node[0] == "var":
        return {node[1]}

    if node[0] == "const":
        return set()

    if node[0] == "not":
        return get_variables(node[1])

    return get_variables(node[1]) | get_variables(node[2])


def evaluate(node, values):
    """
    Tinh gia tri cua bieu thuc logic.
    """

    if node[0] == "var":
        return values[node[1]]

    if node[0] == "const":
        return node[1]

    if node[0] == "not":
        return not evaluate(node[1], values)

    left = evaluate(node[1], values)
    right = evaluate(node[2], values)

    if node[0] == "and":
        return left and right

    if node[0] == "or":
        return left or right

    if node[0] == "implies":
        return (not left) or right

    if node[0] == "iff":
        return left == right

    raise ValueError("Phep toan khong hop le")


def generate_truth_table(node):
    variables = sorted(get_variables(node))

    print(" | ".join(variables) + " | RESULT")

    for combination in product([False, True], repeat=len(variables)):

        values = dict(zip(variables, combination))

        result = evaluate(node, values)

        row = ["T" if values[v] else "F" for v in variables]

        row.append("T" if result else "F")

        print(" | ".join(row))
        
