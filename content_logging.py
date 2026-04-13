# content_logging.py — 日志系统文档
# 页面: Loki, EFK/ELK

CONTENT = {

    # ═══════════════════════════════════════════════════════
    # Loki 日志系统
    # ═══════════════════════════════════════════════════════
    "loki": """
# Loki 日志系统

## 概述

Loki 是 Grafana Labs 开发的日志聚合系统，专为 Kubernetes 环境优化。与 ELK 不同，Loki 不索引日志内容本身，而是通过标签（Label）进行元数据索引，以极低的资源开销实现高效的日志查询。

**核心特点：**

- **资源高效**：比 ELK 消耗更少的存储和内存
- **Kubernetes 原生**：Prometheus 标签模型，天然适配 K8s 环境
- **水平扩展**：支持微服务架构，组件可独立扩缩容
- **Grafana 集成**：与 Prometheus、Grafana 无缝对接，统一可观测性平台

## 架构

Loki 由三个核心组件构成：

### Distributor（分发服务）

接收来自客户端的日志流，进行数据验证、重平衡、速率限制，然后分发到 Ingester。

```
客户端 → Distributor → Ingester
              ↓
         Cassandra / BigTable / GCS
```

### Ingester（写入服务）

接收日志流并写入长期存储（Chunk）。在内存中累积日志块，定期 flush 到对象存储。

- 处理日志写入顺序
- 块（Chunk）压缩与去重
- 默认 flush 间隔：1小时

### Querier（查询服务）

处理 LogQL 查询请求，从 Ingester 和对象存储并行拉取数据进行聚合。

---

## 部署方式

### Docker Compose 单节点部署

适用于本地开发与测试环境。

```yaml
version: '3.8'
services:
  loki:
    image: grafana/loki:2.9.4
    container_name: loki
    ports:
      - "3100:3100"
    volumes:
      - ./loki-config.yaml:/etc/loki/local-config.yaml
      - loki-data:/loki
    command: -config.file=/etc/loki/local-config.yaml

  grafana:
    image: grafana/grafana:10.2.3
    container_name: grafana
    ports:
      - "3000:3000"
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=admin
    volumes:
      - grafana-data:/var/lib/grafana

volumes:
  loki-data:
  grafana-data:
```

### Kubernetes Helm 部署

```bash
# 添加 Grafana 仓库
helm repo add grafana https://grafana.github.io/helm-charts
helm repo update

# 创建命名空间
kubectl create ns monitoring

# 安装 Loki
helm install loki grafana/loki-stack \\
  --namespace monitoring \\
  --set loki.persistence.enabled=true \\
  --set loki.persistence.storageClassName=gp3 \\
  --set promtail.enabled=true \\
  --set grafana.enabled=true
```

### Loki + Promtail + Grafana 一键部署

```bash
# 使用 docker-compose 完整栈
wget https://raw.githubusercontent.com/grafana/loki/main/clients/cmd/docker-compose/docker-compose.yaml
docker-compose up -d
```

---

## 配置详解

### loki-config.yaml 完整配置

```yaml
auth_enabled: false

server:
  http_listen_port: 3100
  grpc_listen_port: 9095

distributor:
  ring:
    instance_addr: 127.0.0.1
    kvstore:
      store: inmemory

ingester:
  lifecycler:
    address: 127.0.0.1
    ring:
      replication_factor: 1
      kvstore:
        store: inmemory
  wal:
    enabled: true
    dir: /loki/wal
  chunk_encoding: gzip

schema_config:
  configs:
    - from: 2024-01-01
      store: boltdb-shipper
      object_store: filesystem
      schema: v11
      index:
        prefix: index_
        period: 24h

storage_config:
  boltdb_shipper:
    active_index_directory: /loki/index
    cache_location: /loki/index_cache
  filesystem:
    directory: /loki/chunks

limits_config:
  reject_old_samples: true
  reject_old_samples_max_age: 168h
  ingestion_rate_mb: 50
  ingestion_burst_size_mb: 100

compactor:
  working_directory: /loki/compactor
  shared_store: filesystem
```

---

## Promtail 日志收集

Promtail 是 Loki 官方日志收集代理，负责从目标机器采集日志并附加标签后发送给 Loki。

### 基本配置

```yaml
server:
  http_listen_port: 9080
  grpc_listen_port: 0

clients:
  - url: http://localhost:3100/loki/api/v1/push

positions:
  filename: /var/log/positions.yaml

target_config:
  sync_period: 10s

scrape_configs:
  - job_name: system
    static_configs:
      - targets:
          - localhost
        labels:
          job: system
          env: production
          host: my-server-01
        __path__: /var/log/**/*.log

  - job_name: nginx
    static_configs:
      - targets:
          - localhost
        labels:
          job: nginx
          env: production
        __path__: /var/log/nginx/*.log

  - job_name: application
    pipeline_stages:
      - json:
          expressions:
            level: level
            message: message
            service: service
      - labels:
          level:
          service:
    static_configs:
      - targets:
          - localhost
        labels:
          job: myapp
          env: production
        __path__: /app/logs/*.json
```

### Kubernetes 自动发现

```yaml
scrape_configs:
  - job_name: kubernetes-pods
    kubernetes_sd_configs:
      - role: pod
    relabel_configs:
      - source_labels: [__meta_kubernetes_pod_label_app]
        target_label: app
      - source_labels: [__meta_kubernetes_pod_label_component]
        target_label: component
      - source_labels: [__meta_kubernetes_namespace]
        target_label: namespace
      - source_labels: [__meta_kubernetes_pod_name]
        target_label: pod
      - action: labelmap
        regex: __meta_kubernetes_pod_label_(.+)
```

---

## LogQL 查询语言

### 基本查询

```logql
# 查询所有日志
{service="myapp"}

# 带标签过滤
{service="myapp", env="production"}

# 模糊搜索日志内容
{service="myapp"} |= "error"

# 排除包含某关键字的日志
{service="myapp"} != "DEBUG"

# 正则匹配
{service="myapp"} |~ "timeout.*connection"

# 解析 JSON 字段
{service="myapp"} | json | level="error"
```

### 聚合查询

```logql
# 按标签分组计数
sum(count_over_time({service="myapp"}[5m])) by (level)

# 统计错误日志数量
sum(rate({service="myapp"} |~ "error|ERROR|fatal"[5m])) by (job)

# P99 请求延迟（通过日志）
quantile_over_time(0.99, {service="api"} | json | unwrap latency_ms[5m]) by (endpoint)
```

### 格式化输出

```logql
# 带日志行显示
{service="myapp"} |= "ERROR" | logfmt | line_format "{{.timestamp}} {{.level}} {{.message}}"

# JSON 格式化
{service="myapp"} | json | line_format "{{.timestamp}} [{{.level}}] {{.message}}"
```

---

## Grafana 集成

### 添加 Loki 数据源

1. Grafana → Settings → Data Sources → Add data source
2. 选择 Loki
3. URL: `http://loki:3100`
4. Save & Test

### Explore 日志浏览器

- **Log browser**: 按标签层级浏览日志流
- **Live mode**: 实时 tail 日志
- **Toggle parsed fields**: 自动解析 JSON/logfmt 字段
- **Line limit**: 默认 100 行，可按需调整

### 仪表盘模板

```json
{
  "title": "Loki Overview",
  "panels": [
    {
      "title": "Logs per Service",
      "type": "logs",
      "targets": [
        {
          "expr": "sum(rate({service=~\".+\"}[$__rate_interval])) by (service)",
          "refId": "A"
        }
      ]
    },
    {
      "title": "Error Rate",
      "type": "timeseries",
      "targets": [
        {
          "expr": "sum(rate({service=~\".+\"} |~ \"error|ERROR\"[$__rate_interval])) by (service)",
          "refId": "A"
        }
      ]
    }
  ]
}
```

---

## 性能调优

### Ingester 调优

```yaml
ingester:
  max_chunk_age: 15m        # 减少 flush 频率
  flush_check_period: 30s   # 检查间隔
  chunk_idle_period: 30m    # 空闲块 flush
  max-transfer-retries: 0   # 禁用传输重试
```

### 查询性能

```yaml
querier:
  query_timeout: 5m
  engine:
    max_look_back_period: 30d  # 回看上限
  front_head_workers: 50
```

### 存储优化

| 场景 | 推荐存储 | 说明 |
|------|---------|------|
| 开发测试 | filesystem | 无成本，易部署 |
| 生产环境 | S3/GCS | 持久化、成本低 |
| 大规模 | Cassandra/BigTable | 高吞吐量 |

---

## 常见问题

### 日志丢失

- 检查 Ingester WAL 是否启用
- 确认对象存储写入正常
- 验证网络连通性（Promtail → Loki）

### 查询超时

- 减少查询时间范围
- 增加 Querier 实例数
- 优化标签基数（避免高基数字典）

### 磁盘占用过高

- 调整 `compactor` 保留策略
- 配置 `retention_deletes` 和 `retention_period`
- 启用 `chunk_encoding: gzip` 压缩

---

## 与 ELK 对比

| 特性 | Loki | ELK (Elasticsearch) |
|------|------|---------------------|
| 存储方式 | 标签索引+日志块 | 全文索引 |
| 资源消耗 | 低 | 高 |
| 查询速度 | 快（针对标签查询） | 快（全文本搜索） |
| 生态集成 | Grafana/Prometheus | Kibana |
| 适用场景 | Kubernetes 监控 | 日志分析/搜索 |
| 成本 | 低 | 高 |
""",

    # ═══════════════════════════════════════════════════════
    # EFK/ELK 日志集群
    # ═══════════════════════════════════════════════════════
    "efk": """
# EFK / ELK 日志集群

## 概述

ELK（Elasticsearch + Logstash + Kibana）是经典的日志采集、存储、分析开源解决方案。EFK 将 Logstash 替换为 Fluentd/Fluent Bit，适用于 Kubernetes 环境。

**组件介绍：**

- **Elasticsearch**：分布式搜索引擎，负责日志存储与全文检索
- **Logstash**：数据处理管道，支持日志采集、过滤、转换（可选）
- **Fluentd / Fluent Bit**：轻量级日志收集器，适合 K8s 环境
- **Kibana**：可视化前端，Elasticsearch 的图形化管理界面

## 架构

```
应用日志 → Fluentd/Fluent Bit → Elasticsearch ← Kibana
                                    ↑
                              Logstash（可选）
```

### Fluent Bit 部署架构（K8s 环境推荐）

```
Pod Logs → Node-Level Fluent Bit → Elasticsearch
ConfigMap → DaemonSet（每个 Node 一个实例）
```

---

## Elasticsearch 部署

### Docker Compose 单节点

```yaml
version: '3.8'
services:
  elasticsearch:
    image: docker.elastic.co/elasticsearch/elasticsearch:8.11.3
    container_name: elasticsearch
    environment:
      - discovery.type=single-node
      - xpack.security.enabled=false
      - "ES_JAVA_OPTS=-Xms2g -Xmx2g"
    ports:
      - "9200:9200"
      - "9300:9300"
    volumes:
      - es-data:/usr/share/elasticsearch/data
    mem_limit: 4g

  kibana:
    image: docker.elastic.co/kibana/kibana:8.11.3
    container_name: kibana
    environment:
      - ELASTICSEARCH_HOSTS=http://elasticsearch:9200
    ports:
      - "5601:5601"
    depends_on:
      - elasticsearch

volumes:
  es-data:
```

### Kubernetes 部署（ECK Operator）

```bash
# 安装 ECK Operator
kubectl apply -f https://download.elastic.co/downloads/eck/2.11.0/crds.yaml
kubectl apply -f https://download.elastic.co/downloads/eck/2.11.0/operator.yaml

# 部署 Elasticsearch 集群
cat <<EOF | kubectl apply -f -
apiVersion: elasticsearch.k8s.elastic.co/v1
kind: Elasticsearch
metadata:
  name: efk-es
  namespace: logging
spec:
  version: 8.11.3
  nodeSets:
    - name: default
      count: 3
      config:
        node.store.allow_mmap: false
      volumeClaimTemplates:
        - metadata:
            name: elasticsearch-data
          spec:
            accessModes:
              - ReadWriteOnce
            resources:
              requests:
                storage: 100Gi
            storageClassName: gp3
EOF

# 部署 Kibana
cat <<EOF | kubectl apply -f -
apiVersion: kibana.k8s.elastic.co/v1
kind: Kibana
metadata:
  name: efk-kibana
  namespace: logging
spec:
  version: 8.11.3
  count: 1
  elasticsearchRef:
    name: efk-es
EOF
```

### 生产环境集群配置

```yaml
# elasticsearch.yml 关键配置
cluster.name: efk-cluster
node.name: ${HOSTNAME}
network.host: 0.0.0.0
discovery.seed_hosts: ["es-0", "es-1", "es-2"]
cluster.initial_master_nodes: ["es-0", "es-1", "es-2"]

# 内存锁定（生产环境）
bootstrap.memory_lock: true

# 熔断器
indices.breaker.total.limit: 60%
indices.breaker.fielddata.limit: 40%

# 副本策略
index.number_of_replicas: 1
index.auto_create_index: true
```

---

## Fluent Bit 部署

### Kubernetes DaemonSet 部署

```yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: fluent-bit
  namespace: logging
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: fluent-bit
rules:
  - apiGroups: [""]
    resources:
      - namespaces
      - pods
      - pods/logs
    verbs: ["get", "list", "watch"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
  name: fluent-bit
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: ClusterRole
  name: fluent-bit
subjects:
  - kind: ServiceAccount
    name: fluent-bit
    namespace: logging
---
apiVersion: apps/v1
kind: DaemonSet
metadata:
  name: fluent-bit
  namespace: logging
  labels:
    app: fluent-bit
spec:
  selector:
    matchLabels:
      app: fluent-bit
  template:
    metadata:
      labels:
        app: fluent-bit
    spec:
      serviceAccountName: fluent-bit
      containers:
        - name: fluent-bit
          image: cr.fluentbit.io/fluent/fluent-bit:2.2.2
          imagePullPolicy: Always
          ports:
            - containerPort: 2020
          env:
            - name: ES_HOST
              value: "efk-es-es-http.logging"
            - name: ES_PORT
              value: "9200"
            - name: ES_USER
              value: "elastic"
            - name: ES_PASS
              valueFrom:
                secretKeyRef:
                  name: efk-es-elastic-user
                  key: elastic
          volumeMounts:
            - name: varlog
              mountPath: /var/log
            - name: varlibdockercontainers
              mountPath: /var/lib/docker/containers
              readOnly: true
            - name: fluent-bit-config
              mountPath: /fluent-bit/etc
      volumes:
        - name: varlog
          hostPath:
            path: /var/log
        - name: varlibdockercontainers
          hostPath:
            path: /var/lib/docker/containers
        - name: fluent-bit-config
          configMap:
            name: fluent-bit-config
```

### Fluent Bit ConfigMap

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: fluent-bit-config
  namespace: logging
data:
  fluent-bit.conf: |
    [SERVICE]
        Flush         5
        Log_Level     info
        Daemon        off
        Parsers_File  parsers.conf
        HTTP_Server   On
        HTTP_Listen   0.0.0.0
        HTTP_Port     2020
        Health_Check  On

    [INPUT]
        Name              tail
        Path              /var/log/containers/*.log
        Parser            docker
        Tag               kube.*
        Refresh_Interval  5
        Mem_Buf_Limit     50MB
        Skip_Long_Lines   On

    [INPUT]
        Name              systemd
        Tag               host.*
        Systemd_Filter    _SYSTEMD_UNIT=docker.service
        DB                /var/log/flb_lib.db

    [FILTER]
        Name                kubernetes
        Match               kube.*
        Kube_URL            https://kubernetes.default.svc:443
        Kube_CA_File        /var/run/secrets/kubernetes.io/serviceaccount/ca.crt
        Kube_Token_File     /var/run/secrets/kubernetes.io/serviceaccount/token
        Kube_Tag_Prefix     kube.var.log.containers.
        Merge_Log           On
        Merge_Log_Key       log_processed
        K8S-Logging.Parser  On
        K8S-Logging.Exclude On

    [OUTPUT]
        Name            es
        Match           kube.*
        Host            ${ES_HOST}
        Port            ${ES_PORT}
        HTTP_User       ${ES_USER}
        HTTP_Passwd     ${ES_PASS}
        Logstash_Format On
        Logstash_Prefix kubernetes
        Retry_Limit     False
        Replace_Dots    On
        Suppress_Type_Name On

    [OUTPUT]
        Name            stdout
        Match           *
        Format          json

  parsers.conf: |
    [PARSER]
        Name             docker
        Format           json
        Time_Key         time
        Time_Format      %Y-%m-%dT%H:%M:%S.%L
        Time_Keep        On

    [PARSER]
        Name             json
        Format           json
        Time_Key         timestamp
        Time_Format      %Y-%m-%dT%H:%M:%S.%LZ

    [PARSER]
        Name             syslog
        Format           regex
        Regex            ^<(?<priority>[0-9]+)>(?<time>[^ ]* {1,2}[^ ]* [^ ]*) (?<host>[^ ]*) (?<ident>[^ ]*?)[\\[](?<pid>[0-9]+)\]?: (?<message>.*)$
        Time_Key         time
        Time_Format      %b %d %H:%M:%S
```

---

## Elasticsearch 索引管理

### 索引模板配置

```bash
# 创建索引模板
curl -X PUT "localhost:9200/_index_template/efk-template" -H 'Content-Type: application/json' -d'
{
  "index_patterns": ["kubernetes-*"],
  "template": {
    "settings": {
      "number_of_shards": 2,
      "number_of_replicas": 1,
      "index.lifecycle.name": "efk-policy",
      "index.lifecycle.rollover_alias": "kubernetes"
    },
    "mappings": {
      "properties": {
        "@timestamp": { "type": "date" },
        "log": { "type": "text", "analyzer": "standard" },
        "stream": { "type": "keyword" },
        "kubernetes": {
          "properties": {
            "pod_name": { "type": "keyword" },
            "namespace_name": { "type": "keyword" },
            "container_name": { "type": "keyword" },
            "labels": { "type": "object", "enabled": false }
          }
        }
      }
    }
  }
}'
```

### ILM（索引生命周期管理）

```bash
curl -X PUT "localhost:9200/_ilm/policy/efk-policy" -H 'Content-Type: application/json' -d'
{
  "policy": {
    "phases": {
      "hot": {
        "min_age": "0ms",
        "actions": {
          "rollover": {
            "max_age": "7d",
            "max_size": "50gb"
          },
          "set_priority": { "priority": 100 }
        }
      },
      "warm": {
        "min_age": "7d",
        "actions": {
          "shrink": { "number_of_shards": 1 },
          "forcemerge": { "max_num_segments": 1 },
          "set_priority": { "priority": 50 }
        }
      },
      "delete": {
        "min_age": "30d",
        "actions": {
          "delete": {}
        }
      }
    }
  }
}'
```

---

## Kibana 配置与使用

### 索引模式创建

1. Kibana → Management → Index Patterns → Create index pattern
2. 输入 `kubernetes-*` 作为索引模式
3. 选择 `@timestamp` 作为时间字段
4. 完成创建

### Discover 日志查询

| 功能 | 操作 |
|------|------|
| 全文搜索 | 直接输入关键字 |
| 字段过滤 | `kubernetes.namespace_name:"production"` |
| 时间范围 | 右上角时间选择器 |
| 字段筛选 | 添加 filter 条件 |
| 保存查询 | Save → 输入名称和描述 |

### 可视化仪表盘

**常用可视化类型：**

- **Pie Chart**: 按 Namespace/Container 分组统计
- **Data Table**: Top N 日志量来源
- **Tag Cloud**: 高频错误关键字
- **Markdown**: 自定义说明文本

### 告警规则

```json
{
  "name": "High Error Rate",
  "tags": ["logging", "critical"],
  "trigger": {
    "schedule": { "interval": "5m" }
  },
  "input": {
    "search": {
      "request": {
        "indices": ["kubernetes-*"],
        "body": {
          "size": 0,
          "query": {
            "bool": {
              "must": [
                { "range": { "@timestamp": { "gte": "now-5m" } } },
                { "match": { "log": "ERROR" } }
              ]
            }
          }
        }
      }
    }
  },
  "condition": {
    "compare": {
      "ctx.payload.hits.total.value": {
        "gt": 100
      }
    }
  }
}
```

---

## Fluentd 部署（替代 Fluent Bit）

适用于需要更复杂数据处理的场景。

### Kubernetes Deployment

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: fluentd
  namespace: logging
spec:
  selector:
    matchLabels:
      app: fluentd
  replicas: 2
  template:
    metadata:
      labels:
        app: fluentd
    spec:
      containers:
        - name: fluentd
          image: fluent/fluentd:v1.16.2
          env:
            - name: FLUENT_ELASTICSEARCH_HOST
              value: "efk-es-es-http.logging"
            - name: FLUENT_ELASTICSEARCH_PORT
              value: "9200"
          resources:
            limits:
              memory: 512Mi
              cpu: 500m
            requests:
              memory: 256Mi
              cpu: 100m
          volumeMounts:
            - name: config
              mountPath: /etc/fluent/config.d
      volumes:
        - name: config
          configMap:
            name: fluentd-config
```

### Fluentd 配置文件

```ruby
# /etc/fluent/config.d/filter.conf
<filter kubernetes.**>
  @type kubernetes_metadata
  kubernetes_url "https://kubernetes.default.svc:443"
  verify_ssl false
  cache_size 1000
  keep_tag false
</filter>

<filter docker.**>
  @type parser
  key_name log
  <parse>
    @type json
    time_format %Y-%m-%dT%H:%M:%S.%L
    time_type string
  </parse>
</filter>

# /etc/fluent/config.d/output.conf
<match kubernetes.**>
  @type elasticsearch
  host "#{ENV['FLUENT_ELASTICSEARCH_HOST']}"
  port "#{ENV['FLUENT_ELASTICSEARCH_PORT']}"
  logstash_format true
  logstash_prefix kubernetes
  include_tag_key true
  type_name _doc
  flush_interval 5s
  buffer_type file
  buffer_path /var/log/fluentd-buffers/kubernetes.buffer
  buffer_queue_full_action block
  buffer_chunk_limit 2M
  buffer_queue_limit 256
  max_retry_wait 30
  disable_retry_limit
</match>
```

---

## 日志安全

### 用户认证

```bash
# 创建只读用户
curl -X POST "localhost:9200/_security/user/reader" -H 'Content-Type: application/json' -u elastic:password -d'
{
  "password": "reader_password",
  "roles": ["kibana_read_only"],
  "enabled": true
}'
```

### 字段级安全

```json
{
  "roles": [
    {
      "name": "log-reader",
      "cluster": ["monitor"],
      "index": [
        {
          "names": ["kubernetes-*"],
          "privileges": ["read"]
        }
      ]
    }
  ]
}
```

### 传输加密

```yaml
# elasticsearch.yml
xpack.security.http.ssl.enabled: true
xpack.security.http.ssl.key: /usr/share/elasticsearch/config/certs/node.key
xpack.security.http.ssl.certificate: /usr/share/elasticsearch/config/certs/node.crt
xpack.security.http.ssl.certificate_authorities: /usr/share/elasticsearch/config/certs/ca.crt

xpack.security.transport.ssl.enabled: true
xpack.security.transport.ssl.verification_mode: certificate
xpack.security.transport.ssl.key: /usr/share/elasticsearch/config/certs/node.key
xpack.security.transport.ssl.certificate: /usr/share/elasticsearch/config/certs/node.crt
xpack.security.transport.ssl.certificate_authorities: /usr/share/elasticsearch/config/certs/ca.crt
```

---

## 性能调优

### Elasticsearch JVM 调优

```bash
# 推荐堆大小：物理内存的 50%，最大 32GB
-Xms16g
-Xmx16g
-XX:+UseG1GC
-XX:MaxGCPauseMillis=200
-XX:InitiatingHeapOccupancyPercent=75
```

### Fluent Bit 性能优化

```ini
[SERVICE]
    Flush         1          # 更频繁 flush
    Log_Level     error      # 减少日志输出
    Parsers_File  parsers.conf

[INPUT]
    Name           tail
    Path           /var/log/containers/*.log
    DB             /var/log/flb.db
    Mem_Buf_Limit  100MB      # 增加缓冲区
    Buffer_Chunk_Size  1MB
    Buffer_Max_Size   5MB
```

### 资源规划参考

| 集群规模 | Daily 日志量 | ES 节点数 | 内存配置 | 存储 |
|---------|------------|---------|---------|------|
| 小型（<10 nodes） | < 50GB | 3 | 16GB | 500GB SSD |
| 中型（10-50 nodes） | 50-200GB | 5 | 32GB | 2TB SSD |
| 大型（>50 nodes） | > 200GB | 10+ | 64GB | 10TB SSD |

---

## 常见问题

### Fluent Bit 无法收集日志

```bash
# 检查 DaemonSet 运行状态
kubectl get ds -n logging

# 检查 Fluent Bit 日志
kubectl logs -n logging -l app=fluent-bit --tail=100

# 常见原因：
# 1. 权限不足 → 检查 ServiceAccount 和 RBAC
# 2. ConfigMap 挂载失败 → 检查 volumes 配置
# 3. Elasticsearch 不可达 → 检查 ES 服务状态
```

### Elasticsearch 集群 RED/UNASSIGNED

```bash
# 查看分片分配状态
curl -X GET "localhost:9200/_cat/shards?v"

# 查看未分配原因
curl -X GET "localhost:9200/_cluster/allocation/explain?pretty"

# 常见处理：
# 1. 磁盘空间不足 → 增加节点或清理数据
# 2. 副本无法分配 → 检查节点健康状态
# 3. 手动重新分配
curl -X POST "localhost:9200/_cluster/reroute?pretty" -d'
{
  "commands": [
    {
      "allocate_replica": {
        "index": "kubernetes-000001",
        "shard": 0,
        "node": "node-2"
      }
    }
  ]
}'
```

### Kibana 无法连接 Elasticsearch

```bash
# 检查认证信息
kubectl get secret -n logging efk-es-elastic-user -o jsonpath='{.data.elastic}' | base64 -d

# 验证连接
curl -u "elastic:<password>" "http://efk-es-es-http:9200/_cluster/health?pretty"
```

---

## Loki vs EFK 选择指南

| 场景 | 推荐方案 |
|------|---------|
| Kubernetes 原生日志，成本优先 | Loki + Promtail |
| 频繁全文搜索，复杂查询 | EFK |
| 高吞吐量（>100GB/天） | EFK (Fluentd) |
| 轻量级嵌入，现有 Prometheus 生态 | Loki |
| 多租户日志隔离需求 | EFK (X-Pack Security) |
| 日志 + 指标 + 链路追踪统一平台 | Grafana Stack (Loki/Prometheus/Tempo) |
""",

}

# 页面元信息
PAGE_META = {
    "loki": {
        "title": "Loki 日志系统",
        "description": "Grafana Loki 日志聚合系统完整指南",
        "output_path": "docs/logging/loki.html",
        "current_path": "/docs/logging/loki.html",
    },
    "efk": {
        "title": "EFK/ELK 日志集群",
        "description": "Elasticsearch + Fluentd + Kibana 日志集群完整指南",
        "output_path": "docs/logging/efk.html",
        "current_path": "/docs/logging/efk.html",
    },
}
