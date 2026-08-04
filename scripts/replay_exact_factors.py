#!/usr/bin/env python3
"""Standalone finite replay for the fixed-row S6 theorem package."""

from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import sys
from collections import Counter, deque
from pathlib import Path
from typing import Iterable, Sequence


N = 6
PERMS = tuple(itertools.permutations(range(N)))
IDENTITY = tuple(range(N))
PERM_INDEX = {permutation: index for index, permutation in enumerate(PERMS)}
ALL_BITS = (1 << len(PERMS)) - 1


def parse_word(value: str) -> tuple[int, ...]:
    permutation = tuple(int(char) for char in value)
    if sorted(permutation) != list(range(N)):
        raise ValueError(f"invalid permutation word: {value}")
    return permutation


def word(permutation: Sequence[int]) -> str:
    return "".join(str(value) for value in permutation)


def multiply(left: Sequence[int], right: Sequence[int]) -> tuple[int, ...]:
    return tuple(left[right[index]] for index in range(N))


def inverse(permutation: Sequence[int]) -> tuple[int, ...]:
    result = [0] * N
    for source, target in enumerate(permutation):
        result[target] = source
    return tuple(result)


def conjugate_set(
    permutations: Iterable[tuple[int, ...]], relabeling: tuple[int, ...]
) -> frozenset[tuple[int, ...]]:
    relabeling_inverse = inverse(relabeling)
    return frozenset(
        multiply(multiply(relabeling, permutation), relabeling_inverse)
        for permutation in permutations
    )


def syntheme(pairs: Iterable[Iterable[int]]) -> tuple[tuple[int, int], ...]:
    return tuple(sorted(tuple(sorted(pair)) for pair in pairs))


def syntheme_action(
    permutation: Sequence[int], matching: Iterable[Iterable[int]]
) -> tuple[tuple[int, int], ...]:
    return syntheme(
        (permutation[left], permutation[right]) for left, right in matching
    )


def syntheme_word(matching: Iterable[Iterable[int]]) -> str:
    return "|".join(f"{left}{right}" for left, right in syntheme(matching))


def all_synthemes() -> frozenset[tuple[tuple[int, int], ...]]:
    def recurse(points: tuple[int, ...]):
        if not points:
            yield ()
            return
        first = points[0]
        for index in range(1, len(points)):
            second = points[index]
            tail = points[1:index] + points[index + 1 :]
            for rest in recurse(tail):
                yield syntheme(((first, second),) + rest)

    return frozenset(recurse(tuple(range(N))))


def transitive_closure(covers: Iterable[tuple[int, int]]) -> set[tuple[int, int]]:
    result = set(covers)
    while True:
        additions = {
            (left, far_right)
            for left, right in result
            for near_left, far_right in result
            if right == near_left
        } - result
        if not additions:
            return result
        result |= additions


def linear_extensions(
    covers: Iterable[tuple[int, int]],
) -> frozenset[tuple[int, ...]]:
    relations = transitive_closure(covers)
    result = set()
    for permutation in PERMS:
        position = {label: index for index, label in enumerate(permutation)}
        if all(position[left] < position[right] for left, right in relations):
            result.add(permutation)
    return frozenset(result)


def tile_bits(
    translator: tuple[int, ...], row: frozenset[tuple[int, ...]]
) -> int:
    bits = 0
    for extension in row:
        bits |= 1 << PERM_INDEX[multiply(translator, extension)]
    return bits


def exhaustive_exact_cover_search(
    row: frozenset[tuple[int, ...]],
) -> dict[str, object]:
    """Enumerate all exact covers containing the base tile, with no caps."""
    translates = tuple(tile_bits(translator, row) for translator in PERMS)
    distinct_translates = len(set(translates))
    if distinct_translates != len(PERMS):
        raise AssertionError("the row has a nontrivial left stabilizer")

    base_index = PERM_INDEX[IDENTITY]
    base_bits = translates[base_index]
    remaining_initial = ALL_BITS ^ base_bits
    allowed = tuple(
        index
        for index, bits in enumerate(translates)
        if index != base_index and bits & base_bits == 0
    )
    covering: list[list[int]] = [[] for _ in PERMS]
    for candidate in allowed:
        bits = translates[candidate]
        while bits:
            low = bits & -bits
            covering[low.bit_length() - 1].append(candidate)
            bits ^= low

    selected = [base_index]
    solutions: list[frozenset[tuple[int, ...]]] = []
    nodes = 0

    def compatible_candidates(remaining: int) -> list[int]:
        best: list[int] | None = None
        bits = remaining
        while bits:
            low = bits & -bits
            point = low.bit_length() - 1
            compatible = [
                candidate
                for candidate in covering[point]
                if translates[candidate] & ~remaining == 0
            ]
            if not compatible:
                return []
            if best is None or len(compatible) < len(best):
                best = compatible
                if len(best) == 1:
                    break
            bits ^= low
        return sorted(best or [])

    def search(remaining: int) -> None:
        nonlocal nodes
        nodes += 1
        if not remaining:
            if len(selected) == 48:
                solutions.append(frozenset(PERMS[index] for index in selected))
            return
        open_slots = 48 - len(selected)
        if open_slots <= 0 or remaining.bit_count() != open_slots * len(row):
            return
        for candidate in compatible_candidates(remaining):
            selected.append(candidate)
            search(remaining ^ translates[candidate])
            selected.pop()

    search(remaining_initial)
    unique = sorted(set(solutions), key=lambda factor: tuple(sorted(factor)))
    return {
        "status": "COMPLETE_NO_LIMITS",
        "nodes": nodes,
        "universe_points": len(PERMS),
        "candidate_tiles": len(translates),
        "candidates_disjoint_from_base": len(allowed),
        "distinct_translates": distinct_translates,
        "solutions": unique,
        "solution_count": len(unique),
    }


def exact_product(
    factor: frozenset[tuple[int, ...]], row: frozenset[tuple[int, ...]]
) -> dict[str, object]:
    counts = Counter(multiply(left, right) for left in factor for right in row)
    profile = {str(key): value for key, value in sorted(Counter(counts.values()).items())}
    return {
        "pairs": len(factor) * len(row),
        "distinct": len(counts),
        "profile": profile,
        "exact": len(counts) == len(PERMS) and set(counts.values()) == {1},
    }


def is_subgroup(factor: frozenset[tuple[int, ...]]) -> bool:
    return (
        IDENTITY in factor
        and all(inverse(item) in factor for item in factor)
        and all(multiply(left, right) in factor for left in factor for right in factor)
    )


def generated_subgroup(
    generators: Iterable[tuple[int, ...]],
) -> frozenset[tuple[int, ...]]:
    generators = tuple(generators)
    result = {IDENTITY}
    queue = deque([IDENTITY])
    while queue:
        current = queue.popleft()
        for generator in generators:
            for candidate in (multiply(current, generator), multiply(generator, current)):
                if candidate not in result:
                    result.add(candidate)
                    queue.append(candidate)
    return frozenset(result)


def set_product(
    left: Iterable[tuple[int, ...]], right: Iterable[tuple[int, ...]]
) -> frozenset[tuple[int, ...]]:
    return frozenset(multiply(a, b) for a in left for b in right)


def left_setwise_stabilizer(
    factor: frozenset[tuple[int, ...]],
) -> frozenset[tuple[int, ...]]:
    return frozenset(
        permutation
        for permutation in PERMS
        if frozenset(multiply(permutation, item) for item in factor) == factor
    )


def left_translation_orbit(
    factor: frozenset[tuple[int, ...]],
) -> frozenset[frozenset[tuple[int, ...]]]:
    return frozenset(
        frozenset(multiply(permutation, item) for item in factor)
        for permutation in PERMS
    )


def renormalization_audit(
    factors: list[frozenset[tuple[int, ...]]],
) -> dict[str, object]:
    factor_to_index = {factor: index for index, factor in enumerate(factors, start=1)}
    graph = {index: set() for index in range(1, len(factors) + 1)}
    unmatched = []
    transitions = 0
    for source, factor in enumerate(factors, start=1):
        for translator in factor:
            normalized = frozenset(
                multiply(inverse(translator), item) for item in factor
            )
            transitions += 1
            target = factor_to_index.get(normalized)
            if target is None:
                unmatched.append({"source": source, "translator": word(translator)})
            else:
                graph[source].add(target)
                graph[target].add(source)

    unseen = set(graph)
    components = []
    while unseen:
        seed = min(unseen)
        component = {seed}
        queue = deque([seed])
        while queue:
            current = queue.popleft()
            for target in graph[current]:
                if target not in component:
                    component.add(target)
                    queue.append(target)
        unseen -= component
        components.append(sorted(component))
    components.sort(key=lambda component: (len(component), component))
    return {
        "transitions": transitions,
        "matched": transitions - len(unmatched),
        "unmatched": unmatched,
        "components": components,
        "component_sizes": sorted(len(component) for component in components),
    }


def inversion_length(permutation: Sequence[int]) -> int:
    return sum(
        permutation[left] > permutation[right]
        for left in range(N)
        for right in range(left + 1, N)
    )


def coxeter_wall_profile(
    row: frozenset[tuple[int, ...]], factor: frozenset[tuple[int, ...]]
) -> dict[str, object]:
    def neighbors(permutation: tuple[int, ...]):
        for index in range(N - 1):
            neighbor = list(permutation)
            neighbor[index], neighbor[index + 1] = neighbor[index + 1], neighbor[index]
            yield tuple(neighbor)

    base_internal = sum(
        neighbor in row for permutation in row for neighbor in neighbors(permutation)
    ) // 2
    base_boundary_half_walls = len(row) * (N - 1) - 2 * base_internal

    blocks = [
        frozenset(multiply(translator, extension) for extension in row)
        for translator in sorted(factor)
    ]
    chamber_to_block = {
        chamber: block_index
        for block_index, block in enumerate(blocks)
        for chamber in block
    }
    block_graph = {index: set() for index in range(len(blocks))}
    cross_block_edges = 0
    global_edges = 0
    for permutation in PERMS:
        for neighbor in neighbors(permutation):
            if PERM_INDEX[permutation] >= PERM_INDEX[neighbor]:
                continue
            global_edges += 1
            left_block = chamber_to_block[permutation]
            right_block = chamber_to_block[neighbor]
            if left_block != right_block:
                cross_block_edges += 1
                block_graph[left_block].add(right_block)
                block_graph[right_block].add(left_block)
    adjacency_edges = sum(len(neighbors_) for neighbors_ in block_graph.values()) // 2
    triangles = sum(
        len(block_graph[left] & block_graph[right])
        for left in block_graph
        for right in block_graph[left]
    ) // 6
    degree_profile = {
        str(degree): count
        for degree, count in sorted(Counter(map(len, block_graph.values())).items())
    }
    return {
        "base_chambers": len(row),
        "base_internal_edges": base_internal,
        "base_boundary_half_walls": base_boundary_half_walls,
        "base_connected": _connected(row, neighbors),
        "global_coxeter_edges": global_edges,
        "cross_block_edges": cross_block_edges,
        "block_adjacency_edges": adjacency_edges,
        "block_degree_profile": degree_profile,
        "block_triangles": triangles,
    }


def _connected(
    vertices: frozenset[tuple[int, ...]], neighbor_function
) -> bool:
    if not vertices:
        return True
    seen = {next(iter(vertices))}
    queue = deque(seen)
    while queue:
        current = queue.popleft()
        for neighbor in neighbor_function(current):
            if neighbor in vertices and neighbor not in seen:
                seen.add(neighbor)
                queue.append(neighbor)
    return seen == set(vertices)


def canonical_digest(value: object) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def file_digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_replay(data_path: Path) -> dict[str, object]:
    data = json.loads(data_path.read_text(encoding="utf-8"))
    public = data["public_p038"]
    expected = data["expected"]
    covers = tuple(tuple(pair) for pair in public["covers"])
    row = linear_extensions(covers)
    locked_row = frozenset(parse_word(value) for value in public["linear_extension_words"])
    matching = syntheme(
        tuple(tuple(int(char) for char in duad) for duad in public["syntheme"].split("|"))
    )
    matching_set = all_synthemes()
    cover_edges = {frozenset(pair) for pair in covers}
    cover_graph_matchings = frozenset(
        candidate
        for candidate in matching_set
        if all(frozenset(pair) in cover_edges for pair in candidate)
    )
    relations = transitive_closure(covers)
    poset_automorphisms = frozenset(
        permutation
        for permutation in PERMS
        if {(permutation[left], permutation[right]) for left, right in relations}
        == relations
    )
    stabilizer = frozenset(
        permutation
        for permutation in PERMS
        if syntheme_action(permutation, matching) == matching
    )
    public_a = frozenset(parse_word(value) for value in public["A_public_words"])
    structured = public["structured_factor"]
    subgroup_h = generated_subgroup(
        parse_word(value) for value in structured["H_generators"]
    )
    subgroup_k = generated_subgroup(
        parse_word(value) for value in structured["K_generators"]
    )
    tau = parse_word(structured["tau"])
    product_hk = set_product(subgroup_h, subgroup_k)
    product_htauk = set_product(set_product(subgroup_h, (tau,)), subgroup_k)
    generated_a = product_hk | product_htauk

    syntheme_rows = [
        {
            "linear_extension": word(extension),
            "inverse_image": syntheme_word(syntheme_action(inverse(extension), matching)),
        }
        for extension in sorted(row)
    ]
    syntheme_images = {
        syntheme_action(inverse(extension), matching) for extension in row
    }
    subgroup_product = exact_product(stabilizer, row)
    public_product = exact_product(public_a, row)

    closure = expected["closure_witness"]
    closure_left = parse_word(closure["left"])
    closure_right = parse_word(closure["right"])
    closure_product = multiply(closure_left, closure_right)

    rho = parse_word(data["canonical_inventory"]["rho"])
    canonical_p038_row = linear_extensions(
        tuple(tuple(pair) for pair in data["canonical_inventory"]["p038"]["covers"])
    )
    relabeled_public_row = frozenset(multiply(rho, extension) for extension in row)
    canonical_factors = [
        frozenset(parse_word(value) for value in solution["translator_words"])
        for solution in data["canonical_inventory"]["p038"]["solutions"]
    ]
    public_factors = [conjugate_set(factor, inverse(rho)) for factor in canonical_factors]
    factor_products = [exact_product(factor, row) for factor in public_factors]
    subgroup_indices = [
        index
        for index, factor in enumerate(public_factors, start=1)
        if is_subgroup(factor)
    ]
    normalization = renormalization_audit(public_factors)
    independent = exhaustive_exact_cover_search(row)
    independent_factors = independent.pop("solutions")
    independent["translator_words"] = sorted(
        [word(value) for value in sorted(factor)]
        for factor in independent_factors
    )
    inventory_match = set(independent_factors) == set(public_factors)
    factor_to_index = {factor: index for index, factor in enumerate(public_factors, start=1)}
    stabilizer_gm = left_setwise_stabilizer(stabilizer)
    stabilizer_a = left_setwise_stabilizer(public_a)
    orbit_gm = left_translation_orbit(stabilizer)
    orbit_a = left_translation_orbit(public_a)
    normalized_gm = frozenset(factor for factor in orbit_gm if IDENTITY in factor)
    normalized_a = frozenset(factor for factor in orbit_a if IDENTITY in factor)
    normalized_sections_exhaust = normalized_gm | normalized_a == frozenset(public_factors)
    a_renormalization_multiplicity = Counter(
        factor_to_index[
            frozenset(multiply(inverse(translator), item) for item in public_a)
        ]
        for translator in public_a
    )

    sigma = parse_word(data["transport"]["sigma"])
    omega = parse_word(data["transport"]["omega"])
    canonical_r037_row = linear_extensions(
        tuple(tuple(pair) for pair in data["canonical_inventory"]["r037"]["covers"])
    )
    transported_r037_row = frozenset(
        multiply(multiply(sigma, extension), omega)
        for extension in canonical_p038_row
    )
    canonical_r037_factors = [
        frozenset(parse_word(value) for value in solution["translator_words"])
        for solution in data["canonical_inventory"]["r037"]["solutions"]
    ]
    r037_factor_products = [
        exact_product(factor, canonical_r037_row) for factor in canonical_r037_factors
    ]
    transport_map = {
        int(source): int(target)
        for source, target in data["transport"]["p038_to_r037_solution_map"].items()
    }
    transport_checks = {
        str(source): conjugate_set(canonical_factors[source - 1], sigma)
        == canonical_r037_factors[target - 1]
        for source, target in sorted(transport_map.items())
    }

    public_matching_r037 = syntheme_action(sigma, matching)
    canonical_matching_p038 = syntheme_action(rho, matching)
    canonical_matching_r037 = syntheme_action(sigma, canonical_matching_p038)
    subgroup_wall_profile = coxeter_wall_profile(row, stabilizer)
    public_wall_profile = coxeter_wall_profile(row, public_a)
    length_additive = sum(
        inversion_length(multiply(group_element, extension))
        == inversion_length(group_element) + inversion_length(extension)
        for group_element in stabilizer
        for extension in row
    )

    checks: list[dict[str, object]] = []

    def check(name: str, passed: bool, observed: object) -> None:
        checks.append({"check": name, "pass": bool(passed), "observed": observed})

    check("S6 has order 720", len(PERMS) == expected["group_order"], len(PERMS))
    check("covers regenerate the locked public row", row == locked_row, len(row))
    check("the public row has 15 extensions", len(row) == expected["linear_extensions"], len(row))
    check("there are 15 synthemes", len(matching_set) == expected["synthemes"], len(matching_set))
    check("the inverse-image table is bijective", syntheme_images == matching_set, len(syntheme_images))
    check("M is the unique perfect matching of the cover graph", cover_graph_matchings == frozenset({matching}) and len(cover_graph_matchings) == expected["cover_graph_perfect_matchings"], [syntheme_word(item) for item in sorted(cover_graph_matchings)])
    check("the P038 poset has trivial automorphism group", poset_automorphisms == frozenset({IDENTITY}) and len(poset_automorphisms) == expected["poset_automorphism_order"], [word(item) for item in sorted(poset_automorphisms)])
    check("the matching stabilizer has order 48", len(stabilizer) == expected["stabilizer_order"], len(stabilizer))
    check("H and K regenerate with orders 8 and 6", len(subgroup_h) == structured["H_order"] == 8 and len(subgroup_k) == structured["K_order"] == 6, {"H": len(subgroup_h), "K": len(subgroup_k)})
    check("HK and H tau K are disjoint 24-element sets", len(product_hk) == structured["HK_size"] == 24 and len(product_htauk) == structured["HtauK_size"] == 24 and len(product_hk & product_htauk) == structured["HK_intersection_size"] == 0, {"HK": len(product_hk), "HtauK": len(product_htauk), "intersection": len(product_hk & product_htauk)})
    check("the structured formula regenerates locked A_public", generated_a == public_a, len(generated_a & public_a))
    check("the subgroup orbit is exact", subgroup_product["exact"], subgroup_product)
    check("the public orbit is exact", public_product["exact"], public_product)
    check("A_public is not a subgroup", not is_subgroup(public_a), is_subgroup(public_a))
    check(
        "the locked closure witness is correct",
        closure_left in public_a
        and closure_right in public_a
        and word(closure_product) == closure["product"]
        and closure_product not in public_a,
        [closure["left"], closure["right"], word(closure_product)],
    )
    check(
        "the two public orbits intersect in 24 elements",
        len(stabilizer & public_a) == expected["factor_intersection"],
        len(stabilizer & public_a),
    )
    check("rho sends the public row to the canonical row", relabeled_public_row == canonical_p038_row, len(relabeled_public_row & canonical_p038_row))
    check("all seven transported public factors are exact", all(item["exact"] for item in factor_products), [item["distinct"] for item in factor_products])
    check("solution 3 is the unique subgroup", subgroup_indices == expected["subgroup_solution_indices"], subgroup_indices)
    check("solution 3 is G_M", public_factors[2] == stabilizer, len(public_factors[2] & stabilizer))
    check("solution 5 is A_public", public_factors[4] == public_a, len(public_factors[4] & public_a))
    check("the independent search is uncapped and complete", independent["status"] == expected["independent_search_status"], independent["status"])
    check("the independent search visits 1253 nodes", independent["nodes"] == expected["independent_search_nodes"], independent["nodes"])
    check("the independent search finds seven factors", independent["solution_count"] == expected["normalized_factor_count"], independent["solution_count"])
    check("the independent inventory matches 7/7", inventory_match, inventory_match)
    check("all 336 renormalizations remain in the inventory", normalization["matched"] == normalization["transitions"] == expected["renormalization_transitions"], normalization)
    check("the renormalization components are 1+6", normalization["components"] == expected["renormalization_components"], normalization["components"])
    check("the left stabilizers have orders 48 and 8", len(stabilizer_gm) == expected["left_stabilizer_orders"]["G_M"] == 48 and len(stabilizer_a) == expected["left_stabilizer_orders"]["A_public"] == 8, {"G_M": len(stabilizer_gm), "A_public": len(stabilizer_a)})
    check("the left stabilizer of A_public is exactly H", stabilizer_a == subgroup_h, len(stabilizer_a & subgroup_h))
    check("the two translation orbits have sizes 15 and 90", len(orbit_gm) == expected["translation_orbit_sizes"]["G_M"] == 15 and len(orbit_a) == expected["translation_orbit_sizes"]["A_public"] == 90, {"G_M": len(orbit_gm), "A_public": len(orbit_a)})
    check("the two translation orbits are disjoint and contain 105 factors", orbit_gm.isdisjoint(orbit_a) and len(orbit_gm | orbit_a) == expected["exact_factor_total"] == 105, len(orbit_gm | orbit_a))
    check("the normalized sections of the two orbits exhaust all seven factors", normalized_sections_exhaust and {factor_to_index[item] for item in normalized_gm} == {3} and {factor_to_index[item] for item in normalized_a} == {1, 2, 4, 5, 6, 7}, {"G_M": sorted(factor_to_index[item] for item in normalized_gm), "A_public": sorted(factor_to_index[item] for item in normalized_a)})
    check("each non-subgroup normalized representative occurs eight times", dict(sorted(a_renormalization_multiplicity.items())) == {1: 8, 2: 8, 4: 8, 5: 8, 6: 8, 7: 8}, dict(sorted(a_renormalization_multiplicity.items())))
    check("sigma and omega transport the canonical P038 row to R037", transported_r037_row == canonical_r037_row, len(transported_r037_row & canonical_r037_row))
    check("all seven canonical R037 factors are exact", all(item["exact"] for item in r037_factor_products), [item["distinct"] for item in r037_factor_products])
    check("sigma transports all seven P038 factors to R037", all(transport_checks.values()), transport_checks)
    check("sigma transports subgroup solution 3 to R037 solution 1", transport_map[3] == 1 and transport_checks["3"], {"source": 3, "target": transport_map[3]})
    check("only 51 of 720 subgroup-row pairs are length-additive", length_additive == expected["length_additive_pairs"] and len(stabilizer) * len(row) == expected["total_pairs"], f"{length_additive}/{len(stabilizer) * len(row)}")
    check("the public-orbit Coxeter wall profile matches the S5 certificate", all(public_wall_profile[key] == value for key, value in expected["wall_profile"].items()), public_wall_profile)
    check(
        "the complete block-graph profiles distinguish the two orbits",
        subgroup_wall_profile["block_adjacency_edges"] == expected["block_graph_profiles"]["G_M"]["edges"]
        and subgroup_wall_profile["block_degree_profile"] == expected["block_graph_profiles"]["G_M"]["degree_profile"]
        and subgroup_wall_profile["block_triangles"] == expected["block_graph_profiles"]["G_M"]["triangles"]
        and public_wall_profile["block_adjacency_edges"] == expected["block_graph_profiles"]["A_public"]["edges"]
        and public_wall_profile["block_degree_profile"] == expected["block_graph_profiles"]["A_public"]["degree_profile"]
        and public_wall_profile["block_triangles"] == expected["block_graph_profiles"]["A_public"]["triangles"]
        and subgroup_wall_profile["cross_block_edges"]
        == public_wall_profile["cross_block_edges"]
        == 696,
        {"G_M": subgroup_wall_profile, "A_public": public_wall_profile},
    )

    factor_inventory = []
    for index, factor in enumerate(public_factors, start=1):
        factor_words = sorted(word(item) for item in factor)
        factor_inventory.append(
            {
                "index": index,
                "is_subgroup": is_subgroup(factor),
                "component": "singleton" if index == 3 else "six-element",
                "identification": "G_M" if index == 3 else ("A_public" if index == 5 else None),
                "sha256": hashlib.sha256(("\n".join(factor_words) + "\n").encode("ascii")).hexdigest(),
            }
        )

    result = {
        "artifact": "S6_EXACT_LEFT_FACTOR_REPLAY_RESULT",
        "artifact_version": "2.0",
        "input": {"path": data_path.name, "sha256": file_digest(data_path)},
        "conventions": data["conventions"],
        "syntheme_bijection": syntheme_rows,
        "factor_representatives": {
            "G_M": subgroup_product,
            "A_public": public_product,
            "intersection": len(stabilizer & public_a),
            "structured_A_public": {
                "H_order": len(subgroup_h),
                "K_order": len(subgroup_k),
                "HK_size": len(product_hk),
                "HtauK_size": len(product_htauk),
                "intersection": len(product_hk & product_htauk),
                "regenerates_locked_factor": generated_a == public_a,
                "left_stabilizer_is_H": stabilizer_a == subgroup_h,
            },
        },
        "classification": {
            "independent_search": independent,
            "source_inventory_match": inventory_match,
            "factor_inventory": factor_inventory,
            "renormalization": normalization,
            "global_translation_orbits": {
                "factor_total": len(orbit_gm | orbit_a),
                "orbit_count": 2,
                "G_M": {
                    "left_stabilizer_order": len(stabilizer_gm),
                    "orbit_size": len(orbit_gm),
                    "normalized_solution_indices": sorted(factor_to_index[item] for item in normalized_gm),
                },
                "A_public": {
                    "left_stabilizer_order": len(stabilizer_a),
                    "orbit_size": len(orbit_a),
                    "normalized_solution_indices": sorted(factor_to_index[item] for item in normalized_a),
                    "renormalization_multiplicity": {str(key): value for key, value in sorted(a_renormalization_multiplicity.items())},
                },
            },
        },
        "transport": {
            "row_rule": data["transport"]["linear_extension_rule"],
            "row_transport_exact": transported_r037_row == canonical_r037_row,
            "solution_map": {str(key): value for key, value in sorted(transport_map.items())},
            "all_exact": all(transport_checks.values()),
            "gauges": {
                "public_p038": syntheme_word(matching),
                "canonical_p038": syntheme_word(canonical_matching_p038),
                "sigma_image_public_p038": syntheme_word(public_matching_r037),
                "canonical_r037": syntheme_word(canonical_matching_r037),
            },
        },
        "coxeter_boundary": {
            "length_additive_pairs": length_additive,
            "total_pairs": len(stabilizer) * len(row),
            "wall_profiles": {
                "G_M": subgroup_wall_profile,
                "A_public": public_wall_profile,
            },
        },
        "validation": {
            "passed": sum(item["pass"] for item in checks),
            "total": len(checks),
            "overall_pass": all(item["pass"] for item in checks),
            "checks": checks,
        },
    }
    result["payload_sha256"] = canonical_digest(result)
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    here = Path(__file__).resolve().parent
    parser.add_argument("--data", type=Path, default=here.parent / "data/fixed_row_data.json")
    parser.add_argument("--json-out", type=Path, default=here.parent / "artifacts/replay_result.json")
    parser.add_argument(
        "--verify",
        action="store_true",
        help="recompute and compare with --json-out without writing",
    )
    args = parser.parse_args()
    result = build_replay(args.data.resolve())
    serialized = json.dumps(result, indent=2, sort_keys=True, ensure_ascii=True) + "\n"
    output_path = args.json_out.resolve()
    if args.verify:
        if not output_path.is_file():
            print(f"missing replay artifact: {output_path}", file=sys.stderr)
            return 2
        if output_path.read_text(encoding="utf-8") != serialized:
            print(f"replay artifact mismatch: {output_path}", file=sys.stderr)
            return 2
    else:
        output_path.write_text(serialized, encoding="utf-8", newline="\n")
    validation = result["validation"]
    search = result["classification"]["independent_search"]
    global_orbits = result["classification"]["global_translation_orbits"]
    print(
        f"validation={validation['passed']}/{validation['total']} "
        f"search={search['solution_count']} solutions/{search['nodes']} nodes "
        f"global={global_orbits['factor_total']} factors/"
        f"{global_orbits['orbit_count']} orbits "
        f"payload_sha256={result['payload_sha256']}"
    )
    return 0 if validation["overall_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
