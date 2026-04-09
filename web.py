"""Web 服务入口"""
import sys
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent))

import uvicorn

def main():
    """启动 Web 服务"""
    uvicorn.run(
        "src.web.app:app",
        host="0.0.0.0",
        port=8080,
        reload=True,
        log_level="info"
    )

if __name__ == "__main__":
    main()
