from pathlib import Path
p=Path('deploy/queries-red.txt')
s=p.read_text()
queries={
'server_rps':'sum(rate(http_requests_total{route="${route}"}[${window}]))',
'server_error_rate':'(sum(rate(http_requests_total{route="${route}",code=~"5.."}[${window}])) or vector(0)) / sum(rate(http_requests_total{route="${route}"}[${window}]))',
'server_p99_ms':'1000 * histogram_quantile(0.99, sum by (le) (rate(http_request_duration_seconds_bucket{route="${route}"}[${window}])))',
'server_slo_good':'sum(rate(http_request_duration_seconds_bucket{route="${route}",code="200",le="${slo}"}[${window}])) / sum(rate(http_requests_total{route="${route}"}[${window}]))'}
for k,v in queries.items():
 import re
 s=re.sub(r'^'+k+r'\s+TODO',k+'   '+v,s,flags=re.M)
p.write_text(s)
