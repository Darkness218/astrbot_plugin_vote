"""
命令解析模块
解析以"/投票"开头的命令
"""

from typing import List, Tuple, Optional


class CommandParser:
    """命令解析器"""
    
    @staticmethod
    def parse_command(text: str) -> Optional[Tuple[str, List[str]]]:
        """
        解析命令
        
        Args:
            text: 消息文本
        
        Returns:
            (命令类型, 参数列表) 或 None（如果不是命令）
        
        命令格式：
        - /投票主题 添加 [主题内容]
        - /投票主题 查看 [主题ID]
        - /投票主题 查看
        - /投票选项 添加 [主题ID] [选项内容]
        - /投票选项 添加 [选项内容]
        - /投票选项 查看 [主题ID]
        - /投票选项 查看
        """
        text = text.strip()
        
        # 检查是否以"/投票"开头
        if not text.startswith("/投票"):
            return None
        
        # 移除"/投票"前缀
        remaining = text[3:].strip()
        
        if not remaining:
            return None
        
        # 分割命令和参数
        parts = remaining.split()
        if not parts:
            return None
        
        command_type = parts[0]
        args = parts[1:] if len(parts) > 1 else []
        
        # 处理命令类型
        if command_type == "主题":
            if not args:
                return None
            
            sub_command = args[0]
            sub_args = args[1:] if len(args) > 1 else []
            
            if sub_command == "添加":
                if not sub_args:
                    return None
                # 合并所有剩余参数作为主题内容
                content = " ".join(sub_args)
                return ("主题_添加", [content])
            
            elif sub_command == "查看":
                if sub_args:
                    return ("主题_查看", [sub_args[0]])
                else:
                    return ("主题_查看", [])
            
            elif sub_command == "删除":
                if not sub_args:
                    return None
                return ("主题_删除", [sub_args[0]])
            
            elif sub_command == "修改":
                if len(sub_args) < 2:
                    return None
                topic_id = sub_args[0]
                new_content = " ".join(sub_args[1:])
                return ("主题_修改", [topic_id, new_content])
        
        elif command_type == "选项":
            if not args:
                return None
            
            sub_command = args[0]
            sub_args = args[1:] if len(args) > 1 else []
            
            if sub_command == "添加":
                if not sub_args:
                    return None
                
                # 判断是否有主题ID（第一个参数是否为T开头的ID，且后面还有内容）
                # 主题ID格式：T001, T002等（T+3位数字）
                # 需要确保：1) 是T开头 2) 长度是4 3) 后面3位是数字 4) 后面还有其他参数
                if (len(sub_args) > 1 and 
                    sub_args[0].startswith("T") and 
                    len(sub_args[0]) == 4 and 
                    sub_args[0][1:].isdigit()):
                    # 格式：/投票选项 添加 T001 选项内容
                    topic_id = sub_args[0]
                    content = " ".join(sub_args[1:])
                    return ("选项_添加", [topic_id, content])
                else:
                    # 格式：/投票选项 添加 选项内容（自动关联）
                    content = " ".join(sub_args)
                    return ("选项_添加", [content])
            
            elif sub_command == "查看":
                if sub_args:
                    return ("选项_查看", [sub_args[0]])
                else:
                    return ("选项_查看", [])
            
            elif sub_command == "删除":
                if len(sub_args) < 2:
                    return None
                return ("选项_删除", [sub_args[0], sub_args[1]])
            
            elif sub_command == "修改":
                if len(sub_args) < 3:
                    return None
                topic_id = sub_args[0]
                option_num = sub_args[1]
                new_content = " ".join(sub_args[2:])
                return ("选项_修改", [topic_id, option_num, new_content])
        
        elif command_type == "管理员":
            if not args:
                return None
            
            sub_command = args[0]
            sub_args = args[1:] if len(args) > 1 else []
            
            if sub_command == "添加":
                if not sub_args:
                    return None
                admin_id = sub_args[0]
                return ("管理员_添加", [admin_id])
            
            elif sub_command == "移除":
                if not sub_args:
                    return None
                admin_id = sub_args[0]
                return ("管理员_移除", [admin_id])
            
            elif sub_command == "查看":
                return ("管理员_查看", [])
        
        elif command_type == "开始":
            if not args:
                return None
            topic_id = args[0]
            multi_config = args[1] if len(args) > 1 else None
            return ("投票_开始", [topic_id, multi_config] if multi_config else [topic_id])
        
        elif command_type == "结束":
            if not args:
                return None
            return ("投票_结束", [args[0]])
        
        elif command_type == "查看":
            if args:
                return ("投票_查看", [args[0]])
            else:
                return ("投票_查看", [])
        
        elif command_type == "重置":
            if not args:
                return None
            return ("投票_重置", [args[0]])
        
        elif command_type == "帮助":
            return ("投票_帮助", [])
        
        # 如果第一个参数是主题ID，可能是投票命令
        # 格式：/投票 T001 1 或 /投票 T001 1,2,3
        if len(parts) >= 2:
            topic_id = parts[0]
            # 验证主题ID格式：T001, T002等（T+3位数字）
            if (topic_id.startswith("T") and 
                len(topic_id) == 4 and 
                topic_id[1:].isdigit()):
                option_nums = parts[1]
                return ("投票", [topic_id, option_nums])
        
        # 如果只有一个数字参数，可能是简化投票
        # 格式：/投票 1 或 /投票 1,2,3
        if len(parts) == 1:
            # 检查是否是数字或数字列表（用逗号分隔）
            if parts[0].replace(',', '').isdigit():
                return ("投票", [parts[0]])
        
        return None


