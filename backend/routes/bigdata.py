from flask import Blueprint, jsonify, request
import mysql.connector
from config import DB_CONFIG

bp = Blueprint('bigdata', __name__, url_prefix='/api/bigdata')


def get_db():
    conn = mysql.connector.connect(**DB_CONFIG)
    conn.set_charset_collation('utf8mb4')
    return conn


@bp.route('/overview', methods=['GET'])
def overview():
    try:
        conn = get_db()
        cur = conn.cursor(dictionary=True)
        tables = {
            'monthly_trend': 'ads_city_monthly_trend',
            'disaster_pattern': 'ads_disaster_pattern',
            'weather_aqi_corr': 'ads_weather_aqi_corr',
            'extreme_events': 'ads_extreme_events',
            'train_features': 'ads_weather_train_features',
        }
        stats = {}
        for key, table in tables.items():
            cur.execute(f'SELECT COUNT(*) AS cnt FROM {table}')
            stats[key] = cur.fetchone()['cnt']
        cur.execute('SELECT COUNT(DISTINCT city) AS cnt FROM ads_city_monthly_trend')
        stats['city_count'] = cur.fetchone()['cnt']
        cur.close()
        conn.close()
        return jsonify({'status': 'success', 'data': stats})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500


@bp.route('/cities', methods=['GET'])
def cities():
    try:
        conn = get_db()
        cur = conn.cursor(dictionary=True)
        cur.execute('SELECT DISTINCT city FROM ads_city_monthly_trend ORDER BY city')
        data = [r['city'] for r in cur.fetchall()]
        cur.close()
        conn.close()
        return jsonify({'status': 'success', 'data': data})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500


@bp.route('/monthly-trend', methods=['GET'])
def monthly_trend():
    try:
        city = request.args.get('city', '上海')
        conn = get_db()
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT stat_month AS year_month, avg_max_temp, avg_min_temp, avg_temp,
                   rainy_days, record_days
            FROM ads_city_monthly_trend
            WHERE city = %s
            ORDER BY stat_month
        """, (city,))
        data = cur.fetchall()
        cur.close()
        conn.close()
        return jsonify({'status': 'success', 'data': data, 'city': city})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500


@bp.route('/disaster-pattern', methods=['GET'])
def disaster_pattern():
    try:
        season = request.args.get('season', '')
        limit = request.args.get('limit', 15, type=int)
        conn = get_db()
        cur = conn.cursor(dictionary=True)
        query = """
            SELECT city, season, disaster_type, disaster_days, avg_max_temp, avg_min_temp
            FROM ads_disaster_pattern
        """
        params = []
        if season:
            query += ' WHERE season = %s'
            params.append(season)
        query += ' ORDER BY disaster_days DESC LIMIT %s'
        params.append(limit)
        cur.execute(query, tuple(params))
        data = cur.fetchall()
        cur.close()
        conn.close()
        return jsonify({'status': 'success', 'data': data})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500


@bp.route('/disaster-by-type', methods=['GET'])
def disaster_by_type():
    try:
        conn = get_db()
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT disaster_type, SUM(disaster_days) AS total_days, COUNT(*) AS city_season_cnt
            FROM ads_disaster_pattern
            GROUP BY disaster_type
            ORDER BY total_days DESC
        """)
        data = cur.fetchall()
        cur.close()
        conn.close()
        return jsonify({'status': 'success', 'data': data})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500


@bp.route('/weather-aqi-corr', methods=['GET'])
def weather_aqi_corr():
    try:
        city = request.args.get('city', '上海')
        conn = get_db()
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT season, weather_group, sample_days, avg_aqi, avg_pm25, avg_max_temp
            FROM ads_weather_aqi_corr
            WHERE city = %s
            ORDER BY season, weather_group
        """, (city,))
        data = cur.fetchall()
        cur.close()
        conn.close()
        return jsonify({'status': 'success', 'data': data, 'city': city})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500


@bp.route('/extreme-events/summary', methods=['GET'])
def extreme_summary():
    try:
        conn = get_db()
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT city,
                   COUNT(*) AS event_count,
                   SUM(is_extreme_heat) AS heat_count,
                   SUM(is_extreme_disaster) AS disaster_count,
                   ROUND(MAX(max_temp), 1) AS max_temp_peak
            FROM ads_extreme_events
            GROUP BY city
            ORDER BY event_count DESC
            LIMIT 20
        """)
        by_city = cur.fetchall()
        cur.execute("""
            SELECT SUM(is_extreme_heat) AS heat_total,
                   SUM(is_extreme_disaster) AS disaster_total,
                   COUNT(*) AS total
            FROM ads_extreme_events
        """)
        totals = cur.fetchone()
        cur.close()
        conn.close()
        return jsonify({'status': 'success', 'data': {'by_city': by_city, 'totals': totals}})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500


@bp.route('/extreme-events/timeline', methods=['GET'])
def extreme_timeline():
    try:
        conn = get_db()
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT DATE_FORMAT(event_date, '%Y-%m') AS month,
                   COUNT(*) AS total,
                   SUM(is_extreme_heat) AS heat_count
            FROM ads_extreme_events
            GROUP BY DATE_FORMAT(event_date, '%Y-%m')
            ORDER BY month
        """)
        data = cur.fetchall()
        cur.close()
        conn.close()
        return jsonify({'status': 'success', 'data': data})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500


@bp.route('/features/summary', methods=['GET'])
def features_summary():
    try:
        conn = get_db()
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT season_num,
                   COUNT(*) AS sample_count,
                   ROUND(AVG(avg_max_temp_7d), 2) AS avg_max_7d,
                   ROUND(AVG(avg_min_temp_7d), 2) AS avg_min_7d,
                   ROUND(AVG(target_max_temp), 2) AS avg_target_max
            FROM ads_weather_train_features
            GROUP BY season_num
            ORDER BY season_num
        """)
        by_season = cur.fetchall()
        cur.execute("""
            SELECT DATE_FORMAT(feature_date, '%Y-%m') AS month, COUNT(*) AS cnt
            FROM ads_weather_train_features
            GROUP BY DATE_FORMAT(feature_date, '%Y-%m')
            ORDER BY month
        """)
        by_month = cur.fetchall()
        cur.close()
        conn.close()
        season_map = {1: '春', 2: '夏', 3: '秋', 4: '冬'}
        for row in by_season:
            row['season_name'] = season_map.get(row['season_num'], str(row['season_num']))
        return jsonify({'status': 'success', 'data': {'by_season': by_season, 'by_month': by_month}})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500
