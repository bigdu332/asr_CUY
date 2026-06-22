#!/usr/bin/env python3
"""
ASR 语音转录工具 - 图形界面版
基于 FunASR + SenseVoiceSmall
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import threading
import os
import sys
import re
import queue
import datetime


# ── 重定向 stdout/stderr 到队列，供 GUI 实时显示 ──────────────────────────
class QueueWriter:
    def __init__(self, q: queue.Queue):
        self.q = q

    def write(self, text):
        if text:
            self.q.put(("log", text))

    def flush(self):
        pass


# ── 主窗口 ──────────────────────────────────────────────────────────────────
class ASRApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("ASR 语音转录工具")
        self.geometry("780x600")
        self.resizable(True, True)
        self.minsize(640, 480)

        # 颜色主题
        self.bg = "#1e1e2e"
        self.surface = "#2a2a3e"
        self.accent = "#7c9ef0"
        self.accent2 = "#a6e3a1"
        self.text_color = "#cdd6f4"
        self.subtext = "#6c7086"
        self.configure(bg=self.bg)

        self._log_queue: queue.Queue = queue.Queue()
        self._worker_thread: threading.Thread | None = None
        self._running = False

        self._build_ui()
        self._poll_queue()

    # ── UI 构建 ──────────────────────────────────────────────────────────
    def _build_ui(self):
        # ── 顶部标题 ──
        header = tk.Frame(self, bg=self.bg)
        header.pack(fill="x", padx=20, pady=(18, 4))
        tk.Label(
            header,
            text="🎙 ASR 语音转录",
            font=("SF Pro Display", 20, "bold") if sys.platform == "darwin" else ("Microsoft YaHei", 16, "bold"),
            bg=self.bg, fg=self.accent,
        ).pack(side="left")
        tk.Label(
            header,
            text="SenseVoiceSmall · 中/英/日/韩/粤",
            font=("SF Pro Text", 11) if sys.platform == "darwin" else ("Microsoft YaHei", 9),
            bg=self.bg, fg=self.subtext,
        ).pack(side="left", padx=12, pady=4)

        ttk.Separator(self, orient="horizontal").pack(fill="x", padx=20, pady=4)

        # ── 文件选择区 ──
        file_frame = tk.Frame(self, bg=self.surface, bd=0, highlightthickness=1,
                              highlightbackground=self.subtext)
        file_frame.pack(fill="x", padx=20, pady=8)

        tk.Label(file_frame, text="音频文件", font=self._font(11, "bold"),
                 bg=self.surface, fg=self.text_color).grid(row=0, column=0, padx=14, pady=10, sticky="w")

        self.file_var = tk.StringVar(value="")
        self.file_entry = tk.Entry(
            file_frame, textvariable=self.file_var,
            font=self._font(11), bg="#13131f", fg=self.text_color,
            insertbackground=self.text_color, relief="flat",
            highlightthickness=1, highlightbackground=self.subtext,
        )
        self.file_entry.grid(row=0, column=1, padx=8, pady=10, sticky="ew")

        self.browse_btn = tk.Button(
            file_frame, text="选择文件", command=self._browse,
            bg=self.accent, fg="#11111b", font=self._font(11, "bold"),
            relief="flat", padx=14, pady=4, cursor="hand2",
            activebackground="#9aaff5",
        )
        self.browse_btn.grid(row=0, column=2, padx=(0, 14), pady=10)

        file_frame.columnconfigure(1, weight=1)

        # 拖放提示
        tk.Label(
            self, text="支持 mp3 · wav · m4a · flac · ogg · aac 等格式",
            font=self._font(9), bg=self.bg, fg=self.subtext,
        ).pack(anchor="w", padx=22)

        # ── 进度条 ──
        prog_frame = tk.Frame(self, bg=self.bg)
        prog_frame.pack(fill="x", padx=20, pady=(10, 2))

        self.status_var = tk.StringVar(value="就绪")
        tk.Label(prog_frame, textvariable=self.status_var, font=self._font(10),
                 bg=self.bg, fg=self.subtext).pack(side="left")

        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("ASR.Horizontal.TProgressbar",
                        troughcolor=self.surface,
                        background=self.accent,
                        bordercolor=self.surface,
                        lightcolor=self.accent,
                        darkcolor=self.accent)

        self.progress = ttk.Progressbar(
            self, style="ASR.Horizontal.TProgressbar",
            mode="indeterminate", length=200,
        )
        self.progress.pack(fill="x", padx=20, pady=(0, 6))

        # ── 开始按钮 ──
        self.start_btn = tk.Button(
            self, text="▶  开始转录", command=self._start,
            bg=self.accent2, fg="#11111b",
            font=self._font(13, "bold"),
            relief="flat", padx=0, pady=8, cursor="hand2",
            activebackground="#b9f0b5",
        )
        self.start_btn.pack(fill="x", padx=20, pady=4)

        # ── 日志/结果区 ──
        log_label_frame = tk.Frame(self, bg=self.bg)
        log_label_frame.pack(fill="x", padx=20, pady=(8, 2))
        tk.Label(log_label_frame, text="运行日志 / 识别结果",
                 font=self._font(11, "bold"), bg=self.bg, fg=self.text_color).pack(side="left")
        tk.Button(
            log_label_frame, text="清空", command=self._clear_log,
            bg=self.surface, fg=self.subtext, font=self._font(9),
            relief="flat", padx=8, cursor="hand2",
        ).pack(side="right")

        self.log_box = scrolledtext.ScrolledText(
            self, wrap="word", state="disabled",
            bg="#13131f", fg=self.text_color,
            font=("Menlo", 11) if sys.platform == "darwin" else ("Consolas", 10),
            relief="flat", padx=10, pady=10,
            insertbackground=self.text_color,
        )
        self.log_box.pack(fill="both", expand=True, padx=20, pady=(0, 6))

        # 配置日志文字颜色标签
        self.log_box.tag_config("info", foreground=self.text_color)
        self.log_box.tag_config("ok", foreground=self.accent2)
        self.log_box.tag_config("warn", foreground="#f9e2af")
        self.log_box.tag_config("err", foreground="#f38ba8")
        self.log_box.tag_config("result", foreground="#cba6f7")

        # ── 底部保存路径 ──
        self.save_var = tk.StringVar(value="")
        bottom = tk.Frame(self, bg=self.bg)
        bottom.pack(fill="x", padx=20, pady=(0, 12))
        tk.Label(bottom, text="输出位置:", font=self._font(9),
                 bg=self.bg, fg=self.subtext).pack(side="left")
        tk.Label(bottom, textvariable=self.save_var, font=self._font(9),
                 bg=self.bg, fg=self.accent2).pack(side="left", padx=6)

    # ── 辅助 ──────────────────────────────────────────────────────────────
    def _font(self, size=11, weight="normal"):
        face = "SF Pro Text" if sys.platform == "darwin" else "Microsoft YaHei"
        return (face, size, weight)

    def _browse(self):
        filetypes = [
            ("音频文件", "*.mp3 *.wav *.m4a *.flac *.ogg *.aac *.wma *.mp4 *.mkv"),
            ("所有文件", "*.*"),
        ]
        path = filedialog.askopenfilename(title="选择音频文件", filetypes=filetypes)
        if path:
            self.file_var.set(path)

    def _clear_log(self):
        self.log_box.configure(state="normal")
        self.log_box.delete("1.0", "end")
        self.log_box.configure(state="disabled")
        self.save_var.set("")

    def _append_log(self, text: str, tag="info"):
        self.log_box.configure(state="normal")
        self.log_box.insert("end", text, tag)
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

    # ── 转录逻辑 ──────────────────────────────────────────────────────────
    def _start(self):
        if self._running:
            return
        audio_path = self.file_var.get().strip()
        if not audio_path:
            messagebox.showwarning("提示", "请先选择音频文件")
            return
        if not os.path.exists(audio_path):
            messagebox.showerror("错误", f"文件不存在:\n{audio_path}")
            return

        self._running = True
        self.start_btn.configure(state="disabled", text="转录中…")
        self.browse_btn.configure(state="disabled")
        self.progress.start(12)
        self.status_var.set("正在运行…")
        self.save_var.set("")

        # 重定向 stdout / stderr → 队列
        sys.stdout = QueueWriter(self._log_queue)
        sys.stderr = QueueWriter(self._log_queue)

        self._worker_thread = threading.Thread(
            target=self._run_transcribe, args=(audio_path,), daemon=True
        )
        self._worker_thread.start()

    def _run_transcribe(self, audio_path: str):
        """在后台线程中执行转录"""
        try:
            # 延迟导入，避免启动时卡顿
            from funasr import AutoModel
            from funasr.utils.postprocess_utils import rich_transcription_postprocess
            import torch

            def get_device():
                if torch.backends.mps.is_available():
                    return "mps"
                elif torch.cuda.is_available():
                    return "cuda:0"
                return "cpu"

            def clean_text(text):
                cleaned = re.sub(r'<\s*\|\s*[^|]+\s*\|\s*>', '', text)
                cleaned = re.sub(r'[ \t]+', ' ', cleaned)
                cleaned = re.sub(r'([。！？；])([^\n])', r'\1\n\2', cleaned)
                cleaned = re.sub(r'\n{3,}', '\n\n', cleaned)
                cleaned = '\n'.join(line.strip() for line in cleaned.split('\n'))
                return cleaned

            device = get_device()
            print(f"使用设备: {device}")
            print("正在加载模型（首次运行会自动下载约 1GB，后续使用本地缓存）…\n")

            model = AutoModel(
                model="iic/SenseVoiceSmall",
                trust_remote_code=True,
                vad_model="fsmn-vad",
                vad_kwargs={"max_single_segment_time": 30000},
                punc_model="ct-punc",
                device=device,
                disable_update=True,
            )

            print(f"开始识别: {os.path.basename(audio_path)}\n")
            res = model.generate(
                input=audio_path,
                cache={},
                language="auto",
                use_itn=True,
                batch_size_s=60,
                merge_vad=True,
                merge_length_s=15,
            )

            raw_text = rich_transcription_postprocess(res[0]["text"])
            cleaned_text = clean_text(raw_text)

            # 保存结果
            output_dir = os.path.join(os.path.dirname(os.path.abspath(audio_path)), "ASR输出")
            os.makedirs(output_dir, exist_ok=True)
            audio_name = os.path.splitext(os.path.basename(audio_path))[0]
            ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = os.path.join(output_dir, f"{audio_name}_转录_{ts}.txt")
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(cleaned_text)

            self._log_queue.put(("result", cleaned_text))
            self._log_queue.put(("saved", output_path))

        except Exception as e:
            self._log_queue.put(("error", str(e)))
        finally:
            self._log_queue.put(("done", None))

    # ── 队列轮询（主线程更新 UI）──────────────────────────────────────────
    def _poll_queue(self):
        try:
            while True:
                kind, data = self._log_queue.get_nowait()
                if kind == "log":
                    # 判断关键词着色
                    if any(k in data for k in ("错误", "Error", "error", "Exception")):
                        self._append_log(data, "err")
                    elif any(k in data for k in ("警告", "Warning", "warning")):
                        self._append_log(data, "warn")
                    elif any(k in data for k in ("成功", "完成", "已保存", "识别结果")):
                        self._append_log(data, "ok")
                    else:
                        self._append_log(data, "info")
                elif kind == "result":
                    self._append_log("\n" + "─" * 50 + "\n识别结果:\n" + "─" * 50 + "\n", "ok")
                    self._append_log(data + "\n", "result")
                elif kind == "saved":
                    self._append_log(f"\n✅ 已保存到: {data}\n", "ok")
                    self.save_var.set(data)
                elif kind == "error":
                    self._append_log(f"\n❌ 出错了: {data}\n", "err")
                elif kind == "done":
                    self._on_done()
        except queue.Empty:
            pass
        self.after(80, self._poll_queue)

    def _on_done(self):
        self._running = False
        # 恢复 stdout/stderr
        sys.stdout = sys.__stdout__
        sys.stderr = sys.__stderr__

        self.progress.stop()
        self.progress["value"] = 0
        self.status_var.set("就绪")
        self.start_btn.configure(state="normal", text="▶  开始转录")
        self.browse_btn.configure(state="normal")


# ── 入口 ─────────────────────────────────────────────────────────────────
def main():
    app = ASRApp()
    app.mainloop()


if __name__ == "__main__":
    main()
