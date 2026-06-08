from flask import Blueprint, jsonify, request
import mysql.connector
from datetime import datetime
from config import DB_CONFIG

bp = Blueprint('data', __name__, url_prefix='/api/data')

def get_db():
    conn = mysql.connector.connect(**DB_CONFIG)
    conn.set_charset_collation('utf8mb4')
    return conn

# 1. 获取城市列表
@bp.route('/cities', methods=['GET'])
def get_cities():
    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT DISTINCT city FROM weather_data ORDER BY city")
        data = cursor.fetchall()
        cursor.close(); conn.close()
        return jsonify({'status': 'success', 'data': [r['city'] for r in data]})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

# 2. 天气趋势（按月均值）
@bp.route('/weather/trend', methods=['GET'])
def weather_trend():
    try:
        city = request.args.get('city', '上海')
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT DATE_FORMAT(date, '%Y-%m') as month,
                   ROUND(AVG(max_temp),1) as avg_max,
                   ROUND(AVG(min_temp),1) as avg_min,
                   ROUND(AVG((max_temp+min_temp)/2),1) as avg_temp,
                   ROUND(AVG(humidity),1) as avg_humidity,
                   ROUND(SUM(precipitation),1) as total_precip
            FROM weather_data WHERE city=%s
            GROUP BY DATE_FORMAT(date, '%Y-%m') ORDER BY month
        """, (city,))
        data = cursor.fetchall()
        cursor.close(); conn.close()
        return jsonify({'status': 'success', 'data': data})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

# 3. 多城市温度对比（最近12个月）
@bp.route('/weather/city-compare', methods=['GET'])
def city_temp_compare():
    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT city, DATE_FORMAT(date, '%Y-%m') as month,
                   ROUND(AVG((max_temp+min_temp)/2),1) as avg_temp
            FROM weather_data
            WHERE date >= DATE_SUB((SELECT MAX(date) FROM weather_data), INTERVAL 12 MONTH)
            GROUP BY city, DATE_FORMAT(date, '%Y-%m')
            ORDER BY month
        """)
        data = cursor.fetchall()
        cursor.close(); conn.close()
        return jsonify({'status': 'success', 'data': data})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

# 4. 天气类型分布
@bp.route('/weather/type-distribution', methods=['GET'])
def weather_type_dist():
    try:
        city = request.args.get('city', '上海')
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT day_weather as weather_type, COUNT(*) as count
            FROM weather_data WHERE city=%s
            GROUP BY day_weather ORDER BY count DESC LIMIT 10
        """, (city,))
        data = cursor.fetchall()
        cursor.close(); conn.close()
        return jsonify({'status': 'success', 'data': data})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

# 5. 湿度热力图（按月按城市）
@bp.route('/weather/humidity-heatmap', methods=['GET'])
def humidity_heatmap():
    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT city, MONTH(date) as month, ROUND(AVG(humidity),1) as avg_humidity
            FROM weather_data
            GROUP BY city, MONTH(date) ORDER BY city, month
        """)
        data = cursor.fetchall()
        cursor.close(); conn.close()
        return jsonify({'status': 'success', 'data': data})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

# 6. 风向分布
@bp.route('/weather/wind-distribution', methods=['GET'])
def wind_distribution():
    try:
        city = request.args.get('city', '上海')
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT wind_direction, COUNT(*) as count
            FROM weather_data WHERE city=%s AND wind_direction != ''
            GROUP BY wind_direction ORDER BY count DESC LIMIT 16
        """, (city,))
        data = cursor.fetchall()
        cursor.close(); conn.close()
        return jsonify({'status': 'success', 'data': data})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

# 7. 降水量分析
@bp.route('/weather/precipitation', methods=['GET'])
def precipitation():
    try:
        city = request.args.get('city', '上海')
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT DATE_FORMAT(date, '%Y-%m') as month,
                   ROUND(SUM(precipitation),1) as total,
                   ROUND(AVG(precipitation),2) as avg,
                   COUNT(CASE WHEN precipitation > 0 THEN 1 END) as rainy_days
            FROM weather_data WHERE city=%s
            GROUP BY DATE_FORMAT(date,'%Y-%m') ORDER BY month
        """, (city,))
        data = cursor.fetchall()
        cursor.close(); conn.close()
        return jsonify({'status': 'success', 'data': data})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

# 8. 空气质量趋势
@bp.route('/air/trend', methods=['GET'])
def air_trend():
    try:
        city = request.args.get('city', '上海')
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT DATE_FORMAT(date, '%Y-%m') as month,
                   ROUND(AVG(aqi),1) as avg_aqi,
                   ROUND(AVG(pm25),1) as avg_pm25,
                   ROUND(AVG(pm10),1) as avg_pm10,
                   ROUND(AVG(no2),1) as avg_no2,
                   ROUND(AVG(so2),1) as avg_so2
            FROM air_quality_data WHERE city=%s
            GROUP BY DATE_FORMAT(date,'%Y-%m') ORDER BY month
        """, (city,))
        data = cursor.fetchall()
        cursor.close(); conn.close()
        return jsonify({'status': 'success', 'data': data})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

# 9. 空气质量等级分布
@bp.route('/air/level-distribution', methods=['GET'])
def air_level_dist():
    try:
        city = request.args.get('city', '上海')
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT air_quality as level, COUNT(*) as count
            FROM air_quality_data WHERE city=%s
            GROUP BY air_quality ORDER BY count DESC
        """, (city,))
        data = cursor.fetchall()
        cursor.close(); conn.close()
        return jsonify({'status': 'success', 'data': data})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

# 10. 污染物对比（多城市）
@bp.route('/air/pollutant-compare', methods=['GET'])
def pollutant_compare():
    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT city,
                   ROUND(AVG(pm25),1) as avg_pm25,
                   ROUND(AVG(pm10),1) as avg_pm10,
                   ROUND(AVG(no2),1) as avg_no2,
                   ROUND(AVG(so2),1) as avg_so2,
                   ROUND(AVG(co),2) as avg_co,
                   ROUND(AVG(o3),1) as avg_o3
            FROM air_quality_data
            GROUP BY city ORDER BY avg_pm25 DESC
        """)
        data = cursor.fetchall()
        cursor.close(); conn.close()
        return jsonify({'status': 'success', 'data': data})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

# 11. AQI城市排名
@bp.route('/air/city-rank', methods=['GET'])
def aqi_city_rank():
    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT city, ROUND(AVG(aqi),1) as avg_aqi,
                   MIN(aqi) as min_aqi, MAX(aqi) as max_aqi
            FROM air_quality_data
            GROUP BY city ORDER BY avg_aqi ASC
        """)
        data = cursor.fetchall()
        cursor.close(); conn.close()
        return jsonify({'status': 'success', 'data': data})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

# 12. 行业指数趋势
@bp.route('/industry/trend', methods=['GET'])
def industry_trend():
    try:
        city = request.args.get('city', '上海')
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT DATE_FORMAT(date, '%Y-%m') as month,
                   ROUND(AVG(agriculture_index),1) as agriculture,
                   ROUND(AVG(aviation_index),1) as aviation,
                   ROUND(AVG(disaster_risk_index),1) as disaster
            FROM industry_index WHERE city=%s
            GROUP BY DATE_FORMAT(date,'%Y-%m') ORDER BY month
        """, (city,))
        data = cursor.fetchall()
        cursor.close(); conn.close()
        return jsonify({'status': 'success', 'data': data})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

# 13. 行业指数城市对比（雷达图）
@bp.route('/industry/radar', methods=['GET'])
def industry_radar():
    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT city,
                   ROUND(AVG(agriculture_index),1) as agriculture,
                   ROUND(AVG(aviation_index),1) as aviation,
                   ROUND(AVG(disaster_risk_index),1) as disaster
            FROM industry_index GROUP BY city
        """)
        data = cursor.fetchall()
        cursor.close(); conn.close()
        return jsonify({'status': 'success', 'data': data})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

# 14. 自定义月度城市排名
@bp.route('/custom-rank', methods=['GET'])
def custom_rank():
    try:
        month = request.args.get('month')
        metric = request.args.get('metric', 'aqi')
        limit = request.args.get('limit', 10, type=int)

        conn = get_db()
        cursor = conn.cursor(dictionary=True)

        if not month:
            cursor.execute("SELECT DATE_FORMAT(MAX(date), '%Y-%m') AS latest_month FROM weather_data")
            row = cursor.fetchone()
            month = row['latest_month'] if row and row['latest_month'] else datetime.now().strftime('%Y-%m')

        metric_map = {
            'aqi': {'table': 'air_quality_data', 'field': 'aqi', 'label': 'AQI月均值', 'unit': '', 'order': 'ASC'},
            'pm25': {'table': 'air_quality_data', 'field': 'pm25', 'label': 'PM2.5月均值', 'unit': 'μg/m³', 'order': 'ASC'},
            'pm10': {'table': 'air_quality_data', 'field': 'pm10', 'label': 'PM10月均值', 'unit': 'μg/m³', 'order': 'ASC'},
            'precipitation': {'table': 'weather_data', 'field': 'precipitation', 'label': '月累计降雨量', 'unit': 'mm', 'order': 'DESC', 'aggregate': 'SUM'},
            'humidity': {'table': 'weather_data', 'field': 'humidity', 'label': '月均湿度', 'unit': '%', 'order': 'DESC'},
            'max_temp': {'table': 'weather_data', 'field': 'max_temp', 'label': '月均最高温', 'unit': '°C', 'order': 'DESC'}
        }

        conf = metric_map.get(metric, metric_map['aqi'])
        aggregate = conf.get('aggregate', 'AVG')

        query = f"""
            SELECT city,
                   ROUND({aggregate}({conf['field']}), 1) AS metric_value,
                   COUNT(*) AS record_count
            FROM {conf['table']}
            WHERE DATE_FORMAT(date, '%Y-%m') = %s
            GROUP BY city
            HAVING metric_value IS NOT NULL
            ORDER BY metric_value {conf['order']}, city ASC
            LIMIT %s
        """
        cursor.execute(query, (month, limit))
        data = cursor.fetchall()
        cursor.close(); conn.close()

        return jsonify({
            'status': 'success',
            'data': data,
            'month': month,
            'metric': metric,
            'metric_label': conf['label'],
            'unit': conf['unit'],
            'order': conf['order']
        })
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

# 15. 数据概览统计
@bp.route('/overview', methods=['GET'])
def overview():
    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT COUNT(*) as cnt FROM weather_data")
        weather_cnt = cursor.fetchone()['cnt']
        cursor.execute("SELECT COUNT(*) as cnt FROM air_quality_data")
        air_cnt = cursor.fetchone()['cnt']
        cursor.execute("SELECT COUNT(DISTINCT city) as cnt FROM weather_data")
        city_cnt = cursor.fetchone()['cnt']
        cursor.execute("SELECT MIN(date) as min_d, MAX(date) as max_d FROM weather_data")
        date_range = cursor.fetchone()
        cursor.close(); conn.close()
        return jsonify({'status': 'success', 'data': {
            'weather_count': weather_cnt,
            'air_count': air_cnt,
            'city_count': city_cnt,
            'date_from': str(date_range['min_d']),
            'date_to': str(date_range['max_d'])
        }})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

# 15. 预警数据（极端天气）
@bp.route('/warnings', methods=['GET'])
def get_warnings():
    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT city, date, day_weather, max_temp, min_temp,
                   precipitation, humidity
            FROM weather_data
            WHERE day_weather LIKE '%暴雨%'
               OR day_weather LIKE '%雷%'
               OR day_weather LIKE '%冰雹%'
               OR day_weather LIKE '%大雪%'
               OR max_temp > 38
               OR min_temp < -15
               OR precipitation > 50
            ORDER BY date DESC LIMIT 50
        """)
        data = cursor.fetchall()
        for row in data:
            row['date'] = str(row['date'])
        cursor.close(); conn.close()
        return jsonify({'status': 'success', 'data': data})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

# 16. 历史查询 - 天气
@bp.route('/query/weather', methods=['GET'])
def query_weather():
    try:
        city = request.args.get('city', '上海')
        start = request.args.get('start', '2021-01-01')
        end = request.args.get('end', '2026-12-31')
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT date, day_weather, night_weather,
                   max_temp, min_temp,
                   ROUND((max_temp+min_temp)/2,1) as avg_temp,
                   humidity, precipitation, wind_direction, wind_level
            FROM weather_data
            WHERE city=%s AND date BETWEEN %s AND %s
            ORDER BY date
        """, (city, start, end))
        data = cursor.fetchall()
        for row in data:
            row['date'] = str(row['date'])
        cursor.close(); conn.close()
        return jsonify({'status': 'success', 'data': data, 'total': len(data)})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

# 17. 历史查询 - 空气质量
@bp.route('/query/air', methods=['GET'])
def query_air():
    try:
        city = request.args.get('city', '上海')
        start = request.args.get('start', '2021-01-01')
        end = request.args.get('end', '2026-12-31')
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT date, aqi, air_quality, pm25, pm10, no2, so2, co, o3
            FROM air_quality_data
            WHERE city=%s AND date BETWEEN %s AND %s
            ORDER BY date
        """, (city, start, end))
        data = cursor.fetchall()
        for row in data:
            row['date'] = str(row['date'])
        cursor.close(); conn.close()
        return jsonify({'status': 'success', 'data': data, 'total': len(data)})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

# 18. 城市详情（用于地图点击）
@bp.route('/city/detail', methods=['GET'])
def city_detail():
    try:
        city = request.args.get('city', '上海')
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        # 最新天气
        cursor.execute("""
            SELECT w.city, w.date, w.day_weather, w.max_temp, w.min_temp,
                   ROUND((w.max_temp+w.min_temp)/2,1) as avg_temp,
                   w.humidity, w.precipitation, w.wind_direction, w.wind_level,
                   a.aqi, a.air_quality, a.pm25, a.pm10
            FROM weather_data w
            LEFT JOIN air_quality_data a ON w.city=a.city AND w.date=a.date
            WHERE w.city=%s ORDER BY w.date DESC LIMIT 1
        """, (city,))
        latest = cursor.fetchone()
        if latest: latest['date'] = str(latest['date'])
        # 年均统计
        cursor.execute("""
            SELECT ROUND(AVG(max_temp),1) as avg_max, ROUND(AVG(min_temp),1) as avg_min,
                   ROUND(AVG(humidity),1) as avg_humidity, ROUND(SUM(precipitation),1) as total_precip,
                   COUNT(*) as total_days
            FROM weather_data WHERE city=%s
        """, (city,))
        stats = cursor.fetchone()
        cursor.execute("SELECT ROUND(AVG(aqi),1) as avg_aqi FROM air_quality_data WHERE city=%s", (city,))
        air_stats = cursor.fetchone()
        cursor.close(); conn.close()
        return jsonify({'status': 'success', 'data': {'latest': latest, 'stats': stats, 'air_stats': air_stats}})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

# 19. 实时天气（最新数据）
@bp.route('/realtime', methods=['GET'])
def realtime():
    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT w.city,
                   ROUND((w.max_temp+w.min_temp)/2,1) as temp,
                   w.max_temp, w.min_temp,
                   w.humidity, w.precipitation,
                   w.day_weather as weather,
                   w.wind_direction, w.wind_level,
                   a.aqi, a.air_quality, a.pm25, a.pm10,
                   w.date
            FROM weather_data w
            LEFT JOIN air_quality_data a ON w.city=a.city AND w.date=a.date
            WHERE w.date = (SELECT MAX(date) FROM weather_data)
            ORDER BY w.city
        """)
        data = cursor.fetchall()
        for row in data:
            row['date'] = str(row['date'])
        cursor.close(); conn.close()
        return jsonify({'status': 'success', 'data': data})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500
