from opensearchpy import OpenSearch, RequestsHttpConnection
from requests_aws4auth import AWS4Auth
import boto3

REGION = "ap-south-1"
SERVICE = "es"
HOST = "search-valuewise-3npgf3pxwkubvjofvji7vw6kzq.ap-south-1.es.amazonaws.com"
INDEX_NAME = "companies"

credentials = boto3.Session().get_credentials()

auth = AWS4Auth(
    credentials.access_key,
    credentials.secret_key,
    REGION,
    SERVICE,
    session_token=credentials.token,
)

client = OpenSearch(
    hosts=[{"host": HOST, "port": 443}],
    http_auth=auth,
    use_ssl=True,
    verify_certs=True,
    connection_class=RequestsHttpConnection,
)

mapping = {
    "settings": {
        "analysis": {
            "analyzer": {
                "autocomplete": {
                    "tokenizer": "autocomplete",
                    "filter": ["lowercase"]
                }
            },
            "tokenizer": {
                "autocomplete": {
                    "type": "edge_ngram",
                    "min_gram": 2,
                    "max_gram": 20,
                    "token_chars": ["letter", "digit"]
                }
            }
        }
    },
    "mappings": {
        "properties": {
            "id": {"type": "integer"},
            "isin": {"type": "keyword"},
            "ticker": {"type": "keyword"},
            "exchange": {"type": "keyword"},
            "sector_name": {"type": "keyword"},
            "display_name": {
                "type": "text",
                "analyzer": "autocomplete",
                "search_analyzer": "standard"
            }
        }
    }
}

if __name__ == "__main__":
    if client.indices.exists(index=INDEX_NAME):
        print("Index already exists:", INDEX_NAME)
    else:
        client.indices.create(index=INDEX_NAME, body=mapping)
        print("Index created:", INDEX_NAME)
