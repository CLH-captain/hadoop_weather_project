from flask import Blueprint, jsonify, request
import mysql.connector
from datetime import datetime, timedelta
from config import DB_CONFIG

bp = Blueprint('data', __name__, url_prefix='/api/data')

def get_db():
    conn = mysql.connector.connect(**DB_CONFIG)
    conn.set_charset_collation('utf8mb4')
    return conn


def _table_has_rows(cursor, table):
    try:
        cursor.execute(f'SELECT 1 FROM {table} LIMIT 1')
        return cursor.fetchone() is not None
    except Exception:
        return False


def _parse_date_range(start, end, max_days=90):
    s = datetime.strptime(start[:10], '%Y-%m-%d').date()
    e = datetime.strptime(end[:10], '%Y-%m-%d').date()
    if e < s:
        s, e = e, s
    if (e - s).days > max_days:
        e = s + timedelta(days=max_days)
    return s, e

# 气象日级记录低于此阈值视为原始数据不足（当前为 5 城：盐城/包头/兰州/南通/温州）
WEATHER_SPARSE_DAY_THRESHOLD = 100


# 1. 获取城市列表
@bp.route('/cities', methods=['GET'])
def get_cities():
    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT DISTINCT city FROM weather_data ORDER BY city")
        data = [r['city'] for r in cursor.fetchall()]
        if not data:
            cursor.execute("SELECT DISTINCT city FROM ads_city_monthly_trend ORDER BY city")
            data = [r['city'] for r in cursor.fetchall()]
        cursor.close(); conn.close()
        return jsonify({'status': 'success', 'data': data})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500


@bp.route('/weather/sparse-cities', methods=['GET'])
def weather_sparse_cities():
    """原始气象爬取记录不足的城市（可视化图表仅供参考）。"""
    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT city, COUNT(*) AS weather_days
            FROM weather_data
            GROUP BY city
            HAVING weather_days < %s
            ORDER BY weather_days
        """, (WEATHER_SPARSE_DAY_THRESHOLD,))
        rows = cursor.fetchall()
        cursor.close()
        conn.close()
        return jsonify({
            'status': 'success',
            'threshold': WEATHER_SPARSE_DAY_THRESHOLD,
            'data': rows,
        })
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
                   ROUND(AVG(COALESCE(avg_temp, (max_temp+min_temp)/2)),1) as avg_temp,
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
                   ROUND(AVG(COALESCE(avg_temp, (max_temp+min_temp)/2)),1) as avg_temp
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

# 4b. 全局天气类型占比（大屏用）
@bp.route('/weather/type-summary', methods=['GET'])
def weather_type_summary():
    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT day_weather, COUNT(*) AS count
            FROM weather_data
            WHERE day_weather IS NOT NULL AND day_weather != ''
            GROUP BY day_weather
        """)
        rows = cursor.fetchall()
        cursor.close(); conn.close()

        buckets = {
            'sunny': {'label': '晴/多云', 'icon': '☀️', 'color': '#f59e0b', 'count': 0},
            'rainy': {'label': '雨天', 'icon': '🌧️', 'color': '#06b6d4', 'count': 0},
            'cloudy': {'label': '阴天', 'icon': '🌫️', 'color': '#94a3b8', 'count': 0},
            'other': {'label': '雪/雾', 'icon': '❄️', 'color': '#a5f3fc', 'count': 0},
        }
        for row in rows:
            w = row['day_weather'] or ''
            cnt = row['count']
            if '雨' in w:
                buckets['rainy']['count'] += cnt
            elif '晴' in w or '云' in w:
                buckets['sunny']['count'] += cnt
            elif '阴' in w:
                buckets['cloudy']['count'] += cnt
            else:
                buckets['other']['count'] += cnt

        total = sum(b['count'] for b in buckets.values()) or 1
        data = []
        for key in ('sunny', 'rainy', 'cloudy', 'other'):
            b = buckets[key]
            pct = round(b['count'] * 100 / total)
            data.append({
                'key': key, 'label': b['label'], 'icon': b['icon'], 'color': b['color'],
                'count': b['count'], 'pct': pct, 'value': f'{pct}%',
            })
        return jsonify({'status': 'success', 'data': data, 'total': total})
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
                   COUNT(CASE WHEN COALESCE(is_rainy, CASE WHEN precipitation > 0.1 THEN 1 ELSE 0 END) = 1 THEN 1 END) as rainy_days
            FROM weather_data WHERE city=%s
            GROUP BY DATE_FORMAT(date,'%Y-%m') ORDER BY month
        """, (city,))
        data = cursor.fetchall()
        cursor.close(); conn.close()
        return jsonify({'status': 'success', 'data': data})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

# 7b. 气象小时趋势（需先 import_warehouse_hourly.py）
@bp.route('/weather/hourly', methods=['GET'])
def weather_hourly():
    try:
        city = request.args.get('city', '上海')
        start = request.args.get('start', '')
        end = request.args.get('end', '')
        if not start or not end:
            return jsonify({'status': 'error', 'message': '请提供 start 与 end（YYYY-MM-DD）'}), 400
        s, e = _parse_date_range(start, end, max_days=31)
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        if not _table_has_rows(cursor, 'weather_hourly'):
            cursor.close(); conn.close()
            return jsonify({'status': 'error', 'message': '小时数据未导入，请运行 import_warehouse_hourly.py --weather'}), 404
        cursor.execute("""
            SELECT DATE_FORMAT(obs_time, '%m-%d %H:00') AS label,
                   obs_time, temp_c, precip_1h_mm, wind_speed_ms
            FROM weather_hourly
            WHERE city=%s AND obs_time >= %s AND obs_time < DATE_ADD(%s, INTERVAL 1 DAY)
            ORDER BY obs_time
        """, (city, s, e))
        data = cursor.fetchall()
        cursor.close(); conn.close()
        return jsonify({'status': 'success', 'data': data, 'city': city, 'start': str(s), 'end': str(e)})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500


@bp.route('/air/hourly', methods=['GET'])
def air_hourly():
    try:
        city = request.args.get('city', '上海')
        start = request.args.get('start', '')
        end = request.args.get('end', '')
        if not start or not end:
            return jsonify({'status': 'error', 'message': '请提供 start 与 end（YYYY-MM-DD）'}), 400
        s, e = _parse_date_range(start, end, max_days=31)
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        if not _table_has_rows(cursor, 'air_hourly'):
            cursor.close(); conn.close()
            return jsonify({'status': 'error', 'message': '小时数据未导入，请运行 import_warehouse_hourly.py'}), 404
        cursor.execute("""
            SELECT DATE_FORMAT(obs_time, '%m-%d %H:00') AS label,
                   obs_time, aqi, air_quality, pm25, pm10, no2, so2, co, o3
            FROM air_hourly
            WHERE city=%s AND obs_time >= %s AND obs_time < DATE_ADD(%s, INTERVAL 1 DAY)
            ORDER BY obs_time
        """, (city, s, e))
        data = cursor.fetchall()
        cursor.close(); conn.close()
        return jsonify({'status': 'success', 'data': data, 'city': city, 'start': str(s), 'end': str(e)})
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
            month = row['latest_month'] if row and row['latest_month'] else None
            if not month:
                cursor.execute("SELECT MAX(stat_month) AS latest_month FROM ads_city_monthly_trend")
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

        if metric == 'max_temp' and conf['table'] == 'weather_data':
            cursor.execute('SELECT COUNT(*) AS cnt FROM weather_data')
            if cursor.fetchone()['cnt'] == 0:
                cursor.execute("""
                    SELECT city, avg_max_temp AS metric_value, record_days AS record_count
                    FROM ads_city_monthly_trend
                    WHERE stat_month = %s AND avg_max_temp IS NOT NULL
                    ORDER BY avg_max_temp DESC, city ASC
                    LIMIT %s
                """, (month, limit))
                data = cursor.fetchall()
                cursor.close(); conn.close()
                return jsonify({
                    'status': 'success', 'data': data, 'month': month, 'metric': metric,
                    'metric_label': '月均最高温', 'unit': '°C', 'order': 'DESC',
                })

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

        cursor.execute('SELECT COUNT(*) AS cnt FROM weather_data')
        mysql_weather = cursor.fetchone()['cnt']
        cursor.execute('SELECT COUNT(*) AS cnt FROM air_quality_data')
        mysql_air = cursor.fetchone()['cnt']
        cursor.execute('SELECT COUNT(DISTINCT city) AS cnt FROM weather_data')
        city_cnt = cursor.fetchone()['cnt']
        cursor.execute('SELECT MIN(date) AS min_d, MAX(date) AS max_d FROM weather_data')
        date_range = cursor.fetchone()

        ads_counts = {}
        for key, table in (
            ('train_features', 'ads_weather_train_features'),
            ('extreme_events', 'ads_extreme_events'),
            ('monthly_trend', 'ads_city_monthly_trend'),
        ):
            try:
                cursor.execute(f'SELECT COUNT(*) AS cnt FROM {table}')
                ads_counts[key] = cursor.fetchone()['cnt']
            except Exception:
                ads_counts[key] = 0

        if city_cnt == 0:
            cursor.execute('SELECT COUNT(DISTINCT city) AS cnt FROM ads_city_monthly_trend')
            city_cnt = cursor.fetchone()['cnt']
        if not date_range or not date_range['min_d']:
            cursor.execute(
                'SELECT MIN(feature_date) AS min_d, MAX(feature_date) AS max_d '
                'FROM ads_weather_train_features'
            )
            date_range = cursor.fetchone()

        min_d = date_range['min_d'] if date_range else None
        max_d = date_range['max_d'] if date_range else None
        data_years = 0
        if min_d and max_d:
            data_years = max(1, max_d.year - min_d.year + 1)

        cursor.close()
        conn.close()

        # HDFS 全量规模（Hive/Spark 分析用，见 bigdata/README.md）
        hdfs_air_hourly = 31_650_000
        hdfs_volume_gb = 4.6
        mysql_total = mysql_weather + mysql_air

        return jsonify({'status': 'success', 'data': {
            'weather_count': mysql_weather,
            'air_count': mysql_air,
            'mysql_total': mysql_total,
            'city_count': city_cnt,
            'date_from': str(min_d) if min_d else '',
            'date_to': str(max_d) if max_d else '',
            'data_years': data_years,
            'data_volume_label': f'{hdfs_air_hourly // 10000}万+',
            'hdfs_air_hourly': hdfs_air_hourly,
            'hdfs_volume_gb': hdfs_volume_gb,
            'bigdata_train_features': ads_counts.get('train_features', 0),
            'bigdata_extreme_events': ads_counts.get('extreme_events', 0),
            'bigdata_monthly_trend': ads_counts.get('monthly_trend', 0),
            'viz_source': 'mysql_subset',
            'hdfs_source': 'hive_spark_full',
        }})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500


@bp.route('/available-months', methods=['GET'])
def available_months():
    """返回可选月份列表（排名/筛选下拉用）"""
    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT DISTINCT DATE_FORMAT(date, '%Y-%m') AS month
            FROM weather_data
            WHERE date IS NOT NULL
            ORDER BY month DESC
        """)
        months = [r['month'] for r in cursor.fetchall() if r['month']]
        if not months:
            cursor.execute("""
                SELECT DISTINCT stat_month AS month
                FROM ads_city_monthly_trend
                WHERE stat_month IS NOT NULL
                ORDER BY stat_month DESC
            """)
            months = [r['month'] for r in cursor.fetchall() if r['month']]
        cursor.close()
        conn.close()
        return jsonify({'status': 'success', 'data': months})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

# 15. 预警数据（优先 Spark 极端事件 ADS 表）
@bp.route('/warnings', methods=['GET'])
def get_warnings():
    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute('SELECT COUNT(*) AS cnt FROM ads_extreme_events')
        spark_cnt = cursor.fetchone()['cnt']
        if spark_cnt > 0:
            cursor.execute("""
                SELECT city, event_date AS date, day_weather, max_temp, min_temp,
                       NULL AS precipitation, NULL AS humidity,
                       is_extreme_heat, is_extreme_disaster
                FROM ads_extreme_events
                ORDER BY event_date DESC, max_temp DESC
                LIMIT 80
            """)
        else:
            cursor.execute("""
                SELECT city, date, day_weather, max_temp, min_temp,
                       precipitation, humidity,
                       NULL AS is_extreme_heat, NULL AS is_extreme_disaster
                FROM weather_data
                WHERE day_weather LIKE '%暴雨%'
                   OR day_weather LIKE '%雷%'
                   OR day_weather LIKE '%冰雹%'
                   OR day_weather LIKE '%大雪%'
                   OR max_temp > 38
                   OR min_temp < -15
                   OR precipitation > 50
                ORDER BY date DESC LIMIT 80
            """)
        data = cursor.fetchall()
        for row in data:
            row['date'] = str(row['date'])
        cursor.close(); conn.close()
        return jsonify({'status': 'success', 'data': data, 'source': 'spark' if spark_cnt > 0 else 'weather'})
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
                   ROUND(COALESCE(avg_temp, (max_temp+min_temp)/2),1) as avg_temp,
                   humidity, precipitation, is_rainy,
                   wind_direction, wind_level, obs_hours, station_count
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
                   ROUND(COALESCE(w.avg_temp, (w.max_temp+w.min_temp)/2),1) as avg_temp,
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
                   ROUND(COALESCE(w.avg_temp, (w.max_temp+w.min_temp)/2),1) as temp,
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
