"""Specialize opcode branches without discarding guards or sibling statements.

Loops and function literals are opaque: nested functions can shadow the opcode
local. Only conditions made entirely from the fixed opcode and literals fold.
All other guards, returns and state writes remain in the recovered handler.
"""
import operator


COMPARE = {"<": operator.lt, "<=": operator.le, ">": operator.gt,
           ">=": operator.ge, "==": operator.eq, "~=": operator.ne}


def evaluate_condition(tokens, variable, opcode):
    index = 0
    def peek():
        return tokens[index][1] if index < len(tokens) else None
    def atom():
        nonlocal index
        if peek() == "(":
            index += 1
            value = disjunction()
            if peek() != ")":
                raise ValueError("unbalanced condition")
            index += 1
            return value
        if index >= len(tokens):
            raise ValueError("missing condition")
        kind, value = tokens[index]
        index += 1
        if (kind, value) == ("id", variable):
            return opcode
        if kind == "num":
            return value
        if kind == "kw" and value in ("true", "false", "nil"):
            return {"true": True, "false": False, "nil": None}[value]
        raise ValueError("condition depends on VM state")
    def truth(value):
        # Lua treats zero and empty strings as true.
        return value is not False and value is not None
    def comparison():
        nonlocal index
        left = negation()
        if peek() in COMPARE:
            op = peek()
            index += 1
            right = negation()
            if isinstance(left, bool) or isinstance(right, bool) or left is None or right is None:
                raise ValueError("mixed-type comparison")
            return COMPARE[op](left, right)
        return left
    def negation():
        nonlocal index
        if peek() == "not":
            index += 1
            return not truth(negation())
        return atom()
    def conjunction():
        nonlocal index
        left = comparison()
        while peek() == "and":
            index += 1
            right = comparison()
            left = right if truth(left) else left
        return left
    def disjunction():
        nonlocal index
        left = conjunction()
        while peek() == "or":
            index += 1
            right = conjunction()
            left = left if truth(left) else right
        return left
    try:
        result = disjunction()
        return truth(result) if index == len(tokens) else None
    except (ValueError, TypeError):
        return None


class DispatchTree:
    def __init__(self, tokens):
        self.tokens = tokens
        self.index = 0
        self.nodes = self.block()
        if self.index != len(tokens):
            raise ValueError("unconsumed dispatch tokens")

    def peek(self):
        return self.tokens[self.index] if self.index < len(self.tokens) else (None, None)

    def block(self):
        nodes, raw = [], []
        while self.index < len(self.tokens):
            kind, value = self.peek()
            if kind == "kw" and value in ("else", "elseif", "end", "until"):
                break
            if kind == "kw" and value == "if":
                if raw:
                    nodes.append(("raw", raw))
                    raw = []
                nodes.append(self.if_statement())
            elif kind == "kw" and value in ("for", "while", "function", "repeat", "do"):
                raw.extend(self.opaque_block())
            else:
                raw.append(self.tokens[self.index])
                self.index += 1
        if raw:
            nodes.append(("raw", raw))
        return nodes

    def if_statement(self):
        self.index += 1  # if / elseif
        condition, depth = [], 0
        while self.index < len(self.tokens):
            token = self.tokens[self.index]
            self.index += 1
            if token == ("kw", "then") and depth == 0:
                break
            condition.append(token)
            depth += token[1] in ("(", "[", "{")
            depth -= token[1] in (")", "]", "}")
        else:
            raise ValueError("missing then")
        yes = self.block()
        closer = self.peek()
        if closer == ("kw", "elseif"):
            no = [self.if_statement()]
        else:
            no = []
            if closer == ("kw", "else"):
                self.index += 1
                no = self.block()
            if self.peek() != ("kw", "end"):
                raise ValueError("missing dispatch end")
            self.index += 1
        return "if", condition, yes, no

    def opaque_block(self):
        start = self.index
        stack = []
        while self.index < len(self.tokens):
            kind, value = self.tokens[self.index]
            self.index += 1
            if kind != "kw":
                continue
            if value in ("if", "for", "while", "function", "repeat"):
                stack.append(["until" if value == "repeat" else "end", value in ("for", "while")])
            elif value == "do":
                if stack and stack[-1][1]:
                    stack[-1][1] = False
                else:
                    stack.append(["end", False])
            elif value in ("end", "until"):
                if not stack or stack[-1][0] != value:
                    raise ValueError("invalid opaque block closer")
                stack.pop()
                if not stack:
                    return self.tokens[start:self.index]
        raise ValueError("unterminated opaque block")

    def render(self, variable, opcode):
        def emit(nodes):
            output = []
            for node in nodes:
                if node[0] == "raw":
                    output.extend(node[1])
                    continue
                _, condition, yes, no = node
                known = evaluate_condition(condition, variable, opcode)
                if known is not None:
                    selected = emit(yes if known else no)
                    # A local declared in a selected branch must not escape
                    # its old scope into following sibling statements.
                    if any(token == ("kw", "local") for token in selected):
                        output.extend([("kw", "do"), *selected, ("kw", "end")])
                    else:
                        output.extend(selected)
                else:
                    output.extend([("kw", "if"), *condition, ("kw", "then"), *emit(yes)])
                    if no:
                        output.extend([("kw", "else"), *emit(no)])
                    output.append(("kw", "end"))
            return output
        tokens = emit(self.nodes)
        compact = []
        for token in tokens:
            if token[1] == ";" and (not compact or compact[-1][1] == ";"):
                continue
            compact.append(token)
        return " ".join(str(value) for _, value in compact)

    def has_opcode_branch(self, variable):
        def visit(nodes):
            for node in nodes:
                if node[0] != "if":
                    continue
                _, condition, yes, no = node
                if ("id", variable) in condition and evaluate_condition(condition, variable, 0) is not None:
                    return True
                if visit(yes) or visit(no):
                    return True
            return False
        return visit(self.nodes)


def recover_handlers(tokens, variable, maximum):
    # The opcode local is fixed for one dispatch. Do not fold a later read
    # after a handler reassigns it. Arrays containing opcodes may still change.
    for i, token in enumerate(tokens[:-1]):
        if token == ("id", variable):
            suffix = tokens[i + 1:]
            while suffix and suffix[0][1] == ")":
                suffix = suffix[1:]
            if suffix and (suffix[0][1] == "=" or
                           (suffix[0][1] in ("+", "-", "*", "/", "//", "%", "^", "..") and
                            len(suffix) > 1 and suffix[1][1] == "=")):
                raise ValueError("dispatch opcode local is reassigned")
    tree = DispatchTree(tokens)
    return {opcode: tree.render(variable, opcode) for opcode in range(maximum + 1)}
