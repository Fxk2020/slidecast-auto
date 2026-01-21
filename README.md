# SlideCast-Auto

**SlideCast-Auto** 是一个开源的 Python 自动化工具，旨在将长形式的音频（如播客、讲座、解说）与 PDF 演示文稿或图片序列，自动合成为适合短视频平台（抖音、TikTok、Shorts、Reels）的 9:16 竖屏视频。

---

## 核心功能

1.  **项目化管理**：支持多项目并行，每个视频对应 `projects/` 下的一个独立文件夹。
2.  **PDF 自动转图片**：只需提供一个 PDF 文件，程序自动将其拆分为高清图片并在视频中轮播。
3.  **智能同步**：自动根据音频时长平铺 PDF 页面，或者通过 `--sync-script` 调整现有脚本节奏。
4.  **AI 字幕 & 特效**：集成 Whisper 字幕生成和 Ken Burns 运镜特效。

---

## 目录结构 (新)

现在采用基于项目的结构，方便长期管理多集内容：

```text
SlideCast-Auto/
├── config.yaml
├── main.py
├── projects/                  # 所有项目都在这里
│   ├── episode_1/             # 项目 A
│   │   ├── audio.mp3          # 音频 (支持 mp3, m4a, wav)
│   │   └── presentation.pdf   # 课件/幻灯片 PDF
│   │   
│   └── episode_2/             # 项目 B
│       ├── audio.m4a
│       └── slides/            # 也可以直接放图片文件夹
│           ├── 01.jpg
│           └── 02.jpg
│
└── output/                    # 输出产物
    ├── episode_1/
    │   └── output.mp4
    └── episode_2/
        └── output.mp4
```

---

## 快速开始

### 1. 环境准备
*   **安装 FFmpeg**。
*   **安装 Poppler** (PDF 处理必须):
    *   Mac: `brew install poppler`
    *   Ubuntu/Debian: `sudo apt-get install poppler-utils`
    *   Windows: 下载 Poppler 二进制包并添加到 PATH。
*   **安装 Python 依赖**：
    ```bash
    pip install -r requirements.txt
    ```

### 2. 创建项目
在 `projects/` 目录下创建一个新文件夹（例如 `demo_01`），放入：
1.  **音频文件** (如 `audio.mp3`)
2.  **PDF 文件** (如 `slides.pdf`)

### 3. 运行
指定项目名称运行：

```bash
python main.py --project demo_01
```

程序将自动执行以下流程：
1.  检测到 PDF，自动将其转换为图片存入 `projects/demo_01/slides/`。
2.  检测到音频，进行标准化处理。
3.  生成 AI 字幕。
4.  生成时间轴脚本（将所有 PDF 页面均匀分配到音频时长中）。
5.  渲染最终视频。

---

## 进阶指令

*   **重置脚本 (`--new-script`)**: 如果您增删了图片，想重新平分时间：
    ```bash
    python main.py --project demo_01 --new-script
    ```

*   **同步时间 (`--sync-script`)**: 如果您手动微调了 `script.json` 的节奏，但换了一个时长不同的音频：
    ```bash
    python main.py --project demo_01 --sync-script
    ```

*   **强制重处理 PDF (`--reprocess-pdf`)**: 如果您更新了 PDF 文件：
    ```bash
    python main.py --project demo_01 --reprocess-pdf
    ```
