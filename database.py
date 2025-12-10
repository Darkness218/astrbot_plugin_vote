"""
数据库操作模块
使用SQLite存储投票主题和选项数据
"""

import sqlite3
import os
from datetime import datetime
from typing import List, Dict, Optional, Tuple
from pathlib import Path


class Database:
    """数据库操作类"""
    
    def __init__(self, db_path: str = None, data_dir: str = None):
        """
        初始化数据库连接
        
        Args:
            db_path: 数据库文件路径，如果为None则使用默认路径
            data_dir: AstrBot的data目录路径（用于存储持久化数据）
        """
        if db_path is None:
            if data_dir:
                # 使用AstrBot的data目录存储数据（推荐方式）
                # 根据官方文档：持久化数据请存储于data目录下，而非插件自身目录
                data_path = Path(data_dir) / "vote_plugin"
                data_path.mkdir(parents=True, exist_ok=True)
                db_path = str(data_path / "vote.db")
            else:
                # 兼容模式：如果未提供data_dir，使用插件目录下的data（不推荐）
                plugin_dir = Path(__file__).parent
                data_dir_local = plugin_dir / "data"
                data_dir_local.mkdir(exist_ok=True)
                db_path = str(data_dir_local / "vote.db")
        
        self.db_path = db_path
        self.init_database()
    
    def get_connection(self) -> sqlite3.Connection:
        """获取数据库连接"""
        conn = sqlite3.connect(self.db_path, timeout=10.0)
        conn.row_factory = sqlite3.Row  # 使用Row工厂，可以通过列名访问
        return conn
    
    def init_database(self):
        """初始化数据库表结构"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # 创建投票主题表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS vote_topics (
                topic_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                creator_id TEXT NOT NULL,
                title TEXT NOT NULL,
                description TEXT,
                status TEXT NOT NULL DEFAULT '征集中',
                create_time TEXT NOT NULL,
                start_time TEXT,
                end_time TEXT,
                vote_type TEXT DEFAULT '单选',
                max_selections INTEGER DEFAULT 1,
                total_options INTEGER DEFAULT 0
            )
        """)
        
        # 创建投票选项表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS vote_options (
                option_id INTEGER PRIMARY KEY AUTOINCREMENT,
                topic_id TEXT NOT NULL,
                content TEXT NOT NULL,
                proposer_id TEXT NOT NULL,
                propose_time TEXT NOT NULL,
                vote_count INTEGER DEFAULT 0,
                status TEXT DEFAULT '正常',
                option_number INTEGER NOT NULL,
                FOREIGN KEY (topic_id) REFERENCES vote_topics(topic_id)
            )
        """)
        
        # 创建索引
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_topic_id ON vote_options(topic_id)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_group_id ON vote_topics(group_id)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_status ON vote_topics(status)
        """)
        
        conn.commit()
        conn.close()
    
    def create_topic(self, topic_id: str, group_id: str, creator_id: str, 
                     title: str, description: str = "") -> bool:
        """
        创建投票主题
        
        Args:
            topic_id: 主题ID（如T001）
            group_id: 群号
            creator_id: 创建者QQ号
            title: 主题标题
            description: 主题描述（可选）
        
        Returns:
            是否创建成功
        """
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            create_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            cursor.execute("""
                INSERT INTO vote_topics 
                (topic_id, group_id, creator_id, title, description, status, create_time)
                VALUES (?, ?, ?, ?, ?, '征集中', ?)
            """, (topic_id, group_id, creator_id, title, description, create_time))
            
            conn.commit()
            conn.close()
            return True
        except sqlite3.IntegrityError:
            # 主题ID已存在
            return False
        except Exception as e:
            print(f"创建主题失败: {e}")
            return False
    
    def get_topic(self, topic_id: str, group_id: str = None) -> Optional[Dict]:
        """
        获取主题信息
        
        Args:
            topic_id: 主题ID
            group_id: 群号（可选，用于验证）
        
        Returns:
            主题信息字典，如果不存在返回None
        """
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            if group_id:
                cursor.execute("""
                    SELECT * FROM vote_topics 
                    WHERE topic_id = ? AND group_id = ?
                """, (topic_id, group_id))
            else:
                cursor.execute("""
                    SELECT * FROM vote_topics WHERE topic_id = ?
                """, (topic_id,))
            
            row = cursor.fetchone()
            conn.close()
            
            if row:
                return dict(row)
            return None
        except Exception as e:
            print(f"获取主题失败: {e}")
            return None
    
    def list_topics(self, group_id: str, status: str = None) -> List[Dict]:
        """
        列出所有主题
        
        Args:
            group_id: 群号
            status: 状态筛选（可选，如'征集中'、'投票中'等）
        
        Returns:
            主题列表
        """
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            if status:
                cursor.execute("""
                    SELECT * FROM vote_topics 
                    WHERE group_id = ? AND status = ?
                    ORDER BY create_time DESC
                """, (group_id, status))
            else:
                cursor.execute("""
                    SELECT * FROM vote_topics 
                    WHERE group_id = ?
                    ORDER BY create_time DESC
                """, (group_id,))
            
            rows = cursor.fetchall()
            conn.close()
            
            return [dict(row) for row in rows]
        except Exception as e:
            print(f"列出主题失败: {e}")
            return []
    
    def get_collecting_topic(self, group_id: str) -> Optional[Dict]:
        """
        获取当前征集中的主题（用于自动关联）
        
        Args:
            group_id: 群号
        
        Returns:
            征集中的主题，如果不存在返回None
        """
        topics = self.list_topics(group_id, status='征集中')
        if topics:
            # 返回最新的征集中的主题
            return topics[0]
        return None
    
    def add_option(self, topic_id: str, content: str, proposer_id: str) -> Tuple[bool, Optional[int]]:
        """
        添加投票选项
        
        Args:
            topic_id: 主题ID
            content: 选项内容
            proposer_id: 提出者QQ号
        
        Returns:
            (是否成功, 选项编号)
        """
        conn = None
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # 首先验证主题是否存在
            cursor.execute("""
                SELECT topic_id FROM vote_topics WHERE topic_id = ?
            """, (topic_id,))
            if not cursor.fetchone():
                return False, None  # 主题不存在
            
            # 检查是否已存在相同选项
            cursor.execute("""
                SELECT option_id FROM vote_options 
                WHERE topic_id = ? AND content = ? AND status = '正常'
            """, (topic_id, content))
            
            if cursor.fetchone():
                return False, None  # 选项已存在
            
            # 获取当前主题的最大选项编号，用于生成新编号
            cursor.execute("""
                SELECT MAX(option_number) as max_num FROM vote_options 
                WHERE topic_id = ? AND status = '正常'
            """, (topic_id,))
            
            result = cursor.fetchone()
            max_num = result['max_num'] if result['max_num'] is not None else 0
            option_number = max_num + 1
            
            # 插入新选项
            propose_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cursor.execute("""
                INSERT INTO vote_options 
                (topic_id, content, proposer_id, propose_time, option_number)
                VALUES (?, ?, ?, ?, ?)
            """, (topic_id, content, proposer_id, propose_time, option_number))
            
            # 更新主题的选项总数
            cursor.execute("""
                UPDATE vote_topics 
                SET total_options = total_options + 1
                WHERE topic_id = ?
            """, (topic_id,))
            
            conn.commit()
            
            return True, option_number
        except Exception as e:
            if conn:
                conn.rollback()
            # 不打印错误，让调用者处理
            return False, None
        finally:
            if conn:
                conn.close()
    
    def list_options(self, topic_id: str) -> List[Dict]:
        """
        列出主题的所有选项
        
        Args:
            topic_id: 主题ID
        
        Returns:
            选项列表（按选项编号排序）
        """
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT * FROM vote_options 
                WHERE topic_id = ? AND status = '正常'
                ORDER BY option_number ASC
            """, (topic_id,))
            
            rows = cursor.fetchall()
            conn.close()
            
            return [dict(row) for row in rows]
        except Exception as e:
            print(f"列出选项失败: {e}")
            return []
    
    def generate_topic_id(self, group_id: str) -> str:
        """
        生成新的主题ID（格式：T001, T002...）
        
        Args:
            group_id: 群号
        
        Returns:
            新的主题ID
        """
        topics = self.list_topics(group_id)
        if not topics:
            return "T001"
        
        # 获取最大的主题ID编号
        max_num = 0
        for topic in topics:
            topic_id = topic['topic_id']
            if topic_id.startswith('T'):
                try:
                    num = int(topic_id[1:])
                    max_num = max(max_num, num)
                except ValueError:
                    pass
        
        # 生成新的ID
        new_num = max_num + 1
        return f"T{new_num:03d}"


