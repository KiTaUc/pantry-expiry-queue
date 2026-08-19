"""Локальный планировщик продуктов по срокам хранения."""
from __future__ import annotations
import argparse, json
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path
from typing import Any

class ValidationError(ValueError): pass
@dataclass(frozen=True)
class Item: id: str; name: str; category: str; quantity: float; unit: str; expires_on: date
def text(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip(): raise ValidationError(f"Поле «{field}» должно быть непустой строкой.")
    return value.strip()
def number(value: Any, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0: raise ValidationError(f"Поле «{field}» должно быть положительным числом.")
    return float(value)
def day(value: Any, field: str) -> date:
    try: return date.fromisoformat(text(value, field))
    except ValueError as error: raise ValidationError(f"Поле «{field}» должно иметь формат ГГГГ-ММ-ДД.") from error
def parse(payload: dict[str, Any]) -> list[Item]:
    rows = payload.get("items")
    if not isinstance(rows, list): raise ValidationError("Файл должен содержать массив «items».")
    result, ids = [], set()
    for row in rows:
        if not isinstance(row, dict): raise ValidationError("Каждая позиция должна быть объектом.")
        ident = text(row.get("id"), "id")
        if ident in ids: raise ValidationError(f"Идентификатор «{ident}» указан дважды.")
        ids.add(ident); result.append(Item(ident, text(row.get("name"), "name"), text(row.get("category"), "category"), number(row.get("quantity"), "quantity"), text(row.get("unit"), "unit"), day(row.get("expires_on"), "expires_on")))
    return result
def read(path: str | Path) -> list[Item]:
    try: payload = json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError as error: raise ValidationError(f"Файл не найден: {path}") from error
    except json.JSONDecodeError as error: raise ValidationError(f"Некорректный JSON: {error.msg}") from error
    if not isinstance(payload, dict): raise ValidationError("Корневой элемент должен быть объектом.")
    return parse(payload)
def analyze(items: list[Item], as_of: str | None = None, horizon: int = 5) -> dict[str, Any]:
    if horizon < 0: raise ValidationError("horizon не может быть отрицательным.")
    today = day(as_of, "as_of") if as_of else date.today(); rows = []
    for item in items:
        days = (item.expires_on - today).days
        state = "expired" if days < 0 else "use_soon" if days <= horizon else "ok"
        rows.append({**asdict(item), "expires_on": item.expires_on.isoformat(), "days_remaining": days, "state": state})
    rows.sort(key=lambda row: (row["state"] == "ok", row["days_remaining"], row["name"].casefold()))
    return {"as_of": today.isoformat(), "horizon_days": horizon, "summary": {"items": len(rows), "expired": sum(row["state"] == "expired" for row in rows), "use_soon": sum(row["state"] == "use_soon" for row in rows)}, "items": rows}
def markdown(report: dict[str, Any]) -> str:
    labels = {"expired": "просрочено", "use_soon": "использовать скоро", "ok": "в запасе"}; s = report["summary"]
    lines = ["# Pantry Expiry Queue", "", f"Дата: **{report['as_of']}**. Горизонт: **{report['horizon_days']} дн.**", "", f"Просрочено: **{s['expired']}**. Использовать скоро: **{s['use_soon']}**.", "", "| Продукт | Категория | Количество | Годен до | Осталось, дн. | Статус |", "|---|---|---:|---|---:|---|"]
    for row in report["items"]: lines.append(f"| {row['name']} | {row['category']} | {row['quantity']:.2f} {row['unit']} | {row['expires_on']} | {row['days_remaining']} | {labels[row['state']]} |")
    return "\n".join(lines) + "\n"
def main() -> int:
    parser = argparse.ArgumentParser(description="Планирует использование продуктов по срокам хранения."); parser.add_argument("inventory"); parser.add_argument("--as-of"); parser.add_argument("--horizon", type=int, default=5); parser.add_argument("--format", choices=("markdown", "json"), default="markdown"); parser.add_argument("--output"); args = parser.parse_args()
    try: report = analyze(read(args.inventory), args.as_of, args.horizon)
    except ValidationError as error: parser.error(str(error))
    content = markdown(report) if args.format == "markdown" else json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output: Path(args.output).parent.mkdir(parents=True, exist_ok=True); Path(args.output).write_text(content, encoding="utf-8"); print(f"Отчёт сохранён: {args.output}")
    else: print(content, end="")
    return 0
if __name__ == "__main__": raise SystemExit(main())
