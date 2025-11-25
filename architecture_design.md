# 高并发、高可用、高性能 (三高) 系统架构设计

本文档包含一个基于 Mermaid 的系统架构图，以及对各个组件如何实现“三高”目标的详细说明。

## 架构概览

```mermaid
graph TD
    %% 定义样式
    classDef user fill:#f9f,stroke:#333,stroke-width:2px;
    classDef lb fill:#ff9,stroke:#333,stroke-width:2px;
    classDef service fill:#9f9,stroke:#333,stroke-width:2px;
    classDef cache fill:#9ff,stroke:#333,stroke-width:2px;
    classDef db fill:#f99,stroke:#333,stroke-width:2px;
    classDef mq fill:#ccf,stroke:#333,stroke-width:2px;

    User((用户 / 客户端)):::user
    
    subgraph Entry_Layer [入口层 - 流量接入与分发]
        DNS[DNS 轮询 / GeoDNS]:::lb
        CDN[CDN 内容分发网络]:::cache
        LVS[L4 负载均衡 (LVS/F5) - VIP]:::lb
    end

    subgraph Gateway_Layer [网关层 - 限流/鉴权/路由]
        Nginx[L7 负载均衡集群 (Nginx/OpenResty)]:::lb
        APIGW[API 网关集群 (Spring Cloud Gateway / Kong)]:::lb
    end

    subgraph Service_Layer [服务层 - 微服务/无状态]
        direction TB
        SvcA[业务服务 A 集群]:::service
        SvcB[业务服务 B 集群]:::service
        SvcC[业务服务 C 集群]:::service
        Registry[注册中心 & 配置中心]:::service
    end

    subgraph Cache_Layer [缓存层 - 高并发读]
        Redis_Sentinel[Redis 哨兵/集群]:::cache
        LocalCache[本地缓存 (Guava/Caffeine)]:::cache
    end

    subgraph Async_Layer [异步削峰层 - 高并发写]
        Kafka[消息队列 (Kafka/RocketMQ)]:::mq
        Consumer[消息消费者集群]:::service
    end

    subgraph Data_Layer [数据持久层 - 高可用/一致性]
        MySQL_Master[(MySQL 主库)]:::db
        MySQL_Slave[(MySQL 从库集群)]:::db
        ES[ElasticSearch (搜索/统计)]:::db
    end

    %% 链路连接
    User --> DNS
    DNS --> CDN
    DNS --> LVS
    CDN -.-> LVS
    LVS --> Nginx
    Nginx --> APIGW
    
    APIGW --> SvcA
    APIGW --> SvcB
    APIGW --> SvcC
    
    %% 服务交互
    SvcA <--> Registry
    SvcA --> Redis_Sentinel
    SvcA --> LocalCache
    SvcA --> Kafka
    
    %% 异步处理
    Kafka --> Consumer
    Consumer --> MySQL_Master
    
    %% 数据读写
    SvcB --> MySQL_Slave
    MySQL_Master -.->|Binlog 同步| MySQL_Slave
    
    SvcC --> ES
```

## 架构核心设计说明

### 1. 高并发 (High Concurrency) 实现策略
*   **多级缓存**: 
    *   **浏览器/APP缓存**: 减少网络请求。
    *   **CDN**: 将静态资源分发到离用户最近的节点，分担源站压力。
    *   **本地缓存 (Local Cache)**: 应用进程内缓存，速度最快，解决热点 Key 问题。
    *   **分布式缓存 (Redis)**: 承载绝大部分读流量，保护数据库。
*   **异步削峰**: 
    *   使用 **消息队列 (Kafka/RocketMQ)** 将同步写入改为异步处理，平滑突发流量，解耦业务逻辑。
*   **读写分离**: 
    *   主库处理写请求，多个从库处理读请求，通过扩展从库线性提升读性能。

### 2. 高可用 (High Availability) 实现策略
*   **冗余部署 (Cluster)**: 
    *   所有组件（网关、服务、数据库、缓存）均采用集群部署，无单点故障。
*   **负载均衡 (Load Balance)**:
    *   利用 LVS + Nginx 多级负载均衡，自动剔除故障节点。
*   **故障转移 (Failover)**:
    *   数据库采用主从架构（如 MHA 或 Orchestrator），主库宕机自动切换。
    *   Redis 采用 Sentinel 或 Cluster 模式实现自动选主。
*   **熔断与降级**:
    *   网关层和服务层引入 Sentinel 或 Hystrix，当下游服务不可用时快速失败，防止雪崩效应。

### 3. 高性能 (High Performance) 实现策略
*   **无状态设计**: 业务服务不存储会话状态，可由 K8s 弹性伸缩 (HPA)。
*   **数据库优化**:
    *   分库分表 (Sharding) 解决单表数据量过大问题。
    *   索引优化。
*   **专用搜索引擎**: 复杂查询和聚合分析走 ElasticSearch，不占用核心交易库资源。
