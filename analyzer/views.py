import json

from django.shortcuts import render

from .data_utils import comparison_data, dashboard_stats, get_df, predict_for_year, prediction_years, trend_data


def _choices(df):
    return {
        'states': sorted(df['State'].unique().tolist()),
        'crime_types': sorted(df['Crime_Type'].unique().tolist()),
    }


def dashboard(request):
    df = get_df()
    ch = _choices(df)
    city = request.GET.get('city', '')
    crime = request.GET.get('crime_type', '')
    s = dashboard_stats(df, city or None, crime or None)
    ctx = {
        **ch,
        'filter_city': city,
        'filter_crime': crime,
        **{k: s[k] for k in ('total', 'top_state', 'top_crime', 'city_count', 'crime_count', 'year_from', 'year_to', 'bar_title')},
        'chart_data': {k: s[k] for k in ('bar_labels', 'bar_data', 'pie_labels', 'pie_data', 'line_years', 'line_data', 'hbar_labels', 'hbar_data', 'bar_title')},
    }
    return render(request, 'dashboard.html', ctx)


def trend(request):
    df = get_df()
    ch = _choices(df)
    state = request.GET.get('state') or ch['states'][0]
    crime = request.GET.get('crime_type') or ch['crime_types'][0]
    years, counts = trend_data(df, state, crime)
    ctx = {
        **ch,
        'selected_state': state,
        'selected_crime': crime,
        'line_years': json.dumps(years),
        'line_counts': json.dumps(counts),
    }
    return render(request, 'trend.html', ctx)


def prediction(request):
    df = get_df()
    ch = _choices(df)
    ctx = {**ch, 'years': prediction_years(df), 'show_result': False}
    if request.GET.get('predict'):
        city = request.GET.get('state', '').strip()
        year = request.GET.get('year', '').strip()
        ctx['selected_state'] = city
        ctx['selected_year'] = year
        ctx['show_result'] = True
        if city and year:
            try:
                ctx['result'] = predict_for_year(df, city, int(year))
            except (ValueError, TypeError):
                ctx['result'] = None
    return render(request, 'prediction.html', ctx)


def comparison(request):
    df = get_df()
    ch = _choices(df)
    selected = request.GET.getlist('states') or ch['states'][:2]
    crime = request.GET.get('crime_type') or ''
    years, datasets = comparison_data(df, selected, crime or None)
    ctx = {
        **ch,
        'selected_states': selected,
        'selected_crime': crime,
        'cmp_years': json.dumps(years),
        'cmp_datasets': json.dumps(datasets),
    }
    return render(request, 'comparison.html', ctx)


def about(request):
    return render(request, 'about.html')
