"""
Генератор данных DEX — сохраняет метрики симуляции в JSON-файлы.
"""

import json
from pathlib import Path

from simulation import DEXFactorySimulation, STAGE_LABELS

DATA_DIR = Path(__file__).parent / "data"

MONITORING_FILE = DATA_DIR / "monitoring.json"
ANALYTICS_FILE = DATA_DIR / "analytics.json"
TABLES_FILE = DATA_DIR / "tables.json"
FACTORY_FILE = DATA_DIR / "factory.json"
HISTORY_FILE = DATA_DIR / "history.json"
STATE_FILE = DATA_DIR / "sim_state.json"


def ensure_data_dir():
    DATA_DIR.mkdir(exist_ok=True)


def _save_json(path: Path, payload: dict | list):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)


def _load_json(path: Path, default):
    if not path.exists():
        return default
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


class DEXDataGenerator:
    def __init__(self):
        ensure_data_dir()
        self.sim = self._load_or_create_sim()

    def _load_or_create_sim(self) -> DEXFactorySimulation:
        state = _load_json(STATE_FILE, None)
        sim = DEXFactorySimulation()
        if state:
            sim.time = state.get("time", 0)
            sim.sold = state.get("sold", 0)
            sim.scrap = state.get("scrap", 0)
            sim.disposal = state.get("disposal", 0)
            sim.returns = state.get("returns", 0)
            sim.total_produced = state.get("total_produced", 0)
            sim.shipped_from_warehouse = state.get("shipped_from_warehouse", 0)
            sim.qc_pass = state.get("qc_pass", 0)
            sim.qc_fail = state.get("qc_fail", 0)
            sim.parts_qc_pass = state.get("parts_qc_pass", 0)
            sim.parts_qc_fail = state.get("parts_qc_fail", 0)
            sim.total_cost_usd = state.get("total_cost_usd", 0)
            sim.total_parts_cost_usd = state.get("total_parts_cost_usd", 0)
            sim.contract_revenue_usd = state.get("contract_revenue_usd", 0)
            sim.dealer_revenue_usd = state.get("dealer_revenue_usd", 0)
            sim.total_worker_hours = state.get("total_worker_hours", 0)
            sim.weekly_production = state.get("weekly_production", [0] * 7)
            sim.history = _load_json(HISTORY_FILE, [])
            sim.factory_history = state.get("factory_history", [])
        return sim

    def set_speed(self, speed: float):
        self.sim.set_speed(speed)

    def step(self, count: int = 1):
        for _ in range(count):
            self.sim.update()
        self.export()

    def export(self):
        ensure_data_dir()
        data = self.sim.get_data()
        history = data.pop("history", [])
        factory_history = data.pop("factory_history", [])
        factory = data.pop("factory", {})

        stage_ru = {
            k: STAGE_LABELS.get(k, k) for k in data.get("stage_load", {})
        }

        monitoring = {
            "updated_at_tick": data["time"],
            "production": {
                "machines_in_production": data["machines_in_production"],
                "in_production": data["in_production"],
                "total_produced": data["total_produced"],
                "avg_assembly_hours": data["avg_assembly_hours"],
                "avg_lead_time": data["avg_lead_time"],
            },
            "quality": {
                "qc_rate_pct": data["qc_rate"],
                "parts_qc_rate_pct": data["parts_qc_rate"],
                "defective_parts": data["scrap"],
                "disposal_count": data["disposal"],
                "returns": data["returns"],
            },
            "warehouse": {
                "ready_on_warehouse": data["warehouse_stock"],
                "shipped_from_warehouse": data["shipped_from_warehouse"],
                "in_transport": data["in_transport"],
                "at_showrooms": data["in_showrooms"],
                "in_dealer_pipeline": data["in_dealer"],
            },
            "economics": {
                "total_cost_usd": data["total_cost_usd"],
                "total_parts_cost_usd": data["total_parts_cost_usd"],
                "cost_per_part_usd": data["cost_per_part_usd"],
                "component_costs": data["component_costs"],
                "contract_revenue_usd": data["contract_revenue_usd"],
                "dealer_revenue_usd": data["dealer_revenue_usd"],
                "contract_revenue_pct": data["contract_revenue_pct"],
                "dealer_revenue_pct": data["dealer_revenue_pct"],
            },
            "sales": {
                "sold": data["sold"],
                "total_demand": data["total_demand"],
            },
            "stage_load": data["stage_load"],
            "stage_labels": stage_ru,
            "pipeline": [
                {"stage": stage_ru.get(k, k), "count": v}
                for k, v in data["stage_load"].items()
            ],
        }

        analytics = {
            "updated_at_tick": data["time"],
            "production_process": [
                {"time": h["time"], "value": h["in_production"]} for h in history
            ],
            "system_productivity": [
                {"time": h["time"], "produced": h["total_produced"], "sold": h["sold"]}
                for h in history
            ],
            "demand_trend": [
                {"time": h["time"], "demand": h["total_demand"]} for h in history
            ],
            "dealer_process": [
                {"time": h["time"], "stock": h["dealer_stock"]} for h in history
            ],
            "dealer_sales": [
                {"time": h["time"], "sold": h["dealer_sold"]} for h in history
            ],
            "logistics_flow": [
                {
                    "time": h["time"],
                    "warehouse": h["warehouse_stock"],
                    "transport": h["in_transport"],
                    "showrooms": h.get("in_showrooms", h.get("dealer_stock", 0)),
                }
                for h in history
            ],
            "quality_trend": [
                {"time": h["time"], "produced": h["total_produced"], "scrap": h["scrap"]}
                for h in history
            ],
            "revenue_split": {
                "dealer_pct": data["dealer_revenue_pct"],
                "contract_pct": data["contract_revenue_pct"],
                "dealer_usd": data["dealer_revenue_usd"],
                "contract_usd": data["contract_revenue_usd"],
            },
            "revenue_history": [
                {
                    "time": h["time"],
                    "dealer_usd": h["dealer_revenue_usd"],
                    "contract_usd": h["contract_revenue_usd"],
                }
                for h in history
            ],
            "stage_distribution": [
                {"stage": stage_ru.get(k, k), "value": v}
                for k, v in data["stage_load"].items()
            ],
            "transport_load": data["transport_load"],
        }

        countries = data.get("countries", [])
        total_ordered = sum(c["ordered"] for c in countries) or 1
        total_purchased = sum(c["purchased"] for c in countries) or 1

        tables = {
            "updated_at_tick": data["time"],
            "countries_purchases": [
                {
                    "country": c["name"],
                    "code": c["code"],
                    "ordered": c["ordered"],
                    "purchased": c["purchased"],
                    "sold": c["sold"],
                }
                for c in countries
            ],
            "countries_ratios": [
                {
                    "country": c["name"],
                    "code": c["code"],
                    "order_share_pct": round(c["ordered"] / total_ordered * 100, 1),
                    "purchase_share_pct": round(c["purchased"] / total_purchased * 100, 1),
                    "sell_rate_pct": round(c["sold"] / c["purchased"] * 100, 1)
                    if c["purchased"] else 0,
                }
                for c in countries
            ],
            "delivery_orders": [
                {
                    "country": c["name"],
                    "code": c["code"],
                    "in_delivery": c["in_delivery"],
                    "pending_orders": c["pending_orders"],
                    "at_showrooms": c.get("at_showrooms", 0),
                    "purchased": c["purchased"],
                    "sold": c["sold"],
                }
                for c in countries
            ],
            "factory_output": {
                "total_produced": data["total_produced"],
                "successfully_produced": data["total_produced"],
                "successfully_sold": data["sold"],
                "returns": data["returns"],
                "defective": data["scrap"],
                "disposal": data["disposal"],
                "on_warehouse": data["warehouse_stock"],
                "in_transport": data["in_transport"],
                "at_showrooms": data["in_showrooms"],
            },
            "dealers_summary": data["dealers"],
        }

        factory_export = {
            "updated_at_tick": data["time"],
            **factory,
            "activity_trend": [
                {"time": h["time"], "activity": h["activity"], "workers": h["workers"]}
                for h in factory_history
            ],
            "assembly_trend": [
                {"time": h["time"], "avg_hours": h.get("avg_assembly_hours", 0)}
                for h in history[-60:]
            ],
        }

        _save_json(MONITORING_FILE, monitoring)
        _save_json(ANALYTICS_FILE, analytics)
        _save_json(TABLES_FILE, tables)
        _save_json(FACTORY_FILE, factory_export)
        _save_json(HISTORY_FILE, history)

        _save_json(STATE_FILE, {
            "time": self.sim.time,
            "sold": self.sim.sold,
            "scrap": self.sim.scrap,
            "disposal": self.sim.disposal,
            "returns": self.sim.returns,
            "total_produced": self.sim.total_produced,
            "shipped_from_warehouse": self.sim.shipped_from_warehouse,
            "qc_pass": self.sim.qc_pass,
            "qc_fail": self.sim.qc_fail,
            "parts_qc_pass": self.sim.parts_qc_pass,
            "parts_qc_fail": self.sim.parts_qc_fail,
            "total_cost_usd": self.sim.total_cost_usd,
            "total_parts_cost_usd": self.sim.total_parts_cost_usd,
            "contract_revenue_usd": self.sim.contract_revenue_usd,
            "dealer_revenue_usd": self.sim.dealer_revenue_usd,
            "total_worker_hours": self.sim.total_worker_hours,
            "weekly_production": self.sim.weekly_production,
            "factory_history": factory_history,
        })

        return monitoring, analytics, tables


def load_monitoring() -> dict:
    return _load_json(MONITORING_FILE, {})


def load_analytics() -> dict:
    return _load_json(ANALYTICS_FILE, {})


def load_tables() -> dict:
    return _load_json(TABLES_FILE, {})


def load_factory() -> dict:
    return _load_json(FACTORY_FILE, {})


def load_history() -> list:
    return _load_json(HISTORY_FILE, [])


if __name__ == "__main__":
    gen = DEXDataGenerator()
    print("Генерация начальных данных DEX...")
    for _ in range(80):
        gen.step(1)
    print(f"Данные сохранены в {DATA_DIR}")
