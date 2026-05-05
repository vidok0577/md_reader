import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, font
import os
# import re

from mistletoe import Document, block_token
from mistletoe.block_token import Heading, Paragraph, CodeFence, List, ListItem
from mistletoe.span_token import Strong, Emphasis, InlineCode, Link, RawText



class MarkdownRenderer:
    """Кастомный рендерер Markdown → tkinter Text с тегами"""
    
    def __init__(self, text_widget):
        self.text = text_widget
        self._setup_tags()
        
    def _setup_tags(self):
        """Настройка стилей для разных элементов MD"""
        # Заголовки
        self.text.tag_configure('h1', font=font.Font(family="Segoe UI", size=16, weight="bold"), spacing3=10)
        self.text.tag_configure('h2', font=font.Font(family="Segoe UI", size=14, weight="bold"), spacing3=8)
        self.text.tag_configure('h3', font=font.Font(family="Segoe UI", size=12, weight="bold"), spacing3=6)
        self.text.tag_configure('h4', font=font.Font(family="Segoe UI", size=11, weight="bold"))
        self.text.tag_configure('h5', font=font.Font(family="Segoe UI", size=10, weight="bold"))
        self.text.tag_configure('h6', font=font.Font(family="Segoe UI", size=10, slant="italic"))
        
        # Текст
        self.text.tag_configure('bold', font=font.Font(weight="bold"))
        self.text.tag_configure('italic', font=font.Font(slant="italic"))
        self.text.tag_configure('code', font=font.Font(family="Consolas", size=10), background="#f0f0f0")
        self.text.tag_configure('link', foreground="#0066cc", underline=True)
        
        # Блоки
        self.text.tag_configure('code_block', font=font.Font(family="Consolas", size=10), 
                               background="#2b2b2b", foreground="#f8f8f2", spacing3=5)
        self.text.tag_configure('quote', foreground="#666666", lmargin1=20, lmargin2=20)
        self.text.tag_configure('list_item', lmargin1=20)
        
        # Разделитель
        self.text.tag_configure('hr', background="#cccccc", spacing3=15)
        
    def render(self, markdown_text):
        """Основной метод рендеринга"""
        self.text.delete(1.0, tk.END)
        doc = Document(markdown_text)
        self._render_children(doc.children)
        self.text.edit_reset()
        return True
        
    def _render_children(self, children, parent_tag=None):
        """Рекурсивный обход токенов"""
        for child in children:
            self._render_token(child, parent_tag)
            
    def _render_token(self, token, parent_tag=None):
        """Рендер отдельного токена"""
        
        # === БЛОЧНЫЕ ЭЛЕМЕНТЫ ===
        
        if isinstance(token, Heading):
            level = min(token.level, 6)
            content = self._extract_text(token.children)
            self.text.insert(tk.END, content + '\n', f'h{level}')
            
        elif isinstance(token, Paragraph):
            self._render_children(token.children)
            self.text.insert(tk.END, '\n\n')
            
        elif isinstance(token, CodeFence):
            code = token.content.strip('\n')
            self.text.insert(tk.END, code + '\n\n', 'code_block')
            
        elif isinstance(token, List):
            self._render_children(token.children, 'list_item')
            self.text.insert(tk.END, '\n')
            
        elif isinstance(token, ListItem):
            prefix = '• ' if not token.leader else f'{token.leader}. '
            self.text.insert(tk.END, prefix, 'list_item')
            self._render_children(token.children, 'list_item')
            
        elif isinstance(token, block_token.ThematicBreak):
            self.text.insert(tk.END, '─' * 50 + '\n', 'hr')
            
        elif isinstance(token, block_token.Quote):
            self.text.insert(tk.END, '│ ', 'quote')
            self._render_children(token.children, 'quote')
            self.text.insert(tk.END, '\n')
            
        # === СТРОЧНЫЕ ЭЛЕМЕНТЫ ===
        
        elif isinstance(token, Strong):
            content = self._extract_text(token.children)
            self.text.insert(tk.END, content, 'bold')
            
        elif isinstance(token, Emphasis):
            content = self._extract_text(token.children)
            self.text.insert(tk.END, content, 'italic')
            
        elif isinstance(token, InlineCode):
            content = self._extract_text(token.children)
            self.text.insert(tk.END, ' ' + content + ' ', 'code')
            
        elif isinstance(token, Link):
            label = self._extract_text(token.children)
            self.text.insert(tk.END, label, 'link')
            
        elif isinstance(token, RawText):
            self.text.insert(tk.END, token.content, parent_tag)
            
        # === РЕКУРСИЯ ДЛЯ ВЛОЖЕННЫХ ЭЛЕМЕНТОВ ===
        elif hasattr(token, 'children'):
            self._render_children(token.children, parent_tag)
            
    def _extract_text(self, children):
        """Извлечение чистого текста из списка токенов"""
        result = []
        for child in children:
            if isinstance(child, RawText):
                result.append(child.content)
            elif hasattr(child, 'children'):
                result.append(self._extract_text(child.children))
        return ''.join(result)


class MarkdownReader:
    def __init__(self, root):
        self.root = root
        self.root.title("MD Reader 📚")
        self.root.geometry("950x650")
        self.current_file = None
        
        # Меню
        self._setup_menu()
        
        # Панель инструментов (опционально)
        self._setup_toolbar()
        
        # Текстовое поле
        self.text_area = scrolledtext.ScrolledText(
            root, 
            wrap=tk.WORD, 
            font=("Segoe UI", 11),
            undo=True,
            padx=15,
            pady=10,
        )
        self.text_area.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        self.text_area.configure(state='disabled')  # Только чтение
        
        # Рендерер
        self.renderer = MarkdownRenderer(self.text_area)
        
        # Статусбар
        self.status = tk.Label(root, text="Готов к работе.", anchor=tk.W, relief=tk.SUNKEN, fg="gray")
        self.status.pack(fill=tk.X, side=tk.BOTTOM)
        
        # Привязки клавиш
        self.root.bind('<Control-o>', lambda e: self.open_file())
        
    def _setup_menu(self):
        menubar = tk.Menu(self.root)
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="Открыть файл...", command=self.open_file, accelerator="Ctrl+O")
        file_menu.add_separator()
        file_menu.add_command(label="Выход", command=self.root.quit)
        menubar.add_cascade(label="Файл", menu=file_menu)
        self.root.config(menu=menubar)
        
    def _setup_toolbar(self):
        toolbar = tk.Frame(self.root, relief=tk.RAISED, bd=1)
        toolbar.pack(fill=tk.X, side=tk.TOP)
        
        btn_open = tk.Button(toolbar, text="📁 Открыть", command=self.open_file, width=10)
        btn_open.pack(side=tk.LEFT, padx=2, pady=2)
            
    def open_file(self):
        file_path = filedialog.askopenfilename(
            title="Открыть Markdown файл",
            filetypes=[
                ("Markdown files", "*.md *.markdown *.MD"),
                ("Text files", "*.txt"),
                ("All files", "*.*")
            ]
        )
        if not file_path:
            return
        try:
            content = self._read_file(file_path)
            self._display_content(content)
            self.current_file = file_path
            self.status.config(text=f"📄 {os.path.basename(file_path)} ")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось открыть файл:\n{e}")
            
    def _read_file(self, filepath):
        with open(filepath, 'r', encoding='utf-8', errors='replace') as f:
            return f.read()
            
    def _display_content(self, content):
        self.text_area.configure(state='normal')
        self.renderer.render(content)
        self.text_area.configure(state='disabled')
        self.text_area.see(tk.END)


def main():
    root = tk.Tk()
    app = MarkdownReader(root)
    root.mainloop()

if __name__ == "__main__":
    main()
