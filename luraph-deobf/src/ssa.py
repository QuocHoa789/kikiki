"""Pruned register SSA over proven CFG edges, including loops and entry edges.

Opaque operations define fresh unknown register values. SSA is an analysis of
the captured snapshot; it neither emits runnable source nor removes VM state.
"""
from collections import defaultdict, deque
from copy import deepcopy

ROOT = "entry"


def dominance(nodes, entry):
    """Cooper dominators in reverse postorder; iterative to allow deep CFGs."""
    seen, postorder = set(), []
    todo = [(entry, False)]
    while todo:
        block, exiting = todo.pop()
        if exiting:
            postorder.append(block)
        elif block not in seen:
            seen.add(block)
            todo.append((block, True))
            todo.extend((target, False) for target in reversed(nodes[block]["successors"]) if target not in seen)
    order = list(reversed(postorder))
    rank = {block: index for index, block in enumerate(order)}
    idom = {entry: entry}

    def intersect(left, right):
        while left != right:
            while rank[left] > rank[right]:
                left = idom[left]
            while rank[right] > rank[left]:
                right = idom[right]
        return left

    changed = True
    while changed:
        changed = False
        for block in order[1:]:
            parents = [parent for parent in nodes[block]["predecessors"] if parent in idom]
            parent = parents[0]
            for other in parents[1:]:
                parent = intersect(parent, other)
            if idom.get(block) != parent:
                idom[block], changed = parent, True
    frontier = {block: set() for block in order}
    for block in order:
        if len(nodes[block]["predecessors"]) < 2:
            continue
        for parent in nodes[block]["predecessors"]:
            while parent != idom[block]:
                frontier[parent].add(block)
                parent = idom[parent]
    return order, idom, frontier


def build_ssa(cfg, instructions, registers):
    reachable = {block["id"] for block in cfg["blocks"] if block["reachability"] == "proven_reachable"}
    result = {"format": "register-ssa-v1", "executable": False, "complete_source_recovery": False,
              "scope": "captured instruction snapshot over proven reachable edges",
              "reachability_basis": "graph reachability over modeled possible edges; dynamic guards may add infeasible paths",
              "control_flow_complete": cfg["complete"],
              "register_effects_complete": False,
              "registers": registers, "entry": ROOT, "blocks": [],
              "excluded_blocks": [block["id"] for block in cfg["blocks"] if block["id"] not in reachable],
              "limits": ["Entry values are unknown VM cells, not inferred parameters.",
                         "Opaque operations may read/write all tracked registers and VM memory.",
                         "Calls/metamethods invalidate escaped register cells; results are stored afterward.",
                         "Bytecode mutation and paths across missing/unknown CFG edges are not reconstructed."]}
    if not reachable:
        result["verification"] = {"passed": True, "errors": []}
        return result
    nodes = {block["id"]: {"id": block["id"], "pcs": block["pcs"],
                           "successors": [s for s in block["successors"] if s in reachable],
                           "predecessors": [p for p in block["predecessors"] if p in reachable]}
             for block in cfg["blocks"] if block["id"] in reachable}
    nodes[ROOT] = {"id": ROOT, "pcs": [], "successors": [cfg["entry"]], "predecessors": []}
    nodes[cfg["entry"]]["predecessors"].insert(0, ROOT)
    order, idom, frontier = dominance(nodes, ROOT)
    rank = {block: index for index, block in enumerate(order)}
    uses, defs, sites = {}, {}, defaultdict(set)
    for block in order:
        used, defined = set(), set()
        for pc in nodes[block]["pcs"]:
            item = instructions[pc]
            used.update(set(item["reads"]) - defined)
            defined.update(item["writes"] + item["clobbers"])
        uses[block], defs[block] = used, defined
        for variable in defined:
            sites[variable].add(block)
    variables = registers + ["memory"]
    # Synthetic entry defines even cells with a backedge into the first PC.
    defs[ROOT] = set(variables)
    for variable in variables:
        sites[variable].add(ROOT)
    live = {block: set() for block in order}
    todo, queued = deque(reversed(order)), set(order)
    while todo:
        block = todo.popleft()
        queued.remove(block)
        new = uses[block] | (set().union(*(live[s] for s in nodes[block]["successors"])) - defs[block])
        if new != live[block]:
            live[block] = new
            for parent in nodes[block]["predecessors"]:
                if parent not in queued:
                    queued.add(parent)
                    todo.append(parent)
    phis = {block: {} for block in order}
    for variable in variables:
        work = deque(sorted(sites[variable], key=rank.__getitem__))
        placed = set()
        while work:
            block = work.popleft()
            for target in sorted(frontier[block], key=rank.__getitem__):
                if target not in placed and variable in live[target]:
                    phis[target][variable] = {"variable": variable, "incoming": {}}
                    placed.add(target)
                    if target not in sites[variable]:
                        work.append(target)
    children = {block: [] for block in order}
    for block in order[1:]:
        children[idom[block]].append(block)
    stacks, counters = defaultdict(list), defaultdict(int)

    def define(variable):
        name = "%s_%d" % (variable, counters[variable])
        counters[variable] += 1
        stacks[variable].append(name)
        return name

    def rename_expr(value, inputs):
        if isinstance(value, dict):
            if set(value) == {"register"}:
                return {"value": inputs[value["register"]]}
            return {key: rename_expr(item, inputs) for key, item in value.items()}
        if isinstance(value, list):
            return [rename_expr(item, inputs) for item in value]
        return value

    output = {}
    todo = [(ROOT, None)]
    while todo:
        block, leaving = todo.pop()
        if leaving is not None:
            for variable in reversed(leaving):
                stacks[variable].pop()
            continue
        pushed = []
        node = deepcopy(nodes[block])
        node.update(immediate_dominator=None if block == ROOT else idom[block],
                    dominance_frontier=sorted(frontier[block], key=rank.__getitem__),
                    phis=[], instructions=[])
        if block == ROOT:
            node["inputs"] = {variable: define(variable) for variable in variables}
            pushed.extend(variables)
        for variable, phi in sorted(phis[block].items()):
            phi["result"] = define(variable)
            pushed.append(variable)
            node["phis"].append(phi)
        for pc in node["pcs"]:
            item = instructions[pc]
            inputs = {variable: stacks[variable][-1] for variable in item["reads"]}
            renamed = {key: rename_expr(value, inputs) for key, value in item.items()
                       if key not in ("reads", "writes", "clobbers")}
            renamed["uses"] = inputs
            renamed["clobbers"] = {variable: define(variable) for variable in item["clobbers"]}
            pushed.extend(item["clobbers"])
            renamed["definitions"] = {variable: define(variable) for variable in item["writes"]}
            pushed.extend(item["writes"])
            node["instructions"].append(renamed)
        output[block] = node
        for target in nodes[block]["successors"]:
            for variable, phi in phis[target].items():
                phi["incoming"][str(block)] = stacks[variable][-1]
        todo.append((block, pushed))
        todo.extend((child, None) for child in reversed(children[block]))
    result["blocks"] = [output[block] for block in order]
    result["register_effects_complete"] = all(item["effect"] != "opaque"
                                               for block in result["blocks"] for item in block["instructions"])
    result["verification"] = verify_ssa(result)
    return result


def verify_ssa(document):
    """Check unique definitions, dominating uses and complete phi edge inputs."""
    blocks = {str(block["id"]): block for block in document["blocks"]}
    definitions, errors = {}, []

    def define(name, block, position):
        if name in definitions:
            errors.append("duplicate definition: " + name)
        definitions[name] = (block, position)

    for key, block in blocks.items():
        for name in block.get("inputs", {}).values():
            define(name, key, -2)
        for phi in block["phis"]:
            define(phi["result"], key, -1)
        for index, item in enumerate(block["instructions"]):
            for name in list(item["definitions"].values()) + list(item["clobbers"].values()):
                define(name, key, index)
    # Dominator-tree intervals avoid quadratic ancestor sets on long listings.
    children = defaultdict(list)
    for key, block in blocks.items():
        parent = block["immediate_dominator"]
        if parent is not None:
            children[str(parent)].append(key)
    intervals, clock = {}, 0
    todo = [(str(document["entry"]), False)] if blocks else []
    while todo:
        key, leaving = todo.pop()
        if leaving:
            intervals[key][1] = clock
        else:
            intervals[key] = [clock, None]
            clock += 1
            todo.append((key, True))
            todo.extend((child, False) for child in children[key])

    def use(name, block, position):
        if name not in definitions:
            errors.append("undefined value: " + name)
            return
        owner, defined_at = definitions[name]
        dominates = (owner in intervals and block in intervals and
                     intervals[owner][0] <= intervals[block][0] < intervals[owner][1])
        if not dominates or (owner == block and defined_at >= position):
            errors.append("non-dominating value: %s in block %s" % (name, block))

    for key, block in blocks.items():
        for phi in block["phis"]:
            if set(phi["incoming"]) != {str(parent) for parent in block["predecessors"]}:
                errors.append("incomplete phi predecessors in block " + key)
            for parent, name in phi["incoming"].items():
                if parent not in blocks:
                    errors.append("unknown phi predecessor: " + parent)
                else:
                    use(name, parent, len(blocks[parent]["instructions"]))
        for index, item in enumerate(block["instructions"]):
            for name in item["uses"].values():
                use(name, key, index)
            def check_expression(value):
                if isinstance(value, dict):
                    if set(value) == {"value"} and isinstance(value["value"], str):
                        # A table write's value field can itself contain an
                        # expression. Only leaf value references are SSA names.
                        if value["value"] not in item["uses"].values():
                            errors.append("expression value absent from uses: " + value["value"])
                    else:
                        for child in value.values():
                            check_expression(child)
                elif isinstance(value, list):
                    for child in value:
                        check_expression(child)
            for field in ("expression", "condition"):
                check_expression(item.get(field))
    return {"passed": not errors, "errors": errors}
