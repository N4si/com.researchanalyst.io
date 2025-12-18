import os
import psycopg2
from psycopg2.extras import RealDictCursor
from opensearchpy import OpenSearch, RequestsHttpConnection, helpers
from requests_aws4auth import AWS4Auth
import boto3

# ---------- CONFIG ----------
REGION = "ap-south-1"
SERVICE = "es"
OPENSEARCH_HOST = "search-valuewise-3npgf3pxwkubvjofvji7vw6kzq.ap-south-1.es.amazonaws.com"
INDEX_NAME = "companies"

DB_CONFIG = {
    "host": os.environ.get("DB_HOST"),
    "port": os.environ.get("DB_PORT"),
    "dbname": os.environ.get("DB_NAME"),
    "user": os.environ.get("DB_USER"),
    "password": os.environ.get("DB_PASSWORD"),
}
# ----------------------------

# AWS auth
credentials = boto3.Session().get_credentials()
auth = AWS4Auth(
    credentials.access_key,
    credentials.secret_key,
    REGION,
    SERVICE,
    session_token=credentials.token,
)

client = OpenSearch(
    hosts=[{"host": OPENSEARCH_HOST, "port": 443}],
    http_auth=auth,
    use_ssl=True,
    verify_certs=True,
    connection_class=RequestsHttpConnection,
)

def fetch_companies():
    conn = psycopg2.connect(**DB_CONFIG)
    cursor = conn.cursor(cursor_factory=RealDictCursor)

    cursor.execute("""
        SELECT
            id,
            isin,
            ticker,
            exchange,
            sector_name,
            display_name
        FROM companies
    """)

    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return rows


def generate_actions(companies):
    for company in companies:
        yield {
            "_index": INDEX_NAME,
            "_id": company["id"],
            "_source": {
                "id": company["id"],
                "isin": company["isin"],
                "ticker": company["ticker"],
                "exchange": company["exchange"],
                "sector_name": company["sector_name"],
                "display_name": company["display_name"],
            },
        }


if __name__ == "__main__":
    print("Fetching companies from PostgreSQL...")
    companies = fetch_companies()
    print(f"Fetched {len(companies)} companies")

    print("Bulk indexing to OpenSearch...")
    success, failed = helpers.bulk(
        client,
        generate_actions(companies),
        stats_only=True,
        request_timeout=120,
    )

    print(f"Indexed: {success}, Failed: {failed}")
