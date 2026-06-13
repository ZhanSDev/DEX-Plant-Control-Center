import random
from collections import defaultdict, deque

# Для активаций команды в терминал:  .\.venv\Scripts\Activate.ps1
# Для запуска программы: python simulation.py
# Для .\.venv\Scripts\python.exe -m streamlit run app.py  --- без активаций сразу косу
# ================= LOGISTICS GRAPH =================
ROUTES = {
    "KZ": {"RU": (2, 40), "CN": (4, 120)},
    "RU": {"DE": (5, 180), "FR": (6, 220)},
    "CN": {"US": (10, 500), "JP": (3, 90)},
    "DE": {"US": (8, 300), "FR": (2, 70)},
    "FR": {"US": (9, 320)},
    "US": {"JP": (7, 250)},
    "JP": {"CN": (3, 100)},
}

COUNTRY_NAMES = {
    "KZ": "Казахстан",
    "RU": "Россия",
    "CN": "Китай",
    "DE": "Германия",
    "FR": "Франция",
    "US": "США",
    "JP": "Япония",
}

TICK_TO_HOURS = 2.5
PARTS_PER_CAR = 8500
PART_COST_USD = 12.5
COMPONENT_COSTS = {
    "кузов": 4200,
    "двигатель": 6800,
    "электроника": 2100,
    "шасси": 3500,
    "интерьер": 1800,
}

STAGE_LABELS = {
    "production": "Сборка",
    "parts_qc": "Контроль деталей",
    "qc": "Контроль качества",
    "warehouse": "Склад готовой продукции",
    "transport": "Доставка",
    "dealer": "Автосалоны",
}

WORK_SECTORS = [
    {"id": 1, "name": "Сборочный цех", "base_workers": 148},
    {"id": 2, "name": "Кузовной цех", "base_workers": 86},
    {"id": 3, "name": "Окрасочный цех", "base_workers": 54},
    {"id": 4, "name": "Контроль качества", "base_workers": 42},
    {"id": 5, "name": "Логистика и склад", "base_workers": 38},
    {"id": 6, "name": "Инженерный отдел", "base_workers": 24},
]

MACHINES = [
    {"id": "CNC-01", "name": "Станок ЧПУ прессовка", "sector": "Кузовной цех", "status": "active", "load_pct": 0},
    {"id": "CNC-02", "name": "Станок ЧПУ сварка", "sector": "Кузовной цех", "status": "active", "load_pct": 0},
    {"id": "ASM-01", "name": "Линия сборки A", "sector": "Сборочный цех", "status": "active", "load_pct": 0},
    {"id": "ASM-02", "name": "Линия сборки B", "sector": "Сборочный цех", "status": "active", "load_pct": 0},
    {"id": "PNT-01", "name": "Окрасочная камера", "sector": "Окрасочный цех", "status": "active", "load_pct": 0},
    {"id": "QC-01", "name": "Стенд диагностики", "sector": "Контроль качества", "status": "active", "load_pct": 0},
]

ROBOTS = [
    {"id": "RB-01", "name": "Робот сварки Alpha", "sector": "Кузовной цех", "uptime_pct": 98.5, "tasks_hour": 0},
    {"id": "RB-02", "name": "Робот сварки Beta", "sector": "Кузовной цех", "uptime_pct": 97.2, "tasks_hour": 0},
    {"id": "RB-03", "name": "Робот сборки Gamma", "sector": "Сборочный цех", "uptime_pct": 99.1, "tasks_hour": 0},
    {"id": "RB-04", "name": "Робот паллетирования", "sector": "Логистика и склад", "uptime_pct": 96.8, "tasks_hour": 0},
    {"id": "RB-05", "name": "Робот покраски", "sector": "Окрасочный цех", "uptime_pct": 95.4, "tasks_hour": 0},
    {"id": "RB-06", "name": "Робот контроля QC", "sector": "Контроль качества", "uptime_pct": 99.5, "tasks_hour": 0},
]

WEEKDAY_NAMES = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]


class Car:
    def __init__(self, t, origin, destination):
        self.id = random.randint(100000, 999999)
        self.created_time = t
        self.origin = origin
        self.destination = destination
        self.stage = "production"
        self.stage_time = 0
        self.production_time = random.randint(7, 17)
        self.qc_time = random.randint(2, 5)
        self.parts_qc_time = random.randint(1, 3)
        self.warehouse_time = random.randint(1, 3)
        self.route = []
        self.current_hop = 0
        self.transport_time = 0
        self.transport_progress = 0
        self.dealer = None
        self.parts_cost_usd = PARTS_PER_CAR * PART_COST_USD * random.uniform(0.92, 1.08)
        self.cost_usd = 0
        self.assembly_hours = round(self.production_time * TICK_TO_HOURS, 1)


class Dealer:
    def __init__(self, dealer_id, country, name):
        self.id = dealer_id
        self.country = country
        self.name = name
        self.stock = []
        self.demand = random.randint(8, 18)
        self.sold = 0
        self.ordered = random.randint(5, 12)
        self.contract_revenue = 0
        self.dealer_revenue = 0


DEALER_NAMES = {
    "KZ": "DEX Astana Motors",
    "RU": "DEX Moscow Center",
    "CN": "DEX Shanghai Hub",
    "DE": "DEX Berlin Auto",
    "FR": "DEX Paris Drive",
    "US": "DEX New York Motors",
    "JP": "DEX Tokyo Elite",
}


class DEXFactorySimulation:
    def __init__(self):
        self.time = 0
        self.cars = []

        self.dealers = [
            Dealer(i, code, DEALER_NAMES[code])
            for i, code in enumerate(ROUTES.keys(), 1)
        ]

        self.sold = 0
        self.scrap = 0
        self.disposal = 0
        self.returns = 0
        self.total_produced = 0
        self.shipped_from_warehouse = 0

        self.qc_pass = 0
        self.qc_fail = 0
        self.parts_qc_pass = 0
        self.parts_qc_fail = 0

        self.total_cost_usd = 0
        self.total_parts_cost_usd = 0
        self.contract_revenue_usd = 0
        self.dealer_revenue_usd = 0

        self.lead_times = []
        self.assembly_times = []
        self.history = []
        self.factory_history = []

        self.weekly_production = [0] * 7
        self.daily_tick_base = 50

        self.country_stats = defaultdict(lambda: {
            "ordered": 0,
            "purchased": 0,
            "sold": 0,
            "in_delivery": 0,
            "pending_orders": 0,
            "returns": 0,
            "at_showrooms": 0,
        })

        self.stage_load = {
            "production": 0,
            "parts_qc": 0,
            "qc": 0,
            "warehouse": 0,
            "transport": 0,
            "dealer": 0,
        }

        self.transport_load = defaultdict(int)
        self.control_speed = 1.0
        self.total_worker_hours = 0.0

    def build_route(self, origin, destination):
        if origin == destination:
            return []

        queue = deque([(origin, [], 0)])
        best = {}

        while queue:
            node, path, cost = queue.popleft()
            if node == destination:
                return path
            if node in best and best[node] <= cost:
                continue
            best[node] = cost
            for nxt, (t, c) in ROUTES.get(node, {}).items():
                queue.append((nxt, path + [(node, nxt, t, c)], cost + c))
        return []

    def set_speed(self, speed: float):
        self.control_speed = max(0.5, min(speed, 25.0))

    def _sync_showroom_stats(self):
        for code in COUNTRY_NAMES:
            self.country_stats[code]["at_showrooms"] = 0
        for dealer in self.dealers:
            count = len(dealer.stock)
            self.country_stats[dealer.country]["at_showrooms"] += count

    def _record_weekly_production(self):
        day_idx = (self.time // self.daily_tick_base) % 7
        self.weekly_production[day_idx] += 1

    def _get_factory_data(self, avg_assembly, cars_in_production):
        total_workers = sum(s["base_workers"] for s in WORK_SECTORS)
        shift_variation = int(total_workers * random.uniform(-0.02, 0.03))
        active_workers = total_workers + shift_variation

        hours_per_tick = TICK_TO_HOURS * self.control_speed
        self.total_worker_hours += active_workers * (hours_per_tick / 8)

        avg_salary = 2850
        sectors = []
        for s in WORK_SECTORS:
            w = s["base_workers"] + random.randint(-2, 3)
            sectors.append({
                "id": s["id"],
                "name": s["name"],
                "workers": w,
                "shift_hours": 8,
                "overtime_hours": round(random.uniform(0, 1.5) * self.control_speed, 1),
                "salary_monthly_usd": avg_salary + random.randint(-200, 400),
                "payroll_usd": w * (avg_salary + random.randint(-100, 200)),
            })

        prod_load = min(100, round(cars_in_production / max(1, len(MACHINES)) * 18))
        machines = []
        for m in MACHINES:
            load = min(100, prod_load + random.randint(-8, 12))
            machines.append({
                **m,
                "load_pct": max(5, load),
                "status": "active" if load < 95 else "high_load",
            })

        robots = []
        for r in ROBOTS:
            tasks = int(random.uniform(8, 24) * self.control_speed)
            robots.append({
                **r,
                "uptime_pct": round(min(99.9, r["uptime_pct"] + random.uniform(-0.3, 0.2)), 1),
                "tasks_hour": tasks,
            })

        activity = round(
            min(100, 40 + cars_in_production * 2.5 + self.control_speed * 3 + random.uniform(-3, 3)),
            1,
        )

        weekly = [
            {"day": WEEKDAY_NAMES[i], "assembled": self.weekly_production[i]}
            for i in range(7)
        ]

        return {
            "total_workers": active_workers,
            "active_workers": active_workers - random.randint(0, 5),
            "total_work_hours": round(self.total_worker_hours, 1),
            "avg_shift_hours": 8,
            "avg_assembly_hours": avg_assembly,
            "activity_level_pct": activity,
            "total_payroll_usd": sum(s["payroll_usd"] for s in sectors),
            "avg_salary_usd": avg_salary,
            "sectors": sectors,
            "machines": machines,
            "robots": robots,
            "weekly_production": weekly,
        }

    def update(self):
        self.time += 1
        spawn = max(1, int(2 * self.control_speed))

        for _ in range(spawn):
            d = random.choice(list(ROUTES.keys()))
            car = Car(self.time, "KZ", d)
            car.route = self.build_route("KZ", d)
            self.cars.append(car)
            self.country_stats[d]["ordered"] += 1
            self.country_stats[d]["pending_orders"] += 1

        self.stage_load = {k: 0 for k in self.stage_load}
        active = []

        for car in self.cars:
            car.stage_time += 1

            if car.stage == "production":
                self.stage_load["production"] += 1
                if car.stage_time >= max(1, int(car.production_time / self.control_speed)):
                    car.stage = "parts_qc"
                    car.stage_time = 0

            elif car.stage == "parts_qc":
                self.stage_load["parts_qc"] += 1
                if car.stage_time >= car.parts_qc_time:
                    if random.random() < 0.04:
                        self.parts_qc_fail += 1
                        self.scrap += 1
                        self.disposal += 1
                        continue
                    self.parts_qc_pass += 1
                    car.stage = "qc"
                    car.stage_time = 0

            elif car.stage == "qc":
                self.stage_load["qc"] += 1
                if car.stage_time >= car.qc_time:
                    if random.random() < 0.05:
                        self.qc_fail += 1
                        self.scrap += 1
                        self.disposal += 1
                        continue
                    self.qc_pass += 1
                    self.total_produced += 1
                    self._record_weekly_production()
                    self.assembly_times.append(car.assembly_hours)
                    self.total_parts_cost_usd += car.parts_cost_usd
                    car.stage = "warehouse"
                    car.stage_time = 0

            elif car.stage == "warehouse":
                self.stage_load["warehouse"] += 1
                if car.stage_time >= car.warehouse_time:
                    car.stage = "transport"
                    car.stage_time = 0
                    car.transport_progress = 0
                    self.shipped_from_warehouse += 1
                    if car.route:
                        nxt = car.route[0]
                        car.transport_time = max(1, int(nxt[2] / self.control_speed))
                        car.cost_usd += nxt[3]
                        self.country_stats[car.destination]["in_delivery"] += 1
                        self.country_stats[car.destination]["pending_orders"] = max(
                            0, self.country_stats[car.destination]["pending_orders"] - 1
                        )

            elif car.stage == "transport":
                self.stage_load["transport"] += 1
                self.transport_load[car.destination] += 1
                car.transport_progress += 1
                if car.transport_progress >= car.transport_time:
                    car.current_hop += 1
                    car.transport_progress = 0
                    if car.current_hop < len(car.route):
                        nxt = car.route[car.current_hop]
                        car.transport_time = max(1, int(nxt[2] / self.control_speed))
                        car.cost_usd += nxt[3]
                    else:
                        car.stage = "dealer"
                        car.dealer = None
                        self.country_stats[car.destination]["in_delivery"] = max(
                            0, self.country_stats[car.destination]["in_delivery"] - 1
                        )
                        self.country_stats[car.destination]["purchased"] += 1
                        pool = [d for d in self.dealers if d.country == car.destination]
                        dealer = random.choice(pool or self.dealers)
                        dealer.stock.append(car)
                        car.dealer = dealer
                        self.total_cost_usd += car.cost_usd + car.parts_cost_usd
                        self.lead_times.append(self.time - car.created_time)

            elif car.stage == "dealer":
                self.stage_load["dealer"] += 1
                dealer = car.dealer or next(
                    (d for d in self.dealers if car in d.stock),
                    self.dealers[car.id % len(self.dealers)],
                )

                dealer.demand = max(5, dealer.demand + random.randint(-1, 4))
                stock_len = len(dealer.stock)
                sell_chance = min(0.92, 0.55 + self.control_speed * 0.015)

                if stock_len > 0 and random.random() < sell_chance:
                    sell_pressure = max(1, stock_len - dealer.demand + 3)
                    sales_batch = min(stock_len, random.randint(2, 7), sell_pressure)

                    for _ in range(sales_batch):
                        if not dealer.stock:
                            break
                        sold_car = dealer.stock.pop(0)
                        self.sold += 1
                        dealer.sold += 1
                        self.country_stats[sold_car.destination]["sold"] += 1

                        sale_price = random.randint(32000, 48000)
                        if random.random() < 0.35:
                            dealer.contract_revenue += sale_price
                            self.contract_revenue_usd += sale_price
                        else:
                            dealer.dealer_revenue += sale_price
                            self.dealer_revenue_usd += sale_price

                        if random.random() < 0.015:
                            self.returns += 1
                            self.country_stats[sold_car.destination]["returns"] += 1

            in_stock = any(car in d.stock for d in self.dealers)
            if car.stage != "dealer" or in_stock:
                active.append(car)

        self.cars = active
        self._sync_showroom_stats()

    def get_data(self):
        total_qc = self.qc_pass + self.qc_fail
        qc_rate = (self.qc_pass / total_qc * 100) if total_qc else 0

        total_parts_qc = self.parts_qc_pass + self.parts_qc_fail
        parts_qc_rate = (self.parts_qc_pass / total_parts_qc * 100) if total_parts_qc else 0

        avg_lead = sum(self.lead_times) / len(self.lead_times) if self.lead_times else 0
        avg_assembly = (
            sum(self.assembly_times) / len(self.assembly_times) if self.assembly_times else 0
        )

        warehouse_count = self.stage_load["warehouse"]
        in_showrooms = sum(len(d.stock) for d in self.dealers)

        total_revenue = self.contract_revenue_usd + self.dealer_revenue_usd
        dealer_pct = round(self.dealer_revenue_usd / total_revenue * 100, 1) if total_revenue else 0
        contract_pct = round(self.contract_revenue_usd / total_revenue * 100, 1) if total_revenue else 0

        parts_cars = self.parts_qc_pass + self.parts_qc_fail
        total_parts_count = parts_cars * PARTS_PER_CAR
        cost_per_part = (
            round(self.total_parts_cost_usd / total_parts_count, 2) if total_parts_count else 0
        )

        total_demand = sum(d.demand for d in self.dealers)
        cars_in_production = self.stage_load["production"]
        factory = self._get_factory_data(round(avg_assembly, 1), cars_in_production)

        snapshot = {
            "time": self.time,
            "in_production": cars_in_production,
            "in_qc": self.stage_load["qc"],
            "in_parts_qc": self.stage_load["parts_qc"],
            "in_transport": self.stage_load["transport"],
            "in_dealer": self.stage_load["dealer"],
            "in_showrooms": in_showrooms,
            "warehouse_stock": warehouse_count,
            "shipped_from_warehouse": self.shipped_from_warehouse,
            "sold": self.sold,
            "scrap": self.scrap,
            "disposal": self.disposal,
            "returns": self.returns,
            "total_produced": self.total_produced,
            "qc_rate": round(qc_rate, 2),
            "parts_qc_rate": round(parts_qc_rate, 2),
            "total_cost_usd": round(self.total_cost_usd, 2),
            "total_parts_cost_usd": round(self.total_parts_cost_usd, 2),
            "cost_per_part_usd": cost_per_part,
            "component_costs": COMPONENT_COSTS,
            "avg_lead_time": round(avg_lead, 2),
            "avg_assembly_hours": round(avg_assembly, 1),
            "machines_in_production": cars_in_production,
            "stage_load": dict(self.stage_load),
            "stage_labels": STAGE_LABELS,
            "transport_load": dict(self.transport_load),
            "control_speed": self.control_speed,
            "total_demand": total_demand,
            "contract_revenue_usd": round(self.contract_revenue_usd, 2),
            "dealer_revenue_usd": round(self.dealer_revenue_usd, 2),
            "dealer_revenue_pct": dealer_pct,
            "contract_revenue_pct": contract_pct,
            "dealers": [
                {
                    "id": d.id,
                    "name": d.name,
                    "country": d.country,
                    "country_name": COUNTRY_NAMES.get(d.country, d.country),
                    "stock": len(d.stock),
                    "demand": d.demand,
                    "sold": d.sold,
                    "ordered": d.ordered,
                }
                for d in self.dealers
            ],
            "countries": [
                {"code": code, "name": COUNTRY_NAMES.get(code, code), **stats}
                for code, stats in sorted(self.country_stats.items())
            ],
            "factory": factory,
        }

        self.history.append({
            "time": self.time,
            "in_production": cars_in_production,
            "in_qc": self.stage_load["qc"],
            "in_parts_qc": self.stage_load["parts_qc"],
            "in_transport": self.stage_load["transport"],
            "in_dealer": self.stage_load["dealer"],
            "warehouse_stock": warehouse_count,
            "in_showrooms": in_showrooms,
            "sold": self.sold,
            "scrap": self.scrap,
            "total_demand": total_demand,
            "dealer_stock": in_showrooms,
            "dealer_sold": sum(d.sold for d in self.dealers),
            "contract_revenue_usd": self.contract_revenue_usd,
            "dealer_revenue_usd": self.dealer_revenue_usd,
            "avg_assembly_hours": round(avg_assembly, 1),
            "total_produced": self.total_produced,
            "activity_level_pct": factory["activity_level_pct"],
        })

        self.factory_history.append({
            "time": self.time,
            "workers": factory["active_workers"],
            "activity": factory["activity_level_pct"],
            "assembled": self.total_produced,
        })
        self.factory_history = self.factory_history[-300:]

        self.history = self.history[-300:]
        snapshot["history"] = list(self.history)
        snapshot["factory_history"] = list(self.factory_history)

        return snapshot
