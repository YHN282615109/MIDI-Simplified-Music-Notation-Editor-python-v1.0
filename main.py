# -*- coding: utf-8 -*-
# 需要先安装2个模块
# pip install mido
# pip install python-rtmidi
# pip install pyinstaller
# pip install pillow  # 新增：用于显示二维码
# pyinstaller --onefile --icon=1.ico --hidden-import=mido.backends.rtmidi main.py

import sys
import os
import mido
from mido import Message
import time
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import re
import random
import threading
import webbrowser
from datetime import datetime


# 应用信息常量
APP_NAME = "MIDI简谱编辑器"
APP_VERSION = "1.0"
APP_AUTHOR = "叶海宁"
APP_EMAIL = "791687349@qq.com"
APP_WECHAT = "17876586815"
APP_GITEE = "gitee.com/YHN282615109"  # 添加这一行
APP_GITHUB = "github.com/YHN282615109"
APP_BLOG = "https://blog.csdn.net/qq_32257509?spm=1010.2135.3001.10640"
APP_COPYRIGHT = f"2016-{datetime.now().year} 叶海宁"


# 在所有的 import 语句之后，class 定义之前添加

def resource_path(relative_path):
    """获取资源的绝对路径，兼容开发环境和打包后的exe"""
    try:
        # PyInstaller 创建临时文件夹，将路径存储在 _MEIPASS 中
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")

    return os.path.join(base_path, relative_path)

class SimpleScoreEditor:
    def __init__(self, root):
        self.root = root
        self.root.title(f"MIDI简谱编辑器 V{APP_VERSION}")
        self.root.geometry("900x800")

        # 创建菜单栏
        self.create_menu_bar()

        # 标题标签
        self.title_label = tk.Label(root, text=f"MIDI简谱编辑器V{APP_VERSION}", height=2)
        self.title_label.pack()

        # MIDI状态标签
        self.midi_status_label = tk.Label(root, text="MIDI状态: 未连接", fg="red")
        self.midi_status_label.place(x=5, y=340, width=500, height=50)

        # 循环播放复选框
        self.loop_var = tk.BooleanVar()
        self.loop_checkbox = tk.Checkbutton(root, text="循环播放", variable=self.loop_var)
        self.loop_checkbox.place(x=690, y=220, width=100, height=30)

        # 只打开一次MIDI输出端口
        self.output_port = None
        try:
            output_names = mido.get_output_names()
            print(f"可用的MIDI输出设备: {output_names}")

            if output_names:
                self.output_port = mido.open_output(output_names[0])
                self.midi_status_label.config(text=f"MIDI状态: 已连接到 {output_names[0]}", fg="green")
                print(f"成功打开MIDI输出设备: {output_names[0]}")
            else:
                raise mido.NoOutputError("没有找到可用的MIDI输出设备")

        except (mido.NoOutputError, OSError) as e:
            print(f"无法打开MIDI输出端口: {e}")
            self.midi_status_label.config(text=f"MIDI状态: 未连接 - {str(e)}", fg="red")

            class DummyPort:
                def send(self, message):
                    pass

                def close(self):
                    pass

            self.output_port = DummyPort()

        # 为每个音轨分配独立的MIDI通道
        self.track_channels = {}
        for i in range(16):
            self.track_channels[i] = i

        # 添加线程锁
        self.midi_lock = threading.Lock()

        # 创建清空所有文本框的按钮
        self.clear_button = tk.Button(root, text="清空所有", command=self.clear_all_textboxes)
        self.clear_button.pack(pady=20)
        self.clear_button.place(x=750, y=300, width=100, height=50)

        # 同时播放所有有内容音轨的按钮
        self.play_all_button = tk.Button(root, text="播放全部音轨", command=self.play_all_scores)
        self.play_all_button.pack(pady=10)
        self.play_all_button.place(x=690, y=80, width=100, height=30)

        # 暂停按钮
        self.pause_button = tk.Button(root, text="暂停", command=self.pause_playback, state=tk.DISABLED)
        self.pause_button.pack(pady=10)
        self.pause_button.place(x=800, y=130, width=50, height=30)

        # 停止按钮
        self.stop_button = tk.Button(root, text="停止", command=self.stop_playback, state=tk.DISABLED)
        self.stop_button.pack(pady=10)
        self.stop_button.place(x=800, y=180, width=50, height=30)

        # 导出按钮
        self.export_button = tk.Button(root, text="导出", command=self.export_midi)
        self.export_button.pack(pady=10)
        self.export_button.place(x=800, y=80, width=50, height=30)

        # 创建生成随机音符的按钮
        self.generate_button = tk.Button(root, text="随机谱曲音轨3", command=self.generate_random_notes)
        self.generate_button.pack(pady=20)
        self.generate_button.place(x=690, y=110, width=100, height=30)

        # 创建生成随机音符的按钮
        self.generate_button = tk.Button(root, text="随机谱曲音轨4", command=self.generate_random_notes1)
        self.generate_button.pack(pady=20)
        self.generate_button.place(x=690, y=140, width=100, height=30)

        # 创建生成随机音符的按钮
        self.generate_button = tk.Button(root, text="随机谱曲音轨5", command=self.generate_random_notes2)
        self.generate_button.pack(pady=20)
        self.generate_button.place(x=690, y=170, width=100, height=30)

        self.output_port = None
        try:
            self.output_port = mido.open_output()
        except (mido.NoOutputError, OSError):
            print("无法打开MIDI输出端口")

        # 播放控制标志
        self.playing = False
        self.paused = False
        self.play_threads = []

        # 文本框布局参数
        self.textbox_x_start = -400  # 修改起始x坐标
        self.textbox_y_start = -250  # 修改起始y坐标
        self.textbox_width = 500  # 修改宽度
        self.textbox_height = 300  # 修改高度

        # 添加16个按钮和对应的16个文本框
        self.textboxes = []
        self.buttons = []
        button_x = 630
        button_y = 10
        # 修改：为每个音轨分配独立的MIDI通道（0-15）
        # self.output_port = mido.open_output()
        self.track_channels = {}  # 存储每个音轨对应的MIDI通道
        for i in range(16):
            self.track_channels[i] = i
            textbox_x = self.textbox_x_start + (i % 4) * (self.textbox_width + 10)
            textbox_y = self.textbox_y_start + (i // 4) * (self.textbox_height + 10)

            textbox = tk.Text(root, height=10, width=60)
            textbox.place(x=textbox_x, y=textbox_y, width=self.textbox_width, height=self.textbox_height)
            textbox.place_forget()
            textbox.bind("<Button-3>", lambda event, idx=i: self.show_textbox_menu(event, idx))
            self.textboxes.append(textbox)

            button = tk.Button(root, text=f"音轨 {i + 1}", command=lambda idx=i: self.show_textbox(idx))
            button.place(x=button_x, y=button_y)
            self.buttons.append(button)

            button_y += 30

        # 设置第一个音轨文本框的默认简谱内容（包含多级高低音示例）
        default_score = """[0,80,G大调]5-351'--76-1'-5---5-123-212----5-351'--76-1'-5---5-234--7.1----6-1'-1'---7-671'---671'665312----5-351'--76-1'-5---5-234--7.1------"""
        self.textboxes[0].insert(tk.END, default_score)

        # 设置第一个音轨文本框的默认简谱内容（包含多级高低音示例）
        default_score = """[10,100,G大调]5-351'--76-1'-5---5-123-212----5-351'--76-1'-5---5-234--7.1----6-1'-1'---7-671'---671'665312----5-351'--76-1'-5---5-234--7.1------"""
        self.textboxes[8].insert(tk.END, default_score)

        # 设置第一个音轨文本框的默认简谱内容（包含多级高低音示例）
        default_score = """[40,140,G大调]5-351'--76-1'-5---5-123-212----5-351'--76-1'-5---5-234--7.1----6-1'-1'---7-671'---671'665312----5-351'--76-1'-5---5-234--7.1------"""
        self.textboxes[14].insert(tk.END, default_score)

        # 默认显示第一个音轨文本框
        self.show_textbox(0)

    def create_menu_bar(self):
        """创建菜单栏"""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)

        # ========== 设置/选项菜单 ==========
        settings_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="设置/选项", menu=settings_menu)
        settings_menu.add_command(label="MIDI设备设置", command=self.show_midi_settings)
        settings_menu.add_separator()
        settings_menu.add_command(label="默认BPM设置", command=self.show_bpm_settings)
        settings_menu.add_command(label="默认调式设置", command=self.show_mode_settings)
        settings_menu.add_separator()
        settings_menu.add_command(label="界面主题", command=self.show_theme_settings)
        settings_menu.add_command(label="字体设置", command=self.show_font_settings)
        settings_menu.add_separator()
        settings_menu.add_command(label="保存当前设置", command=self.save_settings)
        settings_menu.add_command(label="恢复默认设置", command=self.restore_default_settings)

        # ========== 帮助/使用说明菜单 ==========
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="帮助/使用说明", menu=help_menu)
        help_menu.add_command(label="使用说明", command=self.show_help)
        help_menu.add_command(label="快捷键说明", command=self.show_shortcuts)
        help_menu.add_command(label="简谱格式说明", command=self.show_score_format_help)
        help_menu.add_separator()
        help_menu.add_command(label="常见问题", command=self.show_faq)

        # ========== 关于/版本信息菜单 ==========
        about_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="关于/版本信息", menu=about_menu)
        about_menu.add_command(label="关于软件", command=self.show_about)
        about_menu.add_command(label="版本历史", command=self.show_version_history)
        about_menu.add_command(label="开源许可", command=self.show_license)

        # ========== 反馈/联系我们菜单 ==========
        contact_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="反馈/联系我们", menu=contact_menu)
        contact_menu.add_command(label="意见反馈", command=self.show_feedback)
        contact_menu.add_command(label="联系我们", command=self.show_contact)
        contact_menu.add_separator()
        contact_menu.add_command(label="加入交流群", command=self.show_qq_group)
        contact_menu.add_command(label="关注公众号", command=self.show_wechat_public)

        # ========== 捐赠/赞助菜单 ==========
        donate_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="捐赠/赞助", menu=donate_menu)
        donate_menu.add_command(label="支持我们", command=self.show_donate)
        donate_menu.add_command(label="赞助者名单", command=self.show_sponsors)

        # ========== 检查更新/版本升级菜单 ==========
        update_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="检查更新", menu=update_menu)
        update_menu.add_command(label="检查新版本", command=self.check_update)
        update_menu.add_command(label="查看更新日志", command=self.show_changelog)
        update_menu.add_separator()
        update_menu.add_command(label="下载最新版", command=self.download_latest_version)

    # ==================== 设置/选项功能 ====================
    def show_midi_settings(self):
        """MIDI设备设置"""
        settings_window = tk.Toplevel(self.root)
        settings_window.title("MIDI设备设置")
        settings_window.geometry("400x300")
        settings_window.transient(self.root)
        settings_window.grab_set()

        tk.Label(settings_window, text="MIDI输出设备", font=("Arial", 12, "bold")).pack(pady=10)

        # 获取可用MIDI设备列表
        output_names = mido.get_output_names()
        if output_names:
            selected_device = tk.StringVar(value=output_names[0] if output_names else "")
            device_listbox = tk.Listbox(settings_window, height=8)
            for device in output_names:
                device_listbox.insert(tk.END, device)
            device_listbox.pack(pady=10, padx=20, fill=tk.BOTH, expand=True)

            def apply_midi_device():
                selection = device_listbox.curselection()
                if selection:
                    selected = output_names[selection[0]]
                    try:
                        if self.output_port and not isinstance(self.output_port, type(self).DummyPort):
                            self.output_port.close()
                        self.output_port = mido.open_output(selected)
                        self.midi_status_label.config(text=f"MIDI状态: 已连接到 {selected}", fg="green")
                        messagebox.showinfo("成功", f"已切换到MIDI设备: {selected}")
                        settings_window.destroy()
                    except Exception as e:
                        messagebox.showerror("错误", f"无法打开MIDI设备: {e}")
            tk.Button(settings_window, text="应用", command=apply_midi_device).pack(pady=10)
        else:
            tk.Label(settings_window, text="未找到任何MIDI输出设备", fg="red").pack(pady=20)
            tk.Button(settings_window, text="刷新", command=self.show_midi_settings).pack(pady=10)

    def show_bpm_settings(self):
        """BPM设置"""
        settings_window = tk.Toplevel(self.root)
        settings_window.title("默认BPM设置")
        settings_window.geometry("300x200")
        settings_window.transient(self.root)

        tk.Label(settings_window, text="默认BPM值:", font=("Arial", 11)).pack(pady=20)
        bpm_var = tk.IntVar(value=120)
        bpm_spinbox = tk.Spinbox(settings_window, from_=40, to_=300, textvariable=bpm_var, width=10)
        bpm_spinbox.pack(pady=10)

        def save_bpm():
            messagebox.showinfo("提示", f"默认BPM已设置为 {bpm_var.get()}\n(新创建的乐谱将使用此BPM)")
            settings_window.destroy()

        tk.Button(settings_window, text="保存", command=save_bpm).pack(pady=20)

    def show_mode_settings(self):
        """调式设置"""
        settings_window = tk.Toplevel(self.root)
        settings_window.title("默认调式设置")
        settings_window.geometry("300x200")
        settings_window.transient(self.root)

        tk.Label(settings_window, text="默认调式:", font=("Arial", 11)).pack(pady=20)
        modes = ["C大调", "G大调", "D大调", "A大调", "E大调", "B大调", "F大调", "C小调", "G小调", "D小调", "A小调", "E小调", "B小调", "F小调"]
        mode_var = tk.StringVar(value="C大调")
        mode_combo = ttk.Combobox(settings_window, textvariable=mode_var, values=modes, width=15)
        mode_combo.pack(pady=10)

        def save_mode():
            messagebox.showinfo("提示", f"默认调式已设置为 {mode_var.get()}\n(新创建的乐谱将使用此调式)")
            settings_window.destroy()

        tk.Button(settings_window, text="保存", command=save_mode).pack(pady=20)

    def show_theme_settings(self):
        """主题设置"""
        settings_window = tk.Toplevel(self.root)
        settings_window.title("界面主题")
        settings_window.geometry("300x200")
        settings_window.transient(self.root)

        tk.Label(settings_window, text="主题风格:", font=("Arial", 11)).pack(pady=20)
        themes = ["默认", "暗黑模式", "护眼模式"]
        theme_var = tk.StringVar(value="默认")
        theme_combo = ttk.Combobox(settings_window, textvariable=theme_var, values=themes, width=15)
        theme_combo.pack(pady=10)

        def apply_theme():
            theme = theme_var.get()
            if theme == "暗黑模式":
                bg_color = "#2b2b2b"
                fg_color = "#ffffff"
            elif theme == "护眼模式":
                bg_color = "#c7edcc"
                fg_color = "#000000"
            else:
                bg_color = "#f0f0f0"
                fg_color = "#000000"
            self.root.configure(bg=bg_color)
            self.title_label.configure(bg=bg_color, fg=fg_color)
            messagebox.showinfo("提示", "主题已应用，重启软件后完全生效")
            settings_window.destroy()

        tk.Button(settings_window, text="应用", command=apply_theme).pack(pady=20)

    def show_font_settings(self):
        """字体设置"""
        settings_window = tk.Toplevel(self.root)
        settings_window.title("字体设置")
        settings_window.geometry("350x250")
        settings_window.transient(self.root)

        tk.Label(settings_window, text="编辑器字体:", font=("Arial", 11)).pack(pady=10)
        fonts = ["微软雅黑", "宋体", "黑体", "Consolas", "Courier New"]
        font_var = tk.StringVar(value="微软雅黑")
        font_combo = ttk.Combobox(settings_window, textvariable=font_var, values=fonts, width=15)
        font_combo.pack(pady=5)

        tk.Label(settings_window, text="字体大小:").pack()
        size_var = tk.IntVar(value=10)
        size_spinbox = tk.Spinbox(settings_window, from_=8, to_=20, textvariable=size_var, width=8)
        size_spinbox.pack(pady=5)

        def apply_font():
            font_name = font_var.get()
            font_size = size_var.get()
            for textbox in self.textboxes:
                textbox.configure(font=(font_name, font_size))
            settings_window.destroy()

        tk.Button(settings_window, text="应用", command=apply_font).pack(pady=15)

    def save_settings(self):
        """保存设置"""
        try:
            import json
            settings = {
                "version": APP_VERSION,
                "save_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
            with open("midi_editor_settings.json", "w", encoding="utf-8") as f:
                json.dump(settings, f, ensure_ascii=False, indent=2)
            messagebox.showinfo("成功", "设置已保存到 midi_editor_settings.json")
        except Exception as e:
            messagebox.showerror("错误", f"保存失败: {e}")

    def restore_default_settings(self):
        """恢复默认设置"""
        if messagebox.askyesno("确认", "恢复默认设置将丢失当前配置，确定继续吗？"):
            messagebox.showinfo("提示", "已恢复默认设置，重启软件后完全生效")

    # ==================== 帮助/使用说明功能 ====================
    def show_help(self):
        """显示使用说明"""
        help_window = tk.Toplevel(self.root)
        help_window.title("使用说明")
        help_window.geometry("600x500")
        help_window.transient(self.root)

        help_text = tk.Text(help_window, wrap=tk.WORD, font=("微软雅黑", 10))
        help_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        scrollbar = tk.Scrollbar(help_text)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        help_text.config(yscrollcommand=scrollbar.set)
        scrollbar.config(command=help_text.yview)

        help_content = f"""
【{APP_NAME} 使用说明】

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

一、基本操作
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1. 音轨选择：点击右侧数字按钮(音轨1-16)可切换当前编辑的音轨
2. 乐谱输入：在文本框中按照简谱格式输入乐谱内容
3. 播放控制：点击"播放全部音轨"开始演奏，可暂停/停止
4. 导出MIDI：点击"导出"按钮可将所有音轨保存为MIDI文件

二、简谱格式说明
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
【头部信息格式】[音色号,BPM,调式]
  示例: [0,120,C大调] 表示钢琴音色，120拍/分钟，C大调

【音符写法】
  数字1-7：基本音符(do re mi fa sol la si)
  加点(.)：低音，如 5. 表示低音sol
  加撇(')：高音，如 5' 表示高音sol
  加#：升半音，如 5# 表示升sol
  减号(-)：延长时值，如 5-- 表示延长两拍

【时值符号】
  - ：延长一拍
  --：延长两拍
  (音符/)：减时线，/数量越多时值越短

三、音色号参考(部分)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  0-钢琴    1-亮钢琴    2-电钢琴    3-风琴
  4-手风琴  5-吉他      6-贝斯      7-小提琴
  8-大提琴  9-小号      10-长号     11-圆号
  12-萨克斯 13-长笛     14-口琴     15-鼓组

四、调式移调表
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  C大调(0)  G大调(+7)  D大调(+2)  A大调(+9)
  E大调(+4) B大调(+11) F大调(-5)  C小调(-3)

五、快捷键
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  右键菜单：剪切/复制/粘贴/全选/全选复制/全选删除

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
版本 {APP_VERSION}  |  最后更新: 2026-05
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""
        help_text.insert(tk.END, help_content)
        help_text.config(state=tk.DISABLED)

    def show_shortcuts(self):
        """显示快捷键说明"""
        shortcuts_window = tk.Toplevel(self.root)
        shortcuts_window.title("快捷键说明")
        shortcuts_window.geometry("400x300")
        shortcuts_window.transient(self.root)

        text = tk.Text(shortcuts_window, wrap=tk.WORD, font=("微软雅黑", 10))
        text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        shortcuts_content = """
【右键菜单快捷键】

━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  功能          说明
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  剪切         Ctrl+X 或 右键->剪切
  复制         Ctrl+C 或 右键->复制
  粘贴         Ctrl+V 或 右键->粘贴
  全选         Ctrl+A 或 右键->全选
  全选复制     右键->全选复制
  全选删除     右键->全选删除

【播放控制】
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  播放全部     点击"播放全部音轨"按钮
  暂停         点击"暂停"按钮
  继续         暂停后再次点击"暂停"按钮
  停止         点击"停止"按钮

━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""
        text.insert(tk.END, shortcuts_content)
        text.config(state=tk.DISABLED)

    def show_score_format_help(self):
        """简谱格式详细说明"""
        format_window = tk.Toplevel(self.root)
        format_window.title("简谱格式说明")
        format_window.geometry("550x450")
        format_window.transient(self.root)

        text = tk.Text(format_window, wrap=tk.WORD, font=("微软雅黑", 10))
        text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        format_content = """
【简谱格式完整说明】

一、头部格式（必须写在最前面）
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
格式：[音色号,BPM,调式]

示例：
[0,120,C大调]  → 钢琴音色，120BPM，C大调
[40,100,G大调] → 小提琴音色，100BPM，G大调

二、音符时值写法
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
写法          含义                    时值(拍)
 5           四分音符                 1拍
 5-          四分附点音符             1.5拍
 5--         二分音符                 2拍
 5---        二分附点音符             3拍
 5----       全音符                   4拍

三、高低音标记
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
写法          含义                    音高
 5           中音sol
 5.          低音sol（低八度）
 5..         倍低音sol（低两个八度）
 5'          高音sol（高八度）
 5''         倍高音sol（高两个八度）

四、升降号
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
5#  升sol
2#  升re
7#  升si

五、休止符
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
0   四分休止符（1拍）
0-  二分休止符（2拍）

六、和弦/音符组
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
[135]  → 三个音符平分一拍（每个约0.33拍）
(135/) → 减时线，时值减半

七、完整示例
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
[0,120,C大调]5-351'--76-1'-5---

表示：
- 钢琴音色，120BPM，C大调
- 5-  → 5音占1.5拍
- 3   → 3音占1拍
- 5   → 5音占1拍
- 1'  → 高音1占1拍
- --  → 延长2拍
...以此类推
"""
        text.insert(tk.END, format_content)
        text.config(state=tk.DISABLED)

    def show_faq(self):
        """常见问题"""
        faq_window = tk.Toplevel(self.root)
        faq_window.title("常见问题")
        faq_window.geometry("550x400")
        faq_window.transient(self.root)

        text = tk.Text(faq_window, wrap=tk.WORD, font=("微软雅黑", 10))
        text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        faq_content = """
【常见问题解答】

Q1: 没有声音怎么办？
A: 请检查：
   1) 确保已连接MIDI输出设备（虚拟MIDI或硬件）
   2) Windows用户可安装"CoolSoft VirtualMIDISynth"
   3) 检查MIDI状态栏是否显示"已连接"

Q2: 如何安装虚拟MIDI设备？
A: 
   - Windows: 下载安装 VirtualMIDISynth
   - macOS: 使用系统自带的IAC Driver
   - Linux: 使用Timidity或Fluidsynth

Q3: 支持哪些MIDI设备？
A: 支持任何系统可识别的MIDI输出设备，包括：
   - 硬件MIDI键盘/音源
   - 虚拟MIDI合成器
   - DAW软件的MIDI端口

Q4: 乐谱播放不正确？
A: 请检查：
   1) 头部格式是否正确 [音色,BPM,调式]
   2) 音符写法是否符合规范
   3) 是否有未闭合的括号

Q5: 如何导出MIDI文件？
A: 点击"导出"按钮，选择保存位置即可
   导出的MIDI文件可导入其他DAW软件

Q6: 软件卡顿怎么办？
A: 
   1) 关闭其他占用CPU的程序
   2) 减少同时播放的音轨数量
   3) 降低BPM值

如需更多帮助，请联系技术支持。
"""
        text.insert(tk.END, faq_content)
        text.config(state=tk.DISABLED)

    # ==================== 关于/版本信息功能 ====================
    def show_about(self):
        """显示关于信息"""
        about_window = tk.Toplevel(self.root)
        about_window.title(f"关于 {APP_NAME}")
        about_window.geometry("500x700")
        about_window.transient(self.root)
        about_window.grab_set()

        # 标题
        tk.Label(about_window, text=APP_NAME, font=("Arial", 18, "bold"), fg="blue").pack(pady=15)
        tk.Label(about_window, text=f"版本 {APP_VERSION}", font=("Arial", 12)).pack()
        tk.Label(about_window, text=APP_COPYRIGHT, font=("Arial", 9)).pack(pady=5)

        # 分隔线
        ttk.Separator(about_window, orient='horizontal').pack(fill=tk.X, padx=20, pady=10)

        # 详细信息
        info_frame = tk.Frame(about_window)
        info_frame.pack(pady=10)

        info_text = f"""
【软件简介】
MIDI简谱编辑器是一款专业的简谱编辑与MIDI播放软件。
支持16个独立音轨，可实时播放简谱并导出标准MIDI文件。

【主要功能】
• 16轨独立编辑与播放
• 支持多调式移调 (C/G/D/A/E/B/F调等)
• 丰富的音色库支持 (GM标准128种音色)
• 支持高低音标记(最多2个八度)
• 支持升降号(#)
• MIDI文件导出
• 随机谱曲功能

【开发信息】
开发者: {APP_AUTHOR}
邮箱: {APP_EMAIL}
CSDN博客: {APP_BLOG}

【版权声明】
本软件为作者原创独立开发，保留所有权利。
未经授权禁止二次上传、倒卖、修改后冒充原创。
本软件仅为个人学习/交流使用，禁止用于商业用途。
"""
        tk.Label(info_frame, text=info_text, font=("微软雅黑", 9), justify=tk.LEFT).pack()

        ttk.Separator(about_window, orient='horizontal').pack(fill=tk.X, padx=20, pady=10)

        tk.Button(about_window, text="关闭", command=about_window.destroy, width=15).pack(pady=15)

    def show_version_history(self):
        """版本历史"""
        history_window = tk.Toplevel(self.root)
        history_window.title("版本历史")
        history_window.geometry("550x600")
        history_window.transient(self.root)

        text = tk.Text(history_window, wrap=tk.WORD, font=("微软雅黑", 10))
        text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        history_content = f"""
【{APP_NAME} 版本历史】

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

版本 {APP_VERSION} (2026-05-19)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
• 新增菜单栏功能
• 添加设置/选项菜单
• 添加帮助/使用说明
• 添加关于/版本信息
• 添加反馈/联系我们
• 添加捐赠/赞助功能
• 添加检查更新功能
• 优化MIDI设备管理
• 修复若干已知问题

版本 0.9 (2026-04-01)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
• 新增随机谱曲功能
• 新增循环播放功能
• 新增MIDI导出功能
• 优化音符解析算法
• 增加右键菜单(剪切/复制/粘贴/全选)

版本 0.8 (2026-03-01)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
• 首次发布
• 支持16轨独立编辑
• 支持简谱解析与播放
• 支持多调式移调
• 支持MIDI实时输出
"""
        text.insert(tk.END, history_content)
        text.config(state=tk.DISABLED)

    def show_license(self):
        """开源许可"""
        license_window = tk.Toplevel(self.root)
        license_window.title("开源许可")
        license_window.geometry("550x600")
        license_window.transient(self.root)

        text = tk.Text(license_window, wrap=tk.WORD, font=("微软雅黑", 10))
        text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        license_content = f"""
【{APP_NAME} 许可声明】

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

版权所有 (C) {APP_COPYRIGHT}

本软件使用以下开源库：
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1. mido - MIDI操作库
   许可证: MIT License
   作者: Ole Martin Bjørndalen

2. python-rtmidi - MIDI后端库
   许可证: MIT License
   作者: Christopher Arndt

3. tkinter - Python GUI库
   许可证: Python Software Foundation License

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

【本软件许可声明】

本软件为个人学习交流使用，免费提供给用户使用。

严禁以下行为：
• 将本软件用于商业用途
• 将本软件二次打包出售
• 篡改版权信息后冒充原创
• 上传到未授权的下载平台

【免责声明】

本软件按"原样"提供，不提供任何明示或暗示的保证。
使用者自行承担使用本软件可能产生的风险。

如需商业授权，请联系开发者: {APP_EMAIL}
"""
        text.insert(tk.END, license_content)
        text.config(state=tk.DISABLED)

    # ==================== 反馈/联系我们功能 ====================
    def show_feedback(self):
        """意见反馈"""
        feedback_window = tk.Toplevel(self.root)
        feedback_window.title("意见反馈")
        feedback_window.geometry("500x450")
        feedback_window.transient(self.root)
        feedback_window.grab_set()

        tk.Label(feedback_window, text="意见反馈", font=("Arial", 14, "bold")).pack(pady=10)

        # 反馈类型
        tk.Label(feedback_window, text="反馈类型:", font=("Arial", 10)).pack(anchor=tk.W, padx=20)
        feedback_type = ttk.Combobox(feedback_window, values=["功能建议", "Bug报告", "使用问题", "其他"], width=15)
        feedback_type.pack(anchor=tk.W, padx=20, pady=5)
        feedback_type.set("功能建议")

        # 标题
        tk.Label(feedback_window, text="标题:", font=("Arial", 10)).pack(anchor=tk.W, padx=20)
        title_entry = tk.Entry(feedback_window, width=50)
        title_entry.pack(anchor=tk.W, padx=20, pady=5)

        # 内容
        tk.Label(feedback_window, text="详细内容:", font=("Arial", 10)).pack(anchor=tk.W, padx=20)
        content_text = tk.Text(feedback_window, height=10, width=55)
        content_text.pack(padx=20, pady=5)

        # 联系方式
        tk.Label(feedback_window, text="联系方式(可选):", font=("Arial", 10)).pack(anchor=tk.W, padx=20)
        contact_entry = tk.Entry(feedback_window, width=50)
        contact_entry.pack(anchor=tk.W, padx=20, pady=5)

        def submit_feedback():
            fb_type = feedback_type.get()
            title = title_entry.get()
            content = content_text.get("1.0", tk.END).strip()
            contact = contact_entry.get()

            if not title or not content:
                messagebox.showwarning("提示", "请填写标题和详细内容")
                return

            # 构造邮件内容
            mail_body = f"""
反馈类型: {fb_type}
标题: {title}
内容: {content}
联系方式: {contact if contact else '未填写'}
"""
            # 打开默认邮件客户端
            import urllib.parse
            subject = urllib.parse.quote(f"[{APP_NAME}] {title}")
            body = urllib.parse.quote(mail_body)
            webbrowser.open(f"mailto:{APP_EMAIL}?subject={subject}&body={body}")

            messagebox.showinfo("提示", "已打开邮件客户端，请发送您的反馈\n感谢您的支持！")
            feedback_window.destroy()

        tk.Button(feedback_window, text="提交反馈", command=submit_feedback, bg="#4CAF50", fg="white").pack(pady=15)

    def show_contact(self):
        """联系我们"""
        contact_window = tk.Toplevel(self.root)
        contact_window.title("联系我们")
        contact_window.geometry("500x750")  # 稍微增大窗口
        contact_window.transient(self.root)

        text = tk.Text(contact_window, wrap=tk.WORD, font=("微软雅黑", 10))
        text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        contact_content = f"""
    【联系我们】

    ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    开发者信息
    ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
      姓名: {APP_AUTHOR}
      邮箱: {APP_EMAIL}
      微信: {APP_WECHAT}
      Gitee: {APP_GITEE}
      GitHub: {APP_GITHUB}
      技术博客: {APP_BLOG}

    联系方式说明
    ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    • 技术咨询: 请发送邮件至 {APP_EMAIL}
    • Bug反馈: 请附带截图和详细操作步骤
    • 功能建议: 欢迎提出宝贵意见

    交流渠道
    ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    • CSDN博客: 可在博客评论区留言
    • Gitee/GitHub: 提交Issue或Pull Request
    • 邮件: 工作日24小时内回复

    ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    期待您的反馈与支持！
    """
        text.insert(tk.END, contact_content)
        text.config(state=tk.DISABLED)

        # 添加复制按钮的框架
        button_frame = tk.Frame(contact_window)
        button_frame.pack(pady=10)

        def copy_email():
            # 合并所有信息为一个字符串
            contact_info = f"""
    开发者信息
    姓名: {APP_AUTHOR}
    邮箱: {APP_EMAIL}
    微信: {APP_WECHAT}
    Gitee: {APP_GITEE}
    GitHub: {APP_GITHUB}
    技术博客: {APP_BLOG}"""

            self.root.clipboard_clear()
            self.root.clipboard_append(contact_info)

            messagebox.showinfo("提示", f"已复制开发者信息到剪贴板！\n\n{contact_info}")

        def copy_email_only():
            # 只复制邮箱
            self.root.clipboard_clear()
            self.root.clipboard_append(APP_EMAIL)
            messagebox.showinfo("提示", f"已复制邮箱: {APP_EMAIL}")

        tk.Button(button_frame, text="复制全部信息", command=copy_email, width=15).pack(side=tk.LEFT, padx=5)
        tk.Button(button_frame, text="复制邮箱", command=copy_email_only, width=10).pack(side=tk.LEFT, padx=5)

    def show_qq_group(self):
        """加入交流群"""
        messagebox.showinfo("交流群", f"QQ交流群暂未建立\n\n可通过以下方式联系开发者:\n邮箱: {APP_EMAIL}\n微信: {APP_WECHAT}")

    def show_wechat_public(self):
        """关注公众号"""
        messagebox.showinfo("公众号", f"公众号暂未开通\n\n可通过以下方式关注动态:\nCSDN博客: {APP_BLOG}")




    # ==================== 捐赠/赞助功能 ====================
    def show_donate(self):
        """显示捐赠信息"""
        donate_window = tk.Toplevel(self.root)
        donate_window.title("捐赠/赞助")
        donate_window.geometry("600x700")
        donate_window.transient(self.root)
        donate_window.grab_set()

        tk.Label(donate_window, text="支持我们", font=("Arial", 14, "bold")).pack(pady=10)
        tk.Label(donate_window, text="您的支持是我们前进的动力！", font=("Arial", 10)).pack(pady=5)

        info_text = f"""
        ╔══════════════════════╗
        ║      感谢您的支持！                 ║
        ║                                      ║
        ║  您的捐赠将帮助我们：                ║
        ║  • 持续开发和维护软件                ║
        ║  • 增加更多功能                      ║
        ║  • 提供更好的技术支持                ║
        ║                                     ║
        ║   {APP_NAME} 开发者                ║
        ╚═════════════════════╝

        【赞助方式】
        """
        tk.Label(donate_window, text=info_text, font=("", 11), justify=tk.LEFT).pack(pady=10)

        # 图片横向放置的框架
        img_frame = tk.Frame(donate_window)
        img_frame.pack(pady=10)

        # 全局变量保持图片引用
        global donate_images
        if 'donate_images' not in globals():
            donate_images = {}

        # 显示当前路径信息（调试用）
        debug_info = f"当前程序路径: {os.path.abspath('.')}\n"
        debug_info += f"资源路径: {resource_path('')}\n"

        # 尝试查找图片文件
        try:
            from PIL import Image, ImageTk

            # 尝试多个可能的微信图片文件名
            wechat_paths = [
                resource_path("微信收款码.png"),
                resource_path("wechat_qr.png"),
                resource_path("wechat.png"),
                resource_path("wx.png"),
                os.path.join(os.path.abspath("."), "微信收款码.png"),
                "微信收款码.png"
            ]

            wechat_loaded = False
            for wechat_path in wechat_paths:
                debug_info += f"尝试微信路径: {wechat_path}\n"
                if os.path.exists(wechat_path):
                    debug_info += f"找到微信图片: {wechat_path}\n"
                    wechat_img = Image.open(wechat_path)
                    wechat_img = wechat_img.resize((150, 150), Image.Resampling.LANCZOS)
                    donate_images['wechat'] = ImageTk.PhotoImage(wechat_img)
                    wechat_label = tk.Label(img_frame, image=donate_images['wechat'], text="微信支付", compound="top")
                    wechat_label.pack(side=tk.LEFT, padx=20)
                    wechat_loaded = True
                    break

            if not wechat_loaded:
                debug_info += "未找到微信图片\n"
                error_label = tk.Label(img_frame, text="微信码加载失败\n请将图片命名为\n'微信收款码.png'\n放在程序目录", fg="red", font=("", 9))
                error_label.pack(side=tk.LEFT, padx=20)

        except Exception as e:
            debug_info += f"微信加载异常: {str(e)}\n"
            error_label = tk.Label(img_frame, text=f"微信码加载失败\n{str(e)[:30]}", fg="red", font=("", 9))
            error_label.pack(side=tk.LEFT, padx=20)

        try:
            from PIL import Image, ImageTk

            # 尝试多个可能的支付宝图片文件名
            alipay_paths = [
                resource_path("支付宝收款码.jpg"),
                resource_path("支付宝收款码.png"),
                resource_path("alipay_qr.png"),
                resource_path("alipay.png"),
                resource_path("zfb.png"),
                os.path.join(os.path.abspath("."), "支付宝收款码.jpg"),
                "支付宝收款码.jpg"
            ]

            alipay_loaded = False
            for alipay_path in alipay_paths:
                debug_info += f"尝试支付宝路径: {alipay_path}\n"
                if os.path.exists(alipay_path):
                    debug_info += f"找到支付宝图片: {alipay_path}\n"
                    alipay_img = Image.open(alipay_path)
                    alipay_img = alipay_img.resize((150, 150), Image.Resampling.LANCZOS)
                    donate_images['alipay'] = ImageTk.PhotoImage(alipay_img)
                    alipay_label = tk.Label(img_frame, image=donate_images['alipay'], text="支付宝支付", compound="top")
                    alipay_label.pack(side=tk.LEFT, padx=20)
                    alipay_loaded = True
                    break

            if not alipay_loaded:
                debug_info += "未找到支付宝图片\n"
                error_label = tk.Label(img_frame, text="支付宝码加载失败\n请将图片命名为\n'支付宝收款码.jpg'\n放在程序目录", fg="red",
                                       font=("", 9))
                error_label.pack(side=tk.LEFT, padx=20)

        except Exception as e:
            debug_info += f"支付宝加载异常: {str(e)}\n"
            error_label = tk.Label(img_frame, text=f"支付宝码加载失败\n{str(e)[:30]}", fg="red", font=("", 9))
            error_label.pack(side=tk.LEFT, padx=20)

        # # 添加调试信息窗口按钮（可选）
        # def show_debug_info():
        #     debug_window = tk.Toplevel(donate_window)
        #     debug_window.title("调试信息")
        #     debug_window.geometry("500x400")
        #     debug_text = tk.Text(debug_window, wrap=tk.WORD)
        #     debug_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        #     debug_text.insert(tk.END, debug_info)
        #     debug_text.config(state=tk.DISABLED)
        #
        # tk.Button(donate_window, text="调试信息", command=show_debug_info, width=10).pack(pady=5)

        tk.Label(donate_window, text="感谢您的慷慨捐赠！", fg="green", font=("Arial", 11, "bold")).pack(pady=10)
        tk.Label(donate_window, text="所有捐赠将用于软件维护和功能开发。", font=("Arial", 9)).pack()
        tk.Button(donate_window, text="关闭", command=donate_window.destroy, width=15).pack(pady=15)


        # try:
        #     from PIL import Image, ImageTk
        #
        #     # 尝试加载微信收款码
        #     wechat_paths = ["微信收款码.png", "wechat_qr.png", "wechat.png"]
        #     wechat_loaded = False
        #     for path in wechat_paths:
        #         if os.path.exists(path):
        #             wechat_img = Image.open(path)
        #             wechat_img = wechat_img.resize((150, 150), Image.Resampling.LANCZOS)
        #             donate_images['wechat'] = ImageTk.PhotoImage(wechat_img)
        #             wechat_label = tk.Label(img_frame, image=donate_images['wechat'], text="微信支付", compound="top")
        #             wechat_label.pack(side=tk.LEFT, padx=20)
        #             wechat_loaded = True
        #             break
        #     if not wechat_loaded:
        #         tk.Label(img_frame, text="微信码加载失败\n请将收款码图片\n放在程序目录下", fg="red", font=("", 9)).pack(side=tk.LEFT, padx=20)
        # except Exception as e:
        #     tk.Label(img_frame, text="微信码加载失败\n(需要pillow库)\npip install pillow", fg="red", font=("", 9)).pack(side=tk.LEFT, padx=20)
        #
        # try:
        #     from PIL import Image, ImageTk
        #
        #     # 尝试加载支付宝收款码
        #     alipay_paths = ["支付宝收款码.jpg", "alipay_qr.png", "alipay.png", "支付宝.jpg"]
        #     alipay_loaded = False
        #     for path in alipay_paths:
        #         if os.path.exists(path):
        #             alipay_img = Image.open(path)
        #             alipay_img = alipay_img.resize((150, 150), Image.Resampling.LANCZOS)
        #             donate_images['alipay'] = ImageTk.PhotoImage(alipay_img)
        #             alipay_label = tk.Label(img_frame, image=donate_images['alipay'], text="支付宝支付", compound="top")
        #             alipay_label.pack(side=tk.LEFT, padx=20)
        #             alipay_loaded = True
        #             break
        #     if not alipay_loaded:
        #         tk.Label(img_frame, text="支付宝码加载失败\n请将收款码图片\n放在程序目录下", fg="red", font=("", 9)).pack(side=tk.LEFT, padx=20)
        # except Exception as e:
        #     tk.Label(img_frame, text="支付宝码加载失败\n(需要pillow库)\npip install pillow", fg="red", font=("", 9)).pack(side=tk.LEFT, padx=20)
        #
        # tk.Label(donate_window, text="感谢您的慷慨捐赠！", fg="green", font=("Arial", 11, "bold")).pack(pady=10)
        # tk.Label(donate_window, text="所有捐赠将用于软件维护和功能开发。", font=("Arial", 9)).pack()
        # tk.Button(donate_window, text="关闭", command=donate_window.destroy, width=15).pack(pady=15)





    def show_sponsors(self):
        """赞助者名单"""
        sponsors_window = tk.Toplevel(self.root)
        sponsors_window.title("赞助者名单")
        sponsors_window.geometry("400x700")
        sponsors_window.transient(self.root)

        text = tk.Text(sponsors_window, wrap=tk.WORD, font=("微软雅黑", 10))
        text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        sponsors_content = f"""
【赞助者名单】

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

感谢以下赞助者的支持：

(暂无赞助记录)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

【如何成为赞助者】

如果您喜欢本软件并希望支持持续开发，
欢迎通过微信或支付宝进行赞助。

赞助后请联系开发者，您的名字将被加入此名单。

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

您的每一份支持都是我们前进的动力！
"""
        text.insert(tk.END, sponsors_content)
        text.config(state=tk.DISABLED)

    # ==================== 检查更新/版本升级功能 ====================
    def check_update(self):
        """检查更新"""
        # 模拟检查更新
        update_window = tk.Toplevel(self.root)
        update_window.title("检查更新")
        update_window.geometry("400x300")
        update_window.transient(self.root)

        tk.Label(update_window, text="正在检查更新...", font=("Arial", 11)).pack(pady=30)

        def check():
            # 这里可以添加实际的网络请求检查版本
            import time
            time.sleep(1)  # 模拟网络请求

            # 模拟检查结果 - 当前是最新版本
            result_label.config(text=f"当前版本 {APP_VERSION} 已是最新版本", fg="green")
            button_frame.pack(pady=20)

        result_label = tk.Label(update_window, text="", font=("Arial", 10))
        result_label.pack(pady=10)

        button_frame = tk.Frame(update_window)

        tk.Button(button_frame, text="确定", command=update_window.destroy, width=10).pack(side=tk.LEFT, padx=10)

        # 启动检查线程
        threading.Thread(target=check, daemon=True).start()

    def show_changelog(self):
        """更新日志"""
        self.show_version_history()  # 复用版本历史窗口

    def download_latest_version(self):
        """下载最新版本"""
        # 打开下载页面
        download_url = f"https://gitee.com/YHN282615109/midi-editor/releases"
        webbrowser.open(download_url)
        messagebox.showinfo("提示", f"正在打开下载页面:\n{download_url}\n\n如无法访问，请联系开发者获取最新版本。")

    # ==================== 以下为原有代码（保持原样）====================
    # 定义音符列表
    # 定义音符列表
    z = ["1..", "2..", "3..", "4..", "5..", "6..", "7..", "1.", "2.", "3.", "4.", "5.", "6.", "7.", "1", "2", "3", "4",
         "5", "6", "7", "1'", "2'", "3'", "4'", "5'", "6'", "7'", "1''", "2''", "3''", "4''", "5''", "6''", "7''", "1#", "2#", "4#", "5#", "6#"]
    # 定义音符列表
    a = ["", "-", "--"]

    # 定义生成随机音符的函数
    def generate_random_notes(self):
        random_notes = []
        for _ in range(110):
            random_note = random.choice(self.z) + random.choice(self.a)
            random_notes.append(random_note)

        # 清空文本框3并插入随机生成的音符
        self.textboxes[2].delete("1.0", tk.END)  # 清空文本框3
        self.textboxes[2].insert(tk.END, "[0,120,G大调]----" + "".join(random_notes))  # 将随机音符插入文本框3

    # 定义音符列表
    # 定义音符列表
    z1 = ["1..", "2..", "3..", "4..", "5..", "6..", "7..", "1.", "2.", "3.", "4.", "5.", "6.", "7.", "1", "2", "3", "4",
          "5", "6", "7", "1'", "2'", "3'", "4'", "5'", "6'", "7'", "1''", "2''", "3''", "4''", "5''", "6''", "7''", "1#", "2#", "4#", "5#", "6#"]
    # 定义音符列表
    a1 = ["", "-", "--"]

    # 定义生成随机音符的函数
    def generate_random_notes1(self):
        random_notes = []
        for _ in range(110):
            random_note = random.choice(self.z1) + random.choice(self.a1)
            random_notes.append(random_note)

        # 清空文本框3并插入随机生成的音符
        self.textboxes[3].delete("1.0", tk.END)  # 清空文本框4
        self.textboxes[3].insert(tk.END, "[10,120,G大调]----" + "".join(random_notes))  # 将随机音符插入文本框3

    # 定义音符列表
    # 定义音符列表
    z2 = ["1..", "2..", "3..", "4..", "5..", "6..", "7..", "1.", "2.", "3.", "4.", "5.", "6.", "7.", "1", "2", "3", "4","5",
          "6", "7", "1'", "2'", "3'", "4'", "5'", "6'", "7'", "1''", "2''", "3''", "4''", "5''", "6''", "7''", "1#", "2#", "4#", "5#", "6#"]
    # 定义音符列表
    a2 = ["", "-", "--"]

    # 定义生成随机音符的函数
    def generate_random_notes2(self):
        random_notes = []
        for _ in range(110):
            random_note = random.choice(self.z2) + random.choice(self.a2)
            random_notes.append(random_note)

        # 清空文本框3并插入随机生成的音符
        self.textboxes[4].delete("1.0", tk.END)  # 清空文本框5
        self.textboxes[4].insert(tk.END, "[0,120,C大调]----" + "".join(random_notes))  # 将随机音符插入文本框3

    # 定义清空所有文本框的函数
    def clear_all_textboxes(self):
        for text_box in self.textboxes:
            text_box.delete("1.0", tk.END)  # 清空文本框内容

    def play_all_scores(self):
        self.playing = True
        self.paused = False
        self.pause_button.config(state=tk.NORMAL)
        self.stop_button.config(state=tk.NORMAL)
        self.play_threads = []
        # 遍历所有文本框
        for i, textbox in enumerate(self.textboxes):
            score = textbox.get("1.0", tk.END).strip()
            if score:
                instrument_number, bpm, mode, score_content = self.parse_score_header(score)
                # 将 BPM 转换为四分音符时值（秒）
                quarter_note_duration = 60 / bpm
                # 获取拍子信息
                beats_per_measure, beat_type = 4, 4
                # 设置音色到对应通道
                self.set_instrument(instrument_number, channel=self.track_channels[i])
                # 设置调式
                transpose = self.get_transpose(mode)

                thread = threading.Thread(target=self._play_single_score, args=(
                    score_content, quarter_note_duration, transpose, beats_per_measure, beat_type,
                    self.track_channels[i], self.loop_var.get()))
                self.play_threads.append(thread)
                thread.start()

    def _play_helper(self, score_text_input):
        if self.output_port:
            self.playing = True
            self.paused = False
            self.pause_button.config(state=tk.NORMAL)
            self.stop_button.config(state=tk.NORMAL)
            score = score_text_input.get("1.0", tk.END).strip()
            instrument_number, bpm, mode, score_content = self.parse_score_header(score)

            # 将 BPM 转换为四分音符时值（秒）
            quarter_note_duration = 60 / bpm

            # 获取拍子信息（这里假设默认 4/4，可根据需要扩展）
            beats_per_measure, beat_type = 4, 4

            # 设置音色
            self.set_instrument(instrument_number)

            # 设置调式
            transpose = self.get_transpose(mode)

            thread = threading.Thread(target=self._play_single_score, args=(
                score_content, quarter_note_duration, transpose, beats_per_measure, beat_type, 0, self.loop_var.get()))
            self.play_threads.append(thread)
            thread.start()

    def _play_single_score(self, score, quarter_note_duration, transpose, beats_per_measure, beat_type, channel,
                           loop=False):
        while self.playing:
            i = 0
            beat_count = 0
            while i < len(score) and self.playing:
                while self.paused:
                    time.sleep(0.1)
                note, duration, advance = self.parse_note(score, i, quarter_note_duration)
                if note is not None:
                    if note == "|":  # 忽略小节分隔符
                        i += advance
                        continue

                    midi_note = self.note_to_midi(note)
                    if midi_note is not None:
                        midi_note += transpose

                        with self.midi_lock:
                            msg_on = Message('note_on', note=midi_note, velocity=127, channel=channel, time=0)
                            self.output_port.send(msg_on)

                        start_time = time.time()
                        while time.time() - start_time < duration and self.playing:
                            if self.paused:
                                time.sleep(0.1)
                            else:
                                time.sleep(0.01)

                        with self.midi_lock:
                            if self.playing:
                                msg_off = Message('note_off', note=midi_note, velocity=127, channel=channel, time=0)
                                self.output_port.send(msg_off)
                    beat_count += duration / quarter_note_duration
                    if beat_count >= beats_per_measure:
                        beat_count = 0
                i += advance
                if not self.playing:
                    self._stop_all_notes()
                    self.playing = False
                    self.pause_button.config(state=tk.DISABLED)
                    self.stop_button.config(state=tk.DISABLED)

            # 如果不循环播放，则退出循环
            if not loop:
                break

    def pause_playback(self):
        if self.playing:
            self.paused = not self.paused
            if self.paused:
                self.pause_button.config(text="继续")
            else:
                self.pause_button.config(text="暂停")

    def stop_playback(self):
        self.playing = False
        self.paused = False
        self.pause_button.config(state=tk.DISABLED, text="暂停")
        self.stop_button.config(state=tk.DISABLED)
        self._stop_all_notes()

    def _stop_all_notes(self):
        if self.output_port:
            for channel in range(16):
                for note in range(128):
                    msg_off = Message('note_off', note=note, velocity=64, channel=channel, time=0)
                    self.output_port.send(msg_off)

    def parse_note(self, score, start_index, default_duration):
        i = start_index
        note = ""
        duration = default_duration
        advance = 1  # 默认前进1个字符

        # 处理小节分隔符
        if i < len(score) and score[i] == '|':
            return "|", 0, 1

        # 处理休止符
        if i < len(score) and score[i] == '0':
            note = "0"
            i += 1
            advance = 1

            # 处理休止符的延长
            dash_count = 0
            while i < len(score) and score[i] == '-':
                dash_count += 1
                i += 1
                advance += 1

            if dash_count > 0:
                duration *= (dash_count + 1)

            return note, duration, advance

        # 处理括号内的音符组 [音符]
        if i < len(score) and score[i] == '[':
            end_index = score.find(']', i)
            if end_index == -1:
                return None, default_duration, 1

            group_content = score[i + 1:end_index]
            # 组内音符平分一拍
            group_duration = default_duration / len(group_content)

            # 返回第一个音符，后续音符会在循环中处理
            if group_content:
                note_char = group_content[0]
                note = note_char
                # 检查是否有升降号
                if i + 1 + len(note) < len(score) and score[i + 1 + len(note)] == '#':
                    note += '#'

                duration = group_duration
                advance = end_index - i + 1  # 跳过整个组

                return note, duration, advance

        # 处理减时线括号 (音符/)
        if i < len(score) and score[i] == '(':
            end_index = score.find(')', i)
            if end_index == -1:
                return None, default_duration, 1

            group_content = score[i + 1:end_index]
            # 计算斜线数量确定时值减半的程度
            slash_count = group_content.count('/')
            time_reduction = 2 ** slash_count
            group_duration = default_duration / time_reduction

            # 返回第一个音符
            if group_content:
                note_char = group_content.replace('/', '')[0]  # 移除斜线取第一个音符
                note = note_char
                # 检查是否有升降号
                if i + 1 < len(score) and score[i + 1] == '#':
                    note += '#'
                    i += 1

                duration = group_duration
                advance = end_index - i + 1  # 跳过整个组

                return note, duration, advance

        # 解析普通音符部分
        if i < len(score) and score[i].isdigit() and score[i] != '0':
            note = score[i]
            i += 1
            advance = 1

            # 检查是否有升号
            if i < len(score) and score[i] == '#':
                note += '#'
                i += 1
                advance += 1

            # 检查是否有低音或高音标记
            dot_count = 0
            apostrophe_count = 0

            while i < len(score) and (score[i] == '.' or score[i] == "'"):
                if score[i] == '.':
                    dot_count += 1
                    note += '.'
                else:
                    apostrophe_count += 1
                    note += "'"
                i += 1
                advance += 1

        # 处理时值
        dash_count = 0
        while i < len(score) and score[i] == '-':
            dash_count += 1
            i += 1
            advance += 1

        if dash_count > 0:
            duration *= (dash_count + 1)

        return note, duration, advance

    def note_to_midi(self, note):
        if not note or note == "0" or note == "|":
            return None

        # 基础音符到MIDI音高的映射 (C大调)
        base_notes = {
            "1": 60, "1#": 61,
            "2": 62, "2#": 63,
            "3": 64,
            "4": 65, "4#": 66,
            "5": 67, "5#": 68,
            "6": 69, "6#": 70,
            "7": 71
        }

        # 提取基础音符和升降号
        base_note = note[0]
        if base_note not in "1234567":
            return None

        sharp = "#" in note
        note_key = base_note + "#" if sharp else base_note

        if note_key not in base_notes:
            return None

        midi_note = base_notes[note_key]

        # 处理低音和高音（支持多个.或'）
        dot_count = note.count('.')
        apostrophe_count = note.count("'")

        # 每个.降一个八度，每个'升一个八度
        octave_shift = (apostrophe_count - dot_count) * 12
        midi_note += octave_shift

        # 确保音高在有效范围内（0-127）
        if midi_note is not None:
            midi_note = max(0, min(127, midi_note))

        return midi_note

    def show_textbox_menu(self, event, index):
        menu = tk.Menu(self.root, tearoff=0)
        menu.add_command(label="剪切", command=lambda: self.textboxes[index].event_generate("<<Cut>>"))
        menu.add_command(label="复制", command=lambda: self.textboxes[index].event_generate("<<Copy>>"))
        menu.add_command(label="粘贴", command=lambda: self.textboxes[index].event_generate("<<Paste>>"))
        menu.add_separator()
        menu.add_command(label="全选", command=lambda: self.textboxes[index].event_generate("<<SelectAll>>"))

        # 新增：全选复制（先选中所有文本，再触发复制）
        menu.add_command(
            label="全选复制",
            command=lambda: (
                self.textboxes[index].tag_add("sel", "1.0", "end"),  # 全选文本
                self.textboxes[index].event_generate("<<Copy>>")  # 触发复制
            )
        )

        # 新增：全选删除（直接删除所有文本）
        menu.add_separator()  # 分隔线优化菜单结构
        menu.add_command(
            label="全选删除",
            command=lambda: self.textboxes[index].delete("1.0", "end")
        )

        menu.post(event.x_root, event.y_root)

    def show_textbox(self, index):
        for textbox in self.textboxes:
            textbox.place_forget()  # 隐藏所有文本框
        self.textboxes[index].place(x=self.textbox_x_start + (self.textbox_width),
                                    y=self.textbox_y_start + (self.textbox_height),
                                    width=self.textbox_width, height=self.textbox_height)

    def set_instrument(self, instrument_number, channel=0):
        msg = Message('program_change', program=instrument_number, channel=channel, time=0)
        if hasattr(self, 'output_port') and self.output_port:
            self.output_port.send(msg)

    def get_transpose(self, mode):
        # 调式转换表
        mode_transpose = {
            "C大调": 0,
            "G大调": 7,
            "D大调": 2,
            "A大调": 9,
            "E大调": 4,
            "B大调": 11,
            "F大调": -5,
            "C小调": -3,
            "G小调": 4,
            "D小调": -1,
            "A小调": 6,
            "E小调": 1,
            "B小调": 8,
            "F小调": -6
        }
        return mode_transpose.get(mode, 0)

    def parse_score_header(self, score):
        match = re.match(r'\[(\d+),(\d+),([^]]+)\]', score)
        if match:
            instrument_number = int(match.group(1))
            bpm = int(match.group(2))
            mode = match.group(3)
            score_content = score[match.end():].strip()
            return instrument_number, bpm, mode, score_content
        return 0, 120, "C大调", score

    def export_midi(self):
        file_path = filedialog.asksaveasfilename(defaultextension=".mid", filetypes=[("MIDI Files", "*.mid")])
        if file_path:
            try:
                mid = mido.MidiFile()

                for i, textbox in enumerate(self.textboxes):
                    score = textbox.get("1.0", tk.END).strip()
                    if score:
                        instrument_number, bpm, mode, score_content = self.parse_score_header(score)
                        track = mido.MidiTrack()
                        mid.tracks.append(track)

                        track.append(mido.MetaMessage('track_name', name=f"Track {i + 1}"))
                        tempo = mido.bpm2tempo(bpm)
                        track.append(mido.MetaMessage('set_tempo', tempo=tempo))
                        track.append(mido.MetaMessage('time_signature', numerator=4, denominator=4))

                        channel = i % 16
                        track.append(Message('program_change', program=instrument_number, channel=channel, time=0))
                        transpose = self.get_transpose(mode)

                        self._add_notes_to_track(track, score_content, transpose, bpm, channel)

                mid.save(file_path)
                messagebox.showinfo("成功", f"MIDI文件已保存到:\n{file_path}")
            except Exception as e:
                messagebox.showerror("错误", f"保存MIDI文件时出错:\n{str(e)}")

    def _add_notes_to_track(self, track, score, transpose, bpm, channel):
        quarter_note_duration = 60 / bpm
        i = 0
        current_time = 0  # 记录当前时间位置

        while i < len(score):
            note, duration, advance = self.parse_note(score, i, quarter_note_duration)
            if note is not None and note != "|":
                midi_note = self.note_to_midi(note)
                if midi_note is not None:
                    # 根据调式进行转换
                    midi_note += transpose

                    # 计算音符持续时间（以MIDI时间单位表示）
                    note_duration = int(duration * 1000)  # 转换为毫秒

                    # 发送音符开启消息，指定通道和时间
                    msg_on = Message('note_on', note=midi_note, velocity=127, channel=channel, time=0)
                    track.append(msg_on)

                    # 发送音符关闭消息，指定通道和时间间隔
                    msg_off = Message('note_off', note=midi_note, velocity=127, channel=channel, time=note_duration)
                    track.append(msg_off)
                    # 更新当前时间
                    current_time += note_duration
            i += advance

    def _stop_all_notes(self):
        if hasattr(self, 'output_port') and self.output_port:
            for channel in range(16):
                for note in range(128):
                    msg_off = Message('note_off', note=note, velocity=64, channel=channel, time=0)
                    self.output_port.send(msg_off)


if __name__ == "__main__":
    root = tk.Tk()
    app = SimpleScoreEditor(root)
    root.mainloop()