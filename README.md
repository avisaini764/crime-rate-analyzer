# Crime Rate Analyzer
# Live link 
https://crime-rate-analyzer.onrender.com

## Setup

```bash
cd crime_rate_analyzer
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Open: http://127.0.0.1:8000/

## Dataset

Put Excel files in `datasets/`:
- `crp.xlsx`
- `new_dataset.xlsx`

Columns: State, Year, Crime_Type, Crime_Count (similar names also work).

CSV fallback: same name with `.csv` extension.

## Modules

1. Dashboard – stats + bar/pie charts
2. Trend Analysis – line chart by state & crime type
3. Prediction – linear regression till 2030
4. State Comparison – multi-state line chart
5. About – project info
