import re
import sys
import time
import builtins
import importlib
import tkinter as tk

# 1. SUPERMAN-SPEED SPACE-BASED LEXER (v1.2)
PUNCTUATION = {';', ':', ',', '.', '(', ')', '[', ']', '{', '}'}
OPERATORS = {'+', '-', '*', '/', '%', '**', '==', '!=', '<', '>', '<=', '>=', '=', 'and', 'or', 'not'}

def strip_comments_safely(code):
    out = []
    for line in code.splitlines():
        in_str = False
        i = 0
        cut = len(line)
        while i < len(line):
            ch = line[i]
            if ch == '"' and (i == 0 or line[i - 1] != '\\'):
                in_str = not in_str
            elif not in_str and line[i:i + 2] == '//':
                cut = i
                break
            i += 1
        out.append(line[:cut])
    return '\n'.join(out)

def tokenize(code):
    tokens = []
    clean_code = strip_comments_safely(code)
    raw_chunks = re.findall(r'"(?:\\.|[^"\\])*"|\S+', clean_code)

    for chunk in raw_chunks:
        if chunk.startswith('"') and chunk.endswith('"'):
            unescaped = chunk[1:-1].replace('\\n', '\n').replace('\\t', '\t').replace('\\"', '"')
            tokens.append(('STRING', unescaped))
            continue

        leading = []
        trailing = []
        while chunk and chunk[0] in PUNCTUATION:
            leading.append((chunk[0], chunk[0]))
            chunk = chunk[1:]
        while chunk and chunk[-1] in PUNCTUATION:
            trailing.append((chunk[-1], chunk[-1]))
            chunk = chunk[:-1]

        tokens.extend(leading)

        if chunk:
            if re.fullmatch(r'\d+(\.\d+)?-', chunk):
                num_str = chunk[:-1]
                val = -float(num_str) if '.' in num_str else -int(num_str)
                tokens.append(('NUMBER', val))
            elif re.fullmatch(r'\d+(\.\d+)?', chunk):
                val = float(chunk) if '.' in chunk else int(chunk)
                tokens.append(('NUMBER', val))
            elif chunk in OPERATORS:
                kind = 'ASSIGN' if chunk == '=' else 'OP'
                tokens.append((kind, chunk))
            elif re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', chunk):
                tokens.append(('ID', chunk))
            else:
                raise SyntaxError(f"Invalid or unspaced token: '{chunk}' (Did you forget spaces around operators?)")

        tokens.extend(reversed(trailing))

    return tokens

# 2. PARSER (v1.2)
class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def peek(self, offset=0):
        return self.tokens[self.pos + offset] if self.pos + offset < len(self.tokens) else ('EOF', None)

    def eat(self, kind=None, val=None):
        tok = self.peek()
        if kind and tok[0] != kind:
            raise SyntaxError(f"Expected {kind}, got {tok}")
        if val and tok[1] != val:
            raise SyntaxError(f"Expected '{val}', got {tok}")
        self.pos += 1
        return tok

    def parse(self):
        stmts = []
        while self.peek()[0] != 'EOF':
            stmts.append(self.parse_stmt())
        return stmts

    def parse_block(self):
        self.eat('{')
        stmts = []
        while self.peek()[0] != '}':
            if self.peek()[0] == 'EOF':
                raise SyntaxError("Unclosed '{' block")
            stmts.append(self.parse_stmt())
        self.eat('}')
        return stmts

    def parse_stmt(self):
        tok = self.peek()
        if tok[0] == 'ID' and self.peek(1)[0] == 'ASSIGN':
            tag = self.eat('ID')[1]
            self.eat('ASSIGN')
            if tag == 'V': return self.parse_var()
            if tag == 'F': return self.parse_func_stmt()
            if tag == 'C': return self.parse_class_stmt()
            if tag == 'I': return self.parse_if()
            if tag == 'L': return self.parse_loop()
            if tag == 'H': return self.parse_help()
            if tag == 'T': return self.parse_try()
            raise SyntaxError(f"Unknown sigil prefix: {tag}=")
        elif tok == ('ID', 'return'):
            self.eat('ID', 'return')
            expr = self.parse_expr()
            self.eat(';')
            return ('RETURN', expr)
        elif tok == ('ID', 'break'):
            self.eat('ID', 'break')
            self.eat(';')
            return ('BREAK',)
        else:
            expr = self.parse_expr()
            self.eat(';')
            return ('EXPR', expr)

    def parse_var(self):
        if self.peek() in (('ID', 'class'), ('ID', 'global')):
            scope_kind = self.eat('ID')[1]
            real_name = self.eat('ID')[1]
            alias = real_name
            if self.peek() == ('ID', 'as'):
                self.eat('ID', 'as')
                alias = self.eat('ID')[1]
            self.eat(';')
            return ('VAR_LINK', scope_kind, real_name, alias)

        name = self.eat('ID')[1]
        accessors = []
        while self.peek()[0] in ('[', '.'):
            if self.peek()[0] == '[':
                self.eat('[')
                accessors.append(('IDX', self.parse_expr()))
                self.eat(']')
            elif self.peek()[0] == '.':
                self.eat('.')
                accessors.append(('PROP', self.eat('ID')[1]))

        self.eat(':')
        if self.peek()[0] == '(' and self.peek(1)[0] == 'OP':
            self.eat('(')
            op = self.eat('OP')[1]
            expr = self.parse_expr()
            self.eat(')')
            self.eat(';')
            return ('VAR_MUT', name, accessors, op, expr)

        expr = self.parse_expr()
        self.eat(';')
        return ('VAR_SET', name, accessors, expr)

    def parse_param_list(self):
        self.eat('(')
        params = []
        while self.peek()[0] != ')':
            first = self.eat('ID')[1]
            if self.peek()[0] == ':':
                self.eat(':')
                param_name = self.eat('ID')[1]
                params.append((first, param_name))
            else:
                params.append(('any', first))
            if self.peek()[0] == ',':
                self.eat(',')
        self.eat(')')
        return params

    def parse_func_call_node(self):
        name = self.eat('ID')[1]
        if self.peek()[0] == '.':
            self.eat('.')
            member = self.eat('ID')[1]
            self.eat('(')
            args = []
            while self.peek()[0] != ')':
                args.append(self.parse_expr())
                if self.peek()[0] == ',':
                    self.eat(',')
            self.eat(')')
            return ('DOT_CALL', name, member, args)
        else:
            self.eat('(')
            args = []
            while self.peek()[0] != ')':
                args.append(self.parse_expr())
                if self.peek()[0] == ',':
                    self.eat(',')
            self.eat(')')
            return ('CALL', name, args)

    def parse_func_stmt(self):
        tok = self.peek()
        if tok == ('ID', 'make_func'):
            self.eat('ID', 'make_func')
            name = self.eat('ID')[1]
            params = self.parse_param_list()
            body = self.parse_block()
            return ('MAKE_FUNC', name, params, body)
        elif tok == ('ID', 'del_func'):
            self.eat('ID', 'del_func')
            name = self.eat('ID')[1]
            self.eat(';')
            return ('DEL_FUNC', name)
        elif tok == ('ID', 'import'):
            self.eat('ID', 'import')
            mod_name = self.eat('ID')[1]
            self.eat('ID', 'as')
            alias = self.eat('ID')[1]
            self.eat(';')
            return ('IMPORT', mod_name, alias)
        else:
            call_node = self.parse_func_call_node()
            self.eat(';')
            return ('EXPR', call_node)

    def parse_class_stmt(self):
        action = self.eat('ID')[1]
        if action == 'make_class':
            name = self.eat('ID')[1]
            params = self.parse_param_list()
            body = self.parse_block()
            return ('MAKE_CLASS', name, params, body)
        elif action == 'del_class':
            name = self.eat('ID')[1]
            self.eat(';')
            return ('DEL_CLASS', name)
        raise SyntaxError(f"Unknown C= command: {action}")

    def parse_help(self):
        target = self.eat('ID')[1]
        member = None
        if self.peek()[0] == '.':
            self.eat('.')
            member = self.eat('ID')[1]
        if self.peek()[0] == '(':
            self.eat('(')
            self.eat(')')
        self.eat(';')
        return ('HELP', target, member)

    def parse_try(self):
        try_body = self.parse_block()
        self.eat('ID', 'CATCH')
        self.eat('(')
        err_var = self.eat('ID')[1]
        self.eat(')')
        catch_body = self.parse_block()
        return ('TRY', try_body, err_var, catch_body)

    def parse_if(self):
        branches = []
        self.eat('(')
        cond = self.parse_expr()
        self.eat(')')
        branches.append((cond, self.parse_block()))
        while self.peek() == ('ID', 'OR'):
            self.eat('ID', 'OR')
            self.eat('(')
            cond = self.parse_expr()
            self.eat(')')
            branches.append((cond, self.parse_block()))
        else_body = None
        if self.peek() == ('ID', 'ELSE'):
            self.eat('ID', 'ELSE')
            else_body = self.parse_block()
        return ('IF', branches, else_body)

    def parse_loop(self):
        kind = self.eat('ID')[1]
        if kind == 'forever':
            return ('FOREVER', self.parse_block())
        elif kind == 'while':
            self.eat('(')
            cond = self.parse_expr()
            self.eat(')')
            return ('WHILE', cond, self.parse_block())
        elif kind == 'for':
            self.eat('(')
            start = self.parse_expr()
            self.eat(',')
            end = self.parse_expr()
            self.eat(',')
            step_op = self.eat('OP')[1]
            step_val = self.parse_expr()
            self.eat(',')
            var_name = self.eat('ID')[1]
            self.eat(')')
            return ('FOR', start, end, step_op, step_val, var_name, self.parse_block())
        raise SyntaxError(f"Unknown L= loop: {kind}")

    # Expression Precedence: or -> and -> not -> comparison -> add/sub -> mul/div/mod -> power -> factor
    def parse_expr(self):
        return self.parse_or()

    def parse_or(self):
        left = self.parse_and()
        while self.peek() == ('OP', 'or'):
            self.eat('OP', 'or')
            right = self.parse_and()
            left = ('LOGIC', 'or', left, right)
        return left

    def parse_and(self):
        left = self.parse_not()
        while self.peek() == ('OP', 'and'):
            self.eat('OP', 'and')
            right = self.parse_not()
            left = ('LOGIC', 'and', left, right)
        return left

    def parse_not(self):
        if self.peek() == ('OP', 'not'):
            self.eat('OP', 'not')
            return ('NOT', self.parse_not())
        return self.parse_comp()

    def parse_comp(self):
        left = self.parse_add()
        while self.peek()[0] == 'OP' and self.peek()[1] in ('==', '!=', '<', '>', '<=', '>='):
            op = self.eat()[1]
            right = self.parse_add()
            left = ('BINOP', op, left, right)
        return left

    def parse_add(self):
        left = self.parse_term()
        while self.peek()[0] == 'OP' and self.peek()[1] in ('+', '-'):
            op = self.eat()[1]
            right = self.parse_term()
            left = ('BINOP', op, left, right)
        return left

    def parse_term(self):
        left = self.parse_power()
        while self.peek()[0] == 'OP' and self.peek()[1] in ('*', '/', '%'):
            op = self.eat()[1]
            right = self.parse_power()
            left = ('BINOP', op, left, right)
        return left

    def parse_power(self):
        left = self.parse_factor()
        if self.peek() == ('OP', '**'):
            self.eat('OP', '**')
            right = self.parse_power()
            left = ('BINOP', '**', left, right)
        return left

    def parse_factor(self):
        tok = self.peek()
        if tok == ('ID', 'F') and self.peek(1)[0] == 'ASSIGN':
            self.eat('ID', 'F')
            self.eat('ASSIGN')
            node = self.parse_func_call_node()
        elif tok[0] == 'OP' and tok[1] in ('+', '-') and self.peek(1)[0] == '(':
            sign = self.eat('OP')[1]
            self.eat('(')
            expr = self.parse_expr()
            self.eat(')')
            node = ('GROUP', sign, expr)
        elif tok[0] == '(':
            self.eat('(')
            items = []
            while self.peek()[0] != ')':
                items.append(self.parse_expr())
                if self.peek()[0] == ',':
                    self.eat(',')
            self.eat(')')
            node = ('LIST', items)
        elif tok[0] == '[':
            self.eat('[')
            items = []
            while self.peek()[0] != ']':
                items.append(self.parse_expr())
                if self.peek()[0] == ',':
                    self.eat(',')
            self.eat(']')
            node = ('SET', items)
        elif tok[0] == '{':
            self.eat('{')
            pairs = []
            while self.peek()[0] != '}':
                k = self.parse_expr()
                self.eat(':')
                v = self.parse_expr()
                pairs.append((k, v))
                if self.peek()[0] == ',':
                    self.eat(',')
            self.eat('}')
            node = ('DICT', pairs)
        elif tok[0] in ('NUMBER', 'STRING'):
            node = ('LIT', self.eat()[1])
        elif tok == ('ID', 'new'):
            self.eat('ID', 'new')
            class_name = self.eat('ID')[1]
            self.eat('(')
            args = []
            while self.peek()[0] != ')':
                args.append(self.parse_expr())
                if self.peek()[0] == ',':
                    self.eat(',')
            self.eat(')')
            node = ('NEW_OBJ', class_name, args)
        elif tok[0] == 'ID':
            name = self.eat('ID')[1]
            if self.peek()[0] == '.':
                self.eat('.')
                member = self.eat('ID')[1]
                if self.peek()[0] == '(':
                    self.eat('(')
                    args = []
                    while self.peek()[0] != ')':
                        args.append(self.parse_expr())
                        if self.peek()[0] == ',':
                            self.eat(',')
                    self.eat(')')
                    node = ('DOT_CALL', name, member, args)
                else:
                    node = ('DOT_GET', name, member)
            elif self.peek()[0] == '(':
                self.eat('(')
                args = []
                while self.peek()[0] != ')':
                    args.append(self.parse_expr())
                    if self.peek()[0] == ',':
                        self.eat(',')
                self.eat(')')
                node = ('CALL', name, args)
            else:
                node = ('VAR', name)
        else:
            raise SyntaxError(f"Unexpected token in expression: {tok}")

        while self.peek()[0] in ('[', '.'):
            if self.peek()[0] == '[':
                self.eat('[')
                idx = self.parse_expr()
                self.eat(']')
                node = ('INDEX', node, idx)
            elif self.peek()[0] == '.':
                self.eat('.')
                member = self.eat('ID')[1]
                node = ('ATTR_GET', node, member)
        return node

# 3. BUILT-IN GAME MODULE & RUNTIME OBJECTS (v1.2)
class BuiltinGameModule:
    HELP_DOCS = {
        'window':     [('number', 'width'), ('number', 'height'), ('text', 'title')],
        'clear':      [('text', 'color')],
        'rect':       [('number', 'x'), ('number', 'y'), ('number', 'width'), ('number', 'height'), ('text', 'color')],
        'circle':     [('number', 'x'), ('number', 'y'), ('number', 'radius'), ('text', 'color')],
        'text':       [('number', 'x'), ('number', 'y'), ('text', 'message'), ('text', 'color')],
        'key':        [('text', 'key_name')],
        'mouse_x':    [],
        'mouse_y':    [],
        'mouse_down': [],
        'is_open':    [],
        'update':     [],
    }

    def __init__(self):
        self.root = None
        self.canvas = None
        self.keys = set()
        self.mx = 0
        self.my = 0
        self.mdown = 0
        self.running = True

    def window(self, w, h, title):
        self.root = tk.Tk()
        self.root.title(str(title))
        self.canvas = tk.Canvas(self.root, width=int(w), height=int(h), bg="black", highlightthickness=0)
        self.canvas.pack()
        self.root.bind("<KeyPress>", lambda e: self.keys.add(e.keysym.upper()))
        self.root.bind("<KeyRelease>", lambda e: self.keys.discard(e.keysym.upper()))
        self.canvas.bind("<Motion>", self._on_mouse_move)
        self.canvas.bind("<ButtonPress-1>", lambda e: setattr(self, 'mdown', 1))
        self.canvas.bind("<ButtonRelease-1>", lambda e: setattr(self, 'mdown', 0))
        self.root.protocol("WM_DELETE_WINDOW", self._close)

    def _on_mouse_move(self, e):
        self.mx = e.x
        self.my = e.y

    def _close(self):
        self.running = False
        if self.root:
            self.root.destroy()

    def clear(self, color="black"):
        if self.canvas and self.running:
            self.canvas.delete("all")
            self.canvas.configure(bg=str(color))

    def rect(self, x, y, w, h, color="white"):
        if self.canvas and self.running:
            self.canvas.create_rectangle(x, y, x + w, y + h, fill=str(color), outline="")

    def circle(self, x, y, r, color="white"):
        if self.canvas and self.running:
            self.canvas.create_oval(x - r, y - r, x + r, y + r, fill=str(color), outline="")

    def text(self, x, y, msg, color="white"):
        if self.canvas and self.running:
            self.canvas.create_text(x, y, text=str(msg), fill=str(color), font=("Courier", 16, "bold"))

    def key(self, k):
        return 1 if str(k).upper() in self.keys else 0

    def mouse_x(self):
        return self.mx

    def mouse_y(self):
        return self.my

    def mouse_down(self):
        return self.mdown

    def is_open(self):
        return 1 if self.running else 0

    def update(self):
        if self.root and self.running:
            self.root.update_idletasks()
            self.root.update()
            time.sleep(1 / 60)

class SglObject:
    def __init__(self, class_name, props, methods):
        self.class_name = class_name
        self.props = props
        self.methods = methods

# 4. INTERPRETER (v1.2)
class BreakSignal(Exception): pass
class ReturnSignal(Exception):
    def __init__(self, val): self.val = val

class Interpreter:
    def __init__(self):
        self.global_vars = {}
        self.functions = {}
        self.classes = {}
        self.modules = {}

    def _get_var(self, name, scope):
        if scope:
            if name in scope['linked_class'] and scope['obj']:
                return scope['obj'].props[scope['linked_class'][name]]
            if name in scope['linked_global']:
                return self.global_vars[scope['linked_global'][name]]
            if name in scope['locals']:
                return scope['locals'][name]
        return self.global_vars[name]

    def _set_var(self, name, val, scope):
        if scope:
            if name in scope['linked_class'] and scope['obj']:
                scope['obj'].props[scope['linked_class'][name]] = val
                return
            if name in scope['linked_global']:
                self.global_vars[scope['linked_global'][name]] = val
                return
            scope['locals'][name] = val
            return
        self.global_vars[name] = val

    def _resolve_target(self, name, accessors, scope):
        obj = self._get_var(name, scope)
        for kind, key_node in accessors[:-1]:
            if kind == 'IDX':
                obj = obj[self.eval_expr(key_node, scope)]
            elif kind == 'PROP':
                obj = obj.props[key_node] if isinstance(obj, SglObject) else getattr(obj, key_node)
        last_kind, last_key = accessors[-1]
        if last_kind == 'IDX':
            return obj, ('IDX', self.eval_expr(last_key, scope))
        return obj, ('PROP', last_key)

    def _apply_mutation(self, cur, op, val):
        if isinstance(cur, list) and op == '+':
            cur.append(val)
            return cur
        if isinstance(cur, set):
            if op == '+': cur.add(val)
            elif op == '-': cur.discard(val)
            return cur
        return {
            '+': lambda: cur + val,
            '-': lambda: cur - val,
            '*': lambda: cur * val,
            '/': lambda: cur / val,
            '%': lambda: cur % val,
            '**': lambda: cur ** val,
        }[op]()

    def eval_expr(self, node, scope=None):
        kind = node[0]
        if kind == 'LIT': return node[1]
        if kind == 'VAR': return self._get_var(node[1], scope)
        if kind == 'LIST': return [self.eval_expr(x, scope) for x in node[1]]
        if kind == 'SET': return {self.eval_expr(x, scope) for x in node[1]}
        if kind == 'DICT': return {self.eval_expr(k, scope): self.eval_expr(v, scope) for k, v in node[1]}
        if kind == 'INDEX':
            container = self.eval_expr(node[1], scope)
            idx = self.eval_expr(node[2], scope)
            return container[idx]
        if kind == 'ATTR_GET':
            target = self.eval_expr(node[1], scope)
            return target.props[node[2]] if isinstance(target, SglObject) else getattr(target, node[2])
        if kind == 'GROUP':
            val = self.eval_expr(node[2], scope)
            return val if node[1] == '+' else -val
        if kind == 'NOT':
            return 0 if self.eval_expr(node[1], scope) else 1
        if kind == 'LOGIC':
            _, op, l, r = node
            if op == 'and':
                return 1 if (self.eval_expr(l, scope) and self.eval_expr(r, scope)) else 0
            if op == 'or':
                return 1 if (self.eval_expr(l, scope) or self.eval_expr(r, scope)) else 0
        if kind == 'BINOP':
            _, op, l, r = node
            a, b = self.eval_expr(l, scope), self.eval_expr(r, scope)
            return {
                '+': lambda: a + b, '-': lambda: a - b,
                '*': lambda: a * b, '/': lambda: a / b,
                '%': lambda: a % b, '**': lambda: a ** b,
                '==': lambda: 1 if a == b else 0, '!=': lambda: 1 if a != b else 0,
                '<': lambda: 1 if a < b else 0, '>': lambda: 1 if a > b else 0,
                '<=': lambda: 1 if a <= b else 0, '>=': lambda: 1 if a >= b else 0,
            }[op]()
        if kind == 'NEW_OBJ':
            _, class_name, args = node
            params, body = self.classes[class_name]
            eval_args = [self.eval_expr(a, scope) for a in args]
            init_locals = {p_name: v for (_, p_name), v in zip(params, eval_args)}
            props = {}
            methods = {}
            init_scope = {'locals': init_locals, 'linked_class': {}, 'linked_global': {}, 'obj': None}
            for s in body:
                if s[0] == 'VAR_SET':
                    props[s[1]] = self.eval_expr(s[3], init_scope)
                elif s[0] == 'MAKE_FUNC':
                    methods[s[1]] = (s[2], s[3])
            return SglObject(class_name, props, methods)
        if kind == 'DOT_GET':
            _, target_name, member = node
            target = self._get_var(target_name, scope)
            if isinstance(target, SglObject):
                return target.props[member]
            return getattr(target, member)
        if kind == 'DOT_CALL':
            _, target_name, method_name, args = node
            eval_args = [self.eval_expr(a, scope) for a in args]
            if target_name in self.modules:
                return getattr(self.modules[target_name], method_name)(*eval_args)
            target = self._get_var(target_name, scope)
            if isinstance(target, SglObject):
                params, body = target.methods[method_name]
                method_scope = {
                    'locals': {p_name: v for (_, p_name), v in zip(params, eval_args)},
                    'linked_class': {},
                    'linked_global': {},
                    'obj': target
                }
                try:
                    self.exec_block(body, method_scope)
                except ReturnSignal as ret:
                    return ret.val
                return None
            return getattr(target, method_name)(*eval_args)
        if kind == 'CALL':
            _, name, args = node
            eval_args = [self.eval_expr(a, scope) for a in args]
            if name in self.functions:
                params, body = self.functions[name]
                func_scope = {
                    'locals': {p_name: v for (_, p_name), v in zip(params, eval_args)},
                    'linked_class': {},
                    'linked_global': {},
                    'obj': None
                }
                try:
                    self.exec_block(body, func_scope)
                except ReturnSignal as ret:
                    return ret.val
                return None
            if hasattr(builtins, name):
                return getattr(builtins, name)(*eval_args)
            raise NameError(f"Unknown function: '{name}'")

    def exec_block(self, stmts, scope=None):
        for s in stmts:
            kind = s[0]
            if kind == 'VAR_LINK':
                _, scope_kind, real_name, alias = s
                if scope_kind == 'class':
                    if not scope or not scope['obj']:
                        raise SyntaxError("'V = class ...' can only be used inside a class method")
                    scope['linked_class'][alias] = real_name
                elif scope_kind == 'global':
                    if not scope:
                        raise SyntaxError("'V = global ...' can only be used inside a function")
                    scope['linked_global'][alias] = real_name
            elif kind == 'VAR_SET':
                _, name, accessors, expr = s
                val = self.eval_expr(expr, scope)
                if accessors:
                    target, (acc_kind, key) = self._resolve_target(name, accessors, scope)
                    if acc_kind == 'IDX':
                        target[key] = val
                    elif isinstance(target, SglObject):
                        target.props[key] = val
                    else:
                        setattr(target, key, val)
                else:
                    self._set_var(name, val, scope)
            elif kind == 'VAR_MUT':
                _, name, accessors, op, expr = s
                val = self.eval_expr(expr, scope)
                if accessors:
                    target, (acc_kind, key) = self._resolve_target(name, accessors, scope)
                    if acc_kind == 'IDX':
                        target[key] = self._apply_mutation(target[key], op, val)
                    elif isinstance(target, SglObject):
                        target.props[key] = self._apply_mutation(target.props[key], op, val)
                    else:
                        setattr(target, key, self._apply_mutation(getattr(target, key), op, val))
                else:
                    cur = self._get_var(name, scope)
                    self._set_var(name, self._apply_mutation(cur, op, val), scope)
            elif kind == 'MAKE_FUNC':
                self.functions[s[1]] = (s[2], s[3])
            elif kind == 'DEL_FUNC':
                del self.functions[s[1]]
            elif kind == 'MAKE_CLASS':
                self.classes[s[1]] = (s[2], s[3])
            elif kind == 'DEL_CLASS':
                del self.classes[s[1]]
            elif kind == 'IMPORT':
                _, mod_name, alias = s
                if mod_name == 'game':
                    self.modules[alias] = BuiltinGameModule()
                else:
                    self.modules[alias] = importlib.import_module(mod_name)
            elif kind == 'HELP':
                _, target, member = s
                if member and target in self.modules:
                    docs = getattr(self.modules[target], 'HELP_DOCS', {}).get(member, [])
                    print(f"[HELP] {target}.{member} expects {len(docs)} inputs:")
                    for i, (t, p) in enumerate(docs, 1):
                        print(f"  {i}. {p} ({t})")
                elif target in self.functions:
                    params, _ = self.functions[target]
                    print(f"[HELP] {target} expects {len(params)} inputs:")
                    for i, (t, p) in enumerate(params, 1):
                        print(f"  {i}. {p} ({t})")
                elif target in self.classes:
                    params, _ = self.classes[target]
                    print(f"[HELP] Class {target} expects {len(params)} inputs:")
                    for i, (t, p) in enumerate(params, 1):
                        print(f"  {i}. {p} ({t})")
            elif kind == 'TRY':
                _, try_body, err_var, catch_body = s
                try:
                    self.exec_block(try_body, scope)
                except (BreakSignal, ReturnSignal):
                    raise
                except Exception as err:
                    self._set_var(err_var, str(err), scope)
                    self.exec_block(catch_body, scope)
            elif kind == 'IF':
                for cond, body in s[1]:
                    if self.eval_expr(cond, scope):
                        self.exec_block(body, scope)
                        break
                else:
                    if s[2]: self.exec_block(s[2], scope)
            elif kind == 'FOREVER':
                while True:
                    try: self.exec_block(s[1], scope)
                    except BreakSignal: break
            elif kind == 'WHILE':
                while self.eval_expr(s[1], scope):
                    try: self.exec_block(s[2], scope)
                    except BreakSignal: break
            elif kind == 'FOR':
                _, start_e, end_e, op, step_e, var, body = s
                cur = self.eval_expr(start_e, scope)
                end = self.eval_expr(end_e, scope)
                step = self.eval_expr(step_e, scope)
                while (cur < end if op in ('+', '*') else cur > end):
                    self._set_var(var, cur, scope)
                    try: self.exec_block(body, scope)
                    except BreakSignal: break
                    cur = {'+': cur + step, '-': cur - step, '*': cur * step, '/': cur / step}[op]
            elif kind == 'RETURN':
                raise ReturnSignal(self.eval_expr(s[1], scope))
            elif kind == 'BREAK':
                raise BreakSignal()
            elif kind == 'EXPR':
                self.eval_expr(s[1], scope)

# 5. COMPILER / FILE RUNNER / INTERACTIVE SHELL
def run_source(code, interp):
    tokens = tokenize(code)
    ast = Parser(tokens).parse()
    interp.exec_block(ast)

def start_repl():
    print("==========================================")
    print("  SigiLang v0.4 Interactive Compiler")
    print("  Type SigiLang code (or 'exit;' to quit)")
    print("==========================================")
    interp = Interpreter()
    buffer = ""
    while True:
        try:
            prompt = "...  " if buffer else "sgl> "
            line = input(prompt)
            if line.strip() in ("exit", "exit;", "quit", "quit;"):
                break
            buffer += line + "\n"
            if buffer.count("{") > buffer.count("}"):
                continue
            if buffer.strip():
                run_source(buffer, interp)
            buffer = ""
        except KeyboardInterrupt:
            print("\nExiting SigiLang.")
            break
        except Exception as e:
            print(f"[SigiLang Error] {e}")
            buffer = ""

if __name__ == "__main__":
    if len(sys.argv) > 1:
        filepath = sys.argv[1]
        if not filepath.endswith(".sgl"):
            print("[Warning] SigiLang files usually end in .sgl")
        with open(filepath, "r", encoding="utf-8") as f:
            source_code = f.read()
        run_source(source_code, Interpreter())
    else:
        start_repl()
