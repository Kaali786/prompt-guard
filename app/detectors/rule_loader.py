from dataclasses import dataclass
from pathlib import Path

import regex
import yaml

CONFIG_DIR = Path(__file__).resolve().parents[2] / "config"


class RuleError(ValueError):
    pass


@dataclass(frozen=True)
class Rule:
    id: str
    category: str
    weight: int
    description: str
    pattern: "regex.Pattern"
    positive: tuple
    negative: tuple


def load_categories(path: Path | None = None) -> set[str]:
    path = path or CONFIG_DIR / "taxonomy.yaml"
    return set(yaml.safe_load(path.read_text(encoding="utf-8"))["categories"])


def load_rules(path: Path | None = None, categories: set[str] | None = None) -> list[Rule]:
    path = path or CONFIG_DIR / "rules.yaml"
    categories = categories or load_categories()
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict) or "rules" not in raw:
        raise RuleError("rules file must contain a top-level 'rules' list")
    rules, seen = [], set()
    for i, r in enumerate(raw["rules"], 1):
        for key in ("id", "category", "weight", "description", "pattern", "positive", "negative"):
            if key not in r:
                raise RuleError(f"rule #{i}: missing field '{key}'")
        rid = r["id"]
        if rid in seen:
            raise RuleError(f"duplicate rule id {rid}")
        seen.add(rid)
        if r["category"] not in categories:
            raise RuleError(f"{rid}: unknown category {r['category']}")
        if not isinstance(r["weight"], int) or not 1 <= r["weight"] <= 100:
            raise RuleError(f"{rid}: weight must be an integer 1-100")
        if len(r["positive"]) < 2 or len(r["negative"]) < 2:
            raise RuleError(f"{rid}: needs >=2 positive and >=2 negative examples")
        try:
            pat = regex.compile(r["pattern"])
        except regex.error as exc:
            raise RuleError(f"{rid}: bad regex ({exc})") from exc
        rules.append(Rule(rid, r["category"], r["weight"], r["description"], pat,
                          tuple(r["positive"]), tuple(r["negative"])))
    return rules