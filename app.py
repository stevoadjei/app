import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

st.set_page_config(layout="wide")


# -------------------------------------------------
# Load data once
# -------------------------------------------------
@st.cache_data
def load_data():
    df = pd.read_csv("stackoverflow_survey_single_response.csv", low_memory=False)
    crosswalk = pd.read_csv("qname_levels_single_response_crosswalk.csv")
    return df, crosswalk

df, crosswalk = load_data()

st.title("Stack Overflow Survey Visual Explorer")

# =================================================
# VISUAL 1: Community Belonging vs Participation
# =================================================
st.header("Community Belonging vs Participation Frequency")

part_labels = {
    4: "Never participated",
    5: "Less than monthly",
    1: "A few times/month or weekly",
    2: "A few times per week",
    3: "Daily or almost daily",
    6: "Multiple times per day"
}

comm_labels = {
    2: "No, not at all",
    3: "No, not really",
    1: "Neutral",
    4: "Not sure",
    6: "Yes, somewhat",
    5: "Yes, definitely"
}

part_order = [4, 5, 1, 2, 3, 6]
comm_order = [2, 3, 1, 4, 6, 5]

v1 = df[['so_part_freq', 'so_comm']].dropna()
v1['participation'] = v1['so_part_freq'].map(part_labels)
v1['community'] = v1['so_comm'].map(comm_labels)

counts = (
    v1.groupby(['participation', 'community'])
    .size()
    .reset_index(name='count')
)

counts['pct'] = counts.groupby('participation')['count'].transform(
    lambda x: 100 * x / x.sum()
)

fig1 = px.bar(
    counts,
    x='participation',
    y='pct',
    color='community',
    barmode='group',
    text_auto='.1f',
    category_orders={
        'participation': [part_labels[i] for i in part_order],
        'community': [comm_labels[i] for i in comm_order]
    }
)

fig1.update_layout(height=600, yaxis_range=[0, 100])
st.plotly_chart(fig1, use_container_width=True, key="fig_community")

# =================================================
# VISUAL 2: R Usage Choropleth
# =================================================
st.header("R Usage by Country")

df2 = df.dropna(subset=['country'])
df2 = df2[df2['country'] != 'Nomadic']

df2['r_used'] = pd.to_numeric(df2['r_used'], errors='coerce').fillna(0)
df2['r_want_to_use'] = pd.to_numeric(df2['r_want_to_use'], errors='coerce').fillna(0)

metric = st.selectbox(
    "Metric",
    ["Current Use %", "Future Interest %", "Difference %"]
)

min_total = st.slider(
    "Minimum respondents per country",
    1,
    int(df2.groupby('country').size().max()),
    1
)

grouped = df2.groupby('country').agg(
    total=('response_id', 'count'),
    current=('r_used', 'sum'),
    future=('r_want_to_use', 'sum')
).reset_index()

grouped = grouped[grouped['total'] >= min_total]

grouped['pct_current'] = grouped['current'] / grouped['total'] * 100
grouped['pct_future'] = grouped['future'] / grouped['total'] * 100
grouped['difference'] = grouped['pct_future'] - grouped['pct_current']

metric_map = {
    "Current Use %": "pct_current",
    "Future Interest %": "pct_future",
    "Difference %": "difference"
}

colorscale = "RdBu" if metric == "Difference %" else "Blues"

fig2 = px.choropleth(
    grouped,
    locations='country',
    locationmode='country names',
    color=metric_map[metric],
    color_continuous_scale=colorscale,
    hover_name='country'
)

fig2.update_layout(height=600)
st.plotly_chart(fig2, use_container_width=True, key="fig_r_map")

# =================================================
# VISUAL 3: Visit vs Participation Bubble Chart
# =================================================
st.header("Visit vs Participation Frequency")

visit_map = {
    1: 'Rarely / < monthly',
    2: 'Monthly',
    3: 'Weekly',
    4: 'Several times/week',
    5: 'Daily or more'
}

part_map = {
    1: 'Never',
    2: 'Rarely / < monthly',
    3: 'Monthly',
    4: 'Weekly',
    5: 'Several times/week',
    6: 'Daily or more'
}

df3 = df.dropna(subset=['so_visit_freq', 'so_part_freq'])
df3['visit'] = df3['so_visit_freq'].map(visit_map)
df3['part'] = df3['so_part_freq'].map(part_map)

metric3 = st.selectbox(
    "Display",
    ["Count", "Row %", "Column %"]
)

if metric3 == "Row %":
    crosstab = pd.crosstab(df3['visit'], df3['part'], normalize='index') * 100
elif metric3 == "Column %":
    crosstab = pd.crosstab(df3['visit'], df3['part'], normalize='columns') * 100
else:
    crosstab = pd.crosstab(df3['visit'], df3['part'])

plot_df = (
    crosstab.reset_index()
    .melt(id_vars='visit', var_name='part', value_name='value')
)

plot_df = plot_df[plot_df['value'] > 0]

fig3 = px.scatter(
    plot_df,
    x='part',
    y='visit',
    size='value',
    color='value',
    size_max=50
)

fig3.update_layout(height=600)
st.plotly_chart(fig3, use_container_width=True)

st.header("Top 20 Countries by Survey Participation")

df_countries = df.copy()

df_countries['country'] = df_countries['country'].replace({
    'United Kingdom of Great Britain and Northern Ireland': 'United Kingdom',
    'United States of America': 'United States'
})

top_20 = (
    df_countries['country']
    .value_counts()
    .head(20)
    .reset_index()
)

top_20.columns = ['Country', 'Participants']

fig4 = px.treemap(
    top_20,
    path=['Country'],
    values='Participants',
    color='Participants',
    color_continuous_scale='Plasma',
)

fig4.update_layout(
    margin=dict(t=40, l=10, r=10, b=10),
    paper_bgcolor='white',
    font=dict(size=14)
)

st.plotly_chart(fig4, use_container_width=True, key="fig_country_tree")

st.header("Remote Work vs Company Size")

remote_mapping = {
    1.0: 'Remote',
    2.0: 'In-person',
    3.0: 'Hybrid'
}

org_size_mapping = {
    1.0: 'Just me',
    2.0: '2-9 employees',
    3.0: '10-19 employees',
    4.0: '20-99 employees',
    5.0: '100-499 employees',
    6.0: '500-999 employees',
    7.0: '1,000-4,999 employees',
    8.0: '5,000-9,999 employees',
    9.0: '10,000 or more employees'
}

df_work = df[['org_size', 'remote_work']].dropna().copy()
df_work['Work Type'] = df_work['remote_work'].map(remote_mapping)
df_work['Company Size'] = df_work['org_size'].map(org_size_mapping)

summary = (
    df_work
    .groupby(['Company Size', 'Work Type'])
    .size()
    .reset_index(name='Count')
)

summary['Percentage'] = (
    summary['Count'] /
    summary.groupby('Company Size')['Count'].transform('sum')
) * 100

size_order = list(org_size_mapping.values())

fig5 = px.bar(
    summary,
    x='Company Size',
    y='Percentage',
    color='Work Type',
    category_orders={'Company Size': size_order},
    color_discrete_sequence=px.colors.qualitative.Safe
)

fig5.update_layout(
    plot_bgcolor='white',
    paper_bgcolor='white',
    xaxis_tickangle=-45,
    yaxis=dict(
        ticksuffix='%',
        showgrid=True,
        gridcolor='LightGrey'
    ),
    legend_title_text='Work Type',
    height=600
)

st.plotly_chart(fig5, use_container_width=True, key="fig_remote_work")


st.header("Who Codes for Fun More: Professionals or Students")

branch_map = {
    1: 'Professional Developer',
    2: 'Student'
}

hobby_map = {
    1: 'Codes for Fun',
    0: 'No Hobby Coding'
}

df_hobby = df[df['main_branch'].isin([1, 2])].dropna(
    subset=['main_branch', 'r_used']
).copy()

df_hobby['Group'] = df_hobby['main_branch'].map(branch_map)
df_hobby['Activity'] = df_hobby['r_used'].map(hobby_map)

summary = (
    df_hobby
    .groupby(['Group', 'Activity'])
    .size()
    .reset_index(name='Count')
)

fig6 = px.scatter(
    summary,
    x='Group',
    y='Activity',
    size='Count',
    color='Activity',
    size_max=80
)

fig6.update_layout(
    plot_bgcolor='white',
    paper_bgcolor='white',
    xaxis=dict(showgrid=True, gridcolor='LightGrey'),
    yaxis=dict(showgrid=True, gridcolor='LightGrey'),
    height=500
)

st.plotly_chart(fig6, use_container_width=True, key="fig_hobby")





# =====================================================
# 1. HEATMAP: Experience vs AI & Remote Metrics
# =====================================================
st.header("Experience Level vs Survey Responses")

df["years_code_pro"] = pd.to_numeric(df["years_code_pro"], errors="coerce")

def exp_group(y):
    if pd.isna(y): return None
    if y <= 5: return "Junior (0-5y)"
    if y <= 15: return "Mid (6-15y)"
    return "Senior (16y+)"

df["experience_level"] = df["years_code_pro"].apply(exp_group)
order = ["Junior (0-5y)", "Mid (6-15y)", "Senior (16y+)"]

mappings = {
    "remote_work": {1.0: "Hybrid", 2.0: "In-person", 3.0: "Remote"},
    "ai_select": {1.0: "No", 2.0: "Plan to", 3.0: "Yes"},
    "ai_complex": {
        1.0: "Bad",
        2.0: "Okay",
        3.0: "Neutral",
        4.0: "Poor",
        5.0: "Very good"
    },
    "ai_threat": {1.0: "Unsure", 2.0: "No", 3.0: "Yes"}
}

metric = st.selectbox("Select Metric", list(mappings.keys()))

subset = df[df["experience_level"].isin(order) & df[metric].notna()]
counts = subset.groupby(["experience_level", metric]).size().unstack(fill_value=0)
pct = counts.div(counts.sum(axis=1), axis=0) * 100
pct.columns = [mappings[metric].get(c, c) for c in pct.columns]

fig1 = px.imshow(
    pct.T,
    text_auto=".1f",
    color_continuous_scale="Viridis",
    labels=dict(x="Experience Level", y="Response", color="%")
)

fig1.update_layout(height=550, template="plotly_white")
st.plotly_chart(fig1, use_container_width=True, key="heatmap_exp")

# =====================================================
# 2. LINE CHART: AI Sentiment by Developer Type
# =====================================================
st.header("AI Sentiment by Developer Type")

dev_map = crosswalk[crosswalk["qname"] == "dev_type"].set_index("level")["label"].to_dict()

def sent_group(v):
    if v in [1, 5]: return "Positive"
    if v in [2, 4]: return "Neutral"
    if v in [3, 6]: return "Negative"
    return None

df["sent_group"] = df["ai_sent"].apply(sent_group)

top_dev = df["dev_type"].value_counts().head(10).index
sent_df = df[df["dev_type"].isin(top_dev)].copy()
sent_df["dev_label"] = sent_df["dev_type"].map(dev_map)

dist = sent_df.groupby(["dev_label", "sent_group"]).size().unstack(fill_value=0)
dist_pct = dist.div(dist.sum(axis=1), axis=0) * 100
plot_df = dist_pct.reset_index().melt(
    id_vars="dev_label",
    var_name="Sentiment",
    value_name="Percentage"
)

fig2 = px.line(
    plot_df,
    x="dev_label",
    y="Percentage",
    color="Sentiment",
    markers=True
)

fig2.update_layout(
    xaxis_tickangle=-45,
    height=550,
    template="plotly_white"
)

st.plotly_chart(fig2, use_container_width=True, key="sentiment_line")

# =====================================================
# 3. BAR CHART: Salary vs Experience & Degree
# =====================================================
st.header("Salary Growth by Degree and Role")

ed_map = {
    1.0: "Associate",
    2.0: "Bachelor",
    3.0: "Master",
    5.0: "Professional"
}

dev_roles = {6.0: "Data Scientist", 18.0: "Mobile Developer"}

sal_df = df[
    df["ed_level"].isin(ed_map) &
    df["dev_type"].isin(dev_roles) &
    df["converted_comp_yearly"].notna()
].copy()

sal_df["education"] = sal_df["ed_level"].map(ed_map)
sal_df["role"] = sal_df["dev_type"].map(dev_roles)

bins = [0, 3, 7, 15, 100]
labels = ["0-3", "4-7", "8-15", "16+"]

sal_df["exp_group"] = pd.cut(
    sal_df["years_code_pro"],
    bins=bins,
    labels=labels
)

degree = st.selectbox("Select Degree", sal_df["education"].unique())

plot_sal = (
    sal_df[sal_df["education"] == degree]
    .groupby(["exp_group", "role"])["converted_comp_yearly"]
    .mean()
    .reset_index()
)

fig3 = px.bar(
    plot_sal,
    x="exp_group",
    y="converted_comp_yearly",
    color="role",
    barmode="group",
    labels={"converted_comp_yearly": "Avg Salary (USD)", "exp_group": "Experience"}
)

fig3.update_layout(height=550, template="plotly_white")
st.plotly_chart(fig3, use_container_width=True, key="salary_bar")

# =====================================================
# 4. DUMBBELL: Remote Gap by Age & Country
# =====================================================
# 4. DUMBBELL: Remote Gap by Age & Country
# =====================================================
st.header("Remote Work Gap by Age Group")

def age_cat(v):
    if v in [1, 2, 8]:
        return "Younger"
    if v in [3, 4, 5, 6]:
        return "Older"
    return None

df["age_group"] = df["age"].apply(age_cat)
top_countries = df["country"].value_counts().head(10).index

role = st.selectbox(
    "Developer Role",
    df["dev_type"].dropna().unique(),
    format_func=lambda x: dev_map.get(x, str(x))
)

gap_df = df[
    (df["dev_type"] == role) &
    (df["country"].isin(top_countries)) &
    (df["remote_work"] == 3) &
    (df["age_group"].notna())  # Filter out None age groups
]

# Group by country and age_group, count, then calculate percentages within each country
counts = gap_df.groupby(["country", "age_group"], observed=True).size()
totals = counts.groupby(level=0).sum()
gap = (counts / totals * 100).reset_index(name="pct")

# Now pivot the DataFrame
pivot = gap.pivot(index="country", columns="age_group", values="pct").fillna(0)

fig4 = go.Figure()

fig4.add_trace(go.Scatter(
    x=pivot["Younger"],
    y=pivot.index,
    mode="markers",
    name="Younger",
    marker=dict(size=14)
))

fig4.add_trace(go.Scatter(
    x=pivot["Older"],
    y=pivot.index,
    mode="markers",
    name="Older",
    marker=dict(size=14)
))

for c in pivot.index:
    fig4.add_shape(
        type="line",
        x0=pivot.loc[c, "Younger"],
        x1=pivot.loc[c, "Older"],
        y0=c,
        y1=c,
        line=dict(color="lightgrey", width=3)
    )

fig4.update_layout(
    height=600,
    template="plotly_white",
    xaxis_title="Percent Remote",
    yaxis_title="Country"
)

st.plotly_chart(fig4, use_container_width=True, key="remote_gap")