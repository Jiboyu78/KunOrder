"""
手动递归整理模块 - 按日期模式整理文件
"""

import os
import shutil
import datetime
from utils.logger import get_logger


class ManualOrganizer:
    def __init__(self, config_manager):
        self.config_manager = config_manager
        self.logger = get_logger(__name__)
        self.date_format = self.config_manager.get("manual.date_format", "%Y-%m-%d")
        self.keep_original = self.config_manager.get("manual.keep_original", False)
        self.exclude_extensions = self.config_manager.get("manual.exclude_extensions", [])

    def organize(self, root_folder, log_callback=None):
        """
        按日期递归整理文件夹
        步骤：
        1. 递归遍历所有文件，收集文件路径和创建日期
        2. 将所有文件移动到受控父文件夹根目录
        3. 删除所有空的子文件夹
        4. 按创建日期创建"年-月-日"格式的文件夹
        5. 将文件移动到对应的日期文件夹
        """
        if not os.path.isdir(root_folder):
            raise ValueError(f"无效的文件夹路径: {root_folder}")

        if log_callback:
            log_callback(f"开始扫描文件夹: {root_folder}")

        # 步骤1: 收集所有文件
        all_files = []
        for dirpath, dirnames, filenames in os.walk(root_folder):
            for filename in filenames:
                file_path = os.path.join(dirpath, filename)

                # 排除指定扩展名的文件
                ext = os.path.splitext(filename)[1].lower()
                if ext in self.exclude_extensions:
                    continue

                # 获取文件创建时间
                creation_time = os.path.getctime(file_path)
                creation_date = datetime.datetime.fromtimestamp(creation_time).date()

                all_files.append((file_path, creation_date))

        if log_callback:
            log_callback(f"共找到 {len(all_files)} 个文件需要整理")

        if not all_files:
            if log_callback:
                log_callback("没有需要整理的文件")
            return

        # 步骤2: 将所有文件移动到根目录
        if log_callback:
            log_callback("正在将所有文件移动到根目录...")

        for file_path, _ in all_files:
            # 如果文件已经在根目录，跳过
            if os.path.dirname(file_path) == root_folder:
                continue

            filename = os.path.basename(file_path)
            target_path = os.path.join(root_folder, filename)

            # 处理重名文件
            counter = 1
            while os.path.exists(target_path):
                name, ext = os.path.splitext(filename)
                target_path = os.path.join(root_folder, f"{name}({counter}){ext}")
                counter += 1

            try:
                if self.keep_original:
                    shutil.copy2(file_path, target_path)
                else:
                    shutil.move(file_path, target_path)
            except Exception as e:
                self.logger.error(f"移动文件失败: {file_path} -> {target_path}, 错误: {str(e)}")
                if log_callback:
                    log_callback(f"警告: 移动文件失败 {filename}")

        # 步骤3: 删除所有空文件夹
        if log_callback:
            log_callback("正在删除空文件夹...")

        # 从最深的文件夹开始删除
        for dirpath, dirnames, filenames in os.walk(root_folder, topdown=False):
            # 跳过根目录
            if dirpath == root_folder:
                continue

            try:
                if not os.listdir(dirpath):
                    os.rmdir(dirpath)
            except Exception as e:
                self.logger.warning(f"删除文件夹失败: {dirpath}, 错误: {str(e)}")
                if log_callback:
                    log_callback(f"警告: 删除文件夹失败 {dirpath}")

        # 步骤4: 按日期创建文件夹并移动文件
        if log_callback:
            log_callback("正在按日期整理文件...")

        # 重新获取根目录下的所有文件
        root_files = []
        for filename in os.listdir(root_folder):
            file_path = os.path.join(root_folder, filename)
            if os.path.isfile(file_path):
                # 排除指定扩展名的文件
                ext = os.path.splitext(filename)[1].lower()
                if ext in self.exclude_extensions:
                    continue

                # 获取文件创建时间
                creation_time = os.path.getctime(file_path)
                creation_date = datetime.datetime.fromtimestamp(creation_time).date()

                root_files.append((file_path, creation_date))

        # 按日期分组
        date_groups = {}
        for file_path, creation_date in root_files:
            date_str = creation_date.strftime(self.date_format)
            if date_str not in date_groups:
                date_groups[date_str] = []
            date_groups[date_str].append(file_path)

        # 创建日期文件夹并移动文件
        for date_str, files in date_groups.items():
            date_folder = os.path.join(root_folder, date_str)
            os.makedirs(date_folder, exist_ok=True)

            for file_path in files:
                filename = os.path.basename(file_path)
                target_path = os.path.join(date_folder, filename)

                # 处理重名文件
                counter = 1
                while os.path.exists(target_path):
                    name, ext = os.path.splitext(filename)
                    target_path = os.path.join(date_folder, f"{name}({counter}){ext}")
                    counter += 1

                try:
                    shutil.move(file_path, target_path)
                except Exception as e:
                    self.logger.error(f"移动文件到日期文件夹失败: {file_path}, 错误: {str(e)}")
                    if log_callback:
                        log_callback(f"警告: 移动文件 {filename} 到日期文件夹失败")

        if log_callback:
            log_callback(f"整理完成! 共创建了 {len(date_groups)} 个日期文件夹")