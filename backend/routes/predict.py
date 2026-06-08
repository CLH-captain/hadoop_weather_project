import os

import joblib
import mysql.connector
import numpy as np
import pandas as pd
from flask import Blueprint, jsonify, request

from config import DB_CONFIG, FEATURE_COLS, MODEL_DIR

bp = Blueprint('predict', __name__, url_prefix='/api/predict')

model_max = None
model_min = None
model_info = None

try:
    max_path = os.path.join(MODEL_DIR, 'weather_model_max.pkl')
    min_path = os.path.join(MODEL_DIR, 'weather_model_min.pkl')
    info_path = os.path.join(MODEL_DIR, 'weather_model_info.pkl')
    if os.path.exists(max_path):
        model_max = joblib.load(max_path)
    if os.path.exists(min_path):
        model_min = joblib.load(min_path)
    if os.path.exists(info_path):
        model_info = joblib.load(info_path)
except Exception:
    model_max = model_min = model_info = None


def get_db_connection():
    conn = mysql.connector.connect(**DB_CONFIG)
    conn.set_charset_collation('utf8mb4')
    return conn


def _load_city_state(city):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT date, max_temp, min_temp, humidity, precipitation
        FROM weather_data WHERE city=%s ORDER BY date DESC LIMIT 7
    """, (city,))
    wrows = cursor.fetchall()
    cursor.execute("""
        SELECT date, aqi FROM air_quality_data WHERE city=%s ORDER BY date DESC LIMIT 7
    """, (city,))
    arows = cursor.fetchall()
    cursor.close()
    conn.close()

    if len(wrows) < 7:
        return None, None

    base_date = wrows[0]['date']
    max_list = [r['max_temp'] for r in wrows if r['max_temp'] is not None]
    min_list = [r['min_temp'] for r in wrows if r['min_temp'] is not None]
    hum_list = [r['humidity'] for r in wrows if r['humidity'] is not None]
    pre_list = [r['precipitation'] for r in wrows if r['precipitation'] is not None]
    aqi_list = [r['aqi'] for r in arows if r.get('aqi') is not None]

    month_num = int(base_date.month)
    season_num = (
        1 if month_num in (3, 4, 5) else
        2 if month_num in (6, 7, 8) else
        3 if month_num in (9, 10, 11) else 4
    )

    state = {
        'month_num': month_num,
        'season_num': season_num,
        'weekday_num': int(base_date.weekday()) + 1,
        'max_temp_lag1': float(wrows[0]['max_temp']),
        'max_temp_lag2': float(wrows[1]['max_temp']),
        'max_temp_lag3': float(wrows[2]['max_temp']),
        'min_temp_lag1': float(wrows[0]['min_temp']),
        'min_temp_lag2': float(wrows[1]['min_temp']),
        'min_temp_lag3': float(wrows[2]['min_temp']),
        'avg_max_temp_7d': float(np.mean(max_list)) if max_list else 0.0,
        'avg_min_temp_7d': float(np.mean(min_list)) if min_list else 0.0,
        'avg_humidity_7d': float(np.mean(hum_list)) if hum_list else 0.0,
        'sum_precipitation_7d': float(np.sum(pre_list)) if pre_list else 0.0,
        'avg_aqi_7d': float(np.mean(aqi_list)) if aqi_list else 0.0,
    }
    return state, base_date


def _forecast_7days(city):
    if model_max is None or model_min is None:
        return None, 'Models not loaded'

    state, base_date = _load_city_state(city)
    if state is None:
        return None, f'Not enough data for {city}'

    forecasts = []
    for day in range(1, 8):
        X = pd.DataFrame([[state[c] for c in FEATURE_COLS]], columns=FEATURE_COLS)
        pred_max = float(model_max.predict(X)[0])
        pred_min = float(model_min.predict(X)[0])
        forecasts.append({
            'day_offset': day,
            'pred_max_temp': round(pred_max, 1),
            'pred_min_temp': round(pred_min, 1),
            'pred_avg_temp': round((pred_max + pred_min) / 2, 1),
        })
        state['max_temp_lag3'] = state['max_temp_lag2']
        state['max_temp_lag2'] = state['max_temp_lag1']
        state['max_temp_lag1'] = pred_max
        state['min_temp_lag3'] = state['min_temp_lag2']
        state['min_temp_lag2'] = state['min_temp_lag1']
        state['min_temp_lag1'] = pred_min
        state['weekday_num'] = 1 if state['weekday_num'] == 7 else state['weekday_num'] + 1

    return {
        'status': 'success',
        'city': city,
        'base_date': str(base_date),
        'forecast_days': 7,
        'data': forecasts,
    }, None


@bp.route('/model-info', methods=['GET'])
def get_model_info():
    return jsonify({
        'status': 'success',
        'model_loaded': model_max is not None and model_min is not None,
        'model_type': 'GradientBoostingRegressor',
        'model_version': 'v3.0',
        'features': FEATURE_COLS,
        'trained_at': model_info.get('trained_at') if model_info else None,
        'n_samples': model_info.get('n_samples') if model_info else None,
    }), 200


@bp.route('/v2/forecast-7days', methods=['GET'])
def forecast_7days_v2():
    try:
        city = request.args.get('city', '上海')
        payload, err = _forecast_7days(city)
        if err:
            code = 500 if err == 'Models not loaded' else 400
            return jsonify({'status': 'error', 'message': err}), code
        return jsonify(payload), 200
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500


@bp.route('/v2/forecast-7days/save', methods=['GET', 'POST'])
def forecast_7days_v2_save():
    try:
        city = request.args.get('city', '上海')
        payload, err = _forecast_7days(city)
        if err:
            code = 500 if err == 'Models not loaded' else 400
            return jsonify({'status': 'error', 'message': err}), code

        base_date = payload['base_date'][:10]
        forecasts = payload['data']

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            'DELETE FROM ads_weather_forecast_7d WHERE city=%s AND base_date=%s',
            (city, base_date),
        )
        insert_sql = """
            INSERT INTO ads_weather_forecast_7d (
                city, base_date, target_date, day_offset,
                pred_max_temp, pred_min_temp, pred_avg_temp,
                risk_level, warning_type, model_name, model_version
            ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """
        for item in forecasts:
            day_offset = int(item['day_offset'])
            target_date = (pd.to_datetime(base_date) + pd.Timedelta(days=day_offset)).date().isoformat()
            cursor.execute(insert_sql, (
                city, base_date, target_date, day_offset,
                item['pred_max_temp'], item['pred_min_temp'], item['pred_avg_temp'],
                '低', '正常', 'GradientBoosting', 'v3.0',
            ))
        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({
            'status': 'success',
            'city': city,
            'base_date': base_date,
            'saved_rows': len(forecasts),
        }), 200
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500


@bp.route('/result', methods=['GET'])
def get_prediction_result():
    try:
        city = request.args.get('city', '上海')
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT MAX(base_date) AS latest_base
            FROM ads_weather_forecast_7d WHERE city=%s
        """, (city,))
        row = cursor.fetchone()
        latest_base = row['latest_base'] if row else None

        if not latest_base:
            return jsonify({
                'status': 'success', 'city': city,
                'base_date': None, 'count': 0, 'data': [],
            }), 200

        cursor.execute("""
            SELECT city, base_date, target_date, day_offset,
                   pred_max_temp, pred_min_temp, pred_avg_temp
            FROM ads_weather_forecast_7d
            WHERE city=%s AND base_date=%s
            ORDER BY day_offset ASC
        """, (city, latest_base))
        data = cursor.fetchall()
        cursor.close()
        conn.close()
        return jsonify({
            'status': 'success',
            'city': city,
            'base_date': str(latest_base),
            'count': len(data),
            'data': data,
        }), 200
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500


@bp.route('/accuracy', methods=['GET'])
def get_prediction_accuracy():
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT city,
                   COUNT(*) AS total_records,
                   ROUND(AVG(pred_max_temp), 1) AS avg_pred_max,
                   ROUND(AVG(pred_min_temp), 1) AS avg_pred_min,
                   ROUND(AVG(pred_avg_temp), 1) AS avg_pred_avg
            FROM ads_weather_forecast_7d
            GROUP BY city
            ORDER BY city
        """)
        data = cursor.fetchall()
        cursor.close()
        conn.close()
        return jsonify({'status': 'success', 'data': data}), 200
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500
