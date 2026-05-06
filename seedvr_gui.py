"""Tkinter GUI launcher for ByteDance-Seed SeedVR/SeedVR2.

The launcher intentionally keeps SeedVR as an external checkout because the model
runtime depends on CUDA/PyTorch, optional flash-attn/apex wheels, and large model
weights that should be managed in the target GPU environment.
"""
from __future__ import annotations

import os
import queue
import shlex
import subprocess
import threading
from pathlib import Path
from tkinter import BooleanVar, StringVar, Tk, filedialog, messagebox, scrolledtext, ttk

SEEDVR_REPO_URL = "https://github.com/ByteDance-Seed/SeedVR.git"
DEFAULT_HF_REPO = "ByteDance-Seed/SeedVR2-3B"


def quote_arg(value: str) -> str:
    """Quote a shell argument for display and copy/paste use."""
    if os.name == "nt":
        return subprocess.list2cmdline([value])
    return shlex.quote(value)


class SeedVRGui:
    """Small desktop GUI that prepares and launches SeedVR commands."""

    def __init__(self, root: Tk) -> None:
        self.root = root
        self.root.title("SeedVR / SeedVR2 高清放大可视化工具")
        self.root.geometry("1080x760")
        self.process: subprocess.Popen[str] | None = None
        self.log_queue: queue.Queue[str] = queue.Queue()

        cwd = Path.cwd()
        self.repo_dir = StringVar(value=str(cwd / "SeedVR"))
        self.input_path = StringVar(value="")
        self.output_dir = StringVar(value=str(cwd / "outputs"))
        self.ckpt_dir = StringVar(value=str(cwd / "ckpts"))
        self.python_cmd = StringVar(value="python")
        self.torchrun_cmd = StringVar(value="torchrun")
        self.hf_repo = StringVar(value=DEFAULT_HF_REPO)
        self.model_variant = StringVar(value="SeedVR2-3B")
        self.output_h = StringVar(value="720")
        self.output_w = StringVar(value="1280")
        self.seed = StringVar(value="42")
        self.num_gpus = StringVar(value="1")
        self.sp_size = StringVar(value="1")
        self.extra_args = StringVar(value="")
        self.install_flash = BooleanVar(value=False)
        self.install_apex = BooleanVar(value=False)

        self._build_ui()
        self.root.after(120, self._drain_logs)
        self._refresh_command_preview()

    def _build_ui(self) -> None:
        pad = {"padx": 8, "pady": 5}
        main = ttk.Frame(self.root)
        main.pack(fill="both", expand=True, padx=10, pady=10)

        paths = ttk.LabelFrame(main, text="路径")
        paths.pack(fill="x", **pad)
        self._path_row(paths, "SeedVR 仓库目录", self.repo_dir, self._choose_repo_dir, 0)
        self._path_row(paths, "输入视频/文件夹", self.input_path, self._choose_input, 1)
        self._path_row(paths, "输出目录", self.output_dir, self._choose_output_dir, 2)
        self._path_row(paths, "模型权重目录", self.ckpt_dir, self._choose_ckpt_dir, 3)

        runtime = ttk.LabelFrame(main, text="运行环境")
        runtime.pack(fill="x", **pad)
        self._entry_row(runtime, "Python 命令", self.python_cmd, 0, width=18)
        self._entry_row(runtime, "torchrun 命令", self.torchrun_cmd, 0, column=2, width=18)
        self._entry_row(runtime, "Hugging Face 模型", self.hf_repo, 1, width=38)
        ttk.Checkbutton(runtime, text="安装 flash-attn", variable=self.install_flash).grid(row=1, column=2, sticky="w", **pad)
        ttk.Checkbutton(runtime, text="安装 apex wheel（需自行放到仓库根目录）", variable=self.install_apex).grid(row=1, column=3, sticky="w", **pad)

        options = ttk.LabelFrame(main, text="推理参数")
        options.pack(fill="x", **pad)
        ttk.Label(options, text="模型").grid(row=0, column=0, sticky="w", **pad)
        model_box = ttk.Combobox(options, textvariable=self.model_variant, values=["SeedVR2-3B", "SeedVR2-7B", "SeedVR-3B"], width=18, state="readonly")
        model_box.grid(row=0, column=1, sticky="w", **pad)
        model_box.bind("<<ComboboxSelected>>", lambda _event: self._refresh_command_preview())
        self._entry_row(options, "输出高度", self.output_h, 0, column=2, width=10)
        self._entry_row(options, "输出宽度", self.output_w, 0, column=4, width=10)
        self._entry_row(options, "随机种子", self.seed, 1, width=10)
        self._entry_row(options, "GPU 数量", self.num_gpus, 1, column=2, width=10)
        self._entry_row(options, "SP size", self.sp_size, 1, column=4, width=10)
        self._entry_row(options, "额外参数", self.extra_args, 2, width=70)

        actions = ttk.Frame(main)
        actions.pack(fill="x", **pad)
        for text, command in [
            ("克隆/更新 SeedVR", self.clone_or_update),
            ("安装依赖", self.install_dependencies),
            ("下载模型权重", self.download_checkpoint),
            ("开始推理", self.run_inference),
            ("停止", self.stop_process),
            ("复制命令", self.copy_command),
        ]:
            ttk.Button(actions, text=text, command=command).pack(side="left", padx=5)

        preview_frame = ttk.LabelFrame(main, text="将要执行的推理命令")
        preview_frame.pack(fill="x", **pad)
        self.preview = scrolledtext.ScrolledText(preview_frame, height=4, wrap="word")
        self.preview.pack(fill="x", padx=8, pady=8)

        log_frame = ttk.LabelFrame(main, text="日志")
        log_frame.pack(fill="both", expand=True, **pad)
        self.log = scrolledtext.ScrolledText(log_frame, wrap="word")
        self.log.pack(fill="both", expand=True, padx=8, pady=8)

        for variable in [self.repo_dir, self.input_path, self.output_dir, self.python_cmd, self.torchrun_cmd, self.model_variant, self.output_h, self.output_w, self.seed, self.num_gpus, self.sp_size, self.extra_args]:
            variable.trace_add("write", lambda *_args: self._refresh_command_preview())

    def _path_row(self, parent: ttk.Frame, label: str, variable: StringVar, command, row: int) -> None:
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", padx=8, pady=5)
        ttk.Entry(parent, textvariable=variable, width=98).grid(row=row, column=1, sticky="ew", padx=8, pady=5)
        ttk.Button(parent, text="选择", command=command).grid(row=row, column=2, padx=8, pady=5)
        parent.columnconfigure(1, weight=1)

    def _entry_row(self, parent: ttk.Frame, label: str, variable: StringVar, row: int, column: int = 0, width: int = 20) -> None:
        ttk.Label(parent, text=label).grid(row=row, column=column, sticky="w", padx=8, pady=5)
        ttk.Entry(parent, textvariable=variable, width=width).grid(row=row, column=column + 1, sticky="w", padx=8, pady=5)

    def _choose_repo_dir(self) -> None:
        self._set_dir(self.repo_dir)

    def _choose_output_dir(self) -> None:
        self._set_dir(self.output_dir)

    def _choose_ckpt_dir(self) -> None:
        self._set_dir(self.ckpt_dir)

    def _set_dir(self, variable: StringVar) -> None:
        path = filedialog.askdirectory()
        if path:
            variable.set(path)

    def _choose_input(self) -> None:
        choice = messagebox.askyesno("输入类型", "选择“是”来选视频文件；选择“否”来选文件夹。")
        if choice:
            path = filedialog.askopenfilename(title="选择输入视频")
        else:
            path = filedialog.askdirectory(title="选择输入文件夹")
        if path:
            self.input_path.set(path)

    def _inference_script(self) -> str:
        mapping = {
            "SeedVR2-3B": "projects/inference_seedvr2_3b.py",
            "SeedVR2-7B": "projects/inference_seedvr2_7b.py",
            "SeedVR-3B": "projects/inference_seedvr_3b.py",
        }
        return mapping.get(self.model_variant.get(), "projects/inference_seedvr2_3b.py")

    def _inference_args(self) -> list[str]:
        args = [
            self.torchrun_cmd.get().strip() or "torchrun",
            f"--nproc-per-node={self.num_gpus.get().strip() or '1'}",
            self._inference_script(),
            "--video_path",
            self.input_path.get().strip(),
            "--output_dir",
            self.output_dir.get().strip(),
            "--seed",
            self.seed.get().strip() or "42",
            "--res_h",
            self.output_h.get().strip() or "720",
            "--res_w",
            self.output_w.get().strip() or "1280",
            "--sp_size",
            self.sp_size.get().strip() or "1",
        ]
        extra = self.extra_args.get().strip()
        if extra:
            args.extend(shlex.split(extra, posix=os.name != "nt"))
        return args

    def _refresh_command_preview(self) -> None:
        if not hasattr(self, "preview"):
            return
        command = " ".join(quote_arg(part) for part in self._inference_args() if part)
        self.preview.delete("1.0", "end")
        self.preview.insert("1.0", command)

    def _append_log(self, text: str) -> None:
        self.log_queue.put(text)

    def _drain_logs(self) -> None:
        while True:
            try:
                text = self.log_queue.get_nowait()
            except queue.Empty:
                break
            self.log.insert("end", text)
            self.log.see("end")
        self.root.after(120, self._drain_logs)

    def _run_command(self, args: list[str], cwd: str | None = None) -> None:
        if self.process and self.process.poll() is None:
            messagebox.showwarning("任务运行中", "已有任务正在运行，请先停止或等待完成。")
            return

        def worker() -> None:
            self._append_log("\n$ " + " ".join(quote_arg(a) for a in args) + "\n")
            try:
                self.process = subprocess.Popen(
                    args,
                    cwd=cwd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    bufsize=1,
                )
                assert self.process.stdout is not None
                for line in self.process.stdout:
                    self._append_log(line)
                code = self.process.wait()
                self._append_log(f"\n[进程结束，退出码 {code}]\n")
            except FileNotFoundError as exc:
                self._append_log(f"\n[错误] 找不到命令：{exc}\n")
            except Exception as exc:  # GUI boundary: keep unexpected worker errors visible.
                self._append_log(f"\n[错误] {exc}\n")
            finally:
                self.process = None

        threading.Thread(target=worker, daemon=True).start()

    def clone_or_update(self) -> None:
        repo = Path(self.repo_dir.get()).expanduser()
        if (repo / ".git").exists():
            self._run_command(["git", "pull", "--ff-only"], cwd=str(repo))
        else:
            repo.parent.mkdir(parents=True, exist_ok=True)
            self._run_command(["git", "clone", SEEDVR_REPO_URL, str(repo)])

    def install_dependencies(self) -> None:
        repo = Path(self.repo_dir.get()).expanduser()
        commands = [[self.python_cmd.get(), "-m", "pip", "install", "-r", "requirements.txt"]]
        if self.install_flash.get():
            commands.append([self.python_cmd.get(), "-m", "pip", "install", "flash_attn==2.5.9.post1", "--no-build-isolation"])
        if self.install_apex.get():
            commands.append([self.python_cmd.get(), "-m", "pip", "install", "apex-0.1-cp310-cp310-linux_x86_64.whl"])
        script = " && ".join(" ".join(quote_arg(part) for part in command) for command in commands)
        shell_args = ["cmd", "/c", script] if os.name == "nt" else ["bash", "-lc", script]
        self._run_command(shell_args, cwd=str(repo))

    def download_checkpoint(self) -> None:
        ckpt = Path(self.ckpt_dir.get()).expanduser()
        ckpt.mkdir(parents=True, exist_ok=True)
        code = (
            "from huggingface_hub import snapshot_download; "
            f"snapshot_download(repo_id={self.hf_repo.get()!r}, local_dir={str(ckpt)!r}, "
            "local_dir_use_symlinks=False, resume_download=True, "
            "allow_patterns=['*.json','*.safetensors','*.pth','*.bin','*.py','*.md','*.txt'])"
        )
        self._run_command([self.python_cmd.get(), "-c", code])

    def run_inference(self) -> None:
        if not self.input_path.get().strip():
            messagebox.showerror("缺少输入", "请先选择输入视频或文件夹。")
            return
        Path(self.output_dir.get()).mkdir(parents=True, exist_ok=True)
        self._run_command(self._inference_args(), cwd=self.repo_dir.get())

    def stop_process(self) -> None:
        if self.process and self.process.poll() is None:
            self.process.terminate()
            self._append_log("\n[已请求停止当前任务]\n")

    def copy_command(self) -> None:
        command = self.preview.get("1.0", "end").strip()
        self.root.clipboard_clear()
        self.root.clipboard_append(command)
        messagebox.showinfo("已复制", "推理命令已复制到剪贴板。")


def main() -> None:
    root = Tk()
    try:
        root.call("tk", "scaling", 1.25)
    except Exception:
        pass
    SeedVRGui(root)
    root.mainloop()


if __name__ == "__main__":
    main()
