import os
import pickle
from pathlib import Path

import pandas as pd
from sklearn.linear_model import LinearRegression

BASE_DIR = Path(__file__).resolve().parent.parent
DATASETS_DIR = BASE_DIR / 'datasets'
MODEL_PATH = BASE_DIR / 'ml_models' / 'crime_model.pkl'


def _read_file(path):
    try:
        return pd.read_excel(path)
    except Exception:
        csv = path.with_suffix('.csv')
        return pd.read_csv(csv) if csv.exists() else None


def _finalize(df):
    df = df.rename(columns={
        c: {'city': 'State', 'state': 'State', 'year': 'Year',
            'type': 'Crime_Type', 'crime_type': 'Crime_Type',
            'crime_rate': 'Crime_Count', 'crime_count': 'Crime_Count'}.get(c.strip().lower().replace(' ', '_'), c)
        for c in df.columns
    })
    if 'State' not in df.columns:
        for c in df.columns:
            if c.strip().lower() in ('city', 'state'):
                df = df.rename(columns={c: 'State'})
                break
    if 'Year' not in df.columns:
        for c in df.columns:
            if c.strip().lower() == 'year':
                df = df.rename(columns={c: 'Year'})
    if 'Type' in df.columns:
        df = df.rename(columns={'Type': 'Crime_Type'})
    if 'Crime Rate' in df.columns:
        df = df.rename(columns={'Crime Rate': 'Crime_Count'})
    if not {'State', 'Year', 'Crime_Type', 'Crime_Count'}.issubset(df.columns):
        skip = {'State', 'Year'}
        skip |= {c for c in df.columns if 'population' in c.lower()}
        crimes = [c for c in df.columns if c not in skip]
        if 'State' in df.columns and 'Year' in df.columns and crimes:
            df = df.melt(id_vars=['Year', 'State'], value_vars=crimes,
                         var_name='Crime_Type', value_name='Crime_Count')
    df['Year'] = pd.to_numeric(df['Year'], errors='coerce')
    df['Crime_Count'] = pd.to_numeric(df['Crime_Count'], errors='coerce')
    df = df.dropna(subset=['Year', 'Crime_Count'])
    df['State'] = df['State'].astype(str).str.strip()
    df['Crime_Type'] = df['Crime_Type'].astype(str).str.strip()
    return df[['State', 'Year', 'Crime_Type', 'Crime_Count']]


def load_dataset():
    frames = []
    for name in ('crp.xlsx', 'new_dataset.xlsx'):
        path = DATASETS_DIR / name
        if not path.exists():
            continue
        raw = _read_file(path)
        if raw is not None:
            try:
                frames.append(_finalize(raw))
            except Exception:
                pass
    if not frames:
        return pd.DataFrame(columns=['State', 'Year', 'Crime_Type', 'Crime_Count'])
    df = pd.concat(frames, ignore_index=True)
    return df.drop_duplicates(subset=['State', 'Year', 'Crime_Type'], keep='first')


def get_df():
    get_df._cache = load_dataset()
    return get_df._cache.copy()


def dashboard_stats(df, city=None, crime_type=None):
    if df.empty:
        return {
            'total': '0', 'top_state': '-', 'top_crime': '-', 'city_count': 0,
            'crime_count': 0, 'year_from': '-', 'year_to': '-',
            'bar_labels': [], 'bar_data': [], 'pie_labels': [], 'pie_data': [],
            'line_years': [], 'line_data': [], 'hbar_labels': [], 'hbar_data': [],
        }
    sub = df.copy()
    if city:
        sub = sub[sub['State'] == city]
    if crime_type:
        sub = sub[sub['Crime_Type'] == crime_type]
    if sub.empty:
        sub = df.copy()

    total = int(sub['Crime_Count'].sum())
    by_city = sub.groupby('State')['Crime_Count'].sum().sort_values(ascending=False)
    by_type = sub.groupby('Crime_Type')['Crime_Count'].sum().sort_values(ascending=False)
    by_year = sub.groupby('Year')['Crime_Count'].sum().sort_index()

    if city and not crime_type:
        bar_labels = list(by_type.head(8).index)
        bar_data = [int(x) for x in by_type.head(8).values]
        bar_title = f'Crime Types in {city}'
    elif crime_type and not city:
        bar_labels = list(by_city.head(8).index)
        bar_data = [int(x) for x in by_city.head(8).values]
        bar_title = f'Top Cities — {crime_type}'
    else:
        bar_labels = list(by_city.head(10).index)
        bar_data = [int(x) for x in by_city.head(10).values]
        bar_title = 'Top Cities by Total Crimes'

    return {
        'total': f'{total:,}',
        'top_state': by_city.idxmax() if len(by_city) else '-',
        'top_crime': by_type.idxmax() if len(by_type) else '-',
        'city_count': df['State'].nunique(),
        'crime_count': df['Crime_Type'].nunique(),
        'year_from': int(df['Year'].min()),
        'year_to': int(df['Year'].max()),
        'bar_title': bar_title,
        'bar_labels': bar_labels,
        'bar_data': bar_data,
        'pie_labels': list(by_type.head(8).index),
        'pie_data': [int(x) for x in by_type.head(8).values],
        'line_years': list(by_year.index.astype(int)),
        'line_data': [int(x) for x in by_year.values],
        'hbar_labels': list(by_city.head(6).index),
        'hbar_data': [int(x) for x in by_city.head(6).values],
    }


def trend_data(df, state, crime_type):
    sub = df[(df['State'] == state) & (df['Crime_Type'] == crime_type)]
    sub = sub.groupby('Year')['Crime_Count'].sum().sort_index()
    return list(sub.index.astype(int)), [round(float(x), 2) for x in sub.values]


def predict_for_year(df, city, target_year, crime_type=None):
    sub = df[df['State'] == city]
    if crime_type:
        sub = sub[sub['Crime_Type'] == crime_type]
    sub = sub.groupby('Year', as_index=False)['Crime_Count'].sum()
    if len(sub) < 2:
        return None
    target_year = int(target_year)
    model = LinearRegression().fit(sub[['Year']].values, sub['Crime_Count'].values)
    os.makedirs(MODEL_PATH.parent, exist_ok=True)
    with open(MODEL_PATH, 'wb') as f:
        pickle.dump(model, f)
    predicted = max(0, round(float(model.predict([[target_year]])[0]), 2))
    actual_row = sub[sub['Year'] == target_year]
    actual = round(float(actual_row['Crime_Count'].iloc[0]), 2) if len(actual_row) else None
    return {
        'city': city,
        'crime_type': crime_type or 'All crimes',
        'year': target_year,
        'predicted': predicted,
        'actual': actual,
        'is_future': target_year > int(sub['Year'].max()),
    }


def prediction_years(df):
    if df.empty:
        return list(range(2014, 2031))
    y_min = int(df['Year'].min())
    y_max = max(int(df['Year'].max()), 2030)
    return list(range(y_min, y_max + 1))


def comparison_data(df, states, crime_type=None):
    sub = df[df['State'].isin(states)]
    if crime_type:
        sub = sub[sub['Crime_Type'] == crime_type]
    pivot = sub.groupby(['State', 'Year'])['Crime_Count'].sum().reset_index()
    years = sorted(pivot['Year'].unique().astype(int).tolist())
    datasets = []
    for st in states:
        vals = []
        for y in years:
            row = pivot[(pivot['State'] == st) & (pivot['Year'] == y)]
            vals.append(round(float(row['Crime_Count'].sum()), 2) if len(row) else 0)
        datasets.append({'label': st, 'data': vals})
    return years, datasets
