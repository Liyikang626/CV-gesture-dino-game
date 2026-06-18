# Gesture Dino

这是根据 `proposal.tex` 落地的手势控制 Chrome Dino 风格小游戏。项目使用普通摄像头读取手部画面，MediaPipe Hands 提取 21 个关键点，再用规则式几何判断把手势映射到 Pygame 游戏控制。

## 功能

- 开掌：跳跃
- 握拳：下蹲
- 食指 + 中指 + 无名指：重开
- V 手势：暂停 / 继续
- 键盘兜底：`Space/Up/W` 跳跃，`Down/S` 下蹲，`R` 重开，`P` 暂停，`Q/Esc` 退出
- 屏幕显示 FPS、当前稳定手势、触发动作、置信度和摄像头延迟
- 摄像头或依赖不可用时，会显示清晰提示，并可用 `--no-camera` 键盘模式运行

## 安装

建议使用 Python 3.10 或 3.11。MediaPipe 对 Python 版本比较挑，若 3.13 安装失败，请换到 3.11。

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## 运行

```powershell
.\.venv\Scripts\python.exe main.py
```

如果摄像头编号不是 0：

```powershell
.\.venv\Scripts\python.exe main.py --camera-index 1
```

只用键盘测试游戏：

```powershell
.\.venv\Scripts\python.exe main.py --no-camera
```

## 评测

运行 20 秒摄像头评测，统计 FPS、平均追踪延迟、平均识别延迟和稳定手势帧数：

```powershell
.\.venv\Scripts\python.exe -m gesture_dino.evaluate --seconds 20
```

如果没有安装成包，也可以先设置 `PYTHONPATH`：

```powershell
$env:PYTHONPATH="src"
.\.venv\Scripts\python.exe -m gesture_dino.evaluate --seconds 20
```

## 测试

核心手势识别不依赖摄像头，可以直接跑单元测试：

```powershell
$env:PYTHONPATH="src"
.\.venv\Scripts\python.exe -m unittest discover -s tests
```

测试覆盖内容：

- 合成 21 点 landmark 的开掌、握拳、三指重开、V 手势分类
- 平滑窗口和去抖逻辑，确保暂停不会在持续保持时反复触发
- 手势到游戏控制命令的映射

## 项目结构

```text
src/gesture_dino/
  gestures.py       # Landmark 数据结构、规则式手势分类、平滑和去抖
  hand_tracking.py  # OpenCV + MediaPipe Hands 摄像头封装
  controller.py     # GestureAction 到游戏控制命令的映射
  game.py           # 自包含 Dino 风格 Pygame 游戏
  evaluate.py       # FPS / latency 简单评测入口
  __main__.py       # 命令行入口
tests/
  test_gestures.py
main.py             # 从项目根目录直接启动
```

## 说明

原 proposal 中提到的 `chrome-dino-pygame` 远端仓库在当前环境中无法稳定获取，因此这里采用 clean-room 自包含实现：玩法和控制动作与 Chrome Dino 类似，但代码不依赖外部仓库，便于提交、演示和复现。
