#!/usr/bin/env python3
"""
运行测试脚本
用于快速测试插件功能
"""

import sys
import os
from pathlib import Path

# 添加当前目录到路径
sys.path.insert(0, str(Path(__file__).parent))

# 运行pytest
if __name__ == "__main__":
    try:
        import pytest
        # 运行测试
        exit_code = pytest.main([__file__.replace("run_tests.py", "test_vote_plugin.py"), "-v", "--tb=short"])
        sys.exit(exit_code)
    except ImportError:
        print("错误：未安装pytest，请先安装：")
        print("  pip install pytest")
        sys.exit(1)

