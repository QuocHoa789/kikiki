"""Basic blocks from proven instruction edges; unknown handlers are barriers."""


def build_cfg(pcs, edges, unresolved):
    pcs = sorted(pcs)
    if not pcs:
        return {"entry": None, "complete": False, "blocks": [], "missing_edges": [],
                "possible_exits": []}
    present = set(pcs)
    branches = {edge["pc"]: edge for edge in edges}
    unknown = {item["pc"] for item in unresolved
               if item["pc"] not in branches or branches[item["pc"]].get("unknown_successors", False)}
    unknown.update(edge["pc"] for edge in edges if edge.get("unknown_successors", False))
    leaders = {pcs[0]}
    for pc in pcs:
        if pc in branches:
            leaders.update(target for target in branches[pc]["successors"] if target in present)
        if pc in branches or pc in unknown:
            if pc + 1 in present:
                leaders.add(pc + 1)
        if pc - 1 not in present:
            leaders.add(pc)
    blocks, current = [], []
    for pc in pcs:
        if current and pc in leaders:
            blocks.append(current)
            current = []
        current.append(pc)
    if current:
        blocks.append(current)
    owner = {pc: block[0] for block in blocks for pc in block}
    nodes, missing = [], []
    for block in blocks:
        last = block[-1]
        # Falling out of a partial dump is not a proven return. Keep the
        # absent PC visible, including conditional fallthrough at the boundary.
        successors = branches[last]["successors"] if last in branches else ([last + 1] if last not in unknown else [])
        absent = sorted(set(successors) - present)
        missing.extend({"pc": last, "target": target} for target in absent)
        nodes.append({"id": block[0], "pcs": block,
                       "successors": sorted({owner[pc] for pc in successors if pc in owner}),
                       "predecessors": [], "unknown_control_flow": last in unknown or bool(absent),
                       "missing_successors": absent})
    by_id = {node["id"]: node for node in nodes}
    for node in nodes:
        for successor in node["successors"]:
            by_id[successor]["predecessors"].append(node["id"])
    reachable, todo = set(), [pcs[0]]
    while todo:
        node = todo.pop()
        if node not in reachable:
            reachable.add(node)
            todo.extend(by_id[node]["successors"])
    for node in nodes:
        node["reachability"] = "proven_reachable" if node["id"] in reachable else "not_proven"
        node["reachability_basis"] = "graph paths over modeled possible edges; not observed execution or feasible-path proof"
    possible_exits = [{"pc": edge["pc"], "kinds": edge["possible_exits"]}
                      for edge in edges if edge.get("possible_exits")]
    return {"entry": pcs[0], "complete": not unknown and not missing,
             "unknown_policy": "unsupported semantics need explicit proven edges; dynamic PC successors remain unknown",
             "missing_edges": missing, "possible_exits": possible_exits, "blocks": nodes}
