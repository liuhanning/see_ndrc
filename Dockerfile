FROM python:3.11-slim

WORKDIR /app

# 安装依赖
COPY pyproject.toml .
RUN pip install --no-cache-dir -e .

# 复制代码
COPY src/ ./src/
COPY config/ ./config/

# 创建目录
RUN mkdir -p logs data

# 设置环境变量
ENV PYTHONPATH=/app
ENV TZ=Asia/Shanghai

# 健康检查
HEALTHCHECK --interval=1h --timeout=30s --start-period=5s --retries=3 \
    CMD python -c "from src.scheduler.jobs import PolicyScheduler; print('OK')" || exit 1

# 运行
CMD ["python", "-m", "src.scheduler.jobs"]
