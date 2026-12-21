import re
#1. Nhận diện các ký hiệu logic

TOKEN_PATTERN = re.compile(
    r"\s*(?:"
    r"(?P<IFF><->)|"
    r"(?P<IMPLIES>->)|"
    r"(?P<NOT>NOT\b|¬|~|!)|"
    r"(?P<AND>AND\b|∧|&)|"
    r"(?P<OR>OR\b|∨|\|)|"
    r"(?P<LPAREN>\()|"
    r"(?P<RPAREN>\))|"
    r"(?P<TRUE>TRUE\b)|"
    r"(?P<FALSE>FALSE\b)|"
    r"(?P<VAR>[A-Za-z][A-Za-z0-9_]*)"
    r")",
    re.IGNORECASE
)


#2. CHUYỂN CÔNG THỨC THÀNH DANH SÁCH TOKEN 

def tokenize(expression):
    tokens = []
    position = 0

    while position < len(expression):
        if expression[position:].strip() == "":
            break

        match = TOKEN_PATTERN.match(expression, position)

        if not match:
            raise SyntaxError(
                f"Ky tu khong hop le tai vi tri {position}: "
                f"{expression[position]}"
            )

        token_type = match.lastgroup
        token_value = match.group(token_type)

        if token_type == "VAR":
            token_value = token_value.lower()

        tokens.append((token_type, token_value))
        position = match.end()

    return tokens


#3. BỘ PHÂN TÍCH CÚ PHÁP ĐỆ QUY XUỐNG 
class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.position = 0
    def current(self):
        if self.position < len(self.tokens): 
            return self.tokens[self.position]
        return None 
    def accept( self, token_type):
        token = self.current()
        
        if token and token[0] == token_type:
            self.position += 1
            return True 
        return False 
    
    def expect(self , token_type):
        if not self.accept (token_type):
            raise SyntaxError(
                f"Can tokrn {token_type}, "
                f"nhung nhan duoc {self.current()}"
            )
    #IFF : mức ưu tiên thấp nhất 
    def parse_iff(self):
        node = self.parse_implies()
        while self.accept("IFF"):
            right = self.parse_implies()
            node = ("iff", node , right)
        
        return node 
    #IMPLIES: kết hợp từ phải sang trái 
    def parse_implies(self):
        node= self.parse_or()
        
        if self.accept("IMPLIES"):
            right = self.parse_implies()
            node =("implies", node, right)
        return node 
    
    #OR
    def parse_or(self):
        node = self.parse_and()
        while self.accept("OR"):
            right = self.parse_and()
            node = ("or", node, right)
        return node 
    #AND
    def parse_and(self):
        node = self.parse_not()
        while self.accept ("AND"):
            right = self.parse_not() 
            node = ("and" , node , right)
        return node 
    #NOT
    def parse_not(self):
        if self.accept("NOT"):
            child = self.parse_not()
            return ("not", child)
        return self.parse_atom()
    #BIẾN , HẰNG ĐÚNG , HẰNG SAI , NGOẶC
    def parse_atom(self):
        token = self.current()
        
        if token is None:
            raise SyntaxError("Thieu toan hang")
        if self.accept("VAR"):
            return ("var", token[1])
        if self.accept("TRUE"):
            return("const", False)
        if self.accept("FALSE"):
            return ("const", False)
        if self.accept("LPAREN"):
            node = self.parse_iff()
            self.expect("RPAREN")
            return node
        
        raise SyntaxError(f"Toàn hàng không hợp lệ: {token}")
# HÀM BẮT ĐẦU PHÂN TÍCH 
    def parse(self):
        if not self.tokens:
         raise SyntaxError("Biểu thức rỗng")
        result = self.parse_iff()
    
        if self.current() is not None:
         raise SyntaxError(
            f"Token thua :{self.current()}"
        )   
        return result 
# 4.HÀM SỬ DỤNG CÁC MODULE KHÁC 
def parse_expression(expression):
    tokens = tokenize(expression)
    parser = Parser(tokens)
    return parser.parse()            