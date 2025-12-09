import os

# 指定要遍历的根目录
root_dir = r"output"  # 修改为你的目录

# 遍历目录及子目录
for foldername, subfolders, filenames in os.walk(root_dir):
    for filename in filenames:
        if filename.endswith(".txt"):  # 只处理 txt 文件
            file_path = os.path.join(foldername, filename)
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    for i, line in enumerate(f, 1):
                        if "Union" in line:  # 查找包含 "Union" 的行
                            print(f"{file_path} (Line {i}): {line.strip()}")
            except Exception as e:
                print(f"无法读取文件 {file_path}: {e}")
