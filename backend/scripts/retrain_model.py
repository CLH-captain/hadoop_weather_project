"""基于 ads_weather_train_features 训练最高温/最低温双模型"""
import os
import sys
from datetime import datetime

import joblib
import numpy as np
import pandas as pd
import pymysql
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import FEATURE_COLS, MODEL_DIR, pymysql_config


def load_features():
    conn = pymysql.connect(**pymysql_config())
    df = pd.read_sql("""
        SELECT month_num, season_num, weekday_num,
               max_temp_lag1, max_temp_lag2, max_temp_lag3,
               min_temp_lag1, min_temp_lag2, min_temp_lag3,
               avg_max_temp_7d, avg_min_temp_7d, avg_humidity_7d,
               sum_precipitation_7d, avg_aqi_7d,
               target_max_temp, target_min_temp, city
        FROM ads_weather_train_features
        WHERE target_max_temp IS NOT NULL AND target_min_temp IS NOT NULL
    """, conn)
    conn.close()
    return df


def main():
    print('=' * 50)
    print('训练预测模型')
    print('=' * 50)

    df = load_features()
    print(f'\n样本数: {len(df)}')

    X = df[FEATURE_COLS].values
    y_max = df['target_max_temp'].values
    y_min = df['target_min_temp'].values

    X_train, X_test, y_max_train, y_max_test = train_test_split(X, y_max, test_size=0.2, random_state=42)
    _, _, y_min_train, y_min_test = train_test_split(X, y_min, test_size=0.2, random_state=42)

    params = dict(n_estimators=150, max_depth=6, learning_rate=0.1, min_samples_split=10, random_state=42)

    print('\n训练最高温模型...')
    model_max = GradientBoostingRegressor(**params)
    model_max.fit(X_train, y_max_train)
    pred_max = model_max.predict(X_test)
    print(f'  MAE={mean_absolute_error(y_max_test, pred_max):.2f}  R2={r2_score(y_max_test, pred_max):.4f}')

    print('\n训练最低温模型...')
    model_min = GradientBoostingRegressor(**params)
    model_min.fit(X_train, y_min_train)
    pred_min = model_min.predict(X_test)
    print(f'  MAE={mean_absolute_error(y_min_test, pred_min):.2f}  R2={r2_score(y_min_test, pred_min):.4f}')

    os.makedirs(MODEL_DIR, exist_ok=True)
    joblib.dump(model_max, os.path.join(MODEL_DIR, 'weather_model_max.pkl'))
    joblib.dump(model_min, os.path.join(MODEL_DIR, 'weather_model_min.pkl'))
    joblib.dump({
        'feature_cols': FEATURE_COLS,
        'cities': df['city'].unique().tolist(),
        'trained_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'n_samples': len(df),
        'mae_max': float(mean_absolute_error(y_max_test, pred_max)),
        'mae_min': float(mean_absolute_error(y_min_test, pred_min)),
        'rmse_max': float(np.sqrt(mean_squared_error(y_max_test, pred_max))),
        'rmse_min': float(np.sqrt(mean_squared_error(y_min_test, pred_min))),
    }, os.path.join(MODEL_DIR, 'weather_model_info.pkl'))

    print(f'\n模型已保存到 {MODEL_DIR}')
    print('=' * 50)


if __name__ == '__main__':
    main()
