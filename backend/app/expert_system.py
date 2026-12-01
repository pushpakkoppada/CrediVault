"""Small transparent forward-chaining engine for CrediVault review facts."""
from dataclasses import dataclass
from typing import Any, Literal


@dataclass(frozen=True)
class Rule:
    rule_id: str
    title: str
    conditions: tuple[tuple[str, Any], ...]
    conclusion_key: str
    conclusion_value: Any
    priority: int
    explanation: str
    phase: Literal["derive", "recommendation"] = "derive"

    @property
    def specificity(self) -> int:
        return len(self.conditions)

    def matches(self, facts: dict[str, Any]) -> bool:
        return all(facts.get(key) == value for key, value in self.conditions)


def forward_chain(initial_facts: dict[str, Any], rules: tuple[Rule, ...]) -> dict[str, Any]:
    """Apply derived facts until stable, then resolve one recommendation rule.

    Rules that write the same fact are ranked by priority, then specificity, then
    rule ID for a stable tie-break. Recommendation rules run after derivation so
    a fallback cannot pre-empt a more specific conclusion.
    """
    facts = dict(initial_facts)
    fired: list[Rule] = []
    resolved_keys: set[str] = set()
    derive_rules = tuple(rule for rule in rules if rule.phase == "derive")

    while True:
        matching = [
            rule for rule in derive_rules
            if rule.conclusion_key not in resolved_keys and rule.matches(facts)
        ]
        if not matching:
            break
        by_key: dict[str, list[Rule]] = {}
        for rule in matching:
            by_key.setdefault(rule.conclusion_key, []).append(rule)
        winners = [
            sorted(group, key=lambda rule: (-rule.priority, -rule.specificity, rule.rule_id))[0]
            for group in by_key.values()
        ]
        for rule in sorted(winners, key=lambda item: item.rule_id):
            facts[rule.conclusion_key] = rule.conclusion_value
            resolved_keys.add(rule.conclusion_key)
            fired.append(rule)

    candidates = [
        rule for rule in rules
        if rule.phase == "recommendation" and rule.matches(facts)
    ]
    if candidates:
        winner = sorted(
            candidates,
            key=lambda rule: (-rule.priority, -rule.specificity, rule.rule_id),
        )[0]
        facts[winner.conclusion_key] = winner.conclusion_value
        fired.append(winner)
    return {"facts": facts, "fired_rules": fired}
