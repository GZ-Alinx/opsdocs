# -*- coding: utf-8 -*-
"""云数据库内容 — AWS RDS / ElastiCache Redis / AWS MQ"""

CONTENT = {

    # ═══════════════════════════════════════════════════════
    # AWS RDS 数据库
    # ═══════════════════════════════════════════════════════
    "rds": """
# AWS RDS 数据库

## 概述

Amazon Relational Database Service (RDS) 是托管式关系数据库服务，支持 MySQL、PostgreSQL、MariaDB、Oracle、SQL Server、Aurora 六种数据库引擎。本节重点介绍 MySQL/PostgreSQL 在生产环境中的配置、高可用与维护实践。

**核心优势：**

- 全托管式运营 — 自动化补丁、备份、容灾切换
- 多可用区部署 — 主备自动同步，故障自动切换（RTO < 1 分钟）
- 只读副本 — 横向扩展读负载，支持跨区域复制
- 加密存储 — KMS 静态加密 + TLS 传输加密
- 性能洞察 — Enhanced Monitoring + Performance Insights

## 架构与部署

### 常见架构选型

| 场景 | 推荐架构 | 说明 |
|------|---------|------|
| 开发/测试 | 单 AZ，无 Multi-AZ | 成本优先 |
| 生产标准 | Multi-AZ DB Instance | 主备同城容灾 |
| 读写分离 | Primary + Read Replicas | 横向扩展读能力 |
| 大规模部署 | Aurora Serverless / Aurora Cluster | 自适应容量 |

### 创建 RDS 实例（MySQL）

```bash
# AWS CLI 创建 MySQL RDS 实例
aws rds create-db-instance \
  --db-instance-identifier prod-mysql-primary \
  --db-instance-class db.r6g.xlarge \
  --engine mysql \
  --engine-version 8.0.35 \
  --master-username admin \
  --master-user-password 'YourSecurePassword123!' \
  --allocated-storage 100 \
  --storage-type gp3 \
  --storage-encrypted \
  --kms-key-id arn:aws:kms:us-east-1:123456789012:key/xxxxx \
  --multi-az \
  --backup-retention-period 7 \
  --preferred-backup-window "03:00-04:00" \
  --preferred-maintenance-window "mon:04:00-mon:05:00" \
  --db-name appdb \
  --no-publicly-accessible \
  --vpc-security-group-ids sg-0abcd1234efgh5678 \
  --db-subnet-group-name my-private-subnet-group \
  --enable-performance-insights \
  --performance-insights-retention-period 7 \
  --output json
```

### 参数组配置

```bash
# 创建自定义参数组
aws rds create-db-parameter-group \
  --db-parameter-group-name prod-mysql-80 \
  --db-parameter-group-family mysql8.0 \
  --description "Production MySQL 8.0 parameters"

# 修改关键参数
aws rds modify-db-parameter-group \
  --db-parameter-group-name prod-mysql-80 \
  --parameters "ParameterName=max_connections,ParameterValue=500,ApplyMethod=immediate" \
                "ParameterName=innodb_buffer_pool_size,ParameterValue=4294967296,ApplyMethod=pending_reboot" \
                "ParameterName=slow_query_log,ParameterValue=1,ApplyMethod=immediate" \
                "ParameterName=long_query_time,ParameterValue=2,ApplyMethod=immediate"
```

## 高可用配置

### 开启 Multi-AZ

```bash
# 修改现有实例为 Multi-AZ
aws rds modify-db-instance \
  --db-instance-identifier prod-mysql-primary \
  --multi-az \
  --apply-immediately
```

### 读副本配置

```bash
# 创建跨区域读副本（PostgreSQL）
aws rds create-db-instance-read-replica \
  --db-instance-identifier prod-pg-read-usw2 \
  --source-db-instance-identifier arn:aws:rds:us-east-1:123456789012:db:prod-pg-primary \
  --region us-west-2 \
  --db-instance-class db.r6g.large \
  --allocated-storage 200 \
  --no-publicly-accessible

# 创建同区域 MySQL 读副本
aws rds create-db-instance-read-replica \
  --db-instance-identifier prod-mysql-replica1 \
  --source-db-instance-identifier prod-mysql-primary \
  --db-instance-class db.r6g.large
```

## 备份与恢复

### 自动化备份

```bash
# 修改备份策略
aws rds modify-db-instance \
  --db-instance-identifier prod-mysql-primary \
  --backup-retention-period 14 \
  --preferred-backup-window "03:00-04:00" \
  --backup-plan-enabled
```

### 手动快照

```bash
# 创建快照
aws rds create-db-snapshot \
  --db-instance-identifier prod-mysql-primary \
  --db-snapshot-identifier prod-mysql-pre-upgrade-20240115

# 从快照恢复实例
aws rds restore-db-instance-from-db-snapshot \
  --db-instance-identifier prod-mysql-restored \
  --db-snapshot-identifier prod-mysql-pre-upgrade-20240115 \
  --db-instance-class db.r6g.xlarge
```

### Point-in-Time 恢复

```bash
# PITR 恢复到指定时间
aws rds restore-db-instance-to-point-in-time \
  --source-db-instance-identifier prod-mysql-primary \
  --target-db-instance-identifier prod-mysql-pitr \
  --restore-time "2024-01-15T10:00:00Z" \
  --use-latest-restorable-time
```

## 连接与安全

### 连接字符串格式

```
mysql://username:password@endpoint:3306/database?ssl=true&ssl_ca=/path/to/rds-ca-bundle.pem
```

### SSL/TLS 配置

```bash
# 下载 RDS CA 证书
wget https://truststore.pki.rds.amazonaws.com/global/global-bundle.pem

# MySQL 连接（强制 SSL）
mysql -h prod-mysql-primary.xxxxx.us-east-1.rds.amazonaws.com \
      -u admin -p \
      --ssl-ca=global-bundle.pem \
      --ssl-mode=REQUIRE
```

### 安全组规则

| 方向 | 协议 | 端口 | 来源 |
|------|------|------|------|
| 入站 | TCP | 3306 | 应用服务器安全组 |
| 入站 | TCP | 3306 | VPN/跳板机 |
| 出站 | TCP | 443 | S3 endpoint (S3 内点) |

## 监控与告警

### 关键监控指标

| 指标 | 说明 | 告警阈值建议 |
|------|------|-------------|
| `CPUUtilization` | CPU 使用率 | > 80% 警告，> 95% 严重 |
| `DatabaseConnections` | 当前连接数 | > 80% max_connections |
| `FreeStorageSpace` | 磁盘可用空间 | < 20GB 警告 |
| `WriteIOPS` / `ReadIOPS` | 磁盘 IOPS | 按 baseline 设定 |
| `ReplicaLag` | 复制延迟（只读副本） | > 30 秒警告 |
| `DBInstanceStatus` | 实例状态 | = available 正常 |

### CloudWatch 告警配置

```bash
# CPU 告警
aws cloudwatch put-metric-alarm \
  --alarm-name prod-mysql-cpu-high \
  --alarm-description "RDS MySQL CPU 使用率超过 80%" \
  --metric-name CPUUtilization \
  --namespace AWS/RDS \
  --statistic Average \
  --period 300 \
  --evaluation-periods 2 \
  --threshold 80 \
  --comparison-operator GreaterThanThreshold \
  --dimensions "Name=DBInstanceIdentifier,Value=prod-mysql-primary" \
  --alarm-actions arn:aws:sns:us-east-1:123456789012:ops-alerts
```

## 常见运维操作

### 实例重启

```bash
# 带故障切换的重启（Multi-AZ）
aws rds reboot-db-instance \
  --db-instance-identifier prod-mysql-primary \
  --force-failover

# 无故障切换重启
aws rds reboot-db-instance \
  --db-instance-identifier prod-mysql-primary \
  --no-force-failover
```

### 版本升级

```bash
# 查看可用引擎版本
aws rds describe-db-engine-versions \
  --engine mysql \
  --engine-version 8.0

# 升级引擎版本（需先创建快照）
aws rds modify-db-instance \
  --db-instance-identifier prod-mysql-primary \
  --engine-version 8.0.35 \
  --apply-immediately
```

### 常见问题

**Q: 连接数达到 max_connections 上限？**
A: 1) 检查是否有连接泄漏（长事务未提交）；2) 设置 `wait_timeout` 和 `interactive_timeout` 参数；3) 使用连接池（如 HikariCP、PgBouncer）；4) 升级实例规格。

**Q: 磁盘空间不足？**
A: 1) 清理未使用的快照；2) 删除过期备份；3) 优化表（OPTIMIZE TABLE）；4) 调整 `innodb_file_per_table=ON` 后重建大表；5) 扩容存储（`aws rds modify-db-instance --allocated-storage`）。

**Q: 主从复制延迟大？**
A: 1) 检查从库 IO 线程和 SQL 线程状态；2) 网络带宽是否瓶颈；3) 大事务导致复制阻塞；4) 从库负载高无法及时应用；5) 开启 Binary Log 压缩。
""",

    # ═══════════════════════════════════════════════════════
    # AWS ElastiCache Redis
    # ═══════════════════════════════════════════════════════
    "redis": """
# AWS ElastiCache Redis

## 概述

Amazon ElastiCache 是托管式内存数据库服务，完全兼容 Redis 和 Memcached。本节聚焦 ElastiCache Redis 的集群配置、副本机制、安全设置和性能优化，适用于缓存、会话存储、实时排行榜、消息队列等场景。

**核心应用场景：**

- **缓存层** — 加速数据库查询，降低 RDS 负载
- **会话存储** — Web 应用分布式会话（Spring Session、PHP Session）
- **实时数据** — 排行榜、计数器、实时分析
- **消息队列** — Pub/Sub、Stream 异步通信
- **分布式锁** — Redlock 实现的分布式互斥

## 架构与部署

### 部署模式对比

| 模式 | 说明 | 适用场景 |
|------|------|---------|
| 单节点 | 无副本，故障即丢失 | 开发测试、缓存只读数据 |
| 集群模式（Cluster Mode） | 分片集群，16384 slots 分布到多个节点组 | 大容量、高吞吐生产环境 |
| 副本（Cluster Mode Disabled） | 1 主节点 + 1-5 只读副本 | 读多写少，需要高可用 |
| 副本（Cluster Mode Enabled） | 每个分片 1 主 + 1-5 副本 | 写多读多，需要分片扩展 |

### 创建 Redis 集群（ElastiCache）

```bash
# 创建 Redis 集群（集群模式，3 分片，每分片 1 副本）
aws elasticache createReplication-group \
  --replication-group-id prod-redis-cluster \
  --replication-group-description "Production Redis Cluster" \
  --engine redis \
  --engine-version 7.1 \
  --cache-node-type cache.r6g.large \
  --num-node-groups 3 \
  --replicas-per-node-group 1 \
  --cache-parameter-group-name default.redis7.cluster.on \
  --auto-failover-enabled \
  --multi-az-enabled \
  --network-type ipv4 \
  --at-rest-encryption-enabled \
  --transit-encryption-enabled \
  --auth-token-enabled \
  --auth-token "YourSecureAuthToken123!" \
  --cache-subnet-group-name private-redis-subnet \
  --security-group-ids sg-0abcd1234efgh5678 \
  --preferred-maintenance-window mon:04:00-mon:05:00 \
  --notification-topic-arn arn:aws:sns:us-east-1:123456789012:redis-alerts \
  --output json
```

### 创建 Memcached 集群

```bash
# 创建 Memcached 集群（节点式，不支持副本）
aws elasticache create-cache-cluster \
  --cache-cluster-id prod-memcached \
  --cache-node-type cache.t4g.medium \
  --engine memcached \
  --engine-version 1.6.22 \
  --num-cache-nodes 3 \
  --cache-parameter-group-name default.memcached1.6 \
  --cache-subnet-group-name private-memcached-subnet \
  --security-group-ids sg-0abcd1234efgh5678 \
  --az-mode cross-az \
  --output json
```

## 连接与客户端

### 获取连接端点

```bash
# 查看集群端点
aws elasticache describe-replication-groups \
  --replication-group-id prod-redis-cluster \
  --output json

# 输出示例：
# Primary EndPoint: prod-redis-cluster.xxxxx.ng.0001.use1.cache.amazonaws.com:6379
# Reader EndPoint: prod-redis-cluster-ro.xxxxx.ng.0001.use1.cache.amazonaws.com:6379
```

### Redis 连接示例

```python
import redis
from redis.cluster import RedisCluster

# 单节点/副本模式连接
r = redis.Redis(
    host='prod-redis-cluster.xxxxx.ng.0001.use1.cache.amazonaws.com',
    port=6379,
    password='YourSecureAuthToken123!',
    ssl=True,
    ssl_cert_reqs='required',
    decode_responses=True,
    socket_connect_timeout=5,
    socket_timeout=5,
    retry_on_timeout=True,
    health_check_interval=30
)

# 集群模式连接
rc = RedisCluster(
    host='prod-redis-cluster.xxxxx.ng.0001.use1.cache.amazonaws.com',
    port=6379,
    password='YourSecureAuthToken123!',
    ssl=True,
    decode_responses=True,
    skip_full_coverage_check=True
)

# 测试连接
r.ping()
rc.info()
```

### 连接池配置

```python
import redis
from redis.connection import ConnectionPool

# 全局连接池（建议单例）
pool = redis.ConnectionPool(
    host='prod-redis-cluster.xxxxx.ng.0001.use1.cache.amazonaws.com',
    port=6379,
    password='YourSecureAuthToken123!',
    ssl=True,
    max_connections=50,
    decode_responses=True
)

def get_redis():
    return redis.Redis(connection_pool=pool)

# 使用
client = get_redis()
client.set('key', 'value', ex=3600)
```

## 数据结构操作

### String（字符串）

```python
r = get_redis()

# 基础操作
r.set('user:1000:session', 'sess_data_xxx', ex=1800)  # 30分钟过期
r.get('user:1000:session')
r.setnx('lock:job:123', 'worker-1')  # 分布式锁（需设过期时间）
r.incr('counter:pageviews:20240115')
r.incrbyfloat('metrics:latency:avg', 0.5)
```

### Hash（哈希）

```python
# 用户信息缓存
r.hset('user:1000', mapping={
    'name': '张三',
    'email': 'zhang@example.com',
    'tier': 'premium',
    'created_at': '2023-01-15'
})
r.hgetall('user:1000')
r.hget('user:1000', 'email')
r.hincrby('user:1000', 'login_count', 1)
```

### List（列表）

```python
# 消息队列 / 任务队列
r.lpush('queue:tasks', '{"job":"email","id":100}')
r.rpop('queue:tasks')
r.brpop('queue:tasks', timeout=5)  # 阻塞读取

# 实时列表
r.lpush('feed:user:1000', json.dumps({'msg':'hello','ts':now}))
r.ltrim('feed:user:1000', 0, 99)  # 保留最新100条
```

### Set / Sorted Set

```python
# 标签/去重
r.sadd('article:1000:tags', 'redis', 'cache', 'aws')
r.smembers('article:1000:tags')
r.sismember('article:1000:tags', 'redis')

# 排行榜
r.zadd('leaderboard:2024', {'player1': 9500, 'player2': 8800, 'player3': 8200})
r.zrevrange('leaderboard:2024', 0, 9, withscores=True)  # Top 10
r.zrevrank('leaderboard:2024', 'player2')  # 查询排名
```

### Stream（流）

```python
# 事件流（Kafka-lite）
r.xadd('events:orders', {'order_id': '12345', 'amount': '199.00'}, maxlen=10000, approximate=True)
r.xread({'events:orders': '0'})
r.xread({'events:orders': '$'}, count=10, block=5000)  # 阻塞等待新消息

# 消费者组
r.xgroup_create('events:orders', 'processors', id='0', mkstream=True)
r.xreadgroup('processors', 'worker-1', {'events:orders': '>'}, count=10, block=5000)
r.xack('events:orders', 'processors', '1705312345677-0')
```

## 高可用与故障切换

### 自动故障切换机制

ElastiCache Redis 自动检测主节点故障并在 95 秒内完成切换（Cluster Mode Disabled）。切换期间：
- 写入请求短暂中断（约 30-60 秒）
- 读取请求由副本承接（如果启用了 `PreferReplicaMode`）
- 切换后 DNS 自动更新，客户端无需修改连接配置

### 手动故障注入测试

```bash
# 模拟主节点故障（生产环境慎用！）
aws elasticache test-failover \
  --replication-group-id prod-redis-cluster \
  --node-group-id 0001
```

### Global Datastore（跨区域复制）

```bash
# 创建全局复制组（跨区域灾备）
aws elasticache create-global-replication-group \
  --global-replication-group-id prod-redis-global \
  --primary-replication-group-id prod-redis-cluster-use1 \
  --secondary-replication-group-id prod-redis-cluster-usw2 \
  --at-rest-encryption-enabled
```

## 安全配置

### IAM 身份验证（Redis 7.0+）

```bash
# 启用 IAM 认证
aws elasticache modify-replication-group \
  --replication-group-id prod-redis-cluster \
  --auth-token-enabled \
  --auth-token-secure-transport-enabled \
  --apply-immediately
```

### VPC 安全组规则

| 方向 | 协议 | 端口 | 来源 |
|------|------|------|------|
| 入站 | TCP | 6379 | 应用服务器安全组 |
| 入站 | TCP | 6379 | 堡垒机（运维） |
| 出站 | TCP | 443 | S3（如果使用 ElastiCache Valkey） |

### 静态加密

```bash
# 创建带 KMS 加密的集群
aws elasticache create-replication-group \
  # ... 其他参数 ...
  --at-rest-encryption-enabled \
  --kms-key-id arn:aws:kms:us-east-1:123456789012:key/xxxxx
```

## 监控指标

### CloudWatch 关键指标

| 指标 | 说明 | 告警阈值建议 |
|------|------|-------------|
| `CPUUtilization` | CPU 使用率 | > 70% 警告 |
| `EngineCPUUtilization` | Redis 进程 CPU | > 70% 警告 |
| `DatabaseMemoryUsagePercentage` | 内存使用率 | > 75% 警告，> 90% 严重 |
| `CurrConnections` | 当前连接数 | 突增 > 2x 基准警告 |
| `ReplicationLag` | 复制延迟 | > 1 秒警告 |
| `CacheHitRate` | 缓存命中率 | < 80% 警告 |
| `EvalBasedCmds` | Lua 脚本执行次数 | 频繁需优化 |
| `ClusterCoordinator` | 集群协调状态 | 非 1 需关注 |

```bash
# 设置 CPU 告警
aws cloudwatch put-metric-alarm \
  --alarm-name prod-redis-cpu-high \
  --alarm-description "ElastiCache Redis CPU 使用率超过 70%" \
  --metric-name EngineCPUUtilization \
  --namespace AWS/ElastiCache \
  --statistic Maximum \
  --period 300 \
  --evaluation-periods 2 \
  --threshold 70 \
  --comparison-operator GreaterThanThreshold \
  --dimensions "Name=ReplicationGroupId,Value=prod-redis-cluster" \
  --alarm-actions arn:aws:sns:us-east-1:123456789012:ops-alerts
```

### 内存碎片处理

```bash
# 通过 ElastiCache 控制台或 CLI 查看
aws elasticache describe-replication-groups \
  --replication-group-id prod-redis-cluster \
  --output json | jq '.ReplicationGroups[0].MemberClusters'

# 内存碎片率高时重启节点（最后一个手段）
aws elasticache reboot-cache-cluster \
  --cache-cluster-id prod-redis-cluster-0001-001 \
  --cache-node-ids-to-reboot "0001"
```

## 性能优化

### 键值设计原则

```
# 命名规范：用途:实体ID:属性
user:1000:profile      # Hash，用户档案
session:abc123         # String，会话数据
queue:tasks            # List，任务队列
rate:ip:192.168.1.100  # String，限流计数器
lock:order:12345       # String，分布式锁
```

### 大 Key 处理

```python
# 避免大 String（单个 value 建议 < 10KB）
# 超过时使用 Hash 分片存储
for i in range(10000):
    r.hset('bighash', f'field:{i}', f'value:{i}')

# 扫描大 Key（生产环境先在从节点执行）
r.scan_iter(match='*', count=100)
```

### 管道与批量操作

```python
# 使用 Pipeline 减少 RTT
pipe = r.pipeline()
for i in range(1000):
    pipe.set(f'key:{i}', f'value:{i}')
    pipe.expire(f'key:{i}', 3600)
pipe.execute()  # 1 次网络往返完成 1000 次操作
```

## 备份与恢复

```bash
# 创建手动快照
aws elasticache create-snapshot \
  --replication-group-id prod-redis-cluster \
  --snapshot-name prod-redis-backup-20240115

# 自动快照（每日）
aws elasticache modify-replication-group \
  --replication-group-id prod-redis-cluster \
  --automatic-backup-retention-period 7

# 从快照恢复
aws elasticache restore-from-snapshot \
  --replication-group-id prod-redis-restored \
  --snapshot-name prod-redis-backup-20240115 \
  --cache-node-type cache.r6g.large
```

## 常见问题

**Q: 连接数突增导致 OOM？**
A: 1) 检查客户端是否正确关闭连接（连接池泄漏）；2) 设置 `timeout` 参数限制空闲连接；3) 确认没有大量 `DEBUG SEGFAULT` 等高消耗命令；4) 升级节点规格。

**Q: 缓存雪崩？**
A: 1) 对过期时间加随机偏移（` TTL = base + rand(0, 300)`）；2) 使用 `SETEX` 时不设置统一过期时间；3) 高可用架构 + 熔断降级。

**Q: 数据持久化影响性能？**
A: ElastiCache RDB 快照在后台执行，AOF 追加写对性能影响极小（< 5%）。如对延迟极敏感，可关闭持久化（纯缓存场景），但需接受故障数据丢失风险。
""",

    # ═══════════════════════════════════════════════════════
    # AWS MQ 消息队列
    # ═══════════════════════════════════════════════════════
    "mq": """
# AWS MQ 消息队列

## 概述

Amazon MQ 是 Apache ActiveMQ 和 RabbitMQ 的托管式消息代理服务，提供高可用的消息队列和发布/订阅功能。相比自建消息代理，Amazon MQ 免除了运维负担，支持单可用区和多可用区部署模式，兼容现有 RabbitMQ 和 ActiveMQ 客户端。

**核心特性：**

- 全托管式 ActiveMQ 和 RabbitMQ
- 多可用区部署（高可用，故障自动切换）
- 与 IAM、VPC、私有链接深度集成
- 支持强加密（静态 + 传输）
- 兼容 JMS 1.1/2.0、AMQP 1.0、MQTT、WebSocket
- 监控指标深度集成 CloudWatch

## 部署模式对比

| 特性 | 单实例（单 AZ） | 备用实例（多 AZ） |
|------|----------------|-----------------|
| 部署 | 1 个代理节点 | 1 主 + 1 备用跨 AZ |
| 高可用 | 无自动故障切换 | 自动故障切换（RTO < 30s） |
| 价格 | 较低 | 约 2x 单实例 |
| 适用 | 开发测试、非关键业务 | 生产环境 |

### ActiveMQ vs RabbitMQ 选择

| 特性 | ActiveMQ Classic | RabbitMQ |
|------|-----------------|----------|
| 协议 | AMQP 1.0, JMS, MQTT, OpenWire | AMQP 0-9-1, STOMP, MQTT, HTTP |
| 多租户 | 虚拟目的地 | 虚拟主机（vhost） |
| 集群 | 被动主从（Replicated LevelDB） | 主动集群（Quorum Queue） |
| 管理界面 | Web Console | Web UI + CLI |
| 消息堆积 | 一般 | 优秀（Lazy Queue） |
| 推荐场景 | 企业集成（ESB）、JMS 老应用 | 微服务、云原生应用 |

## 创建 ActiveMQ 代理

### Console 创建步骤

1. 打开 Amazon MQ 控制台 → 选择 **ActiveMQ** 引擎
2. 选择代理引擎版本（推荐 5.17.6 或 5.18）
3. 选择部署模式：**备用实例**（生产）或 **单实例**（测试）
4. 选择实例类型（`mq.m5.large` 起）
5. 配置 VPC、子网、安全组
6. 开启**公开访问**（仅测试用）或保持私有
7. 配置用户名/密码
8. 确认后创建（约 15 分钟）

### AWS CLI 创建

```bash
# 创建 ActiveMQ 代理（多 AZ 高可用）
aws mq create-broker \
  --broker-name prod-activemq \
  --broker-version "5.17.6" \
  --engine-type ActiveMQ \
  --engine-version "5.17.6" \
  --host-instance-type mq.m5.large \
  --deployment-mode ACTIVE_STANDBY_MULTI_AZ \
  --subnet-ids subnet-0abcd1234efgh5678 subnet-0ijkl9012mnop3456 \
  --security-groups sg-0abcd1234efgh5678 \
  --maintenance-window-start-time "dayOfWeek=MONDAY,timeOfDay=04:00,timeZone=UTC" \
  --logs "general=true" \
  --publicly-accessible \
  --authentication-strategy simple \
  --ldap metadata \
    "SystemUsername=cn=admin,dc=example,dc=com" \
    "SystemPassword=YourSecurePassword123!" \
    "ServiceUsername=admin" \
    "ServicePassword=YourSecurePassword123!" \
  --output json

# 创建 RabbitMQ 代理
aws mq create-broker \
  --broker-name prod-rabbitmq \
  --broker-version "3.12.13" \
  --engine-type RabbitMQ \
  --engine-version "3.12.13" \
  --host-instance-type mq.m5.large \
  --deployment-mode ACTIVE_STANDBY_MULTI_AZ \
  --rabbitmq-cluster-configuration '{"InstanceType":"mq.m5.large","Principal":"arn:aws:iam::123456789012:role/RabbitMQRole","Users":[{"Password":"YourSecurePassword123!","Username":"admin"},{"Password":"UserPassword456!","Username":"appuser"}]}' \
  --subnet-ids subnet-0abcd1234efgh5678 subnet-0ijkl9012mnop3456 \
  --security-groups sg-0abcd1234efgh5678 \
  --publicly-accessible \
  --output json
```

## ActiveMQ 使用

### 连接 ActiveMQ

```python
from qpid_interop import qpid
import stomp
import json

# STOMP 连接（推荐，跨语言）
conn = stomp.Connection([('b-xxxxxxx-1.activemq.us-east-1.amazonaws.com', 61614)])
conn.connect('admin', 'YourSecurePassword123!', wait=True, headers={'client-id': 'app-01'})

# JMS 连接（Java 专用）
from javax.jms import Session, TextMessage
from org.apache.activemq import ActiveMQConnectionFactory

factory = ActiveMQConnectionFactory(
    'failover:(ssl://b-xxxxxxx-1.activemq.us-east-1.amazonaws.com:61617,ssl://b-xxxxxxx-2.activemq.us-east-1.amazonaws.com:61617)?randomize=false'
)
```

### 队列操作

```python
import stomp

class MyListener(stomp.ConnectionListener):
    def on_message(self, frame):
        print(f"收到消息: {frame.body}")
        headers = frame.headers
        msg_id = headers.get('message-id')
        # 手动 ACK
        conn.ack(msg_id, subscription=headers.get('subscription'))

conn = stomp.Connection([('b-xxxxxxx-1.activemq.us-east-1.amazonaws.com', 61614)])
conn.set_listener('', MyListener())
conn.connect('admin', 'YourSecurePassword123!')
conn.subscribe(destination='/queue/orders', id='sub-1', ack='client-individual')

# 发送消息
conn.send(body=json.dumps({'order_id': '12345', 'amount': 199.00}),
          destination='/queue/orders',
          persistent='true',
          headers={'content-type': 'application/json'})

conn.disconnect()
```

### 发布/订阅（Topic）

```python
# 发布者
conn.send(body=json.dumps({'event': 'user.created', 'user_id': 1000}),
          destination='/topic/app-events',
          persistent='true')

# 订阅者（ durable subscriber）
conn.subscribe(destination='/topic/app-events', id='sub-app-01', ack='auto')
```

### 死信队列（DLQ）配置

默认情况下，ActiveMQ 会将消费失败的消息发送到 `ActiveMQ.DLQ`。建议为每个业务队列配置独立的 DLQ：

```xml
<!-- activemq.xml 高级配置 -->
<destinationPolicy>
  <policyMap>
    <policyEntries>
      <policyEntry queue="orders">
        <deadLetterStrategy>
          <individualDeadLetterQueue queuePrefix="DLQ." useQueueForQueueMessages="true"/>
        </deadLetterStrategy>
      </policyEntry>
    </policyEntries>
  </policyMap>
</destinationPolicy>
```

## RabbitMQ 使用

### 连接 RabbitMQ

```python
import pika
import json

# AMQP 连接（SSL）
credentials = pika.PlainCredentials('admin', 'YourSecurePassword123!')
ssl_options = pika.SSLOptions(
    context=ssl.create_default_context(),
    server_hostname='b-xxxxxxx-1.rabbitmq.us-east-1.amazonaws.com'
)

params = pika.ConnectionParameters(
    host='b-xxxxxxx-1.rabbitmq.us-east-1.amazonaws.com',
    port=5671,
    credentials=credentials,
    ssl=ssl_options,
    heartbeat=60,
    blocked_connection_timeout=300
)

connection = pika.BlockingConnection(params)
channel = connection.channel()
```

### 队列操作

```python
# 声明队列
channel.queue_declare(queue='orders', durable=True,
                      arguments={'x-message-ttl': 86400000})  # 24h TTL

# 发布消息
channel.basic_publish(
    exchange='',
    routing_key='orders',
    body=json.dumps({'order_id': '12345', 'amount': 199.00}),
    properties=pika.BasicProperties(
        delivery_mode=2,  # 持久化
        content_type='application/json',
        expiration='86400000'  # 24h
    )
)

# 消费消息
def callback(ch, method, properties, body):
    order = json.loads(body)
    print(f"处理订单: {order}")
    ch.basic_ack(delivery_tag=method.delivery_tag)

channel.basic_qos(prefetch_count=10)
channel.basic_consume(queue='orders', on_message_callback=callback, auto_ack=False)
channel.start_consuming()
```

### 交换机与路由

```python
# 声明交换机
channel.exchange_declare(exchange='app.events', exchange_type='topic', durable=True)

# 绑定队列到交换机
channel.queue_bind(exchange='app.events', queue='orders', routing_key='order.*')
channel.queue_bind(exchange='app.events', queue='notifications', routing_key='user.*')

# 发布到交换机
channel.basic_publish(
    exchange='app.events',
    routing_key='order.created',
    body=json.dumps({'event': 'order.created', 'data': {...}})
)
```

## 高可用与故障切换

### ActiveMQ 自动故障切换

```python
import stomp

# 故障切换连接字符串（两个 AZ 的 broker 均填入）
brokers = [
    ('b-xxxxxxx-1.activemq.us-east-1.amazonaws.com', 61614),
    ('b-xxxxxxx-2.activemq.us-east-1.amazonaws.com', 61614)
]
conn = stomp.Connection(brokers)
conn.connect('admin', 'YourSecurePassword123!', wait=True)
```

### RabbitMQ 高可用

RabbitMQ ActiveMQ 风格集群在 Amazon MQ 中自动配置：
- 主节点故障时，备用节点自动接管
- 客户端需在连接字符串中配置所有节点
- 队列默认镜像到所有节点（`ha-mode: all`）

```python
# RabbitMQ 连接多个节点实现故障切换
params = pika.ConnectionParameters(
    host='b-xxxxxxx-1.rabbitmq.us-east-1.amazonaws.com',
    port=5671,
    # 如果第一个节点失败，pika 会尝试连接第二个节点
    connection_attempts=3,
    retry_delay=5
)
```

## 监控指标

### CloudWatch 关键指标

| 指标 | 说明 | 告警阈值建议 |
|------|------|-------------|
| `ConsumerCount` | 消费者数量 | 骤降为 0 需关注 |
| `MessageCount` | 队列消息数 | 持续堆积需处理 |
| `ProducerCount` | 生产者数量 | 骤降可能影响生产 |
| `EnqueueCount` | 入队消息数 | 监控流量 |
| `DequeueCount` | 出队消息数 | 与入队比判断堆积 |
| `ExpiredCount` | TTL 过期消息数 | 大量过期需检查消费 |
| `MemoryUsage` | 内存使用率 | > 80% 告警 |
| `DiskUsage` | 磁盘使用率 | > 70% 告警 |

```bash
# 设置消息堆积告警
aws cloudwatch put-metric-alarm \
  --alarm-name prod-mq-queue-depth-high \
  --alarm-description "ActiveMQ 队列消息堆积超过 1000" \
  --metric-name MessageCount \
  --namespace AWS/AmazonMQ \
  --statistic Maximum \
  --period 300 \
  --evaluation-periods 2 \
  --threshold 1000 \
  --comparison-operator GreaterThanThreshold \
  --dimensions "Name=Broker,Value=prod-activemq,Name=Queue,Value=orders" \
  --alarm-actions arn:aws:sns:us-east-1:123456789012:ops-alerts
```

### 日志监控

```bash
# 查看代理日志
aws mq list-broker-instance-options \
  --broker prod-activemq

# 通过 CloudWatch Logs 查看
aws logs tail /aws/amazonmq/prod-activemq/general --follow
```

## 安全配置

### 安全组配置

| 方向 | 协议 | 端口 | 来源 |
|------|------|------|------|
| 入站 | TCP | 61617（ActiveMQ OpenWire/AMQP SSL） | 应用服务器 SG |
| 入站 | TCP | 5671（RabbitMQ AMQP SSL） | 应用服务器 SG |
| 入站 | TCP | 8883（MQTT） | IoT 设备 SG |
| 入站 | TCP | 8162（Web Console） | 运维 VPN |

### IAM 策略（RabbitMQ）

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["mq:GetConnection*", "mq:DescribeBroker"],
      "Resource": "arn:aws:mq:us-east-1:123456789012:broker:prod-rabbitmq:*"
    }
  ]
}
```

## 迁移与运维

### 从自建 ActiveMQ 迁移

1. 使用 Apache Camel 或 Spring Boot + Spring JMS 编写迁移程序
2. 双写期：新旧系统同时写入，验证数据一致性
3. 灰度切换消费者到 Amazon MQ
4. 确认消费无遗漏后停止旧系统

### 维护窗口操作

```bash
# 重启代理（滚动重启，零 downtime）
aws mq reboot-broker \
  --broker-id prod-activemq

# 增加代理实例类型（需重启）
aws mq update-broker \
  --broker-id prod-activemq \
  --host-instance-type mq.m5.xlarge
```

## 常见问题

**Q: ActiveMQ 连接经常断开？**
A: 1) 检查安全组是否允许所有相关端口；2) 心跳设置不当导致防火墙断连（`transport.heartRate`）；3) 连接超时设置过短（建议 30s+）；4) 确认使用 SSL 端口（61617）而非普通端口（61616）。

**Q: 消息丢失？**
A: 1) 生产者端：使用事务会话（`Session.SESSION_TRANSACTED`）或开启 publisher confirms；2) 持久化消息：确保 `persistent=true`；3) 消费者端：使用手动 ACK，消息处理成功后再 ACK；4) 死信队列监控，排查被丢弃的消息。

**Q: RabbitMQ 队列消息堆积？**
A: 1) 消费者不足或处理慢，增加消费者实例；2) 消费者异常未正常 ACK，消息被 requeue；3) 检查 `prefetch_count` 是否设置过小；4) 查看 RabbitMQ Management UI 确认消费者状态。
""",

}

# 页面元信息
PAGE_META = {
    "rds": {
        "title": "AWS RDS 数据库",
        "description": "Amazon RDS MySQL/PostgreSQL 托管数据库的部署、高可用配置、备份恢复与性能优化指南",
        "output_path": "docs/clouddb/rds.html",
        "current_path": "/docs/clouddb/rds.html",
    },
    "redis": {
        "title": "AWS ElastiCache Redis",
        "description": "Amazon ElastiCache Redis 集群配置、数据结构操作、高可用与性能优化实践",
        "output_path": "docs/clouddb/redis.html",
        "current_path": "/docs/clouddb/redis.html",
    },
    "mq": {
        "title": "AWS MQ 消息队列",
        "description": "Amazon MQ ActiveMQ/RabbitMQ 托管消息代理的部署、队列操作、高可用与监控指南",
        "output_path": "docs/clouddb/mq.html",
        "current_path": "/docs/clouddb/mq.html",
    },
}
