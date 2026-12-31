-- Independent controls for all eight charts, using RAW (ClickHouse, UTC).
-- For a selection, add the same predicate to every SELECT before GROUP BY:
-- w.station_id = 2 AND w.timestamp >= toDateTime('2028-07-01 00:00:00', 'UTC')
--                  AND w.timestamp <  toDateTime('2028-07-08 00:00:00', 'UTC')
-- In the last SELECT combine the predicate with the existing WHERE via AND.

-- Four trends. Replace toStartOfDay with toStartOfHour for the Hour filter.
SELECT toStartOfDay(w.timestamp) AS period, s.city,
       avg(w.temperature_c) AS temperature_c_mean,
       avg(w.humidity_pct) AS humidity_pct_mean,
       avg(w.pressure_hpa) AS pressure_hpa_mean,
       avg(w.uv_index) AS uv_mean
FROM weather_analytics.Weather_Measurements AS w
INNER JOIN weather_analytics.DIM_STATIONS AS s ON s.station_id = w.station_id
GROUP BY period, s.city
ORDER BY period, s.city;

-- Visibility by station and weather.
SELECT s.city, t.weather_type, avg(w.visibility_km) AS mean_km
FROM weather_analytics.Weather_Measurements AS w
INNER JOIN weather_analytics.DIM_STATIONS AS s ON s.station_id = w.station_id
INNER JOIN weather_analytics.DIM_WEATHER_TYPES AS t ON t.weather_type_id = w.weather_type_id
GROUP BY s.city, t.weather_type
ORDER BY t.weather_type, s.city;

-- KPI in percentage points. Superset formats the fraction as a percentage.
SELECT countIf(w.is_anomaly) AS flagged, count() AS observations,
       100.0 * flagged / nullIf(observations, 0) AS anomaly_pct
FROM weather_analytics.Weather_Measurements AS w;

-- UV heatmap.
SELECT toHour(w.timestamp, 'UTC') AS utc_hour, s.city, avg(w.uv_index) AS mean_uv
FROM weather_analytics.Weather_Measurements AS w
INNER JOIN weather_analytics.DIM_STATIONS AS s ON s.station_id = w.station_id
GROUP BY utc_hour, s.city
ORDER BY utc_hour, s.city;

-- Top 10. Only pressure deviation (hPa) determines severity.
SELECT w.timestamp, s.city, w.measurement_id,
       abs(toFloat64(w.pressure_hpa) - s.pressure_base_hpa) AS delta_hpa,
       w.pressure_hpa, w.temperature_c, w.wind_speed_ms, w.humidity_pct
FROM weather_analytics.Weather_Measurements AS w
INNER JOIN weather_analytics.DIM_STATIONS AS s ON s.station_id = w.station_id
WHERE w.is_anomaly = 1
ORDER BY delta_hpa DESC, w.measurement_id ASC
LIMIT 10;
