#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
高并发、高可用、高性能网络架构图生成器
"""

from diagrams import Diagram, Cluster, Edge
from diagrams.onprem.network import Nginx
from diagrams.onprem.inmemory import Redis
from diagrams.onprem.database import PostgreSQL, MongoDB
from diagrams.onprem.queue import Kafka
from diagrams.onprem.monitoring import Prometheus, Grafana
from diagrams.onprem.container import Docker
from diagrams.aws.network import ELB, CloudFront
from diagrams.aws.compute import EC2
from diagrams.aws.database import RDS, ElastiCache
from diagrams.aws.storage import S3
from diagrams.generic.device import Mobile, Tablet
from diagrams.generic.os import Ubuntu
from diagrams.programming.framework import React, Spring
from diagrams.onprem.client import Users

# 设置图表属性
graph_attr = {
    "fontsize": "14",
    "bgcolor": "white",
    "pad": "0.5",
}

with Diagram("高并发高可用高性能网络架构", 
             filename="network_architecture", 
             show=False, 
             direction="TB",
             graph_attr=graph_attr):
    
    # 用户层
    users = Users("用户访问")
    
    # CDN层
    with Cluster("CDN内容分发网络"):
        cdn = CloudFront("CloudFront CDN")
    
    # 负载均衡层
    with Cluster("负载均衡层 (高可用)"):
        lb_master = ELB("主负载均衡器")
        lb_slave = ELB("备用负载均衡器")
        lb = [lb_master, lb_slave]
    
    # 接入层 - Nginx集群
    with Cluster("接入层 - Nginx集群"):
        nginx_servers = [
            Nginx("Nginx-1"),
            Nginx("Nginx-2"),
            Nginx("Nginx-3"),
            Nginx("Nginx-4")
        ]
    
    # 应用服务层
    with Cluster("应用服务层 (微服务架构)"):
        with Cluster("用户服务"):
            user_svc = [
                Spring("User-Service-1"),
                Spring("User-Service-2")
            ]
        
        with Cluster("订单服务"):
            order_svc = [
                Spring("Order-Service-1"),
                Spring("Order-Service-2")
            ]
        
        with Cluster("商品服务"):
            product_svc = [
                Spring("Product-Service-1"),
                Spring("Product-Service-2")
            ]
    
    # 缓存层
    with Cluster("分布式缓存层 (Redis集群)"):
        cache_master = Redis("Redis-Master")
        cache_slaves = [
            Redis("Redis-Slave-1"),
            Redis("Redis-Slave-2")
        ]
        cache_sentinel = Redis("Redis-Sentinel")
    
    # 消息队列
    with Cluster("消息队列 (异步处理)"):
        mq = [
            Kafka("Kafka-1"),
            Kafka("Kafka-2"),
            Kafka("Kafka-3")
        ]
    
    # 数据库层
    with Cluster("数据库层 (读写分离)"):
        with Cluster("主库"):
            db_master = PostgreSQL("PostgreSQL-Master")
        
        with Cluster("从库 (读负载均衡)"):
            db_slaves = [
                PostgreSQL("PG-Slave-1"),
                PostgreSQL("PG-Slave-2"),
                PostgreSQL("PG-Slave-3")
            ]
    
    # 对象存储
    with Cluster("对象存储"):
        storage = S3("S3对象存储")
    
    # 监控系统
    with Cluster("监控告警系统"):
        prometheus = Prometheus("Prometheus")
        grafana = Grafana("Grafana")
    
    # 连接关系
    users >> Edge(color="darkgreen", style="bold") >> cdn
    cdn >> Edge(color="darkgreen") >> lb
    
    # 负载均衡到Nginx
    lb_master >> Edge(color="blue") >> nginx_servers
    lb_master - Edge(color="red", style="dashed", label="主备") - lb_slave
    
    # Nginx到应用服务
    for nginx in nginx_servers:
        for svc in user_svc:
            nginx >> Edge(color="blue") >> svc
        for svc in order_svc:
            nginx >> Edge(color="blue") >> svc
        for svc in product_svc:
            nginx >> Edge(color="blue") >> svc
    
    # 应用服务到缓存
    for svc in user_svc:
        svc >> Edge(color="orange", label="缓存") >> cache_master
    for svc in order_svc:
        svc >> Edge(color="orange", label="缓存") >> cache_master
    for svc in product_svc:
        svc >> Edge(color="orange", label="缓存") >> cache_master
    
    # 缓存主从复制
    for slave in cache_slaves:
        cache_master >> Edge(color="red", label="同步") >> slave
    cache_sentinel >> Edge(color="purple", style="dashed", label="监控") >> cache_master
    for slave in cache_slaves:
        cache_sentinel >> Edge(color="purple", style="dashed") >> slave
    
    # 应用服务到数据库
    for svc in user_svc:
        svc >> Edge(color="brown", label="写") >> db_master
    for svc in order_svc:
        svc >> Edge(color="brown", label="写") >> db_master
    for svc in product_svc:
        svc >> Edge(color="brown", label="写") >> db_master
    
    for svc in user_svc:
        for slave in db_slaves:
            svc >> Edge(color="green", label="读") >> slave
    for svc in order_svc:
        for slave in db_slaves:
            svc >> Edge(color="green", label="读") >> slave
    for svc in product_svc:
        for slave in db_slaves:
            svc >> Edge(color="green", label="读") >> slave
    
    # 数据库主从复制
    for slave in db_slaves:
        db_master >> Edge(color="red", label="主从", style="bold") >> slave
    
    # 消息队列
    for kafka in mq:
        for svc in order_svc:
            svc >> Edge(color="purple", label="消息") >> kafka
    
    # 对象存储
    for svc in product_svc:
        svc >> Edge(color="gray", label="文件") >> storage
    cdn >> Edge(color="gray", style="dashed", label="回源") >> storage
    
    # 监控
    for nginx in nginx_servers:
        prometheus >> Edge(color="darkblue", style="dotted") >> nginx
    for svc in user_svc:
        prometheus >> Edge(color="darkblue", style="dotted") >> svc
    prometheus >> Edge(color="darkblue", style="dotted") >> cache_master
    prometheus >> Edge(color="darkblue", style="dotted") >> db_master
    grafana >> Edge(color="darkblue") >> prometheus

print("架构图生成成功！文件保存为: network_architecture.png")
