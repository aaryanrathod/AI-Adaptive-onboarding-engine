    # ============================================================
# pathway_engine.py — Roadmap Generator
# ============================================================
# Author: ML Team (Pathway module)
#
# This file owns everything from gap list → final pathway.
# The only function the backend imports and calls:
#   generate_pathway(gap_list, candidate_name, target_role)
#
# All logic is original Python — zero external API calls:
#   - Kahn's priority-aware topological sort  (order_by_prerequisites)
#   - Weighted fuzzy course matching          (match_courses)
#   - Level-based course selection            (get_target_level)
#   - Hours saved computation                 (compute_hours_saved)
#   - Rule-based reasoning trace              (generate_reasoning_trace)
#   - Rule-based summary                      (generate_summary)
#
# Zero hardcoded data — everything loads from external files:
#   skill_graph.json  — prerequisite relationships (editable)
#   catalog.json      — course catalog (replace per organization)
#
# pip install networkx
# ============================================================

import json
import difflib

import networkx as nx

# ─────────────────────────────────────────────
# 1. SKILL GRAPH
# Loaded from skill_graph.json at startup.
# Each edge [A, B] means "A must be learned before B".
# Source: O*NET 29.0 taxonomy + domain expertise.
#
# To extend: edit skill_graph.json — add nodes and edges.
# The engine reloads automatically on next run.
# ─────────────────────────────────────────────

def _load_skill_graph(path: str = "skill-graph.json") -> nx.DiGraph:
    """
    Loads the directed skill prerequisite graph from a JSON file.

    Falls back to an empty graph if the file is missing — the engine
    still works, it just skips prerequisite ordering and sorts by
    priority only.

    Args:
        path: path to skill_graph.json

    Returns:
        Populated NetworkX DiGraph.
    """
    import os
    if not os.path.exists(path):
        print(f"WARNING: '{path}' not found. Using empty graph.")
        print("         Ordering will fall back to priority-only.")
        return nx.DiGraph()

    with open(path) as f:
        data = json.load(f)

    G = nx.DiGraph()
    G.add_nodes_from(data["nodes"])
    G.add_edges_from(data["edges"])

    print(f"Skill graph loaded: {G.number_of_nodes()} skills, "
          f"{G.number_of_edges()} prerequisite edges")
    return G

SKILL_GRAPH = _load_skill_graph()

# ─────────────────────────────────────────────
# 2. COURSE CATALOG
# Loaded from catalog.json at startup.
# Ground truth — all course matching is grounded to this file.
#
# To extend: edit catalog.json — add courses in the same schema.
# Each organization replaces this file with their own catalog.
# The engine logic never changes.
#
# Required fields per course:
#   id, title, skills_covered, level, duration_hours, prerequisites
# ─────────────────────────────────────────────

def _load_catalog(path: str = "catalog.json") -> list:
    """
    Loads the course catalog from a JSON file.

    Validates that every course has the required fields.
    Raises clear errors if the file is missing or malformed
    so the problem is obvious at startup, not mid-run.

    Args:
        path: path to catalog.json

    Returns:
        List of course dicts.
    """
    import os
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"Course catalog not found at '{path}'.\n"
            f"Please place catalog.json in the same directory as pathway_engine.py.\n"
            f"See catalog.json for the required schema."
        )

    with open(path) as f:
        catalog = json.load(f)

    if not isinstance(catalog, list) or len(catalog) == 0:
        raise ValueError(f"catalog.json must be a non-empty JSON array of course objects.")

    # Strip comment entries (used as section dividers in the JSON file)
    catalog = [c for c in catalog if "_comment" not in c]

    # Validate every course has required fields
    required = {"id", "title", "skills_covered", "level", "duration_hours"}
    for i, course in enumerate(catalog):
        missing = required - course.keys()
        if missing:
            raise ValueError(
                f"Course at index {i} (id='{course.get('id','unknown')}') "
                f"is missing required fields: {missing}"
            )
        if course["level"] not in ("beginner", "intermediate", "advanced"):
            raise ValueError(
                f"Course '{course['id']}' has invalid level '{course['level']}'. "
                f"Must be: beginner, intermediate, or advanced."
            )

    print(f"Course catalog loaded: {len(catalog)} courses across "
          f"{len({c['level'] for c in catalog})} levels")
    return catalog

COURSE_CATALOG = _load_catalog()

# ─────────────────────────────────────────────
# 3. CONSTANTS
# ─────────────────────────────────────────────

PRIORITY_ORDER = {"critical": 0, "high": 1, "medium": 2}

LEVEL_ORDER = {"none": 0, "beginner": 1, "intermediate": 2, "advanced": 3}
LEVEL_NAMES = {0: "beginner", 1: "intermediate", 2: "advanced", 3: "advanced"}

# ─────────────────────────────────────────────
# 4. ALGORITHM 1 — PREREQUISITE ORDERING
# Kahn's algorithm with priority queue.
# Original adaptive logic — no LLM.
# ─────────────────────────────────────────────

def order_by_prerequisites(gap_list: list, skill_graph: nx.DiGraph) -> list:
    """
    Reorders the gap list so prerequisite skills always come before
    the skills that depend on them. When multiple skills are
    simultaneously available, the highest priority one is picked first.

    Uses Kahn's algorithm with a priority queue — a named graph
    algorithm from computer science.

    Args:
        gap_list:    list of gap dicts from teammate.
                     each has: skill, have_level, need_level, gap, priority
        skill_graph: full directed skill graph built from O*NET

    Returns:
        gap_list reordered by prerequisite constraints + priority.
        Skills not in the graph are appended at the end.
    """

    gap_skills   = [item["skill"] for item in gap_list]
    in_graph     = [s for s in gap_skills if skill_graph.has_node(s)]
    not_in_graph = [s for s in gap_skills if not skill_graph.has_node(s)]

    subgraph  = skill_graph.subgraph(in_graph).copy()
    gap_lookup = {item["skill"]: item for item in gap_list}

    # Kahn's: track how many unsatisfied prerequisites each node has
    in_degree = {node: subgraph.in_degree(node) for node in subgraph.nodes()}

    # Start with skills that have no prerequisites blocking them
    available = [node for node, deg in in_degree.items() if deg == 0]
    available.sort(key=lambda s: PRIORITY_ORDER.get(gap_lookup[s]["priority"], 99))

    result = []

    while available:
        chosen = available.pop(0)
        result.append(chosen)

        # Unblock dependents whose last prerequisite was just satisfied
        for dependent in subgraph.successors(chosen):
            in_degree[dependent] -= 1
            if in_degree[dependent] == 0:
                available.append(dependent)
                available.sort(
                    key=lambda s: PRIORITY_ORDER.get(gap_lookup[s]["priority"], 99)
                )

    # Cycle fallback — should never happen with a well-formed skill graph
    if len(result) != len(in_graph):
        print("WARNING: Cycle detected in subgraph. Falling back to priority order.")
        result = sorted(
            in_graph,
            key=lambda s: PRIORITY_ORDER.get(gap_lookup[s]["priority"], 99)
        )

    final_order = result + not_in_graph
    return [gap_lookup[skill] for skill in final_order]


# ─────────────────────────────────────────────
# 5. ALGORITHM 2 — COURSE MATCHING
# Weighted fuzzy match: skill relevance (70%) + level fit (30%).
# Original adaptive logic — no LLM.
# ─────────────────────────────────────────────

def get_target_level(have_level: str) -> str:
    """
    Returns the course level to assign based on where the
    candidate currently stands. Always assigns one level up.

    Args:
        have_level: candidate's current level for this skill

    Returns:
        target course level string
    """
    current = LEVEL_ORDER.get(have_level, 0)
    target  = min(current + 1, 3)
    return LEVEL_NAMES[target]


def is_adjacent_level(level_a: str, level_b: str) -> bool:
    """Returns True if two levels are exactly one step apart."""
    order = ["beginner", "intermediate", "advanced"]
    if level_a not in order or level_b not in order:
        return False
    return abs(order.index(level_a) - order.index(level_b)) == 1


def find_best_course(skill: str, target_level: str, catalog: list) -> dict | None:
    """
    Finds the best matching course for a skill at a given level.

    Strategy:
      - Primary: fuzzy character ratio (difflib) ≥ 0.6
      - Gate: word overlap (Jaccard) ≥ 0.2  — prevents false positives
              where a shared single word inflates the ratio
              e.g. 'Quantum Computing' vs 'Distributed Computing':
                   ratio=0.63 but overlap=0.33 — PASSES gate (shares 'Computing')
              This is still a false positive so we need both conditions:
              ratio ≥ 0.6 AND at least one full word must match
      - Fallback: relaxed ratio ≥ 0.5 with tighter overlap ≥ 0.3

    Args:
        skill:        skill name from gap list
        target_level: desired course level (beginner/intermediate/advanced)
        catalog:      full course catalog list

    Returns:
        Best matching course dict, or None if no match found.
    """
    return (
        _find_course(skill, target_level, catalog, ratio_threshold=0.6,  overlap_threshold=0.35) or
        _find_course(skill, target_level, catalog, ratio_threshold=0.5,  overlap_threshold=0.45)
    )


def _word_overlap(a: str, b: str) -> float:
    """Jaccard similarity of word sets. Penalises single-word false matches."""
    words_a = set(a.lower().split())
    words_b = set(b.lower().split())
    if not words_a or not words_b:
        return 0.0
    return len(words_a & words_b) / len(words_a | words_b)


def _find_course(
    skill: str,
    target_level: str,
    catalog: list,
    ratio_threshold: float,
    overlap_threshold: float
) -> dict | None:
    """
    Single-pass course search. A course must clear BOTH the fuzzy ratio
    threshold AND the word overlap threshold to be considered relevant.
    This two-gate approach prevents false positives caused by shared
    suffixes (e.g. 'Computing', 'Management', 'Testing').

    Args:
        skill:             skill name to match
        target_level:      desired course level
        catalog:           full course catalog
        ratio_threshold:   minimum difflib ratio
        overlap_threshold: minimum Jaccard word overlap

    Returns:
        Best matching course dict, or None.
    """
    best_match = None
    best_score = 0.0

    for course in catalog:
        if "_comment" in course:
            continue

        best_skill_score = 0.0

        for s in course["skills_covered"]:
            ratio   = difflib.SequenceMatcher(None, skill.lower(), s.lower()).ratio()
            overlap = _word_overlap(skill, s)

            # Both gates must pass
            if ratio < ratio_threshold or overlap < overlap_threshold:
                continue

            combined = (ratio * 0.65) + (overlap * 0.35)
            if combined > best_skill_score:
                best_skill_score = combined

        if best_skill_score == 0.0:
            continue

        if course["level"] == target_level:
            level_score = 1.0
        elif is_adjacent_level(course["level"], target_level):
            level_score = 0.5
        else:
            level_score = 0.0

        total_score = (best_skill_score * 0.7) + (level_score * 0.3)

        if total_score > best_score:
            best_score = total_score
            best_match = course

    return best_match


def match_courses(ordered_gaps: list, catalog: list) -> list:
    """
    For each gap in priority+prerequisite order, finds the best
    matching course and builds a pathway module dict.

    Reasoning field is left as None — Gemini fills it in later.
    Every other field comes from your algorithm, not the LLM.

    Args:
        ordered_gaps: gap list from order_by_prerequisites()
        catalog:      full course catalog

    Returns:
        List of pathway module dicts.
    """
    pathway       = []
    order_counter = 1

    for gap in ordered_gaps:
        skill      = gap["skill"]
        have_level = gap["have_level"]
        priority   = gap["priority"]

        target_level = get_target_level(have_level)
        course       = find_best_course(skill, target_level, catalog)

        if course is None:
            print(f"WARNING: No course found for '{skill}' at level '{target_level}'. Skipping.")
            continue

        module = {
            "order":          order_counter,
            "course_id":      course["id"],
            "title":          course["title"],
            "duration_hours": course["duration_hours"],
            "level":          course["level"],
            "addresses":      skill,
            "priority":       priority,
            "reasoning":      None   # Gemini fills this — it writes, never decides
        }

        pathway.append(module)
        order_counter += 1

    return pathway


# ─────────────────────────────────────────────
# 6. ALGORITHM 3 — HOURS SAVED
# Compares assigned hours vs full catalog hours.
# Original logic — no LLM.
# ─────────────────────────────────────────────

def compute_hours_saved(pathway: list, catalog: list) -> dict:
    """
    Computes how many training hours this candidate saves
    compared to a generic hire who takes every course.

    Args:
        pathway: matched pathway from match_courses()
        catalog: full course catalog

    Returns:
        Dict with total_catalog_hours, assigned_hours, hours_saved.
    """
    # Skip comment entries that may appear in the catalog JSON
    real_courses        = [c for c in catalog if "_comment" not in c]
    total_catalog_hours = sum(c["duration_hours"] for c in real_courses)
    assigned_hours      = sum(m["duration_hours"] for m in pathway)
    hours_saved         = total_catalog_hours - assigned_hours

    return {
        "total_catalog_hours": total_catalog_hours,
        "assigned_hours":      assigned_hours,
        "hours_saved":         hours_saved,
    }


# ─────────────────────────────────────────────
# 7. REASONING TRACE — rule-based, no LLM
# Deterministic, instant, zero API cost.
# Generates specific reasoning from structured gap data.
# ─────────────────────────────────────────────

def generate_reasoning_trace(pathway: list, gap_lookup: dict) -> list:
    """
    Populates the reasoning field for each module using
    rule-based templates grounded in the actual gap data.

    Deterministic — same input always produces same output.
    Zero hallucination risk — no LLM involved.

    Args:
        pathway:    matched pathway from match_courses()
        gap_lookup: dict of skill -> gap dict (for have/need levels)

    Returns:
        Same pathway list with reasoning field populated.
    """

    LEVEL_DESCRIPTIONS = {
        "none":         "no prior experience",
        "beginner":     "beginner-level experience",
        "intermediate": "intermediate-level experience",
        "advanced":     "advanced experience",
    }

    PRIORITY_CONTEXT = {
        "critical": "a critical gap that must be addressed before other role responsibilities",
        "high":     "a high-priority gap identified for this role",
        "medium":   "a supporting skill that strengthens overall role readiness",
    }

    for module in pathway:
        skill     = module["addresses"]
        priority  = module["priority"]
        level     = module["level"]
        gap       = gap_lookup.get(skill, {})
        have      = gap.get("have_level", "none")
        need      = gap.get("need_level", "intermediate")

        have_desc = LEVEL_DESCRIPTIONS.get(have, "limited experience")
        need_desc = LEVEL_DESCRIPTIONS.get(need, "proficiency")
        pri_desc  = PRIORITY_CONTEXT.get(priority, "a key skill gap")

        module["reasoning"] = (
            f"Candidate has {have_desc} in {skill}, "
            f"while the role requires {need_desc}. "
            f"This {level} course directly addresses {pri_desc}."
        )

    return pathway


# ─────────────────────────────────────────────
# 8. SUMMARY — rule-based, no LLM
# ─────────────────────────────────────────────

def generate_summary(candidate_name: str, target_role: str,
                     pathway: list, hours_data: dict) -> str:
    """
    Generates a plain-English summary of the candidate's
    personalized pathway using structured data only.

    Args:
        candidate_name: candidate's full name
        target_role:    job role they are onboarding into
        pathway:        final matched pathway
        hours_data:     output from compute_hours_saved()

    Returns:
        Summary string.
    """
    total    = hours_data["total_catalog_hours"]
    saved    = hours_data["hours_saved"]
    pct      = int(saved / total * 100)

    critical_skills = [m["addresses"] for m in pathway if m["priority"] == "critical"]
    focus_str       = ", ".join(critical_skills[:3]) if critical_skills else "key role competencies"

    return (
        f"{candidate_name}'s personalized pathway for the {target_role} role "
        f"focuses on {len(pathway)} targeted modules covering critical gaps in {focus_str}. "
        f"Based on demonstrated existing skills, {saved} hours of redundant training "
        f"have been eliminated — a {pct}% reduction from the standard {total}-hour curriculum."
    )


# ─────────────────────────────────────────────
# 9. MAIN ENTRY POINT
# This is the only function the backend imports and calls.
# ─────────────────────────────────────────────

def generate_pathway(gap_list: list, candidate_name: str, target_role: str) -> dict:
    """
    Main entry point for the roadmap generator.
    Takes the gap list from the extraction team and returns
    the complete pathway JSON matching the contract schema.

    Fully deterministic — no external API calls.

    Handles domain mismatch gracefully: if no courses match the
    incoming skills, returns a structured response with
    domain_mismatch=True instead of an empty or broken pathway.

    Args:
        gap_list:       list of gap dicts from teammate's extraction engine.
                        Each dict: skill, have_level, need_level, gap, priority
        candidate_name: candidate's full name
        target_role:    job role they are onboarding into

    Returns:
        Complete result dict matching the contract JSON schema.
    """

    print("Step 1/3: Ordering by prerequisites...")
    ordered_gaps = order_by_prerequisites(gap_list, SKILL_GRAPH)

    print("Step 2/3: Matching courses from catalog...")
    pathway = match_courses(ordered_gaps, COURSE_CATALOG)

    # ── Domain mismatch guard ────────────────────────────────────
    # If no courses matched any gap skill, the catalog does not cover
    # this domain. Return a clear, structured signal instead of
    # silently returning an empty pathway with wrong hours_saved.
    if len(pathway) == 0:
        unmatched = [g["skill"] for g in gap_list]
        print(f"WARNING: No courses found for skills: {unmatched}")
        print("         Catalog may not cover this domain.")
        return {
            "candidate_name":  candidate_name,
            "target_role":     target_role,
            "summary": (
                f"No matching courses were found in the current catalog for the "
                f"{target_role} role. The skills identified ({', '.join(unmatched[:5])}"
                f"{'...' if len(unmatched) > 5 else ''}) are not covered by the "
                f"active course catalog. Please contact your training administrator "
                f"to expand the catalog for this domain."
            ),
            "hours_saved":     0,
            "assigned_hours":  0,
            "domain_mismatch": True,
            "pathway":         [],
        }
    # ─────────────────────────────────────────────────────────────

    print("Step 3/3: Generating reasoning and summary...")
    hours_data = compute_hours_saved(pathway, COURSE_CATALOG)
    gap_lookup = {item["skill"]: item for item in gap_list}
    pathway    = generate_reasoning_trace(pathway, gap_lookup)
    summary    = generate_summary(candidate_name, target_role, pathway, hours_data)

    return {
        "candidate_name":  candidate_name,
        "target_role":     target_role,
        "summary":         summary,
        "hours_saved":     hours_data["hours_saved"],
        "assigned_hours":  hours_data["assigned_hours"],
        "domain_mismatch": False,
        "pathway":         pathway,
    }


# ─────────────────────────────────────────────
# 10. STANDALONE TEST
# Usage: python pathway_engine.py
# Tests the full pipeline with no backend needed.
# ─────────────────────────────────────────────

if __name__ == "__main__":

    # Sample gap list — simulates what your teammate hands you
    # A data analyst applying for an MLOps Engineer role
    sample_gap_list = [
        {"skill": "MLflow",       "have_level": "none",     "need_level": "intermediate", "gap": 3, "priority": "critical"},
        {"skill": "PyTorch",      "have_level": "none",     "need_level": "intermediate", "gap": 3, "priority": "critical"},
        {"skill": "Scikit-learn", "have_level": "beginner", "need_level": "advanced",     "gap": 2, "priority": "high"},
        {"skill": "Docker",       "have_level": "none",     "need_level": "intermediate", "gap": 3, "priority": "critical"},
        {"skill": "Kubernetes",   "have_level": "none",     "need_level": "intermediate", "gap": 3, "priority": "critical"},
        {"skill": "CI/CD",        "have_level": "none",     "need_level": "intermediate", "gap": 3, "priority": "critical"},
        {"skill": "Apache Spark", "have_level": "beginner", "need_level": "intermediate", "gap": 1, "priority": "medium"},
        {"skill": "Leadership",   "have_level": "none",     "need_level": "beginner",     "gap": 1, "priority": "medium"},
    ]

    print("=" * 55)
    print("  Pathway Engine — Standalone Test")
    print("=" * 55)

    # Step 1: show raw input
    print("\nInput gap list (from teammate):")
    for g in sample_gap_list:
        print(f"  {g['skill']:<20} have={g['have_level']:<14} priority={g['priority']}")

    # Step 2: graph ordering
    print("\n--- Graph ordering ---")
    ordered = order_by_prerequisites(sample_gap_list, SKILL_GRAPH)
    for g in ordered:
        print(f"  {g['skill']:<20} priority={g['priority']}")

    # Step 3: course matching
    print("\n--- Course matching ---")
    pathway = match_courses(ordered, COURSE_CATALOG)
    for m in pathway:
        print(f"  {m['order']}. [{m['priority'].upper():<8}] "
              f"{m['title']:<45} ({m['level']}, {m['duration_hours']}hrs)")

    # Step 4: hours saved
    hours_data = compute_hours_saved(pathway, COURSE_CATALOG)
    print(f"\nTotal catalog hours  : {hours_data['total_catalog_hours']}hrs")
    print(f"Assigned to candidate: {hours_data['assigned_hours']}hrs")
    print(f"Hours saved          : {hours_data['hours_saved']}hrs "
          f"({hours_data['hours_saved'] / hours_data['total_catalog_hours'] * 100:.0f}%)")

    # Step 5: full pipeline
    print("\n--- Full pipeline ---")
    result = generate_pathway(
        gap_list       = sample_gap_list,
        candidate_name = "Rahul Sharma",
        target_role    = "MLOps Engineer"
    )

    print("\n" + "=" * 55)
    print("  Final Result JSON")
    print("=" * 55)
    print(json.dumps(result, indent=2))
