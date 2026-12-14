from pathlib import Path
import base64
import io

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from dash import Dash, html, dcc, Input, Output, State
import dash


# =====================================================
# 1. LOAD DATA
# =====================================================

DATA_PATH = Path("data") / "googleplaystore_cleaned.csv"
df = pd.read_csv(DATA_PATH)

df["Rating"] = pd.to_numeric(df["Rating"], errors="coerce")

df["Reviews"] = pd.to_numeric(
    df["Reviews"].astype(str).str.replace(",", "", regex=False),
    errors="coerce"
)

# Convert install counts to numeric lower-bound estimates.
# Handles values such as 1,000+ and values already stored as numbers.
df["Installs_numeric"] = pd.to_numeric(
    df["Installs"].astype(str).str.replace(r"[,+]", "", regex=True),
    errors="coerce"
)

# Standardize app type and category labels
df["Type"] = df["Type"].astype(str).str.strip().str.title()
df["Category"] = df["Category"].astype(str).str.strip().str.upper()
df.loc[df["Category"].isin(["", "NAN", "NONE"]), "Category"] = pd.NA
df["App"] = df["App"].astype(str).str.strip()


def prepare_uploaded_data(uploaded_df):
    """Validate and prepare a CSV using the columns required by the charts."""
    required_columns = [
        "App", "Category", "Rating", "Reviews", "Installs", "Type"
    ]

    missing_columns = [
        column for column in required_columns
        if column not in uploaded_df.columns
    ]

    if missing_columns:
        raise ValueError(
            "Missing required columns: " + ", ".join(missing_columns)
        )

    prepared = uploaded_df.copy()

    prepared["Rating"] = pd.to_numeric(
        prepared["Rating"], errors="coerce"
    )

    prepared["Reviews"] = pd.to_numeric(
        prepared["Reviews"].astype(str).str.replace(",", "", regex=False),
        errors="coerce"
    )

    prepared["Installs_numeric"] = pd.to_numeric(
        prepared["Installs"].astype(str).str.replace(r"[,+]", "", regex=True),
        errors="coerce"
    )

    prepared["Type"] = (
        prepared["Type"].astype(str).str.strip().str.title()
    )

    prepared["Category"] = (
        prepared["Category"].astype(str).str.strip().str.upper()
    )

    prepared.loc[
        prepared["Category"].isin(["", "NAN", "NONE"]), "Category"
    ] = pd.NA

    prepared["App"] = prepared["App"].astype(str).str.strip()

    prepared = prepared.dropna(subset=["Category"])
    prepared = prepared[prepared["App"].ne("")]

    if prepared.empty:
        raise ValueError("The CSV does not contain any usable app rows.")

    return prepared


def calculate_install_summary(data):
    valid = data.dropna(
        subset=["Category", "Type", "Installs_numeric"]
    ).copy()

    valid = valid[
        (valid["Installs_numeric"] > 0)
        & valid["Type"].isin(["Free", "Paid"])
    ]

    return (
        valid.groupby(["Category", "Type"])["Installs_numeric"]
        .median()
        .reset_index(name="Median Installs")
    )


# =====================================================
# 2. SUMMARY METRICS
# =====================================================

total_apps = len(df)
total_categories = df["Category"].nunique()
average_rating = df["Rating"].mean()


# =====================================================
# 3. SHARED FILTERING FUNCTIONS
# =====================================================

def get_filtered_data(data, selected_categories, app_type="All"):

    filtered = data[
        data["Category"].isin(selected_categories or [])
    ].copy()

    if app_type in ["Free", "Paid"]:
        filtered = filtered[
            filtered["Type"] == app_type
        ]

    return filtered


def get_category_counts(data, selected_categories, app_type="All"):

    filtered = get_filtered_data(
        data,
        selected_categories,
        app_type
    )

    return (
        filtered.groupby("Category")["App"]
        .nunique()
        .reset_index(name="Number of Apps")
        .sort_values("Number of Apps", ascending=True)
    )


# =====================================================
# 4. CHART 1: APP CATEGORY COUNTS
# =====================================================

category_counts = get_category_counts(
    df,
    sorted(df["Category"].dropna().unique())
)

fig_category = px.bar(
    category_counts,
    x="Number of Apps",
    y="Category",
    orientation="h",
    title="App Counts Vary Across Categories",
    labels={
        "Number of Apps": "Number of Apps",
        "Category": "App Category",
    },
)

fig_category.update_layout(
    template="plotly_white",
    title_x=0.5,
    height=650,
    margin=dict(l=150, r=30, t=70, b=40),
    yaxis=dict(automargin=True),
    clickmode="event",
)


# =====================================================
# 5. CHART 2: RATING DISTRIBUTIONS
# =====================================================

rating_data = df.dropna(subset=["Rating"]).copy()


def create_rating_chart(
    data,
    selected_categories,
    app_type="All",
    highlighted_category=None
):

    filtered_data = get_filtered_data(
        data,
        selected_categories,
        app_type
    )

    filtered_data = filtered_data.dropna(
        subset=["Rating"]
    ).copy()

    category_order = sorted(
        filtered_data["Category"].dropna().unique()
    )

    fig = go.Figure()

    category_positions = {
        category: position
        for position, category in enumerate(category_order)
    }

    for category in category_order:

        category_data = filtered_data[
            filtered_data["Category"] == category
        ]

        ratings = category_data["Rating"]

        q1 = ratings.quantile(0.25)
        median = ratings.quantile(0.50)
        q3 = ratings.quantile(0.75)

        iqr = q3 - q1

        lower_limit = q1 - 1.5 * iqr
        upper_limit = q3 + 1.5 * iqr

        non_outliers = ratings[
            (ratings >= lower_limit) &
            (ratings <= upper_limit)
        ]

        lower_whisker = non_outliers.min()
        upper_whisker = non_outliers.max()

        y = category_positions[category]
        box_half_height = 0.22

        # Highlight the category selected in Chart 1
        is_highlighted = category == highlighted_category

        line_color = (
            "#E76F51" if is_highlighted else "#636EFA"
        )

        fill_color = (
            "rgba(231,111,81,0.55)"
            if is_highlighted
            else "rgba(99,110,250,0.45)"
        )

        line_width = 3 if is_highlighted else 2

        # Lower whisker
        fig.add_shape(
            type="line",
            x0=lower_whisker,
            x1=q1,
            y0=y,
            y1=y,
            line=dict(
                color=line_color,
                width=line_width
            ),
        )

        # Upper whisker
        fig.add_shape(
            type="line",
            x0=q3,
            x1=upper_whisker,
            y0=y,
            y1=y,
            line=dict(
                color=line_color,
                width=line_width
            ),
        )

        # Whisker caps
        for whisker in [lower_whisker, upper_whisker]:

            fig.add_shape(
                type="line",
                x0=whisker,
                x1=whisker,
                y0=y - box_half_height,
                y1=y + box_half_height,
                line=dict(
                    color=line_color,
                    width=line_width
                ),
            )

        # Box
        fig.add_shape(
            type="rect",
            x0=q1,
            x1=q3,
            y0=y - box_half_height,
            y1=y + box_half_height,
            line=dict(
                color=line_color,
                width=line_width
            ),
            fillcolor=fill_color,
        )

        # Median
        median_color = (
            "#9C3D2B" if is_highlighted else "#3949AB"
        )

        fig.add_shape(
            type="line",
            x0=median,
            x1=median,
            y0=y - box_half_height,
            y1=y + box_half_height,
            line=dict(
                color=median_color,
                width=line_width
            ),
        )

        # Hover targets for individual statistics
        statistics = [
            ("Lower whisker", lower_whisker),
            ("Q1", q1),
            ("Median", median),
            ("Q3", q3),
            ("Upper whisker", upper_whisker),
        ]

        for stat_name, stat_value in statistics:

            fig.add_trace(
                go.Scatter(
                    x=[stat_value],
                    y=[y],
                    mode="markers",
                    marker=dict(
                        size=16,
                        color="rgba(99,110,250,0.01)",
                    ),
                    hovertemplate=(
                        "<b>" + category + "</b><br>"
                        + stat_name + ": %{x:.2f}"
                        + "<extra></extra>"
                    ),
                    showlegend=False,
                )
            )

        # Outliers
        outliers = category_data[
            (category_data["Rating"] < lower_whisker) |
            (category_data["Rating"] > upper_whisker)
        ]

        if not outliers.empty:

            fig.add_trace(
                go.Scatter(
                    x=outliers["Rating"],
                    y=[y] * len(outliers),
                    mode="markers",
                    marker=dict(
                        size=7,
                        color="#EF806F",
                        opacity=0.85,
                    ),
                    customdata=outliers[["App"]].fillna(
                        "Unknown app"
                    ).to_numpy(),
                    hovertemplate=(
                        "<b>%{customdata[0]}</b><br>"
                        "Category: " + category + "<br>"
                        "Rating: %{x:.2f}"
                        "<extra></extra>"
                    ),
                    showlegend=False,
                )
            )

    chart_height = max(
        350,
        len(category_order) * 45 + 100
    )

    fig.update_layout(
        template="plotly_white",
        title="Rating Distributions Differ Across Categories",
        title_x=0.5,
        height=chart_height,
        margin=dict(l=150, r=30, t=70, b=40),
        hoverlabel=dict(
            bgcolor="white",
            font_size=13,
            font_family="Arial",
        ),
        xaxis=dict(
            title="App Rating",
            range=[0.85, 5.15],
            tickvals=[
                1, 1.5, 2, 2.5, 3,
                3.5, 4, 4.5, 5
            ],
        ),
        yaxis=dict(
            title="App Category",
            tickmode="array",
            tickvals=list(range(len(category_order))),
            ticktext=category_order,
            range=[
                len(category_order) - 0.5,
                -0.5,
            ],
            automargin=True,
        ),
    )

    return fig


fig_rating = create_rating_chart(
    df,
    sorted(rating_data["Category"].dropna().unique())
)


# =====================================================
# 6. CHART 3: REVIEWS VS. RATINGS
# =====================================================

reviews_rating_data = df.dropna(
    subset=["Rating", "Reviews", "Category", "App"]
).copy()

reviews_rating_data = reviews_rating_data[
    reviews_rating_data["Reviews"] > 0
]


def create_reviews_rating_chart(
    data,
    selected_categories,
    app_type="All",
    highlighted_category=None
):

    filtered_data = get_filtered_data(
        data,
        selected_categories,
        app_type
    )

    filtered_data = filtered_data.dropna(
        subset=["Rating", "Reviews", "Category", "App"]
    ).copy()

    filtered_data = filtered_data[
        filtered_data["Reviews"] > 0
    ]

    color_palette = (
        px.colors.qualitative.Alphabet
        + px.colors.qualitative.Dark24
    )

    fig = px.scatter(
        filtered_data,
        x="Reviews",
        y="Rating",
        color="Category",
        hover_name="App",
        hover_data={
            "Category": True,
            "Reviews": ":,",
            "Rating": ":.2f",
        },
        labels={
            "Reviews": "Number of Reviews",
            "Rating": "App Rating",
            "Category": "App Category",
        },
        color_discrete_sequence=color_palette,
        title="Review Volume and Ratings Across Apps",
        opacity=0.65,
    )

    fig.update_traces(
        marker=dict(size=5)
    )

    # Show only the category selected in Chart 1.
    # If no category is highlighted, show all categories
    # selected in the dropdown.
    if highlighted_category:

        for trace in fig.data:

            if trace.name == highlighted_category:
                trace.visible = True
            else:
                trace.visible = False

    fig.update_layout(
        template="plotly_white",
        title_x=0.5,
        height=650,
        margin=dict(l=70, r=180, t=70, b=60),
        xaxis=dict(
            title="Number of Reviews (Log Scale)",
            type="log",
        ),
        yaxis=dict(
            title="App Rating",
            range=[0.85, 5.15],
            tickvals=[1, 2, 3, 4, 5],
        ),
        legend=dict(
            title="App Category",
            font=dict(size=9),
            itemsizing="constant",
        ),
    )

    return fig


fig_reviews_rating = create_reviews_rating_chart(
    df,
    sorted(reviews_rating_data["Category"].dropna().unique())
)


# =====================================================
# 7. CHART 4: FREE VS. PAID INSTALL COMPARISON
# =====================================================

install_summary = calculate_install_summary(df)

category_order = (
    install_summary
    .groupby("Category")["Median Installs"]
    .mean()
    .sort_values(ascending=False)
    .index
    .tolist()
)

initial_chart4_data = install_summary.to_dict("records")


# =====================================================
# 8. DASH APPLICATION
# =====================================================

app = Dash(
    __name__,
    external_scripts=[
        "https://d3js.org/d3.v7.min.js"
    ],
)

server = app.server

app.layout = html.Div(
    [

        html.H1(
            "Understanding the Google Play Store Marketplace"
        ),

        html.P(
            "An interactive analysis of app categories, ratings, "
            "popularity, and pricing."
        ),

        html.Hr(),

        # Summary metrics
        html.H2("Marketplace Overview"),

        html.Div(
            [
                html.Div(
                    [
                        html.H3("Total Apps"),
                        html.H2(f"{total_apps:,}"),
                    ],
                    className="summary-card",
                ),

                html.Div(
                    [
                        html.H3("Categories"),
                        html.H2(f"{total_categories:,}"),
                    ],
                    className="summary-card",
                ),

                html.Div(
                    [
                        html.H3("Average Rating"),
                        html.H2(f"{average_rating:.2f} / 5"),
                    ],
                    className="summary-card",
                ),
            ],
            style={
                "display": "flex",
                "gap": "20px",
                "marginBottom": "30px",
            },
        ),

        # -------------------------------------------------
        # CSV UPLOAD
        # -------------------------------------------------

        html.H2(
            "Upload Your Dataset",
            style={"marginTop": "35px"}
        ),

        html.P(
            "Upload a CSV file containing the required app "
            "information to update the visualizations."
        ),

        dcc.Upload(
            id="upload-data",
            children=html.Div(
                [
                    "Drag and drop a CSV file here or ",
                    html.A("select a file")
                ]
            ),
            style={
                "width": "100%",
                "height": "70px",
                "lineHeight": "70px",
                "borderWidth": "1px",
                "borderStyle": "dashed",
                "borderRadius": "8px",
                "textAlign": "center",
                "marginBottom": "10px",
                "cursor": "pointer",
            },
            multiple=False,
            accept=".csv",
        ),

        html.Div(
            "Using the default Google Play Store dataset.",
            id="upload-status",
            style={
                "marginBottom": "25px",
                "color": "#555",
            },
        ),

        # Store the uploaded dataset for this browser session.
        dcc.Store(
            id="uploaded-data",
            data=None
        ),

        # Shared filters
        html.H2(
            "App Category Analysis",
            style={
                "marginTop": "45px",
                "marginBottom": "25px",
            },
        ),

        html.Label("Filter by app category:"),

        html.P(
            "Question this control answers: Which app categories "
            "should be included in the analysis?",
            style={
                "color": "#555",
                "marginTop": "5px"
            },
        ),

        dcc.Dropdown(
            id="category-filter",
            options=[
                {"label": category, "value": category}
                for category in sorted(
                    df["Category"].dropna().unique()
                )
            ],
            value=sorted(
                df["Category"].dropna().unique()
            ),
            multi=True,
            placeholder="Select categories...",
            style={"marginBottom": "20px"},
        ),

        html.Label("Filter by app type:"),

        html.P(
            "Question this control answers: How do the category "
            "counts, rating distributions, and review patterns differ "
            "when looking at all apps, only free apps, or only paid apps?",
            style={
                "color": "#555",
                "marginTop": "5px"
            },
        ),

        dcc.RadioItems(
            id="app-type-filter",
            options=[
                {"label": "All apps", "value": "All"},
                {"label": "Free apps", "value": "Free"},
                {"label": "Paid apps", "value": "Paid"},
            ],
            value="All",
            inline=True,
            labelStyle={
                "display": "inline-block",
                "marginRight": "22px"
            },
            style={"marginBottom": "22px"},
        ),

        html.Div(
            [
                html.Button(
                    "Clear category highlight",
                    id="clear-category-highlight",
                    n_clicks=0,
                    style={
                        "padding": "8px 14px",
                        "cursor": "pointer"
                    },
                ),

                html.Span(
                    "  Click a bar in Chart 1 to highlight that category in Chart 2 "
                    "and focus only on that category in Chart 3. Clear the category "
                    "highlight to view all categories selected in the dropdown again.",
                    style={
                        "marginLeft": "12px",
                        "color": "#555"
                    },
                ),
            ],
            style={"marginBottom": "15px"},
        ),

        dcc.Store(
            id="highlighted-category",
            data=None
        ),

        # Chart 1
        dcc.Graph(
            id="category-chart",
            figure=fig_category,
        ),

        # Chart 2
        html.H2(
            "App Rating Analysis",
            style={"marginTop": "60px"},
        ),

        dcc.Graph(
            id="rating-chart",
            figure=fig_rating,
        ),

        # Chart 3
        html.H2(
            "Reviews and Ratings Analysis",
            style={"marginTop": "60px"},
        ),

        html.P(
            "Explore the relationship between the number of reviews "
            "an app receives and its user rating. The horizontal axis "
            "uses a logarithmic scale to accommodate large differences "
            "in review volume."
        ),

        dcc.Graph(
            id="reviews-rating-chart",
            figure=fig_reviews_rating,
        ),

        # Chart 4: Custom D3 visualization
        html.H2(
            "Free vs. Paid App Install Patterns",
            style={"marginTop": "60px"},
        ),

        html.P(
            "Compare the approximate median install counts of free "
            "and paid apps across categories. Install values are "
            "approximations based on the lower bounds of the dataset's "
            "install-count ranges."
        ),

        html.Div(
            id="custom-d3-chart",
            style={
                "width": "100%",
                "minHeight": "450px",
                "marginTop": "20px",
            },
        ),

        # Store data used by the D3 visualization
        dcc.Store(
            id="chart4-data",
            data=initial_chart4_data,
        ),

        # Hidden output used to trigger the D3 rendering function
        html.Div(
            id="chart4-render-status",
            style={"display": "none"},
        ),

    ],
    style={
        "fontFamily": "Arial",
        "padding": "30px",
        "maxWidth": "1200px",
        "margin": "auto",
    },
)


# =====================================================
# 9. CALLBACK: CSV UPLOAD
# =====================================================

@app.callback(
    Output("uploaded-data", "data"),
    Output("upload-status", "children"),
    Input("upload-data", "contents"),
    State("upload-data", "filename"),
    prevent_initial_call=True,
)
def upload_csv(contents, filename):

    if contents is None:
        return dash.no_update, dash.no_update

    try:
        # Decode the uploaded CSV file
        content_type, content_string = contents.split(",")

        decoded = base64.b64decode(content_string)

        uploaded_df = pd.read_csv(
            io.StringIO(decoded.decode("utf-8-sig"))
        )

        # Validate and prepare the uploaded dataset
        prepared_df = prepare_uploaded_data(uploaded_df)

        # Convert the dataframe into records for Dash storage
        records = prepared_df.to_dict("records")

        return (
            records,
            f"Successfully uploaded: {filename} "
            f"({len(prepared_df):,} rows)."
        )

    except Exception as error:

        return (
            dash.no_update,
            f"Upload failed: {str(error)}"
        )


# =====================================================
# 10. CALLBACK: UPDATE CATEGORY OPTIONS
# =====================================================

@app.callback(
    Output("category-filter", "options"),
    Output("category-filter", "value"),
    Input("uploaded-data", "data"),
    prevent_initial_call=True,
)
def update_category_options(uploaded_records):

    if uploaded_records is None:
        return dash.no_update, dash.no_update

    uploaded_df = pd.DataFrame(uploaded_records)

    available_categories = sorted(
        uploaded_df["Category"].dropna().unique()
    )

    options = [
        {"label": category, "value": category}
        for category in available_categories
    ]

    # Select all categories from the newly uploaded dataset
    return options, available_categories


# =====================================================
# 11. CALLBACK: CATEGORY BAR CHART
# =====================================================

@app.callback(
    Output("category-chart", "figure"),
    Input("category-filter", "value"),
    Input("app-type-filter", "value"),
    Input("highlighted-category", "data"),
    Input("uploaded-data", "data"),
)
def update_category_chart(
    selected_categories,
    app_type,
    highlighted_category,
    uploaded_records
):

    current_df = (
        pd.DataFrame(uploaded_records)
        if uploaded_records is not None
        else df
    )

    filtered = current_df[
        current_df["Category"].isin(selected_categories or [])
    ].copy()

    if app_type in ["Free", "Paid"]:
        filtered = filtered[
            filtered["Type"] == app_type
        ]

    filtered_data = (
        filtered.groupby("Category")["App"]
        .nunique()
        .reset_index(name="Number of Apps")
        .sort_values("Number of Apps", ascending=True)
    )

    chart_height = max(
        350,
        len(filtered_data) * 35 + 100
    )

    colors = [
        "#E76F51" if category == highlighted_category else "#636EFA"
        for category in filtered_data["Category"]
    ]

    fig = px.bar(
        filtered_data,
        x="Number of Apps",
        y="Category",
        orientation="h",
        title="App Counts Vary Across Categories",
        labels={
            "Number of Apps": "Number of Apps",
            "Category": "App Category",
        },
    )

    fig.update_traces(
        marker_color=colors
    )

    fig.update_layout(
        template="plotly_white",
        title_x=0.5,
        height=chart_height,
        margin=dict(l=150, r=30, t=70, b=40),
        yaxis=dict(automargin=True),
        clickmode="event",
    )

    return fig


# =====================================================
# 12. CALLBACK: RATING CHART
# =====================================================

@app.callback(
    Output("rating-chart", "figure"),
    Input("category-filter", "value"),
    Input("app-type-filter", "value"),
    Input("highlighted-category", "data"),
    Input("uploaded-data", "data"),
)
def update_rating_chart(
    selected_categories,
    app_type,
    highlighted_category,
    uploaded_records
):

    current_df = (
        pd.DataFrame(uploaded_records)
        if uploaded_records is not None
        else df
    )

    return create_rating_chart(
        current_df,
        selected_categories,
        app_type,
        highlighted_category
    )


# =====================================================
# 13. CALLBACK: REVIEWS AND RATINGS CHART
# =====================================================

@app.callback(
    Output("reviews-rating-chart", "figure"),
    Input("category-filter", "value"),
    Input("app-type-filter", "value"),
    Input("highlighted-category", "data"),
    Input("uploaded-data", "data"),
)
def update_reviews_rating_chart(
    selected_categories,
    app_type,
    highlighted_category,
    uploaded_records
):

    current_df = (
        pd.DataFrame(uploaded_records)
        if uploaded_records is not None
        else df
    )

    return create_reviews_rating_chart(
        current_df,
        selected_categories,
        app_type,
        highlighted_category
    )


# =====================================================
# 14. CALLBACK: D3 CHART DATA
# =====================================================

@app.callback(
    Output("chart4-data", "data"),
    Input("category-filter", "value"),
    Input("uploaded-data", "data"),
)
def update_chart4_data(
    selected_categories,
    uploaded_records
):

    current_df = (
        pd.DataFrame(uploaded_records)
        if uploaded_records is not None
        else df
    )

    filtered_summary = calculate_install_summary(current_df)

    filtered_summary = filtered_summary[
        filtered_summary["Category"].isin(
            selected_categories or []
        )
    ]

    return filtered_summary.to_dict("records")


# =====================================================
# 15. CALLBACK: CATEGORY HIGHLIGHT
# =====================================================

@app.callback(
    Output("highlighted-category", "data"),
    Input("category-chart", "clickData"),
    Input("clear-category-highlight", "n_clicks"),
    State("highlighted-category", "data"),
    prevent_initial_call=True,
)
def select_category_from_bar(
    click_data,
    clear_clicks,
    current_highlight
):

    from dash import ctx

    if ctx.triggered_id == "clear-category-highlight":
        return None

    if click_data and click_data.get("points"):

        clicked_category = click_data["points"][0].get("y")

        # Clicking the same bar again clears the highlight.
        if clicked_category == current_highlight:
            return None

        return clicked_category

    return current_highlight


# =====================================================
# 16. CLIENTSIDE CALLBACK: RENDER D3 CHART
# =====================================================

app.clientside_callback(
    """
    function(data) {
        if (window.renderDumbbellChart) {
            window.renderDumbbellChart(data);
        }
        return "Chart rendered";
    }
    """,
    Output("chart4-render-status", "children"),
    Input("chart4-data", "data"),
)


# =====================================================
# 17. RUN APPLICATION
# =====================================================

if __name__ == "__main__":
    app.run(debug=True)