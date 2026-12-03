"""Complete shared-state handler templates, retaining the VM's own helpers.

These are analysis lowerings, not replacements for the closure factory or the
interpreter context. Match the whole body and preserve statement/read order.
"""
import re


RULES = {}


def rule(name, kind, pattern, output, operands=(), constants=(), references=(), literals=(), jump=None, flow=None):
    fields, parts = {}, []
    placeholders = sorted(set(re.findall(r"@(\w+)", output)), key=lambda value: (-len(value), value))
    placeholder = r"(@(?:" + "|".join(placeholders) + r"))"
    for part in re.split(placeholder, re.sub(r"\s+", "", pattern)):
        if not part.startswith("@"):
            if "@" in part:
                raise ValueError("unbound template placeholder in %s: %s" % (name, part))
            parts.append(re.escape(part))
            continue
        field = part[1:]
        if field in fields:
            parts.append("(?P=%s)" % field)
        else:
            atom = (r"\d+" if field in literals else r"[A-F]" if field in operands else
                    r"K[A-Z]" if field in constants or field in references else r"s_\w+")
            parts.append("(?P<%s>%s)" % (field, atom))
            fields[field] = atom
    RULES[name] = {"kind": kind, "pattern": re.compile("".join(parts)),
                   "output": output.strip(), "operands": set(operands),
                   "constants": set(constants), "references": set(references),
                    "literals": set(literals), "jump": jump, "flow": flow}


rule("closure_factory", "VM_CLOSURE", """
@proto=@pool[n]; @descs=@proto[9]; @count=#@descs;
@captures=(@count>0and{}); @value=@helpers[60](@proto,@captures); V[@dst[n]]=@value;
if@capturesthen for@i=1,@countdo
  @proto=@descs[@i]; @value=@proto[1]; @slot=@proto[3];
  if@value==3then
    ifnot@openedthen @opened={}; end;
    @cell=@opened[@slot]; ifnot(not@cell)thenelse
      @cell=({[1]=V,[3]=@slot}); @opened[@slot]=@cell;
    end; @captures[@i-1]=@cell;
  elseif@value==2then @captures[@i-1]=V[@slot];
  elseif@value~=1thenelse @captures[@i-1]=@upvalues[@slot]; end; end;
end; end;
""", """
@proto = @pool;
@descs = @proto[9];
@count = #@descs;
@captures = (@count > 0 and {});
@value = @helpers[60](@proto, @captures);
vm_stack[@dst] = @value;
if @captures then
  for @i = 1, @count do
    @proto = @descs[@i];
    @value = @proto[1];
    @slot = @proto[3];
    if @value == 3 then
      if not @opened then @opened = {}; end;
      @cell = @opened[@slot];
      if not @cell then
        @cell = {[1] = vm_stack, [3] = @slot};
        @opened[@slot] = @cell;
      end;
      @captures[@i - 1] = @cell;
    elseif @value == 2 then
      @captures[@i - 1] = vm_stack[@slot];
    elseif @value == 1 then
      @captures[@i - 1] = @upvalues[@slot];
    end;
  end;
end;
""", operands=("dst",), references=("pool",))

rule("closure_cached", "VM_CLOSURE", """
@proto=@pool[n]; @descs=@proto[9]; @proto=(#@descs); @count=(@proto>0and{});
ifnot@countthenelse for@i=1,@proto do
  @captures=(@descs[@i]); @kind=(@captures[1]); @slot=(@captures[3]);
  if@kind==3then
    ifnot(not@opened)thenelse @opened={}; end;
    @captures=@opened[@slot]; ifnot(not@captures)thenelse
      @captures=({[1]=V,[3]=@slot}); @opened[@slot]=@captures;
    end; @count[@i-1]=@captures;
  elseif@kind==2then @count[@i-1]=V[@slot];
  elseif@kind~=1thenelse @count[@i-1]=@upvalues[@slot]; end; end;
end; end; end;
@proto=@factories[@factory[n]](@count); V[@dst[n]]=@proto;
""", """
@proto = @pool;
@descs = @proto[9];
@proto = #@descs;
@count = (@proto > 0 and {});
if @count then
  for @i = 1, @proto do
    @captures = @descs[@i];
    @kind = @captures[1];
    @slot = @captures[3];
    if @kind == 3 then
      if not @opened then @opened = {}; end;
      @captures = @opened[@slot];
      if not @captures then
        @captures = {[1] = vm_stack, [3] = @slot};
        @opened[@slot] = @captures;
      end;
      @count[@i - 1] = @captures;
    elseif @kind == 2 then
      @count[@i - 1] = vm_stack[@slot];
    elseif @kind == 1 then
      @count[@i - 1] = @upvalues[@slot];
    end;
  end;
end;
@proto = @factories[@factory](@count);
vm_stack[@dst] = @proto;
""", operands=("dst",), constants=("factory",), references=("pool",))

rule("vararg_all", "VARARG", """
@base=@dst[n]; @last=@argc-@fixed-1; if@last<0then @last=(-1); end; @offset=(0);
for@i=@base,@base+@lastdo (V)[@i]=@args[@start+@offset]; @offset+=1; end;
@top=@base+@last;
""", """
@base = @dst;
@last = @argc - @fixed - 1;
if @last < 0 then @last = -1; end;
@offset = 0;
for @i = @base, @base + @last do
  vm_stack[@i] = @args[@start + @offset];
  @offset += 1;
end;
@top = @base + @last;
""", operands=("dst",))

rule("iterator_prepare", "VM_ITER_PREP", """
@state={[4]=@index,[5]=@state,[1]=@limit,[3]=@step}; @base=@dst[n];
@iterator=@helpers[47](function(...) @helpers[46]();
  for@key,@valuein...do (@helpers[46])(true,@key,@value); end; end);
@iterator(V[@base],V[@base+1],V[@base+2]); @index=@iterator; n=@target[n];
""", """
@state = {[4] = @index, [5] = @state, [1] = @limit, [3] = @step};
@base = @dst;
@iterator = @helpers[47](function(...)
  @helpers[46]();
  for @key, @value in ... do
    (@helpers[46])(true, @key, @value);
  end;
end);
@iterator(vm_stack[@base], vm_stack[@base + 1], vm_stack[@base + 2]);
@index = @iterator;
goto L@target
""", operands=("dst", "target"), jump="unconditional")

rule("iterator_next", "VM_ITER_LOOP", """
@base=@dst[n]; @ok,@key,@value=@iterator();
ifnot@okthenelse V[@base+1]=@key; V[@base+2]=@value; n=@target[n]; end;
""", """
@base = @dst;
@ok, @key, @value = @iterator();
if @ok then
  vm_stack[@base + 1] = @key;
  vm_stack[@base + 2] = @value;
  goto L@target
end;
""", operands=("dst", "target"), jump="conditional")

rule("guarded_settable_return", "VM_GUARDED_SET", """
if@state[@left]~=@state[@right]thenelsereturn;end;
V[@dst[n]][@key[n]]=V[@src[n]];
""", """
if @state[@left] ~= @state[@right] then else return; end;
(vm_stack[@dst])[@key] = vm_stack[@src];
""", operands=("dst", "src"), constants=("key",),
     literals=("left", "right"), flow="return-conditional")

GUARDED_STATE_WRITE_PREFIX = """
if@state[27]==@state[15]then
  ifnthen (@state)[44],@state[36]=@state[49],(@state[43]);end;
  (@state)[39],@state[51]=-(227-39),@state[5];
end;
"""

GUARDED_STATE_WRITE_OUTPUT = """
if @state[27] == @state[15] then
  if true then
    @state[44], @state[36] = @state[49], (@state[43]);
  end;
  @state[39], @state[51] = -(227 - 39), @state[5];
end;
"""

rule("guarded_table_constant_write", "VM_GUARDED_SET_CONST",
     GUARDED_STATE_WRITE_PREFIX + "V[@dst[n]][@key[n]]=@value[n];",
     GUARDED_STATE_WRITE_OUTPUT + "(vm_stack[@dst])[@key] = @value;",
     operands=("dst",), constants=("key", "value"))
rule("guarded_global_write", "VM_GUARDED_ENV_STORE",
     GUARDED_STATE_WRITE_PREFIX + "V[@dst[n]]=ENV[@key[n]];",
     GUARDED_STATE_WRITE_OUTPUT + "vm_stack[@dst] = env[@key];",
     operands=("dst",), constants=("key",))
rule("guarded_stack_reference", "VM_GUARDED_STACK_REF",
     GUARDED_STATE_WRITE_PREFIX + "@alias=V;",
     GUARDED_STATE_WRITE_OUTPUT + "@alias = vm_stack;", references=("alias",))

rule("guarded_table_read", "VM_GUARDED_GETTABLE", """
if@state[5]==@state[32]thenifnot(-139+59%111)thenelse
  @state[1],@state[43]=228,-(78<110);end;
  ifnot(@flag)thenelse @state[44]=(52<=131)-@state[39];
    @state[44]=-@state[51];end;
end;
if@state[46]==@state[1]thenelse
  V[@dst[n]]=(V[@table[n]][V[@key[n]]]);
end;
""", """
if @state[5] == @state[32] then
  if not (-139 + 59 % 111) then else
    (@state)[1], @state[43] = 228, -(78 < 110);
  end;
  if not (@flag) then else
    @state[44] = (52 <= 131) - @state[39];
    @state[44] = -@state[51];
  end;
end;
if @state[46] == @state[1] then else
  vm_stack[@dst] = (vm_stack[@table][vm_stack[@key]]);
end;
""", operands=("dst", "table", "key"))

rule("upvalue_settable", "VM_UPVALUE_SETTABLE", """
@cell=@upvalues[@index[n]]; (@cell[1][@cell[3]])[V[@key[n]]]=V[@value[n]];
""", """
@cell = @upvalues[@index];
(@cell[1][@cell[3]])[vm_stack[@key]] = vm_stack[@value];
""", operands=("index", "key", "value"))

rule("loadnil_mutating", "LOADNIL_SCRATCH", """
@base=@first[n]; @last=@final[n]; for@i=@base,@lastdo
@stack=V; @slot=@i; @i=nil; @stack[@slot]=@i; end;
""", """
@base = @first;
@last = @final;
for @i = @base, @last do
  @stack = vm_stack;
  @slot = @i;
  @i = nil;
  @stack[@slot] = @i;
end;
""", operands=("first", "final"))

rule("store_helper", "VM_HELPER_STORE", "(@helpers[58])[@key[n]]=V[@value[n]];",
     "(@helpers[58])[@key] = vm_stack[@value];", operands=("key", "value"))
rule("helper_binary_const", "VM_HELPER_CALL", "V[@dst[n]]=(@helpers[@helper_index](V[@arg[n]],@value[n]));",
     "vm_stack[@dst] = (@helpers[@helper_index](vm_stack[@arg], @value));",
     operands=("dst", "arg"), constants=("value",), literals=("helper_index",))
rule("helper_binary", "VM_HELPER_CALL", "V[@dst[n]]=(@helpers[@helper_index](V[@arg[n]],V[@other[n]]));",
     "vm_stack[@dst] = (@helpers[@helper_index](vm_stack[@arg], vm_stack[@other]));",
     operands=("dst", "arg", "other"), literals=("helper_index",))
rule("helper_unary", "VM_HELPER_CALL", "V[@dst[n]]=@helpers[@helper_index](@arg[n]);",
     "vm_stack[@dst] = @helpers[@helper_index](@arg);", operands=("dst", "arg"), literals=("helper_index",))
rule("scratch_div", "SCRATCH_DIV", "@left/=@right;", "@left /= @right;")
rule("load_array", "VM_ARRAY_REF", "V[@dst[n]]=@array;", "vm_stack[@dst] = @array;",
     operands=("dst", "array"))
rule("load_stack", "VM_STACK_REF", "V[@dst[n]]=V;", "vm_stack[@dst] = vm_stack;", operands=("dst",))

rule("vararg_fixed", "VARARG_FIXED", """
@count=@size[n]; for@i=1,@countdo V[@i]=@args[@i]; end; @start=@count+1;
""", """
@count = @size;
for @i = 1, @count do vm_stack[@i] = @args[@i]; end;
@start = @count + 1;
""", operands=("size",))

rule("vararg_call_discard", "VM_CALL_VAR_VOID", """
@base=@dst[n]; V[@base](@helpers[27](@top,@base+1,V)); @top=(@base-1);
""", """
@base = @dst;
vm_stack[@base](@helpers[27](@top, @base + 1, vm_stack));
@top = @base - 1;
""", operands=("dst",))

rule("vararg_call_adjusted_void", "VM_CALL_VAR_VOID", """
@base=@dst[n]; @top=(@base+@count[n]-1);
(V[@base])(@helper[27](V,@top,@base+1)); @top=@base-1;
""", """
@base = @dst;
@top = @base + @count - 1;
vm_stack[@base](@helper[27](vm_stack, @top, @base + 1));
@top = @base - 1;
""", operands=("dst", "count"))


GUARDS = {}


def guard(name, pattern, output, operands=(), constants=(), references=(), literals=()):
    """Compile a *prefix* guard that can be peeled before the real operation.

    Guards are emitted verbatim, so the shared dispatch state keeps the same
    order of reads and writes.  They are only peeled when the remainder has a
    proven lowering; an unparsed remainder is never partially accepted.
    """
    fields, parts = {}, []
    placeholders = sorted(set(re.findall(r"@(\w+)", output)), key=lambda value: (-len(value), value))
    placeholder = r"(@(?:" + "|".join(placeholders) + r"))"
    for part in re.split(placeholder, re.sub(r"\s+", "", pattern)):
        if not part.startswith("@"):
            if "@" in part:
                raise ValueError("unbound guard placeholder in %s: %s" % (name, part))
            parts.append(re.escape(part))
            continue
        field = part[1:]
        if field in fields:
            parts.append("(?P=%s)" % field)
        else:
            atom = (r"\d+" if field in literals else r"[A-F]" if field in operands else
                    r"K[A-Z]" if field in constants or field in references else r"s_\w+")
            parts.append("(?P<%s>%s)" % (field, atom))
            fields[field] = atom
    GUARDS[name] = {"pattern": re.compile("".join(parts)), "output": output.strip(),
                    "operands": set(operands), "constants": set(constants),
                    "references": set(references), "literals": set(literals)}


# The compression variant wraps most handlers in the same dispatch-state guard.
# Both spellings of the table read appear in real captures; they are equivalent.
GUARD_PROLOGUE_OUTPUT = """
if @state[27] == @state[15] then
  if true then @state[44], @state[36] = @state[49], (@state[43]); end;
  @state[39], @state[51] = -(227 - 39), @state[5];
end;
"""
guard("state_guard_prologue_a", """
if@state[27]==@state[15]thenifnthen (@state)[44],@state[36]=@state[49],(@state)[43];end;
(@state)[39],@state[51]=-(227-39),@state[5];end;
""", GUARD_PROLOGUE_OUTPUT)
guard("state_guard_prologue_b", """
if@state[27]==@state[15]thenifnthen (@state)[44],@state[36]=@state[49],(@state[43]);end;
(@state)[39],@state[51]=-(227-39),@state[5];end;
""", GUARD_PROLOGUE_OUTPUT)


def parse_guarded_prefix(text):
    """Return (guard name, bindings, remainder) for a leading proven guard."""
    for name, item in GUARDS.items():
        match = item["pattern"].match(text)
        if match:
            return name, match.groupdict(), text[match.end():]
    return None


def parse_structured(text):
    for name, item in RULES.items():
        match = item["pattern"].fullmatch(text)
        if match:
            return item["kind"], {"rule": name, "bindings": match.groupdict()}
    return None


def render_template(item, bindings, resolve):
    def replace(match):
        field = match[0][1:]
        category = ("literal" if field in item["literals"] else
                    "reference" if field in item["references"] else
                    "constant" if field in item["constants"] else
                    "array" if field == "array" else
                    "target" if field == "target" else
                    "operand" if field in item["operands"] else "scratch")
        return resolve(category, bindings[field])
    return re.sub(r"@\w+", replace, item["output"])


def render_guard(spec, resolve):
    item = GUARDS[spec["rule"]]
    return render_template(item, spec["bindings"], resolve)


def render_structured(spec, resolve):
    item = RULES[spec["rule"]]
    return render_template(item, spec["bindings"], resolve)
