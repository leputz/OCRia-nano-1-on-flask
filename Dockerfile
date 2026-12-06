# 1. 更换为基于 Debian 的 Python 官方镜像（兼容性远好于 alpine）
FROM python:3.9-slim

# 2. 设置时区（可选，方便看日志）
ENV TZ=Asia/Shanghai
RUN ln -snf /usr/share/zoneinfo/$TZ /etc/localtime && echo $TZ > /etc/timezone

# 3. 安装一些底层的系统依赖（为后续可能的 OCR 图像处理做准备）
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libgl1-mesa-glx \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

# 4. 拷贝项目文件
COPY . /app
WORKDIR /app

# 5. 配置腾讯云 PyPI 镜像加速，并安装 Python 依赖
RUN pip config set global.index-url https://mirrors.cloud.tencent.com/pypi/simple \
    && pip config set global.trusted-host mirrors.cloud.tencent.com \
    && pip install --upgrade pip \
    && pip install -r requirements.txt

# 6. 【核心步骤】在构建阶段提前下载 OCR 模型，防止容器启动时网络超时
# 这里直接调用 Python 执行模型拉取。
RUN python -c "from liteparse import models; models.pull('ocria-nano')"

# 暴露端口
EXPOSE 80

# 启动命令
CMD ["python", "run.py", "0.0.0.0", "80"]
