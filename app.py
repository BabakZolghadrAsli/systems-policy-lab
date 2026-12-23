"""Interactive policy scenario laboratory for the atmospheric carbon bathtub."""

import csv
import io
from pathlib import Path

import plotly.graph_objects as go
from shiny import App, reactive, render, req, ui
from shinywidgets import output_widget, render_plotly

from models.carbon_bathtub import simulate

START_YEAR = 2025
DEFAULT_POLICY = {"policy_start": 2030, "target_reduction": 0.80, "transition_years": 20}
DEFAULT_SYSTEM = {
    "end_year": 2100, "initial_carbon": 100.0,
    "baseline_emissions": 4.0, "removal_constant": 0.01,
}
COLORS = ["#D97735", "#7656AE", "#2375BA", "#B54D72", "#65833A", "#B88A27", "#9A4935", "#355B9C"]
VARIABLES = {
    "carbon": ("Excess atmospheric carbon", "Carbon units"),
    "emissions": ("Annual emissions", "Carbon units / year"),
    "removal": ("Natural removal", "Carbon units / year"),
    "net_accumulation": ("Net annual accumulation", "Carbon units / year"),
    "cumulative_emissions": ("Cumulative emissions", "Carbon units"),
    "cumulative_removals": ("Cumulative natural removal", "Carbon units"),
}
BASE_CHOICES = {"baseline": "No-intervention baseline", "draft": "Current policy"}
MAX_SAVED = 8


def headline(value, label, detail=""):
    return ui.div(ui.div(label, class_="metric-label"),
                  ui.div(value, class_="metric-number"),
                  ui.div(detail, class_="metric-detail"),
                  class_="metric")


def policy_caption(policy):
    if not policy["target_reduction"]:
        return "No emissions reduction"
    reduction = round(policy["target_reduction"] * 100)
    duration = policy["transition_years"]
    action = "immediate" if duration == 0 else f"{duration}-year transition"
    return f"{reduction}% reduction from {policy['policy_start']} · {action}"


app_ui = ui.page_fluid(
    ui.include_css(Path(__file__).parent / "assets" / "style.css"),
    ui.div(
        ui.div(ui.span("S", class_="brand-mark"), ui.span("Systems Policy Lab"), class_="brand"),
        ui.div("Environmental management & sustainability", class_="header-context"),
        class_="lab-header",
    ),
    ui.div(
        ui.div(
            ui.div("Climate & atmospheric carbon", class_="module-label"),
            ui.h1("The atmospheric carbon bathtub"),
            ui.p("Explore how emissions policies change the accumulation of carbon over time."),
            class_="intro",
        ),
        ui.div("Conceptual model · illustrative carbon units", class_="model-note"),
        class_="intro-row",
    ),
    ui.navset_tab(
        ui.nav_panel(
            "Scenario lab",
            ui.div(
                ui.div(
                    ui.div(
                        ui.h2("Design a policy"),
                        ui.input_text("scenario_name", "Scenario name", value="Early mitigation", width="100%"),
                        ui.input_slider("policy_start", "Implementation year", START_YEAR, 2150,
                                        value=2030, sep=""),
                        ui.input_slider("reduction", "Target emissions reduction (%)", 0, 100, value=80),
                        ui.input_slider("transition", "Transition period (years)", 0, 50, value=20),
                        ui.output_text("policy_timing", container=ui.div),
                        ui.div(
                            ui.input_action_button("save_scenario", "Save scenario", class_="btn-save"),
                            ui.input_action_button("reset_policy", "Reset policy", class_="btn-outline"),
                            class_="action-row",
                        ),
                        class_="panel policy-panel",
                    ),
                    ui.div(
                        ui.h2("System assumptions"),
                        ui.p("Shared by the baseline and every saved scenario.", class_="small-copy"),
                        ui.input_slider("horizon", "Simulation end year", 2050, 2150, value=2100, sep=""),
                        ui.input_numeric("initial_carbon", "Initial carbon stock", 100, min=0, max=10000, step=10),
                        ui.input_numeric("baseline_emissions", "Baseline annual emissions", 4, min=0, max=1000, step=0.1),
                        ui.input_slider("removal_pct", "Natural removal (% of stock per year)",
                                        0, 10, value=1, step=0.1),
                        ui.input_action_button("reset_system", "Restore assumptions", class_="btn-outline"),
                        class_="panel",
                    ),
                    class_="sidebar-column",
                ),
                ui.div(
                    ui.output_ui("metrics"),
                    ui.div(
                        ui.div(ui.h2("Scenario comparison"),
                               ui.input_select("variable", "Display variable",
                                               {key: value[0] for key, value in VARIABLES.items()},
                                               selected="carbon", width="100%"),
                               class_="chart-heading"),
                        output_widget("comparison", height="390px"),
                        ui.div(
                            ui.input_checkbox_group("visible", "Show scenarios", BASE_CHOICES,
                                                    selected=list(BASE_CHOICES), inline=True),
                            class_="legend-control",
                        ),
                        ui.div(
                            ui.input_select("remove_id", "Manage saved scenarios", {"": "Select a scenario"}, width="100%"),
                            ui.input_action_button("remove_scenario", "Remove", class_="btn-outline"),
                            ui.input_action_button("clear_scenarios", "Clear saved", class_="btn-outline"),
                            ui.download_button("download_csv", "Export CSV", class_="btn-outline"),
                            class_="manage-row",
                        ),
                        class_="panel chart-panel",
                    ),
                    ui.div(
                        ui.div(
                            ui.h2("Explore the stock and flows"),
                            ui.input_slider("inspect_year", "Inspect current policy in year", START_YEAR,
                                            2100, value=2050, sep=""),
                            class_="diagram-heading",
                        ),
                        ui.output_ui("stock_flow"),
                        ui.output_ui("stock_explanation"),
                        class_="panel",
                    ),
                    ui.div(
                        ui.h2("Compare outcomes"),
                        ui.p("Metrics are shown for the entire simulation period. Saved scenarios retain their policy parameters.", class_="small-copy"),
                        ui.output_ui("comparison_table"),
                        class_="panel",
                    ),
                    class_="main-column",
                ),
                class_="dashboard-grid",
            ),
        ),
        ui.nav_panel(
            "Model & learning",
            ui.div(
                ui.div(
                    ui.h2("Model structure"),
                    ui.p("The atmospheric carbon stock increases through emissions and decreases through natural removal. Removal is proportional to the excess carbon stock, forming a balancing feedback loop."),
                    ui.div("C(t + 1) = C(t) + E(t) − k × C(t)", class_="equation"),
                    ui.div("R(t) = k × C(t)", class_="equation"),
                    ui.tags.dl(
                        ui.tags.dt("C(t)"), ui.tags.dd("Excess atmospheric carbon, measured in illustrative carbon units."),
                        ui.tags.dt("E(t)"), ui.tags.dd("Annual emissions, in carbon units per year."),
                        ui.tags.dt("R(t)"), ui.tags.dd("Annual natural removal, in carbon units per year."),
                        ui.tags.dt("k"), ui.tags.dd("Natural removal constant, per year."),
                    ),
                    ui.h3("Policy representation"),
                    ui.p("Emissions decline linearly from their baseline rate once the intervention begins, reaching the target reduction after the transition period. A zero-year transition applies the full reduction immediately."),
                    ui.h3("Assumptions and limitations"),
                    ui.p("This is an exploratory one-stock model, not a calibrated carbon-cycle or climate projection. Its default values are synthetic, and it does not represent land–ocean partitioning, nonlinear sinks, temperature, policy costs or other greenhouse gases."),
                    ui.p("The annual Euler time step uses the start-of-year flow rates. Cumulative quantities cover the period from the start of 2025 to the start of the reported year."),
                    class_="panel learning-panel",
                ),
                ui.div(
                    ui.h2("Learning challenges"),
                    ui.tags.ol(
                        ui.tags.li(ui.strong("Stocks and flows"), ui.p("Predict what happens to atmospheric carbon if emissions fall by 30%. Compare your prediction with the simulation.")),
                        ui.tags.li(ui.strong("Timing"), ui.p("Save an early and a delayed policy with equal reduction targets. Compare peak carbon and cumulative emissions.")),
                        ui.tags.li(ui.strong("Equilibrium"), ui.p("In the absence of a policy, find the stock at which natural removal matches emissions.")),
                        ui.tags.li(ui.strong("Uncertainty"), ui.p("Change the natural removal constant. Which policy outcomes are sensitive to this shared assumption?")),
                    ),
                    ui.h2("Model origin"),
                    ui.p("The one-stock model is inspired by James Houghton's atmospheric bathtub example in the PySD Cookbook. The policy interface and scenario management extend this conceptual structure for teaching."),
                    class_="panel learning-panel",
                ),
                class_="about-grid",
            ),
        ),
        id="lab_tabs",
    ),
    ui.div("Systems Policy Lab · Atmospheric carbon module", class_="footer"),
    title="Systems Policy Lab | Atmospheric carbon",
)


def server(input, output, session):
    saved = reactive.Value(())
    counter = reactive.Value(0)

    @reactive.calc
    def system():
        ui_value = {
            "end_year": int(input.horizon()),
            "initial_carbon": float(input.initial_carbon() or 0),
            "baseline_emissions": float(input.baseline_emissions() or 0),
            "removal_constant": float(input.removal_pct()) / 100,
        }
        # Numeric inputs may be typed directly; report invalid values instead of simulating them.
        if not (0 <= ui_value["initial_carbon"] <= 10000 and
                0 <= ui_value["baseline_emissions"] <= 1000):
            ui.notification_show("Enter nonnegative values within the system input ranges.", type="warning")
            req(False)
        return ui_value

    @reactive.calc
    def policy():
        return {
            "policy_start": int(input.policy_start()),
            "target_reduction": float(input.reduction()) / 100,
            "transition_years": int(input.transition()),
        }

    @reactive.calc
    def scenarios():
        items = [
            {"id": "baseline", "name": BASE_CHOICES["baseline"], "color": "#7A8795",
             "policy": {**DEFAULT_POLICY, "target_reduction": 0.0}},
            {"id": "draft", "name": BASE_CHOICES["draft"], "color": "#007D79", "policy": policy()},
            *saved(),
        ]
        return [
            dict(item, rows=simulate(start_year=START_YEAR, **system(), **item["policy"]))
            for item in items
        ]

    def sync_choices(items, visible, added=None):
        choices = {**BASE_CHOICES, **{item["id"]: item["name"] for item in items}}
        selection = [key for key in visible if key in choices]
        if added:
            selection.append(added)
        ui.update_checkbox_group("visible", choices=choices, selected=selection)
        ui.update_select("remove_id", choices={"": "Select a scenario",
                                              **{item["id"]: item["name"] for item in items}}, selected="")

    @reactive.effect
    @reactive.event(input.save_scenario)
    def save_scenario():
        items = saved()
        if len(items) >= MAX_SAVED:
            ui.notification_show(f"Save up to {MAX_SAVED} scenarios. Remove one before adding another.", type="warning")
            return
        name = input.scenario_name().strip()
        all_names = [x.casefold() for x in BASE_CHOICES.values()] + [x["name"].casefold() for x in items]
        if not name or len(name) > 45:
            ui.notification_show("Enter a scenario name of 1–45 characters.", type="warning")
            return
        if name.casefold() in all_names:
            ui.notification_show("Choose a unique scenario name.", type="warning")
            return
        index = counter() + 1
        counter.set(index)
        key = f"scenario_{index}"
        used_colors = {item["color"] for item in items}
        color = next(color for color in COLORS if color not in used_colors)
        new_item = {"id": key, "name": name, "color": color, "policy": dict(policy())}
        updated = (*items, new_item)
        saved.set(updated)
        sync_choices(updated, input.visible() or (), added=key)
        ui.notification_show(f'Saved "{name}".', type="message")

    @reactive.effect
    @reactive.event(input.remove_scenario)
    def remove_scenario():
        key = input.remove_id()
        if not key:
            ui.notification_show("Choose a saved scenario to remove.", type="warning")
            return
        updated = tuple(item for item in saved() if item["id"] != key)
        saved.set(updated)
        sync_choices(updated, input.visible() or ())

    @reactive.effect
    @reactive.event(input.clear_scenarios)
    def clear_scenarios():
        saved.set(())
        counter.set(0)
        sync_choices((), tuple(BASE_CHOICES))

    @reactive.effect
    @reactive.event(input.reset_policy)
    def reset_policy():
        ui.update_text("scenario_name", value="Early mitigation")
        ui.update_slider("policy_start", value=DEFAULT_POLICY["policy_start"])
        ui.update_slider("reduction", value=DEFAULT_POLICY["target_reduction"] * 100)
        ui.update_slider("transition", value=DEFAULT_POLICY["transition_years"])

    @reactive.effect
    @reactive.event(input.reset_system)
    def reset_system():
        ui.update_slider("horizon", value=DEFAULT_SYSTEM["end_year"])
        ui.update_numeric("initial_carbon", value=DEFAULT_SYSTEM["initial_carbon"])
        ui.update_numeric("baseline_emissions", value=DEFAULT_SYSTEM["baseline_emissions"])
        ui.update_slider("removal_pct", value=DEFAULT_SYSTEM["removal_constant"] * 100)

    @reactive.effect
    @reactive.event(input.horizon)
    def update_inspection_year():
        ui.update_slider("inspect_year", max=int(input.horizon()),
                         value=min(int(input.inspect_year()), int(input.horizon())))

    @render.text
    def policy_timing():
        p = policy()
        year = p["policy_start"] + p["transition_years"]
        if p["target_reduction"] == 0:
            return "Emissions remain at their baseline rate."
        if p["policy_start"] > system()["end_year"]:
            return "Policy starts after the simulation ends."
        if year > system()["end_year"]:
            return f"Target reached in {year}, beyond the simulation horizon."
        return f"Full target reduction reached in {year}."

    @render.ui
    def metrics():
        baseline, draft = scenarios()[:2]
        rows = draft["rows"]
        final = rows[-1]["carbon"]
        final_baseline = baseline["rows"][-1]["carbon"]
        peak = max(rows, key=lambda row: row["carbon"])
        reduction = final_baseline - final
        return ui.div(
            headline(f"{final:,.2f}", f"Carbon in {rows[-1]['year']}", "Current policy"),
            headline(f"{reduction:,.2f}", "Less carbon than baseline", f"At the start of {rows[-1]['year']}"),
            headline(f"{peak['carbon']:,.2f}", "Peak carbon stock", f"Year {peak['year']}"),
            class_="metric-grid",
        )

    @render_plotly
    def comparison():
        variable = input.variable()
        _, units = VARIABLES[variable]
        visible = set(input.visible() or ())
        fig = go.Figure()
        for item in scenarios():
            if item["id"] in visible:
                rows = item["rows"]
                fig.add_trace(go.Scatter(
                    x=[row["year"] for row in rows],
                    y=[row[variable] for row in rows],
                    name=item["name"], mode="lines",
                    line={"color": item["color"], "width": 3 if item["id"] != "baseline" else 2.5,
                          "dash": "dash" if item["id"] == "baseline" else "solid"},
                    hovertemplate="%{x}: %{y:.2f}<extra>%{fullData.name}</extra>",
                ))
        if not visible:
            fig.add_annotation(text="Select a scenario to display.", x=0.5, y=0.5, showarrow=False,
                               xref="paper", yref="paper")
        if variable == "net_accumulation":
            fig.add_hline(y=0, line_dash="dot", line_color="#98A4AC")
        fig.update_layout(
            template="plotly_white", autosize=True,
            margin={"l": 20, "r": 20, "t": 12, "b": 20},
            xaxis={"title": "Year", "tickformat": "d", "showgrid": False},
            yaxis={"title": units, "gridcolor": "#E4EAE9", "zerolinecolor": "#BCC9C6"},
            font={"family": "Arial, sans-serif", "color": "#284544", "size": 12},
            legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "x": 0},
            hovermode="x unified", paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF",
        )
        return fig

    @reactive.calc
    def inspected():
        rows = scenarios()[1]["rows"]
        year = max(START_YEAR, min(int(input.inspect_year()), rows[-1]["year"]))
        return rows[year - START_YEAR], max(row["carbon"] for row in rows)

    @render.ui
    def stock_flow():
        row, maximum = inspected()
        fill = round(100 * row["carbon"] / maximum, 1) if maximum else 0
        def flow(label, value):
            return ui.div(ui.div(label, class_="flow-label"),
                          ui.strong(f"{value:.2f}"), ui.span("units/year"), class_="flow-card")
        return ui.div(
            flow("Emissions", row["emissions"]),
            ui.div("→", class_="flow-arrow"),
            ui.div(
                ui.div(style=f"height: {fill}%;", class_="tank-fill"),
                ui.div(ui.span("Atmospheric stock"), ui.strong(f"{row['carbon']:.2f}"),
                       ui.span("carbon units"), class_="tank-label"),
                class_="tank",
            ),
            ui.div("→", class_="flow-arrow"),
            flow("Natural removal", row["removal"]),
            class_="flow-diagram",
        )

    @render.ui
    def stock_explanation():
        row, _ = inspected()
        net = row["net_accumulation"]
        behaviour = "accumulating" if net > 1e-8 else "declining" if net < -1e-8 else "at equilibrium"
        return ui.div(
            ui.strong(f"Year {row['year']}: carbon is {behaviour}."),
            f" Net annual accumulation is {net:+.2f} carbon units/year. "
            "Tank fill is relative to the current policy's peak stock, not a physical capacity.",
            class_="diagram-caption",
        )

    @render.ui
    def comparison_table():
        rows = []
        for item in scenarios():
            values = item["rows"]
            final = values[-1]
            peak = max(values, key=lambda row: row["carbon"])
            rows.append(ui.tags.tr(
                ui.tags.td(ui.div(item["name"], class_="table-name"), ui.div(policy_caption(item["policy"]), class_="table-note")),
                ui.tags.td(f"{final['carbon']:.2f}"),
                ui.tags.td(f"{peak['carbon']:.2f} ({peak['year']})"),
                ui.tags.td(f"{final['cumulative_emissions']:.2f}"),
            ))
        return ui.div(ui.tags.table(
            ui.tags.thead(ui.tags.tr(ui.tags.th("Scenario"), ui.tags.th("Final stock"),
                                     ui.tags.th("Peak stock (year)"), ui.tags.th("Cumulative emissions"))),
            ui.tags.tbody(*rows), class_="outcome-table"), class_="table-wrap")

    @getattr(render, "download_button", render.download)(filename="atmospheric_carbon_scenarios.csv")
    def download_csv():
        buffer = io.StringIO()
        fields = ["scenario", "policy_start", "target_reduction", "transition_years",
                  "initial_carbon", "baseline_emissions", "removal_constant", "end_year",
                  "year", "carbon", "emissions", "removal", "net_accumulation",
                  "cumulative_emissions", "cumulative_removals"]
        writer = csv.DictWriter(buffer, fieldnames=fields)
        writer.writeheader()
        for item in scenarios():
            for row in item["rows"]:
                writer.writerow({"scenario": item["name"], **item["policy"], **system(), **row})
        yield buffer.getvalue()


app = App(app_ui, server)
