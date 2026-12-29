from generator.database.client import get_clickhouse_client
from generator.database.loader import get_next_timestamp

client = get_clickhouse_client()

try:
    timestamp = get_next_timestamp(client)
    print("Следующая временная отметка:", timestamp)
finally:
    client.close()