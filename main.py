"""
QQ群投票机器人插件
支持投票主题和选项的征集功能
"""

from astrbot.api.event import filter, AstrMessageEvent, MessageEventResult
from astrbot.api.star import Context, Star, register
from astrbot.api import logger

from database import Database
from command_parser import CommandParser
from formatter import MessageFormatter


@register("astrbot_plugin_vote", "napcatQQ", "QQ群投票机器人，支持投票主题和选项征集", "v1.0.0")
class VotePlugin(Star):
    """投票插件主类"""
    
    def __init__(self, context: Context):
        super().__init__(context)
        # 使用AstrBot的data目录存储数据
        # context.data_dir 是AstrBot提供的data目录路径
        data_dir = getattr(context, 'data_dir', None)
        self.db = Database(data_dir=data_dir)
        self.parser = CommandParser()
        self.formatter = MessageFormatter()
        logger.info("投票插件初始化完成")

    async def initialize(self):
        """插件初始化方法"""
        logger.info("投票插件启动完成")

    @filter.command("投票")
    async def handle_vote_command(self, event: AstrMessageEvent):
        """处理所有投票相关命令"""
        try:
            # 只处理群消息
            if not hasattr(event, 'group_id') or not event.group_id:
                return
            
            message_str = event.message_str.strip()
            group_id = str(event.group_id)
            user_id = str(event.user_id) if hasattr(event, 'user_id') else "unknown"
            
            # 解析命令
            result = self.parser.parse_command(message_str)
            if not result:
                return
            
            command_type, args = result
            
            # 处理帮助命令
            if command_type == "投票_帮助":
                yield event.plain_result(self.formatter.format_help())
                return
            
            # 处理其他命令
            response = self._handle_command(command_type, args, group_id, user_id)
            if response:
                yield event.plain_result(response)
        except Exception as e:
            logger.error(f"处理投票命令时出错: {e}", exc_info=True)
            try:
                yield event.plain_result(self.formatter.format_error(f"处理命令时出错：{str(e)}"))
            except:
                pass

    def _handle_command(self, command_type: str, args: list, 
                        group_id: str, user_id: str) -> str:
        """
        处理命令
        
        Args:
            command_type: 命令类型
            args: 命令参数
            group_id: 群号
            user_id: 用户ID
        
        Returns:
            响应消息
        """
        # 主题管理
        if command_type == "主题_添加":
            if not args or not args[0]:
                return self.formatter.format_error("请提供主题内容")
            
            title = args[0].strip()
            if not title:
                return self.formatter.format_error("主题内容不能为空")
            
            # 限制主题长度
            if len(title) > 200:
                return self.formatter.format_error("主题内容过长，请控制在200字以内")
            
            topic_id = self.db.generate_topic_id(group_id)
            
            if self.db.create_topic(topic_id, group_id, user_id, title):
                return self.formatter.format_topic_created(topic_id, title)
            else:
                return self.formatter.format_error("创建主题失败，主题ID可能已存在")
        
        elif command_type == "主题_查看":
            if args and args[0]:
                # 查看指定主题
                topic_id = args[0]
                topic = self.db.get_topic(topic_id, group_id)
                if not topic:
                    return self.formatter.format_error(f"主题 {topic_id} 不存在")
                
                options = self.db.list_options(topic_id)
                return self.formatter.format_topic_detail(topic, options)
            else:
                # 查看所有主题
                topics = self.db.list_topics(group_id)
                return self.formatter.format_topic_list(topics)
        
        # 选项管理
        elif command_type == "选项_添加":
            if not args:
                return self.formatter.format_error("请提供选项内容")
            
            if len(args) == 2:
                # 指定主题ID
                topic_id, content = args
                content = content.strip()
                
                if not content:
                    return self.formatter.format_error("选项内容不能为空")
                
                # 限制选项长度
                if len(content) > 100:
                    return self.formatter.format_error("选项内容过长，请控制在100字以内")
                
                topic = self.db.get_topic(topic_id, group_id)
                if not topic:
                    return self.formatter.format_error(f"主题 {topic_id} 不存在")
                
                if topic['status'] != '征集中':
                    return self.formatter.format_error(f"主题 {topic_id} 当前状态为「{topic['status']}」，无法添加选项")
                
                success, option_number = self.db.add_option(topic_id, content, user_id)
                if success:
                    return self.formatter.format_option_added(content, option_number, topic_id)
                else:
                    return self.formatter.format_error("添加选项失败，可能是选项已存在")
            
            elif len(args) == 1:
                # 自动关联当前征集中的主题
                content = args[0].strip()
                
                if not content:
                    return self.formatter.format_error("选项内容不能为空")
                
                # 限制选项长度
                if len(content) > 100:
                    return self.formatter.format_error("选项内容过长，请控制在100字以内")
                
                topic = self.db.get_collecting_topic(group_id)
                if not topic:
                    return self.formatter.format_error("当前没有征集中的主题，请先创建主题或指定主题ID")
                
                topic_id = topic['topic_id']
                success, option_number = self.db.add_option(topic_id, content, user_id)
                if success:
                    return self.formatter.format_option_added(content, option_number, topic_id)
                else:
                    return self.formatter.format_error("添加选项失败，可能是选项已存在")
            else:
                return self.formatter.format_error("命令格式错误")
        
        elif command_type == "选项_查看":
            if args and args[0]:
                # 查看指定主题的选项
                topic_id = args[0]
                topic = self.db.get_topic(topic_id, group_id)
                if not topic:
                    return self.formatter.format_error(f"主题 {topic_id} 不存在")
                
                options = self.db.list_options(topic_id)
                return self.formatter.format_option_list(topic, options)
            else:
                # 查看当前征集中的主题的选项
                topic = self.db.get_collecting_topic(group_id)
                if not topic:
                    return self.formatter.format_error("当前没有征集中的主题")
                
                options = self.db.list_options(topic['topic_id'])
                return self.formatter.format_option_list(topic, options)
        
        # 帮助命令
        elif command_type == "投票_帮助":
            return self.formatter.format_help()
        
        # 其他命令（阶段2实现）
        else:
            return self.formatter.format_error(f"命令「{command_type}」暂未实现，敬请期待")

    async def terminate(self):
        """插件销毁方法"""
        logger.info("投票插件已卸载")
