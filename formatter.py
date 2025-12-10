"""
消息格式化模块
格式化输出消息，使其美观易读
"""

from typing import List, Dict, Optional


class MessageFormatter:
    """消息格式化类"""
    
    @staticmethod
    def format_topic_created(topic_id: str, title: str) -> str:
        """
        格式化主题创建成功消息
        
        Args:
            topic_id: 主题ID
            title: 主题标题
        
        Returns:
            格式化后的消息
        """
        return f"""✅ 主题已创建！
主题ID: {topic_id}
主题: {title}
状态: 征集中
使用 /投票选项 添加 {topic_id} [选项] 来添加选项"""
    
    @staticmethod
    def format_option_added(content: str, option_number: int, topic_id: str = None) -> str:
        """
        格式化选项添加成功消息
        
        Args:
            content: 选项内容
            option_number: 选项编号
            topic_id: 主题ID（可选）
        
        Returns:
            格式化后的消息
        """
        msg = f"✅ 选项已添加：{content}（编号：{option_number}）"
        if topic_id:
            msg += f"\n主题ID: {topic_id}"
        return msg
    
    @staticmethod
    def format_topic_detail(topic: Dict, options: List[Dict] = None) -> str:
        """
        格式化主题详情
        
        Args:
            topic: 主题信息字典
            options: 选项列表（可选）
        
        Returns:
            格式化后的消息
        """
        msg = f"""📋 主题：{topic['title']}
主题ID: {topic['topic_id']}
状态: {topic['status']}
创建时间: {topic['create_time']}"""
        
        if topic.get('description'):
            msg += f"\n描述: {topic['description']}"
        
        if options:
            msg += "\n\n选项列表："
            msg += "\n┌─────────────────┐"
            for opt in options:
                content = opt['content']
                if len(content) > 15:
                    content = content[:12] + "..."
                msg += f"\n│ {opt['option_number']}. {content:<13} │"
            msg += "\n└─────────────────┘"
        else:
            msg += "\n\n暂无选项"
        
        return msg
    
    @staticmethod
    def format_topic_list(topics: List[Dict]) -> str:
        """
        格式化主题列表
        
        Args:
            topics: 主题列表
        
        Returns:
            格式化后的消息
        """
        if not topics:
            return "📋 当前没有投票主题"
        
        msg = "📋 投票主题列表：\n"
        for i, topic in enumerate(topics, 1):
            msg += f"\n{topic['topic_id']}. {topic['title']} ({topic['status']})"
        
        return msg
    
    @staticmethod
    def format_option_list(topic: Dict, options: List[Dict]) -> str:
        """
        格式化选项列表
        
        Args:
            topic: 主题信息
            options: 选项列表
        
        Returns:
            格式化后的消息
        """
        if not options:
            return f"📋 主题「{topic['title']}」暂无选项"
        
        msg = f"📋 主题「{topic['title']}」的选项列表：\n"
        msg += "┌─────────────────┐\n"
        for opt in options:
            # 格式化选项，确保对齐
            content = opt['content']
            # 如果内容太长，截断
            if len(content) > 15:
                content = content[:12] + "..."
            msg += f"│ {opt['option_number']}. {content:<13} │\n"
        msg += "└─────────────────┘"
        
        return msg
    
    @staticmethod
    def format_error(message: str) -> str:
        """
        格式化错误消息
        
        Args:
            message: 错误信息
        
        Returns:
            格式化后的错误消息
        """
        return f"❌ {message}"
    
    @staticmethod
    def format_help() -> str:
        """
        格式化帮助消息
        
        Returns:
            帮助信息
        """
        return """📖 投票机器人使用帮助

【主题管理】
/投票主题 添加 [主题内容]  - 创建新的投票主题
/投票主题 查看 [主题ID]    - 查看指定主题详情
/投票主题 查看             - 查看所有主题列表

【选项管理】
/投票选项 添加 [主题ID] [选项内容]  - 为指定主题添加选项
/投票选项 添加 [选项内容]            - 自动关联当前征集中的主题
/投票选项 查看 [主题ID]              - 查看指定主题的所有选项
/投票选项 查看                       - 查看当前征集中主题的选项

【投票功能】（阶段2实现）
/投票 开始 [主题ID] [多选配置]  - 启动投票
/投票 [主题ID] [选项编号]        - 进行投票
/投票 查看 [主题ID]              - 查看投票结果

更多功能正在开发中..."""


