#!/usr/bin/env python3
"""
简单测试脚本
不依赖pytest，可以直接运行测试插件功能
"""

import os
import sys
import tempfile
import time
from pathlib import Path

# 添加当前目录到路径
sys.path.insert(0, str(Path(__file__).parent))

# 导入插件模块
from database import Database
from command_parser import CommandParser
from formatter import MessageFormatter


class TestRunner:
    """简单的测试运行器"""
    
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.errors = []
    
    def run_test(self, test_name, test_func):
        """运行单个测试"""
        try:
            # 添加小延迟避免数据库锁定
            time.sleep(0.01)
            test_func()
            self.passed += 1
            print(f"✅ {test_name}")
            return True
        except AssertionError as e:
            self.failed += 1
            self.errors.append((test_name, str(e)))
            print(f"❌ {test_name}: {e}")
            return False
        except Exception as e:
            self.failed += 1
            error_msg = str(e)
            # 如果是数据库锁定错误，提供更友好的提示
            if "database is locked" in error_msg:
                error_msg = "数据库锁定（可能是并发访问问题）"
            self.errors.append((test_name, f"异常: {error_msg}"))
            print(f"❌ {test_name}: {error_msg}")
            # 只在非数据库锁定错误时打印完整堆栈
            if "database is locked" not in str(e):
                import traceback
                traceback.print_exc()
            return False
    
    def print_summary(self):
        """打印测试总结"""
        total = self.passed + self.failed
        print("\n" + "=" * 50)
        print(f"测试总结: {self.passed} 通过, {self.failed} 失败, 总计 {total}")
        print("=" * 50)
        
        if self.errors:
            print("\n失败的测试:")
            for name, error in self.errors:
                print(f"  - {name}: {error}")


# 创建测试运行器
runner = TestRunner()

# 为每个测试组创建独立的临时数据库
def create_test_db():
    """创建测试数据库"""
    temp_db_file = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
    temp_db_path = temp_db_file.name
    temp_db_file.close()
    return Database(db_path=temp_db_path), temp_db_path

# 主测试数据库（用于某些测试）
temp_db_file = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
temp_db_path = temp_db_file.name
temp_db_file.close()

try:
    db = Database(db_path=temp_db_path)
    
    print("=" * 50)
    print("投票插件功能测试")
    print("=" * 50 + "\n")
    
    # ========== 数据库测试 ==========
    print("【数据库功能测试】")
    
    def test_db_init():
        assert db is not None
        assert os.path.exists(db.db_path)
    
    def test_create_topic():
        # 使用独立的群ID避免干扰
        group_id = "000000000"
        user_id = "987654321"
        topic_id = db.generate_topic_id(group_id)
        success = db.create_topic(topic_id, group_id, user_id, "测试主题")
        assert success is True
        
        topic = db.get_topic(topic_id, group_id)
        assert topic is not None
        assert topic['title'] == "测试主题"
        assert topic['status'] == "征集中"
    
    def test_generate_topic_id():
        # 使用独立的数据库和群ID避免干扰
        test_db, test_db_path = create_test_db()
        try:
            group_id = "111111111"
            topic_id1 = test_db.generate_topic_id(group_id)
            assert topic_id1 == "T001"
            
            test_db.create_topic(topic_id1, group_id, "user1", "主题1")
            topic_id2 = test_db.generate_topic_id(group_id)
            assert topic_id2 == "T002"
        finally:
            if os.path.exists(test_db_path):
                os.remove(test_db_path)
    
    def test_add_option():
        # 使用独立的数据库避免干扰
        test_db, test_db_path = create_test_db()
        try:
            group_id = "444444444"
            user_id = "987654321"
            topic_id = test_db.generate_topic_id(group_id)
            test_db.create_topic(topic_id, group_id, user_id, "测试主题")
            
            success, option_num = test_db.add_option(topic_id, "选项1", user_id)
            assert success is True
            assert option_num == 1
            
            success, option_num = test_db.add_option(topic_id, "选项2", user_id)
            assert success is True
            assert option_num == 2
            
            options = test_db.list_options(topic_id)
            assert len(options) == 2
        finally:
            if os.path.exists(test_db_path):
                os.remove(test_db_path)
    
    def test_duplicate_option():
        # 使用独立的数据库避免干扰
        test_db, test_db_path = create_test_db()
        try:
            group_id = "555555555"
            user_id = "987654321"
            topic_id = test_db.generate_topic_id(group_id)
            test_db.create_topic(topic_id, group_id, user_id, "测试主题")
            
            success1, _ = test_db.add_option(topic_id, "选项1", user_id)
            assert success1 is True
            
            success2, _ = test_db.add_option(topic_id, "选项1", user_id)
            assert success2 is False
        finally:
            if os.path.exists(test_db_path):
                os.remove(test_db_path)
    
    def test_list_topics():
        # 使用独立的数据库避免干扰
        test_db, test_db_path = create_test_db()
        try:
            group_id = "222222222"
            user_id = "987654321"
            
            topic_id1 = test_db.generate_topic_id(group_id)
            test_db.create_topic(topic_id1, group_id, user_id, "主题1")
            
            topic_id2 = test_db.generate_topic_id(group_id)
            test_db.create_topic(topic_id2, group_id, user_id, "主题2")
            
            topics = test_db.list_topics(group_id)
            assert len(topics) == 2
        finally:
            if os.path.exists(test_db_path):
                os.remove(test_db_path)
    
    def test_get_collecting_topic():
        # 使用独立的数据库避免干扰
        test_db, test_db_path = create_test_db()
        try:
            group_id = "333333333"
            user_id = "987654321"
            topic_id = test_db.generate_topic_id(group_id)
            test_db.create_topic(topic_id, group_id, user_id, "测试主题")
            
            topic = test_db.get_collecting_topic(group_id)
            assert topic is not None
            assert topic['topic_id'] == topic_id
        finally:
            if os.path.exists(test_db_path):
                os.remove(test_db_path)
    
    # 运行数据库测试
    runner.run_test("数据库初始化", test_db_init)
    runner.run_test("创建主题", test_create_topic)
    runner.run_test("生成主题ID", test_generate_topic_id)
    runner.run_test("添加选项", test_add_option)
    runner.run_test("重复选项检查", test_duplicate_option)
    runner.run_test("列出主题", test_list_topics)
    runner.run_test("获取征集中的主题", test_get_collecting_topic)
    
    print()
    
    # ========== 命令解析测试 ==========
    print("【命令解析测试】")
    
    parser = CommandParser()
    
    def test_parse_topic_add():
        result = parser.parse_command("/投票主题 添加 周末去哪里玩？")
        assert result is not None
        cmd_type, args = result
        assert cmd_type == "主题_添加"
        assert args == ["周末去哪里玩？"]
    
    def test_parse_topic_view():
        result = parser.parse_command("/投票主题 查看 T001")
        assert result is not None
        cmd_type, args = result
        assert cmd_type == "主题_查看"
        assert args == ["T001"]
        
        result = parser.parse_command("/投票主题 查看")
        assert result is not None
        cmd_type, args = result
        assert cmd_type == "主题_查看"
        assert args == []
    
    def test_parse_option_add():
        result = parser.parse_command("/投票选项 添加 T001 去公园")
        assert result is not None
        cmd_type, args = result
        assert cmd_type == "选项_添加"
        assert args == ["T001", "去公园"]
        
        result = parser.parse_command("/投票选项 添加 去公园")
        assert result is not None
        cmd_type, args = result
        assert cmd_type == "选项_添加"
        assert args == ["去公园"]
    
    def test_parse_help():
        result = parser.parse_command("/投票 帮助")
        assert result is not None
        cmd_type, args = result
        assert cmd_type == "投票_帮助"
    
    def test_parse_invalid():
        result = parser.parse_command("普通消息")
        assert result is None
        
        result = parser.parse_command("/投票")
        assert result is None
    
    # 运行命令解析测试
    runner.run_test("解析主题添加命令", test_parse_topic_add)
    runner.run_test("解析主题查看命令", test_parse_topic_view)
    runner.run_test("解析选项添加命令", test_parse_option_add)
    runner.run_test("解析帮助命令", test_parse_help)
    runner.run_test("解析无效命令", test_parse_invalid)
    
    print()
    
    # ========== 消息格式化测试 ==========
    print("【消息格式化测试】")
    
    formatter = MessageFormatter()
    
    def test_format_topic_created():
        msg = formatter.format_topic_created("T001", "测试主题")
        assert "T001" in msg
        assert "测试主题" in msg
    
    def test_format_option_added():
        msg = formatter.format_option_added("选项1", 1, "T001")
        assert "选项1" in msg
        assert "T001" in msg
    
    def test_format_topic_detail():
        topic = {
            'topic_id': 'T001',
            'title': '测试主题',
            'status': '征集中',
            'create_time': '2024-01-01 12:00:00'
        }
        msg = formatter.format_topic_detail(topic)
        assert "T001" in msg
        assert "测试主题" in msg
    
    def test_format_error():
        msg = formatter.format_error("测试错误")
        assert "测试错误" in msg
    
    # 运行格式化测试
    runner.run_test("格式化主题创建消息", test_format_topic_created)
    runner.run_test("格式化选项添加消息", test_format_option_added)
    runner.run_test("格式化主题详情", test_format_topic_detail)
    runner.run_test("格式化错误消息", test_format_error)
    
    print()
    
    # ========== 集成测试 ==========
    print("【集成测试】")
    
    def test_full_workflow():
        # 使用独立的数据库避免干扰
        test_db, test_db_path = create_test_db()
        try:
            group_id = "999999999"
            user_id = "888888888"
            
            # 创建主题
            topic_id = test_db.generate_topic_id(group_id)
            success = test_db.create_topic(topic_id, group_id, user_id, "周末去哪里玩？")
            assert success is True
            
            # 添加选项
            success, _ = test_db.add_option(topic_id, "去公园", user_id)
            assert success is True
            
            success, _ = test_db.add_option(topic_id, "去电影院", user_id)
            assert success is True
            
            # 查看主题
            topic = test_db.get_topic(topic_id, group_id)
            assert topic is not None
            assert topic['title'] == "周末去哪里玩？"
            
            # 查看选项
            options = test_db.list_options(topic_id)
            assert len(options) == 2
            assert options[0]['content'] == "去公园"
            assert options[1]['content'] == "去电影院"
        finally:
            if os.path.exists(test_db_path):
                os.remove(test_db_path)
    
    runner.run_test("完整工作流程", test_full_workflow)
    
    # 打印测试总结
    runner.print_summary()
    
    # 退出码
    if runner.failed > 0:
        sys.exit(1)
    else:
        sys.exit(0)

finally:
    # 清理临时数据库
    if os.path.exists(temp_db_path):
        os.remove(temp_db_path)
        print(f"\n已清理临时数据库: {temp_db_path}")

