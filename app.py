import time

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

from data_generator import (
    DEXDataGenerator,
    load_analytics,
    load_factory,
    load_monitoring,
    load_tables,
)


st.set_page_config(
    page_title="DEX — Центр управления заводом",
    page_icon="🏭",
    layout="wide",
)

PLOTLY_CONFIG = {
    "scrollZoom": True,
    "displayModeBar": True,
    "displaylogo": False,
    "doubleClick": "reset",
    "modeBarButtonsToRemove": ["lasso2d", "select2d"],
}

THEMES = {
    "Тёмная": "dark",
    "Светлая": "light",
}

CHART_COLORS = {
    "dark": {
        "paper": "#0f1624",
        "plot": "#0f1624",
        "font": "#e6e6e6",
        "grid": "#1c2a3d",
        "primary": "#4fa3ff",
        "secondary": "#69db7c",
        "accent": "#ffa94d",
        "purple": "#da77f2",
    },
    "light": {
        "paper": "#ffffff",
        "plot": "#f8fafc",
        "font": "#2d3748",
        "grid": "#e2e8f0",
        "primary": "#5b8def",
        "secondary": "#38a169",
        "accent": "#dd6b20",
        "purple": "#9f7aea",
    },
}


def load_css():
    with open("ui/styles.css", "r", encoding="utf-8") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)


def apply_theme(theme_name: str):
    mode = THEMES.get(theme_name, "dark")
    components.html(
        f"""<script>
        window.parent.document.documentElement.setAttribute('data-theme', '{mode}');
        </script>""",
        height=0,
    )


def get_colors(theme_name: str) -> dict:
    return CHART_COLORS.get(THEMES.get(theme_name, "dark"), CHART_COLORS["dark"])


def kpi_card(title: str, value: str, icon: str = "", css_class: str = "", sub: str = ""):
    sub_html = f"<div class='kpi-sub'>{sub}</div>" if sub else ""
    icon_html = f"<div class='kpi-icon'>{icon}</div>" if icon else ""
    extra = f" {css_class}" if css_class else ""
    return (
        f"<div class='kpi-box{extra}'>"
        f"{icon_html}"
        f"<div class='kpi-title'>{title}</div>"
        f"<div class='kpi-value'>{value}</div>"
        f"{sub_html}"
        f"</div>"
    )


def render_kpi_grid(cards: list[str], css_class: str = ""):
    cls = f"kpi-grid {css_class}".strip()
    st.markdown(f"<div class='{cls}'>{''.join(cards)}</div>", unsafe_allow_html=True)


def progress_bar(label: str, value: float, max_val: float = 100):
    pct = min(100, max(0, value / max_val * 100)) if max_val else 0
    st.markdown(
        f"<div class='progress-wrap'>"
        f"<div class='progress-label'><span>{label}</span><span>{value:.1f}%</span></div>"
        f"<div class='progress-bar'><div class='progress-fill' style='width:{pct}%'></div></div>"
        f"</div>",
        unsafe_allow_html=True,
    )


def chart_layout(fig, colors: dict, height=300, title: str = ""):
    fig.update_layout(
        title=dict(text=title, font=dict(size=13, color=colors["font"])) if title else None,
        paper_bgcolor=colors["paper"],
        plot_bgcolor=colors["plot"],
        font=dict(color=colors["font"], size=12),
        height=height,
        margin=dict(l=12, r=12, t=36 if title else 12, b=12),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        hovermode="x unified",
        uirevision="dex_live",
    )
    fig.update_xaxes(gridcolor=colors["grid"], zerolinecolor=colors["grid"], fixedrange=False)
    fig.update_yaxes(gridcolor=colors["grid"], zerolinecolor=colors["grid"], fixedrange=False)
    return fig


def line_chart(df, x, y, colors, name="", fill=False, height=280):
    fig = go.Figure()
    trace_kw = dict(
        x=df[x], y=df[y], mode="lines", name=name or y,
        line=dict(color=colors["primary"], width=2.5, shape="spline"),
    )
    if fill:
        trace_kw["fill"] = "tozeroy"
    fig.add_trace(go.Scatter(**trace_kw))
    return chart_layout(fig, colors, height)


def show_chart(fig, colors, height=300, title=""):
    fig = chart_layout(fig, colors, height, title)
    st.plotly_chart(fig, use_container_width=True, config=PLOTLY_CONFIG)


load_css()


# ================= SIDEBAR =================
st.sidebar.markdown("## ⚙️ Панель управления")

theme = st.sidebar.radio("Тема интерфейса", list(THEMES.keys()), index=0)
apply_theme(theme)
colors = get_colors(theme)

st.sidebar.markdown("---")
st.sidebar.markdown("## ⏱ Управление временем")

time_map = {
    "1 сек": 1,
    "10 сек": 10,
    "30 сек": 30,
    "1 мин": 60,
    "5 мин": 300,
    "10 мин": 600,
    "1 час": 3600,
    "3 часа": 10800,
    "5 часов": 18000,
    "10 часов": 36000,
    "24 часа": 86400,
}

selected_time = st.sidebar.selectbox("Шаг симуляции", list(time_map.keys()), index=2)
speed = time_map[selected_time]

acceleration = st.sidebar.slider(
    "Ускорение процессов",
    min_value=0.5,
    max_value=20.0,
    value=1.0,
    step=0.5,
    help="Множитель скорости производства, сборки, доставки и продаж в реальном времени",
)
st.sidebar.caption(f"Текущее ускорение: ×{acceleration}")

st.sidebar.markdown("---")
c1, c2 = st.sidebar.columns(2)
if c1.button("▶ Старт", use_container_width=True):
    st.session_state.running = True
if c2.button("⏸ Пауза", use_container_width=True):
    st.session_state.running = False

if "generator" not in st.session_state:
    st.session_state.generator = DEXDataGenerator()
if "running" not in st.session_state:
    st.session_state.running = False

gen = st.session_state.generator
gen.set_speed(acceleration)

MAX_STEPS = 300
if st.session_state.running:
    steps = min(speed, MAX_STEPS)
    gen.step(steps)

# ================= LOAD DATA =================
monitoring = load_monitoring()
analytics = load_analytics()
tables = load_tables()
factory = load_factory()

if not monitoring:
    st.warning("Данные ещё не сгенерированы. Нажмите «Старт» для запуска симуляции.")
    st.stop()

running_cls = "running" if st.session_state.running else ""
live_text = "Симуляция активна" if st.session_state.running else "Симуляция на паузе"

st.markdown(
    f"<div class='header-wrap'>"
    f"<div class='title'>DEX — Центр управления заводом</div>"
    f"<div class='subtitle'>Мониторинг производства · Контроль качества · Логистика · Персонал</div>"
    f"<div class='live-badge {running_cls}'>● {live_text}</div>"
    f"</div>",
    unsafe_allow_html=True,
)

st.caption(
    f"Обновлено: тик {monitoring.get('updated_at_tick', 0)} · "
    f"ускорение ×{acceleration} · источник: data/"
)

prod = monitoring.get("production", {})
quality = monitoring.get("quality", {})
warehouse = monitoring.get("warehouse", {})
economics = monitoring.get("economics", {})
sales = monitoring.get("sales", {})
pipeline = monitoring.get("pipeline", [])

tab1, tab2, tab3, tab4 = st.tabs([
    "📊 Мониторинг",
    "📈 Графики",
    "🌍 Логистика и страны",
    "🏭 Завод",
])


# =========================================================
# ВКЛАДКА 1 — МОНИТОРИНГ
# =========================================================
with tab1:
    if pipeline:
        steps_html = ""
        for i, step in enumerate(pipeline):
            steps_html += (
                f"<div class='pipeline-step'>"
                f"<div class='step-name'>{step['stage']}</div>"
                f"<div class='step-value'>{step['count']}</div>"
                f"</div>"
            )
            if i < len(pipeline) - 1:
                steps_html += "<div class='pipeline-arrow'>→</div>"
        st.markdown(f"<div class='pipeline'>{steps_html}</div>", unsafe_allow_html=True)

    col_main, col_side = st.columns([2, 1])

    with col_main:
        st.markdown("<div class='panel'><div class='panel-header'>🏭 Производство</div>", unsafe_allow_html=True)
        render_kpi_grid([
            kpi_card("На сборке", prod.get("in_production", 0), "🔧", "kpi-accent"),
            kpi_card("Выпущено всего", prod.get("total_produced", 0), "✅", "kpi-good"),
            kpi_card("Средняя сборка", f"{prod.get('avg_assembly_hours', 0)} ч", "⏱"),
            kpi_card("Цикл поставки", f"{prod.get('avg_lead_time', 0)} тик", "🚛"),
        ], "kpi-grid-4")
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown("<div class='panel'><div class='panel-header'>🔍 Контроль качества</div>", unsafe_allow_html=True)
        c_q1, c_q2 = st.columns(2)
        with c_q1:
            progress_bar("Качество сборки", quality.get("qc_rate_pct", 0))
        with c_q2:
            progress_bar("Качество деталей", quality.get("parts_qc_rate_pct", 0))
        render_kpi_grid([
            kpi_card("Брак", quality.get("defective_parts", 0), "⚠️", "kpi-warn"),
            kpi_card("Утилизация", quality.get("disposal_count", 0), "🗑️", "kpi-warn"),
            kpi_card("Возвраты", quality.get("returns", 0), "↩️", "kpi-warn"),
        ])
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown("<div class='panel'><div class='panel-header'>💰 Экономика</div>", unsafe_allow_html=True)
        render_kpi_grid([
            kpi_card("Общие расходы", f"${economics.get('total_cost_usd', 0):,.0f}", "💸"),
            kpi_card("Расходы на детали", f"${economics.get('total_parts_cost_usd', 0):,.0f}", "🔩"),
            kpi_card("Стоимость 1 детали", f"${economics.get('cost_per_part_usd', 0):,.2f}", "📦"),
            kpi_card("Доход дилеров", f"${economics.get('dealer_revenue_usd', 0):,.0f}", "🏪", "kpi-good"),
            kpi_card("Доход контрактов", f"${economics.get('contract_revenue_usd', 0):,.0f}", "📋", "kpi-good"),
        ])
        st.markdown("</div>", unsafe_allow_html=True)

    with col_side:
        st.markdown("<div class='panel'><div class='panel-header'>📦 Склад и доставка</div>", unsafe_allow_html=True)
        render_kpi_grid([
            kpi_card("На складе", warehouse.get("ready_on_warehouse", 0), "🏗️"),
            kpi_card("Отгружено", warehouse.get("shipped_from_warehouse", 0), "📤"),
            kpi_card("В пути", warehouse.get("in_transport", 0), "🚚"),
            kpi_card("В автосалонах", warehouse.get("at_showrooms", 0), "🏢"),
        ])
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown("<div class='panel'><div class='panel-header'>🛒 Продажи</div>", unsafe_allow_html=True)
        render_kpi_grid([
            kpi_card("Продано", sales.get("sold", 0), "💰", "kpi-good"),
            kpi_card("Спрос рынка", sales.get("total_demand", 0), "📈"),
        ])
        sold = sales.get("sold", 0)
        produced = prod.get("total_produced", 1) or 1
        sell_rate = min(100, sold / produced * 100)
        progress_bar("Коэффициент продаж", sell_rate)
        st.markdown("</div>", unsafe_allow_html=True)

        components = economics.get("component_costs", {})
        if components:
            st.markdown("<div class='panel'><div class='panel-header'>🔧 Компоненты</div>", unsafe_allow_html=True)
            for name, cost in components.items():
                st.markdown(
                    f"<div class='progress-label'><span>{name.capitalize()}</span>"
                    f"<span>${cost:,.0f}</span></div>",
                    unsafe_allow_html=True,
                )
            st.markdown("</div>", unsafe_allow_html=True)


# =========================================================
# ВКЛАДКА 2 — ГРАФИКИ
# =========================================================
with tab2:
    st.caption("Используйте колёсико мыши для плавного масштабирования. Двойной щелчок — сброс.")

    col_a, col_b = st.columns(2)

    with col_a:
        pp = analytics.get("production_process", [])
        if pp:
            df_pp = pd.DataFrame(pp)
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=df_pp["time"], y=df_pp["value"],
                mode="lines", name="На линии",
                line=dict(color=colors["primary"], width=2.5, shape="spline"),
            ))
            show_chart(fig, colors, 280, "Производственный процесс")

        dt = analytics.get("demand_trend", [])
        if dt:
            df_dt = pd.DataFrame(dt)
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=df_dt["time"], y=df_dt["demand"],
                mode="lines", name="Спрос",
                fill="tozeroy",
                line=dict(color=colors["accent"], width=2.5, shape="spline"),
            ))
            show_chart(fig, colors, 280, "Тенденция спроса на машины")

        ds = analytics.get("dealer_sales", [])
        if ds:
            df_ds = pd.DataFrame(ds)
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=df_ds["time"], y=df_ds["sold"],
                mode="lines", name="Продажи",
                line=dict(color=colors["secondary"], width=2.5, shape="spline"),
            ))
            show_chart(fig, colors, 280, "Продажи через дилеров")

    with col_b:
        sp = analytics.get("system_productivity", [])
        if sp:
            df_sp = pd.DataFrame(sp)
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=df_sp["time"], y=df_sp["produced"],
                mode="lines", name="Выпущено",
                line=dict(color=colors["primary"], width=2, shape="spline"),
            ))
            fig.add_trace(go.Scatter(
                x=df_sp["time"], y=df_sp["sold"],
                mode="lines", name="Продано",
                line=dict(color=colors["secondary"], width=2, shape="spline"),
            ))
            show_chart(fig, colors, 280, "Производительность системы")

        dp = analytics.get("dealer_process", [])
        if dp:
            df_dp = pd.DataFrame(dp)
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=df_dp["time"], y=df_dp["stock"],
                mode="lines", name="Запасы",
                fill="tozeroy",
                line=dict(color=colors["purple"], width=2.5, shape="spline"),
            ))
            show_chart(fig, colors, 280, "Запасы дилерской сети")

        lf = analytics.get("logistics_flow", [])
        if lf:
            df_lf = pd.DataFrame(lf)
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=df_lf["time"], y=df_lf["warehouse"],
                mode="lines", name="Склад", stackgroup="log",
                line=dict(width=1.5, shape="spline"),
            ))
            fig.add_trace(go.Scatter(
                x=df_lf["time"], y=df_lf["transport"],
                mode="lines", name="Доставка", stackgroup="log",
                line=dict(width=1.5, shape="spline"),
            ))
            fig.add_trace(go.Scatter(
                x=df_lf["time"], y=df_lf["showrooms"],
                mode="lines", name="Автосалоны", stackgroup="log",
                line=dict(width=1.5, shape="spline"),
            ))
            show_chart(fig, colors, 280, "Логистический поток")

    col_c, col_d = st.columns(2)

    with col_c:
        rev = analytics.get("revenue_split", {})
        if rev and (rev.get("dealer_usd", 0) + rev.get("contract_usd", 0) > 0):
            fig = go.Figure(data=[go.Pie(
                labels=["Дилеры", "Контракты"],
                values=[rev.get("dealer_usd", 0), rev.get("contract_usd", 0)],
                hole=0.5,
                marker=dict(colors=[colors["primary"], colors["accent"]]),
                textinfo="label+percent",
            )])
            show_chart(fig, colors, 300, "Доля доходов")
        else:
            st.info("Данные о доходах появятся после первых продаж.")

        sd = analytics.get("stage_distribution", [])
        if sd:
            df_sd = pd.DataFrame(sd)
            fig = px.pie(
                df_sd, names="stage", values="value", hole=0.45,
                color_discrete_sequence=px.colors.sequential.Blues_r,
            )
            show_chart(fig, colors, 300, "Распределение по этапам")

    with col_d:
        qt = analytics.get("quality_trend", [])
        if qt:
            df_qt = pd.DataFrame(qt)
            fig = go.Figure()
            fig.add_trace(go.Bar(
                x=df_qt["time"][-30:], y=df_qt["produced"][-30:],
                name="Выпущено", marker_color=colors["secondary"],
            ))
            fig.add_trace(go.Scatter(
                x=df_qt["time"][-30:], y=df_qt["scrap"][-30:],
                name="Брак", mode="lines+markers",
                line=dict(color=colors["accent"], width=2),
                yaxis="y2",
            ))
            fig.update_layout(yaxis2=dict(overlaying="y", side="right", showgrid=False))
            show_chart(fig, colors, 300, "Качество vs выпуск")

        tl = analytics.get("transport_load", {})
        if tl:
            df_tl = pd.DataFrame([
                {"Страна": k, "В пути": v} for k, v in tl.items()
            ])
            fig = px.bar(
                df_tl, x="Страна", y="В пути",
                color="В пути", color_continuous_scale="Blues",
            )
            show_chart(fig, colors, 300, "Доставка по странам")

    rh = analytics.get("revenue_history", [])
    if rh:
        df_rh = pd.DataFrame(rh)
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=df_rh["time"], y=df_rh["dealer_usd"],
            mode="lines", name="Дилеры", stackgroup="rev",
            line=dict(color=colors["primary"], shape="spline"),
        ))
        fig.add_trace(go.Scatter(
            x=df_rh["time"], y=df_rh["contract_usd"],
            mode="lines", name="Контракты", stackgroup="rev",
            line=dict(color=colors["accent"], shape="spline"),
        ))
        show_chart(fig, colors, 280, "Динамика доходов")


# =========================================================
# ВКЛАДКА 3 — ЛОГИСТИКА И СТРАНЫ
# =========================================================
with tab3:
    cp = tables.get("countries_purchases", [])
    if cp:
        st.markdown("<div class='section-title'>Заказы и покупки по странам</div>", unsafe_allow_html=True)
        st.dataframe(
            pd.DataFrame(cp).rename(columns={
                "country": "Страна", "code": "Код",
                "ordered": "Заказано", "purchased": "Получено", "sold": "Продано",
            }),
            use_container_width=True, hide_index=True,
        )

    cr = tables.get("countries_ratios", [])
    if cr:
        st.markdown("<div class='section-title'>Доли заказов и продаж</div>", unsafe_allow_html=True)
        df_cr = pd.DataFrame(cr).rename(columns={
            "country": "Страна", "code": "Код",
            "order_share_pct": "Доля заказов %",
            "purchase_share_pct": "Доля поставок %",
            "sell_rate_pct": "Продажи от поставок %",
        })
        st.dataframe(df_cr, use_container_width=True, hide_index=True)

        fig = px.bar(
            df_cr, x="Страна",
            y=["Доля заказов %", "Доля поставок %", "Продажи от поставок %"],
            barmode="group",
            color_discrete_sequence=[colors["primary"], colors["accent"], colors["secondary"]],
        )
        show_chart(fig, colors, 340)

    col_t1, col_t2 = st.columns(2)

    with col_t1:
        delivery = tables.get("delivery_orders", [])
        if delivery:
            st.markdown("<div class='section-title'>Доставка и автосалоны</div>", unsafe_allow_html=True)
            st.dataframe(
                pd.DataFrame(delivery).rename(columns={
                    "country": "Страна", "code": "Код",
                    "in_delivery": "В доставке",
                    "pending_orders": "Ожидают",
                    "at_showrooms": "В автосалонах",
                    "purchased": "Получено", "sold": "Продано",
                }),
                use_container_width=True, hide_index=True,
            )

    with col_t2:
        fo = tables.get("factory_output", {})
        if fo:
            st.markdown("<div class='section-title'>Выпуск завода</div>", unsafe_allow_html=True)
            st.dataframe(pd.DataFrame([
                {"Показатель": "Успешно выпущено", "Значение": fo.get("successfully_produced", 0)},
                {"Показатель": "Успешно продано", "Значение": fo.get("successfully_sold", 0)},
                {"Показатель": "На складе", "Значение": fo.get("on_warehouse", 0)},
                {"Показатель": "В доставке", "Значение": fo.get("in_transport", 0)},
                {"Показатель": "В автосалонах", "Значение": fo.get("at_showrooms", 0)},
                {"Показатель": "Брак / утилизация", "Значение": fo.get("defective", 0)},
                {"Показатель": "Возвраты", "Значение": fo.get("returns", 0)},
            ]), use_container_width=True, hide_index=True)

    dealers = tables.get("dealers_summary", [])
    if dealers:
        st.markdown("<div class='section-title'>Дилерская сеть (7 центров)</div>", unsafe_allow_html=True)
        st.dataframe(
            pd.DataFrame(dealers).rename(columns={
                "name": "Дилер", "country_name": "Страна",
                "stock": "На складе", "demand": "Спрос",
                "sold": "Продано", "ordered": "Заказано",
            })[["Дилер", "Страна", "На складе", "Спрос", "Продано", "Заказано"]],
            use_container_width=True, hide_index=True,
        )


# =========================================================
# ВКЛАДКА 4 — ЗАВОД
# =========================================================
with tab4:
    if not factory:
        st.info("Данные завода появятся после запуска симуляции.")
    else:
        f1, f2, f3, f4 = st.columns(4)
        f1.metric("👷 Работников", factory.get("total_workers", 0))
        f2.metric("✅ На смене", factory.get("active_workers", 0))
        f3.metric("⏱ Отработано часов", f"{factory.get('total_work_hours', 0):,.0f}")
        f4.metric("🔧 Средняя сборка", f"{factory.get('avg_assembly_hours', 0)} ч")

        st.markdown("<div class='section-title'>Активность и зарплата</div>", unsafe_allow_html=True)
        ca, cb = st.columns(2)

        with ca:
            progress_bar("Уровень активности цеха", factory.get("activity_level_pct", 0))
            st.metric("💵 Фонд зарплаты / мес", f"${factory.get('total_payroll_usd', 0):,.0f}")
            st.metric("💰 Средняя зарплата", f"${factory.get('avg_salary_usd', 0):,.0f}")

            act = factory.get("activity_trend", [])
            if act:
                df_act = pd.DataFrame(act)
                fig = go.Figure()
                fig.add_trace(go.Scatter(
                    x=df_act["time"], y=df_act["activity"],
                    mode="lines", name="Активность %",
                    fill="tozeroy",
                    line=dict(color=colors["primary"], width=2.5, shape="spline"),
                ))
                show_chart(fig, colors, 280, "Тенденция активности")

        with cb:
            weekly = factory.get("weekly_production", [])
            if weekly:
                df_w = pd.DataFrame(weekly)
                fig = px.bar(
                    df_w, x="day", y="assembled",
                    labels={"day": "День", "assembled": "Собрано авто"},
                    color="assembled",
                    color_continuous_scale="Blues",
                )
                show_chart(fig, colors, 280, "Недельный выпуск")

            sectors = factory.get("sectors", [])
            if sectors:
                df_sec = pd.DataFrame(sectors)
                fig = px.pie(
                    df_sec, names="name", values="workers", hole=0.4,
                    title="Распределение персонала",
                    color_discrete_sequence=px.colors.sequential.Teal,
                )
                show_chart(fig, colors, 280)

        st.markdown("<div class='section-title'>Рабочие секторы</div>", unsafe_allow_html=True)
        if factory.get("sectors"):
            st.dataframe(
                pd.DataFrame(factory["sectors"]).rename(columns={
                    "name": "Сектор", "workers": "Работников",
                    "shift_hours": "Смена (ч)", "overtime_hours": "Переработка (ч)",
                    "salary_monthly_usd": "Зарплата USD", "payroll_usd": "Фонд сектора USD",
                }),
                use_container_width=True, hide_index=True,
            )

        col_m, col_r = st.columns(2)

        with col_m:
            st.markdown("<div class='section-title'>Производственные станки</div>", unsafe_allow_html=True)
            machines = factory.get("machines", [])
            if machines:
                for m in machines:
                    status = "🟢" if m.get("status") == "active" else "🟡"
                    st.markdown(
                        f"**{status} {m['name']}** — {m['sector']} · "
                        f"нагрузка **{m['load_pct']}%**"
                    )
                df_m = pd.DataFrame(machines)
                fig = px.bar(
                    df_m, x="name", y="load_pct", color="load_pct",
                    labels={"name": "Станок", "load_pct": "Нагрузка %"},
                    color_continuous_scale="Oranges",
                )
                show_chart(fig, colors, 260)

        with col_r:
            st.markdown("<div class='section-title'>Производственные роботы</div>", unsafe_allow_html=True)
            robots = factory.get("robots", [])
            if robots:
                st.dataframe(
                    pd.DataFrame(robots).rename(columns={
                        "name": "Робот", "sector": "Сектор",
                        "uptime_pct": "Аптайм %", "tasks_hour": "Задач/час",
                    }),
                    use_container_width=True, hide_index=True,
                )
                df_r = pd.DataFrame(robots)
                fig = go.Figure(data=[go.Pie(
                    labels=df_r["name"],
                    values=df_r["tasks_hour"],
                    hole=0.45,
                    textinfo="percent",
                )])
                show_chart(fig, colors, 260, "Загрузка роботов")


if st.session_state.running:
    time.sleep(0.35)
    st.rerun()