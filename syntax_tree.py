def print_tree(node , level=0 , branch ="ROOT"):
    """
    Hien thi cay cu phap tu AST
    """ 
    if node[0] == "var":
        print("   "* level + branch + ": " + node [1])
    elif node[0] == "const":
        print("  "*level +branch + ": " + str(node[1]))
    elif node[0] == "not":
        print("  "*level + branch + ": NOT")
        print_tree(node[1], level + 1, "CHILD")
    else:  
        operator = node[0].upper()
        
        print("   "*level + branch +": "+ operator)
        
        print_tree(node[1] , level +1 , "LEFT")
        print_tree(node[2] , level + 1 , "RIGHT")
        