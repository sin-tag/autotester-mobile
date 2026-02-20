"""Resolves test case execution order using topological sort.

Link types and semantics:
- depends_on: A depends_on B → B runs before A
- prerequisite_for: A prerequisite_for B → A runs before B
- blocks: If A blocks B and A fails, B is skipped
- related: Informational only, no ordering constraint
"""

from collections import defaultdict, deque

from app.models.test_case import LinkType, TestCaseLink


class CyclicDependencyError(Exception):
    pass


class DependencyResolver:
    def resolve(
        self,
        test_case_ids: list[str],
        all_links: dict[str, list[TestCaseLink]],
    ) -> tuple[list[str], dict[str, set[str]]]:
        """Resolve execution order via Kahn's topological sort.

        Returns:
            ordered_ids: Topologically sorted execution order
            block_map: {blocker_id: set of ids to skip if blocker fails}
        """
        id_set = set(test_case_ids)
        graph: dict[str, list[str]] = defaultdict(list)
        in_degree: dict[str, int] = defaultdict(int)
        block_map: dict[str, set[str]] = defaultdict(set)

        # Initialize in-degree for all nodes
        for tc_id in test_case_ids:
            in_degree.setdefault(tc_id, 0)

        for tc_id in test_case_ids:
            for link in all_links.get(tc_id, []):
                if link.target_id not in id_set:
                    continue

                if link.link_type == LinkType.DEPENDS_ON:
                    # tc_id depends on target → target must run first
                    graph[link.target_id].append(tc_id)
                    in_degree[tc_id] += 1
                elif link.link_type == LinkType.PREREQUISITE_FOR:
                    # tc_id is prerequisite for target → tc_id runs first
                    graph[tc_id].append(link.target_id)
                    in_degree[link.target_id] += 1
                elif link.link_type == LinkType.BLOCKS:
                    block_map[tc_id].add(link.target_id)

        # Kahn's algorithm
        queue = deque(tc_id for tc_id in test_case_ids if in_degree[tc_id] == 0)
        ordered: list[str] = []

        while queue:
            node = queue.popleft()
            ordered.append(node)
            for neighbor in graph[node]:
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    queue.append(neighbor)

        if len(ordered) != len(test_case_ids):
            raise CyclicDependencyError(
                "Cyclic dependency detected among test cases. "
                f"Resolved {len(ordered)}/{len(test_case_ids)} cases."
            )

        return ordered, dict(block_map)
