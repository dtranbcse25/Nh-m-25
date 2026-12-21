
from parser import parse_expression
from syntax_tree import print_tree
from truth_table import generate_truth_table 
from classifier import classify_formula
expression = input("Nhap cong thuc logic: ")

try:
    result = parse_expression(expression)

    print("\nBieu thuc hop le!")

    print("\nCAY CU PHAP:")
    print_tree(result)
    print("\n BANG CHAN LY:")
    generate_truth_table(result)
    print("\nPHAN LOAI:")
    print(classify_formula(result)) 

except SyntaxError as error:
    print("\nLoi cu phap:", error)
