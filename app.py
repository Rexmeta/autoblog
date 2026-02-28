import csv
import json
import os
import queue
import threading
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk

import requests

SETTINGS_PATH = Path("settings.json")
OUTPUT_DIR = Path("outputs")
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-pro:generateContent"


class BlogAutoWriterApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("AI 글쓰기 자동화봇 (Gemini)")
        self.root.geometry("1300x820")

        self.log_queue: queue.Queue[str] = queue.Queue()
        self.loaded_keywords: list[str] = []

        self._build_ui()
        self._load_settings()
        self._poll_log_queue()

    def _build_ui(self):
        main = ttk.Panedwindow(self.root, orient=tk.HORIZONTAL)
        main.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

        left = ttk.Frame(main)
        right = ttk.Frame(main)
        main.add(left, weight=3)
        main.add(right, weight=2)

        # Left panel
        title = ttk.Label(
            left,
            text="AI 글쓰기 자동화봇\n(Gemini 전용)",
            font=("Segoe UI", 26, "bold"),
            anchor="center",
            justify="center",
        )
        title.pack(fill=tk.X, pady=(0, 10))

        self._api_section(left)
        self._options_section(left)
        self._login_section(left)
        self._keyword_section(left)
        self._publish_type_section(left)
        self._logs_section(left)

        btn_wrap = ttk.Frame(left)
        btn_wrap.pack(fill=tk.X, pady=8)
        self.start_btn = tk.Button(
            btn_wrap,
            text="시작",
            font=("Segoe UI", 15, "bold"),
            bg="#2c98f0",
            fg="white",
            activebackground="#2379c1",
            relief=tk.FLAT,
            height=2,
            command=self.start_generation,
        )
        self.start_btn.pack(fill=tk.X)

        # Right panel
        ttk.Label(right, text="생성 미리보기", font=("Segoe UI", 15, "bold")).pack(anchor="w")

        preview_split = ttk.Panedwindow(right, orient=tk.HORIZONTAL)
        preview_split.pack(fill=tk.BOTH, expand=True)

        self.article_preview = scrolledtext.ScrolledText(preview_split, wrap=tk.WORD, font=("Consolas", 11))
        self.prompt_preview = scrolledtext.ScrolledText(preview_split, wrap=tk.WORD, font=("Consolas", 10))
        preview_split.add(self.article_preview, weight=3)
        preview_split.add(self.prompt_preview, weight=2)

        self.article_preview.insert(tk.END, "여기에 생성된 본문이 표시됩니다.\n")
        self.prompt_preview.insert(tk.END, "여기에 이미지 프롬프트가 표시됩니다.\n")

    def _section_frame(self, parent, title):
        box = ttk.LabelFrame(parent, text=title)
        box.pack(fill=tk.X, pady=4)
        return box

    def _api_section(self, parent):
        box = self._section_frame(parent, "API 키 입력 (Gemini)")
        row = ttk.Frame(box)
        row.pack(fill=tk.X, padx=8, pady=8)

        self.api_key_var = tk.StringVar()
        self.api_entry = ttk.Entry(row, textvariable=self.api_key_var, show="•")
        self.api_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        ttk.Button(row, text="GEMINI API 키 발급", command=lambda: self._open_link("https://aistudio.google.com/app/apikey")).pack(
            side=tk.LEFT, padx=(8, 0)
        )

    def _options_section(self, parent):
        box = self._section_frame(parent, "이미지 처리 옵션")
        ttk.Label(
            box,
            text="텍스트만 업로드하며, 영문 이미지 프롬프트는 오른쪽 패널에서 생성/복사 가능합니다.",
        ).pack(anchor="w", padx=8, pady=(6, 2))

        self.image_option_var = tk.StringVar(value="텍스트만 업로드(영문 프롬프트 생성)")
        combo = ttk.Combobox(
            box,
            state="readonly",
            values=[
                "텍스트만 업로드(영문 프롬프트 생성)",
                "본문+이미지 프롬프트 함께 저장",
            ],
            textvariable=self.image_option_var,
        )
        combo.pack(fill=tk.X, padx=8, pady=(0, 8))

    def _login_section(self, parent):
        box = self._section_frame(parent, "로그인 및 설정")
        grid = ttk.Frame(box)
        grid.pack(fill=tk.X, padx=8, pady=8)

        self.blog_id_var = tk.StringVar()
        self.blog_pw_var = tk.StringVar()
        self.auto_load_var = tk.BooleanVar(value=True)
        self.save_api_var = tk.BooleanVar(value=False)

        ttk.Label(grid, text="아이디:").grid(row=0, column=0, sticky="w", padx=(0, 8), pady=4)
        ttk.Entry(grid, textvariable=self.blog_id_var, width=36).grid(row=0, column=1, sticky="ew", pady=4)

        ttk.Label(grid, text="비밀번호:").grid(row=1, column=0, sticky="w", padx=(0, 8), pady=4)
        ttk.Entry(grid, textvariable=self.blog_pw_var, width=36, show="•").grid(row=1, column=1, sticky="ew", pady=4)

        ttk.Checkbutton(grid, text="다음 실행 시 자동으로 로그인 정보 불러오기", variable=self.auto_load_var).grid(
            row=0, column=2, sticky="w", padx=(10, 0)
        )
        ttk.Checkbutton(grid, text="API 키도 함께 저장", variable=self.save_api_var).grid(
            row=1, column=2, sticky="w", padx=(10, 0)
        )
        grid.columnconfigure(1, weight=1)

    def _keyword_section(self, parent):
        box = self._section_frame(parent, "키워드 입력")
        row = ttk.Frame(box)
        row.pack(fill=tk.X, padx=8, pady=(8, 4))

        self.keyword_var = tk.StringVar()
        ttk.Label(row, text="키워드:").pack(side=tk.LEFT, padx=(0, 6))
        ttk.Entry(row, textvariable=self.keyword_var).pack(side=tk.LEFT, fill=tk.X, expand=True)

        btn_row = ttk.Frame(box)
        btn_row.pack(fill=tk.X, padx=8, pady=(2, 8))

        tk.Button(btn_row, text="엑셀 파일 업로드", bg="#2ecc71", fg="white", relief=tk.FLAT, command=self.upload_keyword_file).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4), ipady=6
        )
        tk.Button(btn_row, text="엑셀 형식 안내", bg="#f39c12", fg="white", relief=tk.FLAT, command=self.show_excel_help).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(4, 0), ipady=6
        )

    def _publish_type_section(self, parent):
        box = self._section_frame(parent, "발행 유형")

        self.publish_type_var = tk.StringVar(value="임시 저장")
        for value in ["임시 저장", "즉시 발행", "예약 발행"]:
            ttk.Radiobutton(box, text=value, value=value, variable=self.publish_type_var).pack(anchor="w", padx=8, pady=2)

        self.schedule_var = tk.StringVar(value=datetime.now().strftime("%Y-%m-%d %H:%M"))
        self.schedule_entry = ttk.Entry(box, textvariable=self.schedule_var, state="disabled")
        self.schedule_entry.pack(fill=tk.X, padx=8, pady=(2, 8))

        def on_publish_change(*_):
            if self.publish_type_var.get() == "예약 발행":
                self.schedule_entry.configure(state="normal")
            else:
                self.schedule_entry.configure(state="disabled")

        self.publish_type_var.trace_add("write", on_publish_change)

    def _logs_section(self, parent):
        box = self._section_frame(parent, "실행 로그")
        self.log_text = scrolledtext.ScrolledText(box, height=8, wrap=tk.WORD)
        self.log_text.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

    def _open_link(self, url: str):
        import webbrowser

        webbrowser.open(url)

    def upload_keyword_file(self):
        path = filedialog.askopenfilename(
            title="키워드 파일 선택",
            filetypes=[("CSV files", "*.csv"), ("Text files", "*.txt"), ("All files", "*.*")],
        )
        if not path:
            return

        keywords = []
        with open(path, "r", encoding="utf-8-sig") as f:
            if path.lower().endswith(".csv"):
                reader = csv.reader(f)
                for row in reader:
                    if row and row[0].strip():
                        keywords.append(row[0].strip())
            else:
                for line in f:
                    line = line.strip()
                    if line:
                        keywords.append(line)

        self.loaded_keywords = keywords
        if keywords:
            self.keyword_var.set(keywords[0])
        self._log(f"키워드 {len(keywords)}개 로드 완료: {os.path.basename(path)}")

    def show_excel_help(self):
        messagebox.showinfo(
            "엑셀 형식 안내",
            "CSV 첫 번째 열에 키워드를 한 줄씩 입력하세요.\n"
            "예시:\n아이폰16 프로\n갤럭시 S25\n맥북 에어 M4",
        )

    def start_generation(self):
        keyword = self.keyword_var.get().strip()
        if not keyword and not self.loaded_keywords:
            messagebox.showwarning("입력 필요", "키워드를 입력하거나 파일에서 불러오세요.")
            return

        if not self.api_key_var.get().strip():
            messagebox.showwarning("입력 필요", "Gemini API 키를 입력하세요.")
            return

        self._save_settings()
        self.start_btn.configure(state="disabled", text="생성 중...")
        thread = threading.Thread(target=self._run_generation_worker, daemon=True)
        thread.start()

    def _run_generation_worker(self):
        try:
            keywords = [self.keyword_var.get().strip()] if self.keyword_var.get().strip() else self.loaded_keywords
            for idx, keyword in enumerate(keywords, start=1):
                self._log(f"[{idx}/{len(keywords)}] '{keyword}' 글 생성 시작")
                article, prompts = self.generate_article_and_prompts(keyword)
                self.root.after(0, lambda a=article, p=prompts: self._update_previews(a, p))
                self.save_output(keyword, article, prompts)
                self._log(f"'{keyword}' 저장 완료")
        except Exception as e:
            self._log(f"오류 발생: {e}")
        finally:
            self.root.after(0, lambda: self.start_btn.configure(state="normal", text="시작"))

    def generate_article_and_prompts(self, keyword: str) -> tuple[str, str]:
        api_key = self.api_key_var.get().strip()

        prompt = f"""
다음 키워드로 한국어 블로그 글을 작성해줘.
- 키워드: {keyword}
- 형식: 제목(H1) + 도입 + 소제목 3개 이상 + 결론
- 길이: 1,500자 이상
- SEO 친화적으로 작성
- 마크다운 형식

마지막에 [IMAGE_PROMPTS] 섹션을 추가해서
영어 이미지 프롬프트 3개를 번호로 작성해줘.
각 프롬프트는 사실적인 제품 리뷰 스타일로 작성.
""".strip()

        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.8,
                "topP": 0.9,
                "maxOutputTokens": 4096,
            },
        }

        resp = requests.post(f"{GEMINI_URL}?key={api_key}", json=payload, timeout=120)
        resp.raise_for_status()
        data = resp.json()

        text = data["candidates"][0]["content"]["parts"][0]["text"]
        marker = "[IMAGE_PROMPTS]"
        if marker in text:
            article, prompts = text.split(marker, 1)
        else:
            article = text
            prompts = "이미지 프롬프트를 찾지 못했습니다."

        return article.strip(), prompts.strip()

    def save_output(self, keyword: str, article: str, prompts: str):
        OUTPUT_DIR.mkdir(exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_kw = "".join(c for c in keyword if c.isalnum() or c in "-_ ").strip().replace(" ", "_")

        md_path = OUTPUT_DIR / f"{ts}_{safe_kw}.md"
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(article)
            if self.image_option_var.get() == "본문+이미지 프롬프트 함께 저장":
                f.write("\n\n---\n\n## IMAGE PROMPTS\n")
                f.write(prompts)

        prompt_path = OUTPUT_DIR / f"{ts}_{safe_kw}_prompts.txt"
        with open(prompt_path, "w", encoding="utf-8") as f:
            f.write(prompts)

    def _update_previews(self, article: str, prompts: str):
        self.article_preview.delete("1.0", tk.END)
        self.article_preview.insert(tk.END, article)

        self.prompt_preview.delete("1.0", tk.END)
        self.prompt_preview.insert(tk.END, prompts)

    def _log(self, msg: str):
        self.log_queue.put(msg)

    def _poll_log_queue(self):
        while not self.log_queue.empty():
            msg = self.log_queue.get()
            now = datetime.now().strftime("%H:%M:%S")
            self.log_text.insert(tk.END, f"[{now}] {msg}\n")
            self.log_text.see(tk.END)
        self.root.after(200, self._poll_log_queue)

    def _load_settings(self):
        if not SETTINGS_PATH.exists():
            return

        try:
            data = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
            self.blog_id_var.set(data.get("blog_id", ""))
            self.blog_pw_var.set(data.get("blog_pw", ""))
            self.auto_load_var.set(data.get("auto_load", True))
            self.save_api_var.set(data.get("save_api", False))
            if data.get("save_api", False):
                self.api_key_var.set(data.get("api_key", ""))
        except Exception as e:
            self._log(f"설정 로드 실패: {e}")

    def _save_settings(self):
        data = {
            "blog_id": self.blog_id_var.get().strip(),
            "blog_pw": self.blog_pw_var.get().strip(),
            "auto_load": self.auto_load_var.get(),
            "save_api": self.save_api_var.get(),
            "api_key": self.api_key_var.get().strip() if self.save_api_var.get() else "",
        }
        SETTINGS_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    root = tk.Tk()
    style = ttk.Style(root)
    if "vista" in style.theme_names():
        style.theme_use("vista")
    app = BlogAutoWriterApp(root)
    root.mainloop()
