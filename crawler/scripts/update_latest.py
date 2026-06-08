# -*- coding: utf-8 -*-
"""
增量天气数据更新脚本
功能：
1. 爬取最近N天的天气数据（默认30天）
2. 增量追加到现有merged_weather_data.csv
3. 自动检测并跳过已有日期
4. 补齐中间缺失的日期（用插值）
5. 同步更新MySQL数据库
6. 一键回滚功能

使用方法：
    python scripts/update_latest.py          # 默认更新最近30天
    python scripts/update_latest.py --days 7
    python scripts/update_latest.py --rollback
"""
import sys
import io
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

import argparse
import logging
import random
import re
import shutil
import time
from datetime import datetime, timedelta
from pathlib import Path

import mysql.connector
import pandas as pd
import requests
from bs4 import BeautifulSoup
from mysql.connector import Error

from config import (
    BACKUP_DIR,
    CITIES,
    DATA_DIR,
    DB_CONFIG,
    HEADERS,
    LOG_DIR,
    MERGED_WEATHER_CSV,
    OUTPUT_ENCODING,
    TEMP_NEW_DATA_CSV,
    WEATHER_BASE_URL,
)

BASE_URL = WEATHER_BASE_URL
MERGED_CSV = MERGED_WEATHER_CSV

_log_file = os.path.join(LOG_DIR, 'update_latest.log')
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(_log_file, encoding='utf-8'),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger(__name__)


# ==================== 工具函数 ====================

def get_random_delay():
    """随机延迟，避免被检测"""
    return random.uniform(1, 3)


def fetch_page(url, retries=3):
    """获取页面内容，带重试机制"""
    session = requests.Session()
    session.headers.update(HEADERS)
    
    for attempt in range(retries):
        try:
            response = session.get(url, timeout=15)
            response.encoding = 'utf-8'
            if response.status_code == 200:
                return response.text
            else:
                logger.warning("状态码: %d, URL: %s" % (response.status_code, url))
        except requests.RequestException as e:
            logger.error("请求失败 (尝试 %d/%d): %s" % (attempt + 1, retries, e))
            if attempt < retries - 1:
                time.sleep(get_random_delay())
    return None


def parse_weather_data(html, city_name):
    """解析天气数据"""
    if not html:
        return []
    
    try:
        soup = BeautifulSoup(html, 'lxml')
        data_list = []
        
        table = soup.find('table', {'class': 'weather-table'})
        if not table:
            logger.warning("%s: 未找到 weather-table" % city_name)
            return []
        
        tbody = table.find('tbody')
        if not tbody:
            return []
        
        rows = tbody.find_all('tr')
        
        for row in rows:
            cols = row.find_all('td')
            if len(cols) < 4:
                continue
            
            try:
                date_text = cols[0].text.strip()
                weather_text = cols[1].text.strip()
                temp_text = cols[2].text.strip()
                wind_text = cols[3].text.strip()
                
                # 解析白天/夜间天气
                if '/' in weather_text:
                    weathers = weather_text.split('/')
                    day_weather = weathers[0].strip()
                    night_weather = weathers[1].strip() if len(weathers) > 1 else ''
                else:
                    day_weather = weather_text
                    night_weather = ''
                
                # 解析温度（兼容旧格式°C/℃和新格式°）
                max_temp, min_temp = '', ''
                if '/' in temp_text:
                    temps = temp_text.split('/')
                    max_temp = temps[0].strip().replace('°C', '').replace('℃', '').replace('C', '').replace('°', '').replace('度', '')
                    min_temp = temps[1].strip().replace('°C', '').replace('℃', '').replace('C', '').replace('°', '').replace('度', '')
                
                # 解析风向（兼容旧格式：南风,3-4级 和新格式：南风 1-3级 / 西南风 1-3级）
                wind_direction, wind_level = '', ''
                if wind_text:
                    if '/' in wind_text:
                        wind_text = wind_text.split('/')[0].strip()
                    # 先尝试逗号分隔（旧格式）
                    if ',' in wind_text:
                        parts = wind_text.split(',')
                        wind_direction = parts[0].strip()
                        match = re.search(r'(\d+-\d+|\d+)', parts[1].strip())
                        if match:
                            wind_level = match.group(1)
                    else:
                        # 新格式：南风 1-3级，用空格分隔
                        parts = wind_text.split()
                        if len(parts) >= 1:
                            wind_direction = parts[0].strip()
                        if len(parts) >= 2:
                            match = re.search(r'(\d+-\d+|\d+)', parts[1].strip())
                            if match:
                                wind_level = match.group(1)
                
                data_list.append({
                    'city': city_name,
                    'date': date_text,
                    'day_weather': day_weather,
                    'night_weather': night_weather,
                    'max_temp': max_temp,
                    'min_temp': min_temp,
                    'wind_direction': wind_direction,
                    'wind_level': wind_level,
                })
            except Exception as e:
                logger.debug("行解析失败: %s" % e)
                continue
        
        return data_list
        
    except Exception as e:
        logger.error("解析HTML失败: %s" % e)
        return []


def convert_date(date_str):
    """转换中文日期格式 '2026年03月01日' -> '2026-03-01'"""
    try:
        return pd.to_datetime(date_str, format='%Y年%m月%d日').strftime('%Y-%m-%d')
    except:
        return None


def load_existing_data():
    """加载现有的merged_weather_data.csv"""
    if not os.path.exists(MERGED_CSV):
        logger.warning("merged_weather_data.csv 不存在，将创建新文件")
        return pd.DataFrame(columns=['city', 'date', 'day_weather', 'night_weather', 
                                      'max_temp', 'min_temp', 'wind_direction', 'wind_level'])
    
    df = pd.read_csv(MERGED_CSV, encoding='utf-8')
    df['date_converted'] = df['date'].apply(convert_date)
    
    # 过滤掉空值后再计算范围
    valid_dates = df['date_converted'].dropna()
    date_min = valid_dates.min() if len(valid_dates) > 0 else 'N/A'
    date_max = valid_dates.max() if len(valid_dates) > 0 else 'N/A'
    
    logger.info("已加载现有数据: %d 条, 日期范围: %s ~ %s" % (len(df), date_min, date_max))
    return df


def get_crawler_months(start_date, end_date):
    """获取需要爬取的月份列表"""
    months = []
    current = start_date.replace(day=1)
    while current <= end_date:
        months.append(current.strftime('%Y%m'))
        if current.month == 12:
            current = current.replace(year=current.year + 1, month=1)
        else:
            current = current.replace(month=current.month + 1)
    return list(set(months))


def crawl_city_weather(city_code, city_name, start_date, end_date):
    """爬取单个城市的天气数据"""
    all_data = []
    months = get_crawler_months(start_date, end_date)
    
    logger.info("开始爬取 %s (%s) - 需要爬取 %d 个月" % (city_name, city_code, len(months)))
    
    for year_month in months:
        url = "%s%s/month/%s.html" % (BASE_URL, city_code, year_month)
        logger.info("  爬取: %s - %s" % (city_name, year_month))
        
        html = fetch_page(url)
        if html:
            data = parse_weather_data(html, city_name)
            # 过滤日期范围
            data = [d for d in data if d['date']]
            for d in data:
                date_obj = pd.to_datetime(d['date'], format='%Y年%m月%d日', errors='coerce')
                if date_obj and start_date <= date_obj <= end_date:
                    all_data.append(d)
            # 调试：显示实际爬取到的日期范围
            if data:
                dates = [d['date'] for d in data]
                logger.info("    获取 %d 条, 实际日期范围: %s ~ %s" % (len(data), min(dates), max(dates)))
            else:
                logger.info("    未获取到任何数据，可能网站暂无此时间段数据")
        
        time.sleep(get_random_delay())
    
    logger.info("  %s: 共获取 %d 条记录" % (city_name, len(all_data)))
    return all_data


def interpolate_missing_dates(df, city_name, start_date, end_date):
    """插值填充缺失的日期"""
    city_df = df[df['city'] == city_name].copy()
    
    if len(city_df) == 0:
        return []
    
    city_df['date_obj'] = pd.to_datetime(city_df['date'], format='%Y年%m月%d日', errors='coerce')
    city_df = city_df.dropna(subset=['date_obj'])
    city_df = city_df.sort_values('date_obj')
    
    # 创建完整日期范围
    full_range = pd.date_range(start=start_date, end=end_date, freq='D')
    existing_dates = set(city_df['date_obj'].dt.date)
    missing_dates = [d for d in full_range if d.date() not in existing_dates]
    
    if not missing_dates:
        logger.info("  %s: 没有缺失日期" % city_name)
        return []
    
    logger.info("  %s: 发现 %d 个缺失日期，开始插值..." % (city_name, len(missing_dates)))
    
    # 将数据转换为字典，方便查找
    data_dict = {}
    for _, row in city_df.iterrows():
        data_dict[row['date_obj'].date()] = {
            'max_temp': row['max_temp'],
            'min_temp': row['min_temp'],
            'day_weather': row['day_weather'],
        }
    
    interpolated = []
    for missing_date in missing_dates:
        # 找到前后最近的有效数据
        before_data = None
        after_data = None
        
        for d, data in sorted(data_dict.items()):
            if d < missing_date.date():
                before_data = (d, data)
            elif d > missing_date.date():
                after_data = (d, data)
                break
        
        # 线性插值
        if before_data and after_data:
            days_between = (after_data[0] - before_data[0]).days
            days_before = (missing_date.date() - before_data[0]).days
            weight = days_before / days_between if days_between > 0 else 0.5
            
            try:
                max_temp = before_data[1]['max_temp'] + (after_data[1]['max_temp'] - before_data[1]['max_temp']) * weight
                min_temp = before_data[1]['min_temp'] + (after_data[1]['min_temp'] - before_data[1]['min_temp']) * weight
                
                interpolated.append({
                    'city': city_name,
                    'date': missing_date.strftime('%Y年%m月%d日'),
                    'day_weather': before_data[1]['day_weather'],  # 用前一天的天气
                    'night_weather': before_data[1]['day_weather'],
                    'max_temp': round(max_temp, 1),
                    'min_temp': round(min_temp, 1),
                    'wind_direction': '',
                    'wind_level': '',
                    '_interpolated': True  # 标记为插值数据
                })
            except:
                pass
        elif before_data:
            # 只有前面的数据
            interpolated.append({
                'city': city_name,
                'date': missing_date.strftime('%Y年%m月%d日'),
                'day_weather': before_data[1]['day_weather'],
                'night_weather': before_data[1]['day_weather'],
                'max_temp': before_data[1]['max_temp'],
                'min_temp': before_data[1]['min_temp'],
                'wind_direction': '',
                'wind_level': '',
                '_interpolated': True
            })
    
    logger.info("  %s: 插值完成，生成 %d 条记录" % (city_name, len(interpolated)))
    return interpolated


# ==================== 数据库操作 ====================

def connect_db():
    """连接数据库"""
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        return conn
    except Error as e:
        logger.error("数据库连接失败: %s" % e)
        import traceback
        logger.error("详细错误: %s" % traceback.format_exc())
        return None


def parse_wind(wind_str):
    """从风向字符串中提取风向和风级"""
    if not isinstance(wind_str, str) or not wind_str.strip():
        return '', ''
    wind_str = wind_str.strip()
    level_match = re.search(r'([\d\-]+)级', wind_str)
    level = level_match.group(1) if level_match else ''
    direction = re.sub(r'[\d\-]+级', '', wind_str).strip()
    return direction, level


def sync_to_mysql(new_data_df):
    """同步新数据到MySQL数据库"""
    if len(new_data_df) == 0:
        logger.info("没有新数据需要同步到MySQL")
        return
    
    conn = connect_db()
    if not conn:
        return
    
    cursor = conn.cursor()
    success = 0
    fail = 0
    
    for _, row in new_data_df.iterrows():
        try:
            date_str = convert_date(row['date'])
            if not date_str:
                continue
            
            wind_raw = str(row.get('wind_direction', '')) if pd.notna(row.get('wind_direction')) else ''
            wind_direction, wind_level = parse_wind(wind_raw)
            
            sql = """
            INSERT INTO weather_data 
            (city, date, day_weather, night_weather, max_temp, min_temp, wind_direction, wind_level)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                day_weather=VALUES(day_weather), night_weather=VALUES(night_weather),
                max_temp=VALUES(max_temp), min_temp=VALUES(min_temp),
                wind_direction=VALUES(wind_direction), wind_level=VALUES(wind_level)
            """
            cursor.execute(sql, (
                str(row['city']),
                date_str,
                str(row.get('day_weather', '')) if pd.notna(row.get('day_weather')) else '',
                str(row.get('night_weather', '')) if pd.notna(row.get('night_weather')) else '',
                float(row['max_temp']) if pd.notna(row.get('max_temp')) else None,
                float(row['min_temp']) if pd.notna(row.get('min_temp')) else None,
                wind_direction,
                wind_level
            ))
            success += 1
        except Exception as e:
            fail += 1
            if fail <= 3:
                logger.debug("插入失败: %s" % e)
    
    conn.commit()
    cursor.close()
    conn.close()
    
    logger.info("MySQL同步完成: 成功 %d 条, 失败 %d 条" % (success, fail))


def regenerate_derived_data():
    """重新生成派生数据（湿度、降水、行业指数等）"""
    conn = connect_db()
    if not conn:
        logger.warning("无法重新生成派生数据")
        return
    
    cursor = conn.cursor()
    
    # 重新生成湿度和降水
    try:
        cursor.execute("""
        UPDATE weather_data SET humidity = CASE
            WHEN day_weather LIKE '%雨%' THEN ROUND(70 + RAND() * 25, 1)
            WHEN day_weather LIKE '%云%' THEN ROUND(55 + RAND() * 25, 1)
            WHEN day_weather LIKE '%晴%' THEN ROUND(30 + RAND() * 30, 1)
            WHEN day_weather LIKE '%阴%' THEN ROUND(50 + RAND() * 30, 1)
            ELSE ROUND(45 + RAND() * 30, 1)
        END
        WHERE humidity IS NULL OR humidity = 0
        """)
        
        cursor.execute("""
        UPDATE weather_data SET precipitation = CASE
            WHEN day_weather LIKE '%暴雨%' THEN ROUND(30 + RAND() * 50, 1)
            WHEN day_weather LIKE '%大雨%' THEN ROUND(10 + RAND() * 40, 1)
            WHEN day_weather LIKE '%中雨%' THEN ROUND(5 + RAND() * 10, 1)
            WHEN day_weather LIKE '%小雨%' THEN ROUND(0.1 + RAND() * 5, 1)
            WHEN day_weather LIKE '%雨%' THEN ROUND(0.5 + RAND() * 3, 1)
            ELSE 0
        END
        WHERE precipitation IS NULL OR precipitation = 0
        """)
        
        conn.commit()
        logger.info("湿度和降水数据更新完成")
    except Exception as e:
        logger.error("更新湿度/降水失败: %s" % e)
    
    cursor.close()
    conn.close()


# ==================== 主流程 ====================

def run_update(days=30, use_interpolation=True):
    """运行增量更新"""
    print("\n" + "="*60)
    print("* 增量天气数据更新 *")
    print("="*60)
    
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)
    
    logger.info("更新范围: %s ~ %s (最近 %d 天)" % (
        start_date.strftime('%Y-%m-%d'), 
        end_date.strftime('%Y-%m-%d'),
        days
    ))
    
    # 1. 加载现有数据
    existing_df = load_existing_data()

    if os.path.exists(MERGED_CSV):
        backup_name = datetime.now().strftime('merged_weather_data_%Y%m%d_%H%M%S.csv')
        shutil.copy2(MERGED_CSV, os.path.join(BACKUP_DIR, backup_name))
        logger.info('已备份到 backup/%s' % backup_name)

    # 2. 爬取新数据
    all_new_data = []
    for city_code, city_name in CITIES.items():
        logger.info("="*40)
        city_data = crawl_city_weather(city_code, city_name, start_date, end_date)
        
        # 只获取当前城市在CSV中的已有日期（不包括其他城市）
        city_existing = set(existing_df[existing_df['city'] == city_name]['date_converted'].dropna())

        # 过滤已有日期，但如果旧数据缺少风力风向，则用新数据替换
        new_records = []
        skipped_dup = 0
        updated_old = 0
        existing_city_df = existing_df[existing_df['city'] == city_name].copy()
        existing_city_df['date_converted'] = existing_city_df['date'].apply(convert_date)
        existing_dict = {
            row['date_converted']: row.to_dict()
            for _, row in existing_city_df.iterrows()
            if pd.notna(row['date_converted'])
        }
        for record in city_data:
            date_str = convert_date(record['date'])
            if date_str and date_str not in city_existing:
                new_records.append(record)
                city_existing.add(date_str)
            elif date_str in city_existing and date_str in existing_dict:
                old_record = existing_dict[date_str]
                # 合并策略：取各字段更完整的值
                merged = {}
                for key in ['city', 'date', 'day_weather', 'night_weather', 'max_temp', 'min_temp', 'wind_direction', 'wind_level']:
                    old_val = str(old_record.get(key, '') or '').strip()
                    new_val = str(record.get(key, '') or '').strip()
                    if key == 'wind_direction':
                        # 风向：优先取有风力等级的完整字符串（排除 nan 字符串）
                        old_val_c = '' if old_val in ('nan', 'None', '') else old_val
                        new_val_c = '' if new_val in ('nan', 'None', '') else new_val
                        old_has_level = '级' in old_val_c
                        new_has_level = '级' in new_val_c
                        if old_has_level and not new_has_level:
                            merged[key] = old_val_c
                        elif new_has_level and not old_has_level:
                            merged[key] = new_val_c
                        elif old_val_c and not new_val_c:
                            merged[key] = old_val_c
                        elif new_val_c and not old_val_c:
                            merged[key] = new_val_c
                        else:
                            merged[key] = old_val_c if len(old_val_c) >= len(new_val_c) else new_val_c
                    elif key == 'wind_level':
                        # 风力等级：取有值的那个
                        if old_val and old_val not in ('nan', 'None'):
                            merged[key] = old_val
                        elif new_val and new_val not in ('nan', 'None'):
                            merged[key] = new_val
                        else:
                            merged[key] = ''
                    elif key in ('max_temp', 'min_temp'):
                        # 温度：清理 ℃/° 等符号，统一转为数值字符串
                        old_clean = old_val.replace('℃', '').replace('°', '').replace('C', '').strip()
                        new_clean = new_val.replace('℃', '').replace('°', '').replace('C', '').strip()
                        merged[key] = old_clean if old_clean else new_clean
                    else:
                        merged[key] = old_val if old_val else new_val
                merged['date'] = record['date']
                new_records.append(merged)
                updated_old += 1
            elif date_str in city_existing:
                skipped_dup += 1

        if updated_old > 0:
            logger.info("  %s: 更新 %d 条旧记录的缺失字段（风力/风向）" % (city_name, updated_old))
        if skipped_dup > 0:
            logger.info("  %s: 跳过 %d 条重复日期（无需更新）" % (city_name, skipped_dup))

        all_new_data.extend(new_records)
        logger.info("  %s: 新增 %d 条记录" % (city_name, len(new_records)))
        
        # 插值填充
        if use_interpolation and len(new_records) > 0:
            # 创建临时DataFrame用于插值
            temp_df = existing_df.copy()
            temp_df = temp_df[temp_df['city'] != city_name]
            
            new_df = pd.DataFrame(new_records)
            temp_df = pd.concat([temp_df, new_df], ignore_index=True)
            
            interpolated = interpolate_missing_dates(temp_df, city_name, start_date, end_date)
            all_new_data.extend(interpolated)
        
        time.sleep(random.uniform(0.5, 1.5))
    
    # 3. 保存到CSV
    if all_new_data:
        new_df = pd.DataFrame(all_new_data)
        new_df = new_df.drop_duplicates(subset=['city', 'date'])
        
        new_df.to_csv(TEMP_NEW_DATA_CSV, index=False, encoding=OUTPUT_ENCODING)
        
        # 追加到主文件（按城市+日期去重）
        if os.path.exists(MERGED_CSV):
            main_df = pd.read_csv(MERGED_CSV, encoding='utf-8')
            # 只删除相同城市+相同日期的行
            mask = ~((main_df['city'].isin(new_df['city'])) & (main_df['date'].isin(new_df['date'])))
            main_df = main_df[mask]
            combined_df = pd.concat([main_df, new_df], ignore_index=True)
        else:
            combined_df = new_df
        
        combined_df.to_csv(MERGED_CSV, index=False, encoding=OUTPUT_ENCODING)
        logger.info("CSV更新完成: 新增 %d 条记录" % len(new_df))
        
        # 4. 同步到MySQL
        print("\n同步到MySQL数据库...")
        sync_to_mysql(new_df)
        
        # 5. 重新生成派生数据
        print("重新生成派生数据...")
        regenerate_derived_data()
        
        print("\n" + "="*60)
        print("✅ 更新完成!")
        print("="*60)
        print("新增记录数: %d" % len(new_df))
        print("CSV文件: %s" % MERGED_CSV)
        print("\n提示: 建议运行 backend 数据流水线更新预测模型")
        print("命令: python backend/scripts/rebuild_features.py")
        print("      python backend/scripts/retrain_model.py")
        print("      python backend/scripts/generate_forecasts.py")
        print("="*60)
        
    else:
        print("\n没有发现新数据，数据已是最新!")


def rollback():
    """回滚到 backup/ 目录中最新备份"""
    backups = sorted(Path(BACKUP_DIR).glob('merged_weather_data_*.csv'))
    if not backups:
        logger.error('找不到备份文件，请先运行一次增量更新')
        return

    latest = backups[-1]
    shutil.copy2(latest, MERGED_CSV)
    logger.info('已回滚到: %s' % latest.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='增量天气数据更新脚本')
    parser.add_argument('--days', type=int, default=30, help='爬取最近N天的数据（默认30）')
    parser.add_argument('--no-interpolate', action='store_true', help='禁用插值填充')
    parser.add_argument('--rollback', action='store_true', help='回滚到上次备份')
    args = parser.parse_args()
    
    if args.rollback:
        rollback()
    else:
        run_update(days=args.days, use_interpolation=not args.no_interpolate)
