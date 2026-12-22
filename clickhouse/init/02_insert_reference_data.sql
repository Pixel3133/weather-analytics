
-- Заполнение справочника метеостанций
INSERT INTO weather_analytics.DIM_STATIONS
(
    station_id,
    name,
    city,
    latitude,
    longitude,
    altitude,
    mean_annual_temp_c,
    annual_temp_amplitude_c,
    daily_temp_amplitude_c,
    humidity_base_pct,
    pressure_base_hpa,
    wind_base_ms
)
VALUES
(
    1, 'Владивосток', 'Владивосток',
    43.1155, 131.8855, 10,
    5, 35, 7, 70, 1013, 4
),
(
    2, 'Якутск', 'Якутск',
    62.0355, 129.6755, 100,
    -8, 60, 12, 65, 1013, 2.5
),
(
    3, 'Сочи', 'Сочи',
    43.5855, 39.7231, 20,
    14, 18, 6, 75, 1013, 3
);


-- Заполнение справочника типов погоды
INSERT INTO weather_analytics.DIM_WEATHER_TYPES
(
    weather_type_id,
    weather_type
)
VALUES
    (1, 'clear'),
    (2, 'cloudy'),
    (3, 'rain'),
    (4, 'snow'),
    (5, 'fog'),
    (6, 'storm');
