from opensearchpy import OpenSearch, RequestsHttpConnection
from requests_aws4auth import AWS4Auth
import boto3

REGION = "ap-south-1"
SERVICE = "es"
OPENSEARCH_HOST = "search-valuewise-3npgf3pxwkubvjofvji7vw6kzq.ap-south-1.es.amazonaws.com"

credentials = boto3.Session().get_credentials()

auth = AWS4Auth(
    credentials.access_key,
    credentials.secret_key,
    REGION,
    SERVICE,
    session_token=credentials.token
)

client = OpenSearch(
    hosts=[{"host": OPENSEARCH_HOST, "port": 443}],
    http_auth=auth,
    use_ssl=True,
    verify_certs=True,
    connection_class=RequestsHttpConnection,
)

if __name__ == "__main__":
    print("Testing OpenSearch connectivity...")
    print(client.cluster.health())
