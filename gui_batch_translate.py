import os
import sys
import json
import time
import datetime
import shutil
import subprocess
import threading
import queue
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

try:
    from opencc import OpenCC
except ImportError:
    pass

class BatchTranslateGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Faster Whisper 批量翻譯工具 (GUI 無人值守版)")
        self.root.geometry("850x700")
        self.root.configure(bg="#1e1e2e")
        
        # 執行路徑設定
        if getattr(sys, "frozen", False):
            self.script_dir = os.path.dirname(sys.executable)
        else:
            self.script_dir = os.path.dirname(os.path.abspath(__file__))
            
        self.infer_exe = os.path.join(self.script_dir, "infer.exe")
        self.progress_file = os.path.join(self.script_dir, "translation_progress.json")
        
        # 狀態控制變數
        self.is_running = False
        self.is_cancelled = False
        self.current_process = None
        self.log_queue = queue.Queue()
        
        # 載入歷史選取的資料夾
        last_folder = self.script_dir
        if os.path.exists(self.progress_file):
            try:
                with open(self.progress_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if data and "last_folder" in data:
                        path_val = data["last_folder"]
                        if os.path.exists(path_val):
                            last_folder = path_val
            except Exception:
                pass
        self.last_folder = last_folder
        
        self.setup_styles()
        self.build_ui()
        
        # 啟動日誌更新循環
        self.root.after(100, self.poll_logs)
        
    def setup_styles(self):
        style = ttk.Style()
        style.theme_use('clam')
        
        # 顏色代碼 (Catppuccin Mocha 經典配色)
        self.colors = {
            "bg": "#1e1e2e",
            "card": "#252538",
            "accent": "#89b4fa",
            "accent_hover": "#b4befe",
            "text": "#cdd6f4",
            "subtext": "#a6adc8",
            "text_bg": "#181825",
            "green": "#a6e3a1",
            "red": "#f38ba8",
            "yellow": "#f9e2af",
            "cyan": "#89dceb"
        }
        
        style.configure(".", background=self.colors["bg"], foreground=self.colors["text"], fieldbackground=self.colors["bg"])
        style.configure("TLabel", background=self.colors["bg"], foreground=self.colors["text"], font=("Segoe UI", 10))
        style.configure("Header.TLabel", background=self.colors["bg"], foreground=self.colors["accent"], font=("Segoe UI", 14, "bold"))
        style.configure("Card.TFrame", background=self.colors["card"], relief="flat")
        
        # 按鈕樣式
        style.configure("TButton", background="#313244", foreground=self.colors["text"], borderwidth=0, font=("Segoe UI", 10, "bold"), padding=6)
        style.map("TButton", background=[("active", "#45475a"), ("disabled", "#11111b")], foreground=[("disabled", "#585b70")])
        
        style.configure("Primary.TButton", background=self.colors["accent"], foreground="#11111b", borderwidth=0, font=("Segoe UI", 10, "bold"), padding=6)
        style.map("Primary.TButton", background=[("active", self.colors["accent_hover"]), ("disabled", "#11111b")], foreground=[("disabled", "#585b70")])
        
        style.configure("Cancel.TButton", background=self.colors["red"], foreground="#11111b", borderwidth=0, font=("Segoe UI", 10, "bold"), padding=6)
        style.map("Cancel.TButton", background=[("active", "#f5e0dc"), ("disabled", "#11111b")], foreground=[("disabled", "#585b70")])
        
        # 輸入框與下拉選單
        style.configure("TEntry", fieldbackground="#313244", foreground=self.colors["text"], borderwidth=0)
        style.configure("TCombobox", fieldbackground="#313244", background="#313244", foreground=self.colors["text"], arrowcolor=self.colors["text"])
        style.map("TCombobox", fieldbackground=[("readonly", "#313244")], selectbackground=[("readonly", "#45475a")])
        
        # 進度條
        style.configure("TProgressbar", thickness=15, troughcolor="#313244", background=self.colors["accent"])
        
        # 複選框
        style.configure("TCheckbutton", background=self.colors["bg"], foreground=self.colors["text"])
        style.map("TCheckbutton", background=[("active", self.colors["bg"])])
        
    def build_ui(self):
        # 主容器
        main_container = tk.Frame(self.root, bg=self.colors["bg"])
        main_container.pack(fill=tk.BOTH, expand=True, padx=20, pady=15)
        
        # 標題
        title_label = ttk.Label(main_container, text="🎙️ Faster Whisper 批量翻譯工具 (GUI 無人值守版)", style="Header.TLabel")
        title_label.pack(anchor=tk.W, pady=(0, 15))
        
        # 1. 資料夾選擇卡片
        folder_card = ttk.Frame(main_container, style="Card.TFrame", padding=15)
        folder_card.pack(fill=tk.X, pady=(0, 10))
        
        folder_title = ttk.Label(folder_card, text="選擇目標資料夾（將遞迴掃描所有子資料夾）", font=("Segoe UI", 10, "bold"), background=self.colors["card"])
        folder_title.pack(anchor=tk.W, pady=(0, 5))
        
        folder_select_frame = tk.Frame(folder_card, bg=self.colors["card"])
        folder_select_frame.pack(fill=tk.X)
        
        self.folder_var = tk.StringVar(value=self.last_folder)
        self.folder_entry = tk.Entry(folder_select_frame, textvariable=self.folder_var, bg="#313244", fg=self.colors["text"], insertbackground=self.colors["text"], relief="flat", font=("Segoe UI", 10))
        self.folder_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=4, padx=(0, 10))
        
        browse_btn = ttk.Button(folder_select_frame, text="瀏覽...", command=self.browse_folder)
        browse_btn.pack(side=tk.RIGHT)
        
        # 2. 選項設定卡片
        options_card = ttk.Frame(main_container, style="Card.TFrame", padding=15)
        options_card.pack(fill=tk.X, pady=(0, 10))
        
        options_title = ttk.Label(options_card, text="翻譯參數與策略設定", font=("Segoe UI", 10, "bold"), background=self.colors["card"])
        options_title.pack(anchor=tk.W, pady=(0, 10))
        
        # 格線排列選項
        grid_frame = tk.Frame(options_card, bg=self.colors["card"])
        grid_frame.pack(fill=tk.X)
        
        # A. 執行裝置
        ttk.Label(grid_frame, text="執行裝置 (Device):", background=self.colors["card"]).grid(row=0, column=0, sticky=tk.W, pady=5, padx=(0, 10))
        self.device_var = tk.StringVar(value="cuda")
        device_combo = ttk.Combobox(grid_frame, textvariable=self.device_var, values=["cuda", "cpu"], state="readonly", width=12)
        device_combo.grid(row=0, column=1, sticky=tk.W, pady=5, padx=(0, 30))
        
        # B. 任務類型
        ttk.Label(grid_frame, text="任務類型 (Task):", background=self.colors["card"]).grid(row=0, column=2, sticky=tk.W, pady=5, padx=(0, 10))
        self.task_var = tk.StringVar(value="translate")
        task_combo = ttk.Combobox(grid_frame, textvariable=self.task_var, values=["translate", "transcribe"], state="readonly", width=12)
        task_combo.grid(row=0, column=3, sticky=tk.W, pady=5, padx=(0, 30))
        
        # C. 字幕格式
        ttk.Label(grid_frame, text="輸出格式 (Formats):", background=self.colors["card"]).grid(row=1, column=0, sticky=tk.W, pady=5, padx=(0, 10))
        self.formats_var = tk.StringVar(value="srt")
        formats_combo = ttk.Combobox(grid_frame, textvariable=self.formats_var, values=["srt", "srt,vtt,lrc", "srt,vtt", "lrc"], state="readonly", width=12)
        formats_combo.grid(row=1, column=1, sticky=tk.W, pady=5, padx=(0, 30))
        
        # D. 批次加速
        self.batch_var = tk.BooleanVar(value=True)
        batch_chk = ttk.Checkbutton(grid_frame, text="啟用批次推理加速 (Batching)", variable=self.batch_var, style="TCheckbutton")
        batch_chk.grid(row=1, column=2, columnspan=2, sticky=tk.W, pady=5)
        
        # E. 現有字幕處理策略
        ttk.Label(grid_frame, text="現有字幕處理:", background=self.colors["card"]).grid(row=2, column=0, sticky=tk.W, pady=10, padx=(0, 10))
        self.strategy_var = tk.StringVar(value="backup")
        strategy_combo = ttk.Combobox(grid_frame, textvariable=self.strategy_var, values=["backup", "skip", "overwrite"], state="readonly", width=15)
        strategy_combo.grid(row=2, column=1, columnspan=2, sticky=tk.W, pady=10)
        # 設定下拉選單中文對應顯示的 tooltip 提示
        strategy_tip = ttk.Label(grid_frame, text="* 備份: 移至 SRT 子目錄後重翻 | 跳過: 已有字幕就不翻譯 | 覆蓋: 直接蓋寫", font=("Segoe UI", 9), foreground=self.colors["subtext"], background=self.colors["card"])
        strategy_tip.grid(row=2, column=2, columnspan=3, sticky=tk.W, pady=10, padx=(30, 0))
        
        # F. 忽略歷史進度
        self.ignore_history_var = tk.BooleanVar(value=False)
        ignore_chk = ttk.Checkbutton(grid_frame, text="忽略歷史翻譯進度記錄 (重新掃描所有檔案)", variable=self.ignore_history_var, style="TCheckbutton")
        ignore_chk.grid(row=3, column=0, columnspan=4, sticky=tk.W, pady=5)
        
        # G. 簡繁轉換設定
        self.opencc_enable_var = tk.BooleanVar(value=False)
        self.opencc_enable_chk = ttk.Checkbutton(grid_frame, text="啟用簡繁轉換 (OpenCC)", variable=self.opencc_enable_var, style="TCheckbutton", command=self.toggle_opencc_mode)
        self.opencc_enable_chk.grid(row=4, column=0, columnspan=2, sticky=tk.W, pady=5)
        
        ttk.Label(grid_frame, text="轉換方式:", background=self.colors["card"]).grid(row=4, column=2, sticky=tk.W, pady=5, padx=(0, 10))
        self.opencc_mode_var = tk.StringVar()
        self.opencc_modes = {
            "簡體 ➔ 台灣正體 (含詞彙轉換)": "s2twp",
            "簡體 ➔ 繁體字對字": "s2t",
            "簡體 ➔ 香港繁體 (含詞彙轉換)": "s2hk",
            "繁體 ➔ 簡體": "t2s"
        }
        self.opencc_mode_combo = ttk.Combobox(
            grid_frame, 
            textvariable=self.opencc_mode_var, 
            values=list(self.opencc_modes.keys()), 
            state="readonly", 
            width=28
        )
        self.opencc_mode_combo.set("簡體 ➔ 台灣正體 (含詞彙轉換)")
        self.opencc_mode_combo.grid(row=4, column=3, columnspan=2, sticky=tk.W, pady=5)
        
        # 初始狀態為禁用
        self.toggle_opencc_mode()
        
        # 3. 進度與控制卡片
        control_card = ttk.Frame(main_container, style="Card.TFrame", padding=15)
        control_card.pack(fill=tk.X, pady=(0, 10))
        
        control_frame = tk.Frame(control_card, bg=self.colors["card"])
        control_frame.pack(fill=tk.X)
        
        # 動作按鈕
        self.start_btn = ttk.Button(control_frame, text="▶  開始批次翻譯", style="Primary.TButton", command=self.start_translation)
        self.start_btn.pack(side=tk.LEFT, padx=(0, 15))
        
        self.cancel_btn = ttk.Button(control_frame, text="⏹  取消任務", style="Cancel.TButton", state=tk.DISABLED, command=self.cancel_translation)
        self.cancel_btn.pack(side=tk.LEFT)
        
        # 進度標籤
        self.status_var = tk.StringVar(value="就緒")
        self.status_label = ttk.Label(control_frame, textvariable=self.status_var, font=("Segoe UI", 10, "bold"), background=self.colors["card"])
        self.status_label.pack(side=tk.RIGHT, padx=10)
        
        # 進度條
        self.progress_var = tk.DoubleVar(value=0)
        self.progress_bar = ttk.Progressbar(control_card, variable=self.progress_var, maximum=100, mode="determinate")
        self.progress_bar.pack(fill=tk.X, pady=(10, 0))
        
        # 4. 日誌輸出卡片
        log_title_frame = tk.Frame(main_container, bg=self.colors["bg"])
        log_title_frame.pack(fill=tk.X, pady=(5, 2))
        ttk.Label(log_title_frame, text="執行日誌輸出", font=("Segoe UI", 10, "bold")).pack(side=tk.LEFT)
        
        clear_btn = ttk.Button(log_title_frame, text="清除日誌", width=10, command=self.clear_logs)
        clear_btn.pack(side=tk.RIGHT)
        
        log_frame = tk.Frame(main_container, bg=self.colors["text_bg"])
        log_frame.pack(fill=tk.BOTH, expand=True)
        
        self.log_text = tk.Text(log_frame, bg=self.colors["text_bg"], fg=self.colors["text"], insertbackground=self.colors["text"], wrap=tk.WORD, font=("Consolas", 10), relief="flat")
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        scrollbar = ttk.Scrollbar(log_frame, orient=tk.VERTICAL, command=self.log_text.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.log_text.configure(yscrollcommand=scrollbar.set)
        
        # 設置顏色標籤
        self.log_text.tag_config("green", foreground=self.colors["green"])
        self.log_text.tag_config("red", foreground=self.colors["red"])
        self.log_text.tag_config("yellow", foreground=self.colors["yellow"])
        self.log_text.tag_config("cyan", foreground=self.colors["cyan"])
        
    def browse_folder(self):
        selected = filedialog.askdirectory(initialdir=self.folder_var.get())
        if selected:
            self.folder_var.set(selected)
            
    def toggle_opencc_mode(self):
        if self.opencc_enable_var.get():
            self.opencc_mode_combo.configure(state="readonly")
        else:
            self.opencc_mode_combo.configure(state="disabled")
            
    def clear_logs(self):
        self.log_text.delete("1.0", tk.END)
        
    def append_log(self, text, tag=None):
        self.log_queue.put(("log", (text, tag)))
        
    def set_status(self, text):
        self.log_queue.put(("status", text))
        
    def set_progress(self, value):
        self.log_queue.put(("progress", value))
        
    def poll_logs(self):
        """定時輪詢日誌佇列更新 GUI"""
        try:
            while True:
                msg_type, data = self.log_queue.get_nowait()
                if msg_type == "log":
                    text, tag = data
                    self.log_text.insert(tk.END, text + "\n", tag)
                    self.log_text.see(tk.END)
                elif msg_type == "status":
                    self.status_var.set(data)
                elif msg_type == "progress":
                    self.progress_var.set(data)
                elif msg_type == "done":
                    self.finish_translation()
        except queue.Empty:
            pass
        self.root.after(50, self.poll_logs)
        
    def start_translation(self):
        if self.is_running:
            return
            
        target_folder = self.folder_var.get()
        if not target_folder or not os.path.exists(target_folder):
            messagebox.showerror("錯誤", "指定的目標資料夾不存在！")
            return
            
        if not os.path.exists(self.infer_exe):
            messagebox.showerror("錯誤", f"找不到 {self.infer_exe}！請確保此程式與 infer.exe 放在同一個目錄中。")
            return
            
        if self.opencc_enable_var.get():
            try:
                from opencc import OpenCC
            except ImportError:
                messagebox.showerror(
                    "缺少必要套件", 
                    "您啟用了簡繁轉換，但系統找不到 'opencc-python-reimplemented' 套件。\n\n"
                    "請在終端機 (PowerShell/CMD) 執行以下指令進行安裝：\n"
                    "pip install opencc-python-reimplemented"
                )
                return
                
        self.is_running = True
        self.is_cancelled = False
        self.start_btn.configure(state=tk.DISABLED)
        self.cancel_btn.configure(state=tk.NORMAL)
        self.folder_entry.configure(state=tk.DISABLED)
        
        # 啟動背景工作執行緒
        threading.Thread(target=self.run_batch_job, args=(target_folder,), daemon=True).start()
        
    def cancel_translation(self):
        if not self.is_running:
            return
            
        self.is_cancelled = True
        self.append_log("🛑 正在取消任務，等待當前處理中的檔案結束...", "red")
        self.set_status("取消中...")
        
        if self.current_process:
            try:
                self.current_process.terminate()
                self.current_process.kill()
            except Exception:
                pass
                
    def finish_translation(self):
        self.is_running = False
        self.start_btn.configure(state=tk.NORMAL)
        self.cancel_btn.configure(state=tk.DISABLED)
        self.folder_entry.configure(state=tk.NORMAL)
        
    def run_batch_job(self, target_folder):
        try:
            self.append_log("===================================================", "cyan")
            self.append_log("🚀 啟動批量語音轉字幕工具 - 無人值守 GUI 版", "cyan")
            self.append_log("===================================================", "cyan")
            
            # 1. 載入歷史進度
            completed_files = {}
            if not self.ignore_history_var.get() and os.path.exists(self.progress_file):
                try:
                    with open(self.progress_file, "r", encoding="utf-8") as f:
                        data = json.load(f)
                        if data and "completed_files" in data:
                            for path in data["completed_files"]:
                                norm_path = path.replace("/", "\\").lower()
                                completed_files[norm_path] = path
                    self.append_log(f"📋 載入歷史翻譯進度，共 {len(completed_files)} 個檔案已完成。", "cyan")
                except Exception as e:
                    self.append_log(f"⚠️ 讀取歷史進度檔失敗，將重新建立紀錄: {str(e)}", "yellow")
            
            # 2. 儲存當前資料夾路徑至歷史紀錄
            self.save_last_folder(target_folder, completed_files)
            
            # 2. 遞迴掃描符合的音視頻檔案
            self.append_log("🔍 正在掃描資料夾，請稍候...", "cyan")
            extensions = {".mp3", ".wav", ".flac", ".m4a", ".aac", ".ogg", ".wma", ".mp4", ".mkv", ".avi", ".mov", ".webm", ".flv", ".wmv"}
            media_files = []
            
            for root, _, files in os.walk(target_folder):
                for file in files:
                    ext = os.path.splitext(file)[1].lower()
                    if ext in extensions:
                        full_path = os.path.join(root, file)
                        media_files.append(full_path)
                        
            if not media_files:
                self.append_log("❌ 在該資料夾及其子資料夾中未找到任何符合的音視頻檔案！", "yellow")
                self.set_status("無符合檔案")
                self.log_queue.put(("done", None))
                return
                
            self.append_log(f"📂 共找到 {len(media_files)} 個音視頻檔案。", "green")
            
            # 3. 過濾已完成的檔案
            pending_files = []
            for file_path in media_files:
                norm_path = file_path.replace("/", "\\").lower()
                if self.ignore_history_var.get() or norm_path not in completed_files:
                    pending_files.append(file_path)
                    
            if not pending_files:
                self.append_log("🎉 所有找到的檔案均已翻譯完成！", "green")
                self.set_status("已全部完成")
                self.set_progress(100)
                self.log_queue.put(("done", None))
                return
                
            total_pending = len(pending_files)
            self.append_log(f"📝 過濾後，共有 {total_pending} 個未翻譯檔案等待處理。", "green")
            
            success_count = 0
            fail_count = 0
            
            # 4. 開始處理佇列
            for idx, file_path in enumerate(pending_files):
                if self.is_cancelled:
                    self.append_log("🛑 任務已被使用者手動中止。", "red")
                    break
                    
                current_num = idx + 1
                self.set_status(f"處理中: {current_num} / {total_pending}")
                self.set_progress(int((idx / total_pending) * 100))
                
                self.append_log(f"\n---------------------------------------------------", "cyan")
                self.append_log(f"[{current_num} / {total_pending}] 正在處理: {file_path}", "cyan")
                
                # A. 檢查字幕策略
                base_dir = os.path.dirname(file_path)
                file_name = os.path.basename(file_path)
                base_name = os.path.splitext(file_name)[0]
                
                srt_path = os.path.join(base_dir, base_name + ".srt")
                strategy = self.strategy_var.get()
                
                # 如果是 Skip 且 srt 已存在
                if strategy == "skip" and os.path.exists(srt_path):
                    self.append_log("   [跳過] 偵測到現有字幕檔已存在，跳過翻譯。", "yellow")
                    success_count += 1
                    # 直接記錄到進度表
                    self.record_progress(file_path, completed_files)
                    continue
                    
                # 如果是 Backup 且 srt 已存在，將其移到 SRT 備份目錄中
                if strategy == "backup" and os.path.exists(srt_path):
                    backup_dir = os.path.join(base_dir, "SRT")
                    os.makedirs(backup_dir, exist_ok=True)
                    backup_path = os.path.join(backup_dir, base_name + ".srt")
                    
                    if os.path.exists(backup_path):
                        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                        backup_path = os.path.join(backup_dir, f"{base_name}_backup_{timestamp}.srt")
                        
                    try:
                        shutil.move(srt_path, backup_path)
                        self.append_log(f"   [備份] 發現已存在字幕，已移至: {backup_path}", "yellow")
                    except Exception as e:
                        self.append_log(f"   [警告] 備份舊字幕失敗: {str(e)}", "red")
                
                # B. 調用 infer.exe 執行
                cmd = [
                    self.infer_exe,
                    f"--audio_suffixes=mp3,wav,flac,m4a,aac,ogg,wma,mp4,mkv,avi,mov,webm,flv,wmv",
                    f"--sub_formats={self.formats_var.get()}",
                    f"--device={self.device_var.get()}",
                    f"--task={self.task_var.get()}"
                ]
                
                # 判斷並解析對應任務的模型路徑
                task = self.task_var.get()
                model_name = "whisper-large-v2-translate-zh-v0.2-st-ct2" if task == "translate" else "whisper-ja-1.5B-ct2"
                model_dir = os.path.join(self.script_dir, "models", model_name)
                
                selected_model_path = None
                
                # 檢查模型目錄及檔案完整性
                required_files = ["model.bin", "config.json", "vocabulary.json", "tokenizer.json", "preprocessor_config.json"]
                missing_files = []
                
                if os.path.isdir(model_dir):
                    for req_file in required_files:
                        check_path = os.path.join(model_dir, req_file)
                        if not os.path.exists(check_path):
                            missing_files.append(req_file)
                else:
                    missing_files = required_files.copy()
                
                # 如果有缺檔案，則發出警告提示
                if missing_files:
                    download_url = (
                        "https://huggingface.co/chickenrice0721/whisper-large-v2-translate-zh-v0.2-st-ct2"
                        if task == "translate" else
                        "https://huggingface.co/Jim6789/whisper-ja-1.5B-ct2"
                    )
                    msg = (
                        f"   [警告] 偵測到模型資料夾 {model_name} 缺少以下必要檔案：\n"
                        f"          {', '.join(missing_files)}\n"
                        f"          請前往以下網址下載完整檔案並放入該資料夾中：\n"
                        f"          下載網址: {download_url}"
                    )
                    self.append_log(msg, "red")
                    
                    # 在 GUI 主執行緒非同步彈出警告框
                    self.root.after(0, lambda: messagebox.showwarning(
                        "缺少模型檔案",
                        f"偵測到模型資料夾缺少必要的模型或設定檔！\n\n"
                        f"缺少檔案：{', '.join(missing_files)}\n\n"
                        f"請前往以下網址下載完整檔案並放入 {model_name} 資料夾中：\n"
                        f"{download_url}"
                    ))
                
                # 判斷是否要使用該子目錄（只有在 model.bin 存在時才使用它，否則降級為預設 models 目錄）
                if not os.path.isdir(model_dir) or "model.bin" in missing_files:
                    self.append_log(f"   [提示] 因缺少 model.bin，將使用預設 models 資料夾模型。", "yellow")
                    selected_model_path = None
                else:
                    selected_model_path = model_dir
                    self.append_log(f"   [系統] 使用對應任務之模型: {model_name}", "cyan")
                
                if selected_model_path:
                    cmd.append(f"--model_name_or_path={selected_model_path}")
                
                if self.batch_var.get():
                    cmd.append("--enable_batching")
                    cmd.append("--max_batch_size=8")
                    
                if strategy == "overwrite":
                    cmd.append("--overwrite")
                    
                cmd.append(file_path)
                
                self.append_log("   開始執行翻譯核心程式...", "subtext")
                
                try:
                    # Windows 下不顯示控制台視窗啟動子行程
                    startupinfo = subprocess.STARTUPINFO()
                    startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                    
                    self.current_process = subprocess.Popen(
                        cmd,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.STDOUT,
                        text=True,
                        encoding="utf-8",
                        errors="replace",
                        startupinfo=startupinfo
                    )
                    
                    # 即時讀取輸出
                    while True:
                        if self.is_cancelled:
                            break
                        line = self.current_process.stdout.readline()
                        if not line:
                            break
                        line_str = line.strip()
                        if line_str:
                            # 判定輸出的訊息類別給予不同顏色
                            if "error" in line_str.lower() or "exception" in line_str.lower():
                                self.append_log("   " + line_str, "red")
                            elif "writing" in line_str.lower() or "success" in line_str.lower():
                                self.append_log("   " + line_str, "green")
                            elif "processing" in line_str.lower() or "attempting" in line_str.lower():
                                self.append_log("   " + line_str, "cyan")
                            else:
                                self.append_log("   " + line_str)
                                
                    self.current_process.wait()
                    exit_code = self.current_process.returncode
                    
                except Exception as e:
                    self.append_log(f"   [出錯] 啟動子行程時發生異常: {str(e)}", "red")
                    exit_code = -1
                
                # C. 檢查結果並記錄進度
                # 檢查是否正常生成了 srt
                if exit_code == 0 and os.path.exists(srt_path):
                    self.append_log("   [成功] 翻譯完成！", "green")
                    if self.opencc_enable_var.get():
                        self.perform_opencc_conversion(file_path)
                    self.record_progress(file_path, completed_files)
                    success_count += 1
                else:
                    if self.is_cancelled:
                        self.append_log("   [取消] 當前檔案已因使用者取消而終止。", "yellow")
                        fail_count += 1
                        break
                    else:
                        self.append_log(f"   [失敗] 翻譯未成功結束。(ExitCode: {exit_code})", "red")
                        self.append_log("   [無人值守模式] 將自動跳過此檔案並處理下一個...", "yellow")
                        fail_count += 1
            
            # 5. 報告結果
            self.set_progress(100)
            self.append_log("\n===================================================", "green")
            self.append_log("                  批量翻譯任務結束                 ", "green")
            self.append_log("===================================================", "green")
            self.append_log(f"   成功完成: {success_count} 個檔案", "green")
            self.append_log(f"   翻譯失敗: {fail_count} 個檔案", "red" if fail_count > 0 else "green")
            self.append_log(f"   進度歷史已保存至: {self.progress_file}", "cyan")
            self.append_log("===================================================", "green")
            
            if self.is_cancelled:
                self.set_status("已手動中止")
            else:
                self.set_status("任務已完成")
                
        except Exception as ex:
            self.append_log(f"💥 批次任務發生非預期錯誤: {str(ex)}", "red")
            self.set_status("出錯中止")
        finally:
            self.log_queue.put(("done", None))
            
    def perform_opencc_conversion(self, file_path):
        """對產生的字幕檔案進行簡繁轉換"""
        try:
            from opencc import OpenCC
        except ImportError:
            self.append_log("   [錯誤] 找不到 opencc-python-reimplemented 套件，無法進行簡繁轉換！", "red")
            return
            
        try:
            friendly_name = self.opencc_mode_var.get()
            config_name = self.opencc_modes.get(friendly_name, "s2twp")
            cc = OpenCC(config_name)
            
            base_dir = os.path.dirname(file_path)
            file_name = os.path.basename(file_path)
            base_name = os.path.splitext(file_name)[0]
            
            # 依據所勾選/設定的輸出格式列表，處理所有對應的字幕檔
            formats = self.formats_var.get().split(",")
            converted_files = []
            
            for fmt in formats:
                fmt = fmt.strip()
                sub_path = os.path.join(base_dir, f"{base_name}.{fmt}")
                if os.path.exists(sub_path):
                    self.append_log(f"   [轉換] 正在處理 {fmt} 簡繁轉換 ({friendly_name})...", "subtext")
                    # 以 UTF-8 格式讀取與寫入
                    with open(sub_path, "r", encoding="utf-8", errors="ignore") as f:
                        text = f.read()
                    
                    converted_text = cc.convert(text)
                    
                    with open(sub_path, "w", encoding="utf-8") as f:
                        f.write(converted_text)
                    converted_files.append(fmt)
            
            if converted_files:
                self.append_log(f"   [成功] 簡繁轉換完成！已處理格式: {', '.join(converted_files)}", "green")
            else:
                self.append_log("   [警告] 未找到生成的字幕檔案以進行簡繁轉換。", "yellow")
        except Exception as e:
            self.append_log(f"   [錯誤] 簡繁轉換失敗: {str(e)}", "red")

    def save_last_folder(self, folder_path, completed_files):
        """保存當前選取的資料夾與已完成進度"""
        try:
            with open(self.progress_file, "w", encoding="utf-8") as f:
                json.dump({
                    "last_folder": folder_path,
                    "completed_files": sorted(list(completed_files.values()))
                }, f, indent=4, ensure_ascii=False)
        except Exception:
            pass

    def record_progress(self, file_path, completed_files):
        """將已完成檔案紀錄至 progress 檔案"""
        norm_path = file_path.replace("/", "\\").lower()
        completed_files[norm_path] = file_path
        self.save_last_folder(self.folder_var.get(), completed_files)

if __name__ == "__main__":
    # 設置高 DPI 支援 (讓 Windows 介面字體更清晰)
    try:
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
        
    root = tk.Tk()
    app = BatchTranslateGUI(root)
    root.mainloop()
