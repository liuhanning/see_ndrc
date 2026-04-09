#!/bin/bash

# 政策监控系统 - 运行脚本

set -e

echo "======================================"
echo "政策实时监控系统"
echo "======================================"

# 检查配置文件
if [ ! -f "config/config.yaml" ]; then
    echo "配置文件不存在，从示例创建..."
    cp config/config.example.yaml config/config.yaml
    echo "请编辑 config/config.yaml 配置参数"
fi

if [ ! -f "config/secrets.yaml" ]; then
    echo "敏感配置文件不存在，从示例创建..."
    cp config/secrets.example.yaml config/secrets.yaml
    echo "请编辑 config/secrets.yaml 配置飞书 Webhook"
fi

# 选择运行模式
case "${1:-run}" in
    "run")
        echo "运行模式：定时调度"
        python main.py
        ;;
    "once")
        echo "运行模式：单次执行"
        python main.py --once
        ;;
    "dev")
        echo "运行模式：开发环境"
        python -m src.scheduler.jobs --once
        ;;
    "docker")
        echo "运行模式：Docker"
        docker-compose up -d
        ;;
    "logs")
        echo "查看日志"
        docker-compose logs -f
        ;;
    *)
        echo "用法：$0 {run|once|dev|docker|logs}"
        exit 1
        ;;
esac
