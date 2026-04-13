# -*- coding: utf-8 -*-
"""监控体系内容 — Prometheus / Exporters / Zabbix / HelmChart"""

CONTENT = {

    "prometheus": """
# Prometheus 入门与部署

## 概述

Prometheus 是 CNCF 旗下的开源监控系统，以多维时间序列数据模型为核心，支持灵活的 PromQL 查询语言，广泛用于 Kubernetes 环境的指标采集与告警。

**核心特性：**

- 多维数据模型（metric + label）
- PromQL 强大查询能力
- 不依赖分布式存储，单节点即可支撑大规模指标
- 支持服务发现（Kubernetes、Consul、DNS 等）
- 社区生态丰富，Exporter 覆盖几乎所有主流组件

## 架构

<pre><code>┌─────────────┐     scrape      ┌──────────────┐
│  Exporter   │◄────────────────│   Prometheus │
│  (node_exp) │                 │   Server     │
└─────────────┘                 └──────┬───────┘
                                       │
                         ┌─────────────▼───────────┐
                         │      TSDB               │
                         │  (时序数据库/本地存储)    │
                         └─────────────┬───────────┘
                                       │ query
                         ┌─────────────▼───────────┐
                         │      Grafana           │
                         │  (可视化展示)           │
                         └────────────────────────┘
</code></pre>

**组件说明：**

- **Prometheus Server** — 核心组件，负责抓取、存储、查询指标
- **Exporters** — 被监控端的 HTTP 端点，暴露指标
- **Alertmanager** — 告警触发后的路由、去重、抑制、通知
- **Pushgateway** — 支持短生命周期任务的指标推送

## 快速部署（Docker Compose）

<pre><code class="lang-yaml">version: '3.8'
services:
  prometheus:
    image: prom/prometheus:v2.47.0
    container_name: prometheus
    restart: unless-stopped
    volumes:
      - ./prometheus.yml:/etc/prometheus/prometheus.yml
      - ./prometheus_data:/prometheus
    command:
      - '--config.file=/etc/prometheus/prometheus.yml'
      - '--storage.tsdb.path=/prometheus'
      - '--web.console.libraries=/usr/share/prometheus/console_libraries'
      - '--web.console.templates=/usr/share/prometheus/consoles'
      - '--web.enable-lifecycle'
    ports:
      - "9090:9090"

  alertmanager:
    image: prom/alertmanager:v0.26.0
    container_name: alertmanager
    restart: unless-stopped
    volumes:
      - ./alertmanager.yml:/etc/alertmanager/alertmanager.yml
    ports:
      - "9093:9093"
    command:
      - '--config.file=/etc/alertmanager/alertmanager.yml'
      - '--storage.path=/alertmanager'
</code></pre>

## 配置文件解析

<pre><code class="lang-yaml"># prometheus.yml
global:
  scrape_interval: 15s       # 全局抓取间隔（默认 1m）
  evaluation_interval: 15s   # 规则评估间隔
  external_labels:
    cluster: 'prod'
    env: 'production'

alerting:
  alertmanagers:
    - static_configs:
        - targets:
            - 'alertmanager:9093'

rule_files:
  - "rules/*.yml"

scrape_configs:
  # Prometheus 自身监控
  - job_name: 'prometheus'
    static_configs:
      - targets: ['localhost:9090']

  # Kubernetes Node Exporter
  - job_name: 'kubernetes-nodes'
    kubernetes_sd_configs:
      - role: node
    relabel_configs:
      - source_labels: [__address__]
        regex: '(.*):10250'
        replacement: '${1}:9100'
        target_label: __address__

  # Kubernetes Pods（自动发现）
  - job_name: 'kubernetes-pods'
    kubernetes_sd_configs:
      - role: pod
    relabel_configs:
      - source_labels: [__meta_kubernetes_pod_annotation_prometheus_io_scrape]
        action: keep
        regex: true
</code></pre>

## 服务发现配置

### Kubernetes SD

<pre><code class="lang-yaml"># 自动发现集群内所有 Pod
- job_name: 'kubernetes-pods'
  kubernetes_sd_configs:
    - role: pod
      api_server: "https://kubernetes.default.svc:443"
      tls_config:
        ca_file: /var/run/secrets/kubernetes.io/serviceaccount/ca.crt
      bearer_token_file: /var/run/secrets/kubernetes.io/serviceaccount/token
  relabel_configs:
    # 只保留带有 prometheus.io/scrape=true 注解的 Pod
    - source_labels: [__meta_kubernetes_pod_annotation_prometheus_io_scrape]
      action: keep
      regex: true
    # 从注解中覆盖抓取路径
    - source_labels: [__meta_kubernetes_pod_annotation_prometheus_io_path]
      action: replace
      target_label: __metrics_path__
      regex: (.+)
    # 从注解中提取端口
    - source_labels: [__address__, __meta_kubernetes_pod_annotation_prometheus_io_port]
      action: replace
      regex: '([^:]+):(\\d+)'
      replacement: '${1}:${2}'
      target_label: __address__
</code></pre>

### Consul SD

<pre><code class="lang-yaml">- job_name: 'consul-services'
  consul_sd_configs:
    - server: 'consul.service.consul:8500'
      datacenter: dc1
  relabel_configs:
    - source_labels: [__meta_consul_service]
      target_label: service
    - source_labels: [__meta_consul_tags]
      regex: ',production,'
      action: keep
</code></pre>

## 常用 PromQL 示例

<pre><code class="lang-promql"># CPU 使用率（每核平均）
100 - (avg by (instance) (rate(node_cpu_seconds_total{mode="idle"}[5m])) * 100)

# 内存使用率
100 * (1 - (node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes))

# 请求率（按服务聚合）
sum by (service) (rate(http_requests_total[5m]))

# P99 延迟
histogram_quantile(0.99, rate(http_request_duration_seconds_bucket[5m]))

# 5xx 错误率
sum(rate(http_requests_total{status=~"5.."}[5m])) / sum(rate(http_requests_total[5m])) * 100

# 活跃连接数
sum by (instance) (node_network_receive_bytes_total{device!="lo"})
</code></pre>

## 告警规则示例

<pre><code class="lang-yaml"># rules/node.yml
groups:
  - name: node-alerts
    interval: 30s
    rules:
      - alert: HighCPU
        expr: 100 - (avg by (instance) (rate(node_cpu_seconds_total{mode="idle"}[5m])) * 100) > 80
        for: 5m
        labels:
          severity: warning
          team: ops
        annotations:
          summary: "实例 {{ $labels.instance }} CPU 使用率超过 80%"
          description: "当前 CPU 使用率：{{ $value | printf \\"%.2f\\" }}%"

      - alert: MemoryHigh
        expr: 100 * (1 - (node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes)) > 85
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "内存压力告警 {{ $labels.instance }}"

      - alert: DiskSpaceLow
        expr: node_filesystem_avail_bytes{mountpoint="/"} / node_filesystem_size_bytes < 0.1
        for: 10m
        labels:
          severity: warning
</code></pre>

## 数据保留策略

<pre><code class="lang-bash"># 启动参数设置保留时间
prometheus \
  --storage.tsdb.retention.time=15d \
  --storage.tsdb.retention.size=10GB \
  --storage.tsdb.wal-compression
</code></pre>

## 升级与维护

<pre><code class="lang-bash"># 热重载配置（无需重启）
curl -X POST http://localhost:9090/-/reload

# 查看_targets 健康状态
curl -s http://localhost:9090/api/v1/targets | jq '.data.activeTargets'

# 检查规则语法
promtool check rules rules/*.yml

# 快照备份
curl -X POST http://localhost:9090/api/v1/admin/tsdb/snapshot
</code></pre>

## 性能调优

| 参数 | 默认值 | 建议值 | 说明 |
|------|--------|--------|------|
| `scrape_interval` | 1m | 15s~30s | 抓取间隔，越短存储越大 |
| `evaluation_interval` | 1m | 15s~30s | 规则评估间隔 |
| `query_timeout` | 2m | 10m | 查询超时时间 |
| `max_samples` | 5000万 | 按需调整 | 单次查询最大样本数 |

## 常见问题

**Q: Prometheus OOM？**
A: 减少 `scrape_interval`，或启用 `query_timeout` 限制长时间查询。检查是否有大量高 cardinality 标签（如 user_id、request_id）。

**Q: Target 显示 DOWN？**
A: 检查网络连通性、防火墙、目标服务是否正常运行，确认 `/metrics` 端点可访问。

**Q: 查询缓慢？**
A: 使用 `rate()` 替代 `increase()`，避免大时间范围的 `sum()` 无标签聚合。
""",

    "exporters": """
# 多类型 Exporter 接入

## 概述

Exporter 是 Prometheus 生态中的指标暴露器，通过 HTTP 的 `/metrics` 端点以文本格式提供指标。每一个被监控的组件通常都有对应的 Exporter。

**接入流程（通用）：**

1. 部署 Exporter（独立进程或 Sidecar）
2. 在 Prometheus `scrape_configs` 中添加抓取目标
3. 验证 `/metrics` 端点输出
4. 在 Grafana 导入对应 Dashboard

## Node Exporter（系统指标）

最常用的系统级指标采集器，监控 CPU、内存、磁盘、网络等。

<pre><code class="lang-bash"># Docker 部署
docker run -d \\
  --name node-exporter \\
  --restart unless-stopped \\
  -p 9100:9100 \\
  prom/node-exporter:v1.6.1

# Kubernetes DaemonSet 部署
kubectl apply -f https://raw.githubusercontent.com/prometheus/node_exporter/master/examples/kubernetes/node-exporter-daemonset.yaml
</code></pre>

**关键指标：**

| 指标名 | 说明 |
|--------|------|
| `node_cpu_seconds_total` | CPU 时间累计 |
| `node_memory_MemTotal_bytes` | 内存总量 |
| `node_memory_MemAvailable_bytes` | 可用内存 |
| `node_filesystem_size_bytes` | 文件系统总大小 |
| `node_filesystem_avail_bytes` | 文件系统可用空间 |
| `node_network_receive_bytes_total` | 接收字节数 |
| `node_network_transmit_bytes_total` | 发送字节数 |
| `node_disk_read_bytes_total` | 磁盘读取字节 |
| `node_disk_written_bytes_total` | 磁盘写入字节 |

**Prometheus 抓取配置：**

<pre><code class="lang-yaml">- job_name: 'node-exporter'
  static_configs:
    - targets:
        - 'node-exporter:9100'
  relabel_configs:
    - source_labels: [__address__]
      target_label: instance
</code></pre>

## MySQL Exporter

<pre><code class="lang-bash">docker run -d \\
  --name mysql-exporter \\
  --restart unless-stopped \\
  -p 9104:9104 \\
  -e DATA_SOURCE_NAME="exporter:password@tcp(mysql-master:3306)/" \\
  prom/mysqld-exporter:v0.15.0
</code></pre>

**关键指标：**

| 指标名 | 说明 |
|--------|------|
| `mysql_global_status_threads_connected` | 当前连接数 |
| `mysql_global_status_queries` | 查询总数 |
| `mysql_global_status_slow_query_log` | 慢查询数 |
| `mysql_global_variables_max_connections` | 最大连接数 |
| `mysql_global_status_innodb_buffer_pool_pages_free` | InnoDB 缓冲池空闲页 |
| `mysql_slave_status_seconds_behind_master` | 主从延迟（秒） |

**QGD（Query Analytics）指标：**

<pre><code class="lang-promql"># 连接数使用率
100 * mysql_global_status_threads_connected / mysql_global_variables_max_connections

# QPS
rate(mysql_global_status_queries[5m])

# 主从复制延迟
mysql_slave_status_seconds_behind_master
</code></pre>

## Redis Exporter

<pre><code class="lang-bash">docker run -d \\
  --name redis-exporter \\
  --restart unless-stopped \\
  -p 9121:9121 \\
  -e REDIS_ADDR="redis://redis-master:6379" \\
  -e REDIS_PASSWORD="your-password" \\
  oliver006/redis_exporter:v1.55.0
</code></pre>

**关键指标：**

| 指标名 | 说明 |
|--------|------|
| `redis_connected_clients` | 客户端连接数 |
| `redis_commands_total` | 命令执行总数 |
| `redis_memory_used_bytes` | 内存使用量 |
| `redis_keyspace_hits_total` | Key 命中次数 |
| `redis_keyspace_misses_total` | Key 未命中次数 |
| `redis_replication_offset` | 复制偏移量 |

**内存碎片率：**

<pre><code class="lang-promql">redis_mem_fragmentation_ratio > 1.5
</code></pre>

## PostgreSQL Exporter

<pre><code class="lang-bash">docker run -d \\
  --name postgres-exporter \\
  --restart unless-stopped \\
  -p 9187:9187 \\
  -e DATA_SOURCE_NAME="postgresql://postgres:password@postgres-master:5432/postgres?sslmode=disable" \\
  prom/postgres_exporter:v0.12.1
</code></pre>

**关键指标：**

| 指标名 | 说明 |
|--------|------|
| `pg_stat_database_tup_inserted` | 插入行数 |
| `pg_stat_database_tup_updated` | 更新行数 |
| `pg_stat_database_tup_deleted` | 删除行数 |
| `pg_stat_database_blocks_read` | 磁盘块读取数 |
| `pg_locks_count` | 锁等待数量 |
| `pg_replication_lag` | 复制延迟 |

## Blackbox Exporter（黑盒探测）

用于 HTTP/TCP/ICMP/DNS 探测，适合 SLI/SLO 监控。

<pre><code class="lang-bash">docker run -d \\
  --name blackbox-exporter \\
  --restart unless-stopped \\
  -p 9115:9115 \\
  -v $(pwd)/blackbox.yml:/etc/blackbox/blackbox.yml \\
  prom/blackbox-exporter:v0.24.0 \\
  --config.file=/etc/blackbox/blackbox.yml
</code></pre>

**配置：**

<pre><code class="lang-yaml">modules:
  http_2xx:
    prober: http
    timeout: 5s
    http:
      valid_http_versions: ["HTTP/1.1", "HTTP/2"]
      follow_redirects: true

  tcp_connect:
    prober: tcp
    timeout: 5s

  dns:
    prober: dns
    timeout: 5s
    dns:
      transport_protocol: udp
      query_name: google.com
</code></pre>

**Prometheus 抓取配置：**

<pre><code class="lang-yaml">- job_name: 'blackbox-http'
  metrics_path: /probe
  params:
    module: [http_2xx]
  static_configs:
    - targets:
        - https://example.com
        - https://api.example.com/health
  relabel_configs:
    - source_labels: [__address__]
      target_label: __param_target
    - source_labels: [__param_target]
      target_label: instance
    - target_label: __address__
      replacement: blackbox-exporter:9115

- job_name: 'blackbox-tcp'
  metrics_path: /probe
  params:
    module: [tcp_connect]
  static_configs:
    - targets:
        - mysql-master:3306
        - redis-master:6379
        - postgres-master:5432
  relabel_configs:
    - source_labels: [__address__]
      target_label: __param_target
    - target_label: __address__
      replacement: blackbox-exporter:9115
</code></pre>

**常用告警 PromQL：**

<pre><code class="lang-promql"># HTTP 探测失败率 > 1%
sum(rate(probe_success{job="blackbox-http"}[5m]) == 0) by (instance) > 0.01

# DNS 解析时间 > 1s
probe_duration_seconds{job="blackbox-dns"} > 1
</code></pre>

## Kafka Exporter

<pre><code class="lang-bash">docker run -d \\
  --name kafka-exporter \\
  --restart unless-stopped \\
  -p 9308:9308 \\
  danielqsj/kafka-exporter:v1.6.0 \\
  --kafka.server=kafka-broker-1:9092 \\
  --kafka.server=kafka-broker-2:9092 \\
  --consumer.group.enabled \\
  --topic.disable |
</code></pre>

**关键指标：**

| 指标名 | 说明 |
|--------|------|
| `kafka_broker_messages_in_total` | Broker 接收消息总数 |
| `kafka_consumer_group_offset` | 消费组位移 |
| `kafka_topic_partitions` | 分区数 |
| `kafka_consumer_lag` | 消费 lag（关键） |

**消费延迟告警：**

<pre><code class="lang-promql"># Consumer Lag > 10000
kafka_consumer_lag > 10000

# Producer 请求失败
rate(kafka_producer_request_failures_total[5m]) > 0
</code></pre>

## 统一 Exporter 部署规范

**目录结构：**

<pre><code>/opt/exporters/
├── node-exporter/
│   └── start.sh
├── mysql-exporter/
│   └── start.sh
├── redis-exporter/
│   └── start.sh
└── blackbox-exporter/
    └── start.sh
</code></pre>

**supervisord 统一管理：**

<pre><code class="lang-ini">[program:node-exporter]
command=/opt/exporters/node-exporter/node_exporter
directory=/opt/exporters/node-exporter
autostart=true
autorestart=true
stdout_logfile=/var/log/exporter/node-exporter.log
stderr_logfile=/var/log/exporter/node-exporter.err
user=root

[program:mysql-exporter]
command=/opt/exporters/mysql-exporter/mysqld_exporter
directory=/opt/exporters/mysql-exporter
environment=DATA_SOURCE_NAME="exporter:password@tcp(mysql-master:3306)/"
autostart=true
autorestart=true
stdout_logfile=/var/log/exporter/mysql-exporter.log
stderr_logfile=/var/log/exporter/mysql-exporter.err
user=root
</code></pre>

## Exporter 开发规范

自定义 Exporter 需要遵循 Prometheus 文本格式：

<pre><code># HELP &lt;metric_name&gt; &lt;description&gt;
# TYPE &lt;metric_name&gt; &lt;type&gt; (gauge/counter/histogram/summary/untyped)
&lt;metric_name&gt;{label1="value1",label2="value2"} &lt;value&gt;

# 示例
# HELP http_requests_total Total HTTP requests
# TYPE http_requests_total counter
http_requests_total{method="GET",status="200"} 1024
http_requests_total{method="POST",status="201"} 512
</code></pre>

**Go 语言示例：**

<pre><code class="lang-go">package main

import (
    "net/http"
    "github.com/prometheus/client_golang/prometheus"
    "github.com/prometheus/client_golang/prometheus/promhttp"
)

var (
    httpRequests = prometheus.NewCounterVec(
        prometheus.CounterOpts{
            Name: "http_requests_total",
            Help: "Total HTTP requests",
        },
        []string{"method", "status"},
    )
)

func init() {
    prometheus.MustRegister(httpRequests)
}

func main() {
    http.Handle("/metrics", promhttp.Handler())
    http.ListenAndServe(":8080", nil)
}
</code></pre>

## 最佳实践

- **端口规范：** 9xxx 端口段，避免与业务端口冲突
- **鉴权：** 生产环境 Exporter 添加 Basic Auth 或 TLS
- **Label 规范：** 统一使用 `instance`、`env`、`cluster` 标签
- **抓取间隔：** 高流量服务用 15s，低流量服务用 60s
- **高可用：** 多实例 Exporter 前置负载均衡
""",

    "zabbix": """
# Zabbix 监控集成

## 概述

Zabbix 是企业级分布式监控系统，支持主动/被动抓取、SNMP 监控、自动发现等功能。与 Prometheus 相比，Zabbix 更适合传统 IDC 环境和网络设备监控。

**核心组件：**

- **Zabbix Server** — 核心服务，处理告警、存储数据
- **Zabbix Agent** — 部署在目标主机，采集本地指标
- **Zabbix Proxy** — 分布式部署，减轻 Server 压力
- **Zabbix Web** — 前端界面，配置与展示

## Docker Compose 一键部署

<pre><code class="lang-yaml">version: '3.8'
services:
  zabbix-server:
    image: zabbix/zabbix-server-mysql:alpine-6.4
    container_name: zabbix-server
    restart: unless-stopped
    environment:
      DB_SERVER_HOST: mysql-zabbix
      MYSQL_DATABASE: zabbix
      MYSQL_USER: zabbix
      MYSQL_PASSWORD: zabbix_password
      ZBX_CACHESIZE: 512M
      ZBX HistoryCacheSize: 128M
      ZBX_trendCacheSize: 128M
    depends_on:
      - mysql-zabbix
    ports:
      - "10051:10051"

  mysql-zabbix:
    image: mysql:8.0
    container_name: mysql-zabbix
    restart: unless-stopped
    environment:
      MYSQL_DATABASE: zabbix
      MYSQL_USER: zabbix
      MYSQL_PASSWORD: zabbix_password
    volumes:
      - mysql_data:/var/lib/mysql
    command:
      - --character-set-server=utf8mb4
      - --collation-server=utf8mb4_bin

  zabbix-web:
    image: zabbix/zabbix-web-nginx-mysql:alpine-6.4
    container_name: zabbix-web
    restart: unless-stopped
    environment:
      DB_SERVER_HOST: mysql-zabbix
      MYSQL_DATABASE: zabbix
      MYSQL_USER: zabbix
      MYSQL_PASSWORD: zabbix_password
      ZBX_SERVER_HOST: zabbix-server
      PHP_TZ: Asia/Shanghai
    depends_on:
      - mysql-zabbix
      - zabbix-server
    ports:
      - "8080:8080"

  zabbix-agent:
    image: zabbix/zabbix-agent:alpine-6.4
    container_name: zabbix-agent
    restart: unless-stopped
    environment:
      ZBX_HOSTNAME: "docker-host"
      ZBX_SERVER_HOST: zabbix-server
    volumes:
      - /proc:/host/proc:ro
      - /sys:/host/sys:ro
      - /etc/zabbix/zabbix_agentd.d:/etc/zabbix/zabbix_agentd.d:ro

volumes:
  mysql_data:
</code></pre>

## Zabbix Agent 部署（Linux）

<pre><code class="lang-bash"># RHEL/CentOS
rpm -ivh https://repo.zabbix.com/zabbix/6.4/rhel/8/x86_64/zabbix-agent-6.4.0-release1.el8.x86_64.rpm
yum install -y zabbix-agent

# 编辑配置
sed -i 's/Server=127.0.0.1/Server=zabbix-server/' /etc/zabbix/zabbix_agentd.conf
sed -i 's/ServerActive=127.0.0.1/ServerActive=zabbix-server/' /etc/zabbix/zabbix_agentd.conf
sed -i 's/Hostname=Zabbix server/Hostname=$(hostname)/' /etc/zabbix/zabbix_agentd.conf

systemctl enable zabbix-agent --now
</code></pre>

## Zabbix Agent 部署（Windows）

<pre><code class="lang-powershell"># 下载 Agent
Invoke-WebRequest -Uri "https://cdn.zabbix.com/zabbix/binaries/stable/6.4.0/zabbix_agent2-6.4.0-windows-amd64.zip" -OutFile zabbix_agent2.zip
Expand-Archive zabbix_agent2.zip -DestinationPath "C:\\Program Files\\Zabbix Agent"

# 安装服务
cd "C:\\Program Files\\Zabbix Agent"
.& .\\bin\\zabbix_agent2.exe --config zabbix_agent2.conf --install

# 启动服务
.& .\\bin\\zabbix_agent2.exe --config zabbix_agent2.conf --start
</code></pre>

## 主动式 vs 被动式监控

| 模式 | 说明 | 适用场景 |
|------|------|----------|
| **被动式（Passive）** | Server 主动向 Agent 发起请求拉取数据 | 小规模、配置简单 |
| **主动式（Active）** | Agent 主动从 Server 获取监控项列表并上报 | 大规模、高并发 |
| **SNMP** | 通过 SNMP 协议监控网络设备 | 路由器、交换机、打印机 |

## 自定义监控项（UserParameter）

<pre><code class="lang-bash"># /etc/zabbix/zabbix_agentd.d/userparameter_mysql.conf
UserParameter=mysql.ping[*],mysqladmin -h"$1" -P"$2" ping | grep -c alive
UserParameter=mysql.threads[*],mysqladmin -h"$1" -P"$2" status | grep "Threads:" | awk '{print $4}'
UserParameter=mysql.questions[*],mysqladmin -h"$1" -P"$2" status | grep "Questions" | awk '{print $4}'
UserParameter=mysql.qps[*],mysqladmin -h"$1" -P"$2" extended-status | grep "Questions" | awk '{print $4}'
</code></pre>

**灵活参数（Flexible Parameter）：**

<pre><code>UserParameter=memory.free[*],awk '/^Mem:/{print $$3}'
UserParameter=disk.status[*],python3 /opt/scripts/disk_check.py $1 $2
</code></pre>

## Zabbix 监控项类型

| 类型 | 说明 | 示例 |
|------|------|------|
| `Zabbix agent` | 被动式，Server 拉取 | `vfs.fs.size[/,free]` |
| `Zabbix agent (active)` | 主动式，Agent 推送 | 自定义 Key |
| `SNMP agent` | SNMP v1/v2/v3 | `snmp.get[ifHCInOctets.1]` |
| `Simple check` | 无 Agent，如 `ping`、`http` | `icmpping[,4]` |
| `External check` | 外部脚本执行 | `external[/opt/check.sh]` |
| `HTTP agent` | HTTP API 监控 | JSON/REST API |

## 告警脚本配置

<pre><code class="lang-bash"># /usr/lib/zabbix/alertscripts/send_dingtalk.py
#!/usr/bin/env python3
import sys
import requests
import json

def send_message(token, content):
    url = "https://oapi.dingtalk.com/robot/send"
    payload = {
        "msgtype": "text",
        "text": {"content": f"[Zabbix Alert] {content}"},
        "at": {"isAtAll": False}
    }
    headers = {"Content-Type": "application/json"}
    params = {"access_token": token}
    requests.post(url, json=payload, headers=headers, params=params)

if __name__ == "__main__":
    token = sys.argv[1]
    content = sys.argv[3]  # {ALERT.MESSAGE}
    send_message(token, content)
</code></pre>

**媒体类型配置（Web 界面）：**

1. 管理 → 媒介类型 → 创建媒体类型
2. 类型：脚本
3. 脚本名称：`send_dingtalk.py`
4. 脚本参数：`{ALERT.SENDTO}`, `{ALERT.SUBJECT}`, `{ALERT.MESSAGE}`

## 自动发现（LLD）规则

<pre><code class="lang-json">{
  "data": [
    {"{#FSNAME}": "/", "{#FSTYPE}": "ext4"},
    {"{#FSNAME}": "/data", "{#FSTYPE}": "xfs"},
    {"{#FSNAME}": "/home", "{#FSTYPE}": "ext4"}
  ]
}
</code></pre>

**LLD 规则配置（userparameter_linux.conf）：**

<pre><code>UserParameter=vfs.fs.discovery[*],df -hT | awk 'NR>1 {print "{\\"{#FSNAME}\\":\\""$7"\\",\\"{#FSTYPE}\\":\\""$2"\\"}"}' | paste -sd "," | sed 's/^/[/' | sed 's/$/]/'
UserParameter=vfs.fs.size[*],df -k | grep "$1" | awk '{print $3}' | tail -1
</code></pre>

## Prometheus 集成 Zabbix

通过 `zabbix-sender` 将 Prometheus 告警转发至 Zabbix：

<pre><code class="lang-bash"># 安装 zabbix-sender
yum install -y zabbix-sender

# Prometheus Alertmanager 配置
global:
  resolve_timeout: 5m

route:
  group_by: ['alertname']
  group_wait: 10s
  receiver: 'zabbix'

receivers:
  - name: 'zabbix'
    webhook_configs:
      - url: 'http://zabbix-server:10051/traper'
        send_resolved: true
</code></pre>

**zabbix-sender 推送指标：**

<pre><code class="lang-bash"># 推送自定义指标
zabbix_sender -z zabbix-server -s "docker-host" -k mysql.threads -o 42

# 从文件批量推送
zabbix_sender -z zabbix-server -i metrics.txt
</code></pre>

## 性能优化

| 参数 | 默认值 | 优化建议 |
|------|--------|----------|
| `StartPollers` | 5 | CPU 核心数 * 2 |
| `StartPollersUnreachable` | 1 | 5~10 |
| `StartPingers` | 1 | 5~10（ICMP） |
| `StartDiscoverers` | 1 | 5（LLD） |
| `CacheSize` | 8M | 512M~1G |
| `TrendCacheSize` | 4M | 128M |

**数据库优化：**

<pre><code class="lang-sql">-- 历史数据 housekeeper（保留 7 天）
UPDATE config SET histsync='7d', graphsync='7d';
DELETE FROM history WHERE clock < UNIX_TIMESTAMP(NOW() - INTERVAL 7 DAY);
OPTIMIZE TABLE history;

-- 分区表（MySQL）
ALTER TABLE history PARTITION BY RANGE (clock) (
    PARTITION p2024_01 VALUES LESS THAN (UNIX_TIMESTAMP('2024-02-01')),
    PARTITION p2024_02 VALUES LESS THAN (UNIX_TIMESTAMP('2024-03-01')),
    ...
);
</code></pre>

## 常见问题

**Q: Agent 无法连接 Server？**
A: 检查防火墙（10050/10051 端口）、Agent 日志 `tail -f /var/log/zabbix/zabbix_agentd.log`，确认 `Server` 配置正确。

**Q: 监控项显示 NOT SUPPORTED？**
A: 手动执行 Key 验证：`zabb_agentd -t "key[params]"` 排查返回内容。

**Q: 如何监控 Docker 容器？**
A: 使用 `zabbix-agent2` 内置的 Docker 插件，或通过 `zabbix-module-docker` 模板自动发现容器。
""",

    "helmchart": """
# HelmChart 一键部署

## 概述

Helm 是 Kubernetes 的包管理工具，Chart 是 Helm 的打包格式。通过 HelmChart，可以一键部署完整的监控体系（Prometheus + Grafana + Alertmanager + Exporters）。

## 环境准备

<pre><code class="lang-bash"># 安装 Helm 3
curl -fsSL https://raw.githubusercontent.com/helm/helm/main/scripts/get-helm-3 | bash

# 验证安装
helm version

# 添加常用仓库
helm repo add bitnami https://charts.bitnami.com/bitnami
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo add grafana https://grafana.github.io/helm-charts
helm repo update
</code></pre>

## kube-prometheus-stack（推荐）

kube-prometheus-stack 是生产级监控方案，一键部署 Prometheus + Grafana + Alertmanager + Exporter。

<pre><code class="lang-bash"># 添加仓库
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo update

# 安装
helm install prometheus prometheus-community/kube-prometheus-stack \\
  --namespace monitoring \\
  --create-namespace \\
  --set prometheus.prometheusSpec.retention=15d \\
  --set prometheus.prometheusSpec.replicas=2 \\
  --set prometheus.prometheusSpec.storageSpec.volumeClaimTemplate.spec.resources.requests.storage=50Gi \\
  --set alertmanager.alertmanagerSpec.replicas=2 \\
  --set grafana.adminPassword="YourStrongPassword" \\
  --set grafana.persistence.enabled=true \\
  --set grafana.persistence.size=10Gi

# 验证
kubectl get pods -n monitoring
</code></pre>

## values.yaml 核心配置

<pre><code class="lang-yaml"># 自定义 values-prometheus.yaml

prometheus:
  prometheusSpec:
    # 数据保留时间
    retention: 30d
    retentionSize: "20Gi"

    # 高可用：2 副本
    replicas: 2

    # 资源限制
    resources:
      requests:
        cpu: 500m
        memory: 2Gi
      limits:
        cpu: 2
        memory: 4Gi

    # 持久化存储
    storageSpec:
      volumeClaimTemplate:
        spec:
          storageClassName: gp3
          resources:
            requests:
              storage: 100Gi

    # 告警规则启用
    ruleSelector: true
    ruleSelectorMixins: true

    # 抓取配置
    serviceMonitorSelector: {}
    serviceMonitorNamespaceSelector: {}

  # 额外 scrape 配置
  extraScrapeConfigs: |
    - job_name: 'blackbox-http'
      metrics_path: /probe
      params:
        module: [http_2xx]
      static_configs:
        - targets:
            - https://example.com
      relabel_configs:
        - source_labels: [__address__]
          target_label: __param_target
        - target_label: __address__
          replacement: blackbox-exporter:9115

alertmanager:
  alertmanagerSpec:
    replicas: 2
    # 持久化
    storage:
      volumeClaimTemplate:
        spec:
          storageClassName: gp3
          resources:
            requests:
              storage: 5Gi

  # 通知配置
  config:
    global:
      resolve_timeout: 5m
    route:
      group_by: ['job', 'severity']
      group_wait: 10s
      group_interval: 10s
      receiver: 'dingtalk'
      routes:
        - match:
            severity: critical
          receiver: 'dingtalk'
          continue: true

    receivers:
      - name: 'dingtalk'
        webhook_configs:
          - url: 'http://dingtalk-hook:5000/dingtalk'
            send_resolved: true

grafana:
  adminPassword: "ChangeMe123!"

  # 持久化
  persistence:
    enabled: true
    size: 10Gi
    storageClassName: gp3

  # 额外数据源
  datasources:
    datasources.yaml:
      apiVersion: 1
      datasources:
        - name: Prometheus
          type: prometheus
          access: proxy
          url: http://prometheus-operated:9090
          isDefault: true

  # 预设 Dashboard
  dashboards:
    default:
      kubernetes-cluster:
        gnetId: 7249
        revision: 2
      kubernetes-pods:
        gnetId: 6336
        revision: 5

  # 通过 sidecar 自动导入 Dashboard ConfigMap
  sidecar:
    dashboards:
      enabled: true
      label: grafana_dashboard
      searchNamespace: ALL

# Prometheus Operator CRD 配置
prometheusOperator:
  admissionWebhooks:
    enabled: true
    certManager:
      enabled: false

  # TLS 证书生成
  admissionWebhooks.patch:
    enabled: true
</code></pre>

## ServiceMonitor（自动服务发现）

在 Prometheus Operator 架构中，通过 ServiceMonitor 自动发现监控目标：

<pre><code class="lang-yaml"># myapp-servicemonitor.yaml
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
  name: myapp-monitor
  namespace: monitoring
  labels:
    release: prometheus  # 必须匹配 prometheus-operator 的 rule selector
spec:
  jobLabel: myapp
  selector:
    matchLabels:
      app: myapp
  namespaceSelector:
    matchNames:
      - production
  endpoints:
    - port: web
      path: /metrics
      interval: 15s
      scrapeTimeout: 10s
</code></pre>

**PodMonitor（直接监控 Pod）：**

<pre><code class="lang-yaml">apiVersion: monitoring.coreos.com/v1
kind: PodMonitor
metadata:
  name: myapp-pod-monitor
  namespace: monitoring
spec:
  selector:
    matchLabels:
      app: myapp
  podMetricsEndpoints:
    - port: metrics
      path: /metrics
      interval: 15s
</code></pre>

## PrometheusRule（自定义告警规则）

<pre><code class="lang-yaml"># myapp-alertrules.yaml
apiVersion: monitoring.coreos.com/v1
kind: PrometheusRule
metadata:
  name: myapp-alerts
  namespace: production
  labels:
    release: prometheus
spec:
  groups:
    - name: myapp.rules
      interval: 30s
      rules:
        - alert: MyAppHighErrorRate
          expr: |
            sum(rate(http_requests_total{status=~"5.."}[5m])) /
            sum(rate(http_requests_total[5m])) > 0.05
          for: 5m
          labels:
            severity: critical
          annotations:
            summary: "服务 {{ $labels.instance }} 5xx 错误率超过 5%"
            description: "当前错误率：{{ $value | printf \\"%.2f\\" }}%"
</code></pre>

## 升级与回滚

<pre><code class="lang-bash"># 升级到新版本
helm upgrade prometheus prometheus-community/kube-prometheus-stack \\
  --namespace monitoring \\
  -f values-prometheus.yaml

# 查看发布历史
helm history prometheus -n monitoring

# 回滚到上一版本
helm rollback prometheus -n monitoring

# 回滚到指定版本
helm rollback prometheus 3 -n monitoring

# 完全卸载
helm uninstall prometheus -n monitoring
kubectl delete crd prometheuses.monitoring.coreos.com
kubectl delete crd prometheusrules.monitoring.coreos.com
</code></pre>

## 持久化配置

<pre><code class="lang-yaml"># 使用 AWS EBS gp3 存储
prometheus:
  prometheusSpec:
    storageSpec:
      volumeClaimTemplate:
        spec:
          storageClassName: gp3
          resources:
            requests:
              storage: 100Gi

alertmanager:
  alertmanagerSpec:
    storage:
      volumeClaimTemplate:
        spec:
          storageClassName: gp3
          resources:
            requests:
              storage: 5Gi

grafana:
  persistence:
    enabled: true
    storageClassName: gp3
    size: 10Gi
</code></pre>

## 高可用部署

<pre><code class="lang-yaml"># values-ha.yaml
prometheus:
  prometheusSpec:
    replicas: 2
    replicaExternalLabelName: "__replica__"
    externalLabels:
      cluster: prod
    # 启用 Thanos Sidecar 实现长期存储
    thanos:
      version: v0.31.0
      objectStorage:
        configFile: /etc/thanos/object-storage-config.yaml

alertmanager:
  alertmanagerSpec:
    replicas: 2
    # 使用 gossip 协议同步状态
    gossip:
      enabled: true

  config:
    global:
      # 所有集群共享同一个 alertmanager 集群
      cluster: "alertmanager-monitoring-0.alertmanager-operated:9093,alertmanager-monitoring-1.alertmanager-operated:9093"
</code></pre>

## 常用 Helm 命令速查

<pre><code class="lang-bash"># 查看集群已安装的 release
helm list -A

# 查看 release 配置
helm get values prometheus -n monitoring

# 下载 Chart 到本地
helm pull prometheus-community/kube-prometheus-stack --untar

# 模板渲染（不实际安装）
helm template prometheus ./prometheus-chart -f values.yaml

# 调试模板
helm install --dry-run --debug prometheus ./prometheus-chart -f values.yaml

# 导出默认 values
helm show values prometheus-community/kube-prometheus-stack > defaults.yaml
</code></pre>

## 生产环境最佳实践

- **命名空间隔离：** 所有监控组件部署在 `monitoring` 独立命名空间
- **资源配额：** 设置 `LimitRange` 防止单组件耗尽集群资源
- **存储类选择：** 生产使用 EBS/GCE PD 的 `gp3`/`pd-standard` 存储类
- **高可用：** Prometheus 2 副本 + Alertmanager 2 副本
- **告警静默：** 通过 Alertmanager Web UI 配置静默规则
- **备份：** 定期备份 Prometheus TSDB 和 Alertmanager 状态
- **升级顺序：** 先升级 CRD，再升级 Operator，最后升级 Helm Release
""",

}

# 页面元信息
PAGE_META = {
    "prometheus": {
        "title": "Prometheus 入门与部署",
        "description": "Prometheus 监控系统快速部署、配置、服务发现与 PromQL 进阶指南",
        "output_path": "docs/monitor/prometheus.html",
        "current_path": "/docs/monitor/prometheus.html",
    },
    "exporters": {
        "title": "多类型 Exporter 接入",
        "description": "Node/MySQL/Redis/PostgreSQL/Blackbox/Kafka Exporter 部署与指标解读",
        "output_path": "docs/monitor/exporters.html",
        "current_path": "/docs/monitor/exporters.html",
    },
    "zabbix": {
        "title": "Zabbix 监控集成",
        "description": "Zabbix 企业级监控部署、Agent 配置、自定义监控项与告警集成",
        "output_path": "docs/monitor/zabbix.html",
        "current_path": "/docs/monitor/zabbix.html",
    },
    "helmchart": {
        "title": "HelmChart 一键部署",
        "description": "Helm3 + kube-prometheus-stack 一键部署完整监控体系与高可用配置",
        "output_path": "docs/monitor/helmchart.html",
        "current_path": "/docs/monitor/helmchart.html",
    },
}
