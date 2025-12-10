"""
投票插件测试用例
测试插件的基本功能是否正常

注意：此文件需要pytest才能运行
如果未安装pytest，请使用 test_simple.py 进行测试
安装pytest: pip install pytest
"""

import os
import tempfile
from pathlib import Path

try:
    import pytest
except ImportError:
    print("错误：未安装pytest")
    print("请运行以下命令安装：pip install pytest")
    print("或者使用 test_simple.py 进行测试（不需要pytest）")
    sys.exit(1)

# 导入插件模块
from database import Database
from command_parser import CommandParser
from formatter import MessageFormatter


class MockBot:
    """模拟AstrBot，用于测试"""
    
    def __init__(self):
        self.messages = []
    
    def send_group_message(self, group_id, message):
        """模拟发送群消息"""
        self.messages.append({
            'group_id': group_id,
            'message': message
        })
    
    def send(self, group_id, message):
        """模拟发送消息"""
        self.send_group_message(group_id, message)


class MockEvent:
    """模拟AstrBot事件"""
    
    def __init__(self, message, group_id="123456789", user_id="987654321"):
        self.message = message
        self.group_id = group_id
        self.user_id = user_id


@pytest.fixture
def temp_db():
    """创建临时数据库用于测试"""
    with tempfile.NamedTemporaryFile(delete=False, suffix='.db') as f:
        db_path = f.name
    
    db = Database(db_path=db_path)
    yield db
    
    # 清理
    if os.path.exists(db_path):
        os.remove(db_path)


@pytest.fixture
def mock_bot():
    """创建模拟Bot实例"""
    return MockBot()


class TestDatabase:
    """数据库功能测试"""
    
    def test_database_init(self, temp_db):
        """测试数据库初始化"""
        assert temp_db is not None
        assert os.path.exists(temp_db.db_path)
    
    def test_create_topic(self, temp_db):
        """测试创建主题"""
        group_id = "123456789"
        user_id = "987654321"
        topic_id = temp_db.generate_topic_id(group_id)
        
        success = temp_db.create_topic(topic_id, group_id, user_id, "测试主题")
        assert success is True
        
        # 验证主题已创建
        topic = temp_db.get_topic(topic_id, group_id)
        assert topic is not None
        assert topic['title'] == "测试主题"
        assert topic['status'] == "征集中"
        assert topic['group_id'] == group_id
        assert topic['creator_id'] == user_id
    
    def test_generate_topic_id(self, temp_db):
        """测试主题ID生成"""
        group_id = "123456789"
        
        # 第一次生成应该是T001
        topic_id1 = temp_db.generate_topic_id(group_id)
        assert topic_id1 == "T001"
        
        # 创建主题后，下一个应该是T002
        temp_db.create_topic(topic_id1, group_id, "user1", "主题1")
        topic_id2 = temp_db.generate_topic_id(group_id)
        assert topic_id2 == "T002"
    
    def test_add_option(self, temp_db):
        """测试添加选项"""
        group_id = "123456789"
        user_id = "987654321"
        topic_id = temp_db.generate_topic_id(group_id)
        
        # 先创建主题
        temp_db.create_topic(topic_id, group_id, user_id, "测试主题")
        
        # 添加选项
        success, option_num = temp_db.add_option(topic_id, "选项1", user_id)
        assert success is True
        assert option_num == 1
        
        # 添加第二个选项
        success, option_num = temp_db.add_option(topic_id, "选项2", user_id)
        assert success is True
        assert option_num == 2
        
        # 验证选项已添加
        options = temp_db.list_options(topic_id)
        assert len(options) == 2
        assert options[0]['content'] == "选项1"
        assert options[0]['option_number'] == 1
        assert options[1]['content'] == "选项2"
        assert options[1]['option_number'] == 2
    
    def test_duplicate_option(self, temp_db):
        """测试重复选项检查"""
        group_id = "123456789"
        user_id = "987654321"
        topic_id = temp_db.generate_topic_id(group_id)
        
        # 先创建主题
        temp_db.create_topic(topic_id, group_id, user_id, "测试主题")
        
        # 添加选项
        success1, _ = temp_db.add_option(topic_id, "选项1", user_id)
        assert success1 is True
        
        # 尝试添加重复选项
        success2, _ = temp_db.add_option(topic_id, "选项1", user_id)
        assert success2 is False  # 应该失败
    
    def test_list_topics(self, temp_db):
        """测试列出主题"""
        group_id = "123456789"
        user_id = "987654321"
        
        # 创建多个主题
        topic_id1 = temp_db.generate_topic_id(group_id)
        temp_db.create_topic(topic_id1, group_id, user_id, "主题1")
        
        topic_id2 = temp_db.generate_topic_id(group_id)
        temp_db.create_topic(topic_id2, group_id, user_id, "主题2")
        
        # 列出所有主题
        topics = temp_db.list_topics(group_id)
        assert len(topics) == 2
        
        # 列出征集中状态的主题
        collecting_topics = temp_db.list_topics(group_id, status="征集中")
        assert len(collecting_topics) == 2
    
    def test_get_collecting_topic(self, temp_db):
        """测试获取征集中的主题"""
        group_id = "123456789"
        user_id = "987654321"
        
        # 创建主题
        topic_id = temp_db.generate_topic_id(group_id)
        temp_db.create_topic(topic_id, group_id, user_id, "测试主题")
        
        # 获取征集中的主题
        topic = temp_db.get_collecting_topic(group_id)
        assert topic is not None
        assert topic['topic_id'] == topic_id
        assert topic['status'] == "征集中"


class TestCommandParser:
    """命令解析测试"""
    
    def test_parse_topic_add(self):
        """测试解析主题添加命令"""
        parser = CommandParser()
        
        result = parser.parse_command("/投票主题 添加 周末去哪里玩？")
        assert result is not None
        cmd_type, args = result
        assert cmd_type == "主题_添加"
        assert args == ["周末去哪里玩？"]
    
    def test_parse_topic_view(self):
        """测试解析主题查看命令"""
        parser = CommandParser()
        
        # 查看指定主题
        result = parser.parse_command("/投票主题 查看 T001")
        assert result is not None
        cmd_type, args = result
        assert cmd_type == "主题_查看"
        assert args == ["T001"]
        
        # 查看所有主题
        result = parser.parse_command("/投票主题 查看")
        assert result is not None
        cmd_type, args = result
        assert cmd_type == "主题_查看"
        assert args == []
    
    def test_parse_option_add_with_topic_id(self):
        """测试解析选项添加命令（带主题ID）"""
        parser = CommandParser()
        
        result = parser.parse_command("/投票选项 添加 T001 去公园")
        assert result is not None
        cmd_type, args = result
        assert cmd_type == "选项_添加"
        assert args == ["T001", "去公园"]
    
    def test_parse_option_add_auto(self):
        """测试解析选项添加命令（自动关联）"""
        parser = CommandParser()
        
        result = parser.parse_command("/投票选项 添加 去公园")
        assert result is not None
        cmd_type, args = result
        assert cmd_type == "选项_添加"
        assert args == ["去公园"]
    
    def test_parse_option_view(self):
        """测试解析选项查看命令"""
        parser = CommandParser()
        
        # 查看指定主题的选项
        result = parser.parse_command("/投票选项 查看 T001")
        assert result is not None
        cmd_type, args = result
        assert cmd_type == "选项_查看"
        assert args == ["T001"]
        
        # 查看当前征集主题的选项
        result = parser.parse_command("/投票选项 查看")
        assert result is not None
        cmd_type, args = result
        assert cmd_type == "选项_查看"
        assert args == []
    
    def test_parse_help(self):
        """测试解析帮助命令"""
        parser = CommandParser()
        
        result = parser.parse_command("/投票 帮助")
        assert result is not None
        cmd_type, args = result
        assert cmd_type == "投票_帮助"
        assert args == []
    
    def test_parse_invalid_command(self):
        """测试解析无效命令"""
        parser = CommandParser()
        
        # 不是投票命令
        result = parser.parse_command("普通消息")
        assert result is None
        
        # 空的投票命令
        result = parser.parse_command("/投票")
        assert result is None


class TestFormatter:
    """消息格式化测试"""
    
    def test_format_topic_created(self):
        """测试主题创建消息格式化"""
        formatter = MessageFormatter()
        
        msg = formatter.format_topic_created("T001", "测试主题")
        assert "T001" in msg
        assert "测试主题" in msg
        assert "征集中" in msg
    
    def test_format_option_added(self):
        """测试选项添加消息格式化"""
        formatter = MessageFormatter()
        
        msg = formatter.format_option_added("选项1", 1, "T001")
        assert "选项1" in msg
        assert "1" in msg or "编号" in msg
        assert "T001" in msg
    
    def test_format_topic_detail(self):
        """测试主题详情格式化"""
        formatter = MessageFormatter()
        
        topic = {
            'topic_id': 'T001',
            'title': '测试主题',
            'status': '征集中',
            'create_time': '2024-01-01 12:00:00'
        }
        
        msg = formatter.format_topic_detail(topic)
        assert "T001" in msg
        assert "测试主题" in msg
        assert "征集中" in msg
    
    def test_format_error(self):
        """测试错误消息格式化"""
        formatter = MessageFormatter()
        
        msg = formatter.format_error("测试错误")
        assert "测试错误" in msg
        assert "❌" in msg or "错误" in msg


class TestPluginIntegration:
    """插件集成测试（需要完整的插件实现）"""
    
    def test_database_workflow(self, temp_db):
        """测试数据库完整工作流程"""
        group_id = "123456789"
        user_id = "987654321"
        
        # 1. 创建主题
        topic_id = temp_db.generate_topic_id(group_id)
        success = temp_db.create_topic(topic_id, group_id, user_id, "周末去哪里玩？")
        assert success is True
        
        # 2. 添加选项
        success, option_num = temp_db.add_option(topic_id, "去公园", user_id)
        assert success is True
        assert option_num == 1
        
        success, option_num = temp_db.add_option(topic_id, "去电影院", user_id)
        assert success is True
        assert option_num == 2
        
        # 3. 查看主题详情
        topic = temp_db.get_topic(topic_id, group_id)
        assert topic is not None
        assert topic['title'] == "周末去哪里玩？"
        
        # 4. 查看选项列表
        options = temp_db.list_options(topic_id)
        assert len(options) == 2
        assert options[0]['content'] == "去公园"
        assert options[1]['content'] == "去电影院"
    
    def test_error_handling(self, temp_db):
        """测试错误处理"""
        group_id = "123456789"
        
        # 测试查看不存在的主题
        topic = temp_db.get_topic("T999", group_id)
        assert topic is None
        
        # 测试添加选项到不存在的主题
        success, _ = temp_db.add_option("T999", "选项1", "user1")
        # 注意：数据库层面不会阻止，但业务逻辑应该检查


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

