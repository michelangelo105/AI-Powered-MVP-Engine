import requests
import json
import re
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor

@dataclass
class GrafanaPanelData:
    panel_title: str
    dashboard_uid: str
    metrics: Dict[str, Any]

class GrafanaCollector:
    def __init__(self, grafana_url: str = "http://localhost:3000", api_key: str = "", timeout: int = 10):
        self.grafana_url = grafana_url
        self.headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}"
        }
        self.timeout = timeout
        self.executor = ThreadPoolExecutor(max_workers=5)

    def get_dashboard_uids(self) -> List[str]:
        try:
            response = requests.get(f"{self.grafana_url}/api/search", headers=self.headers, timeout=self.timeout)
            response.raise_for_status()
            dashboards = response.json()
            uids = [d['uid'] for d in dashboards if 'uid' in d]
            print(f"[DEBUG] Fetched Dashboard UIDs: {uids}")
            return uids
        except requests.exceptions.RequestException as e:
            print(f"Error fetching dashboard UIDs: {e}")
            return []


    def _get_dashboard_details(self, uid: str) -> Optional[Dict]:
        try:
            response = requests.get(f"{self.grafana_url}/api/dashboards/uid/{uid}", headers=self.headers, timeout=self.timeout)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Error fetching dashboard {uid}: {e}")
            return None

    def _extract_panel_queries(self, dashboard: Dict) -> List[Tuple[str, Dict]]:
        panels = dashboard.get('dashboard', {}).get('panels', [])
        queries = []

        for panel in panels:
            panel_title = panel.get('title', 'Untitled Panel')
            targets = panel.get('targets', [])
            datasource = panel.get('datasource')

            if isinstance(datasource, dict):
                datasource_uid = datasource.get('uid')
            else:
                datasource_uid = datasource

            for target in targets:
                if 'expr' in target or 'query' in target:
                    query_payload = {
                        "datasource": {"uid": datasource_uid},
                        "expr": target.get('expr', target.get('query')),
                        "refId": target.get('refId', 'A'),
                        "format": target.get('format', 'time_series'),
                        "intervalMs": 15000,
                        "maxDataPoints": 20
                    }
                    print(f"[DEBUG] Panel '{panel_title}' Query: {query_payload}")
                    queries.append((panel_title, query_payload))

        return queries


    def _query_datasource(self, queries: List[Dict]) -> Optional[Dict]:
        if not queries:
            return None

        try:
            payload = {
                "queries": queries,
                "from": "now-5m",
                "to": "now"
            }
            print(f"[DEBUG] Sending Query Payload: {json.dumps(payload, indent=2)}")
            response = requests.post(f"{self.grafana_url}/api/ds/query", headers=self.headers, data=json.dumps(payload), timeout=self.timeout)
            response.raise_for_status()
            raw_result = response.json()
            print(f"[DEBUG] Raw Datasource Response: {json.dumps(raw_result, indent=2)}")
            return raw_result
        except requests.exceptions.RequestException as e:
            print(f"Error querying datasource: {e}")
            return None

    def _parse_query_results(self, results: Dict) -> Dict[str, Any]:
        output = {}

        for query_id, result in results.get("results", {}).items():
            if "error" in result:
                print(f"Query {query_id} error: {result['error']}")
                continue

            for frame in result.get("frames", []):
                schema = frame.get("schema", {})
                fields = schema.get("fields", [])
                data = frame.get("data", {}).get("values", [])

                print(f"[DEBUG] Frame Schema: {schema}")
                print(f"[DEBUG] Frame Data: {data}")

                if len(fields) >= 2 and len(data) >= 2:
                    metric_name = fields[1].get("name", f"metric_{query_id}")
                    labels = self._extract_labels(fields[1].get("config", {}).get("displayNameFromDS", ""))

                    metric_data = []
                    for i in range(len(data[0])):
                        metric_data.append({
                            "timestamp": data[0][i],
                            "value": data[1][i],
                            "labels": labels
                        })

                    output[metric_name] = metric_data
                    print(f"[DEBUG] Parsed Metric '{metric_name}': {metric_data}")

        return output


    def _extract_labels(self, display_name: str) -> Dict[str, str]:
        match = re.search(r'\{(.*)\}', display_name)
        if not match:
            return {}

        labels = {}
        for item in match.group(1).split(','):
            if '=' in item:
                key, val = item.split('=', 1)
                labels[key.strip()] = val.strip().strip('"')

        return labels

    def collect_dashboard_data(self) -> Dict[str, Any]:
        uids = self.get_dashboard_uids()
        final_metrics = {}

        futures = {
            self.executor.submit(self._collect_single_dashboard, uid): uid
            for uid in uids
        }

        for future in futures:
            uid = futures[future]
            try:
                panel_data = future.result()
                if panel_data:
                    print(f"[DEBUG] Dashboard '{uid}' Panel Data: {panel_data}")
                    for panel_title, panel_metrics in panel_data.metrics.items():
                        for metric_name, metric_points in panel_metrics.items():
                            if metric_name not in final_metrics:
                                final_metrics[metric_name] = {
                                    "name": metric_name,
                                    "values": []
                                }
                            for point in metric_points:
                                labels = point.get("labels", {})
                                labels["__name__"] = metric_name
                                final_metrics[metric_name]["values"].append({
                                    "timestamp": point["timestamp"],
                                    "value": point["value"],
                                    "labels": labels
                                })
            except Exception as e:
                print(f"Error processing dashboard {uid}: {e}")

        print(f"[DEBUG] Final Collected Metrics: {json.dumps(final_metrics, indent=2)}")
        return final_metrics


    def _collect_single_dashboard(self, uid: str) -> Optional[GrafanaPanelData]:
        dashboard = self._get_dashboard_details(uid)
        if not dashboard:
            return None

        panel_queries = self._extract_panel_queries(dashboard)
        if not panel_queries:
            return None

        panels = {}
        for panel_title, query in panel_queries:
            if panel_title not in panels:
                panels[panel_title] = []
            panels[panel_title].append(query)

        panel_results = {}
        for panel_title, queries in panels.items():
            result = self._query_datasource(queries)
            if result:
                panel_results[panel_title] = self._parse_query_results(result)

        return GrafanaPanelData(
            panel_title=dashboard.get('dashboard', {}).get('title', 'Untitled Dashboard'),
            dashboard_uid=uid,
            metrics=panel_results
        )
