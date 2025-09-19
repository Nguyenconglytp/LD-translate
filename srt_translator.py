import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import os
import re
import json
import threading
from typing import List, Dict, Tuple
import sys
import time
from pathlib import Path

# Kiểm tra version Python
if sys.version_info < (3, 7):
    print("[ERROR] Cần Python 3.7 trở lên")
    input("Nhấn Enter để thoát...")
    exit(1)

try:
    import openai
    print("[DEBUG] OpenAI library imported successfully")
except ImportError:
    print("[ERROR] Thư viện openai chưa được cài đặt.")
    print("Chạy lệnh: pip install openai")
    input("Nhấn Enter để thoát...")
    exit(1)

print("[DEBUG] Tất cả thư viện đã được import thành công")

class SRTTranslator:
    def __init__(self, root):
        self.root = root
        self.root.title("LyDev Translator Pro v1")
        self.root.geometry("1200x850")
        self.root.configure(bg="#F8F9FA")
        
        # Cấu hình style cho dark theme
        self.setup_styles()
        
        # Biến lưu trữ
        self.srt_entries = []
        self.current_file = None
        self.api_key = ""
        self.is_translating = False
        self.translation_guidelines = """Guidelines for Translating Personal Pronouns from Chinese to Vietnamese
Understand all subtitle content to accurately infer pronouns
Analyze relationships: friends, male-female, family, enemies, hierarchical
First person: ta, tôi, tao, thiếp, tiểu nhân, bổn đại gia, bản thân, bần đạo, lão phu
Second person: người, mày, bạn, ngươi, chàng, nàng, công tử, tiểu thư, đại nhân, ngài
Third person: cô ta, ả, hắn, tên đó, y, gã, lão, vị đó, người ấy
Family relationships: phụ thân/cha (father), mẫu thân/mẹ (mother), huynh/ca ca (elder brother), muội/tỷ tỷ (elder sister), gia gia/ông (grandfather)
Social status: chủ nhân (master), đại nhân (lord), đại sư (great master), sư phụ (teacher), đệ tử (disciple), bang chủ (gang leader), tiên sinh (sir)
Adjust according to:
Time period context (ancient, modern) and genre (martial arts, romance)
Communication situation and emotions (intimate, angry, contemptuous)
Social hierarchy and Chinese cultural norms
Important principles:
Maintain consistent pronouns throughout the work
Always identify: who is speaking to whom? who is being discussed?
Adjust based on emotions and relationship development
Accurately reflect social hierarchies
Be flexible when situations require changes
Applying these guidelines will help create natural translations that stay true to the original text and cultural context."""
        
        try:
            self.create_widgets()
            self.load_config()
            print("[DEBUG] GUI initialized successfully")
        except Exception as e:
            print(f"[ERROR] Failed to initialize GUI: {e}")
            import traceback
            traceback.print_exc()
            raise
    
    def setup_styles(self):
        """Thiết lập style light theme"""
        try:
            style = ttk.Style()
            style.theme_use('clam')
            
            # Cấu hình màu sắc light theme
            style.configure('TFrame', background='#F8F9FA')
            style.configure('TLabel', background='#F8F9FA', foreground='#2F3E46')
            style.configure('TButton', background='#1A73E8', foreground='#FFFFFF')
            style.configure('TEntry', background='#FFFFFF', foreground='#2F3E46', fieldbackground='#FFFFFF')
            style.configure('TCombobox', background='#FFFFFF', foreground='#2F3E46', fieldbackground='#FFFFFF')
            style.configure('TNotebook', background='#F8F9FA')
            style.configure('TNotebook.Tab', background='#2F3E46', foreground='#FFFFFF')
            style.configure('TLabelFrame', background='#F8F9FA', foreground='#2F3E46')
            style.configure('TProgressbar', background='#34A853')
            
            # Custom button styles
            style.configure('Primary.TButton', background='#1A73E8', foreground='#FFFFFF')
            style.configure('Secondary.TButton', background='#34A853', foreground='#FFFFFF')
            style.configure('Warning.TButton', background='#FB8C00', foreground='#FFFFFF')
            style.configure('Danger.TButton', background='#EA4335', foreground='#FFFFFF')
            
        except Exception as e:
            print(f"[WARNING] Could not setup custom styles: {e}")
    
    def create_widgets(self):
        """Tạo giao diện chính"""
        # Main frame
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Title
        title_label = ttk.Label(main_frame, text="SRT Translator Pro", 
                               font=("Arial", 16, "bold"))
        title_label.pack(pady=(0, 20))
        
        # Configuration frame
        config_frame = ttk.LabelFrame(main_frame, text="Cấu hình", padding="10")
        config_frame.pack(fill=tk.X, pady=(0, 10))
        
        # API Key frame
        api_frame = ttk.Frame(config_frame)
        api_frame.pack(fill=tk.X, pady=(0, 5))
        ttk.Label(api_frame, text="OpenAI API Key:").pack(side=tk.LEFT)
        self.api_entry = ttk.Entry(api_frame, show="*", width=50)
        self.api_entry.pack(side=tk.LEFT, padx=(10, 5), fill=tk.X, expand=True)
        
        # Test API button
        test_api_btn = ttk.Button(api_frame, text="Test API", command=self.test_api, style='Primary.TButton')
        test_api_btn.pack(side=tk.RIGHT)
        
        # Language selection
        lang_frame = ttk.Frame(config_frame)
        lang_frame.pack(fill=tk.X, pady=(5, 0))
        
        ttk.Label(lang_frame, text="Ngôn ngữ nguồn:").pack(side=tk.LEFT)
        self.source_lang = ttk.Combobox(lang_frame, values=["Tiếng Trung", "Tiếng Nhật", "Tiếng Hàn", "Tiếng Anh"], 
                                       state="readonly", width=15)
        self.source_lang.pack(side=tk.LEFT, padx=(5, 20))
        self.source_lang.current(0)
        
        ttk.Label(lang_frame, text="Ngôn ngữ đích:").pack(side=tk.LEFT)
        self.target_lang = ttk.Combobox(lang_frame, values=["Tiếng Việt", "Tiếng Trung", "Tiếng Nhật", "Tiếng Hàn"], 
                                       state="readonly", width=15)
        self.target_lang.pack(side=tk.LEFT, padx=(5, 0))
        self.target_lang.current(0)
        
        # File operations frame
        file_frame = ttk.LabelFrame(main_frame, text="File Operations", padding="10")
        file_frame.pack(fill=tk.X, pady=(0, 10))
        
        file_buttons = ttk.Frame(file_frame)
        file_buttons.pack(fill=tk.X)
        
        ttk.Button(file_buttons, text="Chọn file SRT", 
                  command=self.load_srt_file, style='Primary.TButton').pack(side=tk.LEFT, padx=(0, 10))
        self.translate_btn = ttk.Button(file_buttons, text="Bắt đầu dịch", 
                                       command=self.start_translation, style='Primary.TButton')
        self.translate_btn.pack(side=tk.LEFT, padx=(0, 10))
        self.save_btn = ttk.Button(file_buttons, text="Lưu file...", 
                                  command=self.save_translated_file, style='Secondary.TButton')
        self.save_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        # Quick save button
        self.quick_save_btn = ttk.Button(file_buttons, text="Lưu nhanh", 
                                        command=self.quick_save_file, style='Secondary.TButton')
        self.quick_save_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        # Stop button
        self.stop_btn = ttk.Button(file_buttons, text="Dừng dịch", 
                                  command=self.stop_translation, state='disabled', style='Danger.TButton')
        self.stop_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        self.file_label = ttk.Label(file_frame, text="Chưa chọn file", foreground="#FB8C00")
        self.file_label.pack(anchor=tk.W, pady=(10, 0))
        
        # Progress frame
        progress_frame = ttk.Frame(main_frame)
        progress_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.progress_var = tk.StringVar(value="Sẵn sàng")
        self.progress_label = ttk.Label(progress_frame, textvariable=self.progress_var)
        self.progress_label.pack(anchor=tk.W)
        
        self.progress_bar = ttk.Progressbar(progress_frame, mode='determinate')
        self.progress_bar.pack(fill=tk.X, pady=(5, 0))
        
        # Content frame with two columns for original and translated text
        content_frame = ttk.Frame(main_frame)
        content_frame.pack(fill=tk.BOTH, expand=True)
        
        # Sync scrolling checkbox
        sync_frame = ttk.Frame(content_frame)
        sync_frame.pack(fill=tk.X, pady=(0, 5))
        
        self.sync_scroll = tk.BooleanVar(value=True)
        sync_checkbox = ttk.Checkbutton(sync_frame, text="Đồng bộ cuộn (Sync scrolling)", 
                                       variable=self.sync_scroll)
        sync_checkbox.pack(anchor=tk.W)
        
        # Column container
        columns_frame = ttk.Frame(content_frame)
        columns_frame.pack(fill=tk.BOTH, expand=True)
        
        # Left column - Original content
        left_frame = ttk.LabelFrame(columns_frame, text="Nội dung gốc", padding="5")
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
        
        self.original_text = scrolledtext.ScrolledText(
            left_frame, 
            wrap=tk.WORD, 
            bg="#FFFFFF", 
            fg="#2F3E46",
            insertbackground="#2F3E46",
            font=("Consolas", 10)
        )
        self.original_text.pack(fill=tk.BOTH, expand=True)
        
        # Right column - Translated content
        right_frame = ttk.LabelFrame(columns_frame, text="Nội dung đã dịch", padding="5")
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(5, 0))
        
        self.translated_text = scrolledtext.ScrolledText(
            right_frame, 
            wrap=tk.WORD, 
            bg="#FFFFFF", 
            fg="#2F3E46",
            insertbackground="#2F3E46",
            font=("Consolas", 10)
        )
        self.translated_text.pack(fill=tk.BOTH, expand=True)
        
        # Setup scroll synchronization
        self.setup_scroll_sync()
        
        # Bottom section with notebook for guidelines and log
        bottom_notebook = ttk.Notebook(main_frame)
        bottom_notebook.pack(fill=tk.X, pady=(10, 0))
        
        # Guidelines tab
        self.guidelines_frame = ttk.Frame(bottom_notebook)
        bottom_notebook.add(self.guidelines_frame, text="Hướng dẫn dịch")
        
        self.guidelines_text = scrolledtext.ScrolledText(
            self.guidelines_frame, 
            wrap=tk.WORD, 
            bg="#FFFFFF", 
            fg="#2F3E46",
            insertbackground="#2F3E46",
            font=("Consolas", 10),
            height=8
        )
        self.guidelines_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        self.guidelines_text.insert('1.0', self.translation_guidelines)
        
        # Log tab
        self.log_frame = ttk.Frame(bottom_notebook)
        bottom_notebook.add(self.log_frame, text="Log")
        
        self.log_text = scrolledtext.ScrolledText(
            self.log_frame, 
            wrap=tk.WORD, 
            bg="#2F3E46", 
            fg="#34A853",
            insertbackground="#FFFFFF",
            font=("Consolas", 9),
            height=8
        )
        self.log_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        self.log("Chương trình khởi động thành công!")
    
    def setup_scroll_sync(self):
        """Thiết lập đồng bộ cuộn giữa hai cột văn bản"""
        def on_original_scroll(*args):
            if self.sync_scroll.get():
                self.translated_text.yview_moveto(args[0])
        
        def on_translated_scroll(*args):
            if self.sync_scroll.get():
                self.original_text.yview_moveto(args[0])
        
        # Bind scroll events
        self.original_text.bind('<MouseWheel>', lambda e: self.sync_scroll_event(e, 'original'))
        self.translated_text.bind('<MouseWheel>', lambda e: self.sync_scroll_event(e, 'translated'))
        
        # Bind scrollbar events
        original_scrollbar = self.original_text.vbar
        translated_scrollbar = self.translated_text.vbar
        
        original_scrollbar.config(command=lambda *args: self.sync_scrollbar('original', *args))
        translated_scrollbar.config(command=lambda *args: self.sync_scrollbar('translated', *args))
    
    def sync_scroll_event(self, event, source):
        """Xử lý sự kiện cuộn chuột để đồng bộ"""
        if self.sync_scroll.get():
            if source == 'original':
                self.translated_text.yview_scroll(int(-1 * (event.delta / 120)), "units")
            else:
                self.original_text.yview_scroll(int(-1 * (event.delta / 120)), "units")
    
    def sync_scrollbar(self, source, *args):
        """Xử lý sự kiện kéo thanh cuộn để đồng bộ"""
        if source == 'original':
            self.original_text.yview(*args)
            if self.sync_scroll.get():
                self.translated_text.yview(*args)
        else:
            self.translated_text.yview(*args)
            if self.sync_scroll.get():
                self.original_text.yview(*args)
    
    def log(self, message):
        """Ghi log vào tab Log"""
        try:
            timestamp = time.strftime("%H:%M:%S")
            log_message = f"[{timestamp}] {message}\n"
            self.log_text.insert(tk.END, log_message)
            self.log_text.see(tk.END)
            print(log_message.strip())  # Also print to console
        except Exception as e:
            print(f"Logging error: {e}")
    
    def test_api(self):
        """Test API key"""
        api_key = self.api_entry.get().strip()
        if not api_key:
            messagebox.showwarning("Cảnh báo", "Vui lòng nhập API key")
            return
            
        try:
            self.log("Đang test API key...")
            # Set API key globally
            openai.api_key = api_key
            
            # For older openai versions, use different approach
            try:
                # Try new method first (openai >= 1.0)
                client = openai.OpenAI(api_key=api_key)
                response = client.chat.completions.create(
                    model="gpt-3.5-turbo",
                    messages=[{"role": "user", "content": "Hello"}],
                    max_tokens=5
                )
            except TypeError:
                # Fallback for older versions
                response = openai.ChatCompletion.create(
                    model="gpt-3.5-turbo",
                    messages=[{"role": "user", "content": "Hello"}],
                    max_tokens=5
                )
            
            self.log("✓ API key hợp lệ!")
            messagebox.showinfo("Thành công", "API key hợp lệ!")
            
        except openai.AuthenticationError:
            self.log("✗ API key không hợp lệ")
            messagebox.showerror("Lỗi", "API key không hợp lệ")
        except openai.RateLimitError:
            self.log("✗ Đã vượt giới hạn rate limit")
            messagebox.showerror("Lỗi", "Đã vượt giới hạn rate limit")
        except AttributeError:
            # Handle older openai versions
            try:
                import openai
                openai.api_key = api_key
                response = openai.ChatCompletion.create(
                    model="gpt-3.5-turbo",
                    messages=[{"role": "user", "content": "Hello"}],
                    max_tokens=5
                )
                self.log("✓ API key hợp lệ! (sử dụng API cũ)")
                messagebox.showinfo("Thành công", "API key hợp lệ!")
            except Exception as e2:
                self.log(f"✗ Lỗi với cả 2 phương pháp: {e2}")
                messagebox.showerror("Lỗi", f"Lỗi API: {e2}")
        except Exception as e:
            self.log(f"✗ Lỗi test API: {e}")
            messagebox.showerror("Lỗi", f"Lỗi kết nối: {e}")
    
    def load_config(self):
        """Tải cấu hình từ file config.json"""
        try:
            if os.path.exists('config.json'):
                with open('config.json', 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    self.api_entry.insert(0, config.get('api_key', ''))
                    
                    source_langs = ["Tiếng Trung", "Tiếng Nhật", "Tiếng Hàn", "Tiếng Anh"]
                    target_langs = ["Tiếng Việt", "Tiếng Trung", "Tiếng Nhật", "Tiếng Hàn"]
                    
                    if config.get('source_lang') in source_langs:
                        self.source_lang.current(source_langs.index(config['source_lang']))
                    
                    if config.get('target_lang') in target_langs:
                        self.target_lang.current(target_langs.index(config['target_lang']))
                        
                self.log("Đã tải cấu hình từ file config.json")
        except Exception as e:
            self.log(f"Lỗi khi tải config: {e}")
    
    def save_config(self):
        """Lưu cấu hình vào file config.json"""
        config = {
            'api_key': self.api_entry.get(),
            'source_lang': self.source_lang.get(),
            'target_lang': self.target_lang.get()
        }
        try:
            with open('config.json', 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
            self.log("Đã lưu cấu hình")
        except Exception as e:
            self.log(f"Lỗi khi lưu config: {e}")
    
    def parse_srt_file(self, file_path: str) -> List[Dict]:
        """Phân tích file SRT với encoding detection"""
        entries = []
        encodings = ['utf-8', 'utf-8-sig', 'gbk', 'big5', 'shift_jis', 'cp1252']
        
        content = None
        used_encoding = None
        
        # Thử các encoding khác nhau
        for encoding in encodings:
            try:
                with open(file_path, 'r', encoding=encoding) as f:
                    content = f.read()
                    used_encoding = encoding
                    break
            except UnicodeDecodeError:
                continue
        
        if content is None:
            self.log("✗ Không thể đọc file với các encoding thông dụng")
            return []
            
        self.log(f"✓ Đọc file thành công với encoding: {used_encoding}")
        
        try:
            # Chuẩn hóa line breaks
            content = content.replace('\r\n', '\n').replace('\r', '\n')
            
            # Regex pattern để phân tích SRT - cải tiến
            pattern = r'(\d+)\s*\n([\d:,\s\-\>]+)\n((?:(?!\n\s*\d+\s*\n).|\n(?!\s*\d+\s*\n))*?)(?=\n\s*\d+\s*\n|\n*$)'
            matches = re.findall(pattern, content, re.MULTILINE | re.DOTALL)
            
            for i, match in enumerate(matches, 1):
                text_content = match[2].strip()
                if text_content:  # Chỉ thêm entries có nội dung
                    entry = {
                        'index': int(match[0]),
                        'timestamp': match[1].strip(),
                        'text': text_content,
                        'translated_text': '',
                        'word_count': self.count_words(text_content)
                    }
                    entries.append(entry)
            
            self.log(f"✓ Phân tích thành công {len(entries)} phụ đề")
            
        except Exception as e:
            self.log(f"✗ Lỗi phân tích SRT: {e}")
            return []
        
        return entries
    
    def count_words(self, text: str) -> int:
        """Đếm số từ trong văn bản"""
        if not text.strip():
            return 0
            
        # Đối với tiếng Trung, Nhật, Hàn - mỗi ký tự được coi là một từ
        if any(lang in self.source_lang.get() for lang in ["Tiếng Trung", "Tiếng Nhật", "Tiếng Hàn"]):
            # Loại bỏ dấu câu, số và khoảng trắng, chỉ đếm chữ cái và ký tự CJK
            import unicodedata
            clean_text = ''
            for char in text:
                if unicodedata.category(char)[0] in ['L', 'M']:  # Letters and marks
                    clean_text += char
            return len(clean_text)
        else:
            # Đối với tiếng Anh, Việt - đếm theo từ
            words = re.findall(r'\b\w+\b', text)
            return len(words)
    
    def translate_text(self, text: str, max_words: int, retry_count: int = 0) -> str:
        """Dịch văn bản sử dụng OpenAI API với retry logic"""
        if retry_count > 2:
            return f"[FAILED after 3 retries: {text}]"
        
        # Cập nhật guidelines từ UI
        current_guidelines = self.guidelines_text.get('1.0', tk.END).strip()
        
        # Mapping ngôn ngữ
        lang_map = {
            "Tiếng Trung": "Chinese",
            "Tiếng Nhật": "Japanese", 
            "Tiếng Hàn": "Korean",
            "Tiếng Anh": "English",
            "Tiếng Việt": "Vietnamese"
        }
        
        source = lang_map[self.source_lang.get()]
        target = lang_map[self.target_lang.get()]
        
        # Tạo prompt tối ưu
        prompt = f"""Translate this {source} subtitle text to {target}.

STRICT REQUIREMENTS:
1. Keep the same subtitle structure: DO NOT merge or remove lines. Output exactly one translation line per input line.
2. The translation must contain EXACTLY {max_words} words (not more, not less).
3. Preserve meaning, tone, and emotion of the original line.
4. Natural subtitle style: short, conversational, easy to read in 2 seconds.
5. If the direct translation is too short, expand with natural filler words used in real Vietnamese speech (like "ờ", "này", "đấy nhỉ").
6. If the direct translation is too long, condense while keeping the core message.
7. Maintain emotional nuance:
   - Anger → sharp, short.
   - Sadness → soft, gentle.
   - Humor → casual, light.
8. Do not add descriptions unless present in the source.
9. Keep original subtitle timing and index unchanged.

=== PERSONAL PRONOUN GUIDELINES ===
- Always analyze relationships to infer correct pronouns:
   * Friends → "tao/tớ" ↔ "mày/cậu/bạn"
   * Male–female romance → "chàng/nàng", "thiếp", "chàng"
   * Family → "phụ thân/cha", "mẫu thân/mẹ", "huynh/ca ca", "muội/tỷ tỷ", "gia gia/ông"
   * Hierarchy/respect → "ngài", "đại nhân", "tiên sinh", "sư phụ", "đệ tử"
   * Enemies/hostile → "ngươi", "hắn", "gã", "ả", "tên đó"
- First person options: "ta, tôi, tao, thiếp, tiểu nhân, bổn đại gia, bản thân, bần đạo, lão phu"
- Second person options: "người, mày, bạn, ngươi, chàng, nàng, công tử, tiểu thư, đại nhân, ngài"
- Third person options: "cô ta, ả, hắn, tên đó, y, gã, lão, vị đó, người ấy"
- Choose pronouns consistent with:
   * Time period (ancient/modern)
   * Genre (martial arts, romance, daily life)
   * Emotion (intimate, angry, contemptuous, respectful)
   * Social hierarchy and cultural norms
- Maintain consistent pronoun use throughout the work.
- Always ask: who is speaking to whom? who is being discussed?
- Adjust pronouns as relationships and emotions evolve.

Input (Chinese):
"{text}"

Output: Just the translation with exactly {max_words} words, no formatting."""
            
        try:
            # Try new OpenAI client method first (v1.0+)
            try:
                client = openai.OpenAI(api_key=self.api_key)
                
                response = client.chat.completions.create(
                    model="gpt-3.5-turbo",
                    messages=[{"role": "user", "content": prompt}],
                    max_tokens=min(200, max_words * 3),
                    temperature=0.2
                )
                
                translation = response.choices[0].message.content.strip()
                
            except (TypeError, AttributeError):
                # Fallback to old method (v0.x)
                openai.api_key = self.api_key
                
                response = openai.ChatCompletion.create(
                    model="gpt-3.5-turbo",
                    messages=[{"role": "user", "content": prompt}],
                    max_tokens=min(200, max_words * 3),
                    temperature=0.2
                )
                
                translation = response.choices[0].message.content.strip()
            
            # Làm sạch translation
            translation = translation.strip('"\'')
            
            # Kiểm tra số từ
            translated_word_count = self.count_words(translation)
            
            # Nếu số từ không đúng, thử lại
            if translated_word_count != max_words and retry_count < 2:
                if translated_word_count > max_words:
                    self.log(f"Rút gọn từ {translated_word_count} xuống {max_words} từ")
                    # Yêu cầu rút gọn với cùng phương pháp
                    shorten_prompt = f"""Shorten this {target} translation to exactly {max_words} words while keeping core meaning:

"{translation}"

Return only the shortened version with exactly {max_words} words."""
                else:
                    self.log(f"Mở rộng từ {translated_word_count} lên {max_words} từ")
                    # Yêu cầu mở rộng
                    shorten_prompt = f"""Expand this {target} translation to exactly {max_words} words while keeping the same meaning:

"{translation}"

Add natural expressions or details to reach exactly {max_words} words."""
                
                try:
                    response = client.chat.completions.create(
                        model="gpt-3.5-turbo",
                        messages=[{"role": "user", "content": shorten_prompt}],
                        max_tokens=min(150, max_words * 2),
                        temperature=0.1
                    )
                    translation = response.choices[0].message.content.strip().strip('"\'')
                except (AttributeError, NameError):
                    response = openai.ChatCompletion.create(
                        model="gpt-3.5-turbo",
                        messages=[{"role": "user", "content": shorten_prompt}],
                        max_tokens=min(150, max_words * 2),
                        temperature=0.1
                    )
                    translation = response.choices[0].message.content.strip().strip('"\'')
            
            # Kiểm tra lại số từ sau khi điều chỉnh
            final_word_count = self.count_words(translation)
            if final_word_count != max_words and retry_count < 1:
                self.log(f"Số từ vẫn chưa chính xác ({final_word_count}/{max_words}), thử lại...")
                return self.translate_text(text, max_words, retry_count + 1)
            
            return translation
            
        except Exception as e:
            # Handle different types of OpenAI exceptions
            error_str = str(e).lower()
            
            if "rate limit" in error_str or "429" in error_str:
                self.log(f"Rate limit, chờ 60s... (retry {retry_count + 1})")
                if not self.is_translating:  # Check if stopped
                    return "[STOPPED]"
                time.sleep(60)
                return self.translate_text(text, max_words, retry_count + 1)
            
            elif "authentication" in error_str or "401" in error_str:
                self.log(f"Authentication error: {e}")
                return f"[AUTH ERROR: {text}]"
                
            elif "api" in error_str and retry_count < 2:
                self.log(f"API Error: {e}, retrying...")
                time.sleep(5)
                return self.translate_text(text, max_words, retry_count + 1)
            
            else:
                self.log(f"Translation error: {e}")
                if retry_count < 2:
                    time.sleep(2)
                    return self.translate_text(text, max_words, retry_count + 1)
                return f"[ERROR: {text}]"
    
    def load_srt_file(self):
        """Tải file SRT"""
        file_path = filedialog.askopenfilename(
            title="Chọn file SRT",
            filetypes=[("SRT files", "*.srt"), ("All files", "*.*")]
        )
        
        if file_path:
            self.current_file = file_path
            self.file_label.config(text=f"File: {os.path.basename(file_path)}")
            self.log(f"Đang tải file: {file_path}")
            
            # Phân tích file
            self.srt_entries = self.parse_srt_file(file_path)
            
            if self.srt_entries:
                # Hiển thị nội dung gốc
                original_content = ""
                total_words = 0
                for entry in self.srt_entries:
                    original_content += f"{entry['index']}\n"
                    original_content += f"{entry['timestamp']}\n"
                    original_content += f"{entry['text']}\n"
                    original_content += f"[{entry['word_count']} từ]\n\n"
                    total_words += entry['word_count']
                
                self.original_text.delete('1.0', tk.END)
                self.original_text.insert('1.0', original_content)
                
                self.log(f"✓ Tải thành công {len(self.srt_entries)} phụ đề, tổng {total_words} từ")
                messagebox.showinfo("Thành công", f"Đã tải {len(self.srt_entries)} phụ đề\nTổng cộng: {total_words} từ")
    
    def start_translation(self):
        """Bắt đầu quá trình dịch"""
        if not self.srt_entries:
            messagebox.showwarning("Cảnh báo", "Vui lòng chọn file SRT trước")
            return
        
        api_key = self.api_entry.get().strip()
        if not api_key:
            messagebox.showwarning("Cảnh báo", "Vui lòng nhập OpenAI API Key")
            return
        
        self.api_key = api_key
        self.save_config()
        
        # Cập nhật UI
        self.translate_btn.config(state='disabled')
        self.stop_btn.config(state='normal')
        self.is_translating = True
        
        self.log("🚀 Bắt đầu dịch thuật...")
        
        # Chạy dịch thuật trong thread riêng
        thread = threading.Thread(target=self.translate_entries, daemon=True)
        thread.start()
    
    def stop_translation(self):
        """Dừng quá trình dịch"""
        self.is_translating = False
        self.translate_btn.config(state='normal')
        self.stop_btn.config(state='disabled')
        self.progress_var.set("Đã dừng!")
        self.log("⏹ Đã dừng dịch thuật")
    
    def translate_entries(self):
        """Dịch từng entry trong SRT"""
        try:
            self.progress_bar['maximum'] = len(self.srt_entries)
            successful = 0
            failed = 0
            
            for i, entry in enumerate(self.srt_entries):
                if not self.is_translating:
                    break
                    
                self.progress_var.set(f"Đang dịch {i+1}/{len(self.srt_entries)}: Entry {entry['index']}")
                self.progress_bar['value'] = i + 1
                
                self.log(f"Dịch entry {entry['index']}: {entry['text'][:50]}...")
                
                # Dịch văn bản
                translated = self.translate_text(entry['text'], entry['word_count'])
                
                if translated.startswith('[') and translated.endswith(']'):
                    failed += 1
                    self.log(f"✗ Lỗi dịch entry {entry['index']}")
                else:
                    successful += 1
                    translated_count = self.count_words(translated)
                    if translated_count == entry['word_count']:
                        self.log(f"✓ Entry {entry['index']}: {translated_count}/{entry['word_count']} từ (Đúng số từ!)")
                    else:
                        self.log(f"✓ Entry {entry['index']}: {translated_count}/{entry['word_count']} từ")
                
                entry['translated_text'] = translated
                
                # Cập nhật UI
                self.root.after(0, self.update_translated_display)
                
                # Nghỉ một chút để tránh rate limit
                if self.is_translating:
                    time.sleep(1)
            
            if self.is_translating:
                self.progress_var.set(f"Hoàn thành! ✓{successful} ✗{failed}")
                self.log(f"🎉 Dịch thuật hoàn thành: {successful} thành công, {failed} lỗi")
                messagebox.showinfo("Hoàn thành", f"Dịch thuật hoàn thành!\nThành công: {successful}\nLỗi: {failed}")
            
        except Exception as e:
            self.log(f"✗ Lỗi nghiêm trọng trong quá trình dịch: {e}")
            messagebox.showerror("Lỗi", f"Lỗi trong quá trình dịch: {e}")
        finally:
            self.translate_btn.config(state='normal')
            self.stop_btn.config(state='disabled')
            self.is_translating = False
    
    def update_translated_display(self):
        """Cập nhật hiển thị văn bản đã dịch"""
        try:
            translated_content = ""
            for entry in self.srt_entries:
                if entry['translated_text']:
                    translated_content += f"{entry['index']}\n"
                    translated_content += f"{entry['timestamp']}\n"
                    translated_content += f"{entry['translated_text']}\n"
                    translated_word_count = self.count_words(entry['translated_text'])
                    translated_content += f"[{translated_word_count}/{entry['word_count']} từ]\n\n"
            
            self.translated_text.delete('1.0', tk.END)
            self.translated_text.insert('1.0', translated_content)
        except Exception as e:
            self.log(f"Lỗi cập nhật display: {e}")
    
    def save_translated_file(self):
        """Lưu file đã dịch với nhiều tùy chọn"""
        if not self.srt_entries:
            messagebox.showwarning("Cảnh báo", "Chưa có file SRT nào được tải")
            return
        
        # Đếm số entries đã dịch
        translated_entries = [entry for entry in self.srt_entries 
                            if entry.get('translated_text') and 
                            not entry['translated_text'].startswith('[')]
        
        if not translated_entries:
            messagebox.showwarning("Cảnh báo", "Chưa có nội dung dịch để lưu")
            return
        
        # Tạo dialog tùy chọn lưu file
        save_window = tk.Toplevel(self.root)
        save_window.title("Tùy chọn lưu file")
        save_window.geometry("500x350")
        save_window.configure(bg="#1a1a1a")
        save_window.transient(self.root)
        save_window.grab_set()
        
        # Center the window
        save_window.geometry("+{}+{}".format(
            int(save_window.winfo_screenwidth()/2 - 250),
            int(save_window.winfo_screenheight()/2 - 175)
        ))
        
        main_frame = ttk.Frame(save_window)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # Title
        ttk.Label(main_frame, text="Lưu file SRT đã dịch", 
                 font=("Arial", 12, "bold")).pack(pady=(0, 15))
        
        # Statistics
        stats_frame = ttk.LabelFrame(main_frame, text="Thống kê", padding="10")
        stats_frame.pack(fill=tk.X, pady=(0, 15))
        
        ttk.Label(stats_frame, text=f"Tổng số phụ đề: {len(self.srt_entries)}").pack(anchor=tk.W)
        ttk.Label(stats_frame, text=f"Đã dịch thành công: {len(translated_entries)}").pack(anchor=tk.W)
        failed_count = len([e for e in self.srt_entries if e.get('translated_text', '').startswith('[')])
        if failed_count > 0:
            ttk.Label(stats_frame, text=f"Dịch lỗi: {failed_count}").pack(anchor=tk.W)
        
        # File name options
        filename_frame = ttk.LabelFrame(main_frame, text="Tên file", padding="10")
        filename_frame.pack(fill=tk.X, pady=(0, 15))
        
        # Default filename
        if self.current_file:
            base_name = os.path.splitext(os.path.basename(self.current_file))[0]
            target_lang_short = self.target_lang.get().replace("Tiếng ", "")
            default_name = f"{base_name}_{target_lang_short}.srt"
        else:
            default_name = "translated.srt"
        
        ttk.Label(filename_frame, text="Tên file:").pack(anchor=tk.W)
        filename_var = tk.StringVar(value=default_name)
        filename_entry = ttk.Entry(filename_frame, textvariable=filename_var, width=50)
        filename_entry.pack(fill=tk.X, pady=(5, 10))
        
        # Directory selection
        ttk.Label(filename_frame, text="Thư mục lưu:").pack(anchor=tk.W)
        
        dir_frame = ttk.Frame(filename_frame)
        dir_frame.pack(fill=tk.X, pady=(5, 0))
        
        # Default to current file directory or desktop
        if self.current_file:
            default_dir = os.path.dirname(self.current_file)
        else:
            import os.path
            default_dir = os.path.join(os.path.expanduser("~"), "Desktop")
        
        dir_var = tk.StringVar(value=default_dir)
        dir_entry = ttk.Entry(dir_frame, textvariable=dir_var, width=45)
        dir_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        def choose_directory():
            directory = filedialog.askdirectory(
                title="Chọn thư mục lưu file",
                initialdir=dir_var.get()
            )
            if directory:
                dir_var.set(directory)
        
        ttk.Button(dir_frame, text="Chọn...", command=choose_directory, style='Primary.TButton').pack(side=tk.RIGHT, padx=(5, 0))
        
        # Save options
        options_frame = ttk.LabelFrame(main_frame, text="Tùy chọn", padding="10")
        options_frame.pack(fill=tk.X, pady=(0, 15))
        
        include_failed_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(options_frame, text="Bao gồm các dòng dịch lỗi (có thể chỉnh sửa sau)", 
                       variable=include_failed_var).pack(anchor=tk.W)
        
        add_original_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(options_frame, text="Thêm file gốc song song (tạo 2 file)", 
                       variable=add_original_var).pack(anchor=tk.W)
        
        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=(15, 0))
        
        def save_files():
            try:
                filename = filename_var.get().strip()
                directory = dir_var.get().strip()
                
                if not filename:
                    messagebox.showwarning("Cảnh báo", "Vui lòng nhập tên file")
                    return
                
                if not directory or not os.path.exists(directory):
                    messagebox.showwarning("Cảnh báo", "Vui lòng chọn thư mục hợp lệ")
                    return
                
                # Ensure .srt extension
                if not filename.lower().endswith('.srt'):
                    filename += '.srt'
                
                file_path = os.path.join(directory, filename)
                
                # Save translated file
                saved_count = 0
                error_count = 0
                
                with open(file_path, 'w', encoding='utf-8-sig') as f:  # Use UTF-8 with BOM
                    for entry in self.srt_entries:
                        translated_text = entry.get('translated_text', '')
                        
                        # Check if we should include this entry
                        should_include = False
                        if translated_text and not translated_text.startswith('['):
                            should_include = True  # Successfully translated
                        elif translated_text.startswith('[') and include_failed_var.get():
                            should_include = True  # Failed but user wants to include
                            error_count += 1
                        
                        if should_include:
                            f.write(f"{entry['index']}\n")
                            f.write(f"{entry['timestamp']}\n")
                            f.write(f"{translated_text}\n\n")
                            saved_count += 1
                
                self.log(f"✓ Đã lưu {saved_count} phụ đề vào: {file_path}")
                
                # Save original file if requested
                if add_original_var.get() and self.current_file:
                    original_filename = filename.replace('.srt', '_original.srt')
                    original_path = os.path.join(directory, original_filename)
                    
                    with open(original_path, 'w', encoding='utf-8-sig') as f:
                        for entry in self.srt_entries:
                            f.write(f"{entry['index']}\n")
                            f.write(f"{entry['timestamp']}\n")
                            f.write(f"{entry['text']}\n\n")
                    
                    self.log(f"✓ Đã lưu file gốc vào: {original_path}")
                
                # Success message
                success_msg = f"Đã lưu thành công!\n\n"
                success_msg += f"File dịch: {file_path}\n"
                success_msg += f"Số phụ đề: {saved_count}"
                
                if error_count > 0:
                    success_msg += f" (bao gồm {error_count} lỗi)"
                
                if add_original_var.get():
                    success_msg += f"\nFile gốc: {original_path}"
                
                messagebox.showinfo("Thành công", success_msg)
                save_window.destroy()
                
                # Ask if user wants to open the folder
                if messagebox.askyesno("Mở thư mục", "Bạn có muốn mở thư mục chứa file?"):
                    import subprocess
                    import platform
                    if platform.system() == "Windows":
                        subprocess.Popen(['explorer', directory])
                    elif platform.system() == "Darwin":  # macOS
                        subprocess.Popen(['open', directory])
                    else:  # Linux
                        subprocess.Popen(['xdg-open', directory])
                
            except Exception as e:
                self.log(f"✗ Lỗi khi lưu file: {e}")
                messagebox.showerror("Lỗi", f"Không thể lưu file:\n{e}")
        
        def cancel_save():
            save_window.destroy()
        
        ttk.Button(button_frame, text="Hủy", command=cancel_save, style='Danger.TButton').pack(side=tk.RIGHT, padx=(10, 0))
        ttk.Button(button_frame, text="Lưu file", command=save_files, style='Secondary.TButton').pack(side=tk.RIGHT)
        
        # Focus on filename entry
        filename_entry.focus()
        filename_entry.select_range(0, tk.END)
    
    def quick_save_file(self):
        """Lưu nhanh file đã dịch vào cùng thư mục với file gốc"""
        if not self.srt_entries:
            messagebox.showwarning("Cảnh báo", "Chưa có file SRT nào được tải")
            return
        
        # Đếm số entries đã dịch
        translated_entries = [entry for entry in self.srt_entries 
                            if entry.get('translated_text') and 
                            not entry['translated_text'].startswith('[')]
        
        if not translated_entries:
            messagebox.showwarning("Cảnh báo", "Chưa có nội dung dịch để lưu")
            return
        
        try:
            # Tạo tên file tự động
            if self.current_file:
                base_name = os.path.splitext(self.current_file)[0]
                target_lang_short = self.target_lang.get().replace("Tiếng ", "")
                file_path = f"{base_name}_{target_lang_short}.srt"
            else:
                file_path = "translated.srt"
            
            # Lưu file
            saved_count = 0
            with open(file_path, 'w', encoding='utf-8-sig') as f:
                for entry in self.srt_entries:
                    translated_text = entry.get('translated_text', '')
                    if translated_text and not translated_text.startswith('['):
                        f.write(f"{entry['index']}\n")
                        f.write(f"{entry['timestamp']}\n")
                        f.write(f"{translated_text}\n\n")
                        saved_count += 1
            
            self.log(f"✓ Lưu nhanh: {saved_count} phụ đề vào {file_path}")
            messagebox.showinfo("Lưu nhanh thành công", 
                              f"Đã lưu {saved_count} phụ đề vào:\n{file_path}")
            
        except Exception as e:
            self.log(f"✗ Lỗi lưu nhanh: {e}")
            messagebox.showerror("Lỗi", f"Không thể lưu file:\n{e}")

def main():
    try:
        print("[INFO] Khởi tạo giao diện...")
        root = tk.Tk()
        print("[INFO] Tạo ứng dụng...")
        app = SRTTranslator(root)
        print("[INFO] Khởi chạy giao diện chính...")
        root.mainloop()
        print("[INFO] Giao diện đã đóng bình thường.")
    except ImportError as e:
        print(f"[ERROR] Thiếu thư viện: {e}")
        print("Hãy cài đặt: pip install openai")
        input("Nhấn Enter để thoát...")
    except Exception as e:
        print(f"[ERROR] Lỗi không mong muốn: {e}")
        import traceback
        traceback.print_exc()
        input("Nhấn Enter để thoát...")

if __name__ == "__main__":
    main()