import os
import time
import requests
import logging
import sys
import signal
from datetime import datetime, timezone
from prometheus_client import start_http_server, Metric, REGISTRY
from requests.auth import HTTPBasicAuth

# --------------------------------------------------------------------------
# 로깅 설정 (INFO 레벨로 변경하여 불필요한 로그 제거)
# --------------------------------------------------------------------------
logging.basicConfig(
    stream=sys.stdout,
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 환경 변수
ZYTE_DASHBOARD_API_KEY = os.getenv('ZYTE_DASHBOARD_API_KEY', '')
ZYTE_ORG_ID = os.getenv('ZYTE_ORG_ID', '')
ZYTE_STATS_URL = "https://zyte-api-stats.zyte.com/api/stats"
PORT = 9188

# --------------------------------------------------------------------------
# 종료 신호 처리 (Docker Stop 등)
# --------------------------------------------------------------------------
def graceful_shutdown(signum, frame):
    logger.info("Stopping Zyte Exporter...")
    sys.exit(0)

signal.signal(signal.SIGINT, graceful_shutdown)
signal.signal(signal.SIGTERM, graceful_shutdown)

class ZyteUsageCollector:
    def collect(self):
        # 오늘 00:00 UTC ~ 현재까지 범위 설정
        now = datetime.now(timezone.utc)
        start_time = now.replace(hour=0, minute=0, second=0, microsecond=0)
        
        params = {
            "start_time": start_time.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "end_time": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "organization_id": ZYTE_ORG_ID
        }
        
        try:
            response = requests.get(
                ZYTE_STATS_URL,
                auth=HTTPBasicAuth(ZYTE_DASHBOARD_API_KEY, ""),
                params=params,
                timeout=20
            )
            
            if response.status_code != 200:
                logger.error(f"Zyte API Error: {response.status_code} - {response.text}")
                response.raise_for_status()

            data = response.json()
            yield from self._parse_metrics(data)

        except Exception as e:
            logger.error(f"Error collecting metrics: {e}")

    def _parse_metrics(self, data):
        results = data.get('results', [])
        
        total_requests = 0
        total_cost = 0.0
        status_code_map = {}

        for item in results:
            total_requests += item.get('request_count', 0)
            
            # 비용 파싱
            try:
                total_cost += float(item.get('cost_microusd_total', 0))
            except (ValueError, TypeError):
                pass

            # 상태 코드 파싱
            for status_obj in item.get('status_codes', []):
                code = status_obj.get('code')
                code_str = str(code) if code is not None else "unknown"
                count = status_obj.get('count', 0)
                status_code_map[code_str] = status_code_map.get(code_str, 0) + count

        # 1. 전체 요청 수
        req_metric = Metric('zyte_requests_total', 'Total requests today (UTC)', 'counter')
        req_metric.add_sample('zyte_requests_total', value=total_requests, labels={})
        yield req_metric

        # 2. 전체 비용 (Micro USD)
        cost_metric = Metric('zyte_cost_microusd_total', 'Total cost in micro USD today', 'counter')
        cost_metric.add_sample('zyte_cost_microusd_total', value=total_cost, labels={})
        yield cost_metric

        # 3. 상태 코드별 요청 수
        status_metric = Metric('zyte_requests_status_total', 'Requests by status code', 'counter')
        for code, count in status_code_map.items():
            status_metric.add_sample('zyte_requests_status_total', value=count, labels={'code': code})
        yield status_metric

if __name__ == '__main__':
    if not ZYTE_DASHBOARD_API_KEY or not ZYTE_ORG_ID:
        logger.error("Environment variables ZYTE_DASHBOARD_API_KEY and ZYTE_ORG_ID must be set.")
        sys.exit(1)

    REGISTRY.register(ZyteUsageCollector())
    
    logger.info(f"Starting Zyte Stats Exporter on port {PORT}...")
    start_http_server(PORT)
    
    while True:
        time.sleep(1)